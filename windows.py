"""What assistant.py needs from Windows: speech, sound outputs, Spotify. mac.py offers the same functions."""
import ctypes, msvcrt, os, shutil, subprocess, sys, tempfile, time, wave, winsound
from pathlib import Path

import numpy as np

sys.coinit_flags = 0            # the media controls can't be waited for in comtypes' default threading mode
import comtypes.client

COMPUTER = "PC"
HIDDEN = {"creationflags": subprocess.CREATE_NO_WINDOW}
SPEAK_LATER, TO_FILE = 1, 3     # SAPI's names: SVSFlagsAsync, SSFMCreateForWrite
KHZ16_MONO = 18                 # SAFT16kHz16BitMono


def lock():
    """A file only one copy can hold, or None if another copy has it."""
    f = open(Path(tempfile.gettempdir()) / "hey-claude.lock", "w")
    try:
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        return None
    return f


def sapi(name):
    return comtypes.client.CreateObject(f"SAPI.{name}", dynamic=True)


def items(collection):
    return [collection.Item(i) for i in range(collection.Count)]


def english(voice):
    return any(int(code, 16) & 0x3FF == 9 for code in voice.GetAttribute("Language").split(";") if code)


def speaker(name):
    """The sound output with this in its name, such as "Headphones (Echo Dot-0AB)", or None if it isn't connected."""
    for output in items(sapi("SpVoice").GetAudioOutputs()):
        if name.lower() in output.GetDescription().lower():
            return output
    return None


class Speech:
    def __init__(self, text, output=None, voice=None):
        self.voice = sapi("SpVoice")
        if output is not None:
            self.voice.AudioOutput = output
        if voice is None and not english(self.voice.Voice):
            voice = next((v for v in items(self.voice.GetVoices()) if english(v)), None)
        if voice is not None:
            self.voice.Voice = voice
        self.voice.Speak(text, SPEAK_LATER | 16)        # 16: read "<" as a character, never as a command

    def wait(self):
        while not self.voice.WaitUntilDone(100):        # in short steps, so Stop works while it speaks
            pass


def say(text, device):
    """Starts speaking. The result has wait()."""
    return Speech(text, device)


def voices():
    return [v.GetDescription() for v in items(sapi("SpVoice").GetVoices()) if english(v)]


def record(text, voice):
    """The text spoken silently: 16 kHz samples."""
    engine = sapi("SpVoice")
    engine.Voice = next(v for v in items(engine.GetVoices()) if voice.lower() in v.GetDescription().lower())
    with tempfile.TemporaryDirectory() as d:
        f = str(Path(d) / "clip.wav")
        stream = sapi("SpFileStream")
        stream.Format.Type = KHZ16_MONO
        stream.Open(f, TO_FILE, False)
        engine.AudioOutputStream = stream
        engine.Speak(text, 16)
        stream.Close()
        with wave.open(f) as w:
            return np.frombuffer(w.readframes(w.getnframes()), np.int16)


def chime(name):
    sound = {"awake": "Windows Notify System Generic.wav", "nothing heard": "Windows Background.wav"}[name]
    path = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Media" / sound
    if path.exists():
        try:
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except RuntimeError:        # no sound output at all
            pass


def media_session():
    """Spotify's entry in the Windows media controls, the ones the play/pause key uses."""
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
    for session in Manager.request_async().get().get_sessions():
        if "spotify" in session.source_app_user_model_id.lower():
            return session
    return None


def app_volume(value=None):
    from pycaw.pycaw import AudioUtilities
    level = ""
    for session in AudioUtilities.GetAllSessions():
        if session.Process and session.Process.name().lower() == "spotify.exe":
            if value is not None:
                session.SimpleAudioVolume.SetMasterVolume(value / 100, None)
            level = str(round(session.SimpleAudioVolume.GetMasterVolume() * 100))
    return level


def spotify(action, value=None):
    """Does the action, or answers "state", "song" and "volume". Empty if Spotify isn't open."""
    try:
        if action == "volume":
            return app_volume(value)
        session = media_session()
        if session is None:
            return ""
        if action == "state":
            from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status
            return "playing" if session.get_playback_info().playback_status == Status.PLAYING else "paused"
        if action == "song":
            now = session.try_get_media_properties_async().get()
            return f"{now.title}, by {now.artist}" if now.title else ""
        if action == "previous":    # Spotify only goes back a song from the start of the current one
            session.try_change_playback_position_async(0).get()
        {"play": session.try_play_async, "pause": session.try_pause_async, "next": session.try_skip_next_async,
         "previous": session.try_skip_previous_async}[action]().get()
    except (OSError, comtypes.COMError) as e:
        print("  Spotify controls:", e)
    return ""


def soundctl(*args):
    """Windows moves its sound to a speaker when it connects, so there is nothing to switch here."""
    return ""


def warn_about_alerts(name):
    pass


def wait_for_app_to_close():
    """Looks at the pipe from the tray app instead of reading it: while a read waits, Windows can't load libraries."""
    pipe = ctypes.c_void_p(msvcrt.get_osfhandle(0))
    while ctypes.windll.kernel32.PeekNamedPipe(pipe, None, 0, None, None, None):
        time.sleep(0.3)


def find_claude():
    """The real program if there is one, else the .cmd that npm installs."""
    path = os.pathsep.join([os.environ.get("PATH", ""), str(Path.home() / ".local/bin"),
                            str(Path(os.environ.get("APPDATA", "")) / "npm")])
    return shutil.which("claude.exe", path=path) or shutil.which("claude.cmd", path=path)


def without_personal_files(cmd):
    return cmd              # Windows doesn't ask for access, and Claude gets no tool that reads files


def kill(p):
    """Ends a program and what it started: a .cmd only starts the real one."""
    if p.poll() is None:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, **HIDDEN)
