"""Desktop input with global pause/stop shortcuts and safe drag release."""
import threading


class Desktop:
    def __init__(self):
        from pynput import keyboard, mouse
        self.mouse_module = mouse
        self.mouse = mouse.Controller()
        self.stop = threading.Event()
        self.toggle = threading.Event()
        self.dragging = False

        def on_press(key):
            if key == keyboard.Key.f9:
                self.stop.set()
            elif key == keyboard.Key.f8:
                self.toggle.set()

        self.listener = keyboard.Listener(on_press=on_press)
        self.listener.start()

    def move(self, x, y):
        self.mouse.position = (int(x), int(y))

    def gesture(self, mode):
        left = self.mouse_module.Button.left
        if mode == 3:
            if self.dragging:
                self.release_drag()
            else:
                self.mouse.press(left)
                self.dragging = True
        elif mode == 2:
            self.mouse.click(self.mouse_module.Button.right)
        else:
            self.mouse.click(left, 2 if mode == 1 else 1)

    def release_drag(self):
        if self.dragging:
            try:
                self.mouse.release(self.mouse_module.Button.left)
            finally:
                self.dragging = False

    def scroll(self, amount):
        self.mouse.scroll(0, int(amount))

    def close(self):
        try:
            self.release_drag()
        finally:
            self.listener.stop()
