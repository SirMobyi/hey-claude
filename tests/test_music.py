"""Silent check that Hey Claude never keeps interrupting Spotify. Nothing real is played, paused or switched."""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import assistant as A


class World:
    """A pretend Mac, speaker and Spotify, with a clock that runs 300 s in an instant."""
    def __init__(self, connected, output, plays_on, switch_works=True):
        self.now, self.playing, self.pauses = 1000.0, True, 0
        self.connected, self.output, self.plays_on, self.switch_works = connected, output, plays_on, switch_works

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
        if len(args) == 2 and self.switch_works:
            self.output = "echo" if args[1] == A.ECHO_NAME else args[1]
        return self.output


def run(name, want_pauses, want_output, resume_by_voice=True, **world):
    w = World(**world)
    A.spotify, A.soundctl, A.echo_id = w.spotify, w.soundctl, lambda: "1" if w.connected else None
    A.time.time, A.time.sleep = lambda: w.now, lambda s: None
    m = A.Music(); m.OUTPUT_FILE = Path(tempfile.mkdtemp()) / "mac-output.txt"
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
]
sys.exit(not all(results))
