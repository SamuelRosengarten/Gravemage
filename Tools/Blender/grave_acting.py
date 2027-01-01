"""The old performances of the Red Courtyard for the new bodies of gravefolk.py. Registered by animations.py."""

import acting
from grown import grown

ACTORS = dict(
    bowman=grown(acting.Archer, (0, 50, 88, 126, 200), (0, 66, 108, 138, 215), (1.1, 1.06), 1.15, (1.15, 1.1, 1.32)),
    sergeant=grown(acting.Veteran, (0, 45, 84, 124, 200), (0, 63, 107, 137, 215), (1.06, 1.0), 1.2, (1.2, 1.1, 1.4)),
    commander=grown(acting.Captain, (0, 54, 98, 142, 220), (0, 68, 112, 149, 228), (1.04, 1.0), 1.15, (1.15, 1.1, 1.26)),
    lord=grown(acting.Ruler, (0, 58, 112, 162, 230), (0, 70, 118, 156, 222), (1.02, 0.98), 1.12, (1.1, 1.1, 1.2)),
)
