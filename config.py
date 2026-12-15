"""Spelets inställningar – ändra gärna här (priser, hur snabbt pengarna kommer, hyllans storlek)."""
import os

WIDTH, HEIGHT = 1024, 720
INCOME_PER_SEC = 1.0          # kronor per sekund medan spelet är igång
START_MONEY = 20
SHELF_ROWS, SHELF_COLS = 3, 6

ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "mellows")

# nyckel = mappnamn under assets/mellows/, namn, pris i kronor, färg
RARITIES = [
    ("vanlig",      "Vanlig",      10,   (150, 190, 150)),
    ("ovanlig",     "Ovanlig",     40,   (110, 170, 225)),
    ("sallsynt",    "Sällsynt",    150,  (160, 120, 215)),
    ("episk",       "Episk",       500,  (230, 110, 175)),
    ("legendarisk", "Legendarisk", 2000, (240, 185, 60)),
]
