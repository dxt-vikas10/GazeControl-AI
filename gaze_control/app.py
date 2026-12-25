"""Interactive webcam preview, calibration and optional desktop control."""
from collections import deque
from pathlib import Path
import time
import sys

from .core import BlinkDetector, Calibration, Smoother, median_point, expand_horizontal
from .tracking import Tracker
from .enhancements import Preferences, calibration_error, fit_head
from .input_control import Desktop

CALIBRATION = Path.home() / ".gazecontrol-calibration.json"
SETTINGS = Path.home() / ".gazecontrol-settings.json"
TARGETS = ((0.1, 0.1), (0.5, 0.1), (0.9, 0.1), (0.9, 0.5),
           (0.9, 0.9), (0.5, 0.9), (0.1, 0.9), (0.1, 0.5), (0.5, 0.5))
HEAD_PROMPTS = ("Head straight", "Turn head slightly left", "Turn head slightly right",
                "Tilt head slightly up", "Tilt head slightly down")
GESTURES = ("left click", "double click", "right click", "drag toggle")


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
        # Lower levels reduce jitter while preserving the full calibrated range.
        alphas = (0.035, 0.055, 0.08, 0.12, 0.18)
        prefs = Preferences.load(SETTINGS)
        sensitivity = prefs.speed
        reach_gains = (1.0, 1.3, 1.8, 2.3, 3.0)
        left_reach, right_reach = prefs.left, prefs.right
        gesture = prefs.gesture
        head_samples = None

        def save_preferences():
            try:
                Preferences(sensitivity, left_reach, right_reach, gesture).save(SETTINGS)
            except OSError as exc:
                print(f"Could not save settings: {exc}", file=sys.stderr)
        smooth = Smoother(alphas[sensitivity - 1], deadzone=0.004)
        blink = BlinkDetector()
        enabled = False
        calibrating = False
        scrolling = False
        samples = []
        recent = deque(maxlen=15)
        recent_head = deque(maxlen=15)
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
                if not enabled:
                    desktop.release_drag()
                message = "Control enabled" if enabled else "Control paused"
            if result is None:
                recent.clear()
                recent_head.clear()
                smooth.reset()
                blink.reset()
                desktop.release_drag()
                if enabled and now - last_face > 0.7:
                    enabled = False
                    message = "Face lost. Press F8 to resume"
            else:
                last_face = now
                gaze, openness, pose = result
                if openness >= blink.threshold:
                    recent.append(gaze)
                    if pose is not None:
                        recent_head.append(pose)
                    else:
                        recent_head.clear()
                else:
                    recent.clear()
                    recent_head.clear()
                if enabled and not calibrating and calibration is not None:
                    # Keep the pointer fixed while eyes are closed for a click.
                    clicked = blink.update(openness, now) if not scrolling else False
                    if openness >= blink.threshold:
                        x, y = calibration.map(gaze, pose)
                        x = expand_horizontal(x, reach_gains[left_reach], reach_gains[right_reach])
                        x, y = smooth.update((x, y))
                        # F8 pauses control; F9 stops the application globally.
                        px = round(x * (width - 1))
                        py = round(y * (height - 1))
                        if scrolling:
                            desktop.release_drag()
                            blink.reset()
                            if now - last_scroll > 0.18 and (y < 0.2 or y > 0.8):
                                desktop.scroll(1 if y < 0.2 else -1)
                                last_scroll = now
                        else:
                            if not clicked:
                                desktop.move(px, py)
                            if clicked:
                                desktop.gesture(gesture)
            status = "ACTIVE" if enabled else "PAUSED"
            if scrolling:
                status += " SCROLL"
            lines = [status + (" | face detected" if result else " | no face"),
                     "C: calibrate  F8: toggle  S: scroll  F9/Q: stop",
                     "Hold both eyes closed briefly to click",
                     f"Speed {sensitivity}/5 | - lower, + higher",
                     f"Reach L:{left_reach+1}/5 R:{right_reach+1}/5 | L/R adjust",
                     f"Gesture: {GESTURES[gesture]} | G changes mode", message]
            for i, line in enumerate(lines):
                cv2.putText(frame, line, (12, 28 + i * 26), cv2.FONT_HERSHEY_SIMPLEX,
                            0.55, (70, 255, 90), 2, cv2.LINE_AA)
            cv2.imshow(preview, frame)
            if cv2.getWindowProperty(preview, cv2.WND_PROP_VISIBLE) < 1:
                break
            if calibrating:
                canvas = np.zeros((height, width, 3), dtype=np.uint8)
                if head_samples is not None:
                    tx, ty = 0.5, 0.5
                    prompt = f"Look at dot. {HEAD_PROMPTS[len(head_samples)]}. SPACE; K skips."
                else:
                    tx, ty = TARGETS[len(samples)]
                    prompt = f"Look at dot, then SPACE ({len(samples)+1}/{len(TARGETS)}). Esc cancels."
                cv2.circle(canvas, (round(tx * width), round(ty * height)), 14, (0, 220, 255), -1)
                cv2.putText(canvas, prompt, (20, max(35, height // 2 - 40)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.imshow(calwin, canvas)
            key = cv2.waitKey(10) & 0xff
            if key in (ord("q"), ord("Q")):
                break
            if key == 27 and calibrating:
                calibrating = False
                head_samples = None
                cv2.destroyWindow(calwin)
            elif key in (ord("k"), ord("K")) and calibrating and head_samples is not None:
                head_samples = None
                calibrating = False
                message = "Gaze calibration saved. Press F8."
                cv2.destroyWindow(calwin)
            elif key in (ord("c"), ord("C")) and not calibrating:
                enabled = False
                desktop.release_drag()
                calibrating = True
                samples = []
                head_samples = None
                recent.clear()
                recent_head.clear()
                cv2.namedWindow(calwin, cv2.WINDOW_NORMAL)
                cv2.setWindowProperty(calwin, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
            elif key == 32 and calibrating and len(recent) >= 8:
                if head_samples is not None:
                    if len(recent_head) < 8:
                        message = "Head pose unavailable. Try again or press K to skip."
                        continue
                    pose_sample = median_point(recent_head)
                    head_samples.append((pose_sample, calibration.map(median_point(recent))))
                    if len(head_samples) == len(HEAD_PROMPTS):
                        try:
                            calibration.head = fit_head(head_samples)
                            calibration.save(CALIBRATION)
                            message = "Gaze and head calibration saved. Press F8."
                        except (ValueError, OSError) as exc:
                            calibration.head = None
                            message = "Head calibration skipped. Press F8."
                            print(exc, file=sys.stderr)
                        head_samples = None
                        calibrating = False
                        cv2.destroyWindow(calwin)
                else:
                    samples.append((median_point(recent), TARGETS[len(samples)]))
                    if len(samples) == len(TARGETS):
                        try:
                            quality = calibration_error(samples, Calibration.fit)
                            if quality > 0.22:
                                raise ValueError(f"Calibration error {quality:.2f}; retry with better lighting.")
                            fitted = Calibration.fit(samples)
                            fitted.save(CALIBRATION)
                            calibration = fitted
                            head_samples = []
                            message = "Look at center and follow head prompts, or K to skip."
                        except (ValueError, OSError) as exc:
                            message = "Calibration inaccurate. Press C to retry."
                            print(exc, file=sys.stderr)
                            calibrating = False
                            cv2.destroyWindow(calwin)
                recent.clear()
                recent_head.clear()
            elif key in (ord("g"), ord("G")) and not calibrating:
                desktop.release_drag()
                gesture = (gesture + 1) % len(GESTURES)
                message = f"Gesture set to {GESTURES[gesture]}"
                save_preferences()
            elif key in (ord("l"), ord("L"), ord("r"), ord("R")) and not calibrating:
                if key in (ord("l"), ord("L")):
                    left_reach = (left_reach + 1) % len(reach_gains)
                    message = f"Left reach set to {left_reach+1}/5"
                else:
                    right_reach = (right_reach + 1) % len(reach_gains)
                    message = f"Right reach set to {right_reach+1}/5"
                smooth.reset()
                save_preferences()
            elif key in (ord("-"), ord("+"), ord("=")) and not calibrating:
                sensitivity = max(1, min(5, sensitivity + (-1 if key == ord("-") else 1)))
                smooth.alpha = alphas[sensitivity - 1]
                message = f"Sensitivity set to {sensitivity}/5"
                save_preferences()
            elif key in (ord("s"), ord("S")) and not calibrating:
                scrolling = not scrolling
                desktop.release_drag()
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
