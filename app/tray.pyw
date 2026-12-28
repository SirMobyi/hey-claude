"""The Windows tray icon: starts and stops assistant.py and shows what it is doing. The Mac has HeyClaude.swift."""
import csv, ctypes, datetime, json, os, subprocess, tempfile, threading, time, winreg
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
LOG = ENGINE / "Hey Claude.log"
PYTHON = ENGINE / ".venv/Scripts/python.exe"
RUN_KEY, RUN_NAME = r"Software\Microsoft\Windows\CurrentVersion\Run", "Hey Claude"
ORANGE, WHITE, GREY = (217, 119, 87, 255), (255, 255, 255, 255), (150, 150, 150, 255)
BUSY = ("awake", "thinking", "searching", "speaking")
STAY_AWAKE, STAY_AWAKE_OFF = 0x80000001, 0x80000000     # ES_CONTINUOUS, with and without ES_SYSTEM_REQUIRED


def setting(name, fallback):        # assistant.py holds the same defaults
    try:
        return json.loads((ENGINE / "settings.json").read_text(encoding="utf-8")).get(name, fallback)
    except (OSError, ValueError):
        return fallback


def message(title, text):
    ctypes.windll.user32.MessageBoxW(None, text, title, 0x40000)      # on top of other windows


class Assistant:
    """Keeps assistant.py running while it is wanted."""

    def __init__(self, changed=lambda: None):
        self.changed, self.child, self.wanted, self.failures = changed, None, False, 0
        self.state, self.warning = "stopped", ""

    def set(self, state):
        self.state = state
        self.changed()

    def start(self):
        if self.child:
            return
        self.wanted, self.failures, self.warning = True, 0, ""
        self.launch()

    def launch(self):
        if not self.wanted or self.child:
            return
        self.set("starting")
        env = {**os.environ, "PYTHONUTF8": "1"}
        child = self.child = subprocess.Popen([str(PYTHON), "-u", "assistant.py", "--app"], cwd=ENGINE, env=env,
                                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                              encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
        threading.Thread(target=self.listen, args=(child, time.time()), daemon=True).start()

    def listen(self, child, launched):
        with LOG.open("w", encoding="utf-8") as log:
            for line in child.stdout:
                if line.startswith("@"):
                    if self.wanted:
                        self.set(line[1:].strip())
                    continue
                if "[ctranslate2]" in line:
                    continue
                if line.startswith("! "):
                    self.warning = line[2:].strip()
                log.write(line); log.flush()
        code = child.wait()
        self.child = None
        if not self.wanted:
            return self.set("stopped")
        self.failures = self.failures + 1 if time.time() - launched < 60 else 1
        if code == 4 or self.failures > 3:      # 4: another copy is running
            self.wanted = False
            return self.set("failed")
        self.set("starting")
        time.sleep(2)
        self.warning = ""
        self.launch()

    def stop(self, wait=False):
        self.wanted = False
        child = self.child
        if not child:
            return self.set("stopped")
        self.set("stopping")
        child.stdin.close()             # it gives the music back, then ends by itself
        ending = threading.Thread(target=self.end, args=(child,), daemon=True)
        ending.start()
        if wait:
            ending.join()

    @staticmethod
    def end(child):
        try:
            child.wait(8)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(child.pid)], capture_output=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)


def questions_today():
    try:
        with (ENGINE / "usage.csv").open(encoding="utf-8") as f:
            return sum(r["time"].startswith(datetime.date.today().isoformat()) for r in csv.DictReader(f))
    except OSError:
        return 0


def starts_at_login():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return bool(winreg.QueryValueEx(k, RUN_NAME)[0])
    except OSError:
        return False


def start_at_login(on):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
        if on:
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, f'"{PYTHON.with_name("pythonw.exe")}" "{Path(__file__).resolve()}"')
        elif starts_at_login():
            winreg.DeleteValue(k, RUN_NAME)


def picture(state):
    from PIL import Image, ImageDraw
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    colour = ORANGE if state in BUSY else WHITE if state in ("listening", "starting") else GREY
    for i, height in enumerate((20, 44, 60, 36, 16)):
        draw.rounded_rectangle((4 + i * 12, 32 - height // 2, 11 + i * 12, 32 + height // 2), 3, colour, (60, 60, 60, 255))
    return image


def title(state):
    phrase = setting("wake_phrase", "Hey Claude")
    return {"listening": f'Listening for "{phrase}"', "searching": "Searching the web...", "learning": "Learning your phrase...",
            "awake": "Yes? Ask your question", "thinking": "Asking Claude...", "speaking": "Speaking...", "starting": "Starting...",
            "stopping": "Stopping...", "stopped": "Stopped", "failed": "Couldn't start"}.get(state, state)


def ask_for_phrase():
    import tkinter, tkinter.simpledialog
    root = tkinter.Tk(); root.withdraw(); root.attributes("-topmost", True)
    try:
        return tkinter.simpledialog.askstring(
            "Hey Claude", "What should wake Claude?\n\nTwo or three words work best, such as Hey Nova.\nLearning a new phrase takes about a minute.",
            initialvalue=setting("wake_phrase", "Hey Claude"), parent=root)
    finally:
        root.destroy()


def learn(phrase):
    """(worked, what to tell the user)"""
    p = subprocess.run([str(PYTHON), "assistant.py", f"--set-wake={phrase}"], cwd=ENGINE, capture_output=True, encoding="utf-8",
                       errors="replace", env={**os.environ, "PYTHONUTF8": "1"}, creationflags=subprocess.CREATE_NO_WINDOW)
    lines = [l for l in (p.stdout + p.stderr).splitlines() if l.startswith(("! ", "Wake phrase set"))]
    return p.returncode == 0, lines[-1].removeprefix("! ") if lines else "Something went wrong."


def main():
    import msvcrt
    held = open(Path(tempfile.gettempdir()) / "hey-claude-tray.lock", "w")
    try:
        msvcrt.locking(held.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        return message("Hey Claude", "Hey Claude is already running. Look for its icon near the clock.")
    import pystray
    from pystray import Menu, MenuItem as Item

    def changed():
        icon.icon, icon.title = picture(assistant.state), f"Hey Claude: {title(assistant.state)}"[:120]
        icon.update_menu()

    assistant = Assistant(changed)

    def toggle():
        assistant.stop() if assistant.wanted else assistant.start()

    def change_phrase():
        phrase = ask_for_phrase()
        if not phrase or not phrase.strip():
            return
        running = assistant.wanted
        assistant.stop(wait=True)
        assistant.set("learning")
        worked, said = learn(phrase)
        assistant.start() if running else assistant.set("stopped")
        message("Wake phrase changed" if worked else "Wake phrase not changed", said)

    def in_background(f):
        return lambda: threading.Thread(target=f, daemon=True).start()

    def quit_app():
        assistant.stop(wait=True)
        icon.stop()

    idle = lambda _: assistant.state != "learning"
    icon = pystray.Icon("hey-claude", picture("starting"), "Hey Claude", Menu(
        Item(lambda _: title(assistant.state), None, enabled=False),
        Item(lambda _: assistant.warning[:120], None, enabled=False, visible=lambda _: bool(assistant.warning)),
        Menu.SEPARATOR,
        Item(lambda _: "Stop" if assistant.wanted else "Start", in_background(toggle), default=True, enabled=idle),
        Menu.SEPARATOR,
        Item(lambda _: f"Questions Today: {questions_today()} of {setting('daily_limit', 150)}", None, enabled=False),
        Item("Show What It Heard", lambda: os.startfile(LOG) if LOG.exists() else None),
        Item("Change Wake Phrase...", in_background(change_phrase), enabled=idle),
        Item("Start at Login", lambda: start_at_login(not starts_at_login()), checked=lambda _: starts_at_login()),
        Menu.SEPARATOR,
        Item("Quit Hey Claude", in_background(quit_app))))

    def keep_awake():       # only while plugged in, so it doesn't drain the battery
        status = (ctypes.c_ubyte * 12)()
        while True:
            ctypes.windll.kernel32.GetSystemPowerStatus(status)
            ctypes.windll.kernel32.SetThreadExecutionState(STAY_AWAKE if status[0] == 1 and assistant.wanted else STAY_AWAKE_OFF)
            time.sleep(30)

    def ready(icon):
        icon.visible = True
        threading.Thread(target=keep_awake, daemon=True).start()
        assistant.start()

    icon.run(ready)


if __name__ == "__main__":
    main()
