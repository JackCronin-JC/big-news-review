# Pronunciation

The voice is Kokoro, fed phonemes from misaki (G2P) with no espeak fallback (`fallback=None`).
Each word comes from `LEXICON` in `scripts/tts_kokoro.py` first, then misaki's own dictionary. A
word in neither stops the TTS step with `UNKNOWN WORDS ... add them to LEXICON`, so a new player
name can't slip through unspoken. The danger is the words misaki does know but says wrong
(Bengals, Los Angeles): only reading the phonemes catches those. Lexicon entries use misaki
notation (I = "eye", A = "ay", O = "oh", W = "ow").

## The routine for every video

1. List every proper noun in the script: players, managers, team names, cities, stadiums.
2. Run the TTS step alone and read `phonemes.json`. It records the phonemes used for every line.
3. Add a `LEXICON` entry for every name that came out wrong. Cities need the same scrutiny as
   players: misaki said "lohz AIN-jelz" for Los Angeles, and the editor caught it.
4. Possessives of lexicon names are derived automatically ("Dara's" = Dara + z). A name that
   already ends in s breaks the rule: the stem rule gives "Hegz" for "Hegs's", so `"Hegs's"` has
   its own entry.
5. Render a short sample of any line with a new name before the full render.

## Settled

| Word | Say | Source |
| --- | --- | --- |
| live | as in "alive" | the editor |
| Scody | S-Cody | the editor |
| motha | like "mother" | the editor |
| Shough | "Shuck" | checked |
| Tetairoa | teh-ty-ROH-uh | checked |
| Reichard | RYKE-urd | checked |
| Bijan | bih-ZHON | checked |
| Monangai | muh-NUNG-guy | checked |
| Vele | VAY-lay | checked |
| Nacua | nuh-KOO-uh | checked |
| Jahmyr | juh-MEER | checked |
| Los Angeles | lawss AN-juh-luhs | the editor |
| McCaffrey | muh-KAF-ree | checked |
| Nabers | NAY-burz | checked |
| Davante | duh-VAHN-tay | checked |
| Emeka | eh-MEH-kuh | checked |
| Egbuka | eg-BOO-kuh | checked |
| Boutte | BOO-tay | checked |
| Gesicki | guh-SIK-ee | checked |
| Bengals | BEN-gulz (misaki stressed the end) | checked |
| Allgeier | ALL-guy-er | checked |
| Tuten | TOO-ten | checked |
| Bhayshul | BAY-shull | checked |
| Bass | as in the fish | checked |
| Dano | DAN-oh | a guess, not confirmed |

The lexicon also holds entries for Hanson, Allen, Keon, Coleman, Ja'Marr, LaPorta, D'Andre, Zay,
Jaylen, Maye, Gibbs, Hockenson, Chubb, Metcalf, Brenton, Kenneth, Trevor, physio, Matthew,
Kayshon, Darren, Ferguson, Higgins, Pickens, Evans, Patrick, Omar, Hegs, Mahomes, Barkley, Chig,
Chuba, DeVonta, Gon, Hubbard, Jalen, Javonte, Okonkwo, Rhamondre, Saquon and Stevenson. Add new
names to it, and add a row here when the editor corrects one.
