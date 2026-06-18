"""
Microphone capture + voice-activity endpointing (pure Python, no compiler).

Whisper is not a true streaming model, so we do "pseudo-streaming":
capture audio continuously, detect when a phrase starts and ends using an
energy-based voice detector that adapts to your background noise, and emit
each finished phrase as soon as you pause. Low latency, full-phrase accuracy.

Usage:
    segmenter = MicSegmenter()
    for phrase_f32 in segmenter.phrases(stop_event):
        text = engine.transcribe(phrase_f32)
"""
from __future__ import annotations

import collections
import math
import queue

import numpy as np
import sounddevice as sd

import config


def _resample(x: np.ndarray, sr_in: int, sr_out: int = 16000) -> np.ndarray:
    """Resample mono float32 audio to sr_out. Uses scipy if available
    (best quality), else falls back to linear interpolation."""
    if sr_in == sr_out or len(x) == 0:
        return x.astype(np.float32)
    try:
        from scipy.signal import resample_poly

        g = math.gcd(sr_out, sr_in)
        return resample_poly(x, sr_out // g, sr_in // g).astype(np.float32)
    except Exception:  # noqa: BLE001
        n_out = int(round(len(x) * sr_out / sr_in))
        xp = np.linspace(0.0, 1.0, num=len(x), endpoint=False)
        fp = np.linspace(0.0, 1.0, num=n_out, endpoint=False)
        return np.interp(fp, xp, x).astype(np.float32)


FRAME_MS = 30
FRAME_SAMPLES = config.SAMPLE_RATE * FRAME_MS // 1000
SILENCE_FRAMES = max(1, config.SILENCE_MS // FRAME_MS)
MAX_FRAMES = max(1, (config.MAX_PHRASE_SEC * 1000) // FRAME_MS)
MIN_FRAMES = max(1, config.MIN_PHRASE_MS // FRAME_MS)


def _rms(frame_f32: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(frame_f32))) + 1e-9)


class _EnergyVad:
    """Adaptive energy gate. Tracks a slow noise floor from quiet frames and
    flags speech when a frame is clearly louder than that floor."""

    def __init__(self) -> None:
        self.noise = config.NOISE_FLOOR_MIN
        self.mult = config.SPEECH_SENSITIVITY

    def is_speech(self, frame_f32: np.ndarray) -> bool:
        level = _rms(frame_f32)
        threshold = max(config.NOISE_FLOOR_MIN, self.noise * self.mult)
        speech = level > threshold
        if not speech:
            # adapt the noise floor slowly toward ambient level
            self.noise = 0.95 * self.noise + 0.05 * level
        return speech


class MicSegmenter:
    def __init__(self) -> None:
        self._q: "queue.Queue[np.ndarray]" = queue.Queue()
        self._cap_rate = config.SAMPLE_RATE
        self.level = 0.0  # latest RMS (0..~0.2), read by the overlay UI

    def _callback(self, indata, frames, time_info, status):  # noqa: ANN001
        if status:
            print(f"[audio] {status}")
        # downmix whatever channel count the device gave us to mono,
        # then resample from the capture rate to 16 kHz for Whisper.
        if indata.ndim > 1 and indata.shape[1] > 1:
            mono = indata.mean(axis=1).astype(np.float32)
        else:
            mono = indata.reshape(-1).astype(np.float32)
        self._q.put(_resample(mono, self._cap_rate, config.SAMPLE_RATE))

    @staticmethod
    def _candidate_devices():
        """Ordered list of device indices to try.

        If MIC_DEVICE is set, just use it. Otherwise prefer the WASAPI backend
        (the WASAPI default input first, then every WASAPI input device),
        because the raw PortAudio default often lands on MME (silence) or
        WDM-KS (fails to start) on Windows. PortAudio's own default is the
        last resort.
        """
        if config.MIC_DEVICE is not None:
            return [config.MIC_DEVICE]

        cands = []
        try:
            apis = sd.query_hostapis()
            devices = sd.query_devices()
            for idx, api in enumerate(apis):
                if "wasapi" not in api["name"].lower():
                    continue
                d = api.get("default_input_device", -1)
                if d is not None and d >= 0:
                    cands.append(d)
                for di, dev in enumerate(devices):
                    if dev.get("hostapi") == idx and dev.get("max_input_channels", 0) > 0:
                        cands.append(di)
        except Exception:  # noqa: BLE001
            pass
        cands.append(None)  # PortAudio default, last resort

        seen, out = set(), []
        for c in cands:
            if c in seen:
                continue
            seen.add(c)
            out.append(c)
        return out

    def _open_stream(self):
        """Open AND START a mic stream, trying candidate devices and
        channel/rate combos until one actually starts. Returns the started
        InputStream (caller is responsible for stopping/closing it)."""
        last_err = None
        for dev in self._candidate_devices():
            try:
                info = sd.query_devices(dev, "input")
                name = info.get("name", "?")
                max_ch = max(1, int(info.get("max_input_channels", 1)))
                native = int(info.get("default_samplerate") or config.SAMPLE_RATE)
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                continue

            rates = [config.CAPTURE_SAMPLE_RATE] if config.CAPTURE_SAMPLE_RATE else []
            rates += [native, 48000, 44100, 16000]
            rates = [r for r in dict.fromkeys(rates) if r]
            channels = [c for c in dict.fromkeys([1, 2, max_ch]) if c <= max_ch]

            for ch in channels:
                for rate in rates:
                    stream = None
                    try:
                        stream = sd.InputStream(
                            samplerate=rate, channels=ch, dtype="float32",
                            blocksize=rate // 10, device=dev,
                            callback=self._callback,
                        )
                        stream.start()  # this is what actually validates it
                        self._cap_rate = rate
                        print(f"[audio] using: {name}")
                        print(f"[audio] {ch}ch @ {rate} Hz -> mono @ {config.SAMPLE_RATE} Hz")
                        return stream
                    except Exception as exc:  # noqa: BLE001
                        last_err = exc
                        if stream is not None:
                            try:
                                stream.close()
                            except Exception:  # noqa: BLE001
                                pass
        raise RuntimeError(f"Could not start any microphone. Last error: {last_err}")

    def _frames(self, stop_event):
        """Yield fixed-size 30 ms float32 frames from the mic queue."""
        buf = np.empty(0, dtype=np.float32)
        while not stop_event.is_set():
            try:
                buf = np.concatenate([buf, self._q.get(timeout=0.1)])
            except queue.Empty:
                continue
            while len(buf) >= FRAME_SAMPLES:
                yield buf[:FRAME_SAMPLES]
                buf = buf[FRAME_SAMPLES:]

    def phrases(self, stop_event):
        """Generator of finished phrases as float32 numpy arrays."""
        vad = _EnergyVad()
        # Open + start the mic (already started by _open_stream).
        stream = self._open_stream()
        triggered = False
        voiced: list[np.ndarray] = []
        ring = collections.deque(maxlen=SILENCE_FRAMES)
        preroll = collections.deque(maxlen=5)  # avoid clipping first syllable

        try:
            for frame in self._frames(stop_event):
                self.level = _rms(frame)  # expose live level for the overlay
                is_speech = vad.is_speech(frame)

                if not triggered:
                    preroll.append(frame)
                    if is_speech:
                        triggered = True
                        voiced = list(preroll)
                        ring.clear()
                else:
                    voiced.append(frame)
                    ring.append(is_speech)
                    silent_run = len(ring) == ring.maxlen and not any(ring)
                    too_long = len(voiced) >= MAX_FRAMES
                    if silent_run or too_long:
                        if len(voiced) >= MIN_FRAMES:
                            yield np.concatenate(voiced)
                        triggered = False
                        voiced = []
                        preroll.clear()
                        ring.clear()

            if triggered and len(voiced) >= MIN_FRAMES:
                yield np.concatenate(voiced)
        finally:
            try:
                stream.stop()
                stream.close()
            except Exception:  # noqa: BLE001
                pass


def list_devices() -> str:
    return str(sd.query_devices())
