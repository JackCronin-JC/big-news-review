# Video format

The Big News Zone is a whip-around of the week: short scenes jumping from game to game, with
on-screen scores and captions, presented by Bot Hanson.

## Contents

1. The host
2. Structure
3. Encoding
4. On the page
5. Voice setup

## 1. The host

Bot Hanson is an original boxy robot drawn in code (PIL), not a likeness of any real broadcaster.
The voice is a stock Kokoro voice, not an imitation of anyone. The page says plainly that Bot
Hanson is an AI anchor. The editor once asked for an imitation of a real RedZone host; that was
declined, and Bot Hanson is the answer to that request. Keep it that way.

## 2. Structure

- `zoneN_scenes.py` holds the week's data and scenes: an opening, one scene per story or game
  (each a list of spoken lines with their caption text), the standing features (Trade Talk, Road
  to Glory), and the wrap ("That's the whip-around!").
- `splice_zone.py` inserts the scenes into the base renderer. The splice asserts that the
  string `'A["'` does not appear in the scenes, so don't name a variable `EXA` or anything else
  ending in `A` and followed by `[`.
- Length has grown from about 2:20 in early weeks to 3:06 for Week 9 and 4:08 for Week 12
  (which also covered two missed weeks).
- Every number spoken or shown must appear on the page. When a scene shows per-player figures,
  add that breakdown to the page copy.
- Names or "they", never gendered pronouns, in both the lines and the captions.

## 3. Encoding (phones first)

| Setting | Value |
| --- | --- |
| Frame | 1280x720, 30 fps |
| Video | H.264 Main profile, level 3.1, GOP 60 |
| Audio | AAC 128k, 48 kHz, stereo |
| Container | MP4 with `+faststart` |
| Captions | `redzone.vtt` (WebVTT) |
| Poster | `redzone-poster.jpg`, a frame where the most is on screen (Week 12: Road to Glory with every team on the board) |

GitHub Pages answers range requests with 206, so seeking works on phones. On a Mac, `avconvert`
(AVFoundation) can stand in for checking that an iPhone will decode the file.

## 4. On the page

```html
<video class="zone-video" controls playsinline preload="metadata" poster="redzone-poster.jpg">
  <source src="redzone.mp4" type="video/mp4">
  <track kind="captions" src="redzone.vtt" srclang="en" label="English" default>
  <a href="redzone.mp4">Download the Week N whip-around (MP4)</a>
</video>
```

Above it, an intro says what the video covers, how long it runs, and that Bot Hanson is a robot,
not a real broadcaster, and that every number it says is on the page.

## 5. Voice setup (once per machine)

- Python 3.12 virtual environment. spaCy, which misaki needs, won't build on 3.14. Install from
  `scripts/requirements.txt`; the system Python has no numpy, so pillow and numpy go in the venv.
- Kokoro model files `kokoro-v1.0.onnx` and `voices-v1.0.bin`, from the kokoro-onnx releases.
  They are large and git-ignored.
- Don't use the espeakng-loader bundled with the TTS packages: its library ignores the data
  path. Homebrew `espeak-ng` needs the Xcode licence accepted first. With misaki's
  `fallback=None` neither is needed.
- Voice `am_fenrir` at speed 1.15 (the renderer's `VOICE, SPEED`). The macOS `say` voice was
  rejected as robotic.
