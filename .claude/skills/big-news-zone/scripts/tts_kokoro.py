#!/usr/bin/env python3
"""Kokoro neural TTS for the Big News Zone.

Usage: tts_kokoro.py <lines.json> <out_dir> [voice] [speed]
lines.json is a list of strings; writes out_dir/vo00.wav ... as 44.1 kHz mono int16,
and out_dir/phonemes.json so every pronunciation can be inspected.

Pronunciation: misaki (Kokoro's own G2P) with no espeak fallback, so an unknown word
is an error rather than a guess. Names come from LEXICON (misaki notation:
I = "eye", A = "ay", O = "oh", W = "ow").
"""
import json, os, sys, subprocess
import numpy as np, soundfile as sf
from misaki import en
from kokoro_onnx import Kokoro

LEXICON = {
    # Week 13 additions
    "Jefferson": "ʤˈɛfəɹsən",
    "Ladd": "lˈæd",
    "Tate": "tˈAt",
    "Shakir": "ʃəkˈɪɹ",               # shuh-KEER
    "Khalil": "kɑlˈil",
    "McConkey": "məkˈɑŋki",           # muh-KON-kee
    # Week 12 additions
    "Barkley": "bˈɑɹkli",
    "Chig": "ʧˈɪɡ",
    "Chuba": "ʧˈubə",                 # CHOO-buh
    "DeVonta": "dəvˈɑntə",            # duh-VON-tuh
    "Gon": "ɡˈɑn",                    # X Gon' Gibbs It To Ya
    "Hubbard": "hˈʌbəɹd",
    "Jalen": "ʤˈAlən",
    "Javonte": "ʤəvˈɑntA",            # juh-VON-tay
    "Okonkwo": "OkˈɑŋkwO",            # oh-KONK-woh
    "Rhamondre": "ɹəmˈɑndɹA",         # ruh-MON-dray
    "Saquon": "səkwˈɑn",              # suh-KWON
    "Stevenson": "stˈivənsən",
    "Hegs's": "hˈɛɡzɪz",
    "Shough": "ʃˈʌk",                 # "Shuck" (the player's own pronunciation)
    "Tetairoa": "tˌɛtIɹˈOə",          # teh-ty-ROH-uh
    "McMillan": "məkmˈɪlən",
    "Reichard": "ɹˈIkəɹd",            # RYKE-urd (NFL pronunciation guide)
    "Bijan": "bɪʒˈɑn",                # bih-ZHON (the player's own correction)
    "Robinson": "ɹˈɑbɪnsən",
    "Kyle": "kˈIl",
    "Monangai": "mənˈʌŋɡI",           # muh-NUNG-guy
    "Devaughn": "dəvˈɔn",
    "Vele": "vˈAlA",                  # VAY-lay
    "Alvin": "ˈælvɪn",
    "Kamara": "kəmˈɑɹə",
    "Travis": "tɹˈævɪs",
    "Etienne": "ˈɛtiˌɛn",
    "McLaurin": "məklˈɔɹɪn",
    "Scody": "ɛskˈOdi",               # S-Cody, per the user
    "motha": "mˈʌðəɹ",                # said like "mother", per the user
    "Dara": "dˈɑɹə",
    "Dano": "dˈænO",
    "Gorvel": "ɡˈɔɹvəl",
    "Hegs": "hˈɛɡz",
    "CeeDee": "sˌidˈi",
    "Breece": "bɹˈis",
    "Mixon": "mˈɪksən",
    "Jayden": "ʤˈAdən",
    "Carnell": "kɑɹnˈɛl",
    "Bryce": "bɹˈIs",
    "Ian": "ˈiən",
    "Ballgame": "bˈɔlɡˌAm",
    "Seahawks": "sˈihˌɔks",
    "Panthers": "pˈænθəɹz",
    # Week 5
    "Hanson": "hˈænsən",              # Bot Hanson, the AI anchor
    "Allen": "ˈælən",
    "Nacua": "nəkˈuə",                # nuh-KOO-uh
    "Keon": "kˈiɑn",
    "Coleman": "kˈOlmən",
    "Ja'Marr": "ʤəmˈɑɹ",              # juh-MAR
    "LaPorta": "ləpˈɔɹtə",
    "D'Andre": "dˈɑndɹA",
    "Zay": "zˈA",
    "Jaylen": "ʤˈAlən",
    "Maye": "mˈA",
    "Jahmyr": "ʤəmˈɪɹ",               # juh-MEER
    "Gibbs": "ɡˈɪbz",
    "Hockenson": "hˈɑkənsən",
    "Chubb": "ʧˈʌb",
    "Los": "lˈɔs",                    # Los Angeles = lawss AN-juh-luhs (misaki gave "lohz AIN-jelz"; the user caught it)
    "Angeles": "ˈænʤələs",
    "Allgeier": "ˈɔlɡIəɹ",
    "Bass": "bˈæs",
    "Bengals": "bˈɛŋɡəlz",
    "Bhayshul": "bˈAʃəl",
    "Brenton": "bɹˈɛntən",
    "Davante": "dəvˈɑntA",
    "Egbuka": "ɛɡbˈukə",
    "Emeka": "ɛmˈɛkə",
    "Evans": "ˈɛvənz",
    "Higgins": "hˈɪɡɪnz",
    "Kenneth": "kˈɛnɪθ",
    "Mahomes": "məhˈOmz",
    "McCaffrey": "məkˈæfɹi",
    "Metcalf": "mˈɛtkæf",
    "Nabers": "nˈAbəɹz",
    "Omar": "ˈOmɑɹ",
    "Patrick": "pˈætɹɪk",
    "Pickens": "pˈɪkɪnz",
    "Trevor": "tɹˈɛvəɹ",
    "Tuten": "tˈutən",
    "physio": "fˈɪziˌO",
    "Matthew": "mˈæθju",
    "Kayshon": "kˈAʃɑn",
    "Boutte": "bˈutA",
    "Darren": "dˈæɹən",
    "Gesicki": "ɡəsˈɪki",
    "Ferguson": "fˈɜɹɡəsən",
}

HERE = os.path.dirname(os.path.abspath(__file__))
g2p = en.G2P(trf=False, british=False, fallback=None)


def phonemes(text):
    _, toks = g2p(text)
    out, missing = [], []
    for t in toks:
        stem = t.text[:-2] if t.text.endswith(("'s", "’s")) else None
        if t.text in LEXICON:
            ph = LEXICON[t.text]
        elif stem in LEXICON:                       # possessive of a lexicon name: Dara's -> dˈɑɹə + z
            ph = LEXICON[stem] + ("s" if LEXICON[stem][-1] in "ptkfθ" else "z")
        else:
            ph = t.phonemes
        if not ph or "❓" in ph:
            missing.append(t.text)
            ph = ""
        out.append(ph + (" " if t.whitespace else ""))
    if missing:
        raise SystemExit(f"UNKNOWN WORDS in {text!r}: {missing} — add them to LEXICON")
    res = "".join(out).strip()
    assert "❓" not in res, (text, res)
    return res


def main():
    lines, out_dir = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]
    voice = sys.argv[3] if len(sys.argv) > 3 else "am_michael"
    speed = float(sys.argv[4]) if len(sys.argv) > 4 else 1.12
    os.makedirs(out_dir, exist_ok=True)
    k = Kokoro(f"{HERE}/kokoro-v1.0.onnx", f"{HERE}/voices-v1.0.bin")
    record = []
    for i, text in enumerate(lines):
        ph = phonemes(text)
        audio, sr = k.create(ph, voice=voice, speed=speed, is_phonemes=True)
        raw = f"{out_dir}/raw{i:02d}.wav"
        sf.write(raw, audio, sr)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-ar", "44100", "-ac", "1", "-sample_fmt", "s16",
                        f"{out_dir}/vo{i:02d}.wav"], check=True)
        os.remove(raw)
        record.append(dict(text=text, phonemes=ph))
    json.dump(record, open(f"{out_dir}/phonemes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(lines)} lines -> {out_dir} ({voice}, speed {speed})")


if __name__ == "__main__":
    main()
