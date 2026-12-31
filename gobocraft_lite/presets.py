# SPDX-License-Identifier: GPL-3.0-or-later

"""3 free procedural animated Gobo presets for GoboCraft Lite v2.0."""

GOBO_PRESETS = {
    "VENETIAN_BLINDS": {
        "label": "Noir Venetian Blinds",
        "short": "Noir Blinds",
        "description": "Film-noir horizontal window blind slats with adjustable openness",
        "scale": 8.0,
        "density": 0.48,
        "sharpness": 0.92,
        "rotation": 0.0,
        "softness": 0.024,
        "energy": 2800.0,
        "kelvin": 3600,
        "color": (1.0, 0.86, 0.68),
        "animate": False,
        "speed": 0.2,
    },
    "DAPPLED_FOLIAGE": {
        "label": "Swaying Forest Leaves",
        "short": "Forest Leaves",
        "description": "Multi-scale dappled tree canopy shadows with live wind sway animation",
        "scale": 14.0,
        "density": 0.58,
        "sharpness": 0.86,
        "rotation": 0.0,
        "softness": 0.032,
        "energy": 3400.0,
        "kelvin": 5200,
        "color": (1.0, 0.94, 0.78),
        "animate": True,
        "speed": 0.35,
    },
    "WINDOW_MULLIONS": {
        "label": "Studio Loft Window",
        "short": "Loft Window",
        "description": "Classic studio/loft mullion grid window casting crisp sunlit shafts",
        "scale": 3.0,
        "density": 0.22,
        "sharpness": 0.96,
        "rotation": 0.0,
        "softness": 0.028,
        "energy": 2600.0,
        "kelvin": 5400,
        "color": (1.0, 0.92, 0.80),
        "animate": False,
        "speed": 0.0,
    },
}

GOBO_ITEMS = [
    (k, v["label"], v["description"])
    for k, v in GOBO_PRESETS.items()
]
