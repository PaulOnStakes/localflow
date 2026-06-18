# LocalFlow

A free, fully local "talk and it types" dictation tool — like Whispr Flow, but
running entirely on your own PC with no subscription and no audio leaving your
machine. Press a hotkey, speak, and the text appears in whatever window your
cursor is in. A live transcript window shows everything too.

Built around **OpenAI's Whisper** model running locally. Because your GPU is a
**Radeon RX 5600 XT**, the fast path uses **whisper.cpp compiled with Vulkan**,
which runs Whisper on AMD GPUs (the popular `faster-whisper`/CUDA path is
Nvidia-only). There's also a pure-CPU fallback so you can try it in minutes.

> Note: Ollama can't help here — it only runs text LLMs, not speech-to-text.
> Whisper via whisper.cpp is the right engine, and it also uses Vulkan on your card.

---

## What you get

- **Two output modes at once:** types into the active window *and* shows a live
  transcript window (toggle either in `config.py`).
- **Realtime pseudo-streaming:** voice-activity detection sends each phrase to
  the model the moment you pause, so text appears as you talk.
- **Most-accurate model:** defaults to `large-v3-turbo` (near `large-v3`
  accuracy, much faster — a good fit for 6 GB of VRAM).
- **Global hotkey:** `Ctrl+Alt+Space` toggles dictation on/off (configurable).

---

## Quick start

### Path A — GPU (recommended, uses your Radeon via Vulkan)

Open **PowerShell** in this folder and run, in order:

```powershell
# 1. Python deps (one time)
.\scripts\setup_python.ps1

# 2. Get the Vulkan whisper.cpp server binary (one time)
.\scripts\get_whispercpp_vulkan.ps1

# 3. Get the model (one time, ~1.5 GB for large-v3-turbo)
.\scripts\get_model.ps1

# 4. Start the GPU server — leave this window open
.\scripts\run_server.ps1
```

Then open a **second** PowerShell window here and start dictating:

```powershell
.\scripts\run_app.ps1
```

Press **Ctrl+Alt+Space**, talk, and watch it type. Press it again to pause.
Quit any time with **Ctrl+Alt+Q**.

### Run it as an app (no PowerShell, optional autostart)

Once the one-time setup above is done, you don't need the terminal:

- **Double-click `LocalFlow.bat`** — starts everything silently (it launches the
  GPU server for you and the dictation app, with no console window). Logs go to
  `localflow.log`.
- **Start automatically at login:**
  ```powershell
  .\scripts\install_autostart.ps1     # add to Windows startup
  .\scripts\uninstall_autostart.ps1   # remove it again
  ```

With autostart on, LocalFlow is always running quietly: tap **Ctrl+Alt+Space**
to dictate, **Ctrl+Alt+Q** to quit.

### Path B — CPU only (try it in minutes, no server)

1. Edit `config.py` and set `ENGINE = "faster"`.
2. Run:
   ```powershell
   .\scripts\setup_python.ps1
   .\scripts\run_app.ps1
   ```
The first run downloads the model automatically. CPU is slower than your GPU;
if it lags, set `FASTER_MODEL = "small"` or `"base"` in `config.py`.

---

## How it works

```
   microphone
       │  (sounddevice, 16 kHz mono)
       ▼
   Energy VAD  ──►  detects phrase start/end (adapts to room noise)
       │
       ▼  finished phrase
   engine.transcribe()
       ├─ ENGINE="server": POST audio → whisper.cpp Vulkan server (GPU) → text
       └─ ENGINE="faster": faster-whisper on CPU → text
       │
       ▼
   output:  type into active window  +  overlay pill (waveform + recent text)
```

Whisper isn't a true streaming model, so LocalFlow uses **pseudo-streaming**:
it listens continuously, and as soon as you pause (default 700 ms) it transcribes
the phrase and emits it. This keeps latency low while preserving full accuracy.

---

## Configuration

All knobs live in `config.py`. The most useful:

| Setting | Default | What it does |
|---|---|---|
| `ENGINE` | `"server"` | `"server"` = GPU via whisper.cpp; `"faster"` = CPU |
| `TYPE_INTO_ACTIVE_WINDOW` | `True` | type wherever your cursor is |
| `SHOW_OVERLAY` | `True` | show the floating pill (waveform + recent text) |
| `HOTKEY_TOGGLE` | `<ctrl>+<alt>+<space>` | start/stop dictation |
| `HOTKEY_QUIT` | `<ctrl>+<alt>+q` | quit LocalFlow |
| `SILENCE_MS` | `700` | pause length that ends a phrase (lower = snappier) |
| `MIC_DEVICE` | `None` | `None` = follow Windows default; or pin an index from `scan_mics.py` |

To change model accuracy, re-run `get_model.ps1 -Model large-v3` (or `medium`,
`small`) and start the server with `run_server.ps1 -Model large-v3`.

---

## Building whisper.cpp yourself (optional, newest version)

If you'd rather not use the community prebuilt binary:

```powershell
git clone https://github.com/ggml-org/whisper.cpp
cd whisper.cpp
cmake -B build -DGGML_VULKAN=1
cmake --build build -j --config Release
```

Then copy `build\bin\Release\whisper-server.exe` (and the DLLs beside it) into
this project's `whispercpp\` folder. You'll need the Vulkan SDK installed.

---

## Troubleshooting

- **"Cannot reach the whisper.cpp server"** — start `run_server.ps1` first, or
  set `ENGINE = "faster"` in `config.py`.
- **Nothing gets typed** — some apps (run as admin, or games) block synthetic
  keystrokes. Try a normal app like Notepad first.
- **Hotkey doesn't fire** — another app may own that combo; change
  `HOTKEY_TOGGLE` in `config.py`.
- **Wrong microphone** — run `python scan_mics.py` to see which device hears
  you, then set `MIC_DEVICE` (or leave it `None` to follow the Windows default).
- **Autostart app didn't start** — check `localflow.log` in this folder for the
  reason (it captures all output since there's no console).
- **Misses quiet speech / triggers on noise** — adjust `SPEECH_SENSITIVITY` in
  `config.py` (lower = more sensitive, higher = needs louder speech).
- **GPU not used** — the server prints the backend on startup; look for a Vulkan
  device line. Make sure your Radeon drivers are current.

---

## Project layout

```
localflow/
├─ app.py            # main entry: ties everything together
├─ engine.py         # whisper.cpp server client + faster-whisper CPU engine
├─ audio.py          # mic capture, device negotiation, VAD endpointing
├─ overlay.py        # the floating waveform pill (Tkinter)
├─ output.py         # keystroke typer (types into the active window)
├─ config.py         # all settings
├─ launcher.pyw      # silent launcher (server + app), used by LocalFlow.bat
├─ LocalFlow.bat     # double-click to start with no console
├─ scan_mics.py      # find which mic actually hears you
├─ mic_test.py       # live level meter for one device
├─ list_devices.py   # list all audio devices
├─ requirements.txt
├─ models/           # downloaded GGML models (created by get_model.ps1)
├─ whispercpp/       # Vulkan server binary (created by get_whispercpp_vulkan.ps1)
└─ scripts/          # PowerShell setup/run/autostart scripts
```
