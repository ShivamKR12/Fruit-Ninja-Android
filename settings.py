# settings.py

import os
import sys


FPS = 60

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (100, 100, 100)
RED = (240, 50, 50)
GOLD = (255, 244, 212)  # Warm honey-cream accent harmonizing with natural bamboo wood (no harsh gold!)

FRUIT_COLORS = {
    'melon': (46, 204, 113),
    'orange': (230, 126, 34),
    'pomegranate': (192, 57, 43),
    'guava': (241, 196, 15),
    'bomb': (243, 156, 18)
}

FRUIT_NAMES = ['melon', 'orange', 'pomegranate', 'guava', 'bomb']

COMBO_COLORS = [
    (255, 246, 220),  # Warm Cream
    (0, 210, 255),    # Sky Blue / Cyan
    (255, 92, 82),    # Warm Coral Red
    (82, 224, 118),   # Fresh Lime Green
    (255, 118, 198),  # Bright Berry Pink
    (255, 158, 56),   # Tangerine Orange
    (186, 134, 255),  # Soft Grape
]


def resource_path(relative_path):
    """Get the absolute path to a resource file, supporting PyInstaller, Buildozer and Android."""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, "assets", relative_path)
