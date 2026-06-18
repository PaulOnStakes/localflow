"""Print available audio input devices and their indices.

Run this if the default mic isn't the one you want, then set
MIC_DEVICE = <index> in config.py.
"""
from audio import list_devices

if __name__ == "__main__":
    print(list_devices())
