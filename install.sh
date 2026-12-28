#!/bin/zsh
# Installs Hey Claude for the current user, or updates it. Nothing needs sudo.
#   ./install.sh                      install or update
#   ./install.sh --wake "Hey Nova"    choose the wake phrase
#   ./install.sh --city Pune          default city for weather
#   ./install.sh --no-open            don't start it afterwards
#   ./install.sh --uninstall          remove everything it installed
set -e
cd "$(dirname "$0")"

APP="$HOME/Applications/Hey Claude.app"
ENGINE="$HOME/Library/Application Support/Hey Claude"
ID=local.heyclaude.menubar
SPEECH_FILES=https://github.com/dscripka/openWakeWord/releases/download/v0.5.1

say_step() { print -P "%B==>%b $1"; }
fail() { print -u2 "Stopped: $1"; exit 1; }
fetch() {      # URL, where to put it, SHA-256
  echo "$3  $2" | shasum -a 256 -c - >/dev/null 2>&1 && return 0
  print "    ${2:t}"
  curl -fsSL --connect-timeout 8 --retry 6 --retry-all-errors --retry-delay 1 -o "$BUILD/download" "$1" || fail "couldn't download $1"
  echo "$3  $BUILD/download" | shasum -a 256 -c - >/dev/null || fail "${2:t} didn't match its checksum."
  mv "$BUILD/download" "$2"
}
quit_app() {
  pkill -f "$APP/Contents/MacOS/HeyClaude" || return 0
  for i in {1..20}; do pgrep -f "$ENGINE/.venv/bin/python -u assistant.py" >/dev/null || return 0; sleep 0.5; done
}

wake="" city="" open=1 uninstall=0
while (( $# )); do
  case $1 in
    --wake) wake=$2; shift 2 || fail "--wake needs a phrase" ;;
    --city) city=$2; shift 2 || fail "--city needs a name" ;;
    --no-open) open=0; shift ;;
    --uninstall) uninstall=1; shift ;;
    *) fail "unknown option $1 (see the top of install.sh)" ;;
  esac
done

if (( uninstall )); then
  quit_app
  # if music was moved to the speaker, give the Mac its own sound output back
  [[ -f "$ENGINE/mac-output.txt" ]] && "$ENGINE/soundctl" output "$(head -1 "$ENGINE/mac-output.txt")"
  [[ -x "$APP/Contents/MacOS/HeyClaude" ]] && "$APP/Contents/MacOS/HeyClaude" --forget
  rm -rf "$APP" "$ENGINE" "$HOME/Library/Logs/Hey Claude.log" "$HOME/Library/Caches/hey-claude.lock"
  defaults delete $ID 2>/dev/null || true
  tccutil reset All $ID >/dev/null 2>&1 || true
  echo "Hey Claude is removed."
  exit 0
fi

say_step "Checking this Mac"
autoload -Uz is-at-least
is-at-least 14.2 "$(sw_vers -productVersion)" || fail "Hey Claude needs macOS 14.2 or later."
[[ $(uname -m) == arm64 ]] || fail "Hey Claude needs a Mac with Apple silicon (M1 or later)."
xcode-select -p >/dev/null 2>&1 || fail "Apple's command line tools are missing. Run: xcode-select --install"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
command -v uv >/dev/null || fail "uv is missing. Run: brew install uv   (or see https://docs.astral.sh/uv)"
command -v claude >/dev/null || fail "Claude Code is missing. See https://code.claude.com/docs"
signed_in=1; claude auth status 2>/dev/null | grep -q '"loggedIn": *true' || signed_in=0

say_step "Building the menu bar app"
BUILD=$(mktemp -d); trap 'rm -rf "$BUILD"' EXIT
swiftc -O -swift-version 5 app/soundctl.swift -o "$BUILD/soundctl"
# macOS ties permissions to the exact build, so only replace the app when its source has changed
SOURCE=$(cat app/HeyClaude.swift app/Info.plist | shasum -a 256 | cut -d' ' -f1)
rebuilt=0
if [[ "$(cat "$APP/Contents/Resources/source.txt" 2>/dev/null)" != "$SOURCE" ]]; then
  rebuilt=1
  mkdir -p "$BUILD/Hey Claude.app/Contents/"{MacOS,Resources}
  swiftc -O -swift-version 5 app/HeyClaude.swift -o "$BUILD/Hey Claude.app/Contents/MacOS/HeyClaude"
  cp app/Info.plist "$BUILD/Hey Claude.app/Contents/Info.plist"
  echo $SOURCE > "$BUILD/Hey Claude.app/Contents/Resources/source.txt"
  codesign --force --sign - "$BUILD/Hey Claude.app" 2>/dev/null
fi

say_step "Installing the speech tools (the first time downloads about 700 MB)"
quit_app
mkdir -p "$ENGINE/models" "$HOME/Applications"
[[ -x "$ENGINE/.venv/bin/python" ]] || uv venv -q --python 3.12 "$ENGINE/.venv"
uv pip install -q --python "$ENGINE/.venv/bin/python" -r requirements.txt
fetch https://huggingface.co/gdiamos/hey-claude/resolve/0dea8e4d7c7814a8f6d6168e41bff70f7d8858e6/hey_claude.onnx \
  "$ENGINE/models/hey_claude.onnx" fe44a8d9c90f55b15b833ed63b97c6be1567d7a77129dd4e0e5fa3f73b23a8b4
SHARED=$(echo "$ENGINE"/.venv/lib/python3.12/site-packages/openwakeword/resources); mkdir -p "$SHARED/models"
fetch $SPEECH_FILES/melspectrogram.onnx "$SHARED/models/melspectrogram.onnx" ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f
fetch $SPEECH_FILES/embedding_model.onnx "$SHARED/models/embedding_model.onnx" 70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f
fetch $SPEECH_FILES/silero_vad.onnx "$SHARED/models/silero_vad.onnx" a35ebf52fd3ce5f1469b2a36158dba761bc47b973ea3382b3186ca15b1f5af28
cp assistant.py mac.py "$BUILD/soundctl" "$ENGINE/"
cd "$ENGINE"
print "    speech recognition, the largest part"
.venv/bin/python assistant.py --download 2>&1 | grep -E '^!|Error' && fail "the speech recognition model couldn't be downloaded. Run this again to carry on."
[[ -n $city ]] && .venv/bin/python assistant.py --set city "$city"
[[ -n $wake ]] && { .venv/bin/python assistant.py --set-wake="$wake" 2>&1 | grep -E '^(!|Wake phrase set|Learning)'; }

if (( rebuilt )); then
  rm -rf "$APP"
  cp -R "$BUILD/Hey Claude.app" "$APP"
  tccutil reset Microphone $ID >/dev/null 2>&1 || true      # so macOS asks again instead of silently refusing the new build
  tccutil reset AppleEvents $ID >/dev/null 2>&1 || true
fi
(( open )) && open "$APP"

say_step "Done"
(( open )) && echo "Look for the sound wave icon in the menu bar. Allow the microphone, and Spotify control if macOS asks."
(( signed_in )) || echo "Claude Code isn't signed in yet. Run: claude   then sign in."
say -a '?' 2>&1 | grep -qE '^ *[0-9]+ Echo' || echo "No Echo is connected. Say \"Alexa, pair\", then connect to it in System Settings > Bluetooth."
exit 0
