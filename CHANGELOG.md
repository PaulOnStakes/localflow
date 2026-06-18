# Changelog

## v1.0.0

First release of LocalFlow - free, fully local realtime dictation for Windows.
Talk into your mic and it types into whatever window has focus, like Whispr
Flow but running entirely on your own PC with no subscription and no audio
leaving your machine.

Highlights:

- Local Whisper transcription via whisper.cpp with a Vulkan backend, so it runs
  on AMD/Intel/NVIDIA GPUs (not just CUDA). Pure-CPU fallback via faster-whisper.
- Realtime pseudo-streaming: energy-based voice detection sends each phrase to
  the model the moment you pause.
- Types into the active window and shows a minimal floating waveform pill that
  appears only while you are dictating.
- Global hotkeys: toggle dictation and quit.
- Robust microphone handling: follows the Windows default input, negotiates a
  working channel count and sample rate, and resamples to 16 kHz.
- Hallucination filter that drops Whisper's stock phantom phrases (e.g.
  "Thank you") on near-silent segments while keeping ones you actually say.
- Double-click launcher and optional autostart at login.
