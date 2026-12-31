"""How sounds share the mixer. import_audio.py turns this into assets and check_sounds.py plays through it, so it needs no imports.

The rest of the rules, how often one cue may play and how a crowd gets quieter, is in Source/RPG/Audio/RPGAudioMixer.cpp.
"""

# How many sounds of a group may play at once, and which one gives way (names of unreal.MaxConcurrentResolutionRule).
GROUPS = {
    "Music": (4, "STOP_OLDEST"),
    "Loops": (12, "STOP_OLDEST"),
    # What flies, streams or stays open. Apart from Loops, or a full sky would silence the ambience, which never starts again.
    "Flights": (8, "STOP_OLDEST"),
    "Casts": (6, "STOP_OLDEST"),
    "Explosions": (6, "STOP_FARTHEST_THEN_OLDEST"),
    "Impacts": (6, "STOP_FARTHEST_THEN_OLDEST"),
    "Hits": (6, "STOP_FARTHEST_THEN_OLDEST"),
    "Gore": (6, "STOP_FARTHEST_THEN_OLDEST"),
    "Hazards": (5, "STOP_FARTHEST_THEN_OLDEST"),
    "Warnings": (3, "STOP_FARTHEST_THEN_OLDEST"),
    "Whistles": (4, "STOP_OLDEST"),
    "EnemySteps": (4, "STOP_FARTHEST_THEN_OLDEST"),
    "Voices": (3, "STOP_FARTHEST_THEN_OLDEST"),
    "Deaths": (4, "STOP_OLDEST"),
    "Drips": (3, "STOP_OLDEST"),
    "Steps": (3, "STOP_OLDEST"),
    "Pickups": (5, "STOP_OLDEST"),
    "Interface": (3, "STOP_OLDEST"),
    "Spots": (2, "PREVENT_NEW"),
    "Important": (8, "STOP_OLDEST"),
}

# Name: (full volume within, silent after that many cm more). The listener stands at the player, not at the camera.
SPACES = {"Near": (350.0, 2000.0), "Far": (700.0, 3300.0), "Boss": (1400.0, 7000.0)}

# What survives when the engine runs out of voices. The default is 1.
PRIORITIES = {"Music": 100.0, "Important": 10.0, "Loops": 5.0, "Flights": 4.0, "Explosions": 3.0, "Warnings": 3.0, "Deaths": 3.0, "Voices": 2.0, "Steps": 0.5, "EnemySteps": 0.4, "Drips": 0.2}
