# Installing this for someone

Someone who pastes this repository's link and asks you to install it wants Hey Claude running on their Mac.

1. Ask two things in one message: which wake phrase they want (default "Hey Claude") and which city to use for weather
   (optional). Skip anything they already told you.
2. Clone the repository somewhere permanent, such as `~/hey-claude`, and read `install.sh` before running it.
3. Run `./install.sh`, adding `--wake "Hey Nova"` and `--city Pune` as needed. The first run downloads about 700 MB, so
   run it in the background. It never needs sudo.
4. If it prints `Stopped:`, the message names what is missing. Ask before installing a missing tool for them.
5. Tell them what only they can do:
   - pair the Echo: say "Alexa, pair", then connect to it in System Settings > Bluetooth
   - allow the microphone, and Spotify control if macOS asks
   - in System Settings > Sound, set "Play sound effects through" to the Mac's own speakers, or alerts will interrupt music
6. Check that `~/Library/Logs/Hey Claude.log` contains `Ready.`, then have them say the wake phrase followed by "what's the
   capital of Japan?".

Don't click permission prompts for them, and don't read out or store their Claude sign-in.

# Working on the code

- `assistant.py`: listening, wake phrase, Claude, Spotify and speech. `app/HeyClaude.swift`: the menu bar app that runs it.
  `app/soundctl.swift`: reads and switches the Mac's sound output.
- The installed copy is in `~/Library/Application Support/Hey Claude`. Run `./install.sh` again to update it.
- Silent tests: `tests/test_commands.py`, `tests/test_wake.py Samantha Daniel` (add `--music` for background music).
- `tests/test_usage.py` asks Claude about nine questions. `tests/test_full.py` plays through the speaker.
- Run them from a folder that has `.venv`, `models` and `soundctl`, such as the installed copy.
