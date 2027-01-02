"""What the Ranger and the Alchemist need to wear the clothes of everybody: where hats and rings sit, and the bodies under the robes."""

# Hero: (hat point, scale, pitch, bone of the ring, ring point, its pitch), as wardrobe_sheet.fits() gives them. +Y is his left here, and right in
# the engine. Only used until the same lines are in the table of RPGWardrobeComponent.cpp.
FITS = {
    "Ranger": ((0.4, 0.0, 133.0), 1.0, -5.0, "fist_l", (14.4, 33.5, 64.6), 0.0),
    "Alchemist": ((0.6, 0.0, 122.0), 1.08, -5.0, "fist_l", (20.4, 36.2, 48.4), 42.0),
}


def bodies(Body):
    """Rows for BODIES of clothes.py."""
    return {
        "Ranger": Body(dict(hip=(0, 7.8, 73), knee=(3.5, 9.2, 41.5), ankle=(-1, 10, 8), shoulder=(0, 15, 111), elbow=(-3.5, 23.5, 88), hand=(13, 29.5, 65.5), neck=117),
                       [(117.5, -0.8, 8.8, 9.4), (113, -0.8, 11.6, 15.0), (108, -0.6, 12.4, 17.6), (97, 0.4, 12.0, 15.6), (88, 0.4, 11.0, 13.4), (80, 0.2, 10.8, 13.0), (68, 0.2, 13.0, 17.6), (48, 0.2, 15.2, 18.8), (30, -0.2, 17.2, 20.4), (10, -0.8, 19.4, 22.2)],
                       (6.9, 6.1, 5.9, 6.7), 80, ("tail1", "tail2", 77, 54, 28)),
        "Alchemist": Body(dict(hip=(0, 9.6, 62), knee=(3.8, 11.4, 35.5), ankle=(-1, 12, 8), shoulder=(1.0, 18.5, 101.5), elbow=(-3, 28.5, 79.5), hand=(14, 35.5, 58), neck=107),
                          [(107.5, -0.6, 9.8, 10.6), (104, -0.6, 13.0, 18.0), (98.5, 0.0, 14.6, 21.0), (90, 1.6, 16.4, 20.6), (82, 3.0, 18.6, 20.6), (74, 4.4, 20.2, 21.0), (66, 3.6, 19.6, 21.0), (57, 2.0, 18.0, 21.6), (44, 1.6, 18.6, 22.8), (28, 1.0, 19.8, 24.2), (10, 0.0, 21.4, 25.8)],
                          (8.4, 7.8, 7.6, 9.2), 64),
    }
