# Hey Claude

Say "Hey Claude" and your Amazon Echo answers with Claude. Alexa keeps working as before.

Your computer listens for the wake phrase, sends your question to Claude, and plays the answer through the Echo over
Bluetooth. Claude runs through Claude Code with your own Claude account, so you don't need an API key.

Putting another assistant on an Echo by replacing its firmware can mean opening it up, losing Alexa and risking a speaker
that no longer starts. Hey Claude leaves the Echo's hardware and software alone, and the uninstaller removes it from your
computer.

> "Hey Claude, what's the weather in Mumbai?"
>
> "Searching. It's 28 degrees in Mumbai with smoky haze and a light breeze."

## What you need

- One of these computers:
  - a Mac with Apple silicon and macOS 14.2 or later
  - a PC with an Intel or AMD processor and Windows 10 (version 1809) or later
- An Echo, or [another Bluetooth speaker](#use-another-bluetooth-speaker)
- [Claude Code](https://code.claude.com/docs), signed in to your own Claude account on a plan that includes it
- [uv](https://docs.astral.sh/uv)
- On a Mac, Apple's command line tools (`xcode-select --install`)
- About 1.5 GB of free space
- The Spotify app on the same computer, if you want music control

## Install

### Ask Claude to install it

Paste this into Claude Code:

```text
Install https://github.com/SirMobyi/hey-claude on this computer for me.
```

Claude asks which wake phrase you want, runs the installer and tells you which permissions to allow.

### Install it yourself

First pair the Echo. Say "Alexa, pair", then connect to it in your computer's Bluetooth settings.

**On a Mac**

```bash
git clone https://github.com/SirMobyi/hey-claude.git ~/hey-claude
cd ~/hey-claude
./install.sh
```

Allow the microphone when macOS asks. Allow Spotify control too if you want it. Then open System Settings > Sound and set
"Play sound effects through" to your Mac's own speakers. Otherwise, Mac alerts play on the Echo and interrupt your music.

**On Windows**

```powershell
git clone https://github.com/SirMobyi/hey-claude.git $HOME\hey-claude
cd $HOME\hey-claude
powershell -ExecutionPolicy Bypass -File install.ps1
```

In Settings > Privacy & security > Microphone, let desktop apps use the microphone. In Settings > System > Sound, choose the
Echo as the output if you want Spotify on your PC to play through it.

The first install downloads about 700 MB of speech models. When it finishes, a sound wave icon appears in the Mac's menu bar
or near the Windows clock. It turns orange while Claude handles your question.

## Things to ask

Start each question with your wake phrase. You can also say the phrase alone, wait for the chime, and then ask.

| To try | Say |
|---|---|
| A quick answer | "Why do cats purr?" |
| An explanation | "Explain inflation like I'm ten." |
| An idea | "What can I cook with eggs and rice?" |
| A follow-up | "Who painted the Mona Lisa?" and then "Where can I see it?" |
| The weather | "What's the weather in Bengaluru?" |
| The news | "What's the top news in India today?" |
| Spotify | "Resume Spotify", "Skip this song", "Volume 40", "What song is this?" |

Claude decides whether a question needs a web search. If it does, you hear "Searching", and the answer takes about seven
seconds instead of two.

To play a particular song, set an alarm or control your lights, ask Alexa.

## Choose your own wake phrase

Click the Hey Claude icon and choose **Change Wake Phrase**, or set it when you install:

```bash
./install.sh --wake "Hey Nova"
```

On Windows, add `-Wake "Hey Nova"` to the install command.

Your computer speaks the new phrase in several voices and learns how speech recognition writes it. This takes about half a
minute. Phrases of two or three words work best. "Hey Claude" reacts fastest because it has its own detection model.

Phrases that an Echo can answer to, such as "Computer", are refused because both assistants would reply.

## Use another Bluetooth speaker

The speaker only plays the sound, so it doesn't have to be an Echo. Connect it in your computer's Bluetooth settings, then
put the start of its name in `settings.json` (see [Settings](#settings)):

```json
{"speaker": "JBL"}
```

If the file already has other settings, change only the `speaker` line. Choose Stop and Start in the menu afterwards.

You can still ask questions, search the web and control Spotify. Without Alexa, you can't ask for a particular song or set
an alarm. Hey Claude uses one speaker at a time and has only been tested with an Echo. A speaker that turns itself off when
it's quiet may miss the start of an answer.

## Settings

Edit `settings.json`, then choose Stop and Start in the menu. The file is in `~/Library/Application Support/Hey Claude` on a
Mac and `%LOCALAPPDATA%\Hey Claude` on Windows. If it isn't there yet, create it with only the settings you want to change,
such as `{"city": "Pune"}`.

| Setting | Default | What it does |
|---|---|---|
| `city` | empty | City for weather questions that don't name one |
| `web_search` | `true` | Lets Claude search the web |
| `daily_limit` | `150` | Most questions per day |
| `speaker` | `Echo` | Start of the speaker's Bluetooth name (on Windows, any part of it) |
| `music_on_speaker` | `true` | Mac only: moves Spotify to the speaker if it starts on the Mac |
| `keep_mac_sounds` | `false` | Mac only: when the Echo connects, videos and other Mac sounds stay on the Mac instead of moving to the Echo |
| `claude_model` | `haiku` | Claude model that answers |

## What it uses from your Claude plan

Listening and music commands use none of your plan. These are averages from the project's own tests on a Mac:

| Question | Time | Tokens |
|---|---|---|
| Without a web search | 1.9 seconds | 1,350 |
| With a web search | 7.2 seconds | 14,300 |

Questions count towards your plan's normal usage limits.

## Privacy

- Wake phrase detection and speech recognition run on your computer. Sound is never saved or uploaded.
- The text of your question goes to Claude, along with up to four recent questions and answers from the last five minutes.
- Web search is the only tool Claude gets here. It can't read your files or run commands. On a Mac, it's also blocked from
  opening your personal folders, such as Documents and Downloads.
- The latest questions and answers are kept in a log file on your computer until the next start. To read it,
  choose **Show What It Heard** in the menu.

## Limits

- The computer has to be awake, close enough to hear you, and connected to the Echo. It listens through the computer's
  microphone, not the Echo's.
- Alexa controls the Echo's light ring.
- The Echo may say "Playing from" and your computer's name before an answer. We haven't found an
  Alexa setting that turns this off.
- After an answer, "Alexa, resume" can start whatever you last played on your computer, such as a paused video, instead of
  Spotify. Say "Hey Claude, resume Spotify" to get your music back.
- It understands English only.
- "Hey Clyde" also wakes it, and other similar phrases sometimes will.
- Speech recognition is slower on a PC. It took about two seconds per question on our Windows test machine, on top of the
  times above.
- On Windows, "volume 40" changes Spotify's volume on the PC, not the Echo's own volume.
- The Mac version has been tested with a 5th generation Echo Dot and an M4 MacBook Air. The Windows version is newer. Its
  installer, speech and wake phrases pass automated tests on Windows, but it has not yet been tried with a real Echo.

## Update or remove

| | Mac | Windows |
|---|---|---|
| Update | `git pull`, then `./install.sh` | `git pull`, then the install command |
| Remove | `./install.sh --uninstall` | the install command with `-Uninstall` added |

An update keeps your settings. macOS asks for permissions again if the menu bar app itself changed.

## Credits

Wake phrase model: [gdiamos/hey-claude](https://huggingface.co/gdiamos/hey-claude) (Apache 2.0). Speech:
[openWakeWord](https://github.com/dscripka/openWakeWord) and [faster-whisper](https://github.com/SYSTRAN/faster-whisper).

This is an independent project. It is not made or endorsed by Anthropic, Amazon or Spotify. The code is under the
[MIT licence](LICENSE).
