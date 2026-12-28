"""Asking Claude, with a pretend "claude" in place of the real one. Uses no plan, works on any computer."""
import json, os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import assistant as A

FAKE = r'''
import json, os, sys, time
question = sys.stdin.buffer.read().decode("utf-8"); args = sys.argv[1:]
def out(**d): print(json.dumps(d), flush=True)
def result(text, bad=False): out(type="result", result=text, is_error=bad, modelUsage={"m": {"inputTokens": 10, "outputTokens": 5}})
after = lambda name: args[args.index(name) + 1]
if "HANG" in question: time.sleep(60)
elif "SIGNED OUT" in question: result("Not logged in - Please run /login", True)
elif "LIMIT" in question: result("You've hit your limit - resets 3pm", True)
elif "GARBAGE" in question: print("not json at all")
elif "SEARCH" in question:
    out(type="assistant", message={"content": [{"type": "tool_use", "input": {"query": "x"}}]}); result("Found it [here](https://x.y).")
else: result(json.dumps({"question": question, "system": open(after("--system-prompt-file"), encoding="utf-8").read(), "sources": after("--setting-sources"),
    "mcp": json.load(open(after("--mcp-config"))), "tools": after("--tools"), "key": os.environ.get("ANTHROPIC_API_KEY"), "token": os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")}))
'''
home = Path(tempfile.mkdtemp(prefix="hey claude & test "))       # a folder name like the ones that break scripts
(home / "fake.py").write_text(FAKE, encoding="utf-8")
if sys.platform == "win32":         # the way npm installs it
    (home / "claude.cmd").write_text(f'@ECHO off\r\n"{sys.executable}" "%~dp0\\fake.py" %*\r\n')
    A.system.find_claude = lambda: str(home / "claude.cmd")
else:
    (home / "claude").write_text(f'#!/bin/sh\nexec "{sys.executable}" "{home}/fake.py" "$@"\n'); (home / "claude").chmod(0o755)
    A.system.find_claude = lambda: str(home / "claude")
os.environ.update(ANTHROPIC_API_KEY="must-not-be-used", CLAUDE_CODE_OAUTH_TOKEN="someone's sign-in")
A.USAGE_LOG = home / "usage.csv"; A.for_speech, plain = (lambda t: t), A.for_speech
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print("PASS" if ok else "FAIL", name, "" if ok else detail)


tricky = 'What\'s 5% of £20, and "why" %PATH% & नमस्ते?'
got = A.Brain().ask(tricky)
try: got = json.loads(got)
except ValueError: got = {"question": got}
check("the question arrives exactly as asked", got["question"] == tricky, got)
check("the instructions arrive", got.get("system", "").startswith(A.SYSTEM_PROMPT), got)
check("no settings, servers or extra tools", (got.get("sources"), got.get("mcp"), got.get("tools")) == ("", {"mcpServers": {}}, "WebSearch"), got)
check("uses the person's sign-in, not an API key", got.get("key") is None and got.get("token") == "someone's sign-in", got)
A.for_speech = plain
b, cue = A.Brain(), []; b.on_search = lambda: cue.append(1)
answer = b.ask("SEARCH"); check("says when it searches, and reads out no links", cue == [1] and "http" not in answer, answer)
for word, want in (("SIGNED OUT", "sign in"), ("LIMIT", "usage limit"), ("GARBAGE", "couldn't get an answer")):
    answer = A.Brain().ask(word); check(f"{word.lower()}: {answer}", want in answer)
A.ANSWER_LIMIT_S, t = 3, time.time()
answer = A.Brain().ask("HANG"); check(f"gives up on a stuck Claude after {time.time() - t:.0f} s", time.time() - t < 10 and "Sorry" in answer, answer)
A.system.find_claude = lambda: None
answer = A.Brain().ask("hi"); check(f"no Claude Code: {answer}", "can't find" in answer)
sys.exit(failed)
