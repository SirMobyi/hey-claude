"""Full run with recorded speech in place of the microphone, played on the Echo. Uses two questions,
one with a web search; with
--music it tests the Spotify commands instead and must use none."""
import os, signal, subprocess, sys, tempfile, threading, time, types, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parents[1]))
import assistant as A
A.USAGE_LOG = Path(tempfile.mkdtemp()) / "usage.csv"
T0 = time.time(); state = {"said": 0.0}
def log(*a): print(f"[{time.time()-T0:5.1f}s]", *a, flush=True)
def wrap(owner, name, label):
    f = getattr(owner, name)
    def g(*a, **k):
        log(label, "start"); r = f(*a, **k); log(label, "done", "->", str(r)[:150]); return r
    setattr(owner, name, g)
for o, n, l in ((A.Music, "pause", "pause music"), (A.Brain, "ask", "claude"), (A, "speak", "echo speaks"), (A.Music, "resume", "resume music"), (A, "run_music_command", "music command")): wrap(o, n, l)
def clip(text):
    p = tempfile.mktemp(suffix=".wav"); subprocess.run(["say", "-v", "Aman", "-o", p, "--data-format=LEI16@16000", text], check=True)
    with wave.open(p) as w: a = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    Path(p).unlink(); return a
P = A.SETTINGS["wake_phrase"]
CLIPS = {2: (f"{P}, what is the capital of Japan?",), 22: (P, "What is the weather there right now?")}
if "--music" in sys.argv:
    CLIPS = {2: (f"{P}, resume Spotify.",), 13: (f"{P}, what song is this?",),
             28: (f"{P}, skip this song.",), 39: (f"{P}, pause the music.",)}
CLIPS = {t: [(x, clip(x)) for x in v] for t, v in CLIPS.items()}
rng = np.random.default_rng(1)
class Mic:
    def __init__(self, callback, **k): self.cb = callback
    def __enter__(self): threading.Thread(target=self.run, daemon=True).start()
    def __exit__(self, *a): pass
    def send(self, a):
        for i in range(0, len(a), A.FRAME):
            f = np.zeros(A.FRAME); f[:len(a[i:i+A.FRAME])] = a[i:i+A.FRAME]
            self.cb(np.clip(f + rng.normal(0, 15, A.FRAME), -32768, 32767).astype(np.int16)[:, None]); time.sleep(A.FRAME / A.RATE)
    def run(self):
        start = time.time(); todo = dict(CLIPS)
        while time.time() - start < 50:
            for t in [t for t in todo if time.time() - start >= t]:
                for text, a in todo.pop(t):
                    log("YOU SAY:", text); self.send(a); log("(finished speaking)"); self.send(np.zeros(int(1.6 * A.RATE)))
            self.send(np.zeros(A.FRAME))
        os.kill(os.getpid(), signal.SIGINT)
sys.modules["sounddevice"] = types.SimpleNamespace(InputStream=Mic)
try: A.main()
except KeyboardInterrupt: pass
print("usage log:"); print(A.USAGE_LOG.read_text() if A.USAGE_LOG.exists() else "no questions sent to Claude"); print("Mac output at end:", A.soundctl("output")[:7], "| spotify at end:", A.spotify("return player state as text"))
