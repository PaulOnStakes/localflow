"""
Transcription engines.

Two interchangeable backends, both exposing `transcribe(audio_f32) -> str`:

  * WhisperCppServerEngine - sends audio to a local whisper.cpp server built
    with Vulkan, so inference runs on your Radeon GPU. Fast + accurate.
  * FasterWhisperEngine    - runs faster-whisper on the CPU. No server needed.

`build_engine()` reads config.py and returns the right one.
"""
from __future__ import annotations

import io
import wave
import numpy as np

import config


def _f32_to_wav_bytes(audio_f32: np.ndarray, sample_rate: int) -> bytes:
    """Pack mono float32 [-1, 1] audio into 16-bit PCM WAV bytes."""
    clipped = np.clip(audio_f32, -1.0, 1.0)
    pcm16 = (clipped * 32767.0).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())
    return buf.getvalue()


class WhisperCppServerEngine:
    """Client for the whisper.cpp HTTP server (`whisper-server`)."""

    def __init__(self) -> None:
        import requests  # local import so faster-only users need not install it

        self._requests = requests
        self.url = config.SERVER_URL.rstrip("/") + "/inference"
        self.language = config.SERVER_LANGUAGE

    def healthcheck(self) -> None:
        """Raise a friendly error if the server isn't reachable."""
        try:
            self._requests.get(config.SERVER_URL, timeout=2)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                f"Cannot reach the whisper.cpp server at {config.SERVER_URL}.\n"
                "Start it first with:  scripts\\run_server.ps1\n"
                "(or set ENGINE = 'faster' in config.py to use the CPU engine)"
            ) from exc

    def transcribe(self, audio_f32: np.ndarray) -> str:
        wav_bytes = _f32_to_wav_bytes(audio_f32, config.SAMPLE_RATE)
        files = {"file": ("audio.wav", wav_bytes, "audio/wav")}
        data = {
            "temperature": "0.0",
            "response_format": "json",
            "language": self.language,
        }
        resp = self._requests.post(self.url, files=files, data=data, timeout=60)
        resp.raise_for_status()
        try:
            return (resp.json().get("text") or "").strip()
        except ValueError:
            return resp.text.strip()


class FasterWhisperEngine:
    """In-process CPU engine via faster-whisper."""

    def __init__(self) -> None:
        from faster_whisper import WhisperModel

        print(f"[engine] loading faster-whisper '{config.FASTER_MODEL}' "
              f"on {config.FASTER_DEVICE} ({config.FASTER_COMPUTE_TYPE})...")
        self.model = WhisperModel(
            config.FASTER_MODEL,
            device=config.FASTER_DEVICE,
            compute_type=config.FASTER_COMPUTE_TYPE,
        )
        self.language = config.FASTER_LANGUAGE
        print("[engine] model ready.")

    def healthcheck(self) -> None:
        return None

    def transcribe(self, audio_f32: np.ndarray) -> str:
        segments, _ = self.model.transcribe(
            audio_f32.astype(np.float32),
            language=self.language,
            beam_size=5,
            vad_filter=False,  # we already do VAD upstream
        )
        return " ".join(seg.text.strip() for seg in segments).strip()


def build_engine():
    """Return the engine selected in config.py, after a healthcheck."""
    if config.ENGINE == "server":
        engine = WhisperCppServerEngine()
    elif config.ENGINE == "faster":
        engine = FasterWhisperEngine()
    else:
        raise ValueError(f"Unknown ENGINE '{config.ENGINE}' in config.py")
    engine.healthcheck()
    return engine
