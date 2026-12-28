"""What questions use from the Claude plan. Silent. Asks ordinary questions, then ones that need a web search."""
import concurrent.futures as cf, re, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import assistant as A
A.USAGE_LOG = Path(tempfile.mkdtemp()) / "usage.csv"
A.chime = lambda *a: None
CHATS = [("ordinary", ["Who painted the Mona Lisa?", "Where can I see it?"]), ("ordinary", ["Explain inflation like I'm ten."]),
         ("ordinary", ["Play Blinding Lights."]), ("ordinary", ["What day is it today?"]),
         ("search", ["What's the weather in Mumbai right now?"]), ("search", ["What's the top news in India today?"]),
         ("search", ["What's the weather like?", "Bengaluru"])]
def chat(c):
    b, rows = A.Brain(), []
    for q in c[1]:
        a = b.ask(q)
        rows.append((c[0], b.searches, b.usage["tokens_in"] + b.usage["tokens_out"], b.usage["seconds"], b.usage["ok"], q, a))
    return rows
with cf.ThreadPoolExecutor(4) as ex: rows = [r for rs in ex.map(chat, CHATS) for r in rs]
for r in rows: print(f"{r[0]:8} searches={r[1]} {r[2]:6} tokens {r[3]:4}s ok={r[4]} | {r[5]} -> {r[6]}")
for name, n in (("without a search", 0), ("with a search", 1)):
    g = [r for r in rows if bool(r[1]) == bool(n)]
    if g: print(f"{name}: {len(g)} questions, average {sum(r[2] for r in g)/len(g):.0f} tokens, {sum(r[3] for r in g)/len(g):.1f}s")
bad = [r[6] for r in rows if re.search(r"https?:|\]\(|\*\*|sources?:", r[6], re.I)]
print("answers with links or formatting left in:", bad or "none")
