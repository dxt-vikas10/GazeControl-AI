# GazeControl AI

**Desktop eye-controlled mouse prototype.** The website is an interactive visual demonstration. Actual cursor control runs in the local Python application.

[View the 3D website](https://dxt-vikas10.github.io/GazeControl-AI/)

A local Python webcam application for hands-free mouse control. MediaPipe Face Mesh tracks iris landmarks and OpenCV displays the camera preview. Camera frames are processed on the device.

## Requirements

- Python 3.11 (recommended), a webcam and a graphical desktop
- Windows, macOS or Linux with desktop input permissions. Linux Wayland may restrict global input; an X11 session may be needed. macOS may require Camera and Accessibility permissions for the terminal or Python application.

## Install

On Windows, install Python 3.11 with the Python Launcher, then double-click `start-windows.bat` from the repository folder. It creates the virtual environment, installs dependencies and opens the launcher.

Alternatively, use Windows PowerShell

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

On macOS or Linux

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Use the launcher to select a camera and start the preview. To skip the launcher, run `python main.py --camera 0` using the virtual environment's Python.

## Calibrate and control

1. Start the webcam from the launcher and keep your head reasonably still and press **C** in the preview.
2. Look at each yellow dot and press **Space**. Keep your eyes open briefly before pressing so the app can collect samples. **Esc** cancels calibration.
3. After calibration, press **F8** to enable or pause cursor control. Control starts paused on every launch.
4. Hold both eyes closed for roughly 0.35–1.5 seconds and reopen to left-click. Normal short blinks are ignored.
5. Press **S** in the preview to toggle scroll mode. While active, look toward the top or bottom of the screen to scroll. Toggle S again to return to pointer mode.
6. Press **F9** to stop globally, or **Q** in the preview to quit. Moving the estimated pointer into a screen corner also pauses control. Losing the face for more than 0.7 seconds pauses control until F8 is pressed again.

Calibration is saved locally in `~/.gazecontrol-calibration.json`. Reset it from the launcher or recalibrate after changing camera position, screen or seating. Accuracy depends on lighting and head position. Single-screen coordinates are used. The system has no right-click or drag gesture.

## Verification

```bash
python main.py --check
python -m unittest discover -s tests -v
```

Unit tests cover mapping, calibration persistence, smoothing, blink timing and landmark measurement without requiring a camera. Real webcam tracking, desktop permissions and gesture accuracy must be checked on the target machine.

## Layout

- `main.py` starts the launcher or runs a selected camera.
- `gaze_control/app.py` coordinates preview, calibration and control.
- `gaze_control/tracking.py` extracts iris and eyelid measurements.
- `gaze_control/core.py` contains calibration, smoothing and blink logic.
- `gaze_control/input_control.py` handles desktop input and global shortcuts.
- `gaze_control/gui.py` provides the launcher.
