"""Silent check that Hey Claude never keeps interrupting Spotify, and of keep_mac_sounds. Nothing real is played, paused or switched."""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import assistant as A


class World:
    """A pretend Mac, speaker and Spotify, with a clock that runs 300 s in an instant."""
    def __init__(self, connected, output, plays_on, switch_works=True):
        self.now, self.playing, self.pauses = 1000.0, True, 0
        self.connected, self.output, self.plays_on, self.switch_works = connected, output, plays_on, switch_works
        self.missing = set()        # outputs that are no longer there

    def spotify(self, command):
        if command == "pause":
            self.playing = False; self.pauses += 1
        elif command == "play":
            self.playing = True
        return ("playing" if self.playing else "paused") if "state" in command else ""

    def soundctl(self, *args):
        if args[0] == "playing":
            return "1" if self.playing and self.plays_on == "mac" else "0"
        if args[0] == "on":
            return "1" if self.output == "echo" else "0"
        if args[0] == "speaker":
            return f"{'gone' if not self.connected else 'output' if self.output == 'echo' else 'connected'} {self.output}"
        if args[0] == "builtin":
            return "mac"
        if len(args) == 2 and args[1] in self.missing:
            return ""
        if len(args) == 2 and self.switch_works:
            self.output = "echo" if args[1] == A.ECHO_NAME else args[1]
        return self.output


def start(w):
    A.spotify, A.soundctl, A.echo_id = w.spotify, w.soundctl, lambda: "1" if w.connected else None
    A.time.time, A.time.sleep = lambda: w.now, lambda s: None
    m = A.Music(); m.OUTPUT_FILE = Path(tempfile.mkdtemp()) / "mac-output.txt"
    return m


def keep(name, steps, option=True, **world):
    """Each step is (what happens, where the Mac's sound must be a minute later)."""
    A.SETTINGS["keep_mac_sounds"] = option
    w = World(**world); m = start(w); w.playing = world["plays_on"] == "mac" and world["output"] == "echo"
    went = []
    for happens, want in steps:
        if happens:
            happens(w, m)
        for _ in range(300):
            w.now += 0.2; m.tick(); m.keep_mac_sounds()
        went.append((w.output, want))
    A.SETTINGS["keep_mac_sounds"] = False
    ok = all(got == want for got, want in went) and w.pauses <= 1
    print("PASS" if ok else "FAIL", f"{name}: sound on {', then '.join(got for got, _ in went)}")
    return ok


def connects(w, m): w.connected, w.output = True, "echo"            # as macOS does it
def leaves(w, m): w.connected, w.output = False, "mac"
def by_hand(w, m): w.output = "echo"
def resume(w, m): m.resume(to_speaker=True)
def stops(w, m): w.playing = False
def headphones_go(w, m): w.missing.add("headphones"); connects(w, m)
def sleeps(w, m): w.now += 3600; connects(w, m)


def run(name, want_pauses, want_output, resume_by_voice=True, **world):
    w = World(**world)
    m = start(w)
    m.resume(to_speaker=resume_by_voice)
    for _ in range(1500):
        w.now += 0.2; m.tick()
    ok = w.pauses <= want_pauses and w.output == want_output and w.playing
    print("PASS" if ok else "FAIL", f"{name}: paused {w.pauses} times in 5 minutes, sound on {w.output}")
    return ok


results = [
    run("sound already goes to the speaker", 0, "echo", connected=True, output="echo", plays_on="mac"),
    run("speaker not connected", 0, "mac", connected=False, output="mac", plays_on="mac"),
    run("moved by a spoken resume", 0, "echo", connected=True, output="mac", plays_on="mac"),
    run("came back on the Mac after an answer", 1, "echo", False, connected=True, output="mac", plays_on="mac"),
    run("switching fails", 1, "mac", connected=True, output="mac", plays_on="mac", switch_works=False),
    run("speaker plays it by itself", 0, "mac", connected=True, output="mac", plays_on="echo"),
    keep("speaker connects", [(None, "mac"), (connects, "mac"), (leaves, "mac"), (connects, "mac")], connected=False, output="mac", plays_on="mac"),
    keep("connected before the start", [(None, "mac")], connected=True, output="echo", plays_on="echo"),
    keep("connects while the Mac sleeps", [(None, "mac"), (sleeps, "mac")], connected=True, output="mac", plays_on="mac"),
    keep("speaker chosen by hand", [(None, "mac"), (by_hand, "echo")], connected=True, output="mac", plays_on="mac"),
    keep("Spotify by voice, then stopped", [(connects, "mac"), (resume, "echo"), (stops, "mac")], connected=False, output="mac", plays_on="mac"),
    keep("Spotify already on the speaker", [(None, "echo"), (stops, "mac")], connected=True, output="echo", plays_on="mac"),
    keep("headphones in use", [(None, "headphones"), (connects, "headphones")], connected=False, output="headphones", plays_on="mac"),
    keep("headphones gone", [(None, "headphones"), (headphones_go, "mac")], connected=False, output="headphones", plays_on="mac"),
    keep("option off", [(None, "mac"), (connects, "echo")], option=False, connected=False, output="mac", plays_on="mac"),
]
sys.exit(not all(results))
