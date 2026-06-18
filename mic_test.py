"""
Microphone diagnostic. Run this to see exactly what your mic is producing,
so we can set the voice-detection threshold correctly.

    python mic_test.py

Speak normally for a few seconds, then stay quiet. Watch the meter and the
summary it prints at the end.
"""
from __future__ import annotations

import sys
import time

import numpy as np
import sounddevice as sd

import config

DURATION = 12  # seconds


def main() -> None:
    print("=" * 60)
    print("Available input devices:")
    print(sd.query_devices())
    print("=" * 60)
    print(f"config.MIC_DEVICE = {config.MIC_DEVICE}  "
          f"(None = system default)")
    print(f"Requesting {config.SAMPLE_RATE} Hz mono on that device.\n")

    levels: list[float] = []

    def callback(indata, frames, time_info, status):  # noqa: ANN001
        if status:
            print(f"  [stream status] {status}", file=sys.stderr)
        rms = float(np.sqrt(np.mean(np.square(indata[:, 0]))) + 1e-9)
        levels.append(rms)
        bar = "#" * min(60, int(rms * 600))
        print(f"  level {rms:7.4f} |{bar}", flush=True)

    try:
        with sd.InputStream(
            samplerate=config.SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=config.SAMPLE_RATE // 10,
            device=config.MIC_DEVICE,
            callback=callback,
        ):
            print(f"Listening for {DURATION}s — SPEAK NOW, then go quiet...\n")
            time.sleep(DURATION)
    except Exception as exc:  # noqa: BLE001
        print("\n!! Could not open the microphone:")
        print(f"   {type(exc).__name__}: {exc}")
        print("\nTips: pick a different index for MIC_DEVICE in config.py,")
        print("or the device may not support 16000 Hz. Try the system default")
        print("(set MIC_DEVICE = None).")
        return

    if not levels:
        print("\nNo audio frames received at all — wrong device or muted mic.")
        return

    arr = np.array(levels)
    loud = arr[arr > np.percentile(arr, 80)]   # likely speech moments
    quiet = arr[arr < np.percentile(arr, 40)]  # likely silence
    speech_level = float(loud.mean()) if len(loud) else 0.0
    noise_level = float(quiet.mean()) if len(quiet) else 0.0

    print("\n" + "=" * 60)
    print("RESULTS")
    print(f"  peak level        : {arr.max():.4f}")
    print(f"  typical speech (~) : {speech_level:.4f}")
    print(f"  typical silence(~) : {noise_level:.4f}")
    print("=" * 60)

    if arr.max() < 0.01:
        print("Your mic signal is VERY low. Raise the mic input volume in")
        print("Windows Sound settings, or pick a different MIC_DEVICE.")
        print("Suggested: NOISE_FLOOR_MIN = 0.002, SPEECH_SENSITIVITY = 1.5")
    elif speech_level > noise_level * 2 and speech_level > 0.01:
        # recommend a midpoint threshold expressed via the two knobs
        floor = max(0.002, round(noise_level * 1.2, 4))
        sens = max(1.3, round((speech_level / max(floor, 1e-4)) * 0.5, 1))
        print("Looks healthy. Put these in config.py:")
        print(f"  NOISE_FLOOR_MIN = {floor}")
        print(f"  SPEECH_SENSITIVITY = {sens}")
    else:
        print("Speech and silence levels look similar — I couldn't tell them")
        print("apart. Make sure you actually spoke during the test, and that")
        print("MIC_DEVICE points at the right microphone.")


if __name__ == "__main__":
    main()
