"""Desktop launcher for camera selection and local control preferences."""
from .app import CALIBRATION, SETTINGS, GESTURES
from .enhancements import Preferences


def launch():
    import tkinter as tk
    from tkinter import ttk, messagebox
    root = tk.Tk()
    root.title("GazeControl AI")
    root.resizable(False, False)
    frame = ttk.Frame(root, padding=20)
    frame.grid(sticky="nsew")
    ttk.Label(frame, text="GazeControl AI", font=("TkDefaultFont", 16, "bold")).grid(sticky="w")
    ttk.Label(frame, text="Camera processing stays on this computer.").grid(sticky="w", pady=6)
    camera = tk.StringVar(value="0")
    ttk.Label(frame, text="Camera index").grid(sticky="w")
    ttk.Spinbox(frame, from_=0, to=10, textvariable=camera, width=8).grid(sticky="ew", pady=3)
    control = tk.StringVar(value="Hand (finger)")
    ttk.Label(frame, text="Control mode").grid(sticky="w")
    ttk.Combobox(frame, textvariable=control, values=("Hand (finger)", "Eye (gaze)"), state="readonly").grid(sticky="ew", pady=3)
    prefs = Preferences.load(SETTINGS)
    speed = tk.StringVar(value=str(prefs.speed))
    left = tk.StringVar(value=str(prefs.left + 1))
    right = tk.StringVar(value=str(prefs.right + 1))
    mode = tk.StringVar(value=GESTURES[prefs.gesture])
    for label, var in (("Speed (1 slow – 5 fast)", speed),
                       ("Left reach (1–5)", left), ("Right reach (1–5)", right)):
        ttk.Label(frame, text=label).grid(sticky="w")
        ttk.Spinbox(frame, from_=1, to=5, textvariable=var, width=8,
                    state="readonly").grid(sticky="ew", pady=3)
    ttk.Label(frame, text="Blink action").grid(sticky="w")
    ttk.Combobox(frame, textvariable=mode, values=GESTURES, state="readonly").grid(sticky="ew", pady=3)
    selected = []

    def start():
        try:
            index = int(camera.get())
            if not 0 <= index <= 10:
                raise ValueError
            settings = Preferences(int(speed.get()), int(left.get()) - 1,
                                   int(right.get()) - 1, GESTURES.index(mode.get()))
            if not (1 <= settings.speed <= 5 and 0 <= settings.left <= 4 and 0 <= settings.right <= 4):
                raise ValueError
        except ValueError:
            messagebox.showerror("Settings", "Check the camera index and control settings.")
            return
        try:
            settings.save(SETTINGS)
        except OSError as exc:
            messagebox.showwarning("Settings", f"Settings could not be saved: {exc}")
        selected.append((index, control.get() == "Hand (finger)"))
        root.destroy()

    def reset():
        if CALIBRATION.exists() and messagebox.askyesno("Calibration", "Delete saved calibration?"):
            try:
                CALIBRATION.unlink()
            except OSError as exc:
                messagebox.showerror("Calibration", str(exc))

    ttk.Button(frame, text="Start webcam", command=start).grid(sticky="ew", pady=5)
    ttk.Button(frame, text="Reset calibration", command=reset).grid(sticky="ew", pady=5)
    ttk.Label(frame, text="F8 toggles · F9 stops · C calibrates eye mode").grid(sticky="w", pady=6)
    root.mainloop()
    return selected[0] if selected else None
