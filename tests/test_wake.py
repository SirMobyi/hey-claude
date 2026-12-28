"""Wake phrase check with the voices that come with the computer (silent). Usage: test_wake.py [--music] VOICE...
Any part of a voice's name will do: Samantha or Daniel on a Mac, David or Zira on Windows."""
import sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parents[1]))
from assistant import Ears, FRAME, SETTINGS, split_wake, system
P = SETTINGS["wake_phrase"]
YES = [P, f"{P}, what is the capital of Japan?", f"{P}, suggest a good movie for tonight.",
       f"I was thinking we could make some pasta for dinner tonight. {P}, how long does it take?"]
NO = ["The cloud is going to rain today.", "Hey Clara, are you coming over?", "Alexa, play some music on Spotify.",
      "He closed the door loudly.", "Okay, close the window please.", "What is the weather today?", "Hey, could you help me with this?",
      "Hey, nobody told me about that.", "See you on Friday then."] + ([] if P == "Hey Claude" else ["Hey Claude, tell me a joke."])
rng = np.random.default_rng(0)
def clip(voice, text):
    a = system.record(text, voice)
    a = np.concatenate([np.zeros(16000, np.int16), a, np.zeros(24000, np.int16)]).astype(np.int32)
    n = np.arange(len(a)) / 16000                       # quiet-room hiss, or a chord with a beat over it
    bg = rng.normal(0, 15, len(a)) if not NOISY else (
        sum(np.sin(2 * np.pi * f * n) for f in (220, 277, 330, 440)) * 250 * (0.6 + 0.4 * (np.sin(4 * np.pi * n) > 0)) + rng.normal(0, 150, len(a)))
    return np.clip(a + bg, -32768, 32767).astype(np.int16)
NOISY = "--music" in sys.argv
ears = Ears(threads=2)
failed = 0
for voice in [v for v in sys.argv[1:] if v != "--music"]:
    for want, texts in ((True, YES), (False, NO)):
        for text in texts:
            ears.reset(); a = clip(voice, text); fired = woke = False; got = None; slow = 0
            for i in range(0, len(a) - FRAME, FRAME):
                t = time.time(); e = ears.feed(a[i:i + FRAME]); slow = max(slow, time.time() - t)
                fired = fired or bool(e)
                if isinstance(e, tuple): woke, got = split_wake(ears.transcribe(e[0]))
            failed += woke != want
            print(f"{'PASS' if woke == want else 'FAIL'} {voice:9} {'wake' if want else 'quiet':5} by={ears.heard_by if fired else '-'} slowest={slow:.1f}s | {text} -> {got!r}")
print(f"{failed} failed")
sys.exit(failed > 1)     # speech recognition may miss one
