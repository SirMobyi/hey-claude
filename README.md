# Hey Claude

Say "Hey Claude" and your Amazon Echo answers with Claude. Alexa keeps working as before.

Your Mac listens for the wake phrase, sends your question to Claude, and plays the answer through the Echo over
Bluetooth. Claude runs through Claude Code with your own Claude account, so you don't need an API key.

Putting another assistant on an Echo by replacing its firmware can mean opening it up, losing Alexa and risking a speaker
that no longer starts. Hey Claude leaves the Echo's hardware and software alone, and the uninstaller removes it from your
Mac.

> "Hey Claude, what's the weather in Mumbai?"
>
> "Searching. It's 28 degrees in Mumbai with smoky haze and a light breeze."

## What you need

- A Mac with Apple silicon and macOS 14.2 or later
- An Echo, or another Alexa speaker with Bluetooth
- [Claude Code](https://code.claude.com/docs), signed in to a Claude plan that includes it
- [uv](https://docs.astral.sh/uv) and Apple's command line tools (`xcode-select --install`)
- About 1.5 GB of free space
- The Spotify app on your Mac, if you want music control

## Install

### Ask Claude to do it

Paste this into Claude Code:

```text
Install https://github.com/SirMobyi/hey-claude on this Mac for me.
```

Claude asks which wake phrase you want, runs the installer and tells you which permissions to allow.

### Do it yourself

1. Pair the Echo. Say "Alexa, pair", then connect to it in System Settings > Bluetooth.
2. Run the installer:

   ```bash
   git clone https://github.com/SirMobyi/hey-claude.git ~/hey-claude
   cd ~/hey-claude
   ./install.sh
   ```

3. Allow the microphone when macOS asks. Allow Spotify control too if you want it.
4. In System Settings > Sound, set "Play sound effects through" to your Mac's own speakers. Otherwise Mac alerts play on
   the Echo and interrupt your music.

The first install downloads about 700 MB of speech models. When it finishes, a sound wave icon appears in the menu bar.
It turns orange while Claude handles your question.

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

Claude decides when a question needs a web search. You hear "Searching" when it does, and the answer takes about seven
seconds instead of two.

To play a particular song, set an alarm or control your lights, ask Alexa.

## Choose your own wake phrase

Click the menu bar icon and choose **Change Wake Phrase**, or set it when you install:

```bash
./install.sh --wake "Hey Nova"
```

Your Mac speaks the new phrase in several voices and learns how speech recognition writes it. This takes about half a
minute. Phrases of two or three words work best. "Hey Claude" reacts fastest because it has its own detection model.

Phrases that an Echo can answer to, such as "Computer", are refused because both assistants would reply.

## Settings

Edit `~/Library/Application Support/Hey Claude/settings.json`, then choose Stop and Start in the menu.

| Setting | Default | What it does |
|---|---|---|
| `city` | empty | City for weather questions that don't name one |
| `web_search` | `true` | Lets Claude search the web |
| `daily_limit` | `150` | Most questions per day |
| `speaker` | `Echo` | Start of the speaker's Bluetooth name |
| `music_on_speaker` | `true` | Moves Spotify to the speaker if it starts on the Mac |
| `claude_model` | `haiku` | Claude model that answers |

## What it uses from your Claude plan

Listening and music commands use nothing. These are averages from the project's own tests:

| Question | Time | Tokens |
|---|---|---|
| Without a web search | 1.9 seconds | 1,350 |
| With a web search | 7.2 seconds | 14,300 |

Questions count towards your plan's normal usage limits.

## Privacy

- Wake phrase detection and speech recognition run on your Mac. Sound is never saved or uploaded.
- The text of your question goes to Claude, along with up to four recent questions and answers from the last five minutes.
- Web search is the only tool Claude gets here. It can't read your files or run commands.
- The latest questions and answers are kept in `~/Library/Logs/Hey Claude.log` until the next start.

## Limits

- The Mac has to be awake, close enough to hear you, and connected to the Echo. It listens through the Mac's microphone,
  not the Echo's.
- The Echo's light ring stays under Alexa's control.
- The Echo may say "Playing from" and your Mac's name before an answer. We haven't found an
  Alexa setting that turns this off.
- It understands English only.
- "Hey Clyde" also wakes it, and other similar phrases sometimes will.
- It has been tested with a 5th generation Echo Dot and an M4 MacBook Air.

## Update or remove

```bash
git pull && ./install.sh
./install.sh --uninstall
```

An update keeps your settings. macOS asks for permissions again if the menu bar app itself changed.

## Credits

Wake phrase model: [gdiamos/hey-claude](https://huggingface.co/gdiamos/hey-claude) (Apache 2.0). Speech:
[openWakeWord](https://github.com/dscripka/openWakeWord) and [faster-whisper](https://github.com/SYSTRAN/faster-whisper).

This is an independent project. It is not made or endorsed by Anthropic, Amazon or Spotify. The code is under the
[MIT licence](LICENSE).
