"""Check the Week 13 Big News Zone video. Usage: python3 check_zone13.py <r5b_dir> <site_dir>

Every number shown on screen or in a caption must be on the Week 13 page; captions carry no
gendered pronouns; the MP4 is phone-safe (H.264 Main@3.1, AAC 48 kHz stereo, moov first);
the VTT has one cue per narration line.
"""
import html, json, re, subprocess, sys

R, SITE = sys.argv[1], sys.argv[2]
Z = json.load(open(f'{R}/zone_tmp/zone_text.json', encoding='utf-8'))
raw = open(f'{SITE}/week-13/index.html', encoding='utf-8').read()
page = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', raw)))
checks = 0

def nums(s):
    s = s.replace('100,000', '')
    out = re.findall(r'\d+\.\d+%?', s)                         # decimals and percentages
    out += re.findall(r'(?<![\d.])\d+-\d+(?![\d.])', s)          # records and scores like 7-2
    out += [n for n in re.findall(r'(?<![\d.\-])\d{2,}(?![\d.\-%])', s) if n not in ('2026',)]
    return out

missing = []
for s in Z['shown'] + Z['captions']:
    for n in nums(s):
        checks += 1
        if n not in page:
            missing.append((n, s))
assert not missing, f'numbers in the video that are not on the page: {missing}'
for s in Z['captions'] + Z['said']:
    assert not re.search(r'\b(he|his|him|she|her)\b', s, re.I), f'gendered pronoun: {s}'
    checks += 1
for phrase in ('TATE EXPECTATIONS', 'THE LOWEST WINNING SCORE', 'CLINCHED, SOMEHOW', 'TRADE TALK', 'IN THE HUNT', 'NEEDS A MAMMOTH'):
    assert any(phrase.lower() in s.lower() for s in Z['shown'] + Z['captions']), phrase
    checks += 1

probe = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f'{SITE}/week-13/redzone.mp4'],
                                  capture_output=True, text=True, check=True).stdout)
v = [s for s in probe['streams'] if s['codec_type'] == 'video'][0]
a = [s for s in probe['streams'] if s['codec_type'] == 'audio'][0]
assert (v['codec_name'], v['profile'], v['level'], v['pix_fmt'], v['width'], v['height']) == ('h264', 'Main', 31, 'yuv420p', 1280, 720), v
assert (a['codec_name'], a['sample_rate'], a['channels']) == ('aac', '48000', 2), a
dur = float(probe['format']['duration']); assert abs(dur - Z['seconds']) < 0.6, (dur, Z['seconds'])
head = open(f'{SITE}/week-13/redzone.mp4', 'rb').read(200000)
assert head.find(b'moov') != -1 and (head.find(b'mdat') == -1 or head.find(b'moov') < head.find(b'mdat')), 'moov atom is not before mdat (no faststart)'
vtt = open(f'{SITE}/week-13/redzone.vtt', encoding='utf-8').read()
assert vtt.startswith('WEBVTT') and vtt.count(' --> ') == len(Z['captions']) == len(Z['said']), 'vtt cues'
checks += 6
print(f'video ok: {dur:.1f}s, {len(Z["captions"])} captions, {checks} checks passed')
