"""Writes what comes of the sigils of the Mage: one spell for each single, pair and triple of the seven elements.

    python Tools/Data/make_sigils.py

Writes Content/Data/Sigils.json (FRPGSigilRow in Source/RPG/Classes/RPGSigils.h). Change names and numbers here, never in the file.

How a spell is put together, so that it can be planned in a fight:
- The element that leads decides the shape. Each has two, see VERBS. A pair has one element that leads and one that runs through it.
- Three of a kind are the great form of that element.
- In any other triple one leads, one runs through it, and the third comes after it, at the same place (THEN).
Harm is counted in blows of the wand's chain (RPGArt::GetBlow): POWER is what one enemy gets when it goes well. docs/POWER.md, rule 6.
"""

import itertools
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "Content" / "Data" / "Sigils.json"

ORDER = "AFILNVB"  # as in ERPGElement. B is Physical: what a mage does with nails, bones and blood
ELEMENT = dict(zip(ORDER, ("Arcane", "Fire", "Frost", "Lightning", "Nature", "Void", "Physical")))
COLOR = {"A": (1.6, 0.7, 3.2), "F": (4.0, 1.1, 0.2), "I": (0.7, 2.6, 5.0), "L": (2.2, 2.6, 5.0), "N": (0.9, 2.8, 0.4), "V": (1.3, 0.3, 2.6), "B": (2.6, 0.3, 0.25)}
POWER = {1: 0.9, 2: 1.8, 3: 3.2}
THEN_POWER = 0.9  # of the 3.2

# What it says, how often it hits one enemy when it goes well, and the spell row. "self": around the caster, otherwise at the cursor.
VERBS = {
    "A0": ("A long ray", 1, dict(Shape="Beam", Range=1300, Radius=46, Knockback=300)),
    "A1": ("Five bolts that seek", 3.5, dict(Shape="Projectile", Path="Homing", Count=5, FanDegrees=16, Speed=1500, Range=1300, Radius=45, Knockback=120)),
    "F0": ("A ball of fire", 1, dict(Shape="Projectile", Speed=1500, Range=1400, Radius=230, Knockback=520)),
    "F1": ("Four embers that fall", 2, dict(Shape="GroundArea", Count=4, Duration=1.1, Range=1200, Radius=170, Knockback=300)),
    "I0": ("Ice that bursts out around you", 1, dict(Shape="Nova", Radius=330, Knockback=420, Duration=2.5, self=True)),
    "I1": ("Five shards that pierce", 2.5, dict(Shape="Projectile", Count=5, FanDegrees=9, Pierces=2, Speed=2000, Range=1100, Radius=40, Knockback=160)),
    "L0": ("A bolt that leaps four times", 1, dict(Shape="Chain", Count=4, Range=1100, Radius=420, Knockback=180)),
    "L1": ("One stroke from above, hard enough to break them", 1, dict(Shape="Nova", Radius=130, Range=1100, Knockback=200, posture=2.0)),
    "N0": ("A bed of roots that holds on", 8.6, dict(Shape="GroundArea", Count=1, Duration=4, TickInterval=0.5, Range=1200, Radius=240)),
    "N1": ("Four slow seeds that seek", 3, dict(Shape="Projectile", Path="Homing", Count=4, FanDegrees=40, Speed=650, Range=1600, Radius=60, Knockback=60)),
    "V0": ("A hole that swallows the air", 1, dict(Shape="Nova", Radius=260, Range=1100, Knockback=-520)),
    "V1": ("A rift that drags them in", 8.6, dict(Shape="GroundArea", Count=1, Duration=2.6, TickInterval=0.35, Range=1100, Radius=270, Knockback=-320)),
    "B0": ("A spray of nails, close up", 4.5, dict(Shape="Projectile", Count=7, FanDegrees=7, Speed=2200, Range=620, Radius=32, Knockback=140, Body="Nail")),
    "B1": ("A lance of blood that comes back", 2, dict(Shape="Projectile", Path="Returning", Speed=1500, Range=850, Radius=80, Knockback=220, Body="Blood")),
}

# Three of a kind: how the verb grows.
GREAT = {
    "A": ("A1", 5, "Nine bolts that seek", dict(Count=9, FanDegrees=18)),
    "F": ("F1", 4, "Six embers, and each bursts twice", dict(Count=6, Duration=1.5, Radius=200, Twist="Aftershock")),
    "I": ("I0", 1, "Everything around you freezes solid", dict(Radius=430, freeze=1.6)),
    "L": ("L0", 3.5, "A bolt that strikes the same heads again and again", dict(Count=6, Twist="ChainReturns")),
    "N": ("N0", 11.4, "A wood that stands for six seconds", dict(Duration=6, Radius=340)),
    "V": ("V1", 11, "A rift that is the stronger the more it holds", dict(Duration=3.5, Radius=350, Twist="Convergence")),
    "B": ("B1", 3, "Three lances of blood that come back", dict(Count=3, FanDegrees=22)),
}

# What the element that runs through it says and adds.
THROUGH = {
    "A": ("reaches further", dict()),
    "F": ("sets them on fire", dict()),
    "I": ("slows them", dict()),
    "L": ("sparks over to the next", dict()),
    "N": ("poisons them", dict()),
    "V": ("pulls them in", dict()),
    "B": ("makes them bleed", dict()),
}

# The third sigil, at the place where the first two struck. Released by RPGSpellCombat::CastAt.
THEN = {
    "A": ("rays in four directions", 1, dict(Shape="Beam", Range=800, Radius=40, Knockback=200)),
    "F": ("embers fall on it", 1.5, dict(Shape="GroundArea", Count=5, Duration=0.9, Radius=140, Knockback=260)),
    "I": ("ice bursts out of it", 1, dict(Shape="Nova", Radius=280, Knockback=200, Duration=2.0)),
    "L": ("lightning leaps from there", 1, dict(Shape="Chain", Count=3, Radius=420, Knockback=120)),
    "N": ("roots hold them there", 7, dict(Shape="GroundArea", Count=1, Duration=3.5, TickInterval=0.5, Radius=200)),
    "V": ("the place falls in on itself", 1, dict(Shape="Nova", Radius=340, Knockback=-480)),
    "B": ("blood bursts out of them", 1, dict(Shape="Nova", Radius=250, Knockback=260, Body="Blood", through="B")),
}

# Which shape a pair has: the one that leads with its verb, and the other runs through it.
PAIRS = {
    "AA": "A0", "AF": "A1", "AI": "I1", "AL": "A0", "AN": "N1", "AV": "V0", "AB": "B0",
    "FF": "F0", "FI": "F0", "FL": "F1", "FN": "N0", "FV": "V1", "FB": "B1",
    "II": "I0", "IL": "I0", "IN": "N0", "IV": "V0", "IB": "I1",
    "LL": "L0", "LN": "L0", "LV": "L1", "LB": "L0",
    "NN": "N0", "NV": "V1", "NB": "N1",
    "VV": "V1", "VB": "B1", "BB": "B0",
}

NAMES = """
A Spark of Will | F Ember | I Rime | L Static | N Seedling | V Pinprick | B Drop of Blood
AA Clean Line | AF Candle Volley | AI Glass Choir | AL Bright Argument | AN Witch Light | AV Turned Page | AB Bone Script
FF Pyre | FI Scald | FL Forked Ember | FN Brushfire | FV Ash Hollow | FB Cautery
II Deep Winter | IL Cracked Ice | IN Hoarfrost Bed | IV Cold Well | IB Red Icicles
LL Thunderhead | LN Live Roots | LV Silent Thunder | LB Nerve Storm
NN Thicket | NV Sinkhole | NB Corpse Garden | VV Long Night | VB Open Vein | BB Red Hail
AAA Final Word | AAF Written in Fire | AAI Frozen Verse | AAL Struck Through | AAN Glow Worms | AAV Blank Page | AAB Signed in Blood
AFF Burning Library | AFI Steam Organ | AFL Firework | AFN Will-o'-Wisps | AFV Snuffed Candles | AFB Branding Iron
AII Cathedral of Ice | AIL Shattered Window | AIN Winter Garden | AIV Black Ice | AIB Glass Surgeon
ALL Loud Argument | ALN Fen Lights | ALV Eclipse | ALB Puppet Strings
ANN Old Growth | ANV Root Cellar | ANB Grave Orchid | AVV Missing Chapter | AVB Blood Moon | ABB Bone Choir
FFF Funeral Pyre | FFI Flash Boil | FFL Burning Sky | FFN Wildfire | FFV Crater | FFB Crematorium
FII Hard Thaw | FIL Storm Front | FIN Rotten Spring | FIV Dead Star | FIB Boiling Blood
FLL Ball Lightning | FLN Tinder | FLV Comet | FLB Flayed Sky
FNN Charcoal Wood | FNV Peat Fire | FNB Rendered Fat | FVV Burnt-Out Sun | FVB Smoking Wound | FBB Red Kiln
III Ice Age | IIL White Thunder | IIN Permafrost | IIV Absolute Cold | IIB Frostbite
ILL Hailstorm | ILN Frozen Nettles | ILV Polar Night | ILB Shiver
INN Snowdrift | INV Frozen Bog | INB Cold Harvest | IVV Under the Ice | IVB Cold Blood | IBB Red Winter
LLL Nine Thunders | LLN Lightning Tree | LLV Torn Sky | LLB Twitching Dead
LNN Stinging Hedge | LNV Buried Storm | LNB Galvanist's Garden | LVV Silent Storm | LVB Stopped Heart | LBB Red Lightning
NNN The Wood Walks | NNV Swallowing Mire | NNB Mass Grave | NVV Rot Below | NVB Maggot Hole | NBB Butcher's Garden
VVV The Hungry Dark | VVB Bottomless Wound | VBB Red Maw | BBB Blood Flood
"""


def spell(letter, table, hits, power, through):
    row = {k: v for k, v in table.items() if k[0].isupper()}
    row |= {"Element": ELEMENT[letter], "Color": dict(zip("RGBA", COLOR[letter] + (1,))), "Damage": round(power / hits, 4)}
    if through and through != letter or table.get("through"):
        row["Infusions"] = [ELEMENT[table.get("through") or through]]
    if through == "A" and letter != "A":
        # The one element without a wound of its own.
        row["Radius"] = round(row["Radius"] * 1.2)
        if row.get("Range"):
            row["Range"] = round(row["Range"] * 1.25)
    return row


def combine(key, name, turn):
    """The row for a sorted string of one to three letters. Turn decides who leads a triple of three different ones."""
    then, great = None, None
    if len(key) == 1:
        verb, through = key + "0", None
    elif len(key) == 2:
        verb = PAIRS[key]
        through = key[1] if verb[0] == key[0] else key[0]
    elif len(set(key)) == 1:
        great, through = GREAT[key[0]], None
        verb = great[0]
    elif len(set(key)) == 2:
        lead = max(key, key=key.count)
        through = then = next(c for c in key if c != lead)
        verb = lead + "1"
    else:
        lead = key[turn % 3]
        through, then = [c for c in key if c != lead]
        verb = lead + str(turn // 3 % 2)
    words, hits, table = VERBS[verb]
    if great:
        words, hits, table = great[2], great[1], table | great[3]
    power = POWER[len(key)] - (THEN_POWER if then else 0)
    text = words + (f", and it {THROUGH[through][0]}" if through and through != verb[0] else "") + (f". Then {THEN[then][0]}" if then else "") + "."
    row = {"Id": key, "Sigils": [ELEMENT[c] for c in key], "DisplayName": name, "Text": text, "Spell": spell(verb[0], table, hits, power, through)}
    row |= {"bAtSelf": True} if table.get("self") else {}
    row |= {"Posture": table["posture"]} if table.get("posture") else {}
    row |= {"Freeze": table["freeze"]} if table.get("freeze") else {}
    row |= {"Then": "Then" + then} if then else {}
    return row


def main():
    names = dict(part.strip().split(" ", 1) for part in NAMES.replace("\n", "|").split("|") if part.strip())
    keys = ["".join(c) for n in (1, 2, 3) for c in itertools.combinations_with_replacement(ORDER, n)]
    assert set(names) == set(keys), sorted(set(names) ^ set(keys))
    assert len(set(names.values())) == len(names), "two spells have the same name"
    rows, mixed = [], 0
    for key in keys:
        rows.append(combine(key, names[key], mixed))
        mixed += len(set(key)) == 3
    for letter, (words, hits, table) in THEN.items():
        rows.append({"Id": "Then" + letter, "Sigils": [], "DisplayName": "", "Text": words, "Spell": spell(letter, table, hits, THEN_POWER, None)})
    # Nothing may be the same spell under another name.
    seen = {}
    for row in rows:
        same = json.dumps([row["Spell"], row.get("Then"), row.get("Freeze")], sort_keys=True)
        assert same not in seen, f"{row['Id']} is the same as {seen[same]}"
        seen[same] = row["Id"]
    leads = [r["Spell"]["Element"] for r in rows if len(r["Id"]) == 3]
    print(f"{len(rows)} rows. Who leads the triples: " + ", ".join(f"{e} {leads.count(e)}" for e in ELEMENT.values()))
    OUT.write_text("[\n" + ",\n".join("\t" + json.dumps(r) for r in rows) + "\n]\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
