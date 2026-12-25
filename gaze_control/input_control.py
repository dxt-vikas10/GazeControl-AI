"""Desktop input with global stop and pause shortcuts."""
import threading


class Desktop:
    def __init__(self):
        from pynput import keyboard, mouse
        self.mouse_module = mouse
        self.mouse = mouse.Controller()
        self.stop = threading.Event()
        self.toggle = threading.Event()

        def on_press(key):
            if key == keyboard.Key.f9:
                self.stop.set()
            elif key == keyboard.Key.f8:
                self.toggle.set()

        self.listener = keyboard.Listener(on_press=on_press)
        self.listener.start()

    def move(self, x, y):
        self.mouse.position = (int(x), int(y))

    def click(self):
        self.mouse.click(self.mouse_module.Button.left)

    def scroll(self, amount):
        self.mouse.scroll(0, int(amount))

    def close(self):
        self.listener.stop()
