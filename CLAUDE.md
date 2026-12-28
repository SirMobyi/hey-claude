# Installing this for someone

Someone who pastes this repository's link and asks you to install it wants Hey Claude running on their computer. It works on
Macs with Apple silicon and on Windows PCs with an Intel or AMD processor. For anything else, say so and stop.

1. Ask two things in one message: which wake phrase they want (default "Hey Claude") and which city to use for weather
   (optional). Skip anything they already told you.
2. Clone the repository somewhere permanent, such as `hey-claude` in their home folder. Read the installer before running it:
   `install.sh` on a Mac, `install.ps1` on Windows.
3. Run it, adding the wake phrase and city as needed. The first run downloads about 700 MB, so run it in the background. It
   never needs sudo or administrator rights.
   - Mac: `./install.sh --wake "Hey Nova" --city Pune`
   - Windows: `powershell -ExecutionPolicy Bypass -File install.ps1 -Wake "Hey Nova" -City Pune`
4. If it prints `Stopped:`, the message names what is missing. Ask before installing a missing tool for them.
5. Tell them what only they can do:
   - sign in to Claude Code with their own account, if the installer says it isn't signed in: run `claude` in a terminal
   - pair the Echo: say "Alexa, pair", then connect to it in the computer's Bluetooth settings
   - Mac: allow the microphone, and Spotify control if macOS asks. In System Settings > Sound, set "Play sound effects
     through" to the Mac's own speakers, or alerts will interrupt music
   - Windows: let desktop apps use the microphone in Settings > Privacy & security > Microphone
6. Check that the log contains `Ready.`, then have them say the wake phrase followed by "what's the capital of Japan?". The log
   is `~/Library/Logs/Hey Claude.log` on a Mac and `%LOCALAPPDATA%\Hey Claude\Hey Claude.log` on Windows.

Don't click permission prompts for them, and don't read out or store their Claude sign-in.

# Working on the code

- `assistant.py`: listening, wake phrase, Claude and music, the same on both systems.
- `mac.py` and `windows.py`: speech, sound outputs and Spotify. Both offer the same functions, so change them together.
- `app/HeyClaude.swift` is the Mac's menu bar app and `app/tray.pyw` the Windows tray app. `app/soundctl.swift` reads and
  switches the Mac's sound output.
- The installed copy is in `~/Library/Application Support/Hey Claude` or `%LOCALAPPDATA%\Hey Claude`. Run the installer again to
  update it.
- Silent tests that use no plan: `test_commands.py`, `test_music.py`, `test_claude.py`, `test_windows.py` (Windows only) and
  `test_wake.py Samantha Daniel` (David Zira on Windows; add `--music` for background music).
- `test_usage.py` asks Claude about nine questions. `test_full.py` plays through the speaker.
- Copy `tests` into the installed copy and run them there. GitHub runs the silent ones on both systems after every push.
