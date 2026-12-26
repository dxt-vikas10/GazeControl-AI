"""Camera preview and safe, opt-in hand-controlled desktop pointer."""
import time
from .hand import (HandTracker, PointerFilter, PinchGestures, map_tip,
                   pose_command, HoldCommand, TrackingGrace)
from .enhancements import Preferences
from .app import SETTINGS
from .input_control import Desktop
from .app import screen_size

CONNECTIONS = ((0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
               (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),(15,16),
               (13,17),(0,17),(17,18),(18,19),(19,20))


def run_hand(camera_index=0):
    import cv2
    width, height = screen_size()
    cap = cv2.VideoCapture(camera_index)
    tracker = desktop = None
    try:
        if not cap.isOpened():
            raise RuntimeError("Cannot open webcam. Check camera permissions.")
        tracker = HandTracker()
        desktop = Desktop()
        prefs = Preferences.load(SETTINGS)
        smoother, pinches = PointerFilter(prefs.speed), PinchGestures()
        commands, tracking = HoldCommand(), TrackingGrace()
        adjusting = False
        adjust_y = None
        enabled = False
        scrolling = False
        scroll_y = None
        read_failure_since = None
        window = "GazeControl AI - Hand control"
        cv2.namedWindow(window, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window, 800, 600)
        button = {"bounds": None, "clicked": False}

        def on_mouse(event, x, y, flags, param):
            bounds = button["bounds"]
            if event == cv2.EVENT_LBUTTONDOWN and bounds:
                x1, y1, x2, y2 = bounds
                if x1 <= x <= x2 and y1 <= y <= y2:
                    button["clicked"] = True

        cv2.setMouseCallback(window, on_mouse)

        def pause():
            nonlocal enabled, scroll_y, adjusting, adjust_y
            enabled = False
            desktop.release_drag()
            smoother.reset()
            pinches.reset()
            scroll_y = None
            adjusting = False
            adjust_y = None
            commands.reset()

        while not desktop.stop.is_set():
            ok, frame = cap.read()
            if not ok or frame is None:
                now = time.monotonic()
                if read_failure_since is None:
                    read_failure_since = now
                pause()
                if now - read_failure_since > 2:
                    raise RuntimeError("Webcam disconnected. Reconnect it and restart the app.")
                time.sleep(0.05)
                continue
            read_failure_since = None
            frame = cv2.flip(frame, 1)
            result = tracker.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            now = time.monotonic()
            if desktop.toggle.is_set() or button["clicked"]:
                desktop.toggle.clear()
                button["clicked"] = False
                if enabled:
                    pause()
                elif result is not None:
                    enabled = True
                    smoother.reset()
                    pinches.reset()
            lost = tracking.update(result is not None, now)
            if result is None:
                # Freeze during brief occlusion and release any held button immediately.
                desktop.release_drag()
                pinches.reset()
                commands.reset()
                scroll_y = adjust_y = None
                if lost:
                    pause()
            else:
                tip, index_ratio, middle_ratio, points = result
                h, w = frame.shape[:2]
                xy = [(round(x*w), round(y*h)) for x, y in points]
                for a, b in CONNECTIONS:
                    cv2.line(frame, xy[a], xy[b], (90, 200, 100), 1)
                cv2.circle(frame, xy[8], 7, (0, 220, 255), -1)
                if enabled:
                    pose = pose_command(points)
                    command = commands.update(pose, now)
                    if command:
                        desktop.release_drag()
                        pinches.reset()
                        scroll_y = adjust_y = None
                        if command == "scroll" and not adjusting:
                            scrolling = not scrolling
                        elif command == "sensitivity":
                            adjusting = not adjusting
                        smoother.reset()
                    if adjusting:
                        if adjust_y is None:
                            adjust_y = tip[1]
                        delta = adjust_y - tip[1]
                        if abs(delta) >= 0.08:
                            prefs.speed = max(1, min(5, prefs.speed + (1 if delta > 0 else -1)))
                            smoother.speed = prefs.speed
                            adjust_y = tip[1]
                            try:
                                prefs.save(SETTINGS)
                            except OSError:
                                pass
                    elif pose:
                        # Hold command poses without moving or clicking.
                        desktop.release_drag()
                        pinches.reset()
                        scroll_y = None
                    elif scrolling:
                        pinches.reset()
                        action = None
                        desktop.release_drag()
                        if scroll_y is None:
                            scroll_y = tip[1]
                        delta = scroll_y - tip[1]
                        if abs(delta) > 0.035:
                            desktop.scroll(max(-3, min(3, round(delta / 0.035))))
                            scroll_y = tip[1]
                    else:
                        adjust_y = None
                        action = pinches.update(index_ratio, middle_ratio, now)
                        # Freeze during pinch onset so a click lands at the intended point.
                        if action == "release":
                            desktop.release_drag()
                        elif action in ("left", "right"):
                            desktop.gesture(0 if action == "left" else 2)
                        elif action == "drag":
                            desktop.gesture(3)
                        elif action != "pinch" and (pinches.kind is None or pinches.drag):
                            x, y = smoother.update(map_tip(tip), now)
                            desktop.move(round(x*(width-1)), round(y*(height-1)))
            lines = ["HAND ACTIVE" if enabled else "HAND PAUSED",
                     "Click button to start/pause | F8 optional | F9 stop",
                     "Open palm 0.9s: scroll | 3 fingers 0.9s: sensitivity",
                     "Index: move | Thumb+index: click / hold drag",
                     "Thumb+middle: right click",
                     "Hand detected" if result is not None else "Show hand to camera"]
            lines.append(f"Speed {prefs.speed}/5 | " + ("ADJUST: move up/down" if adjusting else "SCROLL" if scrolling else "POINTER"))
            for i, line in enumerate(lines):
                cv2.putText(frame, line, (12, 25+i*25), cv2.FONT_HERSHEY_SIMPLEX,
                            0.55, (70,255,90), 2, cv2.LINE_AA)
            h, w = frame.shape[:2]
            x1, y1, x2, y2 = 12, max(0, h-52), min(w-8, 220), h-10
            button["bounds"] = (x1, y1, x2, y2)
            color = (45, 75, 175) if enabled else (65, 125, 45)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, -1)
            cv2.putText(frame, "Pause control" if enabled else "Start control",
                        (x1+10, y2-12), cv2.FONT_HERSHEY_SIMPLEX, 0.65,
                        (255, 255, 255), 2, cv2.LINE_AA)
            cv2.imshow(window, frame)
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
            key = cv2.waitKey(10) & 0xff
            if key in (ord('q'), ord('Q')):
                break
            if key in (ord('s'), ord('S')):
                scrolling = not scrolling
                desktop.release_drag()
                pinches.reset()
                scroll_y = None
        return 0
    except cv2.error as exc:
        raise RuntimeError(f"Hand camera processing failed: {exc}") from exc
    finally:
        cap.release()
        if tracker is not None:
            tracker.close()
        if desktop is not None:
            desktop.close()
        cv2.destroyAllWindows()
