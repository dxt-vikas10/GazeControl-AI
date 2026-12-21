# GazeControl AI

An incremental Python project for hands-free mouse control using eye tracking and a webcam.

## Current status

Phase 1: project setup. Webcam and eye tracking are not implemented yet.

## Getting started (Windows)

Open this folder in VS Code and run these commands in its terminal:

```powershell
py -m venv .venv
.venv\Scripts\python.exe main.py
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

If the `py` launcher is unavailable, replace `py` with `python`.

## Roadmap

- [x] Project setup
- [ ] Webcam preview
- [ ] Face and eye tracking
- [ ] Cursor control
- [ ] Clicks and scrolling
- [ ] Calibration and smoothing
- [ ] GUI and emergency stop

The project aims to process camera frames locally. No camera capture occurs in Phase 1.
