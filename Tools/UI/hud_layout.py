"""Where everything lies in the block of the player, in art pixels. The same numbers are at the top of RPGHudPaint.cpp: change both together.

Used by hud_forge.py, which sculpts the frames in Blender, by hud.py, which paints what moves in them, and by hud_mockup.py.
"""

BLOCK = (300, 110)
CLASSES = ("Mage", "Warrior", "Guardian", "Assassin")

# x, y, width, height of what fills up.
HEALTH = (84, 14, 184, 18)
RESOURCE = (88, 43, 126, 14)
# The channel of experience runs around the head.
CREST = (44, 46)
CHANNEL = (31.6, 36.8)
LEVEL = (44, 91)
# The stone that burns while the weapon's own attack is ready.
STONE = (229, 50)
STONE_RADIUS = 6.6
STONE_KEY = (246, 43)
# Stamina, in a slim channel under the bar of the class.
STAMINA = (92, 65, 118, 5)
# The flasks, for life and for what the class pays with: the corner of each picture, and from there the number of sips and the key.
FLASK = (26, 36)
FLASKS = ((86, 72), (130, 72))
SIPS = (33, 8)
FLASK_KEY = (33, 19)
FLASK_BELLY = (13, 23.5, 9.4)
# The blood that is carried: a drop, and the number to the right of it.
DROP = (16, 20)
DROP_AT = (176, 76)
BLOOD_AT = (195, 82)
# The oath hangs from the end of the vessel. The corner of its picture, and the middle of the wax in it.
OATH = (36, 52)
OATH_AT = (254, 34)
OATH_WAX = (18, 29)
# From the middle of the wax: the three steps of fervour.
STEPS = ((-11.5, 10.0), (0.0, 15.4), (11.5, 10.0))
SCROLL = (200, 80)
SCROLL_AT = (92, 96)

BOSS_LONG, BOSS_CAP, BOSS_TALL, BOSS_HIGH, BOSS_TOP = 288, 44, 30, 10, 10
BOSS_CREST = (104, 46)

# The night. The bell swings through so many pictures, BELL wide each.
BELL = (64, 62)
BELL_SWINGS = (-26, -13, 0, 13, 26)
# The clock of an event hangs from the upper edge. Its fuse is a cell in it.
CLOCK = (232, 46)
FUSE = (32, 27, 168, 7)
# A seal of the castle in its lock, with half a chain on both sides.
LOCK = (58, 58)
BRAZIER = (44, 46)
FLOURISH = (240, 24)
# Signs at the edge of the screen, one for each direction, clockwise from the right.
POINTER, POINTER_WAYS = 40, 16
