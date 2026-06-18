"""
LocalFlow configuration.

Edit the values below to tune behaviour. Everything has a sensible default,
so you can run as-is and adjust later.
"""

# ---------------------------------------------------------------------------
# ENGINE: where does transcription happen?
# ---------------------------------------------------------------------------
# "server"  -> use the whisper.cpp Vulkan server (your Radeon GPU). FAST + ACCURATE.
# "faster"  -> use faster-whisper running on the CPU. No GPU/server needed,
#              good for getting started immediately, but slower.
ENGINE = "server"

# --- whisper.cpp Vulkan server settings (used when ENGINE == "server") ------
SERVER_URL = "http://127.0.0.1:8910"   # host:port the server listens on
SERVER_LANGUAGE = "en"                  # "auto" to auto-detect
SERVER_MODEL = "large-v3-turbo"         # ggml-<this>.bin in models/ (launcher auto-starts it)

# --- faster-whisper settings (used when ENGINE == "faster") -----------------
# Model accuracy vs speed on CPU: tiny < base < small < medium < large-v3-turbo
FASTER_MODEL = "large-v3"               # "large-v3-turbo" recommended if it fits
FASTER_DEVICE = "cpu"
FASTER_COMPUTE_TYPE = "int8"            # int8 = fastest on CPU
FASTER_LANGUAGE = "en"                  # None to auto-detect

# ---------------------------------------------------------------------------
# AUDIO + STREAMING
# ---------------------------------------------------------------------------
SAMPLE_RATE = 16000        # Whisper expects 16 kHz mono. Do not change.
# Voice detection is energy-based and adapts to your room's background noise.
SPEECH_SENSITIVITY = 2.8   # higher = needs louder speech to trigger (try 2-5)
NOISE_FLOOR_MIN = 0.005    # absolute minimum RMS to ever count as speech
SILENCE_MS = 700           # how long a pause before a phrase is "finished"
MAX_PHRASE_SEC = 12        # force-flush a phrase this long even without a pause
MIN_PHRASE_MS = 250        # ignore blips shorter than this
# None = follow the Windows default input device (recommended). It auto-adapts
# when you plug/unplug mics, headsets, Bluetooth, etc. Set a number from
# scan_mics.py only if you want to PIN one specific microphone.
MIC_DEVICE = 22
# Capture rate: None = use the device's native rate and resample to 16 kHz.
# Pro interfaces (Focusrite, etc.) often reject a forced 16000 and return silence,
# so leaving this None is the safe choice.
CAPTURE_SAMPLE_RATE = None

# ---------------------------------------------------------------------------
# OUTPUT
# ---------------------------------------------------------------------------
TYPE_INTO_ACTIVE_WINDOW = True   # type the text wherever your cursor is
SHOW_OVERLAY = True              # Whispr-Flow-style floating pill at screen bottom

# --- overlay appearance (minimal, Whispr-Flow-style) ------------------------
OVERLAY_WIDTH = 420              # window width (room for the text bubble)
OVERLAY_PILL_WIDTH = 132         # the small pill itself
OVERLAY_BOTTOM_MARGIN = 40       # pixels above the bottom of the screen
OVERLAY_ACCENT = "#f2f3f5"       # waveform color when listening (white)
OVERLAY_BAR_GAIN = 16.0          # mic-level -> bar height (raise if bars look flat)
OVERLAY_TEXT_SECONDS = 4.0       # how long the spoken-text bubble stays up
ADD_TRAILING_SPACE = True        # add a space after each phrase when typing
CAPITALIZE_SENTENCES = True      # light cleanup of phrase capitalization

# ---------------------------------------------------------------------------
# HOTKEY
# ---------------------------------------------------------------------------
# Toggle dictation on/off. pynput syntax: <ctrl>, <alt>, <cmd>, <shift>.
HOTKEY_TOGGLE = "<ctrl>+<alt>+<space>"
HOTKEY_QUIT = "<ctrl>+<alt>+q"   # quit LocalFlow (the pill hides when paused)
START_LISTENING_ON_LAUNCH = False   # if True, dictation is on as soon as you start

# ---------------------------------------------------------------------------
# HALLUCINATION FILTER
# ---------------------------------------------------------------------------
# Whisper invents stock phrases (e.g. "Thank you", "Thanks for watching") when
# fed near-silence. Drop these when they appear in a short segment.
FILTER_HALLUCINATIONS = True
HALLUCINATION_MAX_SEC = 2.5          # only filter on segments shorter than this
# Only filter if the segment was QUIET (likely silence). If you actually say
# "thank you" at a normal volume (peak above this), it is kept. Raise this if
# real short phrases get dropped; lower it if hallucinations slip through.
HALLUCINATION_PEAK_MAX = 0.04
HALLUCINATION_PHRASES = [
    "thank you", "thanks for watching", "thanks for watching!",
    "thank you for watching", "thank you very much", "you", "bye",
    "please subscribe", "subscribe", ".", "okay", "so",
    "i'm going to go ahead and do that", "music", "[music]",
]

# ---------------------------------------------------------------------------
# DEBUG
# ---------------------------------------------------------------------------
VERBOSE = True   # print detected phrase lengths + timing to the console
