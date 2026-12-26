# SPDX-License-Identifier: GPL-3.0-or-later

"""2 Free Infinite-Resolution Procedural Animated Gobo Presets for GoboCraft Lite."""

GOBO_PRESETS = {
    "VENETIAN_BLINDS": {
        "label": "Noir Venetian Blinds",
        "description": "Iconic film-noir horizontal window blind slats with adjustable openness",
        "scale": 8.0,
        "density": 0.48,
        "sharpness": 0.92,
        "rotation": 0.0,
        "softness": 0.025,
        "energy": 2800.0,
        "color": (1.0, 0.86, 0.68),
        "animate": False,
        "speed": 0.2,
    },
    "DAPPLED_FOLIAGE": {
        "label": "Swaying Forest Leaves",
        "description": "Organic multi-scale dappled tree canopy shadows with live wind sway animation",
        "scale": 14.0,
        "density": 0.58,
        "sharpness": 0.86,
        "rotation": 0.0,
        "softness": 0.032,
        "energy": 3400.0,
        "color": (1.0, 0.94, 0.78),
        "animate": True,
        "speed": 0.35,
    },
}

GOBO_ITEMS = [
    (k, v["label"], v["description"])
    for k, v in GOBO_PRESETS.items()
]
