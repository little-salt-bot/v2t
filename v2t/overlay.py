"""Borderless always-on-top preview window.

Own Tk thread, so the audio and engine threads never touch Tk directly. It never
asks for focus: the window that will receive the text keeps it.
"""

from __future__ import annotations

import queue
import threading
import tkinter as tk


class Overlay:
    def __init__(self, alpha: float = 0.93, width: int = 720, bottom_margin: int = 140) -> None:
        self.alpha = alpha
        self.width = width
        self.bottom_margin = bottom_margin
        self._actions: queue.Queue[tuple[str, str]] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._root: tk.Tk | None = None
        self._label: tk.Label | None = None

    # ---- public, thread safe -----------------------------------------

    def show(self, text: str = "") -> None:
        self._start()
        self._actions.put(("show", text))

    def update(self, text: str) -> None:
        self._actions.put(("update", text))

    def hide(self) -> None:
        self._actions.put(("hide", ""))

    def stop(self) -> None:
        self._actions.put(("quit", ""))
        if self._thread is not None:
            self._thread.join(timeout=1.5)
            self._thread = None

    # ---- Tk thread ---------------------------------------------------

    def _start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        for _ in range(100):  # let the window exist before the first show
            if self._root is not None:
                return
            threading.Event().wait(0.02)

    def _run(self) -> None:
        root = tk.Tk()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        try:
            root.attributes("-alpha", self.alpha)
        except tk.TclError:
            pass
        label = tk.Label(
            root,
            text="",
            font=("Helvetica Neue", 17),
            fg="#f8f8f2",
            bg="#1d1f21",
            justify="left",
            anchor="w",
            wraplength=self.width - 48,
            padx=22,
            pady=14,
        )
        label.pack()
        root.withdraw()
        self._root, self._label = root, label
        root.after(60, self._pump)
        root.mainloop()

    def _pump(self) -> None:
        assert self._root is not None and self._label is not None
        try:
            while True:
                action, payload = self._actions.get_nowait()
                if action == "show":
                    self._label.config(text=payload)
                    self._root.deiconify()
                    self._place()
                elif action == "update":
                    self._label.config(text=payload)
                    self._place()
                elif action == "hide":
                    self._root.withdraw()
                elif action == "quit":
                    self._root.quit()
                    self._root.destroy()
                    self._root = None
                    return
        except queue.Empty:
            pass
        self._root.after(60, self._pump)

    def _place(self) -> None:
        assert self._root is not None
        self._root.update_idletasks()
        screen_w = self._root.winfo_screenwidth()
        screen_h = self._root.winfo_screenheight()
        width = min(self.width, self._root.winfo_reqwidth())
        height = self._root.winfo_reqheight()
        x = max(0, (screen_w - width) // 2)
        y = max(0, screen_h - height - self.bottom_margin)
        self._root.geometry(f"{width}x{height}+{x}+{y}")
