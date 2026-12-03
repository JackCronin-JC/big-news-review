---
name: big-news-zone
description: Make the Big News Zone, the Big News Review's weekly whip-around video presented by Bot Hanson, an original AI robot anchor. Writes the scenes from the week page, checks pronunciation in the phonemes, renders with the Kokoro voice, encodes for phones (H.264, AAC, faststart, captions, poster), and checks that every number in the video is on the page. Use whenever a week's page is being made, since the video is expected every week, and whenever the editor mentions the video, the zone, Bot Hanson, the whip-around, RedZone, captions or a mispronounced name.
---

# Big News Zone: the weekly video

A three-to-four-minute whip-around of the week, jumping from game to game with scores on screen
and captions underneath. It is presented by Bot Hanson, an original boxy robot drawn in code,
with a stock Kokoro voice. It goes in the `#zone` section of the week page as `redzone.mp4`,
`redzone.vtt` and `redzone-poster.jpg`. The editor expects it every week.

Two rules shape everything here:

- The video may only say numbers that the page says. It is a performance of the page, not a
  second source, so one claims checker covers both.
- Bot Hanson is not a real broadcaster, and must never look or sound like one. See
  `references/video-format.md`.

## One-time setup (per machine)

The renderer expects a work folder with `scripts/`, `site/` (the repo), `tts/` (the voice) and
`zone_tmp/`. Build it under `.bnr/zone`, from the repo root:

```bash
mkdir -p .bnr/zone/scripts .bnr/zone/tts .bnr/zone/shots
ln -s ../.. .bnr/zone/site
ln -s ../../../.claude/skills/big-news-zone/scripts/tts_kokoro.py .bnr/zone/tts/tts_kokoro.py
python3.12 -m venv .bnr/zone/tts/venv
.bnr/zone/tts/venv/bin/pip install -r .claude/skills/big-news-zone/scripts/requirements.txt
# then put kokoro-v1.0.onnx and voices-v1.0.bin (kokoro-onnx releases) in .bnr/zone/tts/
```

Python must be 3.12, because spaCy doesn't build on 3.14. `ffmpeg` and `ffprobe` must be on
`PATH`. The `tts_kokoro.py` link keeps `LEXICON` edits in the repo, where they are committed.

## Each week

From the repo root, with `BNR_WEEK=N` exported, the page's copy final, and the week's facts in
`$BNR_DATA`. `Z=.claude/skills/big-news-zone`.

1. **Scenes.** Copy the newest `templates/week-*/zone*_scenes.py` to
   `.bnr/zone/scripts/zoneN_scenes.py`. Update its data file names, then write the scenes from
   the page: the opening, the stories in page order, Trade Talk, Road to Glory, and the wrap.
   Spoken lines are short. Captions carry the numbers, and every one of them is on the page.
2. **Splice** the scenes into the renderer:
   ```bash
   python3 $Z/scripts/splice_zone.py $Z/scripts/render_zone_base.py \
     .bnr/zone/scripts/zoneN_scenes.py .bnr/zone/scripts/render_zoneN.py
   ```
   The poster frame (scene index and beat) is set in `splice_zone.py`: point it at the scene
   with the most on screen. Its asserts reject `'A["'` in the scenes, so don't name a variable
   like `EXA[`.
3. **Voice and preview.** This runs the TTS step, then saves the frames you ask for to
   `.bnr/zone/shots/`, and prints the scene starts and total length:
   ```bash
   PREVIEW="0:0.5,3:0.5" .bnr/zone/tts/venv/bin/python .bnr/zone/scripts/render_zoneN.py
   ```
   Read `.bnr/zone/zone_tmp/phonemes.json` for every proper noun, places included. Follow
   `references/pronunciation.md`: fix names in `LEXICON`, then preview again.
4. **Render** into `week-N/`:
   ```bash
   .bnr/zone/tts/venv/bin/python .bnr/zone/scripts/render_zoneN.py
   ```
5. **Check.** Copy the newest `check_zone*.py` to `.bnr/zone/scripts/check_zoneN.py`, adapt it,
   and run `python3 .bnr/zone/scripts/check_zoneN.py .bnr/zone .`. It asserts that every
   on-screen and caption number is on the page, along with the codec, level, faststart and
   captions. Scan the captions for `\b(he|his|him|she|her)\b`.
6. **Page.** Give the weekly build the zone intro: what the video covers, how long it runs, and
   that Bot Hanson is an AI anchor and not a real broadcaster. Rebuild the page and re-run its
   claims checker.
7. **Keep it.** Save `zoneN_scenes.py` and `check_zoneN.py` as `templates/week-N/`, and delete
   the older template folder.

## Scripts

| Script | Role |
| --- | --- |
| `scripts/render_zone_base.py` | The renderer: Bot Hanson, scene drawing, audio mix, ffmpeg encode, captions, poster. Scenes are spliced in between its `data` and `audio` markers. |
| `scripts/splice_zone.py` | Splices a week's scenes into the base and sets the week labels (from `BNR_WEEK`) and the poster frame. |
| `scripts/tts_kokoro.py` | Kokoro TTS with misaki phonemes, `LEXICON`, `phonemes.json`. |
| `scripts/requirements.txt` | The voice and renderer environment, pinned. |
| `templates/week-*/zone*_scenes.py` | The newest week's scenes, the starting point for the next. |
| `templates/week-*/check_zone*.py` | The newest week's video check. |

## References

- `references/video-format.md`: the host, structure and length, encoding, the page embed, and
  the voice setup.
- `references/pronunciation.md`: the pronunciation routine and the list of settled names.
