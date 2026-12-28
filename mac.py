"""What assistant.py needs from macOS: speech, sound outputs, Spotify. windows.py offers the same functions."""
import fcntl, json, os, re, shutil, subprocess, tempfile, wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
COMPUTER = "Mac"
HIDDEN = {}                     # extra options for starting a program without a window
SPOTIFY = {"state": "return player state as text", "play": "play", "pause": "pause", "next": "next track",
           "previous": "previous track", "song": 'return name of current track & ", by " & artist of current track',
           "volume": "return sound volume"}
# Claude Code looks through the user's skills when it starts, and one can be a link into Documents. macOS would then ask
# for access on Hey Claude's behalf, so these are off limits to it.
PERSONAL = ("Desktop", "Documents", "Downloads", "Movies", "Music", "Pictures", "Library/Mobile Documents", "Library/CloudStorage")


def lock():
    """A file only one copy can hold, or None if another copy has it."""
    f = open(Path.home() / "Library/Caches/hey-claude.lock", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    return f


def speaker(name):
    """The number "say" uses for the output whose name starts like this, or None if it isn't connected."""
    out = subprocess.run(["say", "-a", "?"], capture_output=True, text=True)
    for line in (out.stdout + out.stderr).splitlines():
        number, _, found = line.strip().partition(" ")
        if found.strip().startswith(name):
            return number
    return None


def say(text, device):
    """Starts speaking. The result has wait()."""
    p = subprocess.Popen(["say"] + (["-a", device] if device else []), stdin=subprocess.PIPE, text=True)
    p.stdin.write(text); p.stdin.close()
    return p


def voices():
    installed = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
    return [v for v in ("Samantha", "Daniel", "Karen", "Moira", "Rishi", "Aman", "Tessa") if re.search(rf"^{v}\b", installed, re.M)]


def record(text, voice):
    """The text spoken silently: 16 kHz samples."""
    with tempfile.TemporaryDirectory() as d:
        f = str(Path(d) / "clip.wav")
        subprocess.run(["say", "-v", voice, "-o", f, "--data-format=LEI16@16000", text], check=True)
        with wave.open(f) as w:
            return np.frombuffer(w.readframes(w.getnframes()), np.int16)


def chime(name):
    sound = {"awake": "Tink", "nothing heard": "Pop"}[name]
    subprocess.Popen(["afplay", f"/System/Library/Sounds/{sound}.aiff"])   # on the Mac, so it never cuts off the speaker


def spotify(action, value=None):
    """Does the action, or answers "state", "song" and "volume". Empty if Spotify isn't open."""
    command = f"set sound volume to {value}" if value is not None else SPOTIFY[action]
    if action == "previous":        # Spotify only goes back a song from the start of the current one
        command = "set player position to 0\n" + 'tell application "Spotify" to previous track'
    script = f'if application "Spotify" is running then\ntell application "Spotify" to {command}\nend if'
    try:
        return subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=5).stdout.strip()
    except subprocess.TimeoutExpired:
        return ""


def soundctl(*args):
    """Runs the helper built from app/soundctl.swift. Empty if it isn't there."""
    try:
        p = subprocess.run([str(HERE / "soundctl"), *args], capture_output=True, text=True, timeout=5)
        return p.stdout.strip() if p.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def warn_about_alerts(name):
    out = subprocess.run(["system_profiler", "SPAudioDataType"], capture_output=True, text=True).stdout
    device = ""
    for line in out.splitlines():
        if re.match(r"^ {8}\S.*:$", line):
            device = line.strip()
        if "Default System Output Device: Yes" in line and device.startswith(name):
            print("! Mac alert sounds go to the Echo and will stop your music.\n"
                  "  Fix: System Settings > Sound > Play sound effects through: choose your Mac's speakers")


def wait_for_app_to_close():
    os.read(0, 1)               # the menu bar app never writes, so this returns only when it is gone


def find_claude():
    return shutil.which("claude")


def without_personal_files(cmd):
    """The same command, unable to open anything in the user's own folders."""
    folders = " ".join(f"(subpath {json.dumps(str(Path.home() / f), ensure_ascii=False)})" for f in PERSONAL)
    return ["/usr/bin/sandbox-exec", "-p", f"(version 1)(allow default)(deny file-read-data file-write* {folders})", *cmd]


def kill(p):
    p.kill()
