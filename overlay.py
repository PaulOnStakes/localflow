"""
Whispr-Flow-style floating overlay.

A frameless, always-on-top black pill anchored at the bottom-center of the
screen, showing a centered equalizer that reacts to your live mic level. It is
only visible while dictation is active, and briefly shows the text you just
dictated above the pill. It does not steal keyboard focus, so dictated text
still goes to your active app.

Threading: Tk owns the main thread. Call run() from the main thread; push
transcribed text from worker threads via post(); the overlay reads the live
mic level through the level_getter callback and the listening state via the
threading.Event you pass in.
"""
from __future__ import annotations

import math
import queue
import random
import time

import config

KEY = "#010203"  # color treated as fully transparent (click-through) on Windows


class Overlay:
    def __init__(self) -> None:
        self._queue: "queue.Queue[str]" = queue.Queue()
        self._level_getter = lambda: 0.0
        self._listening = None
        self._on_close = lambda: None

        self._bars = [0.0] * 20       # smoothed bar heights (0..1)
        self._phase = 0.0             # drives the pulse/shimmer animation
        self._shown = True            # whether the window is currently visible
        self._quit_requested = False  # set by the quit hotkey (other thread)
        self._recent_text = ""
        self._text_until = 0.0        # epoch time to keep the text bubble visible

        self._root = None
        self._canvas = None
        self._W = config.OVERLAY_WIDTH
        self._H = 120
        self._pill_h = 50

    # -- public API ---------------------------------------------------------
    def post(self, text: str) -> None:
        self._queue.put(text)

    def request_quit(self) -> None:
        """Ask the overlay to close from another thread (e.g. quit hotkey)."""
        self._quit_requested = True

    # -- internals ----------------------------------------------------------
    def _round_rect(self, x1, y1, x2, y2, r, **kw):
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self._canvas.create_polygon(pts, smooth=True, **kw)

    def _drain(self) -> None:
        try:
            while True:
                text = self._queue.get_nowait()
                if text:
                    self._recent_text = text
                    self._text_until = time.time() + config.OVERLAY_TEXT_SECONDS
        except queue.Empty:
            pass

    def _no_activate(self) -> None:
        """Best-effort: stop the window stealing focus when shown (Windows)."""
        try:
            import ctypes

            GWL_EXSTYLE = -20
            WS_EX_NOACTIVATE = 0x08000000
            WS_EX_TOOLWINDOW = 0x00000080
            hwnd = ctypes.windll.user32.GetParent(self._root.winfo_id())
            if not hwnd:
                hwnd = self._root.winfo_id()
            cur = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ctypes.windll.user32.SetWindowLongW(
                hwnd, GWL_EXSTYLE, cur | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
            )
        except Exception:  # noqa: BLE001
            pass

    def _tick(self) -> None:
        if self._quit_requested:
            self._quit()
            return

        self._drain()
        listening = bool(self._listening and self._listening.is_set())

        # Only show the pill while listening; hide it completely when paused.
        if listening and not self._shown:
            self._root.deiconify()
            self._shown = True
        elif not listening and self._shown:
            self._root.withdraw()
            self._shown = False
        if not self._shown:
            self._root.after(80, self._tick)
            return

        level = float(self._level_getter())
        amp = max(0.0, min(1.0, level * config.OVERLAY_BAR_GAIN))
        self._phase += 0.18

        # Bars react to mic level; a faint shimmer keeps them alive between words.
        n = len(self._bars)
        for i in range(n):
            center = 1.0 - abs(i - (n - 1) / 2) / (n / 2)
            shimmer = 0.10 + 0.05 * math.sin(self._phase + i * 0.5)
            target = max(shimmer, amp * (0.35 + 0.65 * center) * random.uniform(0.7, 1.0))
            self._bars[i] += (target - self._bars[i]) * 0.3

        self._render()
        self._root.after(33, self._tick)  # ~30 fps

    def _render(self) -> None:
        c = self._canvas
        c.delete("all")
        W, H, ph = self._W, self._H, self._pill_h

        py1, py2 = H - ph - 8, H - 8
        pw = config.OVERLAY_PILL_WIDTH
        px1, px2 = (W - pw) / 2, (W + pw) / 2
        midy = (py1 + py2) / 2

        # --- recent-text bubble (above the pill) ---------------------------
        if self._recent_text and time.time() < self._text_until:
            txt = self._recent_text
            if len(txt) > 70:
                txt = "…" + txt[-69:]
            bw = min(W - 16, 7 * len(txt) + 28)
            bx1 = (W - bw) / 2
            self._round_rect(bx1, 4, bx1 + bw, 40, 18,
                             fill="#1a2030", outline="#2c3550")
            c.create_text(W / 2, 22, text=txt, fill="#eef1f7",
                          font=("Segoe UI", 10))

        # --- the pill (minimal, near-black, like the Whispr Flow icon) -----
        self._round_rect(px1 + 1, py1 + 2, px2 + 1, py2 + 2, ph / 2,
                         fill="#000000", outline="")            # soft shadow
        self._round_rect(px1, py1, px2, py2, ph / 2,
                         fill="#0b0b0d", outline="#26262b")      # body

        # --- centered equalizer bars ---------------------------------------
        n = len(self._bars)
        pad = 20
        area_x1, area_x2 = px1 + pad, px2 - pad
        step = (area_x2 - area_x1) / n
        bw = step * 0.5
        max_h = ph * 0.55
        for i, h in enumerate(self._bars):
            x = area_x1 + i * step + (step - bw) / 2
            bh = max(bw, h * max_h)
            self._round_rect(x, midy - bh / 2, x + bw, midy + bh / 2,
                             bw / 2, fill=config.OVERLAY_ACCENT, outline="")

    # -- run ----------------------------------------------------------------
    def run(self, level_getter, listening, on_close) -> None:
        import tkinter as tk

        self._level_getter = level_getter
        self._listening = listening
        self._on_close = on_close

        root = tk.Tk()
        self._root = root
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        try:
            root.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        root.config(bg=KEY)

        sw = root.winfo_screenwidth()
        sh = root.winfo_screenheight()
        x = (sw - self._W) // 2
        y = sh - self._H - config.OVERLAY_BOTTOM_MARGIN
        root.geometry(f"{self._W}x{self._H}+{x}+{y}")

        self._canvas = tk.Canvas(root, width=self._W, height=self._H,
                                 bg=KEY, highlightthickness=0)
        self._canvas.pack()

        # Esc closes the whole app (works while the pill is visible)
        root.bind("<Escape>", lambda e: self._quit())
        root.protocol("WM_DELETE_WINDOW", self._quit)

        # Start hidden unless we're already listening (avoids a startup flash).
        if not (self._listening and self._listening.is_set()):
            root.withdraw()
            self._shown = False

        root.after(50, self._no_activate)
        root.after(33, self._tick)
        root.mainloop()

    def _quit(self) -> None:
        self._on_close()
        if self._root:
            self._root.destroy()
