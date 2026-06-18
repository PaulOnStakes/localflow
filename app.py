"""
LocalFlow — talk into your mic, get text typed wherever your cursor is.

Run:   python app.py
Toggle dictation with the hotkey in config.py (default Ctrl+Alt+Space).
"""
from __future__ import annotations

import threading
import time

import numpy as np

import config
from audio import MicSegmenter
from engine import build_engine
from output import Typer


def _cleanup(text: str) -> str:
    text = " ".join(text.split())
    if config.CAPITALIZE_SENTENCES and text:
        text = text[0].upper() + text[1:]
    return text


def _is_hallucination(text: str, phrase: np.ndarray) -> bool:
    """True if text looks like a Whisper stock hallucination on near-silence.

    Requires BOTH: a known stock phrase, a short segment, AND low volume.
    A deliberately-spoken phrase at normal volume is kept.
    """
    if not config.FILTER_HALLUCINATIONS:
        return False
    secs = len(phrase) / config.SAMPLE_RATE
    if secs > config.HALLUCINATION_MAX_SEC:
        return False
    peak = float(np.abs(phrase).max()) if len(phrase) else 0.0
    if peak >= config.HALLUCINATION_PEAK_MAX:
        return False  # loud enough to be real speech
    norm = text.lower().strip().strip(".!?,… ")
    return norm in {p.lower() for p in config.HALLUCINATION_PHRASES}


class LocalFlow:
    def __init__(self) -> None:
        self.engine = build_engine()
        self.segmenter = MicSegmenter()
        self.typer = Typer() if config.TYPE_INTO_ACTIVE_WINDOW else None

        # On-screen UI: the floating overlay pill (optional).
        self.ui = None
        if config.SHOW_OVERLAY:
            from overlay import Overlay
            self.ui = Overlay()

        self.listening = threading.Event()
        if config.START_LISTENING_ON_LAUNCH:
            self.listening.set()
        self.stop_event = threading.Event()

    # -- hotkey -------------------------------------------------------------
    def _toggle(self) -> None:
        if self.listening.is_set():
            self.listening.clear()
            print("[localflow] paused")
        else:
            self.listening.set()
            print("[localflow] listening")

    def _quit(self) -> None:
        print("[localflow] quitting")
        if self.ui and hasattr(self.ui, "request_quit"):
            self.ui.request_quit()
        self.stop_event.set()

    def _start_hotkey(self) -> None:
        from pynput import keyboard

        listener = keyboard.GlobalHotKeys({
            config.HOTKEY_TOGGLE: self._toggle,
            config.HOTKEY_QUIT: self._quit,
        })
        listener.daemon = True
        listener.start()

    # -- transcription worker ----------------------------------------------
    def _worker(self) -> None:
        for phrase in self.segmenter.phrases(self.stop_event):
            if not self.listening.is_set():
                continue  # paused: discard captured audio
            if config.VERBOSE:
                secs = len(phrase) / config.SAMPLE_RATE
                print(f"[localflow] phrase detected: {secs:.1f}s -> transcribing...")
            try:
                t0 = time.time()
                text = _cleanup(self.engine.transcribe(phrase))
                if config.VERBOSE:
                    print(f"[localflow] transcribed in {time.time() - t0:.1f}s")
            except Exception as exc:  # noqa: BLE001
                print(f"[localflow] transcription error: {exc}")
                continue
            if not text:
                continue
            if _is_hallucination(text, phrase):
                if config.VERBOSE:
                    print(f"[localflow] filtered hallucination: '{text}'")
                continue
            print(f"> {text}")
            if self.typer:
                self.typer.emit(text)
            if self.ui:
                self.ui.post(text)

    # -- run ----------------------------------------------------------------
    def run(self) -> None:
        self._start_hotkey()
        print("=" * 60)
        print(f"LocalFlow ready. Engine: {config.ENGINE}")
        print(f"Toggle dictation: {config.HOTKEY_TOGGLE}")
        print("=" * 60)

        worker = threading.Thread(target=self._worker, daemon=True)
        worker.start()

        if self.ui:
            # Tk owns the main thread; the overlay reads the live mic level and
            # listening state. Esc (while visible) or the quit hotkey stops it.
            self.ui.run(
                level_getter=lambda: self.segmenter.level,
                listening=self.listening,
                on_close=self.stop_event.set,
            )
            self.stop_event.set()
        else:
            try:
                worker.join()
            except KeyboardInterrupt:
                self.stop_event.set()


if __name__ == "__main__":
    LocalFlow().run()
