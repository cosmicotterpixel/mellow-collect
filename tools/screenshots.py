"""Tar skärmdumpar av butiken, hyllan och samlingen (headless).   python tools/screenshots.py [mapp]"""
import os
import sys
import tempfile

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["MELLOW_HOME"] = tempfile.mkdtemp(prefix="mellow-shot-")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import pygame  # noqa: E402

from config import HEIGHT, WIDTH  # noqa: E402
from game import Game  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else "screenshots"
os.makedirs(out, exist_ok=True)
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
g = Game(screen)
g.money = 137
g.shelf_level = 1
ids = [m.id for m in g.catalog]
for i in ids[:6]:
    g.owned[i] = 1
g.owned[ids[0]] = 2
layout = [(0, 1, ids[0]), (0, 3, ids[1]), (0, 4, ids[2]), (1, 2, ids[4])]
for r, c, i in layout:
    g.shelf[r][c] = i
for name, tab in (("butik", 0), ("hylla", 1), ("samling", 2)):
    g.tab = tab
    g.mouse = (WIDTH // 2, 300)
    g.draw()
    pygame.image.save(screen, os.path.join(out, name + ".png"))
g.tab = 2
g.confirm = g.by_id[ids[1]]
g.draw()
pygame.image.save(screen, os.path.join(out, "salj.png"))
g.confirm = None
g.tab = 3
g.draw()
pygame.image.save(screen, os.path.join(out, "uppgradera.png"))
g.confirm = None
g.tab = 1
g.pay_timer = 0
g.update(3.01)
g.update(0.5)
g.draw()
pygame.image.save(screen, os.path.join(out, "hylla_pengar.png"))
g.floats = []
g.draw()
g.celebrations = [{"ms": [m for m in g.catalog if m.secret], "ungiven": [], "t": 1.4}]
g._start_confetti()
g.draw()
pygame.image.save(screen, os.path.join(out, "unlock.png"))
g.save()
gt = Game(screen, title=True)
gt.clock_t = 0.6
gt.mouse = (0, 0)
gt.draw()
pygame.image.save(screen, os.path.join(out, "title.png"))
gt.mode = "reset"
gt.draw()
pygame.image.save(screen, os.path.join(out, "reset.png"))
print("Sparade skärmdumpar i", out)
