"""
Output sink: type transcribed text into whatever window currently has focus.
(The on-screen UI lives in overlay.py.)
"""
from __future__ import annotations

import config


class Typer:
    """Types text into whatever window currently has focus."""

    def __init__(self) -> None:
        from pynput.keyboard import Controller

        self._kb = Controller()

    def emit(self, text: str) -> None:
        if not text:
            return
        if config.ADD_TRAILING_SPACE:
            text = text + " "
        self._kb.type(text)
