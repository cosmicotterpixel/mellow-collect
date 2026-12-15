"""Laddar Mellow-bilderna från assets/mellows/ och sköter sällsynhet och skalning.

Varje bildfil i en sällsynhetsmapp (vanlig/, ovanlig/, ...) blir automatiskt en Mellow.
Saknas bilder helt visas tydligt märkta platshållare."""
import os
import re

import pygame

from config import ASSET_DIR, INCOME_PER_MELLOW, INCOME_SECRET, SECRET_COLOR, SECRET_PRICE, RARITIES, SELL_FRACTION

EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")
RARITY = {k: {"key": k, "name": n, "price": p, "color": c, "order": i} for i, (k, n, p, c) in enumerate(RARITIES)}
# äldre id:n (mapp/filnamn) -> nuvarande, så att gamla sparfiler följer med när något döpts om
RENAMED = {
    "vanlig/ko.png": "vanlig/cow.png", "vanlig/groda.png": "vanlig/frog.png",
    "vanlig/pingvin.png": "vanlig/penguin.png", "vanlig/lurvis.png": "vanlig/bigfoot.png",
    "vanlig/hund.png": "vanlig/black_dog.png", "vanlig/smajlis.png": "vanlig/banana.png",
}
# svenska mappnamn (och engelska i plural/versaler) som fortfarande känns igen
ALIASES = {"vanlig": "common", "ovanlig": "uncommon", "sallsynt": "rare", "episk": "epic", "legendarisk": "legendary"}


def migrate_id(mid):
    """Gammalt Mellow-id från en sparfil -> nuvarande id (t.ex. vanlig/ko.png -> common/cow.png)."""
    mid = RENAMED.get(mid, mid)
    folder, _, rest = mid.partition("/")
    if folder == "secret":                      # äldre id: secret/<rarity>/fil -> secret/fil
        return "secret/" + rest.rpartition("/")[2]
    return f"{ALIASES.get(folder, folder)}/{rest}"


BASE = 384          # största sida när bilden normaliseras


class Mellow:
    def __init__(self, mid, name, rarity, surface, placeholder=False, secret=False):
        self.id, self.name, self.rarity = mid, name, rarity
        self.secret = secret
        self.surface, self.placeholder = surface, placeholder
        self._cache = {}

    @property
    def price(self):
        return SECRET_PRICE if self.secret else RARITY[self.rarity]["price"]

    @property
    def income(self):
        return INCOME_SECRET if self.secret else INCOME_PER_MELLOW.get(self.rarity, 0)

    @property
    def rarity_name(self):
        """Det som visas i spelet: hemliga Mellows heter alltid Secret (sällsyntheten styr bara pris och färg)."""
        return "Secret" if self.secret else RARITY[self.rarity]["name"]

    @property
    def sell_price(self):
        return max(1, round(self.price * SELL_FRACTION))

    @property
    def color(self):
        return SECRET_COLOR if self.secret else RARITY[self.rarity]["color"]

    def sprite(self, size):
        """Bilden skalad så att den får plats i size x size (behåller proportionerna)."""
        s = self._cache.get(size)
        if s is None:
            w, h = self.surface.get_size()
            k = size / max(w, h)
            s = pygame.transform.smoothscale(self.surface, (max(1, round(w * k)), max(1, round(h * k))))
            self._cache[size] = s
        return s

    def silhouette(self, size):
        key = ("sil", size)
        s = self._cache.get(key)
        if s is None:
            s = pygame.mask.from_surface(self.sprite(size), 60).to_surface(setcolor=(70, 60, 90, 255),
                                                                           unsetcolor=(0, 0, 0, 0))
            self._cache[key] = s
        return s


def _norm(name):
    n = name.lower().replace("ä", "a").replace("å", "a").replace("ö", "o").strip()
    return ALIASES.get(n, n)


def remove_background(img, tol=48):
    """Gör vit/enfärgad bakgrund transparent (fyller inåt från kanterna) och beskär.
    Bilder som redan har genomskinlig bakgrund lämnas orörda (förutom beskärning)."""
    img = img.convert_alpha()
    w, h = img.get_size()
    if max(w, h) > BASE:
        k = BASE / max(w, h)
        img = pygame.transform.smoothscale(img, (max(1, round(w * k)), max(1, round(h * k))))
        w, h = img.get_size()
    corners = [img.get_at(p) for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
    if all(c.a > 200 for c in corners):
        bg = tuple(sum(c[i] for c in corners) // 4 for i in range(3))
        if all(sum(abs(c[i] - bg[i]) for i in range(3)) < tol for c in corners):
            px = pygame.PixelArray(img)
            seen = bytearray(w * h)
            stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
            while stack:
                x, y = stack.pop()
                i = y * w + x
                if seen[i]:
                    continue
                seen[i] = 1
                c = img.unmap_rgb(px[x, y])
                if sum(abs(c[j] - bg[j]) for j in range(3)) > tol:
                    continue
                px[x, y] = (0, 0, 0, 0)
                if x > 0: stack.append((x - 1, y))
                if x < w - 1: stack.append((x + 1, y))
                if y > 0: stack.append((x, y - 1))
                if y < h - 1: stack.append((x, y + 1))
            px.close()
    r = img.get_bounding_rect(min_alpha=20)
    if r.w < 2 or r.h < 2:
        return img
    return img.subsurface(r).copy()


def _pretty(fname):
    base = os.path.splitext(fname)[0]
    base = re.sub(r"^\d+[_\- ]+", "", base)          # "01_stjarna" -> "stjarna" (siffror styr bara ordningen)
    base = base.replace("_", " ").replace("-", " ").strip()
    return base[:1].upper() + base[1:] if base else fname


def _placeholder(rarity, n, secret=False):
    col = RARITY[rarity]["color"]
    s = pygame.Surface((200, 190), pygame.SRCALPHA)
    pygame.draw.ellipse(s, tuple(int(c * 0.7) for c in col), (4, 14, 192, 172))
    pygame.draw.ellipse(s, col, (8, 8, 184, 168))
    for x in (68, 132):
        pygame.draw.circle(s, (40, 30, 50), (x, 76), 9)
        pygame.draw.circle(s, (255, 255, 255), (x + 3, 73), 3)
    pygame.draw.arc(s, (40, 30, 50), (80, 82, 40, 28), 3.5, 5.9, 3)
    pygame.draw.circle(s, tuple(min(255, c + 40) for c in col), (45, 100), 10)
    pygame.draw.circle(s, tuple(min(255, c + 40) for c in col), (155, 100), 10)
    f = pygame.font.Font(None, 26)
    for i, line in enumerate(("SECRET", "PLACEHOLDER") if secret else ("PLACEHOLDER",)):
        t = f.render(line, True, (60, 40, 70))
        s.blit(t, t.get_rect(center=(100, 128 + 20 * i + (0 if secret else 12))))
    if secret:
        pygame.draw.polygon(s, (255, 255, 255), [(100, 26), (108, 46), (130, 48), (113, 62), (119, 84), (100, 72), (81, 84), (87, 62), (70, 48), (92, 46)])
    return s


def _read_folder(folder, rarity, out, prefix="", secret=False):
    for fname in sorted(os.listdir(folder)):
        fp = os.path.join(folder, fname)
        if not (os.path.isfile(fp) and fname.lower().endswith(EXTS)) or fname.startswith("."):
            continue
        try:
            surf = remove_background(pygame.image.load(fp))
        except (pygame.error, OSError):
            print("Kunde inte läsa bilden:", fp)
            continue
        mid = f"secret/{fname}" if secret else f"{prefix}{rarity}/{fname}"   # hemliga: id oberoende av mapp
        out.append(Mellow(mid, _pretty(fname), rarity, surf, secret=secret))


def load_catalog(asset_dir=None):
    """Returnerar listan med Mellows: vanliga sorterade efter sällsynhet och namn, därefter de hemliga
    (assets/mellows/secret/<sällsynhet>/) i den ordning de låses upp (filnamnets ordning)."""
    asset_dir = asset_dir or ASSET_DIR
    out = []
    # undermapp = sällsynhet; bilder direkt i assets/mellows/ räknas som common
    folders = []
    secret_dir = None
    if os.path.isdir(asset_dir):
        folders.append(("common", asset_dir))
        for entry in sorted(os.listdir(asset_dir)):
            p = os.path.join(asset_dir, entry)
            if os.path.isdir(p) and entry.lower() == "secret":
                secret_dir = p
            elif os.path.isdir(p) and _norm(entry) in RARITY:
                folders.append((_norm(entry), p))
    for rarity, folder in folders:
        _read_folder(folder, rarity, out)
    if not out:
        for k, *_ in RARITIES:
            for n in (1, 2):
                out.append(Mellow(f"{k}/platshallare{n}", f"Placeholder {n}", k, _placeholder(k, n), True))
    out.sort(key=lambda m: (RARITY[m.rarity]["order"], m.name.lower()))
    secrets = []
    if secret_dir:                                  # secret/<sällsynhet>/bild.png; lösa bilder i secret/ räknas som rare
        _read_folder(secret_dir, "rare", secrets, "secret/", True)
        for entry in sorted(os.listdir(secret_dir)):
            p = os.path.join(secret_dir, entry)
            if os.path.isdir(p) and _norm(entry) in RARITY:
                _read_folder(p, _norm(entry), secrets, "secret/", True)
    if not secrets:
        for n, k in enumerate(("epic", "epic", "legendary"), 1):
            secrets.append(Mellow(f"secret/platshallare{n}", f"Secret placeholder {n}", k,
                                  _placeholder(k, n, True), True, True))
    secrets.sort(key=lambda m: os.path.basename(m.id).lower())
    return out + secrets
