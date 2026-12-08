"""One-off: cut the round-one scenes (src/round1/) down to themed backdrops plus the shooter, and write stage1..5.svg.
The shared layers (target slot, points panel, verdict ticket) are added by build_hunt.py at @@COMMON:cx:fy:vx:vy@@."""
import os, re, sys
import xml.etree.ElementTree as ET
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, 'round1')
def rd(n): return open(os.path.join(R, n), encoding='utf-8').read()
def cut(s, a, b):  # remove from marker a up to (not including) marker b
    i = s.index(a); j = s.index(b, i); return s[:i] + s[j:]
def label(s, text):
    return re.sub(r'aria-label="[^"]*"', 'aria-label="%s"' % text, s, count=1)
def sub1(s, old, new):
    assert old in s, old[:60]; return s.replace(old, new, 1)

# ---- 1 safari (Hegs): jeep and Hegs on the left with a rifle, acacia moved to the target's side
s = rd('scene1.svg')
s = label(s, 'The Safari route player: a golden savanna at sunset, a green safari jeep marked with the winner\'s name, and a hunter in a pith helmet with a rifle taking aim at the loser\'s mascot.')
acacia = s[s.index('<!-- acacia -->'):s.index('<!-- jeep: back layer')]
s = s.replace(acacia, '<g transform="translate(150,0)">' + acacia + '</g>\n')
s = cut(s, '<!-- lion -->', '<!-- jeep: front layer -->')
s = cut(s, '<!-- dust, bubble', '</svg>')
s = sub1(s, '<!-- jeep: back layer (seats, guide, Hegs) -->', '<g class="shooter"><g transform="translate(-152,0)">\n<!-- jeep: back layer -->')
s = re.sub(r'<g class="s1-bino">.*?</g>\n', '<path class="ol" stroke="#d2b068" stroke-width="4.4" d="M214 104L222 105"/>\n<g transform="translate(220,104) rotate(6)"><g class="s1-rifle"><rect class="o" x="-10" y="-2.6" width="13" height="5.4" rx="1.5" fill="#7a4a22"/><rect class="o" x="3" y="-1.6" width="35" height="3.2" rx="1" fill="#3a3f44"/><rect class="o" x="14" y="-4.4" width="9" height="2.8" rx="1" fill="#3a3f44"/></g></g>\n', s, count=1, flags=re.S)
s = sub1(s, '<text x="227" y="141"', '<text class="who" x="227" y="141"')
s = s.replace('</svg>', '</g></g>\n@@COMMON:232:150:62:50@@\n'
  '<g transform="translate(104,109)"><g class="s1-bul"><circle r="2.4" fill="#ffe27a" stroke="#2a1f16" stroke-width=".8"/><path d="M-9 0H-3" stroke="#fff" stroke-width="1.2"/></g></g>\n'
  '<g transform="translate(120,92)"><g class="s1-pop"><path class="o" fill="#FFE066" d="M0-15L5-9 12-12 10-4 18-1 11 3 14 10 6 8 3 16-2 9-9 13-8 5-16 1-9-3-12-10-5-8Z"/><text y="4" font-size="11" fill="#B3261E">POP!</text></g></g>\n</svg>')
open(os.path.join(H, 'stage1.svg'), 'w').write(s)

# ---- 2 bowhunter (Jake): the stand, the bow, the arrow
s = rd('scene2.svg')
s = label(s, 'The Bowhunter route player: a misty dawn forest. A camo bowhunter in a tree stand, wearing the winner\'s name on an orange cap, draws a compound bow at the loser\'s mascot in the clearing. An empty stand across the clearing flies a SCODY flag.')
s = cut(s, '<!-- buck -->', '<!-- arrow stuck in the tree')
s = cut(s, '<g transform="translate(190,128)"><g class="s2-bu">', '</svg>')
s = sub1(s, '<g transform="translate(60,64)"><g class="s2-aim">', '<g class="shooter"><g transform="translate(60,64)"><g class="s2-aim">')
s = sub1(s, '<text x="56" y="47.2"', '<text class="who" x="56" y="47.2"')
s = s.replace('</svg>', '</g>\n<g class="s2-mist2"><ellipse cx="200" cy="140" rx="120" ry="7" fill="#fff" opacity=".28"/></g>\n@@COMMON:214:152:56:24@@\n</svg>')
open(os.path.join(H, 'stage2.svg'), 'w').write(s)

# ---- 3 duck hunt (Conor): blind, waders, shotgun, the dog
s = rd('scene3.svg')
s = label(s, 'The Duck Hunt route player: an autumn marsh. A hunter in waders and a cap showing the winner\'s name aims a shotgun from a wooden blind at the loser\'s mascot on the pond, while a retriever wags and a pickup truck on the far bank carries crates stencilled 37.10.')
s = cut(s, '<!-- ducks -->', '<!-- Conor -->')
s = cut(s, '<!-- ticket on the water', '</svg>')
s = sub1(s, '<!-- Conor -->\n<g class="s3-conor">', '<g class="shooter"><g class="s3-conor">')
s = sub1(s, '<text x="54" y="71.8"', '<text class="who" x="54" y="71.8"')
s = re.sub(r'<g class="s3-tkd".*?</g></g>\n', '', s, count=1, flags=re.S)
i = s.index('<!-- dog -->'); s = s[:i] + '</g>\n' + s[i:]
s = s.replace('</svg>', '@@COMMON:168:146:54:38@@\n'
  '<g transform="translate(101,105)"><g class="s3-pel"><circle cx="0" cy="0" r="1.8" fill="#2a1f16"/><circle cx="-4" cy="3" r="1.6" fill="#2a1f16"/><circle cx="-4" cy="-3" r="1.6" fill="#2a1f16"/><circle cx="-8" cy="0" r="1.4" fill="#2a1f16"/></g></g>\n'
  '<g transform="translate(120,92)"><g class="s3-bang"><path class="o" fill="#FFE066" d="M0-18L6-10 15-15 13-5 23-2 14 3 19 12 8 9 4 19-1 10-10 16-9 6-20 3-11-3-15-12-5-9Z"/><text y="5" font-size="14" fill="#B3261E">BANG!</text></g></g>\n</svg>')
open(os.path.join(H, 'stage3.svg'), 'w').write(s)

# ---- 4 royal hunt (Scody): falconer, castle, meadow
s = rd('scene4.svg')
s = label(s, 'The Royal Hunt route player: a medieval meadow below a castle with fluttering pennants. A noble in a blue tunic and a crown-style cap showing the winner\'s name holds a hooded falcon on a leather glove, ready to send it after the loser\'s mascot.')
s = cut(s, '<!-- hare -->', '<!-- Scody -->')
s = cut(s, '<!-- hare thumbs nose', '</svg>')
s = sub1(s, '<g transform="translate(8,10)"><g class="tk s4-tkf"><use href="#tkt" x="-21" y="-10.5" width="42" height="21"/></g></g>', '')
s = sub1(s, '<!-- Scody -->', '<g class="shooter">')
s = sub1(s, '<text x="47" y="99.1"', '<text class="who" x="47" y="99.1"')
s = s.replace('</svg>', '</g>\n@@COMMON:178:150:47:46@@\n</svg>')
open(os.path.join(H, 'stage4.svg'), 'w').write(s)

# ---- 5 ice age (Dara): furs, spear, mountains, snow
s = rd('scene5.svg')
s = label(s, 'The Ice Age route player: snowy tundra under a pale sky with ice mountains and falling snow. A hunter in furs, with the winner\'s name on the fur, holds a spear ready to throw at the loser\'s mascot.')
snow = s[s.index('<g class="s5-snow">'):s.index('</svg>')]
s = cut(s, '<!-- mammoth -->', '<!-- Dara -->')
s = cut(s, '<!-- snow puffs', '</svg>')
s = sub1(s, '<!-- Dara -->\n<g class="s5-dwrap">', '<g class="shooter"><g class="s5-dwrap">')
s = sub1(s, '<text x="65" y="116.4"', '<text class="who" x="65" y="116.4"')
s = s.replace('<!-- spear -->', '</g>\n<!-- spear -->', 1)
s = s.replace('</svg>', '@@COMMON:232:150:64:56@@\n' + snow + '</svg>')
open(os.path.join(H, 'stage5.svg'), 'w').write(s)

for i in range(1, 6):
    t = open(os.path.join(H, f'stage{i}.svg'), encoding='utf-8').read().replace('@@COMMON:', '<!--C:')
    t = re.sub(r'<!--C:[\d:]+@@', '', t)
    try: ET.fromstring(t)
    except ET.ParseError as e: print('stage', i, 'NOT well-formed:', e); sys.exit(1)
print('stages ok')
