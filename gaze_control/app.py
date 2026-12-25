"""Interactive webcam preview, calibration and optional desktop control."""
from collections import deque
from pathlib import Path
import time
import sys

from .core import BlinkDetector, Calibration, Smoother, median_point
from .tracking import Tracker
from .input_control import Desktop

CALIBRATION = Path.home() / ".gazecontrol-calibration.json"
TARGETS = ((0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9), (0.5, 0.5))


def screen_size():
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    size = root.winfo_screenwidth(), root.winfo_screenheight()
    root.destroy()
    return size


def run(camera_index=0):
    import cv2
    import numpy as np
    width, height = screen_size()
    cap = cv2.VideoCapture(camera_index)
    tracker = desktop = None
    try:
        if not cap.isOpened():
            raise RuntimeError("Cannot open webcam. Check camera permissions and other apps.")
        tracker = Tracker()
        desktop = Desktop()
        calibration = None
        if CALIBRATION.exists():
            try:
                calibration = Calibration.load(CALIBRATION)
            except (ValueError, OSError, TypeError):
                print("Saved calibration is invalid. Press C to recalibrate.", file=sys.stderr)
        smooth = Smoother()
        blink = BlinkDetector()
        enabled = False
        calibrating = False
        scrolling = False
        samples = []
        recent = deque(maxlen=15)
        last_scroll = 0
        last_face = time.monotonic()
        message = "Press C to calibrate" if calibration is None else "Press F8 to enable control"
        preview = "GazeControl AI"
        calwin = "Calibration"
        cv2.namedWindow(preview, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(preview, 800, 600)
        print("C calibrate | F8 enable/pause | S scroll mode | F9 or Q stop")
        while not desktop.stop.is_set():
            ok, frame = cap.read()
            if not ok:
                raise RuntimeError("Webcam frame capture failed.")
            frame = cv2.flip(frame, 1)
            result = tracker.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            now = time.monotonic()
            if desktop.toggle.is_set():
                desktop.toggle.clear()
                enabled = not enabled if calibration is not None and not calibrating else False
                smooth.reset()
                blink.reset()
                message = "Control enabled" if enabled else "Control paused"
            if result is None:
                recent.clear()
                smooth.reset()
                blink.reset()
                if enabled and now - last_face > 0.7:
                    enabled = False
                    message = "Face lost. Press F8 to resume"
            else:
                last_face = now
                gaze, openness = result
                if openness >= blink.threshold:
                    recent.append(gaze)
                else:
                    recent.clear()
                if enabled and not calibrating and calibration is not None:
                    # Keep the pointer fixed while eyes are closed for a click.
                    clicked = blink.update(openness, now) if not scrolling else False
                    if openness >= blink.threshold:
                        x, y = smooth.update(calibration.map(gaze))
                        px, py = round(x * (width - 1)), round(y * (height - 1))
                        if (px < 3 or px > width - 4) and (py < 3 or py > height - 4):
                            enabled = False
                            blink.reset()
                            message = "Corner stop. Press F8 to resume"
                        elif scrolling:
                            blink.reset()
                            if now - last_scroll > 0.18 and (y < 0.2 or y > 0.8):
                                desktop.scroll(1 if y < 0.2 else -1)
                                last_scroll = now
                        else:
                            if not clicked:
                                desktop.move(px, py)
                            if clicked:
                                desktop.click()
            status = "ACTIVE" if enabled else "PAUSED"
            if scrolling:
                status += " SCROLL"
            lines = [status + (" | face detected" if result else " | no face"),
                     "C: calibrate  F8: toggle  S: scroll  F9/Q: stop",
                     "Hold both eyes closed briefly to click", message]
            for i, line in enumerate(lines):
                cv2.putText(frame, line, (12, 28 + i * 26), cv2.FONT_HERSHEY_SIMPLEX,
                            0.55, (70, 255, 90), 2, cv2.LINE_AA)
            cv2.imshow(preview, frame)
            if cv2.getWindowProperty(preview, cv2.WND_PROP_VISIBLE) < 1:
                break
            if calibrating:
                canvas = np.zeros((height, width, 3), dtype=np.uint8)
                tx, ty = TARGETS[len(samples)]
                cv2.circle(canvas, (round(tx * width), round(ty * height)), 14, (0, 220, 255), -1)
                cv2.putText(canvas, f"Look at dot, then press SPACE ({len(samples)+1}/{len(TARGETS)}). Esc cancels.",
                            (20, max(35, height // 2 - 40)), cv2.FONT_HERSHEY_SIMPLEX,
                            0.65, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.imshow(calwin, canvas)
            key = cv2.waitKey(10) & 0xff
            if key in (ord("q"), ord("Q")):
                break
            if key == 27 and calibrating:
                calibrating = False
                cv2.destroyWindow(calwin)
            elif key in (ord("c"), ord("C")) and not calibrating:
                enabled = False
                calibrating = True
                samples = []
                recent.clear()
                cv2.namedWindow(calwin, cv2.WINDOW_NORMAL)
                cv2.setWindowProperty(calwin, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
            elif key == 32 and calibrating and len(recent) >= 8:
                samples.append((median_point(recent), TARGETS[len(samples)]))
                recent.clear()
                if len(samples) == len(TARGETS):
                    try:
                        fitted = Calibration.fit(samples)
                        fitted.save(CALIBRATION)
                        calibration = fitted
                        message = "Calibration saved. Press F8 to enable control"
                        print(message)
                    except (ValueError, OSError) as exc:
                        message = "Calibration failed. Press C to retry"
                        print(f"Calibration failed: {exc}", file=sys.stderr)
                    calibrating = False
                    cv2.destroyWindow(calwin)
            elif key in (ord("s"), ord("S")) and not calibrating:
                scrolling = not scrolling
                blink.reset()
        return 0
    except cv2.error as exc:
        raise RuntimeError(f"OpenCV could not display or process the camera: {exc}") from exc
    finally:
        cap.release()
        if tracker is not None:
            tracker.close()
        if desktop is not None:
            desktop.close()
        cv2.destroyAllWindows()
