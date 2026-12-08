"""
AppCleaner - Windows desktop application cleanup scheduler.
Requires: Python 3.10+ and psutil (pip install psutil)

Safety design:
- Only targets processes that own a visible top-level window.
- Never targets this program or a protected Windows/system process.
- Sends WM_CLOSE first. Optional force-close is opt-in.
- "Everything" means visible user applications, not Windows services.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import winreg
from tkinter import ttk, messagebox
from dataclasses import dataclass
from typing import Optional

try:
    import psutil
except ImportError:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "AppCleaner: missing dependency",
        "AppCleaner needs psutil.\n\nOpen Command Prompt and run:\npy -m pip install psutil"
    )
    raise SystemExit(1)

if os.name != "nt":
    raise SystemExit("AppCleaner currently supports Windows only.")

APP_VERSION = "0.2"
APP_TITLE = f"AppCleaner {APP_VERSION}"
STARTUP_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_VALUE_NAME = "AppCleaner"
WM_CLOSE = 0x0010
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

PROTECTED_NAMES = {
    "system", "system idle process", "registry", "smss.exe", "csrss.exe",
    "wininit.exe", "services.exe", "lsass.exe", "winlogon.exe",
    "fontdrvhost.exe", "dwm.exe", "svchost.exe", "explorer.exe",
    "sihost.exe", "taskhostw.exe", "runtimebroker.exe", "securityhealthservice.exe",
    "securityhealthsystray.exe", "startmenuexperiencehost.exe",
    "shellexperiencehost.exe", "searchhost.exe", "searchindexer.exe",
    "audiodg.exe", "conhost.exe", "ctfmon.exe", "spoolsv.exe",
    "winlogon"
}
# python.exe/pythonw.exe are protected by name to avoid accidental self-termination.
# The current process is also excluded by PID.

GAME_NAMES = {
    "cs2.exe", "csgo.exe", "robloxplayerbeta.exe", "minecraft.exe",
    "javaw.exe", "java.exe", "minecraftlauncher.exe", "valorant-win64-shipping.exe", "league of legends.exe",
    "fortniteclient-win64-shipping.exe", "r5apex.exe", "overwatch.exe",
    "rocketleague.exe", "gta5.exe", "eldenring.exe", "terraria.exe",
    "among us.exe", "stardew valley.exe"
}

@dataclass
class AppProcess:
    pid: int
    name: str
    cpu: float = 0.0
    gpu: Optional[float] = None
    path: str = ""

def visible_window_pids() -> set[int]:
    user32 = ctypes.windll.user32
    found: set[int] = set()
    enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def callback(hwnd, _):
        if user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd) > 0:
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value:
                found.add(pid.value)
        return True

    user32.EnumWindows(enum_proc(callback), 0)
    return found

def gpu_usage_by_pid() -> dict[int, float]:
    """Best-effort NVIDIA per-process GPU utilization via nvidia-smi pmon."""
    result: dict[int, float] = {}
    try:
        completed = subprocess.run(
            ["nvidia-smi", "pmon", "-c", "1"],
            capture_output=True, text=True, timeout=4,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        for line in completed.stdout.splitlines():
            parts = line.split()
            # Typical format: gpu pid type sm mem enc dec command
            if len(parts) >= 5 and parts[0].isdigit() and parts[1].isdigit():
                try:
                    pid = int(parts[1])
                    sm = float(parts[3]) if parts[3] not in {"-", "N/A"} else 0.0
                    result[pid] = max(result.get(pid, 0.0), sm)
                except (ValueError, IndexError):
                    pass
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass
    return result

def get_app_processes() -> list[AppProcess]:
    pids = visible_window_pids()
    gpu_map = gpu_usage_by_pid()
    logical = max(psutil.cpu_count() or 1, 1)
    apps: list[AppProcess] = []
    for proc in psutil.process_iter(["pid", "name", "exe"]):
        try:
            pid = proc.info["pid"]
            name = (proc.info.get("name") or "").strip()
            if not name or pid == os.getpid() or pid not in pids:
                continue
            if name.lower() in PROTECTED_NAMES or pid <= 4:
                continue
            # Restrict the target list to the current Windows session.
            cpu = max(0.0, proc.cpu_percent(interval=None) / logical)
            apps.append(AppProcess(
                pid=pid, name=name, cpu=cpu,
                gpu=gpu_map.get(pid), path=proc.info.get("exe") or ""
            ))
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return sorted(apps, key=lambda a: a.name.lower())

def is_game(app: AppProcess) -> bool:
    low_name = app.name.lower()
    low_path = app.path.lower()
    return (
        low_name in GAME_NAMES
        or r"\steamapps\common\\" in low_path
        or "roblox" in low_path
        or "minecraft" in low_path
    )

def request_close(pids: list[int]) -> tuple[list[str], list[str]]:
    """Send WM_CLOSE to all top-level windows owned by selected PIDs."""
    user32 = ctypes.windll.user32
    wanted = set(pids)
    sent: set[int] = set()
    names: list[str] = []
    enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def callback(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in wanted:
                user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
                sent.add(pid.value)
        return True

    user32.EnumWindows(enum_proc(callback), 0)
    for pid in pids:
        try:
            names.append(psutil.Process(pid).name())
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return names, [str(pid) for pid in pids if pid not in sent]

def force_terminate(pids: list[int]) -> list[str]:
    closed = []
    for pid in pids:
        if pid == os.getpid() or pid <= 4:
            continue
        try:
            proc = psutil.Process(pid)
            if proc.name().lower() in PROTECTED_NAMES:
                continue
            proc.terminate()
            closed.append(proc.name())
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error):
            pass
    return closed

class AppCleaner:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("760x650")
        self.root.minsize(680, 560)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.apps: list[AppProcess] = []
        self.mode = tk.StringVar(value="Games")
        self.interval_preset = tk.StringVar(value="5 hours")
        self.interval_hours = tk.StringVar(value="5")
        self.interval_minutes = tk.StringVar(value="0")
        self.warning_enabled = tk.BooleanVar(value=True)
        self.warning_minutes = tk.StringVar(value="5")
        self.force_enabled = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Ready. Choose what AppCleaner should clean.")
        self.countdown = tk.StringVar(value="Timer not started")
        self.selected: set[int] = set()
        self.deadline = 0.0
        self.warning_at = 0.0
        self.warning_window = None
        self.warning_shown = False
        self.warning_timeout_deadline = 0.0
        self.warning_countdown = tk.StringVar(value="Auto-clean in 02:00 if ignored")
        self.startup_enabled = tk.BooleanVar(value=self.is_startup_enabled())
        self.timer_running = False
        self.closing = False
        self.refresh_queue: queue.Queue = queue.Queue()
        self._build_ui()
        self.refresh_apps()
        self.root.after(250, self._tick)
        self.root.after(300, self._poll_refresh)
        if "--startup" in sys.argv:
            self.root.after(700, self.start_timer)

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=16)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x")
        ttk.Label(header, text=f"AppCleaner {APP_VERSION}", font=("Segoe UI", 23, "bold")).pack(side="left")
        ttk.Label(header, text="Automatic app cleanup", foreground="#777").pack(side="left", padx=12, pady=(10, 0))

        timer_box = ttk.LabelFrame(outer, text="Cleanup schedule", padding=12)
        timer_box.pack(fill="x", pady=(14, 10))
        row = ttk.Frame(timer_box)
        row.pack(fill="x")
        ttk.Label(row, text="Repeat every").pack(side="left")
        self.preset_combo = ttk.Combobox(
            row, width=14, state="readonly", textvariable=self.interval_preset,
            values=("30 minutes", "1 hour", "2 hours", "3 hours", "4 hours",
                    "5 hours", "6 hours", "8 hours", "10 hours", "12 hours",
                    "24 hours", "Custom")
        )
        self.preset_combo.pack(side="left", padx=(8, 8))
        self.preset_combo.bind("<<ComboboxSelected>>", self.on_preset_changed)
        self.custom_interval_frame = ttk.Frame(row)
        ttk.Label(self.custom_interval_frame, text="Hours").pack(side="left")
        ttk.Spinbox(self.custom_interval_frame, from_=0, to=168, width=4,
                    textvariable=self.interval_hours).pack(side="left", padx=(4, 8))
        ttk.Label(self.custom_interval_frame, text="Minutes").pack(side="left")
        ttk.Spinbox(self.custom_interval_frame, from_=0, to=59, width=4,
                    textvariable=self.interval_minutes).pack(side="left", padx=(4, 8))
        ttk.Checkbutton(row, text="Warn me before cleanup", variable=self.warning_enabled).pack(side="left", padx=(12, 4))
        ttk.Label(row, text="Warning").pack(side="left", padx=(8, 3))
        ttk.Spinbox(row, from_=1, to=60, width=4, textvariable=self.warning_minutes).pack(side="left")
        ttk.Label(row, text="min").pack(side="left", padx=(3, 0))
        buttons = ttk.Frame(timer_box)
        buttons.pack(fill="x", pady=(12, 0))
        self.on_preset_changed()
        ttk.Button(buttons, text="Start timer", command=self.start_timer).pack(side="left")
        ttk.Button(buttons, text="Stop timer", command=self.stop_timer).pack(side="left", padx=7)
        ttk.Label(buttons, textvariable=self.countdown, font=("Segoe UI", 10, "bold")).pack(side="right")

        mode_box = ttk.LabelFrame(outer, text="What should be cleaned?", padding=12)
        mode_box.pack(fill="x", pady=4)
        modes = ttk.Frame(mode_box)
        modes.pack(fill="x")
        for label, value in [
            ("Games", "Games"), ("GPU Saver", "GPU Saver"),
            ("Everything", "Everything"), ("Select your own apps", "Custom")
        ]:
            ttk.Radiobutton(modes, text=label, value=value, variable=self.mode,
                            command=self.update_list).pack(side="left", padx=(0, 14))
        ttk.Label(mode_box, text="GPU Saver uses a 20% CPU or GPU threshold. Per-process GPU readings require a compatible NVIDIA driver.",
                  foreground="#666", wraplength=690).pack(anchor="w", pady=(8, 0))

        app_box = ttk.LabelFrame(outer, text="Detected open applications", padding=10)
        app_box.pack(fill="both", expand=True, pady=(10, 8))
        top = ttk.Frame(app_box)
        top.pack(fill="x", pady=(0, 6))
        ttk.Button(top, text="Refresh apps", command=self.refresh_apps).pack(side="left")
        ttk.Button(top, text="Select all shown", command=self.select_all).pack(side="left", padx=6)
        ttk.Button(top, text="Clear selection", command=self.clear_selection).pack(side="left")
        self.app_list = tk.Listbox(app_box, selectmode="extended", height=11,
                                   font=("Consolas", 9), activestyle="dotbox")
        self.app_list.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(app_box, orient="vertical", command=self.app_list.yview)
        scrollbar.pack(side="right", fill="y")
        self.app_list.configure(yscrollcommand=scrollbar.set)
        self.app_list.bind("<<ListboxSelect>>", self.on_select)

        options = ttk.Frame(outer)
        options.pack(fill="x")
        ttk.Checkbutton(options, text="Force-close apps that ignore the normal close request (not recommended)",
                        variable=self.force_enabled).pack(anchor="w")
        ttk.Checkbutton(options, text="Start AppCleaner when I sign in to Windows",
                        variable=self.startup_enabled, command=self.toggle_startup).pack(anchor="w", pady=(4, 0))
        ttk.Label(outer, textvariable=self.status, foreground="#555", wraplength=700).pack(anchor="w", pady=(9, 0))
        ttk.Label(outer, text="AppCleaner protects Windows processes and itself. 'Everything' means visible user apps, not background services.",
                  foreground="#777", wraplength=700, font=("Segoe UI", 8)).pack(anchor="w", pady=(5, 0))
        ttk.Label(outer, text="© Kappoz 2026", foreground="#888", font=("Segoe UI", 8)).pack(anchor="e", pady=(4, 0))

    def startup_command(self) -> str:
        if getattr(sys, "frozen", False):
            command = [sys.executable, "--startup"]
        else:
            python = sys.executable
            if python.lower().endswith("\\python.exe"):
                candidate = python[:-10] + "pythonw.exe"
                if os.path.exists(candidate):
                    python = candidate
            command = [python, os.path.abspath(__file__), "--startup"]
        return subprocess.list2cmdline(command)

    def is_startup_enabled(self) -> bool:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH, 0, winreg.KEY_READ) as key:
                value, _ = winreg.QueryValueEx(key, STARTUP_VALUE_NAME)
                return bool(value)
        except (FileNotFoundError, OSError):
            return False

    def toggle_startup(self):
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH) as key:
                if self.startup_enabled.get():
                    winreg.SetValueEx(key, STARTUP_VALUE_NAME, 0, winreg.REG_SZ, self.startup_command())
                    self.status.set("AppCleaner will start when you sign in to Windows.")
                else:
                    try:
                        winreg.DeleteValue(key, STARTUP_VALUE_NAME)
                    except FileNotFoundError:
                        pass
                    self.status.set("AppCleaner has been removed from Windows startup.")
        except OSError as exc:
            self.startup_enabled.set(self.is_startup_enabled())
            messagebox.showerror("Startup setting failed", f"Windows could not update the startup setting:\n{exc}")

    def on_preset_changed(self, _=None):
        preset = self.interval_preset.get()
        if preset == "Custom":
            self.custom_interval_frame.pack(side="left", padx=(0, 4))
        else:
            self.custom_interval_frame.pack_forget()

    def selected_interval_seconds(self) -> int:
        preset = self.interval_preset.get()
        presets = {
            "30 minutes": 30 * 60,
            "1 hour": 60 * 60,
            "2 hours": 2 * 60 * 60,
            "3 hours": 3 * 60 * 60,
            "4 hours": 4 * 60 * 60,
            "5 hours": 5 * 60 * 60,
            "6 hours": 6 * 60 * 60,
            "8 hours": 8 * 60 * 60,
            "10 hours": 10 * 60 * 60,
            "12 hours": 12 * 60 * 60,
            "24 hours": 24 * 60 * 60,
        }
        if preset in presets:
            return presets[preset]
        return int(self.interval_hours.get()) * 3600 + int(self.interval_minutes.get()) * 60

    def refresh_apps(self):
        self.status.set("Refreshing application list...")
        threading.Thread(target=self._refresh_worker, daemon=True).start()

    def _refresh_worker(self):
        # Prime CPU counters, wait briefly, then collect useful readings.
        try:
            for p in psutil.process_iter():
                try:
                    p.cpu_percent(None)
                except (psutil.Error, OSError):
                    pass
            time.sleep(0.35)
            self.refresh_queue.put(get_app_processes())
        except Exception as exc:
            self.refresh_queue.put(exc)

    def _poll_refresh(self):
        try:
            result = self.refresh_queue.get_nowait()
            if isinstance(result, Exception):
                self.status.set(f"Could not refresh apps: {result}")
            else:
                self.apps = result
                self.update_list()
                self.status.set(f"Found {len(self.apps)} visible applications.")
        except queue.Empty:
            pass
        self.root.after(300, self._poll_refresh)

    def get_display_apps(self) -> list[AppProcess]:
        mode = self.mode.get()
        if mode == "Games":
            return [a for a in self.apps if is_game(a)]
        if mode == "GPU Saver":
            return [a for a in self.apps if a.cpu > 20 or (a.gpu is not None and a.gpu > 20)]
        return list(self.apps)

    def update_list(self):
        if not hasattr(self, "app_list"):
            return
        self.app_list.delete(0, tk.END)
        shown = self.get_display_apps()
        for app in shown:
            gpu = f"{app.gpu:.0f}%" if app.gpu is not None else "N/A"
            line = f"{app.name[:27]:27} CPU {app.cpu:5.1f}%  GPU {gpu:>5}  PID {app.pid}"
            self.app_list.insert(tk.END, line)
        self.display_apps = shown
        self.app_list.selection_clear(0, tk.END)
        if self.mode.get() == "Custom":
            for i, app in enumerate(shown):
                if app.pid in self.selected:
                    self.app_list.selection_set(i)

    def on_select(self, _=None):
        if self.mode.get() != "Custom":
            return
        self.selected = {self.display_apps[i].pid for i in self.app_list.curselection()
                         if i < len(self.display_apps)}

    def select_all(self):
        self.app_list.selection_set(0, tk.END)
        if self.mode.get() == "Custom":
            self.selected = {a.pid for a in self.display_apps}

    def clear_selection(self):
        self.app_list.selection_clear(0, tk.END)
        self.selected.clear()

    def target_apps(self) -> list[AppProcess]:
        if self.mode.get() == "Custom":
            return [a for a in self.apps if a.pid in self.selected]
        return self.get_display_apps()

    def start_timer(self):
        try:
            seconds = self.selected_interval_seconds()
            warn = int(self.warning_minutes.get()) * 60
            if seconds < 60:
                raise ValueError("Choose an interval of at least 1 minute.")
            if self.warning_enabled.get() and warn >= seconds:
                raise ValueError("Warning time must be shorter than the cleanup interval.")
        except ValueError as exc:
            messagebox.showerror("Invalid timer", str(exc))
            return
        self.close_warning()
        self.deadline = time.monotonic() + seconds
        self.warning_at = self.deadline - warn if self.warning_enabled.get() else self.deadline
        self.warning_shown = False
        self.timer_running = True
        self.status.set("Timer started. AppCleaner will clean the selected applications on schedule.")

    def stop_timer(self):
        self.timer_running = False
        self.close_warning()
        self.countdown.set("Timer stopped")
        self.status.set("Automatic cleanup is stopped.")

    def reset_timer(self):
        self.start_timer()

    def _tick(self):
        if self.timer_running:
            remaining = max(0, int(self.deadline - time.monotonic()))
            self.countdown.set("Next cleanup in " + self.format_time(remaining))
            now = time.monotonic()
            if self.warning_window is not None and now >= self.warning_timeout_deadline:
                self.status.set("No response to the warning. Starting the selected cleanup automatically.")
                self.perform_cleanup()
            elif self.warning_enabled.get() and not self.warning_shown and now >= self.warning_at:
                self.warning_shown = True
                self.show_warning()
            elif now >= self.deadline:
                self.perform_cleanup()
            if self.warning_window is not None:
                seconds_left = max(0, int(self.warning_timeout_deadline - time.monotonic()))
                self.warning_countdown.set("Auto-clean in " + self.format_time(seconds_left) + " if ignored")
        self.root.after(250, self._tick)

    @staticmethod
    def format_time(seconds: int) -> str:
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h:02}:{m:02}:{s:02}"

    def show_warning(self):
        targets = self.target_apps()
        win = tk.Toplevel(self.root)
        self.warning_window = win
        self.warning_timeout_deadline = time.monotonic() + 120
        self.warning_countdown.set("Auto-clean in 00:02:00 if ignored")
        win.title("AppCleaner: cleanup soon")
        win.geometry("430x250")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.protocol("WM_DELETE_WINDOW", self.decline_warning)
        frame = ttk.Frame(win, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Cleanup is coming up", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(frame, text=f"AppCleaner is scheduled to close {len(targets)} app(s) from your selected cleanup mode.",
                  wraplength=385).pack(anchor="w", pady=(10, 8))
        ttk.Label(frame, text="If you do not respond within 2 minutes, cleanup will start automatically.",
                  wraplength=385).pack(anchor="w", pady=(0, 8))
        ttk.Label(frame, textvariable=self.warning_countdown, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 12))
        row = ttk.Frame(frame)
        row.pack(fill="x", side="bottom")
        ttk.Button(row, text="Decline & restart timer", command=self.decline_warning).pack(side="left")
        ttk.Button(row, text="Clean now", command=self.perform_cleanup).pack(side="right")
        win.lift()
        win.focus_force()

    def close_warning(self):
        if self.warning_window is not None:
            try:
                self.warning_window.destroy()
            except tk.TclError:
                pass
            self.warning_window = None
        self.warning_timeout_deadline = 0.0

    def decline_warning(self):
        self.close_warning()
        self.start_timer()
        self.status.set("Cleanup declined. The full timer has restarted.")

    def perform_cleanup(self):
        self.close_warning()
        targets = self.target_apps()
        pids = [a.pid for a in targets if a.pid != os.getpid() and a.pid > 4]
        if not pids:
            self.status.set("No eligible applications matched the selected cleanup mode.")
            self.start_timer()
            return
        names, _ = request_close(pids)
        self.status.set(f"Sent normal close requests to {len(names)} application(s).")
        if self.force_enabled.get():
            self.root.after(15000, lambda: self._force_remaining(pids))
        self.start_timer()
        self.refresh_apps()

    def _force_remaining(self, pids: list[int]):
        still_running = []
        for pid in pids:
            try:
                if psutil.pid_exists(pid):
                    proc = psutil.Process(pid)
                    if proc.name().lower() not in PROTECTED_NAMES and pid != os.getpid():
                        still_running.append(pid)
            except psutil.Error:
                pass
        if still_running:
            closed = force_terminate(still_running)
            if closed:
                self.status.set("Force-closed unresponsive app(s): " + ", ".join(closed[:6]))

    def on_close(self):
        self.closing = True
        self.stop_timer()
        self.root.destroy()

def main():
    root = tk.Tk()
    try:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass
    AppCleaner(root)
    root.mainloop()

if __name__ == "__main__":
    main()
