"""Every sound of the game: which recordings it is cut from, and how. build_sounds.py turns this into files.

    sound(name, loudness, group, space, when it plays, what it should feel like, a=[...], b=[...], pick="a")

To use another candidate, change the letter behind pick. Two letters, such as pick="ab", put the takes of both into the game.

A candidate is a list of takes, and the game plays a different take each time. A take is one or more layers, separated by |, and a layer
is a recording of recordings.json with its treatment:

    name          the first sound in the recording        name#3        the third one that stands alone
    name@1.5      from 1.5 seconds on, up to its end      name@1.5+0.4  0.4 seconds from there
    g-6           6 dB quieter than the other layers      p0.8          slower and lower, like a tape
    d0.12         starts 0.12 seconds later               h200 l4000    without what lies below 200 Hz or above 4000 Hz
    f0.3          fades out over the last 0.3 seconds     i0.2          fades in          rev  backwards
    s0.5          gets steadily slower, down to half the speed at the end

All layers are brought to the same loudness first, so g compares what the ear hears. loop=2.4 closes the take into a loop of that
length. wrap=0.98 does too, but lets layers run over the end into the start, for rhythms. For music, loop="repeat" means that name@7+88
repeats itself after about 88 seconds. The builder finds the exact sample. With t0.6 it starts
again at full strength on the beat, while the last notes ring on for 0.6 seconds, for places where other music follows.

loudness is in LUFS, group and space are explained in mix_rules.py. space=None plays flat, for the interface and music.
"""

import re

# Everything that answers a blow, a step or a key. The builder starts all layers of these right at their attack.
SUDDEN = re.compile(r"Hit[A-Z]|WandHit|FleshHit|BoneCrack|GoreBurst|ArmorHit|Click|Hover|Step|BossStep|PlayerHurt|KnightHurt|ArcaneBolt|LightningZap|FireExplosion|FrostNova|BossSlam"
                    r"|MeteorImpact|HazardStrike|MergeSuccess|WandWeight|WandBlow|WandErupt|ArrowHit|ShieldHit|WandCast_NailSpray|BossVolley|ItemPlace"
                    r"|BarrierClose|BlowHeavy|BladeFlesh|Finisher|ForgeStrike|ForgeMiss|WoodBreak|StoneBreak|IceShatter|TreeLand|(Slime|ThornWolf|SporeShroom|Drowned|Broodling|BroodEgg|Hangman|CrowSwarm|SpoolPuppet|HuntHound|CarrionHound|OathKnightVeteran|OathKnightCaptain)(Step|Hurt|Attack|Shot)"
                    r"|BellringerToll|BellringerEcho|TaxCollectorSteals|(Bellringer|TaxCollector|Newlyweds|NewlywedGroom|Lamplighter|Choir|Huntsman)(Step|Hurt|Attack)"
                    r"|LamplighterChokes|LamplighterBelches|ChoirSilenced|ChoirWrongNote|ChoirBreaks|HuntsmanCaught|HuntsmanTorn|TrapLands|TrapSnaps"
                    r"|Parry|Bell(Toll|SecondToll|Knell)|BowLoose|BowHeavyShot|FlaskBreaks|CorpseBurst|SlotSet|BonePoint|ArtReaction_(Firedamp|BlackIce|Fizz)")

SOUNDS = {}


def sound(name, loudness, group, space, when, feel, pick="a", sound_class="Effects", loop=None, wrap=None, stereo=False, every=None, **candidates):
    """every is the shortest time between two of them in the game, for names that the mixer's own table does not know."""
    SOUNDS[name] = dict(loudness=loudness, group=group, space=space, when=when, feel=feel, pick=pick, sound_class=sound_class,
                        loop=loop, wrap=wrap, stereo=stereo, every=every, candidates=candidates)


# What an area sounds like, by its id in Content/Data/Zones.json: beds (looping background and level), spots (single sounds from far
# away), step (the player's), fire (its flames), music and bossmusic. What is left out stays as in the courtyard. In an area that has
# a line here, enemies and barriers have voices too. build_sounds.py writes this into Content/Data/Sounds.txt, so a new area needs no code.
#
# An enemy sounds by name: <enemy id or model><Voice|Step|Windup|Attack|Shot|Hurt|Death>. A boss replaces a common sound with
# <Cue>_<boss id>, such as BossSlam_HollowGrandfather, and BossLoop_<boss id> goes around with him.
AREAS = {
    # As in the code, only that the Wanderers have their voices here too.
    "Courtyard": dict(beds={"AmbCourtyard": 1.0}, spots=["SpotCrow", "SpotWolf", "SpotBell", "SpotChain", "SpotCreak", "SpotWhisper"]),
    "Blackwood": dict(beds={"AmbBlackwood": 1.0}, spots=["SpotForestOwl", "SpotTreeCreak", "SpotLeafGust"],
                      step="StepEarth", fire="CampfireLoop", music="MusicBlackwood"),
    "RedFord": dict(beds={"AmbRedFord": 1.0}, spots=["SpotBell", "SpotReeds", "SpotFordWater", "SpotFarScream"], step="StepEarth"),
    "GallowsGate": dict(beds={"AmbGallows": 1.0}, spots=["SpotGallowsRope", "SpotCrowFlock", "SpotCrow", "SpotChain", "SpotCreak"]),
    "BloodAltar": dict(beds={"AmbBloodAltar": 1.0}, spots=["SpotAltarDrip", "SpotAltarChoir", "SpotAltarThreads", "SpotWhisper"]),
}


# Music

# Where the pieces repeat themselves was measured: harmony, beat and loudness are alike at the start and one length later.
MUSIC = dict(sound_class="Music", stereo=True)

sound("MusicTitle", -17, "Music", None, "Title screen, looping", "Quiet, cold and lonely. A chapel at night, something old is waiting", loop="repeat", **MUSIC,
      a=["macleod-rites@3.40+61.42"], b=["macleod-night-vigil@11.32+47.70"], c=["macleod-past-the-edge@21.32+39.21"])
sound("MusicExplore", -16, "Music", None, "Walking and fighting ordinary enemies in the castle courtyard, looping", "Dark orchestra and choir, dread and grandeur, never in the way", pick="b", loop="repeat", **MUSIC,
      a=["macleod-halls-of-the-undead@66.22+87.01"], b=["macleod-oppressive-gloom@3.62+81.36"], c=["macleod-intrepid@73.07+64.37"])
sound("MusicBoss", -15, "Music", None, "The boss fight against a giant undead knight, looping", "Aggressive and driving, brass, drums and choir, no hope", pick="i", loop="repeat", **MUSIC,
      a=["macleod-corruption@167.45+71.99"], b=["macleod-clash-defiant@7.02+88.93"], c=["macleod-black-vortex@62.50+76.49"],
      d=["buckley-juggernaut@124.87+61.44 t0.6"], e=["macleod-death-and-axes@0.012+75.43 t0.6"], f=["macleod-obliteration@12.875+48.0"],
      g=["macleod-wretched-destroyer@39.625+68.57"], h=["macleod-final-count@102.355+55.39 t0.6"], i=["buckley-the-endurance@180.07+52.5 t0.6"])
sound("StingVictory", -14, "Music", None, "The boss is dead, 2 seconds after his last scream", "Grim triumph, a choir over the battlefield", pick="b", **MUSIC,
      a=["macleod-agnus-dei-x@0+11 f4"], b=["macleod-private-reflection@44+8.1 i0.15 f3"])
sound("StingDeath", -15, "Music", None, "The player dies", "Hopeless and final", **MUSIC,
      a=["macleod-epic-unease@18+9 f4"], b=["soundiron-6-stinger-elder-gods-04@0+6.7 f3 | macleod-past-the-edge@20+7 g-4 f4"])

# The first eight wands

sound("ArcaneBolt", -20, "Casts", "Near", "The starter wand fires a quick bolt, several times a second", "Small, sharp, magical, not annoying when repeated",
      a=["cb-w-p-spell-19@0.2+0.45 p1.25 f0.2 | david-impact-creation-20@0+0.35 g-7 f0.2", "cb-w-p-spell-19@0.2+0.45 p1.4 f0.2 | david-impact-creation-20@0+0.35 g-7 p1.1 f0.2", "cb-w-p-spell-19@0.2+0.45 p1.15 f0.2 | david-impact-creation-20@0+0.35 g-7 p0.92 f0.2"],
      b=["david-cast-short-push-14@0+0.5 f0.3", "david-cast-short-push-14@0+0.5 p1.12 f0.3", "david-cast-short-push-14@0+0.5 p0.9 f0.3"],
      c=["sound-arcane-spell-doppler-shift-03#1 p1.2 f0.2 | airborne-whoosh-fabric-glove-airy-breathy-punc g-5", "sound-arcane-spell-doppler-shift-03#1 p1.35 f0.2 | airborne-whoosh-fabric-glove-airy-breathy-punc g-5 p1.1", "sound-arcane-spell-doppler-shift-03#1 p1.08 f0.2 | airborne-whoosh-fabric-glove-airy-breathy-punc g-5 p0.93"])
sound("FireCast", -18, "Casts", "Near", "A wand gathers fire before it throws a fireball or calls meteors", "Real flame that flares up in the hand",
      a=["soundrange-torch-whoosh-20 f0.3", "soundrange-torch-whoosh-20 p0.88 f0.3", "soundrange-torch-whoosh-20 p1.12 f0.3"],
      b=["bluezone-0261-texture-fire-whoosh-003@0+0.9 f0.4", "bluezone-0261-texture-fire-whoosh-003@0+0.9 p1.12 f0.4", "bluezone-0261-texture-fire-whoosh-003@0+0.9 p0.9 f0.4"],
      c=["gregor-winds-binaural-swoosh-waves-02@3.4+0.9 i0.15 f0.4", "gregor-winds-binaural-swoosh-waves-02@5.6+0.9 i0.15 f0.4", "gregor-winds-binaural-swoosh-waves-02@8.2+0.9 i0.15 f0.4"])
sound("FireExplosion", -13, "Explosions", "Far", "A fireball bursts among enemies", "Heavy blast of real fire, weight in the chest, a short tail",
      a=["bluezoneco-0277-urban-004-02@0+1.5 f0.8 | gregor-impacts-large-ignition-03@0+1.3 g-6 f0.7 | soundrange-torch-whoosh-20 g-7", "bluezone-0271-outdoors-large-005@0+1.5 f0.8 | gregor-impacts-large-ignition-03@0+1.3 g-6 p0.9 f0.7 | soundrange-torch-whoosh-20 g-7 p0.9", "gamemaster-explosion-large-07@0+1.5 f0.8 | gregor-impacts-large-ignition-03@0+1.3 g-6 p1.1 f0.7 | soundrange-torch-whoosh-20 g-7 p1.1"],
      b=["gamemaster-large-08@0+1.5 f0.8 | soundrange-torch-whoosh-20 g-5 d0.03", "gamemaster-med-long-tail-01@0+1.5 f0.8 | soundrange-torch-whoosh-20 g-5 p0.9 d0.03", "gamemaster-large-08@0+1.5 p0.9 f0.8 | soundrange-torch-whoosh-20 g-5 p1.1 d0.03"],
      c=["daviddumai-explreal-medium-realistic-15@0+1.5 f0.8 | bluezone-0261-texture-fire-whoosh-003@0+0.8 g-4 f0.4", "daviddumai-explreal-medium-realistic-15@0+1.5 p0.9 f0.8 | bluezone-0261-texture-fire-whoosh-003@0+0.8 g-4 p1.1 f0.4"],
      d=["sound-fire-spell-dragon-trap-03@0.05+1.7 f0.7", "sound-fire-spell-dragon-trap-03@0.05+1.7 p0.9 f0.7"])
sound("FrostNova", -14, "Explosions", "Far", "A ring of ice spikes bursts out of the ground around the mage", "Ice that cracks and shatters, cold and wide",
      a=["articulate-ice-whoosh-ice-bloc-debris-01@0.95+1.0 f0.5", "articulate-ice-whoosh-ice-bloc-debris-01@0.95+1.0 p0.9 f0.5", "articulate-ice-whoosh-ice-bloc-debris-01@0.95+1.0 p1.1 f0.5"],
      b=["flysound-ic-0151-big-chisel-hit-debris-06 f0.4 | bluezoneco-0278-crack-break-189@0+1.3 g-3 f0.5", "flysound-ic-0318-kettlebell-smash-debris-02#1 | bluezoneco-0278-crack-break-189@0.9+1.3 g-3 d0.05 f0.5", "flysound-ic-0151-big-chisel-hit-debris-06 p0.88 f0.4 | bluezoneco-0278-crack-break-189@0+1.3 g-3 p1.1 f0.5"],
      c=["david-spells-impact-13@0+1.4 f0.6 | gregor-hit-26-rhythmic-crack-impact-6@0+1.2 g-5 f0.6", "david-spells-impact-13@0+1.4 p0.9 f0.6 | gregor-hit-26-rhythmic-crack-impact-6@0+1.2 g-5 p1.1 f0.6"])
sound("LightningZap", -14, "Casts", "Far", "Lightning leaps from the wand from enemy to enemy", "A violent crack of electricity",
      a=["soundrange-clap-04@0.06+1.1 p1.15 f0.7 | bluezoneco-discharge-electrical-arc-crackling@0+0.5 g-5 f0.3", "soundrange-clap-04@0.06+1.0 f0.7 | bluezoneco-discharge-electrical-arc-crackling@1.2+0.5 g-5 f0.3", "inspectorj-thun-ins-j-extremely-close-03@1.05+1.0 f0.7 | bluezoneco-discharge-electrical-arc-crackling@2.2+0.5 g-5 f0.3"],
      b=["soundopoli-crack-016@6.7+1.2 h80 f0.8 | hear-arc-weld-electrical-sparks-3#1 g-5", "soundopoli-crack-016@6.7+1.2 h80 p1.12 f0.8 | hear-arc-weld-electrical-sparks-3#4 g-5", "soundopoli-crack-016@6.7+1.2 h80 p0.92 f0.8 | hear-arc-weld-electrical-sparks-3#1 g-5 p0.9"],
      c=["david-spells-cast-long-11@0+0.8 f0.4", "david-spells-cast-short-general-08@0+0.8 f0.4", "david-spells-impact-25@0+0.9 f0.5"],
      d=["sound-arc-reverberant-shock-long-05@0+1.0 f0.5 | hear-arc-weld-electrical-sparks-3@0.36+0.4 g-3 f0.2", "sound-arc-reverberant-shock-long-05@0+1.0 p1.15 f0.5 | hear-arc-weld-electrical-sparks-3@6.2+0.4 g-3 f0.2"])
sound("VoidOpen", -15, "Explosions", "Far", "A void rift tears open on the ground", "The air is sucked into a black hole, deep and wrong",
      a=["gamemaster-dark-portal-effect-04@0+1.9 f0.8", "gamemaster-dark-portal-effect-04@0+1.9 p0.88 f0.8"], b=["sound-dark-spell-life-tap-03#1 f0.5", "sound-dark-spell-life-tap-03#1 p0.88 f0.5"], c=["rogue-spell-dark-energy-attack-rogue-waves f0.6", "rogue-spell-dark-energy-attack-rogue-waves p0.9 f0.6"], d=["rock-magic-black-summon-necromancer@0+2.2 f0.9"])
sound("VoidLoop", -19, "Loops", "Far", "The rift stays open and drags enemies in, looping", "A low growling pull, uneasy", loop=4.0,
      a=["alexander-growl-energy-entity-drone-quad-lr@20+5.5"], b=["smartsound-drone-hell-swarm@30+5.5"], c=["david-ambience-menacing-05@4+5.5"])
sound("VoidCollapse", -13, "Explosions", "Far", "The rift falls in on itself", "Implosion, then a deep dead blow",
      a=["david-cast-long-combo-dark-02@0+1.6 f0.6 | bluezone-0217-impact-014@0+1.6 g-2 d0.15 f0.8", "david-cast-long-combo-dark-02@0+1.6 p0.9 f0.6 | bluezone-0217-impact-014@0+1.6 g-2 p0.9 d0.15 f0.8"],
      b=["gamemaster-dark-portal-effect-04@0+0.5 rev i0.3 | bluezone-0212-impact-007@0+1.7 d0.48 f0.9", "gamemaster-dark-portal-effect-04@1+0.5 rev i0.3 | bluezone-0212-impact-007@0+1.7 p0.88 d0.48 f0.9"],
      c=["3maze-med-dark-001@0+1.8 f0.9 | bluezone-0261-texture-fire-whoosh-003@0+0.9 g-6 f0.4"])
sound("ShieldUp", -18, "Casts", "Near", "The mage raises a shield of lost souls", "Breath of ghosts closing around the body",
      a=["david-ambience-19@0.5+1.4 i0.1 f0.6", "david-ambience-19@2+1.4 i0.1 f0.6"], b=["fox-05@0.36+1.6 f0.6", "fox-03@0.05+1.6 f0.6"], c=["articulate-tremor-disturbed-aura-lr@2.54+1.5 i0.1 f0.6"])
sound("ShieldHit", -17, "Impacts", "Near", "An enemy hits the shield", "Glass that holds",
      a=["bluezoneco-0274-impact-break-002 l7000 f0.3", "bluezoneco-0274-impact-break-falling-debris-00 l7000 f0.3", "bluezoneco-0274-impact-break-002 p0.88 l7000 f0.3", "bluezoneco-0274-impact-break-falling-debris-00 p0.88 l7000 f0.3"])
sound("ShieldBreak", -14, "Important", "Near", "The shield breaks", "Thick glass bursts",
      a=["airborne-plate-thick-break-topple-schoeps f0.4 | chris-medium-impact-large-amount-clinking-piec#1 g-3", "soundopoli-glass-break-pane-702-t-004 f0.5 | chris-bottle-break-smash-messy#1 g-3"])
sound("MeteorWhistle", -21, "Whistles", "Far", "A burning rock falls for 0.6 seconds", "Something heavy comes down fast",
      a=["articulate-whistling-door-gap-moan-argentina-l@12+0.85 p2.2 s0.45 i0.25 f0.05 | soundrange-torch-whoosh-20@0.12+0.55 g-3 p0.9 | bluezone-0271-shell-trajectory-004@5.9+0.62 g-6 i0.2 f0.05", "articulate-whistling-door-gap-moan-argentina-l@31+0.85 p2.5 s0.45 i0.25 f0.05 | soundrange-torch-whoosh-20@0.12+0.55 g-3 | bluezone-0271-shell-trajectory-004@5.4+0.62 g-6 i0.2 f0.05", "articulate-whistling-door-gap-moan-argentina-l@52+0.85 p2.0 s0.45 i0.25 f0.05 | soundrange-torch-whoosh-20@0.12+0.55 g-3 p1.1 | bluezone-0271-shell-trajectory-004@5.9+0.62 g-6 i0.2 f0.05"])
sound("MeteorImpact", -12, "Explosions", "Far", "The burning rock hits the courtyard", "Stone and fire, the ground shakes",
      a=["articulate-ground-impact-large-falling-rocks-v@0.05+2.0 f0.8", "articulate-ground-impact-large-falling-rocks-v@0.05+2.0 p0.9 f0.8", "articulate-ground-impact-large-falling-rocks-v@0.05+2.0 p1.1 f0.8"],
      b=["stefano-deep-explosion-02@0+2.0 f0.9 | mechanical-drop-on-debris-rbd-03#1 g-4 | soundrange-torch-whoosh-20 g-7", "stefano-deep-explosion-02@0+2.0 p0.9 f0.9 | mechanical-smash-on-debris-rbd-04#1 g-4 | soundrange-torch-whoosh-20 p0.9 g-7", "stefano-deep-explosion-02@0+2.0 p1.1 f0.9 | mechanical-drop-on-debris-rbd-03#2 g-4"],
      c=["gamemaster-med-long-tail-01@0+1.8 f0.8 | alexander-rock-tumble-down-debris-long-06@0+1.8 g-3 f0.8", "gamemaster-large-08@0+1.8 f0.8 | alexander-rock-tumble-down-debris-long-06@1.2+1.8 g-3 f0.8"])
sound("Blink", -17, "Casts", "Near", "The mage tears through space to another place", "A gust that rips and closes",
      a=["pmsfx-fn-spawns-portals-teleports-1 f0.3", "pmsfx-fn-spawns-portals-teleports-1 p1.12 f0.3", "pmsfx-fn-spawns-portals-teleports-1 p0.9 f0.3"], b=["fox-03@0.05+0.9 p1.35 f0.4", "fox-05@0.5+0.9 p1.35 f0.4"], c=["soundbits-cloth-leather-fight-174 | david-transformation-03@0+0.9 g-4 f0.4", "soundbits-cloth-leather-fight-174 p0.9 | david-transformation-03@0.4+0.9 g-4 f0.4"])

# What the wands of the courtyard say. WandCast_, WandFly_ and so on, see Source/RPG/Audio/RPGAudioWands.cpp.

FLIGHT = dict(group="Flights")

sound("WandCast_NailSpray", -19, "Casts", "Near", "A fan of seven coffin nails leaves the wand", "Whistling iron, quick and mean",
      a=["eiravaein-atbow-snap-buzz-airy-bright-alt g-2 | gamemaster-bullet-flyby-fast-06 p1.1 | gamemaster-bullet-flyby-fast-06 p1.3 g-3 d0.03 | gamemaster-bullet-flyby-fast-06 p0.95 g-4 d0.05", "eiravaein-atbow-snap-buzz-airy-bright-alt g-2 p1.1 | gamemaster-bullet-flyby-fast-06 p1.2 | gamemaster-bullet-flyby-fast-06 p1.4 g-3 d0.025 | gamemaster-bullet-flyby-fast-06 p1.0 g-4 d0.055"],
      b=["timothy-metal-knife-swing-17 h300 p1.2 | timothy-large-metal-knife-muted-ring-13 g-6 | soundbits-swoosh-rope-whip-075 g-3 p1.3", "timothy-metal-knife-swing-17 h300 p1.35 | timothy-large-metal-knife-muted-ring-34 g-6 | soundbits-swoosh-rope-whip-075 g-3 p1.45", "timothy-metal-knife-swing-17 h300 p1.1 | timothy-large-metal-knife-muted-ring-13 g-6 p0.9 | soundbits-swoosh-rope-whip-075 g-3 p1.2"],
      c=["344-sword-scrapes-multiple-metal-slash-draw#1 f0.2 | soundbits-swoosh-rope-whip-075 g-2 p1.2", "344-sword-scrapes-multiple-metal-slash-draw#2 f0.3 | soundbits-swoosh-rope-whip-075 g-2 p1.35", "344-sword-scrapes-multiple-metal-slash-draw#4 f0.2 | soundbits-swoosh-rope-whip-075 g-2 p1.1"])
sound("WandFly_NailSpray", -27, space="Near", when="The nails are in the air, looping for a third of a second", feel="Thin whistle of wind around iron", loop=0.8, **FLIGHT,
      a=["hzandbits-howl-tonal-mumble@8+2.2 p1.8 h900"])
sound("WandHit_NailSpray", -19, "Hits", "Near", "A nail goes into an enemy", "Iron into meat and bone",
      a=["game-01-horror-stab-medium-10 h250 p1.15 | timothy-large-metal-knife-muted-ring-34 g-3 p1.2", "timothy-impact-in-to-flesh-removed-6 h250 p1.3 | timothy-large-metal-knife-muted-ring-13 g-3 p1.1", "timothy-slash-remove-from-flesh-medium-14 h250 p1.25 | timothy-large-metal-knife-muted-ring-1#1 g-4 p1.2", "game-01-horror-stab-medium-10 h250 p1.3 | timothy-large-metal-knife-ring-8@0.15+0.35 g-4 p1.3 f0.2"])
sound("WandEnd_NailSpray", -26, "Impacts", "Near", "A nail misses and hits the stones", "Small iron clatter",
      a=["bluezoneco-0277-cartridge-case-handling-018 f0.2", "mechanical-chain-metal-drop-on-floor-vs-02 f0.2 p1.15", "bluezoneco-0277-cartridge-case-handling-018 p0.88 f0.2"])
sound("WandCast_BoneReturn", -19, "Casts", "Near", "A thighbone is thrown and spins away. Played again when it turns back", "Heavy, slow whooshes",
      a=["soundholde-slow-long-swings-stereo-ortf-8040#3 | soundholde-slow-long-swings-stereo-ortf-8040#6 g-5 d0.24", "soundholde-slow-long-swings-stereo-ortf-8040#9 | soundholde-slow-long-swings-stereo-ortf-8040#12 g-5 d0.24", "soundholde-slow-long-swings-stereo-ortf-8040#5 p0.92 | soundholde-slow-long-swings-stereo-ortf-8040#8 g-5 d0.26"],
      b=["noizboy-hkap-2-spin-whoosh-2 p0.85 | noizboy-hkap-2-spin-1#5 g-6 d0.22", "noizboy-hkap-2-spin-whoosh-2 p0.95 | noizboy-hkap-2-spin-1#1 g-6 d0.2"],
      c=["soundholde-tshirt-fast-short-swings-stereo-ort#2 p0.75 f0.2 | soundholde-tshirt-fast-short-swings-stereo-ort#4 p0.75 g-5 d0.25 f0.2", "soundholde-tshirt-fast-short-swings-stereo-ort#7 p0.75 f0.2 | soundholde-tshirt-fast-short-swings-stereo-ort#9 p0.75 g-5 d0.25 f0.2"])
sound("WandFly_BoneReturn", -22, space="Near", when="The bone spins through the air, looping", feel="A large bone turning, whoosh after whoosh", wrap=0.98, **FLIGHT,
      a=["rock-ck-rope-whoosh-fast-light-01#1 p0.8 | rock-ck-rope-whoosh-fast-light-01#2 p0.72 g-3 d0.163 | rock-ck-rope-whoosh-fast-light-01#3 p0.8 d0.327 | rock-ck-rope-whoosh-fast-light-01#4 p0.72 g-3 d0.49 | rock-ck-rope-whoosh-fast-light-01#5 p0.8 d0.653 | rock-ck-rope-whoosh-fast-light-01#6 p0.72 g-3 d0.817"])
sound("WandHit_BoneReturn", -18, "Hits", "Near", "The bone smashes into an enemy", "Hard bone on armour and ribs",
      a=["the-stick-hit-07-defend#1 p0.62 | pmsfx-lb-punch-simple-clean-deep-48 g-5 | mattia-leeks-break-bone-crack-body-arm-13 g-6", "the-stick-hit-13-wild p0.62 | pmsfx-lettuce-withcontactmic-enhanced-mkh-8040 g-5 | timothy-flesh-bone-crunch-hard-5 g-6 f0.2", "the-hit-11 p0.55 | pmsfx-lb-punch-simple-clean-deep-48 g-5 p0.9 | membrans-cracking-34 g-8"])
sound("WandEnd_BoneReturn", -21, "Impacts", "Near", "The mage catches the bone", "Slap of a bone in an open hand",
      a=["pmsfx-lb-grab-block-throw-7 p1.1 | the-hit-11 g-8 p0.8", "pmsfx-lb-grab-block-throw-7 p1.2 | the-stick-hit-13-wild g-9 p0.8"])
sound("WandCast_HelpingHand", -19, "Casts", "Near", "A severed arm is thrown at an enemy", "Torn flesh and a wet throw",
      a=["sound-attack-flesh-rip-01@0.06+0.6 f0.3 | soundbits-cloth-leather-fight-174 g-3 d0.05", "sound-attack-flesh-rip-01@0.06+0.6 p1.12 f0.3 | soundbits-swoosh-rope-whip-075 g-4 d0.05"],
      b=["rdgsfx007-humanoid-guts-04@0+0.7 f0.3 | soundholde-slow-long-swings-stereo-ortf-8040#4 g-4 d0.08", "rdgsfx007-humanoid-guts-04@1.0+0.7 f0.3 | soundholde-slow-long-swings-stereo-ortf-8040#7 g-4 d0.08"],
      c=["soundbits-crunch-rip-024@0.08+0.6 f0.3 | soundholde-tshirt-fast-short-swings-stereo-ort#5 g-3 d0.06 f0.2", "soundbits-crunch-rip-024@0.7+0.6 f0.3 | soundholde-tshirt-fast-short-swings-stereo-ort#8 g-3 d0.06 f0.2"])
sound("WandFly_HelpingHand", -23, space="Near", when="The arm flies on a string of sinew, looping for half a second", feel="Wet flapping flesh", loop=1.2, **FLIGHT,
      a=["articulate-wriggle-tortured-squishy-slime@11.2+2.0"])
sound("WandHit_HelpingHand", -17.5, "Hits", "Near", "The hand grabs an enemy and drags them over the stones to the mage", "A hard grab, bones close, then a body is dragged",
      a=["pmsfx-lb-grab-block-throw-7 | mattia-impact-slime-various-16 g-3 | timothy-bone-break-wet-juicy-hard-2 g-7 d0.05 | joshua-tackle-heavy-3-scrape-long#1 g-13 p0.8 d0.2", "pmsfx-lb-grab-block-throw-7 p0.9 | mattia-impact-slime-various-05 g-3 | timothy-bone-break-flesh-tear-soft-5 g-7 d0.05 | joshua-tackle-heavy-3-scrape-long#3 g-13 p0.8 d0.2", "pmsfx-lb-grab-block-throw-7 p1.08 | mattia-impact-slime-various-63@0.09+0.5 g-3 f0.2 | membrans-cracking-18 g-11 d0.05 | joshua-tackle-heavy-3-scrape-long#7 g-13 p0.8 d0.2"])
sound("WandEnd_HelpingHand", -23, "Gore", "Near", "The arm misses and falls on the ground", "A lump of meat on stone",
      a=["timothy-flesh-wet-blood-splat-soft-14 f0.3", "timothy-flesh-wet-blood-splat-soft-4 f0.3"])
sound("WandCast_CorpseFlies", -20, "Casts", "Near", "Corpse flies are let out of a jar", "A swarm bursts out, disgusting",
      a=["red-rl-hornet-swarm-internal-dense-01@3+0.9 i0.03 f0.4 h150 | audionym-insect-31-buzzing-around-pass-by-land@3+0.9 p1.2 g-1 i0.02 f0.4 | audionym-insect-02-take-off-flying-away-landin@0.4+0.9 g-4 f0.4", "red-rl-hornet-swarm-internal-dense-01@12+0.9 i0.03 f0.4 h150 | audionym-insect-31-buzzing-around-pass-by-land@6.5+0.9 p1.3 g-1 i0.02 f0.4 | audionym-insect-12-take-off-flying-away-landin@0.4+0.9 g-4 f0.4"],
      b=["red-rl-hornet-swarm-internal-dense-01@3+0.9 i0.03 f0.4 h200", "red-rl-hornet-swarm-internal-dense-01@9+0.9 i0.03 f0.4 h200", "red-rl-hornet-swarm-internal-dense-01@15+0.9 i0.03 f0.4 h200"],
      c=["audionym-taking-off-buzzing-around-landing-clo@3.0+0.9 i0.02 f0.4 | audionym-insect-02-take-off-flying-away-landin@0.4+0.9 g-2 f0.4", "audionym-taking-off-buzzing-around-landing-clo@6.5+0.9 i0.02 f0.4 | audionym-insect-02-take-off-flying-away-landin@2+0.9 g-2 f0.4"])
sound("WandFly_CorpseFlies", -22, space="Near", when="The swarm hunts through the air, looping", feel="Dense buzzing of fat flies", loop=2.4, **FLIGHT,
      a=["red-rl-hornet-swarm-internal-dense-01@10+3.4 h150 | audionym-insect-31-buzzing-around-pass-by-land@4+3.4 p1.15 g-2"], b=["audionym-taking-off-buzzing-around-landing-clo@6+3.4 | audionym-taking-off-buzzing-around-landing-clo@7.4+3.4 p1.12 g-2"])
sound("WandHit_CorpseFlies", -22, "Hits", "Near", "Flies bite into an enemy", "Tiny wet bites",
      a=["344-zombie-bite-04#1 p1.4 h400 | red-rl-hornet-swarm-internal-dense-01@4+0.3 g-1 f0.15 h300", "344-zombie-bite-04#2 p1.4 h400 | red-rl-hornet-swarm-internal-dense-01@11+0.3 g-1 f0.15 h300", "mattia-liquid-splat-impact-slime-various-09 p1.35 h400 | red-rl-hornet-swarm-internal-dense-01@18+0.3 g-1 f0.15 h300"])
sound("WandCast_BloodStream", -18, "Casts", "Near", "A vein is opened and a jet of blood begins", "A cut, then pressure",
      a=["timothy-slash-remove-from-flesh-hard-1#1 g-3 | soundbits-blood-squeeze-drip-045@0+0.7 d0.08 f0.3", "timothy-slash-remove-from-flesh-hard-4#1 g-3 | soundbits-blood-squeeze-drip-045@0.3+0.7 d0.08 f0.3"],
      b=["coll-blood-spurt-on-carcass-01-b@0.5+0.8 i0.02 f0.3 | timothy-slash-remove-from-flesh-medium-14 g-3", "coll-blood-spurt-on-carcass-01-b@4+0.8 i0.02 f0.3 | game-01-horror-stab-medium-10 g-3"],
      c=["soundopoli-punch-spurt-blood-001 | timothy-impact-blood-squirt-wet-hard-49#1 g-2 d0.04", "timothy-crunchy-flesh-impact-blood-squirt-hard#1 | timothy-impact-blood-squirt-wet-medium-104 g-2 d0.04"])
sound("WandFly_BloodStream", -19.5, space="Near", when="The jet of blood runs for as long as the key is held, looping", feel="Thick, wet, pulsing stream of blood", loop=2.4, pick="a", **FLIGHT,
      a=["theworkroo-pour-0203@1.2+3.6 p0.8 h60 l5000 | coll-blood-spurt-on-carcass-01-b@2+3.4 g-8 p0.85 h80"], b=["game-guts-flowed-on-wood-surface-light@4.7+3.4 h60"], c=["sound-water-pouring-02@0.8+3.4 p0.7 h80 l5000 | coll-blood-spurt-on-carcass-01-b@5+3.4 g-3 p0.9 h80"])
sound("WandEnd_BloodStream", -20, "Impacts", "Near", "The jet of blood dries up", "Last spurts and drips",
      a=["soundbits-blood-squeeze-drip-045@0.5+1.0 f0.4 | matiasmacs-blood-drips#4 g-8 d0.6", "soundbits-blood-squeeze-drip-045@0.2+1.0 p0.9 f0.4 | matiasmacs-blood-drips#6 g-8 d0.6"])
sound("WandHit_BloodStream", -23, "Hits", "Near", "The jet hits an enemy, eight times a second", "Soft wet spatter",
      a=["soundbits-splatter-splat-153#1 h300 f0.1", "soundbits-blood-squeeze-drip-045@0.1+0.25 h300 f0.1", "mattia-liquid-splat-impact-slime-various-09@0.02+0.25 h300 f0.1", "soundbits-splatter-splat-153@0.5+0.25 h300 f0.1"])
sound("WandGather_ShrillNote", -24, "Casts", "Near", "The tuning fork is struck, 0.2 seconds before the scream", "One pure cold note",
      a=["raconteur-glass-tall-narrow-tone-rubbing-music@2+0.6 p1.5 i0.01 f0.4"])
sound("WandCast_ShrillNote", -17, "Casts", "Far", "The tuning fork screams a line through everything", "The glassy scream of a choirboy, sharp but bearable",
      a=["raconteur-glass-tall-narrow-tone-rubbing-music@3+0.9 p2.0 i0.01 f0.4 | 344-voxscrm-male-in-shock-4-344-audio g-3 p1.35 | soundopoli-glass-break-pane-702-t-004@0+0.8 g-5 d0.2 f0.4", "raconteur-glass-tall-narrow-tone-rubbing-music@6+0.9 p2.1 i0.01 f0.4 | 344-voxscrm-male-in-shock-4-344-audio g-3 p1.45 | chris-smash-medium-impact-lots-large g-5 d0.2 f0.3"],
      b=["articulate-processed-glass-reversed-layer-dist@15+1.1 i0.01 f0.5 l9000 | chris-smash-medium-impact-lots-large g-3 d0.05", "articulate-processed-glass-reversed-layer-dist@8+1.1 i0.01 f0.5 l9000 | chris-bottle-break-smash-messy#1 g-3 d0.05"],
      c=["344-pain-agony-wounded-2-344-audio p1.5 f0.3 | raconteur-glass-tall-narrow-tone-rubbing-music@4+1.0 g-2 p2.2 i0.01 f0.5", "344-pain-agony-wounded-2-344-audio p1.6 f0.3 | raconteur-glass-tall-narrow-tone-rubbing-music@7+1.0 g-2 p2.3 i0.01 f0.5"])
sound("WandHit_ShrillNote", -19, "Hits", "Near", "The note cuts through an enemy", "Glass in flesh",
      a=["bluezoneco-0274-impact-break-small-014 | game-01-horror-stab-medium-10 g-7", "chris-smash-medium-impact-lots-large f0.3 | timothy-impact-in-to-flesh-removed-6 g-7", "chris-bottle-break-smash-messy#1 f0.3 | timothy-slash-remove-from-flesh-medium-14 g-7"])
sound("WandGather_CrimsonOath", -18, "Casts", "Far", "A vow is spoken before blood spears break out of the ground", "A demonic whisper, blood wakes up",
      a=["sound-vocalization-textures-reverse-delay-demo@1.06+0.9 p0.8 i0.05 f0.3 | mattia-meat-blood-medium-movement-various-09 g-5", "sound-vocalization-textures-reverse-delay-demo@1.7+0.9 p0.75 i0.05 f0.3 | mattia-meat-blood-medium-movement-various-09 g-5 p0.9"], b=["articulate-spell-hocus-pocus-2-lr@0.5+1.0 p0.8 i0.1 f0.4 | articulate-spell-hocus-pocus-2-lr@2+0.9 p0.65 g-3 i0.1 f0.4"], c=["rock-magic-black-summon-necromancer@0+1.1 f0.4 | c2caudio-alien-evil-1@1+1.0 g-3 i0.1 f0.4"])
sound("WandFly_CrimsonOath", -22, space="Near", when="The line of spears races through the ground, looping for half a second", feel="Stone and flesh split open", loop=1.2, **FLIGHT,
      a=["alexander-stream-down-heavy-02@2+2.0 | articulate-wriggle-tortured-squishy-slime@4+2.0 g-3"])
sound("WandErupt_CrimsonOath", -17, "Impacts", "Far", "One blood spear shoots out of the ground, several in a row", "Wet and hard, a blade of blood",
      a=["timothy-slash-remove-from-flesh-hard-1#1 | mattia-impact-slime-various-22@0+0.6 g-2 f0.3 | mechanical-hit-debris-rbd-02@0+0.5 g-9 f0.2", "timothy-slash-remove-from-flesh-hard-4#1 | mattia-impact-slime-various-63@0.09+0.6 g-2 f0.3 | mechanical-hit-debris-rbd-02@0+0.5 g-9 p1.12 f0.2", "timothy-slash-remove-from-flesh-hard-1#2 | mattia-impact-slime-various-22@0+0.6 g-2 p1.15 f0.3 | soundrange-boulder-impact-on-stones-14@0+0.5 g-8 f0.2", "timothy-impact-in-to-flesh-removed-6 | mattia-impact-slime-various-63@0.09+0.6 g-2 p0.88 f0.3 | mechanical-drop-on-debris-rbd-03#1 g-9"])
sound("WandHit_CrimsonOath", -17.5, "Hits", "Near", "A blood spear goes through an enemy", "Run through, bones and all",
      a=["timothy-slash-remove-from-flesh-hard-4#1 p0.85 | timothy-flesh-bone-crunch-hard-5 g-4 | the-deep-punch-02 g-3 p0.9", "timothy-slash-remove-from-flesh-hard-1#1 p0.85 | timothy-bone-break-wet-juicy-hard-2 g-6 d0.03 | the-deep-punch-02 g-3", "344-beheading-02@0+0.7 p0.9 f0.2 | timothy-impact-in-to-flesh-removed-6 g-3 p0.85"])
sound("WandGather_GraspingRoots", -20, "Casts", "Near", "Roots wake up under the ground", "Old wood groans",
      a=["bluezone-0254-creaking-tree-005@0.05+0.9 f0.3", "bluezone-0254-creaking-tree-005@1.3+0.9 f0.3"])
sound("WandCast_GraspingRoots", -14.5, "Explosions", "Far", "A wide circle of roots breaks out of the ground", "Wood and earth burst open",
      a=["bluezone-0269-wood-texture-crack-heavy-rumble#1 f0.8", "bluezone-0269-wood-texture-crack-heavy-rumble#1 p0.9 f0.8"], b=["rock-wood-break-small#1 f0.8 | alexander-soil-dirt-debris-heavy-13@0+1.6 g-4 f0.6", "rock-wood-break-small#2 f0.8 | alexander-soil-dirt-debris-heavy-13@0+1.6 g-4 p0.9 f0.6"], c=["alexander-soil-dirt-debris-heavy-13@0+1.6 f0.6 | inmotionau-woodbrk-snap-09-in-motion-audio#2 | eneas-compact-wood-branches-eneas-mentzel-14@0+1.4 g-3 f0.5"])
sound("WandFly_GraspingRoots", -22, space="Far", when="The roots hold enemies for four seconds, looping", feel="Slow wood creaking, groping in the earth", loop=2.2, **FLIGHT,
      a=["bluezone-0269-wood-texture-crack-heavy-rumble@0.35+2.8 p0.95 | effectswor-jacket-biker-file-3-takes-7@2.62+1.5 p0.5 g-4", "bluezone-0269-wood-texture-crack-heavy-rumble@0.2+2.9 p1.0 | effectswor-jacket-biker-file-3-takes-7@7.66+1.35 p0.45 g-4"])
sound("WandErupt_GraspingRoots", -20, "Impacts", "Far", "A single root lashes out, again and again", "Crack of living wood",
      a=["bluezone-0254-crushing-branches-001-001 f0.2 | alexander-soil-dirt-debris-heavy-13@0+0.5 g-6 f0.2", "inmotionau-woodbrk-snap-09-in-motion-audio#2 | alexander-soil-dirt-debris-heavy-13@0.4+0.5 g-6 f0.2", "bluezoneco-branch-leaf-foliage-impact-short-01 f0.3 | inmotionau-woodbrk-snap-09-in-motion-audio#1 g-3", "inmotionau-woodbrk-snap-09-in-motion-audio#3 | bluezoneco-branch-leaf-foliage-impact-short-01 g-3 p0.9 f0.3"])
sound("WandEnd_GraspingRoots", -19, "Impacts", "Far", "The roots sink back", "Earth falls into holes",
      a=["alexander-soil-dirt-debris-heavy-13 f0.6 | bluezoneco-0279-tree-branch-texture-1-004@0+1.2 g-5 f0.4", "alexander-soil-dirt-debris-heavy-13 p0.9 f0.6 | bluezoneco-0279-tree-branch-texture-1-004@0.6+1.2 g-5 f0.4"])
sound("WandHit_GraspingRoots", -21, "Hits", "Near", "Roots squeeze an enemy", "Slow crushing, ribs give in",
      a=["inmotionau-woodbrk-snap-09-in-motion-audio#1 p0.7 | mattia-bone-break-stick-creak-various-07 g-2 p0.8 f0.2", "bluezone-0254-crushing-branches-001-001@0+0.6 p0.8 f0.2 | justsounde-gorebone-bone-breaks-celery-01-gmp#3 g-4 p0.8 f0.15", "inmotionau-woodbrk-snap-09-in-motion-audio#3 p0.65 | mattia-bone-break-stick-creak-various-07 g-3 p0.7 f0.2"])
sound("WandGather_TyrantStride", -17, "Casts", "Far", "The tyrant's leg gathers fire", "A furnace growls",
      a=["olivier-fire-vocals-6@0.2+1.1 p0.85 i0.03 f0.4", "olivier-fire-vocals-6@2.4+1.1 p0.85 i0.03 f0.4"], b=["bluezone-0261-texture-fire-whoosh-003@0+1.0 f0.4 | articulate-grumble-02 g-3 p0.7"], c=["sound-fire-spell-dragon-trap-03@0+1.0 f0.4 | lukas-6-black-boss-scream-04@0+0.9 g-4 p0.7 f0.3"])
sound("WandFly_TyrantStride", -20, space="Near", when="A line of fire splits the ground, looping for half a second", feel="Rushing fire and stone", loop=1.4, **FLIGHT,
      a=["gregor-winds-binaural-swoosh-waves-02@4.5+2.4 | alexander-stream-down-heavy-02@3+2.4 g-4"])
sound("WandErupt_TyrantStride", -14.5, "Explosions", "Far", "One giant burning footstep, several in a row", "Something very large walks, fire comes up",
      a=["gregor-impacts-large-ignition-03@0+0.9 f0.4 | soundrange-boulder-impact-on-stones-14 g-2", "gregor-impacts-large-ignition-03@0+0.9 p0.9 f0.4 | mechanical-smash-on-debris-rbd-04#1 g-2", "sound-fire-spell-dragon-trap-03@0.05+0.9 f0.4 | mechanical-drop-on-debris-rbd-03#1 g-2"])
sound("WandFly_ArcaneBolt", -28, space="Near", when="A small magic bolt is in the air, looping for half a second", feel="Faint magical hum", loop=1.0, **FLIGHT,
      a=["david-ambience-05@6+1.8 p1.2"])
sound("WandFly_Fireball", -21, space="Near", when="The fireball is in the air, looping for a second", feel="Roaring flame rushing past", loop=1.6, **FLIGHT,
      a=["gregor-textures-rumbling-glitch@12+2.6 g-4 | pole-low-intensity-with-crackling-mkh-8060@30+4.0 p0.75 h120"])
sound("WandWeight", -17, "Casts", "Far", "Added to every attack of a merged wand", "A short deep blow that adds weight",
      a=["bluezone-0212-impact-007@0+0.7 f0.4", "baxter-03-hit-big-drum@0+0.7 f0.4", "shapeforms-impact-low-thud-10 | bluezone-0212-impact-007@0+0.7 g-3 p1.15 f0.4"])
sound("WandBlow", -13.5, "Explosions", "Far", "A large attack without an element explodes", "Bones, flesh and stone",
      a=["344-heavy-body-crunch-02@0+1.0 f0.4 | mechanical-drop-on-debris-rbd-03#1 g-2 | baxter-03-hit-big-drum@0+0.9 g-2 f0.5", "sound-smash-juicy-smash-07#1 f0.3 | mechanical-smash-on-debris-rbd-04#1 g-2 | baxter-03-hit-big-drum@0+0.9 g-2 p1.1 f0.5"])
sound("WandPickup", -19, "Pickups", None, "The player picks up a new wand", "Carved wood in the hand, something in it breathes in",
      a=["the-hit-11 p0.6 | airborne-exhale-ghost-evil-hostile-snarl-1@0.4+0.9 g-6 p0.8 i0.2 f0.4 | prismo-bowl-strike-sustain-d-02@0+1.0 g-7 d0.05 f0.6", "the-stick-hit-13-wild p0.6 | airborne-exhale-ghost-evil-hostile-snarl-1@1.6+0.9 g-6 p0.8 i0.2 f0.4 | prismo-bowl-strike-sustain-d-02@0+1.0 g-7 p0.75 d0.05 f0.6"])
sound("WandPlace", -22, "Interface", None, "A wand is put on a key of the toolbar", "Wood into an iron bracket",
      a=["thelibrary-hotel-door-metal-deadbolt-unlock-02 | the-hit-11 g-3 p0.7", "thelibrary-hotel-door-metal-deadbolt-unlock-02 p1.1 | the-stick-hit-13-wild g-3 p0.7", "thelibrary-hotel-door-metal-deadbolt-unlock-02 p0.92 | the-stick-hit-07-defend#1 g-3 p0.7"])
sound("WandApart", -16, "Important", None, "A merged wand is torn apart into its two parents", "Flesh stretches and rips, two sticks fall",
      a=["344-skin-peel-04@0.99+1.0 f0.3 | timothy-bone-break-wet-juicy-hard-2 g-4 d0.7 | the-hit-11 g-4 p0.6 d0.95 | the-stick-hit-13-wild g-5 p0.65 d1.08", "rdgsfx007-humanoid-guts-04@0.3+1.0 f0.3 | timothy-bone-break-flesh-tear-soft-5 g-3 d0.6 | the-stick-hit-13-wild g-4 p0.6 d0.95 | the-hit-11 g-5 p0.65 d1.1"])
sound("WandSlotOpen", -17, "Important", None, "A new key of the toolbar opens at a new level", "An iron bolt is drawn, a door stands open",
      a=["thelibrary-hotel-door-metal-deadbolt-unlock-02 p0.7 | soundmorph-door-medieval-open-16@0.2+1.3 g-3 d0.12 f0.5 | inspectorj-movement-distant-very-short-03-01 g-9 d0.2"])

# Hits by element, on top of the sounds of flesh and armour

sound("HitArcane", -22, "Hits", "Near", "Magic hits an enemy", "A small magical snap", a=["david-impact-creation-20@0+0.4 p1.2 f0.2", "david-impact-creation-20@0+0.4 p1.35 f0.2", "david-impact-creation-20@0+0.4 p1.05 f0.2"])
sound("HitFire", -21, "Hits", "Near", "Fire hits or burns an enemy", "Skin that sizzles", a=["articulate-chemical-acid-sizzle-burn-short-02@0+0.5 f0.3", "articulate-chemical-acid-sizzle-burn-short-02@0.6+0.5 f0.3", "articulate-chemical-acid-sizzle-burn-short-02@1.15+0.5 f0.3"])
sound("HitFrost", -21, "Hits", "Near", "Ice hits an enemy", "A crack of ice", a=["stuart-impact-lite-02", "stuart-smash-light-02@0+0.4 f0.15", "gamemaster-bullet-impact-ice-06@0+0.4 f0.2"])
sound("HitLightning", -21, "Hits", "Near", "Electricity hits an enemy", "A short spark", a=["hear-arc-weld-electrical-sparks-3#1", "hear-arc-weld-electrical-sparks-3#4", "hear-arc-weld-electrical-sparks-3@0.36+0.25 f0.1"])
sound("HitNature", -21, "Hits", "Near", "Poison or thorns hit an enemy", "Snapping twigs, wet", a=["bluezone-0254-crushing-branches-001-001@0+0.4 f0.15", "inmotionau-woodbrk-snap-09-in-motion-audio#1 | mattia-liquid-splat-impact-slime-various-09 g-4", "bluezoneco-branch-leaf-foliage-impact-short-01@0+0.4 f0.15"])
sound("HitVoid", -20, "Hits", "Near", "Void magic hits an enemy", "A dull inward blow", a=["bluezone-0217-impact-014@0+0.6 f0.4 p1.2", "bluezone-0217-impact-014@0+0.6 f0.4 p1.35", "bluezone-0217-effect-004@0+0.6 f0.4 p1.2"])
sound("HitPhysical", -20, "Hits", "Near", "A blunt blow hits", "A plain hard punch", a=["the-deep-punch-02", "pmsfx-lb-punch-simple-clean-deep-48", "coll-punch-02-b#1 | shapeforms-impact-low-thud-10 g-3"])

# Gore

sound("FleshHit", -18, "Gore", "Near", "Any attack hits a living enemy, many times a second", "Wet, meaty and short",
      a=["timothy-impact-blood-squirt-wet-medium-104", "timothy-flesh-wet-blood-splat-medium-11#1", "timothy-flesh-wet-blood-splat-soft-4@0+0.45 f0.2", "timothy-crunchy-flesh-impact-blood-squirt-hard#1", "timothy-flesh-bone-crunch-wet-hard-4@0.17+0.5 f0.2"],
      b=["mattia-impact-slime-various-05", "mattia-impact-slime-various-16", "mattia-liquid-splat-impact-slime-various-09", "mattia-impact-slime-various-22@0+0.5 f0.2", "mattia-impact-slime-various-63@0.09+0.5 f0.2"],
      c=["soundbits-splatter-splat-153#1", "soundbits-stab-punch-hit-136", "coll-punch-02-b#2 | soundbits-splatter-splat-153@0.5+0.3 g-4 f0.1", "soundopoli-punch-spurt-blood-001 | sound-smash-juicy-smash-07@0+0.4 g-3 f0.2", "coll-punch-02-b#4 | mattia-liquid-splat-impact-slime-various-09 g-3"])
sound("BoneCrack", -18, "Gore", "Near", "Critical hits and deaths", "Bones break inside the body",
      a=["timothy-bone-break-wet-juicy-hard-2 h60", "timothy-bone-break-flesh-tear-soft-5", "timothy-flesh-bone-crunch-hard-5@0+0.5 f0.15", "membrans-cracking-18@0.17+0.3", "membrans-cracking-34"],
      b=["mattia-leeks-break-bone-crack-body-arm-13", "mattia-bone-break-stick-creak-various-07@0+0.5 f0.15", "submerged-snap-bone-break-quick-fast-sharp#1", "submerged-snap-bone-break-quick-fast-sharp#2", "soundbits-crunch-rip-024@0.08+0.5 f0.15"],
      c=["justsounde-gorebone-bone-breaks-celery-01-gmp#2", "justsounde-gorebone-bone-breaks-celery-01-gmp#3", "justsounde-gorebone-bone-breaks-celery-01-gmp#5", "justsounde-gorebone-bone-breaks-celery-01-gmp#7", "articulate-crack-crush-break-with-tension#6 f0.15"])
sound("GoreBurst", -14, "Gore", "Far", "An enemy bursts apart", "Guts, blood and bone fly through the courtyard",
      a=["timothy-impact-blood-squirt-wet-hard-49#1 | timothy-flesh-bone-crunch-wet-hard-4 g-2 | baxter-03-hit-big-drum@0+0.7 g-6 f0.4 | matiasmacs-blood-drips#1 g-12 d0.4", "timothy-impact-blood-squirt-wet-hard-49#2 | timothy-flesh-bone-crunch-hard-5 g-2 | baxter-03-hit-big-drum@0+0.7 g-6 p1.1 f0.4 | matiasmacs-blood-drips#3 g-12 d0.4", "timothy-impact-blood-squirt-wet-hard-49#1 p0.88 | timothy-bone-break-wet-juicy-hard-2 g-4 d0.03 | baxter-03-hit-big-drum@0+0.7 g-6 f0.4 | matiasmacs-blood-drips#2 g-12 d0.4"],
      b=["344-heavy-body-crunch-02@0+1.5 f0.6 | sound-smash-juicy-smash-07#1 g-2", "sound-smash-juicy-smash-07#1 p0.9 | 344-heavy-body-crunch-02@0.8+1.4 g-1 f0.6", "sound-smash-juicy-smash-07#1 p1.08 | 344-heavy-body-crunch-02#2 g-1"],
      c=["rdgsfx007-humanoid-guts-04@0+1.3 f0.5 | game-01-horror-hammer-impact-huge#2 g-2", "sound-attack-flesh-rip-01 | mattia-meat-blood-long-movement-various-19@0.1+1.2 g-3 f0.5 | game-01-horror-hammer-impact-huge#3 g-3", "rdgsfx007-humanoid-guts-04@1.3+1.3 f0.5 | game-01-horror-hammer-impact-huge#1 g-2"])
sound("BloodDrip", -30, "Drips", "Near", "Blood drips after a kill", "Quiet drops on stone", a=["matiasmacs-blood-drips#4", "matiasmacs-blood-drips#5", "matiasmacs-blood-drips#6", "matiasmacs-blood-drips#7", "matiasmacs-blood-drips#8"])

# The player

sound("StepStone", -28, "Steps", "Near", "The mage walks over the flagstones, twice a second", "Soft boots on stone, never annoying",
      a=["levan-fs-concrete-crouch-n-02 f0.2", "levan-fs-concrete-crouch-n-05 f0.2", "levan-fs-concrete-crouch-n-02 p1.08 f0.2", "levan-fs-concrete-crouch-n-05 p1.08 f0.2", "levan-fs-concrete-crouch-n-02 p0.94 f0.2"],
      b=["tovusound-boot-walk-fast-run-jog-close#1", "tovusound-boot-walk-fast-run-jog-close#2", "tovusound-boot-walk-fast-run-jog-close#3", "tovusound-boot-walk-fast-run-jog-close#5", "tovusound-boot-walk-fast-run-jog-close#8"],
      c=["studio-23-footsteps-gravel-loafers-loops-walk#2 h80", "studio-23-footsteps-gravel-loafers-loops-walk#4 h80", "studio-23-footsteps-gravel-loafers-loops-walk#6 h80", "studio-23-footsteps-gravel-loafers-loops-walk#8 h80", "studio-23-footsteps-gravel-loafers-loops-walk#10 h80"])
sound("Dash", -19, "Casts", "Near", "The mage dashes", "Cloth and air", a=["airborne-whoosh-fabric-glove-airy-breathy-punc | soundholde-tshirt-fast-short-swings-stereo-ort#1 g-3 f0.15", "airborne-whoosh-fabric-glove-airy-breathy-punc p0.9 | soundholde-tshirt-fast-short-swings-stereo-ort#3 g-3 f0.15", "airborne-whoosh-fabric-glove-airy-breathy-punc p1.1 | soundholde-tshirt-fast-short-swings-stereo-ort#6 g-3 f0.15"])
sound("PlayerHurt", -15, "Important", None, "The mage is hit", "Human pain, short and believable, with a blow under it",
      a=["pole-getting-hit-medium-intensity-ehrlund-1#2 | the-deep-punch-02 g-5", "pole-getting-hit-medium-intensity-ehrlund-1#6 | the-deep-punch-02 g-5 p0.9", "pole-getting-hit-medium-intensity-ehrlund-1#9 | the-deep-punch-02 g-5", "pole-getting-hit-medium-intensity-ehrlund-1#14 | the-deep-punch-02 g-5 p1.1"],
      b=["articulate-man-pain-hurt-grunt-big-03 | pmsfx-lb-punch-simple-clean-deep-48 g-6", "soundbits-male-shout-pain-132 | pmsfx-lb-punch-simple-clean-deep-48 g-6", "articulate-man-pain-hurt-grunt-big-03 p0.94 | pmsfx-lettuce-withcontactmic-enhanced-mkh-8040 g-6", "soundbits-male-shout-pain-132 p0.94 | pmsfx-lettuce-withcontactmic-enhanced-mkh-8040 g-6"],
      c=["bottle-grunt-pain-male-10-library-004 | the-deep-punch-02 g-5", "344-grunts-16 | the-deep-punch-02 g-5", "bottle-grunt-pain-male-10-library-004 p0.93 | the-deep-punch-02 g-5", "344-grunts-16 p0.93 | the-deep-punch-02 g-5"])
sound("Heartbeat", -19, "Important", None, "Health is low", "A tired heart, close to the ear", a=["airborne-pulse-throb-steady-accelerate-panic-f#6 l400 f0.1", "airborne-pulse-throb-steady-accelerate-panic-f#8 l400 f0.1"])

# Loot and interface

sound("Gold", -22, "Pickups", None, "Gold is picked up", "A few old coins", a=["effectswor-coins-hand-jingle-movement-takes-6#1", "effectswor-coins-hand-jingle-movement-takes-6#2", "shapeforms-in-sack-held-by-drawstring-06", "cb-many-12"])
sound("PickupCommon", -25, "Pickups", None, "An ordinary item is picked up", "Cloth and leather", a=["double-leather-rustle-03 f0.3", "3maze-put-book-on-shelf-013", "double-leather-rustle-03 p1.15 f0.3"])
sound("PickupUncommon", -23, "Pickups", None, "A better item is picked up", "Leather and a small dark bell", a=["double-leather-rustle-03 g-2 f0.3 | prismo-bowl-strike-sustain-d-02@0+1.0 g-3 p1.5 f0.7", "3maze-put-book-on-shelf-013 g-2 | prismo-bowl-strike-sustain-d-02@0+1.0 g-3 p1.33 f0.7"])
sound("PickupRare", -21, "Pickups", None, "A rare item is picked up", "A deep bowl rings", a=["double-leather-rustle-03 g-4 f0.3 | prismo-bowl-strike-sustain-d-02@0+1.8 f1.2", "3maze-put-book-on-shelf-013 g-4 | prismo-bowl-strike-sustain-d-02@0+1.8 p1.12 f1.2"])
sound("PickupEpic", -18, "Important", None, "An epic item is picked up", "Dark bells, something precious", stereo=True, a=["prismo-bowl-strike-sustain-d-02@0+3.0 p0.75 f2 | cb-enchanting-bells-4@0.5+3 g-3 f2"])
sound("PickupLegendary", -15, "Important", None, "A legendary item is picked up", "Harp, bells and a deep blow, awe", stereo=True, a=["cb-harp-glissando-10-b@0+4.0 f2 | prismo-bowl-strike-sustain-d-02@0+4 p0.5 g-2 f2 | bluezone-0212-impact-007@0+1.5 g-3 f0.8"])
sound("Potion", -19, "Interface", None, "A potion is drunk", "Cork, then two gulps", a=["eiravaein-liquid-remove-squeak-slosh-alt-4 | eiravaein-sipping-slurp-swallow-mouthclicks-al#1 d0.35", "eiravaein-liquid-remove-squeak-slosh-alt-4 p1.08 | eiravaein-sipping-slurp-swallow-mouthclicks-al#1 p0.93 d0.35", "eiravaein-liquid-remove-squeak-slosh-alt-4 p0.94 | eiravaein-sipping-slurp-swallow-mouthclicks-al#1 p1.06 d0.35"])
sound("Equip", -20, "Interface", None, "Armour or clothes are put on", "Leather and buckles", a=["double-leather-rustle-03 | inspectorj-movement-distant-very-short-03-01 g-9 d0.15", "effectswor-jacket-biker-file-3-takes-7#1 f0.3 | double-leather-rustle-03 g-4", "double-leather-rustle-03 p0.9 | inspectorj-metal-movement-distant-short-01-02#2 g-9 d0.1"])
sound("MenuOpen", -22, "Interface", None, "The bag or the crafting table opens", "An old book is opened", a=["pmsfx-ba-book-0-29-book-open-paper | articulate-grimoire-open-flip-through-close-01@0.15+0.7 g-3 f0.3"])
sound("MenuClose", -23, "Interface", None, "The window closes", "The book falls shut", a=["3maze-shut-small-book-002"])
sound("Click", -27, "Interface", None, "A button is pressed", "Dry little knock of wood", a=["the-hit-11 p0.9", "the-stick-hit-07-defend#2 p0.9", "the-stick-hit-13-wild p1.1"])
sound("Hover", -34, "Interface", None, "The mouse moves over a button", "Barely there", a=["navi-paper-dust@0+0.12 f0.08 h500", "thelibrary-libraryby-mtc-glass-ticks-25 l4000"])
sound("Denied", -22, "Interface", None, "Not enough mana, or not allowed", "A dull closed thud", a=["baxter-10-hit-deep-thud@0+0.4 p1.5 f0.25 | thelibrary-hotel-door-metal-deadbolt-unlock-02 g-6 p0.8", "baxter-10-hit-deep-thud@0+0.4 p1.35 f0.25 | thelibrary-hotel-door-metal-deadbolt-unlock-02 g-6 p0.75"])
sound("ItemPlace", -24, "Interface", None, "An item is put down on the table", "Wood on stone", a=["3maze-put-book-on-shelf-013", "soundopoli-knife-sword-drop-wood-001#1 g-2 p0.8 f0.2", "3maze-put-book-on-shelf-013 p0.88"])
sound("MergeCharge", -17, "Important", None, "Two wands are pressed into each other on the crafting table for 0.7 seconds", "Flesh and wood squeezed together, tension rises", stereo=True,
      a=["articulate-squeeze-flesh-with-squealing-air-pr@1.5+0.75 i0.3 f0.03 | articulate-wriggle-tortured-squishy-slime@15+0.75 g-2 i0.3 f0.03"],
      b=["articulate-crack-crush-break-with-tension@7.05+0.75 i0.25 f0.03 | mattia-meat-blood-medium-movement-various-09 g-3 | gamemaster-dark-portal-effect-04@0+0.75 rev g-2 i0.4 f0.02"],
      c=["soundmorph-risers-02@8.4+0.75 i0.3 f0.03 | mattia-meat-blood-long-movement-various-19@0.2+0.75 g-1 i0.2 f0.03"])
sound("MergeSuccess", -13.5, "Important", None, "The two wands have become one stronger wand", "A big wet ritual moment: a blow, guts, and something holy and wrong", stereo=True,
      a=["timothy-impact-blood-squirt-wet-hard-49#1 | 344-heavy-body-crunch-02@0+2.2 g-1 f1 | jake-hit-boom-trailer-sub-1-60@0+2.6 g-1 f1.5 | macleod-agnus-dei-x@0+2.8 g-6 d0.1 i0.3 f1.5"],
      b=["sound-smash-juicy-smash-07#1 | rdgsfx007-humanoid-guts-04@0+2 g-2 f0.8 | soundiron-6-stinger-elder-gods-04@0+3 g-2 f1.6 | prismo-bowl-strike-sustain-d-02@0+2.8 p0.5 g-4 f1.6"],
      c=["timothy-flesh-bone-crunch-wet-hard-4 | mattia-meat-blood-long-movement-various-19@0.1+2 g-2 f0.8 | baxter-03-hit-big-drum@0+2.4 g-1 f1.4 | macleod-private-reflection@0.2+2.8 g-4 d0.15 i0.2 f1.5"])
sound("TitleStart", -13, "Important", None, "The game starts from the title screen", "The castle gate falls shut", stereo=True, a=["soundmorph-door-medieval-open-16@0.1+2.8 f1 | bluezone-0251-large-tank-01-03@0+3 g-2 d0.9 f1.5 | bell@2.45+3 g-3 d0.9 f1.8"])
sound("LevelUp", -14, "Important", None, "The mage reaches a new level", "Dark triumph, power fills the body", stereo=True,
      a=["macleod-agnus-dei-x@0+3.2 f1.8 | baxter-03-hit-big-drum@0+1.6 g-4 f0.9"],
      b=["bluezoneco-0273-synth-chimes-texture-001@0.2+3 f1.6 | certified-church-choir-dm g-2 | bluezone-0212-impact-007@0+1.6 g-3 f0.9"],
      c=["prismo-bowl-strike-sustain-d-02@0+3.2 p0.67 f1.8 | cb-harp-glissando-10-b@0+2.6 g-3 f1.4 | baxter-03-hit-big-drum@0+1.6 g-4 f0.9"])

# Knights and archers

sound("KnightStep", -29, "EnemySteps", "Near", "A knight in plate walks, many at once", "Iron boots, quiet", a=["tovusound-237-foley-metal-boot-walk-normal-clo#1", "tovusound-237-foley-metal-boot-walk-normal-clo#3", "tovusound-237-foley-metal-boot-walk-normal-clo#7", "tovusound-237-foley-metal-boot-walk-normal-clo#9", "tovusound-237-foley-metal-boot-walk-normal-clo#12"])
sound("KnightWindup", -21, "Warnings", "Near", "A knight raises his sword to strike", "A blade is drawn back", a=["rock-sword-unsheathe#1 f0.5", "rock-sword-unsheathe#2 f0.5", "344-sword-scrapes-multiple-metal-slash-draw#2"])
sound("KnightSwing", -17, "Hazards", "Near", "The heavy sword comes down on the stones", "Weight and steel",
      a=["david-slash-impact-v-2-assorted-18 | soundholde-slow-long-swings-stereo-ortf-8040#10 g-4", "david-slash-impact-v-2-assorted-18 p0.9 | soundholde-slow-long-swings-stereo-ortf-8040#14 g-4", "david-swsh-swing-3-large-03 p0.9 | bluezone-0261-tool-axe-whoosh-impact-003 g-4 d0.12", "david-melee-pack-96-khz-stereo-normal-39 p0.75 | smartsound-sword-hit-metal-02 g-6 p0.8 d0.24 f0.25"])
sound("ArmorHit", -19, "Hits", "Near", "An attack hits a knight in plate and mail, often", "Steel on steel with weight, not a tin can",
      a=["double-plate-impact-hard-02 | double-chainmail-impact-hard-03 g-4", "double-plate-impact-hard-02 p0.9 | double-chainmail-impact-hard-03 g-4 p1.1", "double-chainmail-impact-hard-03 | double-weapon-impact-parry-01 g-5", "double-weapon-impact-parry-01 p0.92 f0.25", "double-plate-impact-hard-02 p1.1 | double-weapon-impact-parry-01 g-6 f0.25"],
      b=["smartsound-sword-hit-metal-02 f0.25", "soundopoli-knife-sword-hit-multiple-003#1", "soundopoli-knife-sword-hit-multiple-003#2", "2496sounde-captain-shield-metal-hit-5@0.4+0.6 f0.3", "smartsound-impact-metal-short-slam-03 f0.25"],
      c=["justsounde-weaparmr-metal-shield-block-hits-mw#1 f0.3", "justsounde-weaparmr-metal-shield-block-hits-mw#2 f0.3", "justsounde-weaparmr-metal-shield-block-hits-mw#3 f0.3", "justsounde-weaparmr-metal-shield-block-hits-mw#4 f0.3", "justsounde-weaparmr-metal-shield-block-hits-mw#5 f0.3"])
sound("KnightHurt", -20, "Voices", "Near", "A knight is wounded", "A man grunts inside a helmet", pick="b",
      a=["pole-getting-hit-medium-intensity-ehrlund-1#3 p0.86", "pole-getting-hit-medium-intensity-ehrlund-1#7 p0.86", "pole-getting-hit-medium-intensity-ehrlund-1#11 p0.86", "pole-getting-hit-medium-intensity-ehrlund-1#17 p0.86"],
      b=["soundbits-male-grunt-shout-317 p0.85", "soundbits-male-shout-pain-132 p0.85", "articulate-man-pain-hurt-grunt-big-03 p0.82", "soundbits-male-grunt-shout-317 p0.78"],
      c=["gamemaster-voice-male-b-battle-shout-short-09 p0.8", "344-grunts-16 p0.8", "gamemaster-voice-male-b-death-low-09@0+0.6 p0.88 f0.2", "344-scream-war-cry-fight-shout-3@0+0.6 p0.8 f0.2"])
sound("KnightDeath", -15, "Deaths", "Far", "A knight dies and falls in his armour", "A last cry and iron on stone",
      a=["gamemaster-voice-male-b-death-low-09@0+0.95 p0.9 f0.35 | smartsound-armor-body-drop-chain-leather-short@0.2+1.0 d0.65 f0.2 | double-plate-impact-hard-02 g-7 d1.04", "344-voxscrm-male-in-shock-4-344-audio p0.8 f0.2 | smartsound-armor-body-drop-chain-leather-short@0.2+1.0 p0.95 d0.22 f0.2 | double-chainmail-impact-hard-03 g-6 d0.62"],
      b=["344-pain-agony-wounded-2-344-audio p0.85 f0.3 | red-feet-mid-mono-med-impact-02 g-2 d0.7 | double-plate-impact-hard-02 g-3 d0.72", "344-voxscrm-male-in-shock-4-344-audio p0.8 | red-feet-mid-mono-med-impact-02 g-2 d0.5 | double-chainmail-impact-hard-03 g-3 d0.52"],
      c=["soundbits-male-shout-pain-132 p0.75 | smartsound-armor-body-drop-chain-leather-short@0.2+1.0 g-1 d0.35 f0.2 | soundopoli-chain-movement-on-variety-001#6 g-10 d0.4", "soundbits-male-grunt-shout-317 p0.72 | smartsound-armor-body-drop-chain-leather-short@0.2+1.0 g-1 d0.4 f0.2 | soundopoli-chain-movement-on-variety-001#5 g-10 d0.45"])
sound("BowDraw", -23, "Warnings", "Near", "A dead archer draws his bow", "Wood and string under tension", a=["effectswor-jacket-biker-file-3-takes-7#2 p0.9 f0.4 l6000", "effectswor-jacket-biker-file-3-takes-7#4 p0.9 f0.4 l6000", "effectswor-jacket-biker-file-3-takes-7#6 p0.9 f0.4 l6000"])
sound("ArrowShot", -18, "Hazards", "Far", "An arrow is shot at the player", "String snaps, arrow leaves", a=["2496sounde-hawk-arrow-flies-bow-arrow-shoot-2@0.14+0.8 f0.3", "2496sounde-hawk-arrow-flies-bow-arrow-shoot-2@0.14+0.8 p1.1 f0.3", "eiravaein-atbow-snap-buzz-airy-bright-alt | soundbits-swoosh-rope-whip-075 g-3 p1.4", "eiravaein-atbow-snap-buzz-airy-bright-alt p0.9 | soundbits-swoosh-rope-whip-075 g-3 p1.25"])
sound("ArrowHit", -22, "Hazards", "Near", "An arrow hits stone or wood", "A hard short thunk", a=["smartsound-bow-arrow-hit-05@0.12+0.5 f0.2", "soundmorph-3-crossbow-arrow-hit-2 f0.3", "smartsound-bow-arrow-hit-05@0.12+0.5 p1.1 f0.2", "soundmorph-3-crossbow-arrow-hit-2 p1.1 f0.3"])
sound("ArcherHurt", -21, "Voices", "Near", "A dead archer is wounded", "Dry hiss of something without lungs", a=["rdgsfx002-creature-hiss-4@0.31+0.6 f0.2", "rdgsfx002-hisses-11@0.2+0.6 f0.2", "rdgsfx002-hisses-16@0.52+0.7 f0.3"])
sound("ArcherDeath", -16, "Deaths", "Far", "A dead archer falls apart", "A shriek and rattling bones",
      a=["rdgsfx002-creature-screeches-12@0.97+1.2 f0.4 | justsounde-gorebone-bone-breaks-celery-01-gmp#4 g-3 d0.4", "sounds-pain-scream-5#1 p1.15 | articulate-crack-crush-break-with-tension@7.05+1.0 g-2 d0.4 f0.3", "coll-aggressive-02-c@6.7+1.2 f0.3 | rock-wood-break-small#3 g-5 d0.4 f0.6"])

# The Red Revenant, a giant dead knight in red armour

sound("BossRoar_RedRevenant", -11.5, "Important", "Boss", "The boss appears, and at each third of his health", "Deep, huge, inhuman, rage from an iron helmet",
      a=["gamemaster-growl-long-05 p0.8 f0.8 | soundbits-monster-roar-growl-009@0+3 p0.75 g-3 f0.8", "gamemaster-taunt-03@0+3.4 p0.78 f0.8 | soundbits-monster-roar-growl-009@0+3 p0.7 g-3 f0.8"],
      b=["coll-rage-13-b p0.85 f0.5", "coll-voices-11@2.95+3.4 p0.8 f0.6"],
      c=["thelibrary-growl-monster-roar-26-96-k p0.75 f0.6 | fox-t-rex-roar-03 p0.8 g-3", "thelibrary-screech-monster-roar-34-96-k@0+3 p0.65 f0.8 | thelibrary-growl-monster-roar-26-96-k p0.7 g-2 f0.6"],
      d=["varazuvi-dragon-roaring-4@0.2+4 p0.8 f0.9 | lukas-6-black-boss-scream-04 p0.65 g-2"])
sound("BossWindup", -17, "Warnings", "Far", "The boss raises his weapon", "Heavy breath and steel", a=["articulate-grumble-02 p0.8 | rock-sword-unsheathe#3 g-6 p0.8 f0.6", "soundbits-monster-pain-death-121#1 p0.6 g-1 f0.3 | rock-sword-unsheathe#1 g-6 p0.8 f0.6"])
sound("BossCharge", -14, "Explosions", "Boss", "The boss charges at the player", "Tons of iron at a run", a=["lukas-6-black-boss-scream-04 p0.7 | studio-23-footsteps-metal-boots-loop-jogging@0+1.5 g-1 p0.7 f0.4", "matiasmacs-creature-monster-attack-09 p0.6 | studio-23-footsteps-metal-boots-loop-jogging@3+1.5 g-1 p0.7 f0.4 | justsounde-whsh-whoosh-low-07-tw-1#1 g-3 f0.6"])
sound("BossVolley", -17, "Hazards", "Far", "The boss throws shards of blood and iron", "Blades through the air, wet", a=["bluezone-0236-whoosh-021@0.17+0.9 f0.4 | timothy-slash-remove-from-flesh-hard-1#2 g-5", "david-slash-impact-v-2-assorted-18 | timothy-slash-remove-from-flesh-hard-4#2 g-4 | soundbits-swoosh-rope-whip-075 g-4", "bluezone-0236-whoosh-037@0.25+0.9 f0.4 | timothy-impact-in-to-flesh-removed-6 g-5"])
sound("BossStep", -22, "EnemySteps", "Far", "The boss walks", "Each step shakes the ground", a=["soundrange-boulder-impact-on-stones-14 p0.7 f0.4 | tovusound-237-foley-metal-boot-walk-normal-clo#5 g-3 p0.7", "baxter-10-hit-deep-thud@0+0.7 p1.2 f0.4 | tovusound-237-foley-metal-boot-walk-normal-clo#7 g-2 p0.7", "soundrange-boulder-impact-on-stones-14 p0.62 f0.4 | tovusound-237-foley-metal-boot-walk-normal-clo#11 g-3 p0.7"])
sound("BossHurt", -17, "Voices", "Far", "The boss takes a heavy hit", "Angry pain of something huge",
      a=["gamemaster-hurt-pain-01 p0.8", "gamemaster-growl-long-05@0+0.7 p0.85 f0.3"], b=["soundbits-monster-pain-death-121#1 p0.75", "sounds-pain-scream-5#1 p0.72"], c=["thelibrary-groany-monster-pain-118-96-k@0+0.9 p0.7 i0.02 f0.3", "thelibrary-groany-monster-pain-118-96-k@6+0.9 p0.7 i0.02 f0.3"])
sound("BossTaunt", -15, "Important", None, "The boss laughs over the dead player", "Slow, cruel, enormous", a=["sound-male-cackling-giggling-03@6.05+1.0 p0.5 | sound-male-cackling-giggling-03@0.38+1.1 p0.5 d1.9 g-1", "gamemaster-taunt-03 p0.72 f0.6"])
sound("BossDeath", -11.5, "Important", "Boss", "The boss dies, screams and falls", "A long terrible end, then tons of iron fall",
      a=["gamemaster-death-01 p0.7 f0.6 | smartsound-armor-body-drop-chain-leather-short@0.2+1 p0.7 d2.3 | bluezone-0251-large-tank-01-03@0+3 g-2 d2.4 f1.5"],
      b=["thelibrary-groany-monster-pain-118-96-k@0+3.6 p0.72 f1 | soundbits-monster-roar-growl-009@0+3 p0.65 g-3 f1 | double-sawblade-drop g-2 p0.6 d3.2 | baxter-03-hit-big-drum@0+2 g-2 d3.2 f1"],
      c=["lukas-6-twin-head-death-03 p0.55 f0.5 | lukas-6-black-boss-scream-04 p0.5 g-2 d0.1 | bluezone-0258-impact-069 g-1 d2.4 f0.8 | double-chainmail-impact-hard-03 p0.6 g-2 d2.4"])
sound("BossSlam", -11.5, "Explosions", "Boss", "The boss smashes the ground and a shockwave runs out", "The heaviest blow in the game, stone breaks",
      a=["articulate-ground-impact-large-falling-rocks-v@0.05+2.4 p0.85 f0.9 | baxter-10-hit-deep-thud@0+1.5 g-3 f0.8", "articulate-ground-impact-large-falling-rocks-v@0.05+2.4 p0.78 f0.9 | baxter-03-hit-big-drum@0+1.5 g-3 f0.8"],
      b=["game-01-horror-hammer-impact-huge#2 p0.7 | mechanical-drop-on-debris-rbd-03#1 g-1 p0.8 | bluezone-0212-impact-007@0+2 g-1 f0.9", "game-01-horror-hammer-impact-huge#3 p0.7 | mechanical-smash-on-debris-rbd-04#1 g-1 p0.8 | bluezone-0212-impact-007@0+2 g-1 p0.9 f0.9"],
      c=["jake-hit-boom-trailer-sub-1-02@0.54+2.4 f1.2 | soundrange-boulder-impact-on-stones-14 g-1 p0.75", "jake-hit-boom-trailer-sub-1-78@0.04+2.4 f1.2 | mechanical-smash-on-debris-rbd-04#2 g-1 p0.8"])
sound("HazardStrike", -16, "Hazards", "Far", "Spikes or rocks hit the ground where a warning was", "Stone breaks", a=["mechanical-hit-debris-rbd-02 f0.4", "soundrange-boulder-impact-on-stones-14 f0.4", "mechanical-smash-on-debris-rbd-04#1 f0.3"])
sound("Telegraph", -22, "Warnings", "Far", "A warning before a dangerous blow, often", "Dread that swells, never an alarm", a=["bluezone-0217-effect-004@0.8+0.6 p1.3 i0.3 f0.15", "bluezone-0212-effect-004@1+0.6 i0.3 f0.15", "david-ambience-menacing-05@2+0.6 p1.2 i0.3 f0.15"])
sound("EnemyShot", -22, "Hazards", "Far", "A creature spits a projectile", "Wet spit through the air", a=["david-spells-cast-short-whistling-04@0+0.5 f0.25 | mattia-liquid-splat-impact-slime-various-09 g-4", "david-spells-cast-short-whistling-04@0+0.5 p1.12 f0.25 | soundbits-splatter-splat-153#1 g-5"])

# The courtyard

sound("PortalOpen", -13, "Important", "Boss", "The way out opens after the boss", "A gate into another place", a=["rock-magic-black-summon-necromancer@0+4 f1.8 | gamemaster-dark-portal-effect-04@0+3.6 g-2 f1.5"])
sound("PortalLoop", -24, "Loops", "Near", "The portal stands open, looping", "A calm magical draught", loop=4.5, a=["david-ambience-05@4+6.5 p0.9"])
sound("FireLoop", -26, "Loops", "Near", "Torches and braziers burn, looping", "Real fire, crackling", loop=9.0, sound_class="Ambience", a=["pole-low-intensity-with-crackling-mkh-8060@20+11.5"])
sound("RiverLoop", -25, "Loops", "Far", "A thick red river runs past the courtyard, looping", "Slow, dark water", loop=8.0, sound_class="Ambience", a=["west-cave-ambience-drops-river-t-05@8+10.5 p0.85"])
AMBIENCE = dict(sound_class="Ambience", stereo=True)
sound("AmbCourtyard", -28, "Loops", None, "The background of the castle courtyard at night, always there, looping", "Night wind around old walls, lonely, no birds, no modern noise", loop=16.0, **AMBIENCE,
      a=["hzandbits-howl-tonal-mumble@4+19 h60 | articulate-whistling-door-gap-moan-argentina-l@12+19 g-9 p0.8 h120"], b=["hzandbits-howl-tonal-mumble@4+19"], c=["olivier-atmosphere-2-loop@30+19"])
SPOT = dict(sound_class="Ambience", group="Spots", space="Boss")
sound("SpotCrow", -29, when="Now and then, far away", feel="A crow in the dark", **SPOT, a=["gamemaster-bird-crow-call-caw-squawk-close-01#1", "gamemaster-bird-crow-call-caw-squawk-close-01#2 p0.94"])
sound("SpotWolf", -29, when="Now and then, far away", feel="Wolves howl beyond the walls", **SPOT, a=["wolves@1+5 i0.5 f1.5", "wolves@12+5 i0.5 f1.5"])
sound("SpotBell", -29, when="Now and then, far away", feel="The death bell of a chapel", **SPOT, a=["bell@2.49+3.6 f1.5", "bell@10.69+3.4 f1.5"])
sound("SpotChain", -29, when="Now and then, far away", feel="Chains move in the wind", **SPOT, a=["inspectorj-metal-movement-distant-moderate-02", "articulate-metal-chain-old-barn-manipulation-c@0.4+1.1"])
sound("SpotCreak", -29, when="Now and then, far away", feel="An old iron door", **SPOT, a=["rz-fast-metal-creak-02@0+2.4 p0.85 f0.6", "rz-slow-creak-03@2+2.6 i0.1 f0.6"])
sound("SpotWhisper", -29, when="Now and then, far away", feel="Words nobody can understand", **SPOT, a=["articulate-male-whisper-breathe-language-short", "344-hide-creepy-air-spirit-ethereal-wet@0.9+2.4 f0.6"])

# The Blackwood: a burnt refugee camp on a forest road at night, red thickets and a grove of thorns

sound("MusicBlackwood", -16, "Music", None, "Walking and fighting ordinary enemies in the Blackwood, a burnt camp in a dark forest, looping",
      "Dark, sparse and uneasy, a forest that watches. Not the orchestra of the courtyard", loop=40.0, **MUSIC,
      a=["macleod-unlight@8+43"], b=["macleod-night-vigil@78+43"], c=["macleod-darkling@18+43"])
sound("AmbBlackwood", -27, "Loops", None, "The background of the open wood at night, looping", "Calm: soft wind in needles, crickets, an owl far off, a trunk that creaks, water nearby",
      loop=32.0, **AMBIENCE, a=["bw-wind-birches@12+35 h90 l9000 | srangers-crickets@4+35 h1500 g-10 | river-calm@2+35 h200 l2500 g-14 | bw-owls-forest@7.25+2.4 h250 l3500 i0.1 f0.6 d8 g-5 | bw-owls-forest@19.8+2.4 h250 l3000 i0.1 f0.6 d24 g-8 | bw-tree-creak-close@4.15+2.3 h90 l3000 i0.1 f0.5 d16 g-10"])
sound("CampfireLoop", -26, "Loops", "Near", "A campfire burns, looping", "Wood that crackles and settles", loop=7.0, sound_class="Ambience",
      a=["bw-woodstove@2+9 | pole-low-intensity-with-crackling-mkh-8060@45+9 g-5"])
sound("SpotForestOwl", -29, when="Now and then, far away", feel="A tawny owl", **SPOT,
      a=["bw-owls-forest@7.25+2.4 h250 l5000 i0.1 f0.6", "bw-owls-forest@19.8+2.4 h250 l5000 i0.1 f0.6"])
sound("SpotTreeCreak", -29, when="Now and then, far away", feel="A tree groans in the wind", **SPOT,
      a=["bw-tree-creak-close@4.15+2.3 h90 l4500 f0.4", "bw-tree-creak-close@17.35+2.2 h90 l4500 f0.4"])
sound("SpotFarScream", -30, when="Now and then, far away", feel="Someone screams deep in the forest, or something", **SPOT,
      a=["bw-fox-scream@9.7+0.9 p0.82 l3200 f0.2 | bw-fox-scream@9.7+0.9 p0.82 l1500 g-11 d0.32 f0.4", "bw-fox-scream@32.2+0.95 p0.76 l3200 f0.2 | bw-fox-scream@32.2+0.95 p0.76 l1500 g-11 d0.36 f0.4"])
sound("SpotLeafGust", -30, when="Now and then, far away", feel="A gust goes through the red leaves", **SPOT,
      a=["bw-wind-birches@103+2.8 h150 i0.9 f1.2", "bw-wind-birches@96+2.8 h150 i0.9 f1.2"])
sound("StepEarth", -28, "Steps", "Near", "The mage walks over forest earth, twice a second", "Soft boots on earth and dry needles",
      a=["bw-step-needles-14@0.03+0.4 f0.12 | levan-fs-concrete-crouch-n-02 l600 g-6 f0.15", "bw-step-needles-113 f0.12 | levan-fs-concrete-crouch-n-05 l600 g-6 f0.15",
         "bw-step-needles-186 f0.1 | levan-fs-concrete-crouch-n-02 p0.92 l600 g-6 f0.15", "bw-steps-leaves@5.75+0.42 l7000 f0.12 | levan-fs-concrete-crouch-n-05 p1.08 l600 g-6 f0.15",
         "bw-steps-leaves@7.62+0.4 l7000 f0.12 | levan-fs-concrete-crouch-n-02 p1.08 l600 g-6 f0.15"])
sound("BarrierClose", -17, "Hazards", "Far", "Thorns shoot out of the ground and close a way", "Wood bursts upwards, earth flies", every=0.3,
      a=["eneas-compact-wood-branches-eneas-mentzel-14@0.12+1.0 f0.3 | bluezone-0254-crushing-branches-001-001 g-2 | alexander-soil-dirt-debris-heavy-13@0.04+0.7 g-4",
         "bw-branch-texture@0+0.9 f0.2 | rock-wood-break-small#1 g-3 f0.5 | alexander-soil-dirt-debris-heavy-13@0.04+0.7 p0.9 g-4"])
sound("BarrierOpen", -20, "Hazards", "Far", "The thorns draw back into the ground", "Dry wood slides and creaks away", every=0.3,
      a=["eneas-compact-wood-branches-eneas-mentzel-14@0.12+1.1 p0.75 i0.15 f0.5 | bw-wood-creaking@0+1.4 g-6 p0.7 f0.5", "bw-branch-texture@0+1.6 p0.7 i0.2 f0.6 | bluezone-0254-creaking-tree-005@0.13+1.4 g-5 f0.5"])

# Rot Slime

sound("SlimeVoice", -28, "Voices", "Near", "A slime is near, now and then", "Something wet breathes and bubbles", every=1.5,
      a=["gamemaster-voice-male-b-death-low-09@0.3+1.4 p0.8 l1800 i0.1 f0.4 | articulate-wriggle-tortured-squishy-slime@0.19+1.4 p0.85 g-2 f0.3",
         "coll-voices-11@3.0+1.6 p0.75 l1800 i0.1 f0.4 | articulate-wriggle-tortured-squishy-slime@5.14+1.2 p0.85 g-2 f0.25",
         "thelibrary-groany-monster-pain-118-96-k@6+1.6 p0.8 l2000 i0.1 f0.4 | under-bubbles g-7 | articulate-wriggle-tortured-squishy-slime@2.36+0.9 p0.75 g-2 f0.2"])
sound("SlimeStep", -30, "EnemySteps", "Near", "A slime drags itself on", "Small wet slaps", every=0.12,
      a=["game-guts-flowed-on-wood-surface-light@0.47+0.22 l6000 f0.08", "game-guts-flowed-on-wood-surface-light@0.01+0.2 l6000 f0.08", "mattia-impact-slime-various-16 p1.2 l4500 f0.1"])
sound("SlimeWindup", -22, "Warnings", "Far", "A slime swells before it strikes", "Wet tension that grows", every=0.15,
      a=["gamemaster-voice-male-b-death-low-09@1.4+0.7 p0.85 l2200 i0.2 f0.1 | articulate-wriggle-tortured-squishy-slime@0.19+0.7 p0.8 g-2 i0.3 f0.06",
         "coll-voices-11@9.6+0.6 p0.8 l2200 i0.1 f0.1 | articulate-wriggle-tortured-squishy-slime@5.14+0.6 p0.8 i0.3 f0.06"])
sound("SlimeAttack", -19, "Hazards", "Near", "A slime throws itself at the mage", "A heavy wet slap",
      a=["mattia-impact-slime-various-05 p0.85 | mattia-meat-blood-medium-movement-various-09@0.45+0.5 g-4 | gamemaster-voice-male-b-battle-shout-short-09 p0.72 l2000 g-6",
         "mattia-impact-slime-various-22@0+0.5 p0.85 g3 f0.2 | mattia-meat-blood-medium-movement-various-09@0.25+0.3 g-1 | gamemaster-voice-male-b-battle-shout-short-09 p0.62 l1800 g-6"])
sound("SlimeHurt", -21, "Voices", "Near", "A slime is hit", "A short squelch", every=0.5,
      a=["mattia-liquid-splat-impact-slime-various-09 p1.15 f0.1 | bottle-grunt-pain-male-10-library-004 p0.75 l2500 g-4",
         "articulate-wriggle-tortured-squishy-slime@1.49+0.25 p1.15 | 344-grunts-16 p0.7 l2500 g-3",
         "mattia-impact-slime-various-63@0.09+0.35 p1.25 f0.1 | soundbits-male-shout-pain-132@0+0.4 p0.7 l2200 g-5 f0.15"])
sound("SlimeDeath", -17, "Deaths", "Far", "A slime bursts", "It falls apart into a puddle", every=0.08,
      a=["mattia-meat-blood-long-movement-various-19@0.1+1.4 p0.85 f0.5 | mattia-impact-slime-various-16 p0.7 | soundbits-splatter-splat-153#1 g-3 | gamemaster-voice-male-b-death-low-09@0.3+1.8 p0.75 l2000 g-4 f0.8",
         "rdgsfx007-humanoid-guts-04@0+1.1 p0.8 f0.4 | mattia-impact-slime-various-05 p0.7 | gamemaster-voice-male-b-death-low-09@1.0+1.8 p0.68 l1800 g-4 f0.8"])

# Thorn Wolf

sound("ThornWolfVoice", -28, "Voices", "Near", "A thorn wolf is near, now and then", "A low growl, dry thorns rustle on its back", every=1.5,
      a=["bw-dog-growl@7.35+0.75 p0.78 f0.15 | bw-branch-texture@0+0.6 g-13 f0.2", "bw-mutt-growl#1 p0.75 f0.15 | bw-branch-texture@1.04+0.6 g-13 f0.2"])
sound("ThornWolfStep", -30, "EnemySteps", "Near", "A thorn wolf runs over dry leaves", "Quick light paws", every=0.1,
      a=["bw-steps-leaves@8.23+0.38 p1.1 f0.1", "bw-steps-leaves@10.17+0.4 p1.15 f0.1", "bw-step-needles-186 p0.9 | levan-fs-concrete-crouch-n-05 p0.8 l500 g-5 f0.1"])
sound("ThornWolfWindup", -21, "Warnings", "Far", "A thorn wolf crouches before it charges", "A snarl that rises", every=0.15,
      a=["bw-dog-snarl@3.87+0.75 p0.82 i0.05 f0.12", "bw-dog-snarl@5.03+0.75 p0.82 i0.05 f0.12"])
sound("ThornWolfAttack", -18, "Hazards", "Near", "A thorn wolf leaps", "A savage bark, a body through the air",
      a=["bw-dog-fight@1.8+0.72 p0.85 f0.2 | soundbits-cloth-leather-fight-174 g-7", "bw-dog-fight@10.35+0.7 p0.85 f0.15 | bw-leaf-impact g-7 f0.2"])
sound("ThornWolfHurt", -20, "Voices", "Near", "A thorn wolf is hit", "A sharp yelp, deeper than a dog", every=0.45,
      a=["bw-dog-whimper-a#1 p0.82", "bw-dog-whimper-a@1.46+0.28 p0.82", "bw-dog-whimper-b@1.12+0.42 p0.85"])
sound("ThornWolfDeath", -17, "Deaths", "Far", "A thorn wolf dies and falls", "A last whine, then the body", every=0.08,
      a=["bw-dog-whimper-b@3.17+1.05 p0.78 f0.3 | red-feet-mid-mono-med-impact-02 g-4 d0.55",
         "bw-dog-whimper-b@1.1+0.5 p0.68 f0.2 | bw-dog-growl@8.3+0.5 p0.65 g-3 d0.35 | red-feet-mid-mono-med-impact-02 g-4 d0.65"])

# Spore Shroom

sound("SporeShroomVoice", -29, "Voices", "Near", "A spore shroom is near, now and then", "A wheeze through soft gills", every=1.5,
      a=["mask-breath@0+2.0 p0.85 f0.3 | rdgsfx002-hisses-16@0.55+1.0 p0.7 i0.15 g-8 f0.3",
         "mask-breath@0.8+2.0 p0.72 f0.3 | airborne-exhale-ghost-evil-hostile-snarl-1@0.3+1.2 p1.35 i0.1 g-7 f0.3",
         "coll-voices-11@0+1.6 p0.9 l1600 f0.4 | mask-breath@0.4+1.4 g-3 f0.3"])
sound("SporeShroomStep", -31, "EnemySteps", "Near", "A spore shroom waddles", "Soft fleshy thuds", every=0.12,
      a=["levan-fs-concrete-crouch-n-02 p0.7 l900 | game-guts-flowed-on-wood-surface-light@0.47+0.22 g-7 f0.08", "levan-fs-concrete-crouch-n-05 p0.7 l900 | game-guts-flowed-on-wood-surface-light@0.01+0.2 g-7 f0.08",
         "levan-fs-concrete-crouch-n-02 p0.62 l900 | mattia-impact-slime-various-16 g-9 f0.1"])
sound("SporeShroomWindup", -23, "Warnings", "Far", "A spore shroom fills itself before it shoots", "Air sucked in", every=0.15,
      a=["mask-breath@0.2+0.7 p1.1 rev i0.2 f0.05 | airborne-exhale-ghost-evil-hostile-snarl-1@0.24+0.6 rev p1.15 i0.2 g-4 f0.05",
         "mask-breath@1.2+0.7 p1.0 rev i0.2 f0.05 | rdgsfx002-creature-hiss-4@0.33+0.6 rev p0.75 i0.2 g-4 f0.05"])
sound("SporeShroomShot", -20, "Hazards", "Far", "A spore shroom spits its spores", "A wet puff", every=0.08,
      a=["rdgsfx002-creature-hiss-4@0.33+0.5 p1.15 f0.3 | mattia-impact-slime-various-63@0.09+0.35 g-2 f0.15", "rdgsfx002-hisses-11@0.2+0.5 p1.1 f0.3 | mattia-impact-slime-various-05 p1.2 g-3"])
sound("SporeShroomHurt", -21, "Voices", "Near", "A spore shroom is hit", "A squeal of air", every=0.5,
      a=["soundbits-male-shout-pain-132@0+0.4 p0.8 l2000 f0.15 | mattia-liquid-splat-impact-slime-various-09 g-5",
         "bottle-grunt-pain-male-10-library-004 p0.82 l2200 | airborne-exhale-ghost-evil-hostile-snarl-1@0.24+0.35 p1.6 i0.02 g-6 f0.15",
         "articulate-man-pain-hurt-grunt-big-03 p0.8 l2200 | mattia-impact-slime-various-16 g-5"])
sound("SporeShroomDeath", -17, "Deaths", "Far", "A spore shroom collapses", "All the air goes out of it, then pulp", every=0.08,
      a=["airborne-exhale-ghost-evil-hostile-snarl-1@0.3+1.3 p0.95 s0.6 g-5 f0.5 | sound-smash-juicy-smash-07#1 g-4 f0.3 | gamemaster-voice-male-b-death-low-09@0+1.8 p0.95 l1800 f0.8",
         "rdgsfx002-hisses-16@0.55+1.2 p0.85 s0.6 g-5 f0.5 | rdgsfx007-humanoid-guts-04@1.0+0.8 g-3 f0.3 | gamemaster-voice-male-b-death-low-09@1.5+1.8 p0.9 l1600 f0.8"])

# The Hollow Grandfather, a walking dead oak full of hanged men

sound("BossRoar_HollowGrandfather", -11.5, "Important", "Boss", "The boss appears, and at each third of his health", "A deep hollow roar out of a dead trunk, wood groans with it",
      a=["thelibrary-growl-monster-roar-26-96-k p0.55 l2500 f0.8 | bw-wood-rumble@0.39+2.5 p0.7 g-4 f0.6 | bw-wood-creaking@0+2.3 p0.55 g-10 f0.5",
         "varazuvi-dragon-roaring-4@0.28+2.6 p0.55 l2200 f0.9 | bluezone-0254-creaking-tree-005@0.13+2.7 p0.6 g-6 f0.6 | bw-wood-rumble@0.39+2.5 p0.6 g-6 f0.6"])
sound("BossWindup_HollowGrandfather", -17, "Warnings", "Far", "The oak raises a limb", "Wood bends, the ropes pull tight", every=0.9,
      a=["bluezone-0254-creaking-tree-005@0.13+1.2 p0.7 f0.3 | bw-rope-hang@4.4+1.0 p0.75 g-5 f0.2", "bw-wood-creaking@0+1.2 p0.7 f0.2 | bw-rope-hang@6.15+0.8 p0.7 g-5 | articulate-grumble-02 p0.65 g-6"])
sound("BossStep_HollowGrandfather", -21, "EnemySteps", "Far", "The oak walks on its roots", "Heavy wood on earth, the hanged swing",
      a=["bw-wood-footstep@0+0.9 p0.85 f0.4 | bw-rope-hang@2.34+0.5 p0.8 g-11", "bw-wood-footstep@0+0.9 p0.75 f0.4 | rock-wood-break-small#4 g-9 f0.5",
         "bw-wood-attack@0+0.8 p0.8 f0.4 | bw-wood-creaking@0+0.6 p0.7 g-10 f0.2"])
sound("BossHurt_HollowGrandfather", -17, "Voices", "Far", "The oak takes a heavy hit", "A hollow groan, the trunk splits", every=3.5,
      a=["thelibrary-groany-monster-pain-118-96-k@0+1.0 p0.55 f0.3 | bw-wood-creaking@0+0.9 p0.7 g-7 f0.3", "articulate-grumble-02 p0.6 | bluezone-0254-creaking-tree-005@0.13+1.0 p0.9 g-4 f0.3"])
sound("ArmorHit_HollowGrandfather", -19, "Hits", "Near", "An attack hits the oak, often", "A blow into old wood", every=0.05,
      a=["the-hit-11 p0.55 | rock-wood-break-small#3 g-7 f0.3", "the-stick-hit-07-defend#1 p0.55 | soundopoli-knife-sword-drop-wood-001#1 p0.8 g-4 f0.2",
         "the-stick-hit-13-wild p0.5 | inmotionau-woodbrk-snap-09-in-motion-audio#1 g-6 f0.2"])
sound("Telegraph_HollowGrandfather", -22, "Warnings", "Far", "The ground stirs before roots burst out", "A rumble under the earth", every=0.12,
      a=["bw-wood-rumble@0.39+0.9 p0.75 i0.3 f0.2", "alexander-rock-tumble-down-debris-long-06@0+0.9 p0.6 l1800 i0.35 f0.25 | bw-wood-creaking@0+0.8 p0.5 g-8 i0.3 f0.2"])
sound("HazardStrike_HollowGrandfather", -15.5, "Hazards", "Far", "Roots break out of the ground", "Earth bursts, wood cracks", every=0.06,
      a=["bw-stones-debris@0.13+0.8 f0.3 | bluezone-0254-crushing-branches-001-001 g-1 | bw-wood-attack@0+0.8 g-4 f0.4",
         "bw-stones-debris@2.95+0.8 f0.3 | rock-wood-break-small#1 g-2 f0.5",
         "bw-stones-debris@5.28+0.9 f0.3 | bw-log-debris@0.23+0.9 g-1 f0.3 | alexander-soil-dirt-debris-heavy-13@0.04+0.7 g-3"])
sound("BossSlam_HollowGrandfather", -11.5, "Explosions", "Boss", "The oak smashes the ground and a shockwave runs out", "Tons of wood come down, roots tear up", every=0.12,
      a=["bw-stones-debris@10.69+2.0 f0.8 | bw-wood-attack@0+1.2 p0.7 g-2 | baxter-10-hit-deep-thud@0+1.5 g-3 f0.8",
         "articulate-ground-impact-large-falling-rocks-v@0.05+2.2 p0.8 f0.9 | bw-log-debris@0.23+1.2 p0.8 g-3 | rock-wood-break-small@16.17+1.6 g-3 f0.8"])
sound("BossVolley_HollowGrandfather", -17, "Hazards", "Far", "The oak flings thorns and splinters", "A limb whips, wood snaps off", every=0.1,
      a=["soundholde-slow-long-swings-stereo-ortf-8040#5 p0.8 | bluezone-0254-crushing-branches-001-001 g-2",
         "soundholde-slow-long-swings-stereo-ortf-8040#8 p0.8 | inmotionau-woodbrk-snap-09-in-motion-audio#1 g-2 | bw-leaf-impact g-7 f0.2"])
sound("BossCharge_HollowGrandfather", -14, "Explosions", "Boss", "The oak comes at the player in a rush", "Roots pound the earth", every=0.6,
      a=["bw-wood-rumble@0.39+1.6 p0.9 f0.4 | bw-wood-footstep@0+0.7 p0.7 g-2 f0.3 | bw-wood-footstep@0+0.7 p0.75 g-2 d0.35 f0.3 | bw-wood-footstep@0+0.7 p0.65 g-2 d0.7 f0.3"])
sound("BossTaunt_HollowGrandfather", -15, "Important", None, "The oak stands over the dead player", "A long low groan, ropes creak", every=1.0,
      a=["thelibrary-groany-monster-pain-118-96-k@6+2.4 p0.5 i0.1 f0.6 | bw-rope-hang@4.4+2.0 p0.7 g-7 f0.4 | bluezone-0254-creaking-tree-005@0.13+2.4 p0.55 g-5 f0.6"])
sound("BossDeath_HollowGrandfather", -11.5, "Important", "Boss", "The boss dies and falls like a giant tree", "A groan, the trunk cracks, it comes down and the earth shakes", every=1.0,
      a=["bw-tree-crack-fall@0+4.5 f0.8 | thelibrary-groany-monster-pain-118-96-k@0+2.2 p0.5 g-5 f0.8 | baxter-10-hit-deep-thud@0+1.5 g-3 d2.25 f0.8 | bw-stones-debris@10.69+2.0 p0.8 g-4 d2.3 f1.0"])
sound("BossLoop_HollowGrandfather", -27, "Loops", "Far", "The hanged men swing in the oak, looping", "Ropes creak slowly under weight", loop=6.0,
      a=["bw-rope-hang@9+8.5 p0.75 | bluezone-0254-creaking-tree-005@0.13+2.7 p0.6 g-9 d2.5 f0.8"])

# The Broodmother: a wet mother of spiders with a woman's voice

sound("BossRoar_Broodmother", -11.5, "Important", "Boss", "The boss appears, and at each third of her health", "A woman's shriek out of something huge and wet",
      a=["emma-scream@0.1+2.6 p0.72 f0.7 | banshee p0.7 g-5 | organic-giant@0+2.4 g-5 f0.6 | mic-skitter#1 p0.55 g-12 d0.3",
         "alien-scream@0.2+2.4 p0.72 f0.7 | fem-shriek@0.5+2.4 p0.66 g-3 f0.7 | organic-giant@0+2.4 p0.85 g-6 f0.6"])
sound("BossWindup_Broodmother", -17, "Warnings", "Far", "The spider mother rears up", "A breath drawn in, wet joints click", every=0.9,
      a=["fem-agony rev p0.75 i0.2 f0.05 | mic-skitter#1 p0.5 g-6 | mattia-meat-blood-medium-movement-various-09@0.4+0.9 p0.8 g-4 f0.2",
         "emma-choke@2.3+0.66 p0.55 i0.15 | crab-crack p0.7 g-5 | mic-skitter#2 p0.55 g-6 d0.35"])
sound("BossStep_Broodmother", -21, "EnemySteps", "Far", "The spider mother walks on many legs", "A run of sharp feet and a wet belly",
      a=["bw-step-needles-113 p0.7 | crab-crack p0.65 g-6 d0.07 | bw-step-needles-186 p0.65 d0.14 | mattia-impact-slime-various-16 p0.7 g-7 d0.1",
         "bw-step-needles-186 p0.7 | bw-step-needles-14@0.03+0.35 p0.65 d0.08 | crab-crack p0.75 g-7 d0.15 | bw-step-needles-113 p0.6 d0.21",
         "crab-attack p0.7 g-2 | bw-step-needles-14@0.03+0.35 p0.75 g-3 d0.03 | bw-step-needles-113 p0.65 g-5 d0.12 | mattia-impact-slime-various-05 p0.65 g-9 d0.18"])
sound("BossHurt_Broodmother", -17, "Voices", "Far", "The spider mother takes a heavy hit", "A woman's cry, too deep, and something bursts", every=3.5,
      a=["emma-pain p0.68 f0.1 | mattia-impact-slime-various-05 p0.7 g-6", "fem-agony p0.72 f0.15 | crab-attack p0.7 g-7"])
sound("ArmorHit_Broodmother", -19, "Hits", "Near", "An attack hits the spider mother, often", "Shell that cracks over something soft", every=0.05,
      a=["crab-crack p0.85 | mattia-impact-slime-various-22@0+0.45 g-5 f0.2", "egg-break@0+0.45 p0.7 f0.15 | mattia-liquid-splat-impact-slime-various-09 g-3",
         "crab-attack p1.1 | soundbits-splatter-splat-153#1 g-5"])
sound("Telegraph_Broodmother", -22, "Warnings", "Far", "A warning before webs or legs come down", "Legs scratch and something swells", every=0.12,
      a=["mic-scratch@0.4+0.9 p0.6 i0.3 f0.2 | articulate-wriggle-tortured-squishy-slime@0.19+0.9 p0.6 g-3 i0.3 f0.2",
         "mic-scratch@6.1+0.9 p0.6 i0.3 f0.2 | articulate-wriggle-tortured-squishy-slime@5.14+0.9 p0.6 g-3 i0.3 f0.2"])
sound("HazardStrike_Broodmother", -15.5, "Hazards", "Far", "Webs or legs strike the ground", "A wet stab into earth", every=0.06,
      a=["crab-attack p0.6 | mattia-impact-slime-various-63@0.09+0.7 p0.7 g-2 f0.2 | alexander-soil-dirt-debris-heavy-13@0.04+0.7 g-6 f0.2",
         "crab-crack p0.6 | mattia-impact-slime-various-22@0+0.7 p0.7 g-2 f0.2 | mechanical-hit-debris-rbd-02@0+0.6 g-8 f0.2",
         "egg-break@0+0.7 p0.6 f0.2 | mattia-impact-slime-various-05 p0.7 g-2 | alexander-soil-dirt-debris-heavy-13@0.4+0.7 g-6 f0.2"])
sound("BossSlam_Broodmother", -11.5, "Explosions", "Boss", "The spider mother lands and a shockwave runs out", "A huge soft body hits the mud", every=0.12,
      a=["bodyfall p0.6 | sound-smash-juicy-smash-07#1 p0.7 g-2 | baxter-10-hit-deep-thud@0+1.5 g-3 f0.8 | alexander-soil-dirt-debris-heavy-13@0+1.4 g-5 f0.6",
         "bodyfall p0.5 | mattia-impact-slime-various-05 p0.55 g-2 | baxter-03-hit-big-drum@0+1.5 g-3 f0.8 | alexander-soil-dirt-debris-heavy-13@0+1.4 p0.85 g-5 f0.6"])
sound("BossVolley_Broodmother", -17, "Hazards", "Far", "The spider mother spits", "A wet retching shot", every=0.1,
      a=["david-spells-cast-short-whistling-04@0+0.5 p0.7 f0.2 | mattia-liquid-splat-impact-slime-various-09 p0.75 g-2 | mic-plop#1 p0.8 g-5",
         "david-spells-cast-short-whistling-04@0+0.5 p0.82 f0.2 | soundbits-splatter-splat-153#1 p0.7 g-2 | emma-choke@1.5+0.45 p0.6 g-6"])
sound("BossCharge_Broodmother", -14, "Explosions", "Boss", "The spider mother leaps or rushes", "Eight legs drum and she screams", every=0.6,
      a=["fem-shriek@0.5+1.4 p0.75 f0.4 | bw-step-needles-113 p0.7 | bw-step-needles-186 p0.65 d0.12 | bw-step-needles-113 p0.8 d0.23 | bw-step-needles-186 p0.75 d0.34 | bw-step-needles-113 p0.65 d0.47 | mic-skitter#1 p0.55 g-7 d0.5"])
sound("BossTaunt_Broodmother", -15, "Important", None, "The spider mother stands over the dead player", "A low woman's laugh, legs scratching", every=1.0,
      a=["emma-laugh p0.68 | mic-scratch@0+1.0 p0.6 g-10 | articulate-wriggle-tortured-squishy-slime@2.36+0.8 p0.6 g-8 d0.3"])
sound("BossDeath_Broodmother", -11.5, "Important", "Boss", "The spider mother dies and bursts", "A long scream, then everything inside her comes out", every=1.0,
      a=["fem-shriek@0.5+2.8 p0.7 f0.6 | emma-scream@0.1+2.4 p0.52 g-4 d1.1 f1 | organic-giant@0+2.2 g-6 f0.6 | rdgsfx007-humanoid-guts-04@0+1.4 p0.65 d2.4 f0.6 | sound-smash-juicy-smash-07#1 p0.6 d2.5 | baxter-10-hit-deep-thud@0+1.4 g-3 d2.5 f0.8"])
sound("BossLoop_Broodmother", -27, "Loops", "Far", "The sacs on her back move, looping", "Wet stirring and small feet", loop=5.0,
      a=["articulate-wriggle-tortured-squishy-slime@10+7.5 p0.65 | alexander-growl-energy-entity-drone-quad-lr@20+7.5 p0.7 g-5 | mic-scratch@8+7.5 p0.7 g-9"])

# The Gatekeeper: a huge executioner in iron and chains, with an axe, who breathes under a hood

sound("BossRoar_Gatekeeper", -11.5, "Important", "Boss", "The boss wakes, and at each third of his health", "A deep muffled roar under a hood, chains strain",
      a=["gamemaster-growl-long-05@0+2.8 p0.6 l2000 f0.8 | axe-chains#1 p0.6 g-6 | mask-breath@0+2 p0.62 g-7 | chain-scrape@15.5+2.4 p0.65 g-7 f0.5",
         "lukas-6-black-boss-scream-04 p0.52 l2200 f0.6 | yeti-breathe@0+2.8 p1.5 h40 g-4 f0.5 | axe-chains#5 p0.65 g-7 | chain-scrape@19.1+2.4 p0.7 g-7 f0.5"])
sound("BossWindup_Gatekeeper", -17, "Warnings", "Far", "The executioner lifts his axe", "Breath under the hood, iron scrapes", every=0.9,
      a=["mask-breath@0+1.1 p0.72 i0.04 f0.1 | steel-drag@2.4+1.1 p0.9 g-5 f0.2 | soundopoli-chain-movement-on-variety-001#1 g-8",
         "mask-breath@1.6+1.1 p0.66 f0.1 | rock-sword-unsheathe#3 p0.6 g-4 f0.4 | soundopoli-chain-movement-on-variety-001#3 g-7"])
sound("BossStep_Gatekeeper", -21, "EnemySteps", "Far", "The executioner walks", "Iron boots, stone gives, chains swing",
      a=["soundrange-boulder-impact-on-stones-14 p0.58 f0.3 | axe-drop#1 p0.65 g-7 | soundopoli-chain-movement-on-variety-001#2 g-11 d0.06",
         "baxter-10-hit-deep-thud@0+0.7 p1.1 f0.3 | axe-drop#5 p0.6 g-6 | soundopoli-chain-movement-on-variety-001#4 g-11 d0.08",
         "soundrange-boulder-impact-on-stones-14 p0.66 f0.3 | axe-drop#6 p0.6 g-7 | soundopoli-chain-movement-on-variety-001#6 g-11 d0.05"])
sound("BossHurt_Gatekeeper", -17, "Voices", "Far", "The executioner takes a heavy hit", "A grunt in a closed hood", every=3.5,
      a=["soundbits-male-grunt-shout-317 p0.55 l2600 | chain-hit#1 p0.7 g-9", "gamemaster-hurt-pain-01 p0.6 l2400 | axe-chains#2 p0.8 g-11 f0.3"])
sound("ArmorHit_Gatekeeper", -19, "Hits", "Near", "An attack hits the executioner, often", "Heavy iron plate and a loose chain", every=0.05,
      a=["axe-chains#1 p0.78 f0.3", "shield-block#2 p0.75 f0.2 | chain-hit#1 p0.8 g-7 f0.3", "axe-chains#4 p0.66 f0.3"])
sound("Telegraph_Gatekeeper", -22, "Warnings", "Far", "A warning before hooks or a gallows fall", "Chains rise and rattle", every=0.12,
      a=["soundopoli-chain-movement-on-variety-001#5 p0.75 i0.2 f0.15 | chain-scrape@1.7+0.9 p0.65 g-4 i0.3 f0.15",
         "soundopoli-chain-movement-on-variety-001#1 p0.8 i0.2 f0.15 | chain-scrape@7.1+0.9 p0.65 g-4 i0.3 f0.15"])
sound("HazardStrike_Gatekeeper", -15.5, "Hazards", "Far", "Hooks or a gallows hit the ground", "Timber and iron slam down", every=0.06,
      a=["axe-chains#3 p0.72 f0.3 | rock-wood-break-small#1 g-3 f0.4 | soundrange-boulder-impact-on-stones-14 g-4",
         "axe-chains#6 p0.68 f0.3 | rock-wood-break-small#2 g-3 f0.4 | mechanical-drop-on-debris-rbd-03#1 g-5",
         "axe-chains#2 p0.62 f0.3 | mechanical-chain-metal-drop-on-floor-vs-02 p0.7 g-3 | soundrange-boulder-impact-on-stones-14 p0.8 g-4"])
sound("BossSlam_Gatekeeper", -11.5, "Explosions", "Boss", "The axe comes down and a shockwave runs out", "Iron splits the stones", every=0.12,
      a=["axe-chains#5 p0.55 | mechanical-smash-on-debris-rbd-04#1 p0.8 g-2 | bluezone-0212-impact-007@0+1.9 g-1 f0.9",
         "axe-chains#1 p0.5 | mechanical-drop-on-debris-rbd-03#1 p0.75 g-2 | baxter-03-hit-big-drum@0+1.8 g-2 f0.9"])
sound("BossVolley_Gatekeeper", -17, "Hazards", "Far", "The executioner throws hooks", "A chain runs out through the air", every=0.1,
      a=["soundholde-slow-long-swings-stereo-ortf-8040#10 p0.72 | chain-scrape@5.3+0.9 p0.8 g-2 f0.3 | chain-hit#1 g-9",
         "soundholde-slow-long-swings-stereo-ortf-8040#12 p0.7 | chain-scrape@14.3+0.9 p0.75 g-2 f0.3 | chain-hit#1 p0.85 g-9"])
sound("BossCharge_Gatekeeper", -14, "Explosions", "Boss", "The executioner rushes the player", "Iron at a run, chains whipping", every=0.6,
      a=["studio-23-footsteps-metal-boots-loop-jogging@0+1.6 p0.55 f0.4 | mask-breath@0+1.6 p0.75 g-5 | chain-scrape@19.1+1.6 p0.8 g-7 f0.4"])
sound("BossTaunt_Gatekeeper", -15, "Important", None, "The executioner stands over the dead player", "Slow breath in the hood, a low laugh", every=1.0,
      a=["gamemaster-taunt-03 p0.55 l2200 f0.6 | mask-breath@0+2.4 p0.6 g-5 f0.4 | soundopoli-chain-movement-on-variety-001#2 g-9 d0.8"])
sound("BossDeath_Gatekeeper", -11.5, "Important", "Boss", "The executioner dies and falls in his chains", "A last breath, then the axe and all the iron", every=1.0,
      a=["gamemaster-death-01 p0.55 l2800 f0.7 | mask-breath@1+2 p0.6 g-5 | bodyfall p0.55 d2.3 | axe-chains#1 p0.5 d2.35 | axe-drop#1 p0.5 g-3 d2.75 | chain-scrape@25.2+1.4 p0.7 g-5 d2.9 f0.6 | baxter-03-hit-big-drum@0+1.6 g-4 d2.35 f0.8"])
sound("BossLoop_Gatekeeper", -27, "Loops", "Far", "His chains and his breath, looping", "Iron swings slowly, a hooded man breathes", loop=5.0,
      a=["chain-scrape@19.1+6 p0.55 | mask-breath@0+3 p0.6 g-5 d1.5"])

# The Drowned

sound("DrownedVoice", -28, "Voices", "Near", "A drowned one is near, now and then", "A groan through a throat full of water", every=1.5,
      a=["grunt-gasp@7+0.6 p0.66 l1500 f0.1 | under-bubbles#3 p0.9 g-3 f0.3", "grunt-gasp@12.1+0.46 p0.6 l1400 | under-bubbles#1 g-2 d0.15 | mic-plop#1 p0.8 g-7"])
sound("DrownedStep", -30, "EnemySteps", "Near", "A drowned one wades", "Heavy wet feet", every=0.12,
      a=["puddle-steps#1 p0.75 f0.2", "puddle-steps#5 p0.72 f0.15", "puddle-steps#14 p0.75 f0.15"])
sound("DrownedWindup", -22, "Warnings", "Far", "A drowned one raises its arms", "Water runs, a gurgle rises", every=0.15,
      a=["under-bubbles#3 p0.75 i0.25 f0.1 | grunt-gasp@10.3+0.6 p0.6 l1600 i0.15 g-3", "under-bubbles#1 p0.65 i0.25 | grunt-gasp@18+0.9 p0.65 l1500 i0.15 g-3 f0.1"])
sound("DrownedAttack", -19, "Hazards", "Near", "A drowned one strikes", "A wet heavy arm",
      a=["soundholde-slow-long-swings-stereo-ortf-8040#4 p0.75 | puddle-steps#10 p0.7 g-3 | mattia-impact-slime-various-05 p0.75 g-4 d0.15",
         "soundholde-slow-long-swings-stereo-ortf-8040#7 p0.75 | puddle-steps#1 p0.85 g1 | mattia-impact-slime-various-16 p0.75 g-7 d0.08"])
sound("DrownedHurt", -21, "Voices", "Near", "A drowned one is hit", "Water bursts out of it", every=0.5,
      a=["under-bubbles#1 p1.1 f0.1 | mattia-liquid-splat-impact-slime-various-09 g-4", "grunt-gasp@5.5+0.34 p0.7 l2200 | under-bubbles#2 g-2",
         "mic-plop#1 p0.9 f0.1 | grunt-gasp@2.3+0.27 p0.7 l2200 g-3"])
sound("DrownedDeath", -17, "Deaths", "Far", "A drowned one falls back into the water", "A last gurgle, then a splash", every=0.08,
      a=["grunt-gasp@18+1.16 p0.6 l1800 f0.3 | under-bubbles#3 p0.75 g-3 d0.2 | puddle-steps#1 p0.5 d0.9",
         "under-bubbles#3 p0.6 f0.3 | grunt-gasp@10.3+0.59 p0.55 l1800 g-2 | bodyfall p0.8 g-3 d0.8 | puddle-steps#10 p0.55 d0.85"])

# Broodlings and their eggs

sound("BroodlingVoice", -29, "Voices", "Near", "A broodling is near, now and then", "Small thin chittering", every=1.5,
      a=["mic-skitter#1 p0.62 h500", "mic-skitter#2 p0.66 h500"])
sound("BroodlingStep", -31, "EnemySteps", "Near", "A broodling scurries", "Tiny quick feet", every=0.1,
      a=["bw-step-needles-186@0+0.18 p1.5 f0.05 | mic-scratch#2 p1.1 g-4", "bw-step-needles-113@0+0.18 p1.6 f0.05 | mic-scratch#5 g-4", "bw-step-needles-14@0.03+0.2 p1.5 f0.05 | mic-scratch#7 g-4"])
sound("BroodlingWindup", -23, "Warnings", "Far", "A broodling gathers itself to jump", "A rising chirr", every=0.15,
      a=["mic-skitter#1 p0.85 i0.2 | mic-scratch@0.5+0.4 p1.2 g-5", "mic-skitter#2 p0.9 i0.2 | mic-scratch@6.5+0.4 p1.2 g-5"])
sound("BroodlingAttack", -20, "Hazards", "Near", "A broodling jumps and bites", "A snap of small jaws",
      a=["mic-skitter#2 p0.9 | crab-attack p1.6 g-4", "mic-skitter#1 p1.0 | crab-crack p1.6 g-4"])
sound("BroodlingHurt", -22, "Voices", "Near", "A broodling is hit", "A sharp little squeal", every=0.5,
      a=["mic-skitter#1 p1.25 f0.05 | soundbits-splatter-splat-153#1 p1.4 g-6", "mic-skitter#2 p1.35 f0.05 | mattia-liquid-splat-impact-slime-various-09 p1.4 g-6",
         "mic-skitter#1 p1.5 f0.05 | crab-crack p1.5 g-7"])
sound("BroodlingDeath", -18, "Deaths", "Far", "A broodling is crushed", "A crunch and a squeal that stops", every=0.08,
      a=["crab-crack p1.3 | mic-skitter#2 p0.8 d0.08 | mattia-liquid-splat-impact-slime-various-09 p1.2 d0.04", "egg-break@0+0.4 p1.2 f0.1 | mic-skitter#1 p0.75 d0.08 | soundbits-splatter-splat-153#1 p1.2 d0.03"])
sound("BroodEggVoice", -29, "Voices", "Near", "An egg stirs, now and then", "Something turns under a wet skin", every=1.5,
      a=["articulate-wriggle-tortured-squishy-slime@11.2+0.8 p0.75 i0.1 f0.25 | mic-scratch#2 p0.7 g-8 d0.3", "articulate-wriggle-tortured-squishy-slime@15+0.8 p0.75 i0.1 f0.25 | mic-scratch#5 p0.7 g-8 d0.25"])
sound("BroodEggHurt", -21, "Voices", "Near", "An egg is hit", "A leathery wet slap", every=0.4,
      a=["mattia-impact-slime-various-16 p0.9 | egg-break@0+0.3 p0.9 g-6 f0.1", "mattia-impact-slime-various-63@0.09+0.35 p0.9 f0.1 | egg-break@0.5+0.3 p0.9 g-6 f0.1"])
sound("BroodEggDeath", -17, "Deaths", "Far", "An egg is broken", "It splits and slops out", every=0.08,
      a=["egg-break@0+1.4 p0.75 f0.5 | sound-smash-juicy-smash-07#1 g-3 f0.2", "egg-break@0+1.4 p0.65 f0.5 | rdgsfx007-humanoid-guts-04@0+0.9 g-3 f0.3"])

# The Hangman

sound("HangmanVoice", -28, "Voices", "Near", "A hangman is near, now and then", "A choked wheeze, the rope creaks", every=1.5,
      a=["emma-choke@0+1.3 p0.66 l2800 f0.2 | bw-rope-hang@4.4+1.4 p0.9 g-7 f0.3", "muffled-gasp@1.2+1.3 p0.72 l3000 f0.2 | pulley-creak#2 p0.8 g-6"])
sound("HangmanStep", -30, "EnemySteps", "Near", "A hangman walks", "Dragging boots, a rope swings", every=0.12,
      a=["levan-fs-concrete-crouch-n-02 p0.72 f0.15 | pulley-creak#7 p1.1 g-9", "levan-fs-concrete-crouch-n-05 p0.72 f0.15 | pulley-creak#8 p1.1 g-9",
         "levan-fs-concrete-crouch-n-02 p0.65 f0.15 | pulley-creak#13 p1.1 g-9"])
sound("HangmanWindup", -21, "Warnings", "Far", "A hangman swings up the noose", "Rope pulled tight, a strangled breath", every=0.15,
      a=["pulley-creak#1 p0.9 | emma-choke@2.3+0.66 p0.66 g-4 | rock-ck-rope-whoosh-fast-light-01#2 p0.55 g-5 d0.35",
         "pulley-creak#8 p0.9 | muffled-gasp@0.1+0.73 p0.72 g-4 | rock-ck-rope-whoosh-fast-light-01#4 p0.55 g-5 d0.35"])
sound("HangmanAttack", -18, "Hazards", "Near", "The noose is thrown", "A rope whips out and snaps tight",
      a=["soundbits-swoosh-rope-whip-075 p0.72 | rock-ck-rope-whoosh-fast-light-01#1 p0.8 d0.05 | pulley-creak#3 g-3 d0.28",
         "soundbits-swoosh-rope-whip-075 p0.82 | rock-ck-rope-whoosh-fast-light-01#5 p0.75 d0.05 | pulley-creak#1 p1.15 g-3 d0.28"])
sound("HangmanHurt", -21, "Voices", "Near", "A hangman is hit", "A strangled grunt", every=0.5,
      a=["emma-choke@1.5+0.47 p0.68 f0.1", "muffled-gasp@3.3+0.6 p0.75 f0.15", "emma-choke@3.3+0.67 p0.64 f0.1"])
sound("HangmanDeath", -17, "Deaths", "Far", "A hangman dies", "The last air leaves a crushed throat, the rope goes slack", every=0.08,
      a=["emma-choke@0+1.3 p0.56 l3000 f0.4 | bw-rope-hang@6.1+1.2 g-5 d0.5 f0.4 | red-feet-mid-mono-med-impact-02 g-3 d0.8",
         "muffled-gasp@1.2+1.6 p0.62 f0.5 | pulley-creak#2 p0.6 g-4 d0.4 | bodyfall p0.9 g-3 d0.85"])

# The crow swarm

sound("CrowSwarmVoice", -28, "Voices", "Near", "A swarm of crows is near, now and then", "Crows quarrel, wings beat", every=1.5,
      a=["gamemaster-bird-crow-call-caw-squawk-close-01#1 | gamemaster-bird-crow-call-caw-squawk-close-01#2 p1.15 g-3 d0.28 | soundholde-tshirt-fast-short-swings-stereo-ort#1 p1.4 g-9 d0.1",
         "gamemaster-bird-crow-call-caw-squawk-close-01#2 p0.9 | gamemaster-bird-crow-call-caw-squawk-close-01#1 p1.22 g-4 d0.22 | soundholde-tshirt-fast-short-swings-stereo-ort#3 p1.4 g-9 d0.35"])
sound("CrowSwarmStep", -29, "EnemySteps", "Near", "A swarm of crows flaps along", "Many wingbeats", every=0.12,
      a=["soundholde-tshirt-fast-short-swings-stereo-ort#5 p1.45 f0.05 | soundholde-tshirt-fast-short-swings-stereo-ort#6 p1.7 g-3 d0.07",
         "soundholde-tshirt-fast-short-swings-stereo-ort#7 p1.5 f0.05 | soundholde-tshirt-fast-short-swings-stereo-ort#8 p1.75 g-3 d0.08",
         "soundholde-tshirt-fast-short-swings-stereo-ort#9 p1.4 f0.05 | soundholde-tshirt-fast-short-swings-stereo-ort#2 p1.65 g-3 d0.06"])
sound("CrowSwarmWindup", -21, "Warnings", "Far", "The crows bunch up before they dive", "Shrieks rise over a flurry of wings", every=0.15,
      a=["goshawk#5 p0.82 i0.1 | gamemaster-bird-crow-call-caw-squawk-close-01#1 p1.2 g-3 d0.25 | soundholde-tshirt-fast-short-swings-stereo-ort#1 p1.4 g-5 | soundholde-tshirt-fast-short-swings-stereo-ort#2 p1.5 g-5 d0.12 | soundholde-tshirt-fast-short-swings-stereo-ort#3 p1.6 g-4 d0.23 | soundholde-tshirt-fast-short-swings-stereo-ort#4 p1.7 g-3 d0.33",
         "goshawk#7 p0.82 i0.1 | gamemaster-bird-crow-call-caw-squawk-close-01#2 p1.2 g-3 d0.25 | soundholde-tshirt-fast-short-swings-stereo-ort#5 p1.4 g-5 | soundholde-tshirt-fast-short-swings-stereo-ort#6 p1.5 g-5 d0.12 | soundholde-tshirt-fast-short-swings-stereo-ort#7 p1.6 g-4 d0.23 | soundholde-tshirt-fast-short-swings-stereo-ort#8 p1.7 g-3 d0.33"])
sound("CrowSwarmAttack", -18, "Hazards", "Near", "The crows dive", "A rush of air and screaming birds",
      a=["soundholde-slow-long-swings-stereo-ortf-8040#5 p1.3 | goshawk#3 p0.85 g-2 | gamemaster-bird-crow-call-caw-squawk-close-01#2 p1.1 g-3 d0.15 | soundholde-tshirt-fast-short-swings-stereo-ort#4 p1.5 g-6 d0.2",
         "soundholde-slow-long-swings-stereo-ortf-8040#8 p1.35 | goshawk#8 p0.85 g-2 | gamemaster-bird-crow-call-caw-squawk-close-01#1 p1.05 g-3 d0.15 | soundholde-tshirt-fast-short-swings-stereo-ort#9 p1.5 g-6 d0.2"])
sound("CrowSwarmHurt", -21, "Voices", "Near", "A crow of the swarm is hit", "An angry squawk", every=0.5,
      a=["gamemaster-bird-crow-call-caw-squawk-close-01#1 p1.35 f0.1", "goshawk#2 p0.9 f0.1", "gamemaster-bird-crow-call-caw-squawk-close-01#2 p1.45 f0.1"])
sound("CrowSwarmDeath", -17, "Deaths", "Far", "The swarm breaks apart", "A last cry, wings fall away", every=0.08,
      a=["gamemaster-bird-crow-call-caw-squawk-close-01#1 p0.8 | goshawk#9 p0.72 g-3 d0.2 | soundholde-tshirt-fast-short-swings-stereo-ort#1 p1.2 g-5 d0.3 | soundholde-tshirt-fast-short-swings-stereo-ort#3 p1.0 g-7 d0.5 | soundholde-tshirt-fast-short-swings-stereo-ort#5 p0.85 g-9 d0.72",
         "goshawk#11 p0.7 | gamemaster-bird-crow-call-caw-squawk-close-01#2 p0.75 g-3 d0.22 | soundholde-tshirt-fast-short-swings-stereo-ort#2 p1.2 g-5 d0.3 | soundholde-tshirt-fast-short-swings-stereo-ort#4 p1.0 g-7 d0.5 | soundholde-tshirt-fast-short-swings-stereo-ort#6 p0.85 g-9 d0.72"])

# The Red Ford: a slow red river, reeds, a bell far away

sound("AmbRedFord", -29, "Loops", None, "The background of the ford, always there, looping", "A slow thick river, wind in dry reeds", loop=12.0, **AMBIENCE,
      a=["river-calm@4+15 p0.6 h50 l3500 | river-gurgle@5+15 p0.55 l2400 g-6 | reeds-wind@40+15 h200 g-7"])
sound("SpotReeds", -30, when="Now and then, far away", feel="The reeds whisper as if someone walks in them", **SPOT,
      a=["reeds-wind@62+3 h400 i0.9 f1.2", "reeds-wind@128+3 h400 i0.9 f1.2"])
sound("SpotFordWater", -30, when="Now and then, far away", feel="Something heavy turns in the river", **SPOT,
      a=["mic-plop#1 p0.55 f0.2 | under-bubbles#2 p0.7 g-4 d0.35 f0.3", "under-bubbles#3 p0.65 f0.5 | puddle-steps#1 p0.5 g-6"])

# The Gallows Gate: ropes, wind, far fires, crows

sound("AmbGallows", -29, "Loops", None, "The background before the gate, always there, looping", "Cold wind in masts and wires, fires far off", loop=12.0, **AMBIENCE,
      a=["masts-wind@30+15 h40 | hzandbits-howl-tonal-mumble@8+15 h80 g-5 | pole-low-intensity-with-crackling-mkh-8060@60+15 l1600 g-9"])
sound("SpotGallowsRope", -30, when="Now and then, far away", feel="A rope creaks with a body's weight", **SPOT,
      a=["pulley-creak@0.8+1.6 p0.68 l3500 f0.5 | bw-rope-hang@2.34+1.2 p0.7 g-5 f0.4", "pulley-creak@17.9+1.6 p0.68 l3500 f0.5 | bw-rope-hang@6.1+1.2 p0.7 g-5 f0.4"])
sound("SpotCrowFlock", -29, when="Now and then, far away", feel="Crows argue over the gallows", **SPOT,
      a=["gamemaster-bird-crow-call-caw-squawk-close-01#1 p0.86 l3800 | gamemaster-bird-crow-call-caw-squawk-close-01#2 p0.98 l3000 g-5 d0.45 | gamemaster-bird-crow-call-caw-squawk-close-01#1 p0.76 l2500 g-8 d1.0",
         "gamemaster-bird-crow-call-caw-squawk-close-01#2 p0.82 l3800 | gamemaster-bird-crow-call-caw-squawk-close-01#1 p1.02 l3000 g-6 d0.35 | gamemaster-bird-crow-call-caw-squawk-close-01#2 p0.9 l2500 g-7 d0.85"])

# The wands of the Broodmother and the Gatekeeper, from the recordings of related attacks

sound("WandCast_CatsCradle", -19, "Casts", "Near", "Threads of silk jump from enemy to enemy", "Wet threads that hiss and pull tight",
      a=["soundbits-swoosh-rope-whip-075 p1.5 | articulate-wriggle-tortured-squishy-slime@11.2+0.7 p1.6 g-5 f0.2", "soundbits-swoosh-rope-whip-075 p1.7 | articulate-wriggle-tortured-squishy-slime@13+0.7 p1.6 g-5 f0.2"])
sound("WandHit_CatsCradle", -20, "Hits", "Near", "A thread catches an enemy and yanks", "A sticky snap",
      a=["stuart-impact-lite-02@0+0.2 p1.7 f0.08 | mattia-liquid-splat-impact-slime-various-09 p1.8 h1200 g-3", "stuart-impact-lite-02@0+0.2 p2.0 f0.08 | mattia-liquid-splat-impact-slime-various-09 p2.1 h1200 g-3"])
sound("WandCast_ShortDrop", -18, "Casts", "Near", "A noose is thrown along a line and snaps tight", "A rope that runs and stops dead",
      a=["rock-ck-rope-whoosh-fast-light-01#2 p0.75 | pulley-creak@0.8+0.6 p0.75 d0.12 f0.2 | bw-rope-hang@2.34+0.5 g-3 d0.2 f0.2", "rock-ck-rope-whoosh-fast-light-01#4 p0.75 | pulley-creak@17.9+0.6 p0.75 d0.12 f0.2 | bw-rope-hang@6.1+0.5 g-3 d0.2 f0.2"])
sound("WandHit_ShortDrop", -18, "Hits", "Near", "The rope catches a neck and hauls", "Rope bites, a neck creaks",
      a=["bw-rope-hang@2.34+0.5 p0.75 l2200 f0.15 | membrans-cracking-34 p0.7 l3000 g-2 | pulley-creak@0.8+0.35 p0.9 g-3 l2600 f0.1", "bw-rope-hang@6.1+0.5 p0.75 l2200 f0.15 | membrans-cracking-18 p0.7 l3000 g-2 | pulley-creak@17.9+0.35 p0.9 g-3 l2600 f0.1"])

# The blows of the three melee families. The code tells them apart by the attack, so each attack has its own swing and its own hit,
# see URPGAudioSubsystem::FindVoice. Blows on armour and on the shield are the common ArmorHit and ShieldHit of the code.
# id: (what it does, what is heard as it starts, two takes of what is heard when it hits)

MELEE = {
    # Greatsword: slow, heavy air, then an axe's weight in meat
    "WideCleave": ("a wide cut", "soundholde-slow-long-swings-stereo-ortf-8040#2 p0.8 | swing-low@0+0.8 g-4 f0.3",
                   "axe-flesh#1 l3500 | timothy-flesh-bone-crunch-hard-5@0+0.45 g-6 l3500 f0.15", "axe-flesh#2 l3500 | timothy-bone-break-wet-juicy-hard-2 g-7 l3500"),
    "Gravestone": ("an overhead blow", "swing-design p0.8 f0.3 | soundholde-slow-long-swings-stereo-ortf-8040#6 p0.7 g-4",
                   "bluezone-0212-impact-007@0+0.6 f0.3 | timothy-bone-break-wet-juicy-hard-2 g-3", "bluezone-0212-impact-007@0+0.6 p1.1 f0.3 | timothy-flesh-bone-crunch-hard-5@0+0.5 g-3 f0.15"),
    "StormVane": ("a whirl with lightning", "soundholde-slow-long-swings-stereo-ortf-8040#3 | soundholde-slow-long-swings-stereo-ortf-8040#7 d0.22 | hear-arc-weld-electrical-sparks-3#1 g-1",
                  "axe-flesh#3 g-6 | hear-arc-weld-electrical-sparks-3#4 g3 h500", "axe-flesh#4 g-6 | hear-arc-weld-electrical-sparks-3@0.36+0.3 g3 h500 f0.1"),
    "DropIn": ("a leap", "swing-low@0+0.7 p0.7 rev i0.1 | soundbits-cloth-leather-fight-174 g-4",
               "bodyfall | axe-flesh#4 g-4 p0.8", "bodyfall p1.2 | axe-flesh#5 g-4 p0.8"),
    "ReturnedHeirloom": ("a thrown blade that comes back", "noizboy-hkap-2-spin-whoosh-2 p0.7 | bluezone-0217-effect-004@0+0.5 g-7 f0.2",
                         "bluezone-0217-impact-014@0+0.45 p1.25 f0.2 | axe-flesh#5 g-5", "bluezone-0217-impact-014@0+0.45 p1.4 f0.2 | axe-flesh#1 g-5 p1.15"),
    "LastCourtesy": ("a finishing blow", "david-swsh-swing-3-large-03@0.12+0.8 p0.75 f0.3 | rock-sword-unsheathe#1 g-9 f0.3",
                     "game-01-horror-hammer-impact-huge#2 f0.2 | sword-ring@0+0.6 g-9 p0.8 f0.3", "game-01-horror-hammer-impact-huge#3 f0.2 | sword-ring@0+0.6 g-9 p0.72 f0.3"),
    "CrematorsSweep": ("a burning cut", "soundrange-torch-whoosh-20 p0.8 f0.3 | soundholde-slow-long-swings-stereo-ortf-8040#9 p0.8 g-3",
                       "axe-flesh#2 g-5 | articulate-chemical-acid-sizzle-burn-short-02@0+0.5 g2 f0.2 | gregor-impacts-large-ignition-03@0+0.4 g-6 f0.15", "axe-flesh#3 g-5 | articulate-chemical-acid-sizzle-burn-short-02@0.6+0.5 g2 f0.2 | gregor-impacts-large-ignition-03@0+0.4 g-6 p1.2 f0.15"),
    "CrimsonVerdict": ("a leap that drinks blood", "david-slash-impact-v-2-assorted-18@0+0.7 rev i0.1 p0.8 | airborne-whoosh-fabric-glove-airy-breathy-punc p0.65 g-3",
                       "timothy-impact-blood-squirt-wet-hard-49#1 | axe-flesh#1 g-5 p0.75", "timothy-impact-blood-squirt-wet-hard-49#2 | axe-flesh#2 g-5 p0.75"),
    "OldRoots": ("a blow that wakes roots", "bluezone-0254-creaking-tree-005@0.13+0.7 p1.2 f0.2 | swing-low@0+0.8 g-4 f0.3",
                 "rock-wood-break-small#1 p0.8 l2600 f0.2 | bluezone-0254-crushing-branches-001-001@0+0.4 g-3 l3500 f0.15 | axe-flesh#3 g-7", "rock-wood-break-small#2 p0.8 l2600 f0.2 | bluezone-0254-crushing-branches-001-001@0+0.4 g-3 p1.2 l3500 f0.15 | axe-flesh#4 g-7"),
    # Sword and shield: a short bright cut, and the shield's boss
    "CarvingLesson": ("a quick cut", "swing-high | timothy-metal-knife-swing-17 h300 g-4",
                      "timothy-slash-remove-from-flesh-medium-14@0+0.4 f0.15", "timothy-slash-remove-from-flesh-hard-4#2 f0.15"),
    "NobodyHome": ("the shield held up", "shield-block#1 p1.1 f0.3 | double-leather-rustle-03 g-5 f0.2",
                   "shield-block#3 p1.35 f0.2 | double-weapon-impact-parry-01 g-3 f0.2", "shield-block#3 p1.5 f0.2 | double-weapon-impact-parry-01 p1.15 g-3 f0.2"),
    "FirmRefusal": ("a rush behind the shield", "david-cast-short-push-14@0+0.5 f0.3 | swing-high p0.8 g-3",
                    "shield-block#5 p1.1 f0.2 | david-impact-creation-20@0+0.45 g3 f0.2", "shield-block#4 p1.15 f0.2 | david-impact-creation-20@0+0.45 p0.85 g3 f0.2"),
    "BurningHearse": ("a burning rush", "sound-fire-spell-dragon-trap-03@0.05+0.8 f0.3 | studio-23-footsteps-metal-boots-loop-jogging@0+0.7 g-7 f0.2",
                      "shield-block#1 p0.8 f0.2 | gregor-impacts-large-ignition-03@0+0.5 g-3 f0.2", "shield-block#2 p0.8 f0.2 | gregor-impacts-large-ignition-03@0+0.5 p1.2 g-3 f0.2"),
    "HeadOnAPlatter": ("a thrown blade", "rock-ck-rope-whoosh-fast-light-01#2 p0.7 | sword-ring@0+0.5 g-9 f0.3",
                       "sword-ring@0+0.5 p0.7 f0.3 | coll-punch-02-b#2 g-2", "sword-ring@0+0.5 p0.62 f0.3 | coll-punch-02-b#4 g-2"),
    "LostCause": ("a ward is planted", "certified-church-choir-dm@0+1.2 i0.1 f0.5 | shield-block#2 p0.7 g-4",
                  "prismo-bowl-strike-sustain-d-02@0+0.5 p1.5 f0.3 | shield-block#3 g-6", "prismo-bowl-strike-sustain-d-02@0+0.5 p1.7 f0.3 | shield-block#5 g-6"),
    "IceCellar": ("a blow that freezes", "sword-slide p0.7 | articulate-ice-whoosh-ice-bloc-debris-01@0.95+0.6 g-3 f0.2",
                  "gamemaster-bullet-impact-ice-06@0+0.45 p0.8 f0.2 | flysound-ic-0151-big-chisel-hit-debris-06@0+0.45 g-4 f0.2", "stuart-smash-light-02@0+0.45 p0.75 f0.2 | flysound-ic-0318-kettlebell-smash-debris-02#1 g-4 f0.2"),
    "OldMansShade": ("roots shelter the fighter", "bw-wood-creaking@0+1.0 p0.8 f0.3 | eneas-compact-wood-branches-eneas-mentzel-14@0.12+1.0 g-4 f0.3",
                     "bluezoneco-branch-leaf-foliage-impact-short-01@0+0.45 f0.15 | the-stick-hit-07-defend#1 p0.8 g-3", "bluezoneco-branch-leaf-foliage-impact-short-01@0+0.45 p1.2 f0.15 | the-stick-hit-13-wild p0.8 g-3"),
    "RedRefusal": ("the shield held up in blood", "shield-block#2 p0.8 f0.3 | timothy-flesh-wet-blood-splat-soft-14 g-7",
                   "shield-block#4 p0.72 f0.2 | timothy-impact-blood-squirt-wet-medium-104 g3 | double-weapon-impact-parry-01 p0.8 g-4 f0.2", "shield-block#5 p0.72 f0.2 | timothy-flesh-wet-blood-splat-medium-11#1 g3 | double-weapon-impact-parry-01 p0.7 g-4 f0.2"),
    # Dagger: quick, thin, into the body
    "SpoonFlurry": ("three quick cuts", "knife-whoosh | knife-whoosh p1.2 d0.09 | knife-whoosh p0.9 d0.18",
                    "dagger-flesh#1 | timothy-impact-in-to-flesh-removed-6@0+0.3 g-4 f0.1", "dagger-flesh#3 | timothy-impact-in-to-flesh-removed-6@0+0.3 p1.2 g-4 f0.1"),
    "SpecialDelivery": ("knives are thrown", "soundbits-swoosh-rope-whip-075 p1.4 | knife-swing5 h300",
                        "soundmorph-3-crossbow-arrow-hit-2@0+0.35 p1.1 f0.1 | dagger-flesh#3 g-3", "soundmorph-3-crossbow-arrow-hit-2@0+0.35 p1.25 f0.1 | dagger-flesh#6 g-3"),
    "EmbalmersStitch": ("a lunge to stab", "knife-swing4 h200 p0.8 | airborne-whoosh-fabric-glove-airy-breathy-punc p1.2 g-3",
                        "game-01-horror-stab-medium-10@0+0.4 f0.15 | soundbits-blood-squeeze-drip-045@0+0.3 g-4 f0.15", "game-01-horror-stab-medium-10@0+0.4 p1.15 f0.15 | soundbits-blood-squeeze-drip-045@0.5+0.3 g-4 f0.15"),
    "SmokeBreak": ("the fighter vanishes in smoke", "airborne-exhale-ghost-evil-hostile-snarl-1@0.3+0.9 p0.8 i0.1 f0.4 | gamemaster-dark-portal-effect-04@0+0.6 rev g-4 i0.2",
                   "bluezone-0217-impact-014@0+0.35 p1.6 f0.15 | dagger-flesh#6 g-3", "bluezone-0217-impact-014@0+0.35 p1.8 f0.15 | dagger-flesh#7 g-3"),
    "ApothecarysDose": ("two poisoned cuts", "knife-whoosh p0.7 g-3 | knife-whoosh p0.95 g-3 d0.12 | sound-water-pouring-02@0.8+0.45 g1 f0.15",
                        "dagger-flesh#7 g-4 | articulate-chemical-acid-sizzle-burn-short-02@1.15+0.3 f0.1 l5000 | mattia-liquid-splat-impact-slime-various-09 p0.8 g2", "dagger-flesh#9 g-4 | articulate-chemical-acid-sizzle-burn-short-02@0.6+0.3 f0.1 l5000 | mattia-liquid-splat-impact-slime-various-09 p0.95 g2"),
    "EarlyObituary": ("a mark of death is set", "bell@2.49+1.0 p1.4 f0.6 | articulate-male-whisper-breathe-language-short@0+0.8 g-3 f0.2",
                      "bell@2.49+0.4 p2.2 f0.25 | dagger-flesh#9 g-3", "bell@10.69+0.4 p2.2 f0.25 | dagger-flesh#1 g-3"),
    "MeltingEvidence": ("knives of ice", "knife-whoosh p0.7 g-4 | stuart-smash-light-02@0+0.3 f0.1",
                        "stuart-impact-lite-02@0+0.35 f0.1 | dagger-flesh#1 p0.7 g-4", "stuart-impact-lite-02@0+0.35 p1.25 f0.1 | dagger-flesh#3 p0.7 g-4"),
    "RedCrossing": ("a lunge through the enemy", "knife-swing5 h200 p0.7 | rock-ck-rope-whoosh-fast-light-01#4 p0.9",
                    "timothy-slash-remove-from-flesh-hard-1#1 p1.15 f0.15 | dagger-flesh#3 g-4", "timothy-slash-remove-from-flesh-hard-1#2 p1.15 f0.15 | dagger-flesh#6 g-4"),
    "Splinters": ("splinters are thrown", "inmotionau-woodbrk-snap-09-in-motion-audio#1 | soundbits-swoosh-rope-whip-075 p1.6 g-3",
                  "inmotionau-woodbrk-snap-09-in-motion-audio#3 p1.3 f0.1 | dagger-flesh#6 g-2", "inmotionau-woodbrk-snap-09-in-motion-audio#2 p1.4 f0.1 | dagger-flesh#7 g-2"),
    # The weapons of the Broodmother and the Gatekeeper, from the recordings of related attacks
    "SilkSpindle": ("a whirl that winds silk around everyone", "soundbits-swoosh-rope-whip-075 p0.7 | soundholde-slow-long-swings-stereo-ortf-8040#7 p0.9 d0.2 g-2 | rock-ck-rope-whoosh-fast-light-01#5 p0.7 d0.4 g-3",
                    "soundbits-swoosh-rope-whip-075 p0.75 | pulley-creak@0.8+0.25 p1.6 f0.1 | mattia-impact-slime-various-16 p0.9 g-2 l4000", "soundbits-swoosh-rope-whip-075 p0.65 | pulley-creak@17.9+0.25 p1.6 f0.1 | mattia-impact-slime-various-05 p0.9 g-2 l4000"),
    "BurstSac": ("the egg sac bursts", "sound-attack-flesh-rip-01@0.06+0.6 p0.8 f0.3 | soundbits-cloth-leather-fight-174 p0.8 g-4 d0.04",
                 "mattia-liquid-splat-impact-slime-various-09 p0.75 | timothy-flesh-wet-blood-splat-soft-14 g-4 p1.2", "mattia-liquid-splat-impact-slime-various-09 p0.9 | timothy-flesh-wet-blood-splat-soft-4 g-4 p1.2"),
    "WidowsPounce": ("a pounce with both fangs", "knife-swing4 p0.65 | airborne-exhale-ghost-evil-hostile-snarl-1@0.3+0.5 p1.9 g-7 f0.15",
                     "dagger-flesh#1 p0.8 | mattia-impact-slime-various-63@0.09+0.45 g-4 f0.15", "dagger-flesh#7 p0.8 | mattia-impact-slime-various-16 g-5 p1.3"),
    "SplitTheRoad": ("an axe splits the road", "david-swsh-swing-3-large-03@0.12+0.8 p0.6 f0.3 | bluezone-0212-impact-007@0+0.6 p0.8 d0.25 g-4 f0.3",
                     "axe-flesh#1 p0.75 | flysound-ic-0318-kettlebell-smash-debris-02#1 g-4 f0.2", "axe-flesh#3 p0.75 | flysound-ic-0151-big-chisel-hit-debris-06@0+0.45 p0.7 g-4 f0.2"),
    "FallingGallows": ("gallows timber is called down", "bw-wood-creaking@0+1.0 p0.6 f0.3 | mechanical-chain-metal-drop-on-floor-vs-02 p0.7 g-6 f0.2",
                       "mechanical-chain-metal-drop-on-floor-vs-02 p0.8 f0.3 | the-stick-hit-07-defend#1 p0.5 g-2", "mechanical-chain-metal-drop-on-floor-vs-02 p0.95 f0.3 | the-stick-hit-13-wild p0.5 g-2"),
    "Trapdoor": ("a drop through a trapdoor", "bluezone-0254-crushing-branches-001-001@0+0.4 p0.7 f0.2 | pulley-creak@0.8+0.5 p0.9 g-4 f0.15 | rock-ck-rope-whoosh-fast-light-01#3 p0.6 d0.08",
                 "bw-rope-hang@2.34+0.4 p1.4 f0.1 | dagger-flesh#9 g-2", "bw-rope-hang@6.1+0.4 p1.4 f0.1 | dagger-flesh#6 p0.8 g-2"),
}

for attack, (what, cast, first, second) in MELEE.items():
    sound(f"WandCast_{attack}", -19, "Casts", "Near", f"A melee attack starts: {what}", "Real steel and air, short", a=[cast])
    sound(f"WandHit_{attack}", -19, "Hits", "Near", f"It hits an enemy: {what}", "Wet, into the body", a=[first, second])

# The Blood Weaver: a tall ruined seamstress sewn into a gown of blood. Needles, taut threads, torn cloth, blood that rises, and one low
# woman's voice that becomes many: the same cry stacked at several pitches, each a moment late. Nothing of a spider.

sound("BossRoar_BloodWeaver", -11.5, "Important", "Boss", "The boss wakes, and at each third of her health", "A woman's low cry that becomes many, cloth tears",
      a=["creature-f#2 p0.82 f0.4 | creature-f#2 p0.66 g-3 d0.14 f0.4 | creature-f#2 p1.0 g-8 d0.26 f0.3 | warrior-scream-f p0.62 g-4 d0.1 | cotton-rip-92#4 p0.7 g-8 d0.05 f0.6 | theworkroo-pour-0203@0.56+2.4 p0.7 g-9 f0.8",
         "creature-f#3 p0.8 f0.4 | creature-f#3 p0.63 g-3 d0.16 f0.4 | ghost-whoosh-f13@1.0+1.7 p0.7 g-6 f0.5 | cotton-rip-74#1 p0.6 g-7 | pot-gong@0+2.4 p0.9 g-8 f1.2"])
sound("BossWindup_BloodWeaver", -17, "Warnings", "Far", "The seamstress raises her needles", "A breath in, a thread pulled taut, scissors", every=0.9,
      a=["gasp-quick-f p0.72 f0.05 | effectswor-jacket-biker-file-3-takes-7@2.62+0.9 p0.85 g-4 i0.3 f0.15 | scissors-snip p0.72 g-5 d0.55",
         "ghost-breath-f@4.6+1.0 p0.9 i0.35 f0.12 | effectswor-jacket-biker-file-3-takes-7@5.22+0.95 p1.15 g-4 i0.35 f0.1 | shears#2 p0.75 g-6 d0.7"])
sound("BossStep_BloodWeaver", -21, "EnemySteps", "Far", "The seamstress walks", "A heavy wet gown drags, no hurry", every=0.12,
      a=["timothy-flesh-wet-blood-splat-soft-14 p0.65 f0.2 | soundbits-cloth-leather-fight-174 p0.62 l3500 g-7 f0.2",
         "timothy-flesh-wet-blood-splat-soft-4 p0.65 f0.2 | soundbits-cloth-leather-fight-174 p0.72 l3500 g-7 f0.2",
         "mattia-liquid-splat-impact-slime-various-09 p0.62 f0.2 | soundbits-cloth-leather-fight-174 p0.55 l3500 g-7 f0.2"])
sound("BossHurt_BloodWeaver", -17, "Voices", "Far", "The seamstress takes a heavy hit", "A low grunt of two women, a seam rips", every=3.5,
      a=["pole-getting-hit-medium-intensity-ehrlund-1#5 p0.8 | pole-getting-hit-medium-intensity-ehrlund-1#5 p0.64 g-5 d0.08 | cotton-rip-13 p0.75 g-6",
         "ashley-grunt p0.72 | ashley-grunt p0.58 g-5 d0.09 | cotton-rip-74#2 p0.7 g-7"])
sound("ArmorHit_BloodWeaver", -19, "Hits", "Near", "An attack hits the seamstress, often", "Cloth tears, something wet under it", every=0.05,
      a=["cotton-rip-13 p0.85 f0.15 | mattia-liquid-splat-impact-slime-various-09 g-5 f0.2", "cotton-rip-92#1 p0.75 | timothy-flesh-wet-blood-splat-soft-4 g-4 f0.15",
         "cotton-rip-92#2 p0.8 | eiravaein-atbow-snap-buzz-airy-bright-alt p0.8 g-7 f0.15 | timothy-flesh-wet-blood-splat-soft-14 g-7 f0.15"])
sound("Telegraph_BloodWeaver", -22, "Warnings", "Far", "A warning before needles, threads or blood come", "Something is drawn tight, blood stirs", every=0.12,
      a=["timothy-large-metal-knife-muted-ring-13@0+0.9 rev i0.25 f0.05 | under-bubbles@1.79+0.9 p0.9 g-4 i0.2 f0.2",
         "effectswor-jacket-biker-file-3-takes-7@9.97+0.9 p1.35 i0.25 f0.12 | mattia-meat-blood-long-movement-various-19@0.09+0.9 p0.75 g-5 i0.2 f0.2",
         "guitar-headstock@0+0.55 rev p0.62 i0.2 f0.05 | soundbits-blood-squeeze-drip-045@0+1.0 p0.7 g-3 i0.25 f0.2"])
sound("HazardStrike_BloodWeaver", -15.5, "Hazards", "Far", "Needles, threads or blood strike the ground", "Iron stabs in, blood bursts up", every=0.06,
      a=["timothy-large-metal-knife-muted-ring-34 p0.9 f0.3 | timothy-slash-remove-from-flesh-medium-14 p0.85 g-3 f0.2 | soundmorph-3-crossbow-arrow-hit-2 p0.8 g-5",
         "timothy-impact-blood-squirt-wet-hard-49 p0.8 f0.3 | shears#4 p0.62 g-4 | soundrange-boulder-impact-on-stones-14 p0.9 g-9 f0.3",
         "timothy-crunchy-flesh-impact-blood-squirt-hard p0.8 f0.3 | timothy-large-metal-knife-ring-8@0+0.7 p0.8 g-6 f0.3"])
sound("BossSlam_BloodWeaver", -11.5, "Explosions", "Boss", "Her threads or her gown sweep the floor and a wave runs out", "A wave of blood hits stone", every=0.12,
      a=["bodyfall p0.55 | theworkroo-pour-0203@0.56+2.0 p0.8 g-2 f0.7 | timothy-impact-blood-squirt-wet-hard-49 p0.6 g-3 | bluezone-0212-impact-007@0+1.9 g-3 f0.9 | cotton-rip-92#4 p0.6 g-7 f0.5",
         "bodyfall p0.48 | sound-water-pouring-02@0+1.9 p0.6 g-3 f0.7 | timothy-impact-blood-squirt-wet-medium-104 p0.55 g-3 | baxter-03-hit-big-drum@0+1.8 g-3 f0.9 | cotton-rip-74#1 p0.55 g-7"])
sound("BossVolley_BloodWeaver", -17, "Hazards", "Far", "The seamstress throws bone needles", "Thin iron through the air, a thread runs off a spool", every=0.1,
      a=["eiravaein-atbow-snap-buzz-airy-bright-alt p0.85 | soundholde-slow-long-swings-stereo-ortf-8040#8 p1.4 g-3 d0.02 | timothy-large-metal-knife-muted-ring-13@0+0.6 p1.5 g-8 f0.3",
         "eiravaein-atbow-snap-buzz-airy-bright-alt p0.75 | soundholde-slow-long-swings-stereo-ortf-8040#14 p1.5 g-3 d0.03 | scissors-snip p0.9 g-7"])
sound("BossCharge_BloodWeaver", -14, "Explosions", "Boss", "The seamstress rushes", "Skirts rush, her cry", every=0.6,
      a=["ghost-whoosh-f13@1.0+1.6 p0.85 f0.3 | soundbits-cloth-leather-fight-174 p0.55 g-3 | creature-f#1 p0.8 g-3 d0.1 | mattia-meat-blood-long-movement-various-19@0+1.5 p0.7 g-7 f0.4"])
sound("BossTaunt_BloodWeaver", -15, "Important", None, "The seamstress stands over the dead player", "A low laugh that is soon many, scissors", every=1.0,
      a=["evil-laugh-f@0.13+3.3 p0.76 f0.4 | evil-laugh-f@0.13+3.3 p0.62 g-7 d0.16 f0.5 | cackle-f@0.44+2.6 p0.66 g-10 d0.7 f0.8 | scissors-snip p0.65 g-8 d2.9"])
sound("BossDeath_BloodWeaver", -11.5, "Important", "Boss", "The seamstress dies and her gown runs out", "Many cries, threads snap, the blood falls", every=1.0,
      a=["creature-f#3 p0.72 f0.5 | creature-f#2 p0.56 g-2 d0.35 f0.5 | warrior-scream-f p0.55 g-4 d0.2 | cotton-rip-92#4 p0.55 g-3 d1.6 f0.6 | eiravaein-atbow-snap-buzz-airy-bright-alt p0.6 g-3 d1.9 | eiravaein-atbow-snap-buzz-airy-bright-alt p0.75 g-4 d2.15 | eiravaein-atbow-snap-buzz-airy-bright-alt p0.5 g-3 d2.5 | theworkroo-pour-0203@0.56+2.8 p0.65 g-3 d2.4 f1.2 | bodyfall p0.6 g-2 d2.8 | ghost-breath-f@3.8+3.2 p0.8 g-5 d2.9 f1.2"])
sound("BossLoop_BloodWeaver", -27, "Loops", "Far", "Her gown stirs and her threads strain, looping", "Slow wet cloth, creaking threads, a breath", loop=5.0,
      a=["bw-tree-creak-close@20+11 p1.4 h200 | articulate-wriggle-tortured-squishy-slime@10.9+6.4 p0.8 l4000 g-6 | river-gurgle@8+7.5 p0.65 l2000 g-7 | ghost-breath-f@3.9+3.7 p0.75 g-7 d1.0 i0.8 f0.8"])

# Spool puppets: dead bodies on wooden spools, pulled by strings. Wood and thread, not the rope and choking of the Hangman.

sound("SpoolPuppetVoice", -28, "Voices", "Near", "A puppet is near, now and then", "Wood creaks, a string is plucked, dead air", every=1.5,
      a=["wood-hinge@0.07+1.3 p1.25 f0.2 | guitar-headstock p0.55 g-9 d0.5 f0.4", "wood-hinge@2.47+1.4 p1.35 f0.2 | ghost-breath-f@4.5+1.2 p0.6 l2500 g-7 i0.2 f0.4 | wood-rattle-27 p0.8 g-8 d0.3"])
sound("SpoolPuppetStep", -30, "EnemySteps", "Near", "A puppet walks in jerks", "Loose wooden joints knock", every=0.12,
      a=["plank-drop p1.15 f0.15 | wood-rattle-10 g-6 d0.05", "wood-drops-20 p0.9 f0.15 | wood-rattle-27 g-7 d0.04", "plank-drop p0.95 f0.15 | wood-rattle-27@0+0.4 p1.15 g-6 d0.07"])
sound("SpoolPuppetWindup", -21, "Warnings", "Far", "A puppet is pulled upright to strike", "Strings draw tight, joints rattle", every=0.15,
      a=["effectswor-jacket-biker-file-3-takes-7@7.66+0.8 p1.4 i0.2 f0.1 | wood-rattle-10@0+0.48 p0.75 g-5 d0.2 f0.08 | guitar-headstock@0+0.6 rev p0.9 g-7 d0.2",
         "effectswor-jacket-biker-file-3-takes-7@12.29+0.8 p1.5 i0.2 f0.1 | wood-rattle-27@0+0.6 p0.75 g-5 f0.08 | guitar-headstock@0+0.5 rev p1.1 g-7 d0.3"])
sound("SpoolPuppetAttack", -18, "Hazards", "Near", "A puppet's limbs are flung", "A wooden swing and a hard knock",
      a=["soundholde-slow-long-swings-stereo-ortf-8040#5 p1.2 | the-hit-11 p0.75 g-3 d0.07 f0.2 | wood-rattle-10 g-6 d0.05",
         "soundholde-slow-long-swings-stereo-ortf-8040#9 p1.15 | plank-drop p0.75 g-3 d0.07 | wood-rattle-27@0+0.5 g-6 d0.05"])
sound("SpoolPuppetHurt", -21, "Voices", "Near", "A puppet is hit", "Wood cracks, a string jumps", every=0.5,
      a=["inmotionau-woodbrk-snap-09-in-motion-audio@0+0.5 f0.2 | wood-rattle-10 p1.1 g-5", "wood-drops-20 p1.15 f0.15 | eiravaein-atbow-snap-buzz-airy-bright-alt p1.2 g-7",
         "plank-drop p1.3 f0.15 | wood-rattle-27@0+0.5 p1.2 g-5"])
sound("SpoolPuppetDeath", -17, "Deaths", "Far", "A puppet's strings are cut", "Strings snap, wood and body collapse", every=0.08,
      a=["eiravaein-atbow-snap-buzz-airy-bright-alt p0.7 | wood-drops-20 p0.8 g-2 d0.18 | wood-rattle-10 p0.75 g-3 d0.35 | plank-drop p0.8 g-2 d0.55 | bodyfall p0.95 g-4 d0.4",
         "eiravaein-atbow-snap-buzz-airy-bright-alt p0.85 | eiravaein-atbow-snap-buzz-airy-bright-alt p0.65 g-3 d0.13 | wood-rattle-27 p0.7 g-2 d0.25 | plank-drop p0.7 g-2 d0.45 | wood-drops-20 p0.75 g-3 d0.75"])

# The Blood Altar: a huge hall under the castle, hundreds of candles, slow drips, blood in channels, a choir that is hardly there

sound("AmbBloodAltar", -30, "Loops", None, "The background of the altar hall, always there, looping", "A huge stone hall, drips, thick channels, many small flames", loop=12.0, **AMBIENCE,
      a=["cave-drips-atmo@10+16 h70 | river-gurgle@20+16 p0.55 l1600 g-8 | pole-low-intensity-with-crackling-mkh-8060@12+16 h1800 g-13"])
sound("SpotAltarDrip", -30, when="Now and then, far away", feel="Slow heavy drops in a big room", **SPOT,
      a=["cave-drip p0.75 | cave-drip p0.6 d1.1 g-3 | cave-drip-design@0+1.6 p0.75 d2.2 g-2 f0.6", "cave-drip-design@0+1.7 p0.62 f0.6 | cave-drip p0.7 d1.5 g-4"])
sound("SpotAltarChoir", -33, when="Now and then, far away", feel="A choir deep below, hardly there", **SPOT,
      a=["macleod-agnus-dei-x@8.5+5 l1200 i2 f2.5", "macleod-agnus-dei-x@41.7+5 l1200 i2 f2.5"])
sound("SpotAltarThreads", -31, when="Now and then, far away", feel="Threads strain somewhere in the vault", **SPOT,
      a=["effectswor-jacket-biker-file-3-takes-7@2.62+1.5 p0.6 i0.2 f0.5 | guitar-muted-strings@0+2 p1.6 g-9 d0.6 f1", "effectswor-jacket-biker-file-3-takes-7@7.66+1.38 p0.55 i0.2 f0.5"])

# The open world: events, watchfires and what is found, see "The night is never the same" in docs/WORLD.md. No code asks for these yet.
# What happens somewhere on the land plays flat, what stands in front of the player is placed.

sound("EventBegins", -18, "Important", None, "An event begins somewhere on the land", "A far bell tolls twice, lower than the chapel's", every=2.0,
      a=["bell@2.49+3.6 p0.62 h90 l3000 f1.5 | pot-gong@0+4 p0.8 g-6 f2 | bell@10.69+3.4 p0.62 h90 l3000 g-2 d1.7 f1.8"])
sound("EventWon", -17, "Important", None, "An event is won", "A short grim triumph, a bowl and a choir", every=2.0,
      a=["certified-church-choir-dm p1.12 | prismo-bowl-strike-sustain-d-02@0.06+3.6 p1.5 g-4 f2.2 | cb-many-12@0+1.5 g-13 d0.25 f0.6"])
sound("EventLost", -17, "Important", None, "An event is lost", "A low gong, the choir sinks", every=2.0,
      a=["pot-gong@0+3.4 p0.65 f2 | certified-church-choir-dm p0.66 s0.35 g-3 d0.25 | ghost-breath-f@2.6+2.4 rev p0.65 g-9 i0.3 f1"])
sound("RedMoonLoop", -27, "Loops", None, "The moon is red, looping for 80 seconds", "A slow wrong choir over a deep drone", loop=20.0, **AMBIENCE,
      a=["macleod-agnus-dei-x@21.7+17 p0.7 l1600 | alexander-growl-energy-entity-drone-quad-lr@20+17 p0.7 g-6 | dark-chimes@0.3+15.9 p0.66 g-10"])
sound("WatchfireLit", -18, "Important", "Near", "The player lights a watchfire", "A match, then the fire catches", every=1.0,
      a=["match-ignite@0+1.2 f0.4 | gregor-impacts-large-ignition-03@0+2.4 i0.15 g-1 d0.45 f1.4 | bw-woodstove@2+2.4 g-8 d0.6 i0.4 f1"])
sound("WatchfireRest", -21, "Pickups", "Near", "The player rests at a watchfire", "Warm crackling, one long breath, peace for a moment", every=2.0,
      a=["pole-low-intensity-with-crackling-mkh-8060@45+4 i0.8 f1.5 | bw-woodstove@2+4 g-4 i0.8 f1.5 | prismo-bowl-strike-sustain-d-02@0.06+4 p0.75 g-9 i0.4 f2.5"])
sound("SealBreaks", -14, "Important", None, "One of the four seals on her door breaks, heard wherever the player is", "Stone splits, a chain falls, deep iron", every=1.0,
      a=["mechanical-smash-on-debris-rbd-04#1 p0.7 | airborne-plate-thick-break-topple-schoeps p0.6 g-5 f0.6 | mechanical-chain-metal-drop-on-floor-vs-02 p0.65 g-4 d0.3 | pot-gong@0+3.2 p0.6 g-3 f2"])
sound("ChestOpens", -20, "Pickups", "Near", "The player opens a chest", "A lock, an old lid, a few coins", every=0.5,
      a=["door-lock#8 p0.85 | wood-hinge@2.47+1.6 p0.85 d0.22 f0.4 | effectswor-coins-hand-jingle-movement-takes-6#4 g-10 d1.15"])
sound("ShrineWakes", -18, "Important", "Near", "A shrine gives a point for the tree", "A bowl rings, voices answer", every=1.0,
      a=["prismo-bowl-strike-sustain-d-02@0.06+4 f2.2 | dark-chimes@2+3.5 g-8 i0.6 f1.8 | certified-church-choir-dm g-6 d0.35 i0.2"])

# The Wanderers, mini bosses of the open land. The cues the code asks for by name play at the player, wherever the Wanderer stands.

sound("CoffinOpens", -15, "Hazards", "Far", "The coffin of the procession breaks open", "A lock bursts, an old lid splinters and falls, something breathes out", every=1.0,
      a=["door-lock#8 p0.65 | wood-hinge@2.47+1.6 p0.62 d0.12 f0.5 | rock-wood-break-small#1 p0.72 d0.2 g-2 f0.6 | plank-drop p0.6 d1.0 g-4 | ghost-breath-f@4.5+1.4 p0.6 d0.55 g-10 i0.2 f0.5"])

# The Bellringer: a huge hunchback chained to a church bell. Bronze, chain, a lungful of hate.

sound("BellringerSwing", -19, "Warnings", "Near", "The bell swings back and forth, three times before it tolls", "Chain strains, heavy air, the bronze hums but does not strike", every=0.3,
      a=["soundholde-slow-long-swings-stereo-ortf-8040#2 p0.72 f0.15 | soundopoli-chain-movement-on-variety-001#6 g-5 f0.2 | pot-gong@0.5+0.6 p0.55 h60 l900 g-8 i0.2 f0.35",
         "soundholde-slow-long-swings-stereo-ortf-8040#6 p0.68 f0.15 | soundopoli-chain-movement-on-variety-001#2 g-5 f0.2 | pot-gong@1.2+0.6 p0.5 h60 l900 g-8 i0.2 f0.35",
         "soundholde-slow-long-swings-stereo-ortf-8040#10 p0.65 f0.15 | soundopoli-chain-movement-on-variety-001#5 g-5 f0.2 | pot-gong@2+0.6 p0.6 h60 l900 g-8 i0.2 f0.35"])
sound("BellringerToll", -12, "Important", "Boss", "The bell tolls and a wave runs over the ground, with SpotBell far behind it", "A great bronze bell right here, deep and cracked, the ground answers", every=1.0,
      a=["bell@2.49+2.2 p0.52 h50 f1.6 | bluezone-0251-large-tank-01-03@0+3.4 p0.72 g-4 f1.8 | pot-gong@0+3.6 p0.62 g-7 f2 | baxter-10-hit-deep-thud@0+1.4 g-8 f0.8",
         "bell@10.69+2.2 p0.5 h50 f1.6 | bluezone-0251-large-tank-01-03@0+3.4 p0.68 g-4 f1.8 | pot-gong@0+3.6 p0.58 g-7 f2 | axe-chains#3 p0.7 g-11 f0.3"])
sound("BellringerEcho", -12.5, "Important", "Boss", "The bell is struck in its moment, the sound turns back and stuns him", "A bright clang, then the toll runs backwards into him", every=1.0,
      a=["double-weapon-impact-parry-01 p0.55 | bell@2.49+2 p0.82 h120 g-1 f1.4 | bell@2.49+1.8 p0.75 h120 rev i0.3 f0.05 g-7 d0.25 | gamemaster-hurt-pain-01 p0.65 g-9 d1.5 f0.3"])
sound("BellringerVoice", -24, "Voices", "Near", "The Bellringer is near, now and then", "Loud breath through his teeth, hate, a chain shifts", every=1.5,
      a=["mask-breath@0+1.5 p0.68 i0.05 f0.25 | soundopoli-chain-movement-on-variety-001#2 g-12 d0.5", "yeti-breathe@0+1.6 p1.35 h60 i0.05 f0.3 | soundopoli-chain-movement-on-variety-001#5 g-13 d0.4",
         "soundbits-male-grunt-shout-317 p0.58 l2800 f0.15 | mask-breath@1.4+1.2 p0.7 g-4 d0.3 f0.25"])
sound("BellringerStep", -23, "EnemySteps", "Near", "The Bellringer walks under his bell", "A heavy lurching step, chain drags, the bronze hums", every=0.12,
      a=["soundrange-boulder-impact-on-stones-14 p0.66 f0.3 | soundopoli-chain-movement-on-variety-001#2 g-7 d0.05 f0.2 | bell@10.69+0.7 p0.55 h80 l1400 g-14 f0.4",
         "baxter-10-hit-deep-thud@0+0.7 p1.15 f0.3 | soundopoli-chain-movement-on-variety-001#5 g-7 d0.07 f0.2 | bell@2.49+0.6 p0.6 h80 l1400 g-14 f0.35",
         "soundrange-boulder-impact-on-stones-14 p0.74 f0.3 | soundopoli-chain-movement-on-variety-001#6 g-7 d0.04 f0.2 | bell@10.69+0.6 p0.62 h80 l1400 g-15 f0.35"])
sound("BellringerWindup", -20, "Warnings", "Far", "The Bellringer hauls back to strike", "A sucked breath and iron drawn tight", every=0.15,
      a=["grunt-gasp@10.3+0.6 p0.62 i0.15 | chain-scrape@1.7+0.8 p0.65 g-4 i0.2 f0.15", "grunt-gasp@18+0.9 p0.65 i0.15 f0.15 | chain-scrape@7.1+0.8 p0.7 g-4 i0.2 f0.15"])
sound("BellringerAttack", -16, "Hazards", "Near", "The Bellringer strikes or throws the clapper", "Chain whips, a roar of effort, iron lands",
      a=["axe-chains#2 p0.8 f0.3 | gamemaster-voice-male-b-battle-shout-short-09 p0.6 g-2 | soundholde-slow-long-swings-stereo-ortf-8040#5 p0.75 g-4",
         "axe-chains#4 p0.75 f0.3 | soundbits-male-grunt-shout-317 p0.55 g-2 | soundholde-slow-long-swings-stereo-ortf-8040#8 p0.75 g-4"])
sound("BellringerHurt", -19, "Voices", "Near", "The Bellringer is hit", "An angry grunt, the chain jerks", every=0.5,
      a=["soundbits-male-shout-pain-132 p0.62 l3200 f0.15 | chain-hit#1 p0.7 g-10 f0.2", "articulate-man-pain-hurt-grunt-big-03 p0.65 f0.1 | soundopoli-chain-movement-on-variety-001#8 g-9",
         "bottle-grunt-pain-male-10-library-004 p0.65 f0.15 | chain-hit#1 p0.85 g-11 f0.2"])
sound("BellringerDeath", -14, "Deaths", "Far", "The Bellringer dies under his bell", "A long last bellow, the bell comes down on him and rings once", every=0.08,
      a=["gamemaster-voice-male-b-death-low-09@0+1.2 p0.62 f0.4 | axe-chains#1 p0.6 g-4 d0.6 | bodyfall p0.75 g-3 d0.75 | bell@2.49+2 p0.42 h50 g-2 d0.95 f1.5 | bluezone-0251-large-tank-01-03@0+2.4 p0.6 g-6 d0.95 f1.4"])
sound("BossRoar_Bellringer", -11.5, "Important", "Boss", "The Bellringer attacks", "A lungful of hate, chains strain, the bell hums", every=1.0,
      a=["gamemaster-growl-long-05@0+2.6 p0.66 f0.7 | lukas-6-black-boss-scream-04 p0.62 g-5 f0.5 | axe-chains#5 p0.65 g-8 | bell@10.69+2 p0.5 h60 g-9 d0.2 f1.4"])

# The Tax Collector: a fat man made of purses, with a strongbox on a chain. Coins, a counting machine, a greedy chuckle.

sound("TaxCollectorSteals", -15, "Important", None, "He reaches into the player's pocket and takes gold and a potion", "Coins snatched into a purse, a till rings, he chuckles", every=1.0,
      a=["coin-pouch#1 f0.2 | coin-register g-3 d0.08 f0.3 | chuckle-m@0.4+1.5 p0.9 g-2 d0.35 f0.25", "effectswor-coins-hand-jingle-movement-takes-6#4 f0.2 | coin-pouch#2 g-5 d0.1 f0.2 | sound-male-cackling-giggling-03@6.05+0.97 p0.82 g-7 d0.35 f0.2"])
sound("TaxCollectorCounts", -26, "Voices", "Near", "Far ahead he stops and counts what he took, about every two seconds", "Keys of an old adding machine, coin on coin, the crank", every=1.0,
      a=["coin-count#2 l5500 | adding-keys#2 l5500 g-2 d0.22 | coin-count#3 l5500 d0.48 | adding-keys#5 l5500 g-2 d0.68 | adding-crank#2 l5000 g-4 d0.9 f0.2",
         "adding-keys#3 l5500 | coin-count#4 l5500 d0.2 | adding-keys#8 l5500 g-2 d0.44 | coin-count#5 l5500 d0.7 | adding-crank#1 l5000 g-4 d0.92 f0.3",
         "coin-count#3 l5500 | coin-count#5 l5500 g-2 d0.26 | adding-keys#11 l5500 g-2 d0.52 | coin-count#2 l5500 d0.76 | adding-crank#2 l5000 g-4 d0.98 f0.2"])
sound("TaxCollectorVoice", -24, "Voices", "Near", "The Tax Collector is near, now and then", "A greedy chuckle, coins shift on his belly", every=1.5,
      a=["chuckle-m@5.01+1.58 p0.86 f0.25 | effectswor-coins-hand-jingle-movement-takes-6#1 g-11", "sound-male-cackling-giggling-03@0.38+1.14 p0.76 f0.2 | effectswor-coins-hand-jingle-movement-takes-6#2 g-11 d0.2",
         "chuckle-m@9.93+1.52 p0.8 f0.25 | effectswor-coins-hand-jingle-movement-takes-6#5 g-12 d0.3"])
sound("TaxCollectorStep", -25, "EnemySteps", "Near", "The Tax Collector walks and runs", "A fat man's step, every purse jingles", every=0.12,
      a=["baxter-10-hit-deep-thud@0+0.4 p1.4 l900 f0.2 | effectswor-coins-hand-jingle-movement-takes-6#1 g-5 | levan-fs-concrete-crouch-n-02 p0.7 g-4 f0.15",
         "baxter-10-hit-deep-thud@0+0.4 p1.55 l900 f0.2 | effectswor-coins-hand-jingle-movement-takes-6#2 g-5 | levan-fs-concrete-crouch-n-05 p0.7 g-4 f0.15",
         "baxter-10-hit-deep-thud@0+0.4 p1.3 l900 f0.2 | cb-many-12 p0.85 g-6 | levan-fs-concrete-crouch-n-02 p0.64 g-4 f0.15"])
sound("TaxCollectorWindup", -21, "Warnings", "Far", "He swings up his strongbox", "Chain drawn out, coins slide, a crank winds", every=0.15,
      a=["adding-crank#1 p0.85 | soundopoli-chain-movement-on-variety-001#6 p0.85 g-4 i0.2 f0.2", "soundopoli-chain-movement-on-variety-001#7 p0.8 i0.2 | coin-pouch#3 p0.85 g-5 f0.2"])
sound("TaxCollectorAttack", -17, "Hazards", "Near", "The strongbox flies on its chain", "A heavy iron box whipped round, coins rattle inside",
      a=["soundholde-slow-long-swings-stereo-ortf-8040#5 p0.8 | mechanical-chain-metal-drop-on-floor-vs-02 p0.9 g-3 f0.3 | coin-pouch#1 p0.85 g-6 d0.1 f0.2",
         "soundholde-slow-long-swings-stereo-ortf-8040#9 p0.8 | axe-chains#6 g-4 f0.3 | effectswor-coins-hand-jingle-movement-takes-6#5 g-5 d0.1"])
sound("TaxCollectorHurt", -20, "Voices", "Near", "The Tax Collector is hit", "A fat squeal, coins spill out of him", every=0.5,
      a=["344-grunts-16 p0.85 f0.1 | cb-many-12 g-6 d0.08", "articulate-man-pain-hurt-grunt-big-03 p0.92 f0.1 | effectswor-coins-hand-jingle-movement-takes-6#3 g-6 d0.08",
         "soundbits-male-shout-pain-132 p0.9 f0.15 | shapeforms-in-sack-held-by-drawstring-06 g-5 d0.06"])
sound("TaxCollectorDeath", -15, "Deaths", "Far", "The Tax Collector dies and his purses burst", "A last whine, then a fortune pours over the stones", every=0.08,
      a=["gamemaster-voice-male-b-death-low-09@0+1.1 p0.82 f0.35 | coin-pouch#1 p0.9 g-3 d0.45 | coin-pouch#2 p0.8 g-3 d0.9 | bodyfall p0.75 g-4 d0.7 | effectswor-coins-hand-jingle-movement-takes-6#4 p0.85 g-6 d1.6 | cb-many-12 p0.75 g-7 d2.1"])
sound("BossRoar_TaxCollector", -11.5, "Important", "Boss", "The Tax Collector turns to fight", "A huge greedy laugh over a shower of coins", every=1.0,
      a=["chuckle-m@0.4+2.05 p0.7 f0.3 | sound-male-cackling-giggling-03@6.05+0.97 p0.62 g-4 d1.4 f0.3 | gamemaster-taunt-03@0+2.4 p0.72 g-7 f0.6 | coin-pouch#2 p0.8 g-7 | coin-register p0.7 g-8 d0.15"])

# The Newlyweds: a dead bride and groom tied together by a rope. Torn silk, a sob that becomes a laugh, a dry cough.

sound("NewlywedsVoice", -25, "Voices", "Near", "The bride is near, now and then", "A sob that turns into a laugh", every=1.5,
      a=["widow-weep@3.39+1.1 p0.96 f0.2 | giggle-f@2.96+0.42 g-2 d1.05 | giggle-f@4.33+0.4 p1.15 g-1 d1.45 f0.15", "widow-weep@16.6+1.2 f0.25 | giggle-f@5.56+0.37 p1.3 g-2 d1.15 | giggle-f@2.96+0.42 p1.1 d1.45 f0.15",
         "widow-weep@10.2+1.49 p0.95 f0.3"])
sound("NewlywedsStep", -30, "EnemySteps", "Near", "The bride walks, or dances", "A light foot, silk drags", every=0.12,
      a=["levan-fs-concrete-crouch-n-02 p1.15 f0.12 | soundbits-cloth-leather-fight-174 p1.25 g-7 f0.15", "levan-fs-concrete-crouch-n-05 p1.15 f0.12 | cotton-rip-74#3 p0.7 l3500 g-11",
         "levan-fs-concrete-crouch-n-02 p1.25 f0.12 | soundbits-cloth-leather-fight-174 p1.45 g-8 f0.15"])
sound("NewlywedsWindup", -21, "Warnings", "Far", "The bride draws herself up", "A sharp breath, silk pulled tight", every=0.15,
      a=["gasp-quick-f p0.92 | cotton-rip-92@1.51+0.8 p0.75 rev i0.2 g-6 f0.1", "widow-weep@15.09+0.7 p1.1 i0.1 f0.1 | effectswor-jacket-biker-file-3-takes-7@2.62+0.8 p1.1 g-5 i0.25 f0.1"])
sound("NewlywedsAttack", -18, "Hazards", "Near", "The bride lashes the rope or throws him", "Silk tears, the rope whips, she laughs",
      a=["soundbits-swoosh-rope-whip-075 p0.95 | cotton-rip-74#1 g-3 | evil-laugh-f@0.13+0.9 p1.08 g-4 d0.12 f0.25", "soundbits-swoosh-rope-whip-075 p1.05 | cotton-rip-74#2 g-3 | cackle-f@0.44+0.9 p1.05 g-4 d0.12 f0.25"])
sound("NewlywedsHurt", -21, "Voices", "Near", "The bride is hit", "A choked cry, cloth rips", every=0.5,
      a=["emma-pain p0.9 f0.1 | cotton-rip-13 g-7", "emma-choke@1.47+0.47 p0.9 f0.1 | cotton-rip-92#1 g-7", "cough-f#2 p0.95 | cotton-rip-92#2 g-8"])
sound("NewlywedsDeath", -15, "Deaths", "Far", "The bride dies", "A sob, one last small laugh, the rope goes slack", every=0.08,
      a=["widow-weep@0.17+2.2 p0.9 f0.6 | giggle-f@4.33+0.4 p0.9 g-3 d1.9 | bw-rope-hang@6.1+1.2 g-7 d1.6 f0.4 | cotton-rip-92#4 p0.7 g-9 d0.3 f0.6 | bodyfall p1.1 g-5 d2.2"])
sound("BossRoar_Newlyweds", -11.5, "Important", "Boss", "The couple wakes", "Her weeping breaks into a shriek of laughter, silk tears, he coughs", every=1.0,
      a=["widow-weep@5.6+1.2 f0.2 | evil-laugh-f@0.13+2.4 p0.95 d0.9 f0.4 | fem-shriek@0.5+1.6 p0.9 g-6 d0.9 f0.5 | cotton-rip-92#4 p0.7 g-7 d0.9 f0.6 | cough-f#1 p0.62 g-5 d2.6"])
sound("NewlywedGroomVoice", -26, "Voices", "Near", "The groom is near, now and then", "A dry cough from a broken throat, the rope creaks", every=1.5,
      a=["cough-f#1 p0.64 l4000 | cough-f#2 p0.6 l4000 g-3 d1.2 | bw-rope-hang@4.4+1.4 p0.9 g-12 f0.3", "cough-f#2 p0.68 l4000 | pulley-creak#2 p0.8 g-10 d0.4",
         "muffled-gasp@1.2+1.3 p0.75 l3000 f0.2 | cough-f#2 p0.62 l4000 d1.1"])
sound("NewlywedGroomStep", -29, "EnemySteps", "Near", "The groom walks, or dances", "A stiff shoe that scrapes", every=0.12,
      a=["levan-fs-concrete-crouch-n-02 p0.85 f0.15 | pulley-creak#7 p1.2 g-12", "levan-fs-concrete-crouch-n-05 p0.85 f0.15 | pulley-creak#8 p1.2 g-12",
         "levan-fs-concrete-crouch-n-02 p0.78 f0.15 | soundbits-cloth-leather-fight-174 p0.8 g-10 f0.15"])
sound("NewlywedGroomWindup", -21, "Warnings", "Far", "The groom gathers himself", "A rattling breath, the rope strains", every=0.15,
      a=["muffled-gasp@0.1+0.73 p0.7 i0.15 | pulley-creak#1 p0.85 g-4 f0.15", "grunt-gasp@12.1+0.46 p0.7 i0.05 | pulley-creak#8 p0.85 g-4 f0.15"])
sound("NewlywedGroomAttack", -18, "Hazards", "Near", "The groom pulls the rope or throws her", "Rope hauled hard, a hoarse grunt",
      a=["soundbits-swoosh-rope-whip-075 p0.75 | pulley-creak#3 g-3 d0.15 | 344-grunts-16 p0.7 g-3", "soundbits-swoosh-rope-whip-075 p0.82 | pulley-creak#1 p1.1 g-3 d0.15 | bottle-grunt-pain-male-10-library-004 p0.7 g-3"])
sound("NewlywedGroomHurt", -21, "Voices", "Near", "The groom is hit", "A cough knocked out of him", every=0.5,
      a=["cough-f#2 p0.7 l4500 | the-deep-punch-02 g-9", "cough-f@0+0.35 p0.68 l4500 f0.08", "emma-choke@3.29+0.66 p0.6 f0.15"])
sound("NewlywedGroomDeath", -16, "Deaths", "Far", "The groom dies", "Two dry coughs, the rope creaks, he drops", every=0.08,
      a=["cough-f#1 p0.6 l3800 | cough-f#2 p0.52 l3500 g-3 d0.95 | pulley-creak#2 p0.6 g-5 d1.4 | bodyfall p0.95 g-3 d1.8"])

# The Lamplighter: a tall man with his head in a street lamp, who drinks the light. Glass, gas, a hiss, swallowing.

sound("LamplighterEats", -15, "Important", "Boss", "He drinks the flame of a lamp for 2.4 seconds. From 1.6 seconds on a blow makes him choke", "Gas sucked in through glass, rising, then one huge swallow that says now", every=1.0,
      a=["rdgsfx002-hisses-16@0.52+1.28 rev p0.8 i0.4 f0.08 | sound-water-pouring-02@0.5+1.12 rev p0.7 l3500 g-6 i0.5 f0.08 | raconteur-glass-tall-narrow-tone-rubbing-music@2+1.44 p0.9 g-7 i1.1 f0.06 | eiravaein-sipping-slurp-swallow-mouthclicks-al@0.29+0.77 p0.62 d1.6 g4 f0.15 | under-bubbles#1 p0.7 d1.75 g-3 | thelibrary-libraryby-mtc-glass-ticks-25 p0.7 d1.6 g-4"])
sound("LamplighterChokes", -13, "Important", "Boss", "He is struck while he swallows and the flame goes down the wrong way", "Glass cracks, a strangled cough, the flame sputters out of him", every=1.0,
      a=["bluezoneco-0274-impact-break-002 p0.8 | cough-f#1 p0.55 d0.08 | emma-choke@1.47+0.47 p0.6 d0.55 g-2 | cough-f#2 p0.5 d1.15 g-2 | soundrange-torch-whoosh-20 p0.7 d0.15 g-5 | articulate-chemical-acid-sizzle-burn-short-02 p0.8 d0.4 g-9 f0.6"])
sound("LamplighterFades", -18, "Important", "Boss", "He goes out and is one with the dark", "A flame drawn backwards into nothing, a last hiss", every=1.0,
      a=["soundrange-torch-whoosh-20 rev p0.65 i0.1 | rdgsfx002-hisses-11 p0.7 d0.5 g-4 f0.8 | fox-03@0.3+1.4 p0.6 g-9 i0.3 f0.6"])
sound("LamplighterBelches", -12.5, "Important", "Boss", "All three lamps are cold and he brings everything up in a wave", "A monstrous wet belch, gas catches, the lamp glass rings", every=1.0,
      a=["burp-airy@3.51+1.8 p0.62 f0.6 | stefano-deep-explosion-02@0+2.2 p0.9 g-4 d0.12 f1.2 | soundrange-torch-whoosh-20 p0.55 g-3 | chris-smash-medium-impact-lots-large p0.75 g-9 d0.15"])
sound("LampLit", -17, "Important", None, "The player lights a cold lamp again", "A match, a warm breath of flame, the glass rings softly", every=0.5,
      a=["match-ignite@0+1.4 f0.5 | soundrange-torch-whoosh-20 g-3 d0.2 | prismo-bowl-strike-sustain-d-02@0.06+1.6 p1.5 g-9 d0.2 f1.2"])
sound("LampOut", -18, "Important", None, "A lamp has been eaten and stands cold", "A wick pinched, a short sizzle, cold glass ticks", every=0.5,
      a=["soundrange-torch-whoosh-20 rev p1.1 f0.04 | articulate-chemical-acid-sizzle-burn-short-02@0+0.9 p0.9 g-4 d0.3 f0.6 | thelibrary-libraryby-mtc-glass-ticks-25 p0.6 g-5 d0.6"])
sound("BossRoar_Lamplighter", -11.5, "Important", "Boss", "The Lamplighter attacks", "The lamp on his shoulders rattles, gas roars up in it and hisses with a voice", every=1.0,
      a=["chris-medium-impact-large-amount-clinking-piec#1 p0.7 g-5 | airborne-exhale-ghost-evil-hostile-snarl-1@0+2.6 p0.7 f0.7 | rdgsfx002-hisses-16@0.52+2.5 p0.65 g-3 d0.15 f0.8 | gregor-impacts-large-ignition-03@0+2.2 p0.75 g-5 d0.1 f1 | raconteur-glass-tall-narrow-tone-rubbing-music@4+2.4 p0.6 g-9 i0.3 f1"])
sound("LamplighterVoice", -25, "Voices", "Near", "The Lamplighter is near, now and then", "Gas breathing in a glass box, a small tick of the pane", every=1.5,
      a=["rdgsfx002-hisses-16@0.6+1.3 p0.6 i0.3 f0.5 | thelibrary-libraryby-mtc-glass-ticks-25 p0.7 d0.5 g-6 | mask-breath@0+1.3 p0.75 g-8 l2500 f0.3", "rdgsfx002-hisses-11@0.2+1.2 p0.65 i0.25 f0.4 | thelibrary-libraryby-mtc-glass-ticks-25 p0.55 g-5 | thelibrary-libraryby-mtc-glass-ticks-25 p0.8 g-8 d0.35",
         "mask-breath@1.4+1.4 p0.65 l3000 i0.2 f0.5 | raconteur-glass-tall-narrow-tone-rubbing-music@6+1.4 p0.7 g-11 i0.5 f0.6"])
sound("LamplighterStep", -25, "EnemySteps", "Near", "The Lamplighter walks", "A long thin leg on stone, the lantern rattles", every=0.12,
      a=["levan-fs-concrete-crouch-n-02 p0.75 f0.15 | thelibrary-libraryby-mtc-glass-ticks-25 p0.65 g-6 d0.03", "levan-fs-concrete-crouch-n-05 p0.75 f0.15 | thelibrary-libraryby-mtc-glass-ticks-25 p0.8 g-7 d0.05",
         "levan-fs-concrete-crouch-n-02 p0.68 f0.15 | bluezoneco-0277-cartridge-case-handling-018 p0.6 g-9 d0.03"])
sound("LamplighterWindup", -21, "Warnings", "Far", "The Lamplighter draws back to strike", "Air sucked into the lamp, glass strains", every=0.15,
      a=["rdgsfx002-hisses-11@0.2+0.8 rev p0.85 i0.2 f0.05 | pulley-creak#2 p1.3 g-9", "rdgsfx002-hisses-16@0.52+0.9 rev p0.9 i0.25 f0.05 | pulley-creak#7 p1.2 g-9"])
sound("LamplighterAttack", -17, "Hazards", "Near", "The Lamplighter strikes with pole or snuffer", "A long iron pole through the air, the lantern clanks, a puff of gas",
      a=["soundholde-slow-long-swings-stereo-ortf-8040#5 p0.9 | mechanical-chain-metal-drop-on-floor-vs-02 p1.15 g-6 d0.08 f0.3 | soundrange-torch-whoosh-20 p1.1 g-5",
         "soundholde-slow-long-swings-stereo-ortf-8040#8 p0.9 | mechanical-chain-metal-drop-on-floor-vs-02 p1.3 g-7 d0.1 f0.3 | soundrange-torch-whoosh-20 p0.9 g-5"])
sound("LamplighterHurt", -20, "Voices", "Near", "The Lamplighter is hit", "A pane cracks, gas spits out", every=0.5,
      a=["bluezoneco-0274-impact-break-small-014 p0.75 | rdgsfx002-hisses-11@0.2+0.5 p1.1 g-4 f0.25", "bluezoneco-0274-impact-break-small-014 p0.6 | articulate-grumble-02@0+0.6 p1.2 g-3 f0.2",
         "chris-medium-impact-large-amount-clinking-piec#1 p0.9 f0.4 | rdgsfx002-hisses-16@0.52+0.5 p1.2 g-5 f0.25"])
sound("LamplighterDeath", -14, "Deaths", "Far", "The Lamplighter dies", "The lamp bursts, the last gas sighs out, glass rains, he falls", every=0.08,
      a=["chris-bottle-break-smash-messy#1 p0.65 | airborne-plate-thick-break-topple-schoeps p0.85 g-4 d0.1 | rdgsfx002-hisses-16@0.52+2.5 p0.55 g-3 d0.25 f1.6 | bluezoneco-0274-impact-break-falling-debris-00 p0.8 g-7 d0.9 | bodyfall p0.9 g-4 d1.1"])

# The Choir: three heads on one robe with organ pipes between them. The three notes are three voices of one choir in one hall:
# low men at C3 (131 Hz), middle men high in their voices at E flat 4 (311 Hz), women at G5 (784 Hz). Three singers each, and the
# same two quiet late copies as the echo of the hall.

sound("ChoirNote1", -14, "Important", "Boss", "The first head sings its note, once in the song and once more in the finale", "Low: men hum a dark open note",
      a=["sung-bass-a@0.56+1.1 p0.976 i0.02 f0.35 | sung-bass-b@0.42+1.1 p0.991 d0.015 g-2 i0.03 f0.35 | sung-tenor-a@0.66+1.1 p0.983 d0.03 g-3 i0.04 f0.35 | sung-bass-a@0.56+1.1 p0.976 d0.11 g-15 l1500 f0.5 | sung-bass-b@0.42+1.1 p0.991 d0.21 g-20 l1200 f0.6"])
sound("ChoirNote2", -14, "Important", "Boss", "The second head sings its note, once in the song and once more in the finale", "Middle: a strained, reedy tenor, more than an octave up",
      a=["sung-tenor-a@7.4+1.0 p0.881 i0.02 f0.35 | sung-tenor-b@6.95+1.0 p0.889 d0.015 g-2 i0.03 f0.35 | sung-bass-a@9.15+1.0 p0.881 d0.03 g-3 i0.04 f0.35 | sung-tenor-a@7.4+1.0 p0.881 d0.11 g-15 l2000 f0.5 | sung-tenor-b@6.95+1.0 p0.889 d0.21 g-20 l1600 f0.6"])
sound("ChoirNote3", -14, "Important", "Boss", "The third head sings its note, once in the song and once more in the finale", "High: women, thin and clear, far above the others",
      a=["sung-soprano-a@7.75+1.25 p1.12 i0.02 f0.35 | sung-soprano-b@9.05+1.25 p1.103 d0.015 g-2 i0.03 f0.35 | sung-soprano-c@4.9+1.25 p1.103 d0.03 g-4 i0.04 f0.35 | sung-soprano-a@7.75+1.25 p1.12 d0.11 g-15 l3000 f0.5 | sung-soprano-b@9.05+1.25 p1.103 d0.21 g-20 l2500 f0.6"])
sound("ChoirSilenced", -14, "Important", "Boss", "The right head is struck and falls silent", "A throat cut in mid note: wet steel, a gurgle, nothing", every=0.3,
      a=["timothy-slash-remove-from-flesh-medium-14 | sung-tenor-b@3.6+0.25 p0.8 g-4 f0.04 | emma-choke@3.29+0.66 p0.75 d0.18 g-2 f0.15 | mattia-impact-slime-various-16 p0.8 g-7 d0.05"])
sound("ChoirWrongNote", -13, "Important", "Boss", "A wrong head is struck and the tune begins anew", "All three shout notes that grate against each other, then break off", every=0.5,
      a=["sung-tenor-a@7.35+0.6 p0.84 f0.12 | sung-tenor-b@6.9+0.6 p0.891 f0.12 | sung-soprano-b@9+0.75 p0.94 g-2 f0.12 | sung-bass-a@4.6+0.6 p0.944 g-2 f0.12 | double-weapon-impact-parry-01 p0.6 g-6"])
sound("ChoirBreaks", -12, "Important", "Boss", "All three notes are answered and the song breaks", "Three voices slide down into screams, organ pipes crash, flesh tears", every=1.0,
      a=["sung-soprano-b@9+1.9 p1.05 s0.55 f0.7 | sung-tenor-a@7.35+1.7 p0.86 s0.5 f0.7 | sung-bass-a@0.6+1.7 s0.5 f0.7 | fem-shriek@0.5+1.4 p0.85 g-5 f0.5 | bluezone-0251-large-tank-01-03@0+2.6 p1.1 g-4 f1.4 | mechanical-chain-metal-drop-on-floor-vs-02 p0.65 g-6 d0.25 | rdgsfx007-humanoid-guts-04@0.3+1 p0.85 g-7 d0.1"])
sound("BossRoar_Choir", -11.5, "Important", "Boss", "The Choir attacks", "Three mouths open at once: a wrong swelling chord over a dead gong", every=1.0,
      a=["sung-bass-a@0.5+2.2 p0.92 i0.4 f0.8 | sung-tenor-b@3.5+2.2 p0.9 i0.6 f0.8 | sung-soprano-a@4.1+2.4 p1.06 g-2 i0.9 f0.8 | pot-gong@0+3 p0.6 g-6 f1.6 | creature-f@0+1.8 p0.7 g-7 d0.8 f0.6 | ghost-breath-f@2.6+1.6 rev p0.8 g-9 i0.4"])
sound("ChoirVoice", -26, "Voices", "Near", "The Choir is near, now and then. Never a note, so that it is not taken for the song", "Three throats breathe and whisper over each other", every=1.5,
      a=["articulate-male-whisper-breathe-language-short p0.8 f0.4 | ghost-breath-f@4.5+1.4 p0.9 g-5 d0.3 f0.4 | mask-breath@0+1.4 p0.7 g-6 d0.6 f0.3", "articulate-male-whisper-breathe-language-short p1.15 f0.4 | airborne-exhale-ghost-evil-hostile-snarl-1@0+1.6 p0.8 g-5 d0.4 f0.5",
         "ghost-breath-f@2.6+1.6 p0.75 f0.5 | mask-breath@1.4+1.3 p0.9 g-4 d0.35 f0.3 | articulate-male-whisper-breathe-language-short p0.65 g-3 d0.8 f0.3"])
sound("ChoirStep", -25, "EnemySteps", "Near", "The Choir walks in its one robe", "A heavy robe dragged, a soft thud under it", every=0.12,
      a=["baxter-10-hit-deep-thud@0+0.4 p1.3 l900 f0.2 | soundbits-cloth-leather-fight-174 p0.75 g-3 f0.25", "baxter-10-hit-deep-thud@0+0.4 p1.45 l900 f0.2 | soundbits-cloth-leather-fight-174 p0.9 g-3 f0.25",
         "levan-fs-concrete-crouch-n-02 p0.7 f0.15 | effectswor-jacket-biker-file-3-takes-7@2.62+0.5 p0.75 g-4 f0.2"])
sound("ChoirWindup", -20, "Warnings", "Far", "The Choir breathes in", "Three sharp gasps at once", every=0.15,
      a=["grunt-gasp@10.3+0.6 p0.75 i0.08 | gasp-quick-f p0.85 g-2 d0.04 | muffled-gasp@0.1+0.73 p0.9 g-3 i0.1", "grunt-gasp@18+0.8 p0.85 i0.1 f0.15 | gasp-quick-f p0.7 g-2 | muffled-gasp@1.2+0.7 p1.0 g-3 i0.1 f0.15"])
sound("ChoirAttack", -17, "Hazards", "Near", "The Choir screams", "A man, a woman and something worse shriek together",
      a=["warrior-scream-f p0.85 | 344-scream-war-cry-fight-shout-3@0+0.9 p0.7 g-2 f0.2 | alien-scream@0.2+1.0 p0.8 g-7 i0.05 f0.4", "ashley-grunt p0.75 | soundbits-male-grunt-shout-317 p0.65 g-2 | creature-f@0+1.0 p0.9 g-5 f0.35"])
sound("ChoirHurt", -20, "Voices", "Near", "The Choir is hit", "Three cries of pain, not quite together", every=0.5,
      a=["emma-pain p0.8 f0.1 | 344-grunts-16 p0.8 g-2 d0.05", "articulate-man-pain-hurt-grunt-big-03 p0.75 f0.1 | gasp-quick-f p1.0 g-3 d0.08", "fem-agony p0.85 f0.25 | bottle-grunt-pain-male-10-library-004 p0.75 g-2 d0.04"])
sound("ChoirDeath", -14, "Deaths", "Far", "The Choir dies", "Its chord sags and slows into silence, the robe falls", every=0.08,
      a=["sung-soprano-a@4.1+2.2 p0.9 s0.4 f1.2 | sung-tenor-a@3.9+2.2 p0.85 s0.4 g-1 d0.25 f1.2 | sung-bass-b@2.75+2 p0.8 s0.4 d0.5 f1.2 | emma-choke@1.47+0.47 p0.7 g-6 d1.6 | bodyfall p0.8 g-3 d2.2"])

# The Huntsman: a rider who wears his dead horse, under a stag's skull. A horn, iron traps, hooves.

sound("HuntsmanHorn", -13, "Important", "Boss", "He blows his horn and the hounds run, or come back", "A hunting horn, two notes that climb, rough and far carrying", every=1.0,
      a=["hunting-horn@0.55+0.75 p0.84 f0.12 | hunting-horn@5.7+1.15 p0.84 d0.6 g2 f0.35 | hunting-horn@0.55+1.2 p0.42 g-10 d0.6 f0.5 | hunting-horn@5.7+1.15 p0.84 d0.85 g-15 l1500 f0.5"])
sound("HuntsmanCaught", -13, "Important", "Boss", "He rides into his own trap and hangs in it. The trap itself snaps at the same moment", "The dead horse screams, chain yanks tight, bone gives", every=1.0,
      a=["horse-whinny@0.28+1.6 p0.75 f0.4 | axe-chains#5 p0.75 g-5 | mattia-leeks-break-bone-crack-body-arm-13 p0.75 g-3 d0.06 | stag-roar@39.9+1.5 p0.8 g-2 d0.25 f0.5"])
sound("HuntsmanTorn", -13, "Important", "Boss", "He is torn out of the trap, and not all of him", "Meat and bone tear away, a shriek of stag and horse", every=1.0,
      a=["timothy-bone-break-flesh-tear-soft-5 p0.85 | sound-attack-flesh-rip-01 g-1 d0.05 | 344-skin-peel-04@0.99+1.0 p0.8 g-4 d0.1 f0.3 | stag-roar@12.5+1.6 p0.95 g-1 d0.15 f0.5 | horse-whinny@2.86+1.4 p0.7 g-6 d0.25 f0.4 | timothy-impact-blood-squirt-wet-medium-104 g-6 d0.3"])
sound("TrapLands", -20, "Hazards", "Near", "A thrown jaw trap lands and lies open. Up to three at once", "Heavy iron hits the ground, a chain settles, a spring clicks", every=0.15,
      a=["smartsound-impact-metal-short-slam-03 p0.7 l3500 f0.4 | soundopoli-chain-movement-on-variety-001#2 g-5 d0.04 f0.2 | thelibrary-hotel-door-metal-deadbolt-unlock-02@0+0.5 p0.8 g-6 d0.2 f0.1",
         "mechanical-chain-metal-drop-on-floor-vs-02 p0.75 | soundrange-boulder-impact-on-stones-14@0+0.4 p1.1 g-6 f0.2 | thelibrary-hotel-door-metal-deadbolt-unlock-02@0+0.5 p0.9 g-6 d0.18 f0.1"])
sound("TrapSnaps", -14, "Hazards", "Near", "The jaws of a trap shut, on the player, a hound or the Huntsman", "A savage iron clap with a crunch in it", every=0.08,
      a=["double-weapon-impact-parry-01 p0.6 | double-sawblade-drop p0.9 g-4 f0.3 | timothy-bone-break-wet-juicy-hard-2 g-5 d0.015", "smartsound-sword-hit-metal-02 p0.6 | smartsound-impact-metal-short-slam-03 p0.9 g-2 f0.4 | timothy-flesh-bone-crunch-hard-5@0+0.5 g-5 d0.015 f0.15"])
sound("BossRoar_Huntsman", -11.5, "Important", "Boss", "The Huntsman begins the hunt", "A rutting stag bellows out of a bare skull, the dead horse answers", every=1.0,
      a=["stag-roar@0.55+2.6 p0.72 f0.7 | horse-whinny@0.28+1.8 p0.6 g-7 d0.5 f0.6 | horse-snort#5 p0.75 g-5 | axe-chains#6 p0.75 g-9"])
sound("HuntsmanVoice", -25, "Voices", "Near", "The Huntsman is near, now and then", "The horse he wears snorts, a low grunt from the skull", every=1.5,
      a=["horse-snort#1 p0.75 f0.2 | stag-roar@50+0.8 p0.65 g-6 d0.35 f0.3", "horse-snort#3 p0.7 f0.2 | wood-rattle-27 p0.7 g-12 d0.2", "stag-roar@55.1+1.1 p0.7 i0.1 f0.4 | soundopoli-chain-movement-on-variety-001#8 g-12"])
sound("HuntsmanStep", -23, "EnemySteps", "Near", "The Huntsman walks and rides", "A shod hoof on stone, iron and bone shift", every=0.1,
      a=["horse-walk-stone#2 p0.8 | baxter-10-hit-deep-thud@0+0.4 p1.4 l900 g-5 f0.2 | wood-rattle-10 p0.75 g-13 d0.05", "horse-walk-stone#9 p0.8 | baxter-10-hit-deep-thud@0+0.4 p1.55 l900 g-5 f0.2 | soundopoli-chain-movement-on-variety-001#5 g-12 d0.03 f0.2",
         "horse-walk-stone#16 p0.75 | baxter-10-hit-deep-thud@0+0.4 p1.3 l900 g-5 f0.2 | wood-rattle-27 p0.8 g-13 d0.04"])
sound("HuntsmanWindup", -21, "Warnings", "Far", "The Huntsman gathers himself", "A snort, leather strains", every=0.15,
      a=["horse-snort#2 p0.9 | effectswor-jacket-biker-file-3-takes-7@2.62+0.8 p0.8 g-6 i0.2 f0.1", "horse-snort#4 p0.85 | pulley-creak#8 p0.85 g-6 f0.15"])
sound("HuntsmanAttack", -17, "Hazards", "Near", "The Huntsman charges, sweeps or throws", "Hooves drum, the spear cuts the air, a hoarse shout",
      a=["horse-gallop@25+1.0 p0.85 f0.3 | soundholde-slow-long-swings-stereo-ortf-8040#9 p0.85 g-2 | gamemaster-voice-male-b-battle-shout-short-09 p0.7 g-4", "horse-gallop@6+1.0 p0.85 f0.3 | soundholde-slow-long-swings-stereo-ortf-8040#6 p0.85 g-2 | soundbits-male-grunt-shout-317 p0.65 g-4"])
sound("HuntsmanHurt", -20, "Voices", "Near", "The Huntsman is hit", "A short bellow out of the skull, bone knocks", every=0.5,
      a=["stag-roar@0.6+0.6 p0.85 f0.2 | the-stick-hit-13-wild p0.7 g-9", "stag-roar@39.9+0.6 p0.9 f0.2 | horse-snort#3 g-8", "stag-roar@12.55+0.55 p0.8 f0.2 | the-hit-11 p0.65 g-8"])
sound("HuntsmanDeath", -14, "Deaths", "Far", "The Huntsman dies with his horse", "One long sinking bellow, the horse screams, the weight of both comes down", every=0.08,
      a=["stag-roar@39.85+2.4 p0.72 s0.3 f1 | horse-whinny@6.5+1.3 p0.65 g-5 d0.5 f0.5 | bodyfall p0.65 g-2 d1.9 | baxter-10-hit-deep-thud@0+1.2 g-6 d1.9 f0.7 | mechanical-chain-metal-drop-on-floor-vs-02 p0.8 g-7 d2.1 | horse-snort#5 p0.6 g-7 d2.4"])

# His hounds. The hounds of the land have no sounds of their own, so these are cut from the dogs of the Thorn Wolf, without thorns.

sound("HuntHoundVoice", -28, "Voices", "Near", "A hound of the hunt is near, now and then", "A low growl", every=1.5,
      a=["bw-dog-growl@7.35+0.75 p0.88 f0.15", "bw-mutt-growl#1 p0.85 f0.15"])
sound("HuntHoundStep", -30, "EnemySteps", "Near", "A hound runs", "Quick paws", every=0.1,
      a=["bw-step-needles-186 p1.0 | levan-fs-concrete-crouch-n-05 p1.0 l900 g-3 f0.1", "bw-step-needles-186 p1.15 | levan-fs-concrete-crouch-n-02 p1.05 l900 g-3 f0.1", "bw-step-needles-186 p1.3 | levan-fs-concrete-crouch-n-05 p1.15 l900 g-3 f0.1"])
sound("HuntHoundWindup", -21, "Warnings", "Far", "A hound crouches before it pounces", "A snarl that rises", every=0.15,
      a=["bw-dog-snarl@3.87+0.75 p0.92 i0.05 f0.12", "bw-dog-snarl@5.03+0.75 p0.92 i0.05 f0.12"])
sound("HuntHoundAttack", -18, "Hazards", "Near", "A hound pounces", "A savage bark, a body through the air",
      a=["bw-dog-fight@1.8+0.72 p0.95 f0.2 | soundbits-cloth-leather-fight-174 p1.1 g-7", "bw-dog-fight@10.35+0.7 p0.95 f0.15 | soundbits-cloth-leather-fight-174 p1.3 g-7"])
sound("HuntHoundHurt", -20, "Voices", "Near", "A hound is hit", "A sharp yelp", every=0.45,
      a=["bw-dog-whimper-a#1 p0.92", "bw-dog-whimper-a@1.46+0.28 p0.92", "bw-dog-whimper-b@1.12+0.42 p0.95"])
sound("HuntHoundDeath", -17, "Deaths", "Far", "A hound dies", "A last whine, then the body", every=0.08,
      a=["bw-dog-whimper-b@3.17+1.05 p0.88 f0.3 | red-feet-mid-mono-med-impact-02 g-4 d0.55", "bw-dog-whimper-b@1.1+0.5 p0.78 f0.2 | bw-dog-growl@8.3+0.5 p0.75 g-3 d0.35 | red-feet-mid-mono-med-impact-02 g-4 d0.65"])

# Blows: chains, finishers, dash strikes and the dodge. Source/RPG/Magic.

SWING = dict(group="Casts", space="Near", every=0.05)
sound("SwingLight", -24, when="A quick cut of a dagger goes through the air", feel="Thin and fast steel", **SWING,
      a=["knife-whoosh | soundholde-tshirt-fast-short-swings-stereo-ort#2 g-5", "swing-high | timothy-metal-knife-swing-17 g-4",
         "knife-swing4 | soundholde-tshirt-fast-short-swings-stereo-ort#5 g-5", "knife-swing5@0.28+0.35 f0.1 | soundholde-tshirt-fast-short-swings-stereo-ort#8 g-5"])
sound("SwingMedium", -21.5, when="A one handed or wide blow goes through the air", feel="A blade that pushes air", **SWING,
      a=["david-swsh-swing-3-large-03 | soundholde-tshirt-fast-short-swings-stereo-ort#3 g-4", "david-melee-pack-96-khz-stereo-normal-39 | soundholde-slow-long-swings-stereo-ortf-8040#3 g-5 p1.1",
         "bluezone-0261-tool-axe-whoosh-impact-003@0+0.3 p1.1 f0.12 | soundholde-tshirt-fast-short-swings-stereo-ort#9 g-4"])
sound("SwingHeavy", -19, when="A heavy blow is swung with both hands", feel="Something large and heavy cuts the air", **SWING,
      a=["soundholde-slow-long-swings-stereo-ortf-8040#6 p0.8 | rock-ck-rope-whoosh-fast-light-01#3 g-4 p0.7", "swing-design p0.85 | soundholde-slow-long-swings-stereo-ortf-8040#12 g-4 p0.75",
         "swing-low@0+0.7 f0.25 | soundholde-slow-long-swings-stereo-ortf-8040#18 g-3 p0.8"])

sound("BlowHeavy", -17, "Hits", "Near", "A heavy blow of the hero lands, on flesh or on steel", "Weight: a dull blow that goes into the arm", every=0.08,
      a=["shapeforms-impact-low-thud-10 | soundbits-stab-punch-hit-136 g-4 | baxter-10-hit-deep-thud@0+0.35 g-5 f0.2", "the-deep-punch-02 p0.75 | baxter-10-hit-deep-thud@0+0.35 p1.15 g-4 f0.2",
         "shapeforms-impact-low-thud-10 p0.8 | coll-punch-02-b#1 g-4"])
sound("BladeFlesh", -20, "Gore", "Near", "Steel of the hero goes into flesh, over the common wet hit", "A slice that opens", every=0.06,
      a=["timothy-slash-remove-from-flesh-hard-1#1", "timothy-slash-remove-from-flesh-hard-1#2", "timothy-slash-remove-from-flesh-medium-14", "timothy-impact-in-to-flesh-removed-6"])
sound("BladeArmor", -20, "Hits", "Near", "Steel of the hero on plate", "An edge that strikes iron and slides", every=0.06,
      a=["smartsound-sword-hit-metal-02 f0.3 | shapeforms-impact-low-thud-10 g-6", "2496sounde-captain-shield-metal-hit-5@0.4+0.5 f0.25", "double-weapon-impact-parry-01 p0.9",
         "timothy-large-metal-knife-muted-ring-13 | double-plate-impact-hard-02 g-3"])

FINISHER = dict(group="Explosions", space="Near", every=0.25)
sound("FinisherGreatsword", -13, when="The third blow of the greatsword splits the ground", feel="Earth breaks and a great blade tolls like a bell", **FINISHER,
      a=["soundrange-boulder-impact-on-stones-14 p0.65 | game-01-horror-hammer-impact-huge#2 p0.75 g-2 | sword-ring@0+1.6 p0.55 g-7 f0.9",
         "bluezoneco-0278-crack-break-189@0+1.4 p0.75 f0.7 | game-01-horror-hammer-impact-huge#3 p0.7 g-2 | sword-ring@0+1.6 p0.5 g-7 f0.9"])
sound("FinisherSwordShield", -14, when="The long stab that ends the chain of sword and shield", feel="The shield rings, the point goes through", **FINISHER,
      a=["2496sounde-captain-shield-metal-hit-5@0.4+1.1 p0.8 f0.6 | sword-slide g-3 p1.15 | timothy-impact-in-to-flesh-removed-6 g-2 p0.85 d0.06",
         "2496sounde-captain-shield-metal-hit-5@0.4+1.1 p0.72 f0.6 | sword-slide g-3 p1.3 | timothy-slash-remove-from-flesh-hard-1#2 g-2 p0.85 d0.06"])
sound("FinisherDagger", -14, when="The dagger slips through somebody, the end of its chain", feel="A hiss, two shears of steel and a high ring", **FINISHER,
      a=["scissors-snip p0.85 | sword-ring@0+1.1 p1.5 g-2 f0.7 | timothy-slash-remove-from-flesh-hard-1#1 d0.1 | rock-ck-rope-whoosh-fast-light-01#2 g-3 p1.3",
         "scissors-snip p1.05 | sword-ring@0+1.1 p1.7 g-2 f0.7 | timothy-slash-remove-from-flesh-medium-14 d0.1 | rock-ck-rope-whoosh-fast-light-01#4 g-3 p1.4"])
sound("FinisherWand", -14, when="The third bolt of the wand, which bursts", feel="Power that lets go all at once, with a cold chime in it", **FINISHER,
      a=["cb-w-p-spell-19@0.2+0.9 p0.65 f0.4 | shapeforms-impact-low-thud-10 g-2 p0.8 | cb-enchanting-bells-4@0.5+1.3 g-8 f0.9",
         "cb-w-p-spell-19@0.2+0.9 p0.55 f0.4 | the-deep-punch-02 g-2 p0.7 | cb-enchanting-bells-4@12+1.3 g-8 f0.9"])
sound("DashStrike", -17, "Casts", "Near", "A blow out of a dash", "A rush of air that ends in steel", every=0.15,
      a=["rock-ck-rope-whoosh-fast-light-01#1 p0.85 | bluezone-0236-whoosh-021@0.35+0.7 g-3 f0.3 | timothy-metal-knife-swing-17 g-4 d0.14",
         "rock-ck-rope-whoosh-fast-light-01#5 p0.8 | bluezone-0236-whoosh-037@0.5+0.7 g-3 f0.3 | swing-high g-4 d0.14",
         "rock-ck-rope-whoosh-fast-light-01#6 p0.9 | bluezone-0236-whoosh-021@0.5+0.7 g-3 f0.3 | timothy-large-metal-knife-muted-ring-13 g-8 d0.14"])
sound("PerfectDodge", -16, "Important", None, "A blow is dodged at the last moment and time slows down", "The world draws in its breath: a swell backwards, then one deep heartbeat", every=0.4,
      a=["prismo-bowl-strike-sustain-d-02@0.1+0.75 rev i0.5 f0.04 l6000 | airborne-pulse-throb-steady-accelerate-panic-f#6 l350 g2 d0.6 | soundholde-slow-long-swings-stereo-ortf-8040#4 p0.45 g-7",
         "prismo-bowl-strike-sustain-d-02@0.1+0.75 p1.19 rev i0.5 f0.04 l6000 | airborne-pulse-throb-steady-accelerate-panic-f#6 l350 p0.9 g2 d0.6 | soundholde-slow-long-swings-stereo-ortf-8040#8 p0.45 g-7"])
sound("RecoilRoll", -21, "Casts", "Near", "The mage is thrown back by his own blow and rolls", "Cloth, leather and earth: a body that tumbles and stands", every=0.3,
      a=["soundbits-cloth-leather-fight-174 | bw-steps-leaves@0.2+0.5 g-5 f0.15 | double-leather-rustle-03 g-3 d0.22", "double-leather-rustle-03 | bw-step-needles-113 g-4 d0.18 | soundbits-cloth-leather-fight-174 p0.85 g-4 d0.25",
         "soundbits-cloth-leather-fight-174 p1.15 | bw-step-needles-186 g-4 d0.2 | bw-steps-leaves@7.62+0.4 g-5 f0.12 d0.3"])

# The living world: what the scenery says when it is struck, falls, burns or freezes. Source/RPG/World/RPGSceneryComponent.cpp.

sound("LeafShake", -24, "Impacts", "Near", "A blow shakes a bush or a tree", "Dry leaves and needles that rustle and settle", every=0.15,
      a=["bw-leaf-impact", "bw-branch-texture@0+0.9 f0.35", "bluezoneco-branch-leaf-foliage-impact-short-01"])
sound("HitWood", -20, "Impacts", "Near", "A blow lands on a trunk, a crate or a fence", "A blunt knock into wood", every=0.1,
      a=["bw-wood-attack@0+0.4 f0.2", "wood-drops-20 p0.85 | the-deep-punch-02 g-6", "fence-thud#1 | shapeforms-impact-low-thud-10 g-6"])
sound("HitStone", -20, "Impacts", "Near", "A blow lands on stone", "A hard clack and grit", every=0.1,
      a=["soundrange-boulder-impact-on-stones-14@0+0.4 p1.35 f0.2", "flysound-ic-0151-big-chisel-hit-debris-06@0.1+0.55 f0.3", "bw-stones-debris#1 f0.3 | the-deep-punch-02 g-4"])
sound("TreeFall", -17, "Explosions", "Near", "A tree cracks and tips over", "The trunk splits, groans and the crown rushes down", every=0.3,
      a=["bw-tree-crack-fall@2.15+1.5 f0.5 | lumber-tree-fall@6.2+1.4 g-5 i0.6 f0.3", "bw-tree-crack-fall@1.9+1.6 p0.85 f0.5 | srangers-tree-falling@6.6+1.5 g-5 i0.6 f0.3",
         "bw-tree-crack-fall@2.2+1.4 p1.15 f0.5 | bw-wood-creaking@0.3+1.3 g-6 f0.4 | lumber-tree-fall@6.4+1.2 g-6 i0.5 f0.3"])
sound("TreeLandSmall", -16, "Explosions", "Near", "A small tree hits the ground", "A trunk and a bundle of branches strike earth", every=0.2,
      a=["fence-thud@0.9+1.2 p0.7 f0.5 | bw-leaf-impact g-3 | shapeforms-impact-low-thud-10 g-3", "bw-wood-attack p0.7 | bw-log-debris g-3 f0.4 | bw-branch-texture@0+0.9 g-5 f0.4"])
sound("TreeLandLarge", -13, "Explosions", "Near", "A great tree hits the ground", "The ground jumps, branches burst and settle", every=0.3,
      a=["lumber-tree-fall@7.5+2.4 f1.2 | baxter-03-hit-big-drum@0+1.2 g-7 f0.6", "srangers-tree-falling@8.0+2.2 f1 | articulate-ground-impact-large-falling-rocks-v@0.05+1.5 g-9 f0.6 | baxter-03-hit-big-drum@0+1.2 p0.85 g-2 f0.6"])
sound("CrateTumble", -22, "Impacts", "Near", "A crate or barrel is knocked across the ground", "Hollow wood that rolls and clatters", every=0.12,
      a=["wood-drops-20 | plank-drop g-3 d0.22 | wood-rattle-10 g-5 d0.4", "wood-rattle-27 | fence-thud#2 g-3 d0.2", "fence-woodpile | wood-drops-20 p0.85 g-4 d0.3"])
sound("WoodBreak", -17, "Impacts", "Near", "A crate, barrel, cart or fence breaks", "Planks burst and fall", every=0.08,
      a=["fence-destruction@0.43+0.8 f0.3 | fence-woodpile@0.09+0.7 g-4 d0.06", "rock-wood-break-small@0.75+1.4 f0.5 | fence-panel g-3", "bw-wood-attack | fence-destruction p0.85 g-3 | bw-log-debris g-4 d0.1 f0.4"])
sound("StoneBreak", -17, "Impacts", "Near", "A grave stone or a piece of wall breaks", "Rock cracks and rubble falls", every=0.1,
      a=["soundrange-boulder-impact-on-stones-14 | bw-stones-debris#2 g-3", "flysound-ic-0151-big-chisel-hit-debris-06 p0.8 | bw-stones-debris#4 g-3 f0.4"])
sound("FireCatch", -20, "Impacts", "Near", "A tree, a bush or a crate catches fire", "A soft rush of flame and the first crackle", every=0.2,
      a=["gregor-impacts-large-ignition-03@0+1.2 l6000 f0.6 | bw-woodstove@2+1.2 g-3 f0.4", "soundrange-torch-whoosh-20 p0.75 | bw-woodstove@5+1.3 g-3 f0.4",
         "bluezone-0261-texture-fire-whoosh-003@0+1.1 p0.85 f0.4 | pole-low-intensity-with-crackling-mkh-8060@50+1.1 g-3 i0.1 f0.4"])
sound("TreeBurnLoop", -22, "Flights", "Far", "Something burns, looping, at most three at once", "A roaring, spitting fire of green and dry wood", loop=7.0, sound_class="Ambience",
      a=["pole-low-intensity-with-crackling-mkh-8060@12+9 p0.8 | bw-woodstove@4+9 p0.85 g-4"])
sound("FireDies", -24, "Impacts", "Near", "A fire goes out", "A last hiss and a few cracks", every=0.25,
      a=["articulate-chemical-acid-sizzle-burn-short-02 p0.75 l6000 f0.9 | bw-woodstove@8+1.6 g-6 f1.1", "articulate-chemical-acid-sizzle-burn-short-02 p0.6 l5000 f1 | bw-woodstove@10+1.6 g-6 f1.1"])
sound("IceCreep", -22, "Impacts", "Near", "Ice creeps over something", "Fine cracking that spreads and stiffens", every=0.15,
      a=["maze-burn-ice@0+1.1 p0.8 i0.03 f0.5 | mattia-ice-creak g-3", "mattia-ice-creak p0.75 | maze-burn-ice@1.5+1.1 g-4 f0.5", "mattia-ice-sheet p0.7 l8000 f0.5 | maze-burn-ice@3+1.0 g-6 f0.5"])
sound("IceShatter", -16, "Impacts", "Near", "Something frozen shatters", "Thick ice bursts into pieces that ring on the ground", every=0.08,
      a=["articulate-ice-whoosh-ice-bloc-debris-01@0.95+1.0 p1.15 f0.5 | maze-axe-ice g-2", "bluezoneco-0274-impact-break-falling-debris-00 | maze-debris-ice g-2 | mattia-ice-sheet g-4 f0.4",
         "gamemaster-bullet-impact-ice-06 | maze-axe-ice p0.8 | maze-debris-ice d0.1"])
sound("GrassCut", -26, "Impacts", "Near", "A blade cuts the grass", "A short dry swish and stalks that fall", every=0.2,
      a=["bw-step-needles-14@0.03+0.4 h300 f0.12 | scissors-snip p1.3 h600 g-9", "bw-step-needles-113 h300 f0.12 | knife-whoosh g-5", "bw-steps-leaves@7.62+0.4 h400 f0.12 | scissors-snip p1.5 h600 g-10"])

# The forge: the hammer, the quench and the finished heir. Source/RPG/Crafting.

sound("ForgeStrikeOne", -17, "Important", None, "The first hammer blow that sits", "Iron on the anvil, a clear short ring",
      a=["smithy-anvil#1 p0.92", "smithy-anvil#1 p0.96"])
sound("ForgeStrikeTwo", -16.5, "Important", None, "The second hammer blow that sits", "Brighter than the first",
      a=["smithy-anvil#2 | timothy-large-metal-knife-muted-ring-1 g-9", "smithy-anvil#2 p1.04 | timothy-large-metal-knife-muted-ring-1 g-9 p1.04"])
sound("ForgeStrikeThree", -16, "Important", None, "The third hammer blow that sits", "The brightest: the steel sings",
      a=["smithy-anvil#2 p1.14 | sword-ring@0+1.4 p1.35 g-7 f0.8", "smithy-anvil#2 p1.18 | sword-ring@0+1.4 p1.42 g-7 f0.8"])
sound("ForgeMiss", -18, "Important", None, "A hammer blow that missed its moment", "Dull: the hammer dies on the steel",
      a=["smithy-anvil#1 p0.68 l1500 f0.12 | shapeforms-impact-low-thud-10 g-2", "smithy-anvil@0.9+0.35 p0.62 l1300 f0.15 | the-deep-punch-02 p0.7 g-3"])
sound("ForgeQuench", -17, "Important", None, "Hot steel goes into the water", "A violent hiss and boiling that dies away",
      a=["blacksmith-quench@0.1+1.9 d0.35 f0.7 | soundholde-tshirt-fast-short-swings-stereo-ort#4 g-15", "blacksmith-quench@2.0+2.8 d0.35 f1.1 | soundholde-tshirt-fast-short-swings-stereo-ort#6 g-15"])
sound("HeirForged", -18, "Important", None, "An heir of two weapons is finished, over MergeSuccess", "The new blade rings long and clear while the rest dies",
      a=["smithy-anvil#2 p0.8 | sword-ring@0+2.9 p0.8 d0.25 f1.8 | prismo-bowl-strike-sustain-d-02@0.1+3 p0.75 g-7 d0.25 f2"])

# Monsters that were made anew, and those that had no voice of their own.

sound("CursedKnightVoice", -27, "Voices", "Near", "A cursed knight notices the mage, and now and then", "A dead breath inside a helmet, iron shifts", every=1.5,
      a=["mask-breath@0+1.8 p0.62 l2500 f0.4 | inspectorj-metal-movement-distant-short-01-02@0.1+1.1 p0.8 g-6 f0.3",
         "gamemaster-growl-long-05@0.5+1.6 p0.8 l1800 i0.1 g-3 f0.5 | inspectorj-movement-distant-very-short-03-01 g-6"])
sound("CryptArcherVoice", -28, "Voices", "Near", "A dead archer notices the mage, and now and then", "A dry hiss and loose bones", every=1.5,
      a=["rdgsfx002-creature-hiss-4@0.31+0.9 p0.7 f0.3 | wood-rattle-10 p1.4 g-8 d0.4", "rdgsfx002-hisses-16@0.52+1.0 p0.75 i0.1 f0.3 | wood-rattle-27 p1.5 g-8 d0.5"])

sound("OathKnightVeteranVoice", -26, "Voices", "Near", "A veteran of the oath notices the mage, and now and then", "An old man's breath in iron, mail drags", every=1.5,
      a=["mask-breath@0.5+2 p0.7 l3000 f0.4 | smartsound-armor-body-drop-chain-leather-short#1 g-8 d0.6", "coll-voices-11@8.7+0.8 p0.72 l2500 f0.2 | inspectorj-metal-movement-distant-short-01-02@0.1+1.1 g-6 f0.3"])
sound("OathKnightVeteranHurt", -20, "Voices", "Near", "A veteran of the oath is wounded", "A deep grunt under plate", every=0.6,
      a=["soundbits-male-shout-pain-132@0+0.5 p0.76 l3500 f0.1 | double-plate-impact-hard-02 g-8", "bottle-grunt-pain-male-10-library-004 p0.78 l3500 | double-chainmail-impact-hard-03 g-8",
         "344-grunts-16 p0.72 l3500 | double-plate-impact-hard-02 p0.85 g-8"])
sound("OathKnightVeteranDeath", -15, "Deaths", "Far", "A veteran of the oath dies", "A long last groan and a suit of iron that falls", every=0.08,
      a=["gamemaster-voice-male-b-death-low-09@0+2.2 p0.82 l3500 f0.8 | smartsound-armor-body-drop-chain-leather-short#1 g-2 d0.9 | bodyfall p0.85 g-4 d1.0",
         "gamemaster-voice-male-b-death-low-09@0.8+2.2 p0.72 l3000 f0.8 | smartsound-armor-body-drop-chain-leather-short#2 g-2 d1.0 | bodyfall p0.8 g-4 d1.1"])

sound("OathKnightCaptainVoice", -25, "Voices", "Near", "The captain, or the head it carries, speaks", "A whispering mouth that should be silent, and heavy breath under it", every=1.5,
      a=["articulate-male-whisper-breathe-language-short | mask-breath@0+1.8 p0.65 g-7 f0.4", "articulate-male-whisper-breathe-language-short p0.82 | inspectorj-metal-movement-distant-short-01-02@0.1+1.1 g-8 f0.3",
         "articulate-male-whisper-breathe-language-short p1.1 rev i0.1 | mask-breath@0.8+1.6 p0.7 g-6 f0.4"])
sound("OathKnightCaptainWindup", -20, "Warnings", "Far", "The captain raises the blade and the head shouts", "A shout and steel that comes free", every=0.15,
      a=["gamemaster-voice-male-b-battle-shout-short-09 p0.86 l4500 | rock-sword-unsheathe#1 g-3 f0.5", "gamemaster-voice-male-b-battle-shout-short-09 p0.74 l4500 | rock-sword-unsheathe#1 p0.85 g-3 f0.5"])
sound("OathKnightCaptainAttack", -17, "Hazards", "Near", "The captain strikes", "Heavy steel, and a hiss from the head", every=0.08,
      a=["david-slash-impact-v-2-assorted-18 p0.82 | soundholde-slow-long-swings-stereo-ortf-8040#10 g-4 | articulate-male-whisper-breathe-language-short@0.3+0.7 p1.5 g-9",
         "david-slash-impact-v-2-assorted-18 p0.75 | soundholde-slow-long-swings-stereo-ortf-8040#14 g-4 | articulate-male-whisper-breathe-language-short@0.6+0.7 p1.4 g-9"])
sound("OathKnightCaptainHurt", -20, "Voices", "Near", "The captain is wounded", "Two voices cry out at once, one of them thin", every=0.6,
      a=["articulate-man-pain-hurt-grunt-big-03 p0.74 l3500 | articulate-male-whisper-breathe-language-short@0+0.5 p1.6 g-4 | double-plate-impact-hard-02 g-9",
         "bottle-grunt-pain-male-10-library-004 p0.72 l3500 | articulate-male-whisper-breathe-language-short@0.6+0.5 p1.7 g-4 | double-chainmail-impact-hard-03 g-9"])
sound("OathKnightCaptainDeath", -14.5, "Deaths", "Far", "The captain dies", "The iron falls, and the head goes on whispering for a moment", every=0.08,
      a=["gamemaster-voice-male-b-death-low-09@0+2.4 p0.72 l3000 f0.8 | smartsound-armor-body-drop-chain-leather-short#1 g-2 d0.9 | bodyfall p0.8 g-4 d1.0 | articulate-male-whisper-breathe-language-short p0.8 g-5 d1.7"])

FLIES = "audionym-insect-31-buzzing-around-pass-by-land"
sound("CarrionHoundVoice", -28, "Voices", "Near", "A carrion hound notices the mage, and now and then", "A growl full of rot, flies around it", every=1.5,
      a=[f"bw-dog-growl@2.3+0.8 p0.66 f0.15 | {FLIES}@3+1.2 g-11 i0.1 f0.3", f"bw-mutt-growl#1 p0.64 f0.15 | {FLIES}@6+1.2 g-11 i0.1 f0.3"])
sound("CarrionHoundStep", -30, "EnemySteps", "Near", "A carrion hound runs", "Heavy wet paws", every=0.1,
      a=["bw-steps-leaves@8.23+0.38 p0.9 f0.1 | mattia-impact-slime-various-16 g-12", "bw-steps-leaves@10.17+0.4 p0.95 f0.1 | mattia-impact-slime-various-63@0.09+0.3 g-12 f0.1",
         "bw-step-needles-186 p0.75 | levan-fs-concrete-crouch-n-05 p0.7 l500 g-5 f0.1"])
sound("CarrionHoundWindup", -21, "Warnings", "Far", "A carrion hound crouches before it charges", "A deep snarl that rises", every=0.15,
      a=["bw-dog-snarl@3.87+0.75 p0.66 i0.05 f0.12", "bw-dog-snarl@5.03+0.75 p0.66 i0.05 f0.12"])
sound("CarrionHoundAttack", -18, "Hazards", "Near", "A carrion hound leaps", "A wet bark and a body through the air", every=0.08,
      a=["bw-dog-fight@2.0+0.72 p0.7 f0.2 | soundbits-cloth-leather-fight-174 g-7", "bw-dog-fight@10.5+0.7 p0.7 f0.15 | bw-leaf-impact g-7 f0.2"])
sound("CarrionHoundHurt", -20, "Voices", "Near", "A carrion hound is hit", "A hoarse yelp and something wet", every=0.45,
      a=["bw-dog-whimper-a#1 p0.66 | mattia-liquid-splat-impact-slime-various-09 g-7", "bw-dog-whimper-a@1.53+0.22 p0.64 | mattia-impact-slime-various-16 g-7",
         "bw-dog-whimper-b@1.12+0.42 p0.68 | mattia-liquid-splat-impact-slime-various-09 p0.85 g-7"])
sound("CarrionHoundDeath", -17, "Deaths", "Far", "A carrion hound dies", "A whine, a heavy carcass and the flies that rise from it", every=0.08,
      a=[f"bw-dog-whimper-b@3.17+1.05 p0.62 f0.3 | red-feet-mid-mono-med-impact-02 g-4 d0.55 | {FLIES}@3+1.4 g-10 d0.7 i0.2 f0.6",
         f"bw-dog-whimper-b@1.1+0.5 p0.58 f0.2 | mattia-meat-blood-long-movement-various-19@0.1+0.8 g-6 d0.3 f0.3 | red-feet-mid-mono-med-impact-02 g-4 d0.6 | {FLIES}@6+1.4 g-10 d0.7 i0.2 f0.6"])

# The calm forest: loops that stand at old places of the open world, and one for glades. URPGAudioSubsystem::UpdateQuiet finds them.

QUIET = dict(group="Loops", loop=14.0, sound_class="Ambience")
sound("QuietStones", -30, space="Far", when="Near a circle of standing stones, looping", feel="A deep soft hum and wind that finds its way between stones", **QUIET,
      a=["prismo-bowl-strike-sustain-d-02@2+18 p0.5 l1400 | reeds-wind@60+18 h200 l3000 g-4"])
sound("QuietRuins", -30, space="Far", when="Near the ruins in the evening sun, looping", feel="Warm crickets in old walls and a lazy wind", **QUIET,
      a=["srangers-crickets@20+18 p0.88 | reeds-wind@100+18 h300 l6000 g-7"])
sound("QuietMushrooms", -30, space="Far", when="Near great mushrooms, looping", feel="Far small chimes and slow drops, as if something sleeps there", **QUIET,
      a=["cb-enchanting-bells-4@2+18 p0.75 l4000 g-2 | cave-drip-design@0+1.8 d3 g-4 | cave-drip-design@0+1.8 d9 p1.35 g-6 | cave-drip p1.2 d12.5 g-5 | reeds-wind@150+18 h200 l2000 g-8"])
sound("QuietGlade", -32, space=None, when="Where no tree stands close, looping", feel="Crickets in the grass and open air", **QUIET,
      a=["srangers-crickets@38+18 p1.04 h1200 | bw-wind-birches@60+18 h150 l5000 g-5"])

# ---------------------------------------------------------------------------------------------------------------------------------
# 0.9: the class arts, the four new weapon families, the forge, the altarpiece and the open land.
# Which of these the code already asks for and which still wait for their line: PLANNED_CUES in check_sounds.py.

# Short names for recordings that come back in many layers
BELL = "prismo-bowl-strike-sustain-d-02"
SWING_LONG = "soundholde-slow-long-swings-stereo-ortf-8040"
BOW = "eiravaein-atbow-snap-buzz-airy-bright-alt"
SIZZLE = "articulate-chemical-acid-sizzle-burn-short-02"
IGNITE = "gregor-impacts-large-ignition-03"
CHIMES = "cb-enchanting-bells-4"
SHATTER = "chris-bottle-break-smash-messy"
SPLAT = "mattia-liquid-splat-impact-slime-various-09"
THUD = "shapeforms-impact-low-thud-10"
DRUM = "baxter-03-hit-big-drum"

# The arts of the classes

ART = dict(group="Casts", space="Near", every=0.15)
sound("SigilGathered", -24, when="The mage gathers a sigil in the hand", feel="A small clear chime that stays", **ART,
      a=[f"{CHIMES}@5+0.5 p1.5 f0.3 | david-impact-creation-20@0+0.3 g-6 p1.3", f"{CHIMES}@22+0.5 p1.6 f0.3 | david-impact-creation-20@0+0.3 g-6 p1.45"])
sound("SigilLoosed", -17, when="The mage looses the sigils as one spell", feel="Three held notes let go with a blow", **ART,
      a=[f"david-cast-short-push-14@0+0.7 p0.85 f0.3 | {CHIMES}@12+0.9 p0.8 g-5 f0.6 | {THUD} g-4", f"david-cast-short-push-14@0+0.7 p0.75 f0.3 | {CHIMES}@34+0.9 p0.72 g-5 f0.6 | {THUD} g-4 p0.9"])
sound("RageStage", -18, "Important", None, "Rage reaches its next stage", "A drum in the chest and a held breath that becomes a grunt", every=0.4,
      a=["baxter-10-hit-deep-thud@0+0.5 f0.3 | soundbits-male-grunt-shout-317@0+0.6 p0.8 l3000 g-3 f0.2"])
sound("RageFull", -15, "Important", None, "Rage is full", "A great drum, a war cry and fire that catches", every=1.0,
      a=[f"{DRUM}@0+1.2 f0.7 | 344-scream-war-cry-fight-shout-3@0+1.1 p0.82 g-4 f0.4 | {IGNITE}@0+1.0 g-8 f0.6"])
sound("Parry", -15, "Important", None, "A blow is parried at the last moment", "Two blades meet exactly: bright, hard, a ring that hangs", every=0.15,
      a=["double-weapon-impact-parry-01 p1.15 | sword-ring@0+0.7 p1.4 g-6 f0.4", "double-weapon-impact-parry-01 p1.28 | sword-ring@0+0.7 p1.55 g-6 f0.4",
         "smartsound-sword-hit-metal-02 p1.2 | double-weapon-impact-parry-01 g-3 | sword-ring@0+0.7 p1.32 g-7 f0.4"])
sound("ShadowIn", -21, when="The assassin steps into the shadow", feel="The air is drawn in and the world goes dull", **ART,
      a=["ghost-breath-f@1.2+0.8 rev p0.85 i0.15 l4500 f0.08 | fox-05@0.36+0.8 rev p0.7 g-5 i0.2"])
sound("ShadowOut", -20, when="The assassin steps out of the shadow", feel="A sharp breath out and cloth that snaps", **ART,
      a=["fox-03@0.05+0.6 p1.3 f0.3 | rock-ck-rope-whoosh-fast-light-01#2 g-4 p1.2", "fox-03@0.05+0.6 p1.45 f0.3 | rock-ck-rope-whoosh-fast-light-01#4 g-4 p1.3"])

# The summoner, with the bell
TOLL = dict(group="Casts", space="Far", every=0.2)
sound("BellToll", -19, when="The first toll of the hand bell", feel="A small cracked bronze bell", **TOLL,
      a=["bell@3.66+1.6 p1.15 f1.0 | the-stick-hit-07-defend#2 g-10"])
sound("BellSecondToll", -18.5, when="The second toll of the chain", feel="The same bell, struck harder and lower", **TOLL,
      a=["bell@10.69+1.8 p0.92 f1.1 | the-stick-hit-13-wild g-9 p0.8"])
sound("BellKnell", -15, when="The knell that ends the chain and drives the servants on", feel="A funeral bell, deep, with the ground under it", **TOLL,
      a=[f"bell@3.66+2.4 p0.6 f1.6 | pot-gong@0+2.6 p0.75 g-7 f1.6 | {DRUM}@0+1.0 g-8 f0.6"])
sound("ServantRaise", -18, when="A corpse is raised as a servant", feel="Bones that find each other and one cold breath", **ART,
      a=["mattia-bone-break-stick-creak-various-07@0+0.7 rev i0.1 | wood-rattle-10 p0.7 g-3 d0.15 | ghost-breath-f@2.6+1.2 p0.7 g-4 i0.2 f0.6",
         "mattia-leeks-break-bone-crack-body-arm-13 rev i0.1 p0.85 | wood-rattle-27 p0.7 g-3 d0.2 | ghost-breath-f@4+1.2 p0.65 g-4 i0.2 f0.6"])
sound("ServantSend", -21, when="The servants are sent at somebody", feel="A hissed order", **ART,
      a=["articulate-male-whisper-breathe-language-short@0+0.8 p0.85 f0.2 | david-cast-short-push-14@0+0.5 g-6 f0.3"])
sound("CorpseBurst", -14, "Explosions", "Far", "A corpse or a servant is made to burst", "A wet blast from inside, bone pieces", every=0.1,
      a=[f"sound-smash-juicy-smash-07#1 p1.15 | timothy-flesh-bone-crunch-wet-hard-4@0+0.8 g-2 | {DRUM}@0+0.6 g-7 f0.3",
         f"344-heavy-body-crunch-02@0+1.0 p1.15 f0.4 | timothy-impact-blood-squirt-wet-hard-49#2 | {DRUM}@0+0.6 g-7 p1.15 f0.3"])

# The reaper, with the scythe
CUT = dict(group="Casts", space="Near", every=0.1)
sound("ScytheReap", -19.5, when="The first cut of the scythe", feel="A long curved blade that takes the air with it", **CUT,
      a=[f"{SWING_LONG}#2 p0.72 | sword-ring@0+0.6 p0.7 g-9 f0.35"])
sound("ScytheReapBack", -19.5, when="The second cut, back the other way", feel="The same blade, coming home", **CUT,
      a=[f"{SWING_LONG}#11 p0.85 | sword-slide g-8 p0.7"])
sound("ScytheGather", -16, when="The third cut, all the way round", feel="Two turns of air and a low tolling edge", **CUT,
      a=[f"{SWING_LONG}#6 p0.6 | {SWING_LONG}#9 p0.68 d0.22 g-2 | sword-ring@0+1.4 p0.5 g-8 d0.1 f0.9"])
sound("LifePaid", -18, "Important", None, "The reaper pays life for harder blows", "Blood drawn out and one slow heartbeat", every=0.3,
      a=["timothy-impact-blood-squirt-wet-medium-104 p0.75 | airborne-pulse-throb-steady-accelerate-panic-f#6 l500 g2 d0.1 f0.1"])
sound("ReapMark", -26, "Hits", "Near", "A blow marks somebody for the harvest", "A dry snip and a thin note", every=0.15,
      a=[f"scissors-snip p0.6 | {BELL}@0.1+0.5 p2 g-8 f0.35", f"scissors-snip p0.72 | {BELL}@0.1+0.5 p2.24 g-8 f0.35"])
sound("ReapHarvest", -14, "Important", None, "The reaper takes every mark at once", "All the threads cut together and life rushes back", every=0.3,
      a=["david-slash-impact-v-2-assorted-18@0+0.9 p0.8 f0.4 | fox-05@0.5+1.2 rev g-6 i0.3 d0.15 | certified-church-choir-dm p0.7 g-8 d0.2"])

# The ranger, with the bow. The trap already sounds: TrapLands and TrapSnaps.
sound("RangerDraw", -24, when="The ranger draws the bow and holds it", feel="Wood and gut that take the strain", **ART,
      a=["pulley-creak@3.05+0.57 p1.3 i0.03 f0.15 | double-leather-rustle-03@0+0.5 g-9", "pulley-creak@5.53+0.33 p1.15 i0.03 f0.1 | double-leather-rustle-03@0+0.5 g-9 p1.15"])
sound("BowLoose", -20, "Casts", "Near", "An arrow leaves the string", "A deep snap and a short hiss", every=0.06,
      a=[f"{BOW} p0.75 | gamemaster-bullet-flyby-fast-06 g-8 p0.9", f"{BOW} p0.82 | gamemaster-bullet-flyby-fast-06 g-8", f"{BOW} p0.68 | gamemaster-bullet-flyby-fast-06 g-8 p0.8"])
sound("BowHeavyShot", -15, "Casts", "Near", "A fully drawn shot", "The string cracks like a whip and the arrow screams off", every=0.15,
      a=[f"{BOW} p0.55 | 2496sounde-hawk-arrow-flies-bow-arrow-shoot-2@0.14+1.1 p0.75 g-3 f0.5 | {THUD} g-5",
         f"{BOW} p0.6 | 2496sounde-hawk-arrow-flies-bow-arrow-shoot-2@0.14+1.1 p0.85 g-3 f0.5 | {THUD} g-5 p1.15"])
sound("HawkDive", -20, "Casts", "Near", "The hawk stoops on somebody", "A harsh cry and wings that cut down", every=0.5,
      a=["goshawk#2 f0.08 | airborne-whoosh-fabric-glove-airy-breathy-punc g-6 d0.15", "goshawk#5 f0.08 | airborne-whoosh-fabric-glove-airy-breathy-punc g-6 p1.1 d0.15",
         "goshawk#7 f0.08 | airborne-whoosh-fabric-glove-airy-breathy-punc g-6 p0.9 d0.15"])

# The alchemist, with vials
sound("FlaskThrow", -23, "Casts", "Near", "A vial is thrown", "A short flick and liquid that sloshes", every=0.08,
      a=["rock-ck-rope-whoosh-fast-light-01#4 p1.2 | eiravaein-liquid-remove-squeak-slosh-alt-4@0+0.45 g-8 f0.15",
         "rock-ck-rope-whoosh-fast-light-01#6 p1.3 | eiravaein-liquid-remove-squeak-slosh-alt-4@0+0.45 g-8 p1.2 f0.15"])
sound("FlaskBreaks", -18, "Impacts", "Near", "A vial bursts on the ground or on somebody", "Thin glass and a splash", every=0.06,
      a=[f"{SHATTER}#1 | {SPLAT} g-6", "bluezoneco-0274-impact-break-small-014 | mic-plop#1 g-6 f0.2", f"{SHATTER}#2 p1.2 | {SPLAT} g-5 p1.2"])
sound("PuddleHiss", -25, "Impacts", "Near", "A puddle spreads", "A wet hiss that settles, a few bubbles", every=0.2,
      a=[f"{SIZZLE}@0+1.2 l7000 f0.7 | under-bubbles#1 g-5 d0.1", f"{SIZZLE}@0.5+1.2 l6000 f0.7 | under-bubbles#1 p1.25 g-5 d0.15"])
REACTION = dict(group="Explosions", space="Far", every=0.3)
sound("ArtReaction_Firedamp", -13, when="Acid and fire explode", feel="A gas blast with a sizzle in it", **REACTION,
      a=[f"bluezone-0271-outdoors-large-005@0+1.4 p1.2 f0.8 | {SIZZLE}@0+1.0 g-4 | {IGNITE}@0+1.0 g-5 f0.5"])
sound("ArtReaction_LiveWater", -15, when="Lightning runs through the cold water", feel="A long crackling surge in water", **REACTION,
      a=["sound-arc-reverberant-shock-long-05@0+1.5 f0.7 | under-bubbles#3 g-4"])
sound("ArtReaction_BlackIce", -15, when="Frozen acid holds their feet", feel="Ice that snaps shut with a hiss", **REACTION,
      a=[f"bluezoneco-0278-crack-break-189@0+1.3 p0.8 f0.5 | maze-axe-ice g-3 | {SIZZLE}@0.6+0.6 p0.7 g-7 f0.3"])
sound("ArtReaction_Steam", -17, when="Fire meets frost and steam stands up", feel="A great hiss that hangs", **REACTION,
      a=["blacksmith-quench@0.1+1.7 p1.25 f0.9 | gregor-winds-binaural-swoosh-waves-02@3.4+1.2 g-8 i0.2 f0.6"])
sound("ArtReaction_Harvest", -15, when="The hole drags them into what it was poured on", feel="Air sucked inward, then roots that break", **REACTION,
      a=["gamemaster-dark-portal-effect-04@0+1.2 rev i0.4 p1.1 | bluezone-0254-crushing-branches-001-001@0+0.6 d0.95 g-3 f0.2"])
sound("ArtReaction_Fizz", -16, when="Two things that should not meet burst", feel="A pop, a spray and angry bubbles", **REACTION,
      a=[f"mic-plop#2 p0.8 | daviddumai-explreal-medium-realistic-15@0+0.8 p1.5 g-3 d0.08 f0.4 | under-bubbles#1 g-4 d0.3"])

# The forge, second part. Heat, a perfect blow, what the blade is quenched in, and what wakes.
FORGE = dict(group="Important", space=None)
sound("ForgeHeat", -22, when="The steel goes into the fire", feel="Bellows and a fire that rises round the blade", every=1.5, **FORGE,
      a=["bluezone-0261-texture-fire-whoosh-003@0+1.6 p0.7 i0.35 f0.7 | bw-woodstove@3+1.6 g-4 i0.3 f0.5"])
sound("ForgeStrikeOnePerfect", -16, when="The first hammer blow, exactly in time", feel="The clear ring, and a glimmer over it", every=0.1, **FORGE,
      a=[f"smithy-anvil#1 p0.94 | {CHIMES}@12+0.9 p1.2 g-10 f0.7 | {THUD} g-7"])
sound("ForgeStrikeTwoPerfect", -15.5, when="The second hammer blow, exactly in time", feel="Brighter, with the glimmer higher", every=0.1, **FORGE,
      a=[f"smithy-anvil#2 | {CHIMES}@22+0.9 p1.35 g-9 f0.7 | {THUD} g-7"])
sound("ForgeStrikeThreePerfect", -15, when="The third hammer blow, exactly in time", feel="The steel sings and holds the note", every=0.1, **FORGE,
      a=[f"smithy-anvil#2 p1.16 | sword-ring@0+1.6 p1.4 g-5 f1.0 | {CHIMES}@34+1.4 p1.5 g-9 f1.0 | {THUD} g-7"])
sound("ForgeQuench_Water", -17, when="The blade is quenched in water", feel="A violent hiss and boiling", every=0.5, **FORGE,
      a=["blacksmith-quench@0.1+1.7 d0.2 f0.8 | under-bubbles#3 g-6 d0.5 | river-gurgle@3+0.6 g-10 d0.2 f0.4"])
sound("ForgeQuench_Blood", -17, when="The blade is quenched in blood", feel="A thick hiss, something wet, a heartbeat", every=0.5, **FORGE,
      a=["blacksmith-quench@2.0+2.0 p0.78 l5000 d0.2 f0.9 | mattia-meat-blood-long-movement-various-19@0.1+1.4 g-3 d0.2 f0.6 | airborne-pulse-throb-steady-accelerate-panic-f#8 l400 g-2 d1.1"])
sound("ForgeQuench_Oil", -17, when="The blade is quenched in oil", feel="A dull boil and a sheet of flame", every=0.5, **FORGE,
      a=[f"blacksmith-quench@0.1+1.6 p0.62 l2600 d0.15 f0.8 | {IGNITE}@0+1.6 g-2 d0.35 f0.9"])
sound("GraftWakes", -17, when="A sleeping grafted weapon wakes", feel="Something inhales inside the steel, then one bright note", every=1.0, **FORGE,
      a=[f"ghost-breath-f@1.2+0.7 rev i0.25 p0.9 | {BELL}@0.06+1.6 p1.3 d0.6 g-2 f1.1"])
sound("ForgeCurse", -15, when="A weapon comes out of the forge cursed", feel="A low wrong chord and a whisper", every=1.0, **FORGE,
      a=["soundiron-6-stinger-elder-gods-04@0+2.2 f1.3 | articulate-male-whisper-breathe-language-short p0.6 g-6 d0.3"])
sound("ForgeRank", -17, when="A weapon gains a rank", feel="One sure blow and a rising ring", every=0.5, **FORGE,
      a=[f"smithy-anvil#2 p1.08 | cb-harp-glissando-10-b@0+1.6 g-7 d0.05 f0.9 | {BELL}@0.06+2 g-5 d0.05 f1.3"])

# The altarpiece: quiet and wooden
UI = dict(group="Interface", space=None)
sound("WingsOpen", -24, when="The wings of the altarpiece open", feel="An old oak door on iron hinges, softly", every=0.3, **UI,
      a=["wood-hinge@0.07+1.0 p1.15 l6000 f0.4 | plank-drop g-6 d0.7"])
sound("WingTurn", -25, when="The altarpiece turns to another wing", feel="A short creak and a wooden stop", every=0.15, **UI,
      a=["wood-hinge@1.9+0.3 p1.25 l6000 f0.08 | the-hit-11 p0.7 g-3 d0.2", "wood-hinge@1.9+0.3 p1.4 l6000 f0.08 | the-hit-11 p0.78 g-3 d0.17"])
sound("ParchmentShow", -30, when="A slip of parchment appears", feel="Dry paper, barely there", every=0.12, **UI,
      a=["pmsfx-ba-book-0-29-book-open-paper@0.25+0.35 f0.15 | navi-paper-dust g-9", "navi-paper-dust@0+0.3 f0.15 | pmsfx-ba-book-0-29-book-open-paper@0.94+0.07 g-6"])
sound("WaxSealBreaks", -22, when="A seal on the interface breaks", feel="Old wax cracks and paper gives", every=0.3, **UI,
      a=["inmotionau-woodbrk-snap-09-in-motion-audio#1 p1.2 l5000 | mattia-ice-sheet@0+0.35 l4000 g-7 f0.2 | navi-paper-dust g-6 d0.08"])
sound("SlotSet", -25, when="Something is set into its slot", feel="Wood into wood, a small catch", every=0.08, **UI,
      a=["wood-drops-20 p1.25 l6000 f0.12 | door-lock#1 g-10", "plank-drop p1.3 l6000 | door-lock#2 g-10", "wood-drops-20 p1.4 l6000 f0.12 | door-lock#3 g-11"])
sound("BonePoint", -22, when="A point is spent in the tree of bone", feel="A knuckle clicks and a low note answers", every=0.1, **UI,
      a=[f"mattia-bone-break-stick-creak-various-07@0+0.3 p1.35 f0.12 | {BELL}@0.1+0.9 p1.5 g-8 f0.6", f"mattia-leeks-break-bone-crack-body-arm-13@0+0.3 p1.25 f0.12 | {BELL}@0.1+0.9 p1.68 g-8 f0.6"])

# The open land. No area names these yet.
LAND = dict(group="Loops", sound_class="Ambience")
sound("BrookNear", -26, when="Beside a brook, looping", feel="Small water between stones", space="Near", loop=10.0, **LAND,
      a=["river-gurgle@6+12 h120"])
sound("BrookFar", -30, when="A brook some way off, looping", feel="A soft unbroken murmur", space="Far", loop=12.0, **LAND,
      a=["river-calm@6+14.5 h150 l3000"])
sound("WindMoor", -29, when="The wind on the open moor, looping", feel="Wide, low and restless", space=None, loop=14.0, stereo=True, **LAND,
      a=["reeds-wind@30+17 p0.75 h70 l6000 | hzandbits-howl-tonal-mumble@10+17 g-9 h100 l2500"])
sound("WindHeath", -30, when="The wind over the heath, looping", feel="Dry, light, through low scrub", space=None, loop=14.0, stereo=True, **LAND,
      a=["bw-wind-birches@40+17 h250 l9000 | reeds-wind@120+17 h500 g-7"])
sound("AmbMeadowNight", -29, when="A meadow at night, looping", feel="Crickets, grass that moves, an owl once", space=None, loop=16.0, stereo=True, **LAND,
      a=["srangers-crickets@10+19 | bw-wind-birches@75+19 h150 l3000 g-9 | bw-owls-forest@7.25+2.4 h250 l3000 i0.1 f0.6 d9 g-9"])
sound("StepGravel", -28, "Steps", "Near", "The hero walks on gravel", "Small stones under a boot",
      a=[f"studio-23-footsteps-gravel-loafers-loops-walk#{take} h80 l9000 f0.08 | levan-fs-concrete-crouch-n-05 l500 g-8 f0.15" for take in (3, 5, 7, 9, 11)])
sound("StepWet", -28, "Steps", "Near", "The hero walks through wet ground", "A soft splash and suck", every=0.1,
      a=[f"puddle-steps#{take} l8000 f0.15 | levan-fs-concrete-crouch-n-02 l600 g-9 f0.15" for take in (1, 3, 4, 5, 7)])

# Windups that played nothing
WARN = dict(group="Warnings", space="Far", every=0.2)
sound("LamplighterFadeWindup", -20, when="The Lamplighter gathers the dark before he is gone", feel="His flame gutters backwards and a breath", **WARN,
      a=["bluezone-0261-texture-fire-whoosh-003@0+1.0 rev i0.35 p0.8 | ghost-breath-f@1.2+1.0 p0.7 g-5 i0.2 f0.4"])
sound("NewlywedsThrowWindup", -20, when="One of the couple winds up to throw the other", feel="A rope pulled tight and the bride laughing", **WARN,
      a=["bw-rope-hang@1.73+0.9 p1.3 f0.2 | emma-laugh@0+0.8 p0.85 g-5 f0.3"])

# What the attacks of the bell, the scythe, the bow and the vials say.
# id: (what it does, what is heard as it starts, two takes of what is heard when it hits)
VOICES = {
    # Bell: every cast is a bell of its own, every hit what the bell calls up
    "SupperTime": ("one clear stroke", f"bell@2.49+1.4 p1.5 f0.8 | {CHIMES}@8+0.8 g-8 f0.5",
                   f"david-impact-creation-20@0+0.4 p0.8 f0.2 | {BELL}@0.1+0.6 p2.5 g-5 f0.4", f"david-impact-creation-20@0+0.4 p0.9 f0.2 | {BELL}@0.1+0.6 p2.8 g-5 f0.4"),
    "HerdingCall": ("the whole herd is called", "hunting-horn@0.6+1.1 p0.7 i0.05 f0.5 | bell@10.69+1.2 p0.8 g-8 f0.8",
                    "shapeforms-impact-low-thud-10 p0.8 | bluezone-0217-impact-014@0+0.5 p0.8 g-3 f0.2 | horse-snort@0+0.5 p0.6 g-6", "shapeforms-impact-low-thud-10 p0.7 | bluezone-0217-impact-014@0+0.5 p0.7 g-3 f0.2 | horse-snort@0+0.5 p0.5 g-6"),
    "ManOverboard": ("a cold wave", f"bell@2.49+1.4 p0.9 f0.9 | river-gurgle@12+1.0 p0.6 g-3 i0.1 f0.4",
                     "stuart-smash-light-02@0+0.4 f0.2 | mic-plop#1 p0.7 g-3", "gamemaster-bullet-impact-ice-06@0+0.4 f0.2 | mic-plop#2 p0.7 g-3"),
    "NobodyAnswers": ("ringing from head to head", f"{CHIMES}@30+1.2 p0.7 f0.6 | thelibrary-libraryby-mtc-glass-ticks-25 g-4 p0.6",
                      "raconteur-glass-tall-narrow-tone-rubbing-music@1+0.5 p1.5 i0.01 f0.3 | the-stick-hit-07-defend#2 p0.7 g-3", "raconteur-glass-tall-narrow-tone-rubbing-music@3+0.5 p1.7 i0.01 f0.3 | the-stick-hit-07-defend#2 p0.8 g-3"),
    "SilentTreatment": ("a dome without a sound", f"bell@10.69+0.5 p0.7 f0.35 l1500 | david-ambience-19@0.5+1.1 p0.6 g-4 i0.3 f0.6",
                        f"{THUD} p0.6 l900 | {BELL}@0.1+0.5 p0.6 g-6 f0.3", f"{THUD} p0.5 l700 | {BELL}@0.1+0.5 p0.5 g-6 f0.3"),
    "GossipingHeads": ("three skulls set off", "bell@2.49+1.0 p1.25 f0.6 | articulate-male-whisper-breathe-language-short@0+0.9 p1.5 g-2 | wood-rattle-10 p1.3 g-6",
                       "mattia-bone-break-stick-creak-various-07@0+0.4 p1.2 f0.15 | articulate-male-whisper-breathe-language-short@0.3+0.35 p1.8 g-5 f0.1",
                       "mattia-leeks-break-bone-crack-body-arm-13@0+0.4 p1.2 f0.15 | articulate-male-whisper-breathe-language-short@0.5+0.35 p2 g-5 f0.1"),
    "SixFeetDown": ("the bell comes down", f"bell@2.49+2.0 p0.45 f1.2 | soundrange-boulder-impact-on-stones-14 p0.7 g-2 | {DRUM}@0+1.0 g-5 f0.5",
                    "alexander-soil-dirt-debris-heavy-13@0+0.6 f0.2 | timothy-flesh-bone-crunch-hard-5@0+0.4 g-3 f0.1", "alexander-soil-dirt-debris-heavy-13@0+0.6 p0.8 f0.2 | timothy-bone-break-wet-juicy-hard-2@0+0.4 g-3 f0.1"),
    "RedVigil": ("somebody is marked", "bell@10.69+1.3 p0.65 f0.9 | airborne-pulse-throb-steady-accelerate-panic-f#6 l500 g2 d0.35",
                 f"timothy-impact-blood-squirt-wet-hard-49#1 | bell@2.49+0.6 p1.6 g-7 f0.4", f"timothy-impact-blood-squirt-wet-hard-49#2 | bell@2.49+0.6 p1.8 g-7 f0.4"),
    "OldCongregation": ("they come up through the floor", "certified-church-choir-dm p0.6 f0.4 | alexander-soil-dirt-debris-heavy-13@0+0.9 p0.7 g-3 | bell@2.49+1.4 p0.55 g-7 f0.9",
                        "mattia-bone-break-stick-creak-various-07@0+0.5 p0.7 f0.15 | alexander-soil-dirt-debris-heavy-13@0+0.4 g-3", "mattia-leeks-break-bone-crack-body-arm-13@0+0.5 p0.7 f0.15 | alexander-soil-dirt-debris-heavy-13@0+0.4 p1.2 g-3"),
    "HatchingHour": ("the bell opens and they are hungry", "bell@10.69+0.9 p1.0 f0.6 | egg-break@0+1.0 g-1 | audionym-insect-31-buzzing-around-pass-by-land@3+1.0 g-6 i0.2 f0.4",
                     "mic-skitter#1 | soundbits-splatter-splat-153#1 g-5", "mic-skitter#2 | soundbits-splatter-splat-153#1 p1.3 g-5"),
    "DropHour": ("beams fall on the stroke", "bell@2.49+1.2 p1.1 f0.8 | bw-wood-creaking@0+0.9 p0.65 g-2 f0.3",
                 f"fence-thud#1 p0.6 | {THUD} g-3", f"fence-thud#2 p0.6 | {THUD} p0.8 g-3"),
    # Scythe: long air and a thin edge, each in its own weather
    "FirstFruits": ("one wide stroke", f"{SWING_LONG}#4 p0.65 | shears#1 p0.6 g-6",
                    "timothy-slash-remove-from-flesh-hard-1#1 p0.8 | bw-step-needles-14@0+0.4 g-4 f0.1", "timothy-slash-remove-from-flesh-hard-1#2 p0.8 | bw-step-needles-113@0+0.4 g-4 f0.1"),
    "LawnCare": ("the scythe goes on alone", f"{SWING_LONG}#5 p0.8 | {SWING_LONG}#8 p0.9 d0.2 g-3 | shears#2 g-7 d0.35",
                 "timothy-slash-remove-from-flesh-medium-14@0+0.35 p1.25 f0.1 | shears#3 g-3", "timothy-slash-remove-from-flesh-hard-4#1 p1.3 f0.1 | shears#4 g-3"),
    "EarlyFrost": ("a long cold stroke", f"{SWING_LONG}#10 p0.7 | maze-burn-ice@0+0.8 p1.3 g-4 f0.4",
                   "axe-flesh#2 l3000 p1.15 | stuart-impact-lite-02 g1", "axe-flesh#4 l3000 p1.15 | maze-axe-ice g1 f0.2"),
    "ShortLeash": ("the chain brings them back", "chain-scrape@0.49+0.8 p1.2 f0.2 | rock-ck-rope-whoosh-fast-light-01#5 p0.7 g-2",
                   "chain-hit#1 f0.2 | dagger-flesh#3 g-3", "mechanical-chain-metal-drop-on-floor-vs-02 p1.3 f0.2 | dagger-flesh#5 g-3"),
    "ThreshingDay": ("you turn and the floor gets wet", "swing-high p0.8 | swing-high p0.9 d0.18 | swing-high p1 d0.34 g-2 | shears#3 p0.6 g-6",
                     "timothy-flesh-wet-blood-splat-medium-11#1 | sword-ring@0+0.35 p1.2 g-9 f0.2", "timothy-flesh-wet-blood-splat-soft-4@0+0.45 f0.2 | sword-ring@0+0.35 p1.35 g-9 f0.2"),
    "WaningMoon": ("comes down with the curve first", f"{SWING_LONG}#12 p0.65 | {CHIMES}@40+1.0 p0.55 g-6 f0.6",
                   f"bluezone-0212-impact-007@0+0.5 p1.3 f0.2 | {CHIMES}@12+0.6 p1.3 g-6 f0.4", f"bluezone-0212-impact-007@0+0.5 p1.45 f0.2 | {CHIMES}@22+0.6 p1.45 g-6 f0.4"),
    "LightsOut": ("slow, narrow and polite", f"{SWING_LONG}#14 p0.55 l3000 | ghost-breath-f@3+0.7 p0.55 g-6 i0.2 f0.3",
                  "bluezone-0217-impact-014@0+0.5 p0.65 f0.2 | match-ignite@0+0.3 rev p0.7 g-6", "bluezone-0217-impact-014@0+0.5 p0.55 f0.2 | match-ignite@0+0.3 rev p0.6 g-6"),
    "OathHarvest": ("broken oaths grow from the ground", "rogue-spell-dark-energy-attack-rogue-waves@0+1.0 p0.8 f0.4 | double-plate-impact-hard-02 p0.7 g-5",
                    "timothy-impact-in-to-flesh-removed-6 p0.75 | double-chainmail-impact-hard-03 g-4", "timothy-slash-remove-from-flesh-hard-4#2 p0.75 | double-chainmail-impact-hard-03 p0.85 g-4"),
    "Pruning": ("cut back what grows too much", "bw-branch-texture@0+0.8 p0.8 f0.3 | shears#1 p0.45 g-2 d0.15 | swing-low@0+0.8 g-4 f0.3",
                "inmotionau-woodbrk-snap-09-in-motion-audio#1 p0.9 | timothy-flesh-bone-crunch-wet-hard-4@0+0.35 g-4 f0.1", "bluezone-0254-crushing-branches-001-001@0+0.4 f0.15 | shears#2 p0.6"),
    "WrapAndReap": ("threads first, then the blade", "cotton-rip-13@0+0.5 p0.75 | guitar-muted-strings@0+0.4 p0.6 g-6 f0.2 | swing-high p0.65 g-2 d0.25",
                    "cotton-rip-74@0+0.4 p0.8 f0.1 | timothy-metal-knife-swing-17 g-4 p0.8", "cotton-rip-92@0+0.4 p0.8 h90 f0.1 | timothy-metal-knife-swing-17 g-4 p0.9 h90"),
    "LongDrop": ("you go through them", "rock-ck-rope-whoosh-fast-light-01#1 p0.55 | sword-slide p0.6 g-2 | bw-rope-hang@6.1+0.4 g-6",
                 "bodyfall p1.3 | timothy-slash-remove-from-flesh-medium-14 g-2", "bodyfall p1.5 | timothy-slash-remove-from-flesh-hard-4#1 g-2"),
    # Bow: the string, and what the arrow carries
    "LuckyShot": ("one arrow", f"{BOW} p0.45 | pulley-creak@0.81+0.3 p1.5 g-6 | sword-ring@0+0.5 p1.8 g-14 f0.35",
                  "smartsound-bow-arrow-hit-05 | timothy-bone-break-wet-juicy-hard-2@0+0.35 g-5 f0.1", "soundmorph-3-crossbow-arrow-hit-2 | timothy-flesh-bone-crunch-hard-5@0+0.35 g-5 f0.1"),
    "OpeningChord": ("five strings, nobody in tune", f"guitar-muted-strings@0+0.7 p1.3 f0.3 | {BOW} p0.9 g-2 | {BOW} p1.15 g-4 d0.03 | {BOW} p1.35 g-5 d0.05",
                     "smartsound-bow-arrow-hit-05 p1.25 | guitar-headstock@0+0.35 p1.4 g-6 f0.15", "soundmorph-3-crossbow-arrow-hit-2 p1.25 | guitar-headstock@0+0.35 p1.6 g-6 f0.15"),
    "CatchOfTheDay": ("the hook goes in", f"{BOW} p0.7 g-2 | bw-rope-hang@2.34+0.6 p1.5 g-3 f0.2 | chain-scrape@0+0.35 p1.4 g-6 d0.1",
                      "dagger-flesh#4 p0.9 | chain-hit#1 g-6 p1.3 f0.2", "dagger-flesh#7 p0.9 | chain-hit#1 g-6 p1.5 f0.2"),
    "StraightThrough": ("through the first and the fourth", f"{BOW} p0.6 | 2496sounde-hawk-arrow-flies-bow-arrow-shoot-2@0.5+0.8 p1.15 g-1 f0.3",
                        "soundmorph-3-crossbow-arrow-hit-2 p0.75 | timothy-impact-blood-squirt-wet-medium-104 g-5", "smartsound-bow-arrow-hit-05 p0.75 | timothy-impact-in-to-flesh-removed-6 g-5"),
    "AllWeather": ("arrows into the clouds", f"{BOW} p1.1 | {BOW} p0.95 d0.09 g-2 | gregor-winds-binaural-swoosh-waves-02@5.6+0.9 p1.3 g-5 i0.2 f0.4",
                   "smartsound-bow-arrow-hit-05 p1.1 l4000 | mattia-ice-sheet@0+0.35 g-3 f0.15", "smartsound-bow-arrow-hit-05 p0.95 l4000 | maze-debris-ice@0+0.4 g-3 f0.15"),
    "SlowMatch": ("a jar tied to the arrow", f"match-ignite@0+0.6 f0.15 | {BOW} p0.65 d0.2 | eiravaein-liquid-remove-squeak-slosh-alt-4@0+0.4 g-7 d0.2",
                  f"{SHATTER}#1 p0.85 g-3 | {IGNITE}@0+0.7 f0.35", f"{SHATTER}#2 p0.85 g-3 | {IGNITE}@0+0.7 p1.25 f0.35"),
    "Scavengers": ("four of them set off", f"{BOW} p0.7 | gamemaster-bird-crow-call-caw-squawk-close-01#1 p0.8 g-1 d0.08",
                   "gamemaster-bird-crow-call-caw-squawk-close-01#2 p1.3 f0.15 | dagger-flesh#2 g-3", "bluezone-0217-effect-004@0+0.35 p1.5 f0.15 | dagger-flesh#8 g-2 | gamemaster-bird-crow-call-caw-squawk-close-01#1 p1.5 g-7"),
    "OneForTheRoad": ("a string as thick as a wrist", f"{BOW} p0.35 | pulley-creak@3.05+0.5 p0.7 g-4 | jake-hit-boom-trailer-sub-1-60@0+1.2 g-5 f0.8",
                      f"{THUD} p0.75 | soundmorph-3-crossbow-arrow-hit-2 p0.55 | 344-heavy-body-crunch-02@0+0.5 g-6 f0.2", f"{THUD} p0.65 | smartsound-bow-arrow-hit-05 p0.55 | 344-heavy-body-crunch-02@0.8+0.5 g-6 f0.2"),
    "OldGrowth": ("the forest remembers", f"{BOW} p0.75 | bluezone-0254-creaking-tree-005@0.13+0.8 p1.35 g-3 f0.3",
                  "rock-wood-break-small#1 p1.15 f0.2 | bw-leaf-impact g-4", "bluezone-0254-crushing-branches-001-001@0+0.45 p1.2 f0.15 | bw-leaf-impact g-4 p1.2"),
    "TieThemDown": ("one thread through all of them", f"guitar-headstock@0+0.55 p0.5 f0.2 | {BOW} p0.8 g-2 | cotton-rip-74@0+0.4 rev p1.2 g-7",
                    "guitar-muted-strings@0+0.4 p0.9 f0.2 | dagger-flesh#6 g-2", "guitar-muted-strings@0+0.4 p1.05 f0.2 | dagger-flesh#9 g-2"),
    "ExitStageLeft": ("you are gone, the trapdoor is not", f"{BOW} p0.85 | pmsfx-fn-spawns-portals-teleports-1 p1.3 g-3 f0.2 | wood-hinge@1.9+0.3 p0.7 g-5 d0.12",
                      "fence-panel@0+0.5 p1.2 f0.15 | dagger-flesh#3 p0.75 g-2", "fence-woodpile@0+0.5 p1.2 f0.15 | dagger-flesh#5 p0.75 g-2"),
    # Vials: the throw is FlaskThrow's air, plus what is in this one; the hit is the glass and what comes out
    "SourGrapes": ("spoiled wine", f"swing-high p1.2 g-4 | mic-plop#1 p1.4 | under-bubbles#1 g-6",
                   f"{SHATTER}#1 p1.4 g-2 | {SIZZLE}@0+0.6 f0.3", f"{SHATTER}#2 p1.4 g-2 | {SIZZLE}@0.5+0.6 f0.3"),
    "LampOil": ("lamp oil that burns", "swing-high p0.8 g-5 | theworkroo-pour-0203@1+0.5 p1.5 g-2 f0.15 | match-ignite@0+0.5 g-4 f0.2",
                f"bluezoneco-0274-impact-break-002 p0.9 g-4 | {IGNITE}@0+0.8 p0.85 f0.4", f"bluezoneco-0274-impact-break-small-014 g-4 | {IGNITE}@0+0.8 p0.75 f0.4"),
    "ColdBath": ("well water without light", "swing-high p0.9 g-5 | river-gurgle@20+0.6 p1.1 f0.25 | mattia-ice-creak@0+0.5 g-6",
                 "bluezoneco-0274-impact-break-small-014 p0.8 g-5 | stuart-smash-light-02@0+0.5 g1 | mic-plop#1 g-4", "bluezoneco-0274-impact-break-002 p0.8 g-5 | mattia-ice-sheet@0+0.45 g1 | mic-plop#2 g-4"),
    "JarredWeather": ("weather in a jar", "swing-high g-5 | soundrange-clap-04@0.06+0.6 p1.8 f0.35 g-3 | hear-arc-weld-electrical-sparks-3#1",
                      f"{SHATTER}#1 g-5 | bluezoneco-discharge-electrical-arc-crackling@0+0.5 g2 f0.2", f"{SHATTER}#2 g-5 | bluezoneco-discharge-electrical-arc-crackling@1.2+0.5 g2 f0.2"),
    "WidowsPerfume": ("a scent that hangs", f"{CHIMES}@48+0.7 p1.4 g-5 f0.4 | airborne-whoosh-fabric-glove-airy-breathy-punc p0.7",
                      "bluezoneco-0274-impact-break-small-014 p1.35 g-4 | rdgsfx002-hisses-16@0.52+0.6 p1.2 f0.3", "bluezoneco-0274-impact-break-small-014 p1.6 g-4 | rdgsfx002-hisses-11@0+0.6 p1.2 f0.3"),
    "Quicksilver": ("five drops that want to be one", "swing-high p1.4 g-5 | cave-drip-design@0+0.5 p1.6 f0.2 | raconteur-glass-tall-narrow-tone-rubbing-music@5+0.4 p1.9 g-7 f0.25",
                    "bluezoneco-0277-cartridge-case-handling-018 p1.3 f0.2 | cave-drip p1.4 g-2", "bluezoneco-0277-cartridge-case-handling-018 p1.55 f0.2 | cave-drip p1.7 g-2"),
    "BottledNothing": ("an empty bottle", "airborne-whoosh-fabric-glove-airy-breathy-punc rev p0.75 | gamemaster-dark-portal-effect-04@0+0.6 rev p1.3 i0.3 g-2",
                       f"bluezoneco-0274-impact-break-002 p0.65 g-4 | bluezone-0217-impact-014@0+0.6 p0.9 f0.25", f"bluezoneco-0274-impact-break-small-014 p0.6 g-4 | bluezone-0217-effect-004@0+0.6 p0.9 f0.25"),
    "OathVintage": ("the night it happened", f"eiravaein-liquid-remove-squeak-slosh-alt-4@0+0.7 p0.8 f0.2 | sound-dark-spell-life-tap-03#1 p1.2 g-7 f0.4",
                    f"{SHATTER}#1 p0.65 g-3 | timothy-flesh-wet-blood-splat-medium-11#1", f"{SHATTER}#2 p0.65 g-3 | timothy-flesh-wet-blood-splat-soft-14@0+0.5 f0.2"),
    "SporeRain": ("a sneeze that lasts a week", "cough-f@0+0.6 p0.6 l3500 f0.2 | mic-plop#2 p0.6 g-3 | swing-high p0.7 g-7",
                  "bluezoneco-0274-impact-break-small-014 p1.1 g-8 | soundbits-splatter-splat-153#1 p0.7 | bw-leaf-impact g-5", f"{SPLAT} p0.65 | bw-branch-texture@0+0.5 p1.4 g-5 f0.2"),
    "EggNog": ("shake well, then throw", "adding-crank@0+0.35 p1.8 g-6 | eiravaein-liquid-remove-squeak-slosh-alt-4@0.2+0.5 p1.2 | swing-high g-5 d0.2",
               "egg-break@0+0.6 p1.1 f0.2 | mic-skitter#1 g-7", "egg-break@0.5+0.6 p1.25 f0.2 | mic-skitter#2 g-7"),
    "HotTar": ("tar from the top of the gate", "theworkroo-pour-0203@2+0.8 p0.65 i0.05 f0.25 | under-bubbles#3 p0.6 g-4",
               f"{SPLAT} p0.6 | {SIZZLE}@0+0.7 p0.65 g-3 f0.3", f"mattia-impact-slime-various-22@0+0.5 p0.85 f0.2 | {THUD} p0.65 g-3 | {SIZZLE}@0.6+0.7 p0.65 g-8 f0.3"),
}

# What sets apart the voices that came out too much alike (check_sounds.py): pitch times this, and these words on every layer.
APART = {
    "WandCast_OathHarvest": (1, "h300"), "WandCast_AllWeather": (1, "l4000"), "WandCast_ColdBath": (1.2, ""),
    "WandHit_StraightThrough": (1, "l4000"), "WandHit_WrapAndReap": (1, "l4000"), "WandHit_OneForTheRoad": (0.84, ""),
    "WandHit_SupperTime": (1, "l4000"), "WandHit_OldCongregation": (1, "l4000"), "WandHit_EarlyFrost": (0.84, ""),
    "WandHit_LuckyShot": (1, "l4000"), "WandHit_AllWeather": (1, "l4000"), "WandHit_SlowMatch": (1.2, ""),
    "WandHit_OldGrowth": (1, "l4000"), "WandHit_FirstFruits": (1, "h300"), "WandHit_SixFeetDown": (1.2, ""),
    "WandHit_LongDrop": (1, "h300"), "WandHit_CatchOfTheDay": (1, "l4000"), "WandHit_ColdBath": (1, "l4000"),
    "WandHit_Pruning": (1, "l4000"), "WandHit_OathHarvest": (1.2, ""), "WandHit_ExitStageLeft": (1.2, ""),
    "WandHit_SporeRain": (1.2, ""),
}


def apart(name, take):
    pitch, words = APART.get(name, (1, ""))
    layers = []
    for layer in take.split("|"):
        found = re.search(r" p([\d.]+)", layer)
        # A later word wins over an earlier one of the same kind.
        again = f"p{round((float(found[1]) if found else 1) * pitch, 2):g}" if pitch != 1 else ""
        layers.append(" ".join(filter(None, [layer.strip(), again, words])))
    return " | ".join(layers)


for attack, (what, cast, first, second) in VOICES.items():
    voice, blow = f"WandCast_{attack}", f"WandHit_{attack}"
    sound(voice, -19, "Casts", "Near", f"An attack of the new weapons starts: {what}", "Short and its own", a=[apart(voice, cast)])
    sound(blow, -19, "Hits", "Near", f"It hits an enemy: {what}", "Into the body, with what the attack carries", a=[apart(blow, first), apart(blow, second)])
