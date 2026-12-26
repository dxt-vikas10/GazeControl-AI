# GazeControl AI

**Desktop eye-controlled mouse prototype.** The website includes an opt-in, in-page gaze experiment. System cursor control runs in the local Python application.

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

## Finger control (default)

Launch with `start-windows.bat` and choose **Hand (finger)** in the launcher. You can also run `python main.py --camera 0 --hand` using the project environment.

1. Hold one hand in view with the index finger extended. The central camera area maps to the whole screen.
2. Click **Start control** in the camera preview while your hand is visible, or press **F8**. Move your index fingertip to move the pointer.
3. Pinch thumb and index, then release for a left click. Hold the pinch for about 0.6 seconds to drag and release to drop.
4. Pinch thumb and middle finger, then release for a right click.
5. Hold an open palm with four fingers extended for about 0.9 seconds to toggle scroll mode. Return to the index finger to scroll up or down. Repeat the palm hold to return to pointer mode.
6. Hold index, middle and ring fingers extended with the little finger folded for about 0.9 seconds to enter sensitivity adjustment. Move your hand up to increase speed or down to decrease it. Release the pose, then hold it again to exit. The speed is saved locally.
7. Click **Pause control** or press **F8** to pause. **F9** stops globally. Brief tracking losses freeze movement and release any drag. After a sustained loss, show your hand and press F8 to resume.

The hand mode uses time-based smoothing and a small stationary dead zone. Good lighting and a fully visible hand help tracking. Real camera accuracy needs testing on your computer.

## Calibrate and control

1. Select camera, speed and left/right reach in the launcher. Start the webcam.
2. Press **C** in the preview. Look at each of the nine yellow dots and press **Space** after holding your gaze briefly. Keep your head still during these points. **Esc** cancels.
3. For optional head compensation, keep looking at the center dot while following the head-turn prompts and pressing **Space**. Press **K** to skip this stage. Inaccurate gaze calibration is rejected so you can retry.
4. Press **F8** to enable or pause the system cursor. **F9** stops globally. Some laptops need **Fn + F8**.
5. Hold both eyes closed for approximately 0.35–1.5 seconds and reopen to trigger the selected action. **G** cycles left click, double click, right click and drag toggle. In drag mode, repeat the gesture to release. Pausing, losing the face or stopping releases a held drag.
6. **S** toggles scroll mode. **- / +** adjust speed, and **L / R** cycle left/right reach. These keys work with the preview focused. Settings are saved locally.

Calibration and preferences are stored in the user's home directory. Recalibrate after moving the camera or changing screens. Accuracy depends on lighting and individual movement. The desktop app uses one screen; multi-monitor support is not implemented.

## Web gaze preview

On the [website](https://dxt-vikas10.github.io/GazeControl-AI/), choose **Start live gaze** and allow the camera. Follow the nine targets, then move the green marker with your eyes within the page. The browser cannot control the operating-system cursor. MediaPipe runtime assets load from jsDelivr on demand; camera frames are processed locally. Stop camera or leave the tab to release the stream.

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
- `gaze_control/gui.py` provides the launcher and preferences.
- `gaze_control/enhancements.py` handles calibration quality, optional head correction and settings.
