"""Spelets inställningar – ändra gärna här (priser, hur snabbt pengarna kommer, hyllans storlek)."""
import os

WIDTH, HEIGHT = 1024, 720
INCOME_INTERVAL = 3.0         # sekunder mellan utbetalningarna (beloppen nedan gäller per utbetalning)
INCOME_BASE = 0.5             # kr per utbetalning i grundinkomst, så man inte fastnar utan Mellows och pengar
# kr per utbetalning som varje ägd Mellow ger medan spelet är igång (hela samlingen räknas, även det som ligger i rutan)
INCOME_SECRET = 50            # kr per utbetalning för varje hemlig Mellow, oavsett mapp/sällsynthet
SECRET_PRICE = 3000            # pris i butiken (när upplåst); säljpris = SELL_FRACTION av det
SECRET_COLOR = (70, 190, 190)
INCOME_PER_MELLOW = {"common": 1, "uncommon": 3, "rare": 10, "epic": 20, "legendary": 30}
START_MONEY = 20
SELL_FRACTION = 0.5           # man får så här stor del av köppriset när man säljer en Mellow

# Hyllan: (hyllplan, platser per plan, pris i kr). Nivå 0 är gratis (start).
SHELF_LEVELS = [(2, 4, 0), (2, 6, 200), (3, 6, 800), (4, 7, 3000)]
# Inventory: (max antal Mellows man kan äga, pris i kr). Nivå 0 är gratis (start).
INVENTORY_LEVELS = [(12, 0), (25, 100), (50, 500), (100, 2000), (200, 8000)]

ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "mellows")

# nyckel = mappnamn under assets/mellows/, namn, pris i kronor, färg
RARITIES = [
    ("common",      "Common",         10,   (150, 190, 150)),
    ("uncommon",    "Uncommon",      40,   (110, 170, 225)),
    ("rare",        "Rare",         150,  (160, 120, 215)),
    ("epic",        "Epic",            500,  (230, 110, 175)),
    ("legendary",   "Legendary", 2000, (240, 185, 60)),
]
