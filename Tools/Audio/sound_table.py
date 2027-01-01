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
                    r"|BarrierClose|(Slime|ThornWolf|SporeShroom|Drowned|Broodling|BroodEgg|Hangman|CrowSwarm)(Step|Hurt|Attack|Shot)")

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
    "Blackwood": dict(beds={"AmbBlackwood": 1.0}, spots=["SpotForestOwl", "SpotTreeCreak", "SpotHangRope", "SpotFarScream", "SpotLeafGust"],
                      step="StepEarth", fire="CampfireLoop", music="MusicBlackwood"),
    "RedFord": dict(beds={"AmbRedFord": 1.0}, spots=["SpotBell", "SpotReeds", "SpotFordWater", "SpotFarScream"], step="StepEarth"),
    "GallowsGate": dict(beds={"AmbGallows": 1.0}, spots=["SpotGallowsRope", "SpotCrowFlock", "SpotCrow", "SpotChain", "SpotCreak"]),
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
sound("AmbBlackwood", -29, "Loops", None, "The background of the forest at night, always there, looping", "Wind through leaves and the quiet of a night forest",
      loop=16.0, **AMBIENCE, a=["bw-wind-birches@12+19 h70 | bw-night-wolves@6+19 g-5 h90 l6000"])
sound("CampfireLoop", -26, "Loops", "Near", "A campfire burns, looping", "Wood that crackles and settles", loop=7.0, sound_class="Ambience",
      a=["bw-woodstove@2+9 | pole-low-intensity-with-crackling-mkh-8060@45+9 g-5"])
sound("SpotForestOwl", -29, when="Now and then, far away", feel="A tawny owl", **SPOT,
      a=["bw-owls-forest@7.25+2.4 h250 l5000 i0.1 f0.6", "bw-owls-forest@19.8+2.4 h250 l5000 i0.1 f0.6"])
sound("SpotTreeCreak", -29, when="Now and then, far away", feel="A tree groans in the wind", **SPOT,
      a=["bw-tree-creak-close@4.15+2.3 h90 l4500 f0.4", "bw-tree-creak-close@17.35+2.2 h90 l4500 f0.4"])
sound("SpotHangRope", -30, when="Now and then, far away", feel="A rope creaks under something heavy", **SPOT,
      a=["bw-rope-hang@4.4+1.6 f0.3 | bluezone-0254-creaking-tree-005@0.13+1.8 g-7 p0.8 f0.6", "bw-rope-hang@6.1+1.6 p0.85 f0.3 | bluezone-0254-creaking-tree-005@0.13+1.8 g-7 p0.7 f0.6"])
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
      a=["articulate-wriggle-tortured-squishy-slime@0.19+1.1 p0.85 f0.3", "articulate-wriggle-tortured-squishy-slime@5.14+0.9 p0.85 f0.25", "articulate-wriggle-tortured-squishy-slime@2.36+0.6 p0.75 f0.2"])
sound("SlimeStep", -30, "EnemySteps", "Near", "A slime drags itself on", "Small wet slaps", every=0.12,
      a=["game-guts-flowed-on-wood-surface-light@0.47+0.22 l6000 f0.08", "game-guts-flowed-on-wood-surface-light@0.01+0.2 l6000 f0.08", "mattia-impact-slime-various-16 p1.2 l4500 f0.1"])
sound("SlimeWindup", -22, "Warnings", "Far", "A slime swells before it strikes", "Wet tension that grows", every=0.15,
      a=["articulate-wriggle-tortured-squishy-slime@0.19+0.6 p0.8 i0.3 f0.06", "articulate-wriggle-tortured-squishy-slime@5.14+0.6 p0.8 i0.3 f0.06"])
sound("SlimeAttack", -19, "Hazards", "Near", "A slime throws itself at the mage", "A heavy wet slap",
      a=["mattia-impact-slime-various-05 p0.85 | mattia-meat-blood-medium-movement-various-09@0.45+0.5 g-4", "mattia-impact-slime-various-22@0+0.5 p0.85 f0.2 | mattia-meat-blood-medium-movement-various-09@0.05+0.3 g-3"])
sound("SlimeHurt", -21, "Voices", "Near", "A slime is hit", "A short squelch", every=0.5,
      a=["mattia-liquid-splat-impact-slime-various-09 p1.15 f0.1", "articulate-wriggle-tortured-squishy-slime@1.49+0.25 p1.15", "mattia-impact-slime-various-63@0.09+0.35 p1.25 f0.1"])
sound("SlimeDeath", -17, "Deaths", "Far", "A slime bursts", "It falls apart into a puddle", every=0.08,
      a=["mattia-meat-blood-long-movement-various-19@0.1+1.4 p0.85 f0.5 | mattia-impact-slime-various-16 p0.7 | soundbits-splatter-splat-153#1 g-3",
         "rdgsfx007-humanoid-guts-04@0+1.1 p0.8 f0.4 | mattia-impact-slime-various-05 p0.7"])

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
      a=["airborne-exhale-ghost-evil-hostile-snarl-1@0.3+1.2 p1.35 i0.1 f0.3", "rdgsfx002-hisses-16@0.55+1.0 p0.7 i0.15 f0.3"])
sound("SporeShroomStep", -31, "EnemySteps", "Near", "A spore shroom waddles", "Soft fleshy thuds", every=0.12,
      a=["levan-fs-concrete-crouch-n-02 p0.7 l900 | game-guts-flowed-on-wood-surface-light@0.47+0.22 g-7 f0.08", "levan-fs-concrete-crouch-n-05 p0.7 l900 | game-guts-flowed-on-wood-surface-light@0.01+0.2 g-7 f0.08",
         "levan-fs-concrete-crouch-n-02 p0.62 l900 | mattia-impact-slime-various-16 g-9 f0.1"])
sound("SporeShroomWindup", -23, "Warnings", "Far", "A spore shroom fills itself before it shoots", "Air sucked in", every=0.15,
      a=["airborne-exhale-ghost-evil-hostile-snarl-1@0.24+0.6 rev p1.15 i0.2 f0.05", "rdgsfx002-creature-hiss-4@0.33+0.6 rev p0.75 i0.2 f0.05"])
sound("SporeShroomShot", -20, "Hazards", "Far", "A spore shroom spits its spores", "A wet puff", every=0.08,
      a=["rdgsfx002-creature-hiss-4@0.33+0.5 p1.15 f0.3 | mattia-impact-slime-various-63@0.09+0.35 g-2 f0.15", "rdgsfx002-hisses-11@0.2+0.5 p1.1 f0.3 | mattia-impact-slime-various-05 p1.2 g-3"])
sound("SporeShroomHurt", -21, "Voices", "Near", "A spore shroom is hit", "A squeal of air", every=0.5,
      a=["rdgsfx002-hisses-11@0.2+0.35 p1.35 f0.15 | mattia-liquid-splat-impact-slime-various-09 g-5", "airborne-exhale-ghost-evil-hostile-snarl-1@0.24+0.35 p1.6 i0.02 f0.15",
         "rdgsfx002-creature-hiss-4@0.33+0.35 p1.4 f0.15 | mattia-impact-slime-various-16 g-5"])
sound("SporeShroomDeath", -17, "Deaths", "Far", "A spore shroom collapses", "All the air goes out of it, then pulp", every=0.08,
      a=["airborne-exhale-ghost-evil-hostile-snarl-1@0.3+1.3 p0.95 s0.6 f0.5 | sound-smash-juicy-smash-07#1 g-4 f0.3",
         "rdgsfx002-hisses-16@0.55+1.2 p0.85 s0.6 f0.5 | rdgsfx007-humanoid-guts-04@1.0+0.8 g-3 f0.3"])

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
