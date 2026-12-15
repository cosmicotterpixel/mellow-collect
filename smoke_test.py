"""Röktest: kör spelet headless.   python smoke_test.py"""
import os
import sys
import tempfile

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
tmp = tempfile.mkdtemp(prefix="mellow-test-")
os.environ["MELLOW_HOME"] = os.path.join(tmp, "home")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame  # noqa: E402

import mellows  # noqa: E402
import save  # noqa: E402
from config import HEIGHT, INCOME_PER_SEC, WIDTH  # noqa: E402
from game import Game  # noqa: E402


def ev(g, typ, pos, **kw):
    g.handle_event(pygame.event.Event(typ, pos=pos, button=kw.pop("button", 1), **kw))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))

    # 1. platshållare när mappen är tom, och bakgrundsborttagning på en enfärgad bild
    empty = os.path.join(tmp, "tom")
    os.makedirs(empty)
    ph = mellows.load_catalog(empty)
    assert len(ph) == 10 and all(m.placeholder for m in ph)
    img = pygame.Surface((200, 200)); img.fill((255, 255, 255))
    pygame.draw.circle(img, (200, 0, 0), (100, 100), 50)
    d = os.path.join(tmp, "bilder", "epic"); os.makedirs(d)
    pygame.image.save(img, os.path.join(d, "rod_boll.png"))
    cat = mellows.load_catalog(os.path.join(tmp, "bilder"))
    assert [(m.name, m.rarity) for m in cat] == [("Rod boll", "epic")], cat
    assert cat[0].surface.get_width() <= 102 and cat[0].surface.get_at((0, 0)).a == 0

    # 2. riktiga katalogen + spelet
    g = Game(screen)
    assert len(g.catalog) >= 1 and abs(g.money - 20) < 1e-6
    g.update(10.0)
    assert abs(g.money - (20 + 10 * INCOME_PER_SEC)) < 1e-6          # pengar tickar in
    g.draw()

    # 3. köp
    m = g.catalog[0]
    g.money = m.price + 5
    g.buy(m)
    assert g.owned[m.id] == 1 and abs(g.money - 5) < 1e-6
    g.money = 0
    g.buy(m)
    assert g.owned[m.id] == 1                                         # för lite pengar

    # 4. hyllan: dra från samlingen, byt plats, ta ner
    g.tab = 1
    g.draw()
    rect, mid = g.tray_hits[0]
    ev(g, pygame.MOUSEBUTTONDOWN, rect.center)
    assert g.drag
    dst = g.slot_rect(0, 2).center
    ev(g, pygame.MOUSEBUTTONUP, dst)
    assert g.shelf[0][2] == mid and not g.drag
    g.draw()
    ev(g, pygame.MOUSEBUTTONDOWN, dst)
    ev(g, pygame.MOUSEBUTTONUP, g.slot_rect(1, 4).center)
    assert g.shelf[0][2] is None and g.shelf[1][4] == mid
    ev(g, pygame.MOUSEBUTTONDOWN, g.slot_rect(1, 4).center, button=3)
    assert g.shelf[1][4] is None
    g.shelf[2][0] = mid
    g.draw()

    # 5. samling + alla flikar ritas
    for t in range(3):
        g.tab = t
        g.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, y=-1, x=0))
        g.draw()

    # 5b. gammal sparfil med gamla filnamn följer med
    save.write({"money": 7, "owned": {"vanlig/ko.png": 2, "vanlig/cow.png": 1, "sallsynt/purple_dog.png": 1}, "shelf": [["vanlig/ko.png"]]})
    g3 = Game(screen)
    assert g3.owned == {"common/cow.png": 3, "rare/purple_dog.png": 1} and g3.shelf[0][0] == "common/cow.png"
    assert {m.rarity for m in g3.catalog} >= {"common", "rare"}
    assert {m.name for m in g3.catalog} >= {"Cow", "Black dog", "Banana", "Bigfoot", "Frog", "Penguin", "Panda"}
    g.save()

    # 6. sparning
    g.save()
    g2 = Game(screen)
    assert g2.owned == g.owned and g2.shelf[2][0] == mid and abs(g2.money - g.money) < 1e-6
    assert os.path.exists(save.save_path())
    print("OK")


if __name__ == "__main__":
    main()
