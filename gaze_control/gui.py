"""Desktop launcher for camera selection and local calibration settings."""
from .app import CALIBRATION


def launch():
    import tkinter as tk
    from tkinter import ttk, messagebox
    root = tk.Tk()
    root.title("GazeControl AI")
    root.resizable(False, False)
    frame = ttk.Frame(root, padding=20)
    frame.grid()
    ttk.Label(frame, text="GazeControl AI", font=("TkDefaultFont", 16, "bold")).grid(sticky="w")
    ttk.Label(frame, text="Camera processing stays on this computer.").grid(sticky="w", pady=6)
    ttk.Label(frame, text="Camera index").grid(sticky="w")
    camera = tk.StringVar(value="0")
    ttk.Spinbox(frame, from_=0, to=10, textvariable=camera, width=6).grid(sticky="w", pady=4)
    selected = []

    def start():
        try:
            index = int(camera.get())
            if not 0 <= index <= 10:
                raise ValueError
        except ValueError:
            messagebox.showerror("Camera", "Enter a camera index from 0 to 10.")
            return
        selected.append(index)
        root.destroy()

    def reset():
        if CALIBRATION.exists() and messagebox.askyesno("Calibration", "Delete saved calibration?"):
            try:
                CALIBRATION.unlink()
            except OSError as exc:
                messagebox.showerror("Calibration", str(exc))

    ttk.Button(frame, text="Start webcam", command=start).grid(sticky="ew", pady=5)
    ttk.Button(frame, text="Reset calibration", command=reset).grid(sticky="ew", pady=5)
    ttk.Label(frame, text="F9 stops control at any time.").grid(sticky="w", pady=6)
    root.mainloop()
    return selected[0] if selected else None
