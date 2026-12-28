"""Which sentences count as music controls. Silent, touches nothing."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
from assistant import music_command
WANT = {
 "resume Spotify": "play", "Resume Spotify.": "play", "Can you resume the music, please?": "play", "play": "play", "Continue playing.": "play", "play my music on Spotify": "play",
 "pause": "pause", "Stop the music.": "pause", "Pause Spotify please": "pause", "stop playing": "pause",
 "next song": "next", "Skip this song.": "next", "play the next track": "next", "skip": "next", "Next.": "next",
 "previous song": "previous", "Go back to the previous track": "previous", "play the last song": "previous",
 "turn it up": "louder", "Volume up": "louder", "turn up the volume": "louder", "louder": "louder", "turn the music up": "louder",
 "turn it down": "quieter", "turn down the music": "quieter", "Lower the volume.": "quieter", "make it quieter": "quieter",
 "set the volume to 40": "volume", "Volume 40%.": "volume", "turn the volume to 40 percent": "volume",
 "What's playing?": "what", "What song is this?": "what", "what is this song called": "what", "What’s playing right now?": "what",
 # these must go to Claude
 "Play Blinding Lights": None, "play some jazz": None, "Why did they stop the music at the Oscars?": None, "What is the next song on the album?": None,
 "Who wrote this song?": None, "How do I pause a subscription?": None, "What is volume in physics?": None, "What's up?": None, "What happened last week?": None,
 "Stop smoking tips": None, "How do I turn down a job offer?": None, "What comes next after a master's degree?": None, "Start a story about a dragon": None,
}
bad = [(q, w, music_command(q)) for q, w in WANT.items() if (music_command(q) or (None,))[0] != w]
assert music_command("Volume 40%.")[1] == 40
print(f"commands: {len(WANT) - len(bad)} of {len(WANT)} right"); [print("WRONG", b) for b in bad]
