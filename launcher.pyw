"""
LocalFlow silent launcher (run with pythonw.exe, no console window).

What it does:
  1. If ENGINE == "server", finds and starts the whisper.cpp Vulkan server
     as a hidden background process and waits until it's reachable.
  2. Starts the LocalFlow dictation app (overlay + hotkeys).
  3. Shuts the server down when LocalFlow exits.

Because there is no console, everything is logged to localflow.log next to
this file. Quit LocalFlow any time with the quit hotkey (default Ctrl+Alt+Q).
"""
import glob
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)

# Redirect all output to a log file (no console when run via pythonw).
_log = open(os.path.join(HERE, "localflow.log"), "a", encoding="utf-8", buffering=1)
sys.stdout = sys.stderr = _log
print("\n" + "=" * 60)
print(f"[launcher] starting {time.ctime()}")

import config  # noqa: E402

server_proc = None


def _port_from_url(url: str) -> str:
    tail = url.rstrip("/").rsplit(":", 1)[-1]
    return tail.split("/")[0] or "8910"


def start_server() -> None:
    global server_proc
    exes = glob.glob(os.path.join(HERE, "whispercpp", "**", "whisper-server.exe"),
                     recursive=True)
    if not exes:
        print("[launcher] whisper-server.exe not found under whispercpp/ — "
              "run scripts\\get_whispercpp_vulkan.ps1")
        return
    model = os.path.join(HERE, "models", f"ggml-{config.SERVER_MODEL}.bin")
    if not os.path.exists(model):
        print(f"[launcher] model not found: {model} — run scripts\\get_model.ps1")
        return

    port = _port_from_url(config.SERVER_URL)
    cmd = [exes[0], "--model", model, "--host", "127.0.0.1",
           "--port", port, "--language", config.SERVER_LANGUAGE]
    print("[launcher] starting server:", " ".join(cmd))
    creation = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    server_proc = subprocess.Popen(cmd, stdout=_log, stderr=_log,
                                   creationflags=creation)

    # wait until the server answers (any HTTP reply means it's up)
    for _ in range(120):
        try:
            urllib.request.urlopen(config.SERVER_URL, timeout=1)
            break
        except urllib.error.HTTPError:
            break  # responded (e.g. 404) => it's listening
        except Exception:
            time.sleep(1)
    print("[launcher] server is reachable")


def main() -> None:
    if config.ENGINE == "server":
        start_server()
    try:
        from app import LocalFlow
        LocalFlow().run()
    finally:
        if server_proc is not None:
            print("[launcher] stopping server")
            try:
                server_proc.terminate()
            except Exception:  # noqa: BLE001
                pass


if __name__ == "__main__":
    main()
