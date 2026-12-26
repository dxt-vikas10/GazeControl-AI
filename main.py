"""GazeControl AI entry point."""
import argparse
import sys


def enable_display_scaling():
    """Use physical screen coordinates for Windows cursor movement."""
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except (AttributeError, OSError):
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except (AttributeError, OSError):
                pass


def main():
    parser = argparse.ArgumentParser(description="Local webcam gaze control")
    parser.add_argument("--check", action="store_true", help="Check startup without opening a camera")
    parser.add_argument("--camera", type=int, help="Launch directly with this camera index")
    parser.add_argument("--hand", action="store_true", help="Use finger control with the selected camera")
    args = parser.parse_args()
    print("GazeControl AI is ready.")
    if args.check:
        return 0
    enable_display_scaling()
    try:
        from gaze_control.app import run
        if args.camera is None:
            from gaze_control.gui import launch
            selection = launch()
            if selection is None:
                return 0
            camera, hand = selection
        else:
            if args.camera < 0:
                parser.error("Camera index must be nonnegative")
            camera = args.camera
            hand = args.hand
        if hand:
            from gaze_control.hand_app import run_hand
            return run_hand(camera)
        return run(camera)
    except (ImportError, RuntimeError, OSError) as exc:
        print(f"GazeControl could not start: {exc}", file=sys.stderr)
        print("Install requirements and check camera/desktop permissions.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
