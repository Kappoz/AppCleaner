# Changelog

All notable changes to AppCleaner are documented here.

This project uses version labels such as `0.1`, `0.2`, and `0.3`. Entries describe user-visible changes. The newest version goes first.

## [0.2] - 2026-12-08

### Added
- Warning dialog now starts a two-minute response countdown. If ignored, AppCleaner automatically runs the currently selected cleanup mode.
- Added an option to launch AppCleaner automatically when the current Windows user signs in. This is configured per-user and does not require administrator access. The cleanup timer starts automatically when Windows launches AppCleaner this way.
- Added the subtle `© Kappoz 2026` interface notice.
- Version label and generated executable name now identify version 0.2.

### Safety notes
- Automatic timeout runs the selected mode only; it does not change the mode to Everything.
- App closing still requests a normal close first. Force termination remains optional and off by default.
- Startup launch does not automatically start the cleanup timer; the user still needs to press Start timer.

## [0.1] - Initial development release

### Added
- Initial Windows desktop application.
- Games, GPU Saver, Everything, and custom app selection modes.
- Scheduled cleanup intervals and custom hours/minutes.
- Optional pre-cleanup warning.
- Normal close requests before optional force-closing.
- Protected-process filtering.
- Windows executable build scripts.

### Notes
- This is an early development release.
- GPU usage reporting depends on available NVIDIA tooling and may not work on every system.
- The project needs broader testing before being considered stable.

