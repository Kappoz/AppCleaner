# AppCleaner

**A lightweight open source Windows utility that automatically closes selected applications to help free up system resources.**

<img width="1983" height="793" alt="268f90bf-0e4e-4ee8-a37b-1262835cac32" src="https://github.com/user-attachments/assets/606f96d4-9af6-451e-8b74-18ad62ae90b7" />


[Features](#features) · [Screenshots](#screenshots) · [Installation](#installation) · [Building](#building) · [License](#license)

---

## Screenshots
<!-- Add your screenshots to the images folder in your repository -->
<img width="1417" height="903" alt="Screenshot 2026-12-08 161903" src="https://github.com/user-attachments/assets/310233a1-b8de-44cd-8f5b-b801352501f2" />

### Main Window

<img width="752" height="677" alt="Screenshot 2026-12-08 163514" src="https://github.com/user-attachments/assets/dc3d86c5-e023-4377-bd8f-7799da061b4e" />



### Cleanup Warning

<img width="420" height="266" alt="Screenshot 2026-12-08 164006" src="https://github.com/user-attachments/assets/34095fe7-b64a-469f-8060-b491dc01eab0" />



### Settings

<img width="736" height="105" alt="Screenshot 2026-12-08 163732" src="https://github.com/user-attachments/assets/c5e40c20-155f-4bc8-9b38-d61152abf489" />


---

## Features

- **Games Mode:** Close detected games.
- **GPU Saver:** Identify applications using significant CPU or GPU resources.
- **Everything Mode:** Close visible user applications.
- **Custom Selection:** Choose which applications AppCleaner should manage.
- **Automatic Scheduling:** Configure cleanup intervals.
- **Cleanup Warning:** Get a warning before applications are closed.
- **Automatic Timeout:** Automatically begin cleanup if nobody responds to the warning within two minutes.
- **Startup Option:** Configure AppCleaner to launch when you sign into Windows.
- **Windows Protection:** Protect important Windows processes from being closed.

## Installation

1. Download the latest AppCleaner release.
2. Extract the downloaded ZIP file.
3. Run `install_python.bat` if Python is not installed.
4. Run `build_exe.bat` to build the executable.

## Building

You can build AppCleaner yourself using PyInstaller.

Run:

```powershell
build_exe.bat
```

The executable will be generated in the `dist` folder.

## Project Structure

```text
AppCleaner/
├── images/
│   ├── banner.png
│   ├── main-window.png
│   ├── warning.png
│   └── settings.png
├── appcleaner.py
├── build_exe.bat
├── install_python.bat
├── requirements.txt
├── README.md
├── LICENSE
├── TRADEMARKS.md
└── CHANGELOG.md
```

## Contributing

Contributions, suggestions, and bug reports are welcome!

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting changes.

## License

AppCleaner is licensed under the [MIT License](LICENSE).

You are free to use, modify, and redistribute the project under its license terms. Please retain the original copyright and license notices.

## Credits

Originally created by **Kappoz**.

© Kappoz 2026

See [TRADEMARKS.md](TRADEMARKS.md) for project attribution and branding guidelines.
