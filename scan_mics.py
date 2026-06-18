"""
Scan every input device and report which ones actually receive audio.

    python scan_mics.py

Talk continuously while it runs. It tests each input device for ~1.5s at that
device's native sample rate and prints the peak level it heard. Whichever
device shows a clear non-zero peak while you talk is the one to use:
set MIC_DEVICE = <that index> in config.py.
"""
from __future__ import annotations

import numpy as np
import sounddevice as sd

TEST_SECONDS = 1.5


def test_device(index: int, info: dict) -> float:
    sr = int(info.get("default_samplerate") or 16000)
    try:
        rec = sd.rec(
            int(TEST_SECONDS * sr),
            samplerate=sr,
            channels=1,
            dtype="float32",
            device=index,
        )
        sd.wait()
    except Exception as exc:  # noqa: BLE001
        return float("nan")
    peak = float(np.abs(rec).max())
    # Some loopback/disabled devices return garbage (huge or non-finite)
    # values rather than real audio; treat those as invalid.
    if not np.isfinite(peak) or peak > 1.5:
        return float("nan")
    return peak


def main() -> None:
    devices = sd.query_devices()
    print("Talk continuously now while each device is tested...\n")
    results = []
    for i, info in enumerate(devices):
        if info["max_input_channels"] < 1:
            continue
        peak = test_device(i, info)
        results.append((i, info["name"], peak))
        if np.isnan(peak):
            tag = "could not open"
        elif peak < 0.001:
            tag = "SILENT (zeros)"
        elif peak < 0.02:
            tag = "very quiet"
        else:
            tag = "*** HEARS YOU ***"
        print(f"  [{i:>2}] peak {peak:7.4f}  {tag:<18} {info['name']}")

    heard = [r for r in results if not np.isnan(r[2]) and r[2] >= 0.02]
    print("\n" + "=" * 60)
    if heard:
        heard.sort(key=lambda r: -r[2])
        best = heard[0]
        print(f"Best microphone: index {best[0]} — {best[1]}")
        print(f"Set this in config.py:   MIC_DEVICE = {best[0]}")
    else:
        print("No device received real audio. Most likely causes:")
        print("  1. Windows: Settings > Privacy > Microphone >")
        print("     'Let desktop apps access your microphone' = ON")
        print("  2. The mic is muted or its input volume is 0 in Sound settings.")
        print("  3. A headset mic that's switched off / unplugged.")


if __name__ == "__main__":
    main()
