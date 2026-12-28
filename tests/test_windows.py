"""The parts only Windows has: voices, speaking, Spotify controls, the tray app. Silent; Spotify needn't be there."""
import importlib.util, importlib.machinery, sys, tempfile, time
from pathlib import Path
import numpy as np
ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE))
import windows as W, assistant as A
failed = 0


def check(name, f):
    global failed
    try: ok, detail = f()
    except Exception as e: ok, detail = False, f"{type(e).__name__}: {e}"
    failed += not ok
    print("PASS" if ok else "FAIL", name, "|", detail)


def lock():
    held = W.lock(); second = W.lock()
    return held is not None and second is None, "a second copy is refused"


def speaks_into_a_chosen_output():      # a file stands in for the speaker: this PC may have no sound card
    clip = W.record("Hello there, this is a test.", W.voices()[0])
    return len(clip) > 16000 and np.abs(clip).max() > 1000, f"{len(clip) / 16000:.1f} s of speech"


def tray():
    loader = importlib.machinery.SourceFileLoader("tray", str(ENGINE / "tray.pyw"))
    T = importlib.util.module_from_spec(importlib.util.spec_from_loader("tray", loader)); loader.exec_module(T)
    seen, stub = [], Path(tempfile.mkdtemp())
    (stub / "assistant.py").write_text('import sys, time\nprint("@listening"); print("! careful"); sys.stdin.read(); print("gave the music back")\n')
    T.ENGINE, T.LOG = stub, stub / "log.txt"
    a = T.Assistant(); a.changed = lambda: seen.append(a.state)
    a.start(); time.sleep(3); warning = a.warning; a.stop(wait=True); time.sleep(0.5)
    ok = seen == ["starting", "listening", "stopping", "stopped"] and warning == "careful" and "gave the music back" in T.LOG.read_text()
    before = T.starts_at_login(); T.start_at_login(True); on = T.starts_at_login(); T.start_at_login(before)
    return ok and on and T.starts_at_login() == before and T.picture("listening").size == (64, 64), " > ".join(seen)


check("English voices", lambda: (len(W.voices()) > 0, W.voices()))
check("outputs", lambda: (W.speaker("no such speaker") is None, [o.GetDescription() for o in W.items(W.sapi("SpVoice").GetAudioOutputs())]))
check("speech", speaks_into_a_chosen_output)
check("chime", lambda: (W.chime("awake") is None and W.chime("nothing heard") is None, "no error"))
check("one copy at a time", lock)
check("Spotify controls answer when it's closed", lambda: ([W.spotify(x) for x in ("state", "song", "volume", "pause")] == [""] * 4, "nothing, as they should"))
check("media controls", lambda: (W.media_session() is None, "Windows answered"))
check("Claude Code is found", lambda: (bool(W.find_claude()), W.find_claude()))
check("the real Claude Code, signed out", lambda: ((lambda a: ("sign in" in a, a))(A.Brain().ask("hi"))))
check("tray app", tray)
sys.exit(failed)
