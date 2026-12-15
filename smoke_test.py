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
from config import HEIGHT, INCOME_BASE, INCOME_INTERVAL, INCOME_PER_MELLOW, WIDTH  # noqa: E402
from game import Game  # noqa: E402


def config_secret_income():
    import config
    return config.INCOME_SECRET


def ev(g, typ, pos, **kw):
    g.handle_event(pygame.event.Event(typ, pos=pos, button=kw.pop("button", 1), **kw))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))

    # 1. platshållare när mappen är tom, och bakgrundsborttagning på en enfärgad bild
    empty = os.path.join(tmp, "tom")
    os.makedirs(empty)
    ph = mellows.load_catalog(empty)
    assert len([m for m in ph if not m.secret]) == 10 and len([m for m in ph if m.secret]) == 3
    img = pygame.Surface((200, 200)); img.fill((255, 255, 255))
    pygame.draw.circle(img, (200, 0, 0), (100, 100), 50)
    d = os.path.join(tmp, "bilder", "epic"); os.makedirs(d)
    pygame.image.save(img, os.path.join(d, "rod_boll.png"))
    cat = mellows.load_catalog(os.path.join(tmp, "bilder"))
    assert [(m.name, m.rarity) for m in cat if not m.secret] == [("Rod boll", "epic")], cat
    os.makedirs(os.path.join(tmp, "bilder", "secret", "legendary"))
    pygame.image.save(img, os.path.join(tmp, "bilder", "secret", "legendary", "02_stjarna.png"))
    pygame.image.save(img, os.path.join(tmp, "bilder", "secret", "01_lös.png"))
    sec = [m for m in mellows.load_catalog(os.path.join(tmp, "bilder")) if m.secret]
    assert [(m.name, m.rarity, m.id) for m in sec] == [("Lös", "rare", "secret/01_lös.png"),
                                                       ("Stjarna", "legendary", "secret/02_stjarna.png")], sec
    assert cat[0].surface.get_width() <= 102 and cat[0].surface.get_at((0, 0)).a == 0

    # 2. riktiga katalogen + spelet
    g = Game(screen)
    assert len(g.catalog) >= 1 and abs(g.money - 20) < 1e-6
    g.update(INCOME_INTERVAL - 0.1)
    assert abs(g.money - 20) < 1e-6                                   # inte än
    g.update(0.2)
    assert abs(g.money - (20 + INCOME_BASE)) < 1e-6                   # en utbetalning          # pengar tickar in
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
    g.shelf_level = 2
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

    # 5c. sälja: bekräftelse, pengar, hyllan töms på den sålda
    gs = Game(screen)
    gs = Game(screen)
    m = gs.by_id["common/cow.png"]
    gs.owned = {m.id: 1}; gs.shelf = [[None] * 6 for _ in range(3)]; gs.shelf[1][3] = m.id; gs.money = 0
    gs.tab = 2; gs.draw()
    sell_btn = [r for r, cb in gs.buttons if cb][0]
    ev(gs, pygame.MOUSEBUTTONDOWN, sell_btn.center)
    assert gs.confirm is m and gs.owned[m.id] == 1                    # inget sålt än
    gs.draw()
    no = [r for r, cb in gs.buttons][1]
    ev(gs, pygame.MOUSEBUTTONDOWN, no.center)
    assert gs.confirm is None and gs.owned[m.id] == 1 and gs.money == 0
    gs.draw(); ev(gs, pygame.MOUSEBUTTONDOWN, sell_btn.center); gs.draw()
    yes = [r for r, cb in gs.buttons][0]
    ev(gs, pygame.MOUSEBUTTONDOWN, yes.center)
    assert m.id not in gs.owned and gs.shelf[1][3] is None and gs.money == m.sell_price == 5
    # 5d. inkomst: grundinkomst + bara Mellows på hyllan ger pengar; såld/nedtagen slutar ge
    gi = Game(screen)
    gi.owned = {"common/cow.png": 2, "rare/purple_dog.png": 1}
    assert gi.income() == INCOME_BASE                                      # äger men inget på hyllan
    gi.shelf[0][0] = "common/cow.png"; gi.shelf[0][1] = "rare/purple_dog.png"
    assert abs(gi.income() - (INCOME_BASE + INCOME_PER_MELLOW["common"] + INCOME_PER_MELLOW["rare"])) < 1e-9
    gi.owned = {"common/cow.png": 1}; gi.shelf = [[None] * 7 for _ in range(4)]
    gi.money = 0; gi.update(3.5 * INCOME_INTERVAL)
    assert abs(gi.money - 3 * INCOME_BASE) < 1e-6                          # liggande i rutan ger inget
    gi.shelf[0][0] = "common/cow.png"; gi.money = 0; gi.pay_timer = 0; gi.update(3.5 * INCOME_INTERVAL)
    assert abs(gi.money - 3 * (INCOME_BASE + INCOME_PER_MELLOW["common"])) < 1e-6
    gi.floats = []; gi.pay_timer = 0; gi.update(INCOME_INTERVAL + 0.01)
    assert [f["text"] for f in gi.floats] == ["+1"] and (gi.floats[0]["r"], gi.floats[0]["c"]) == (0, 0)   # flytande siffra från Mellown på hyllan
    gi.tab = 1; gi.draw(); gi.update(0.7); gi.draw(); gi.update(2.0)
    assert gi.floats == []                                                 # tonat bort
    gi.sell(gi.by_id["common/cow.png"])
    assert gi.income() == INCOME_BASE and gi.shelf[0][0] is None
    gi.owned = {"common/cow.png": 2}; gi.shelf[0][0] = "common/cow.png"
    gi.sell(gi.by_id["common/cow.png"])                                    # säljer exemplaret i rutan, hyllan behålls
    assert gi.income() == INCOME_BASE + INCOME_PER_MELLOW["common"]
    gi.shelf[0][0] = None
    assert gi.income() == INCOME_BASE                                      # nedtagen från hyllan = ingen inkomst
    sec = [m for m in Game(screen).catalog if m.secret][0]
    gi.owned = {sec.id: 1}; gi.shelf[0][0] = sec.id
    assert gi.income() == INCOME_BASE + sec.income

    # 5e. uppgraderingar + inventorygräns + gammal sparfil med många Mellows
    import config
    save.write({})
    gu = Game(screen)
    assert gu.rows() * gu.cols() == 8 and gu.capacity() == 12
    gu.owned = {"common/cow.png": 12}; gu.money = 1e6
    gu.buy(gu.by_id["common/cow.png"])
    assert gu.owned["common/cow.png"] == 12                              # fullt
    gu.upgrade("inv"); gu.upgrade("shelf")
    assert gu.capacity() == 25 and gu.cols() == 6
    gu.buy(gu.by_id["common/cow.png"])
    assert gu.owned["common/cow.png"] == 13
    for _ in range(10):
        gu.upgrade("inv"); gu.upgrade("shelf")                           # tar slut vid sista nivån
    assert gu.inv_level == len(config.INVENTORY_LEVELS) - 1 and gu.shelf_level == len(config.SHELF_LEVELS) - 1
    gu.tab = 3; gu.draw(); gu.save()
    gv = Game(screen)
    assert gv.inv_level == gu.inv_level and gv.shelf_level == gu.shelf_level
    save.write({"money": 1, "owned": {"vanlig/ko.png": 40}, "shelf": [[None] * 6, [None] * 6, [None] * 5 + ["vanlig/ko.png"]]})
    go = Game(screen)                                                   # gammal 3x6-hylla, 40 > gräns 12
    assert go.owned["common/cow.png"] == 40 and go.shelf[2][5] == "common/cow.png"
    assert go.rows() >= 3 and go.cols() >= 6
    go.tab = 1; go.draw(); go.tab = 0; go.draw()
    save.write({})

    # 5f. Esc: stänger dialogen först, sedan spelet (och sparar)
    ge = Game(screen)
    ge.money = 4321
    ge.confirm = ge.catalog[0]
    ge.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert ge.confirm is None and ge.running
    ge.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert not ge.running and abs(Game(screen).money - 4321) < 1e-6
    save.write({})

    # 5h. hemliga: id oberoende av mapp, alltid 50 per utbetalning och eget pris; gamla id:n migreras
    assert mellows.migrate_id("secret/epic/platshallare1") == "secret/platshallare1"
    hs = [m for m in Game(screen).catalog if m.secret][0]
    assert hs.income == config_secret_income() and hs.price == 3000 and hs.rarity_name == "Secret" and hs.sell_price == 1500

    # 5g. hemliga Mellows: största hyllan helt full låser upp ALLA på en gång (ett firande); sparas
    save.write({})
    gk = Game(screen, ph)
    secrets = [m for m in gk.catalog if m.secret]
    plain = [m for m in gk.catalog if not m.secret][0]
    assert len(secrets) == 3 and not gk.unlocked and secrets[0].id not in {m.id for m in gk.shop_items()}
    gk.owned = {plain.id: 100}

    def fill(gm):
        for r in range(gm.rows()):
            for c in range(gm.cols()):
                gm.shelf[r][c] = plain.id
    fill(gk)
    gk.update(0.1)
    assert not gk.unlocked and not gk.celebrations                         # full hylla men inte största nivån
    gk.money = 1e7
    for _ in range(5):
        gk.upgrade("shelf")
    gk.update(0.1)
    assert not gk.unlocked                                                 # största nivån, men inte full
    gk.inv_level = 3                                                       # plats för 100: 99 ägda + plats för 1
    gk.owned = {plain.id: 99}
    fill(gk)
    gk.update(0.1)
    assert gk.unlocked == {m.id for m in secrets} and len(gk.celebrations) == 1
    assert sum(gk.owned.get(m.id, 0) for m in secrets) == 1 and gk.total_owned() == 100   # bara en fick plats
    assert {m.id for m in secrets} <= {m.id for m in gk.shop_items()}
    assert len(gk.celebrations[0]["ms"]) == 3 and len(gk.celebrations[0]["ungiven"]) == 2
    gk.draw(); gk.update(1.0); gk.draw()
    gk.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert not gk.celebrations and gk.running                              # Esc stänger bara firandet
    gk.update(0.1)
    assert not gk.celebrations                                             # inte igen medan den är full
    gk.save(); gl = Game(screen, ph); gl.update(0.1)
    assert not gl.celebrations and gl.unlocked == gk.unlocked              # inte heller efter omstart
    gk.tab = 2; gk.draw(); gk.tab = 0; gk.draw()
    extra = mellows.Mellow("secret/ny.png", "Ny", "rare", secrets[0].surface, secret=True)   # tillagd senare
    gn = Game(screen, ph + [extra])
    gn.update(0.1)
    assert not gn.celebrations                                             # hyllan är fortfarande "claimed"
    gn.shelf[0][0] = None; gn.update(0.1); fill(gn); gn.update(0.1)
    assert [m.id for m in gn.celebrations[0]["ms"]] == ["secret/ny.png"]
    save.write({})

    # 5i. titelskärm: Continue/New game, reset med bekräftelse, Esc
    save.write({"money": 99, "owned": {"common/cow.png": 3}, "shelf": [], "unlocked": ["secret/x.png"], "shelf_level": 2, "inv_level": 1})
    gt = Game(screen, title=True)
    assert gt.mode == "title" and gt.has_save
    gt.update(5.0); gt.draw()
    assert gt.money == 99 and len(gt.buttons) == 2                      # inga pengar tickar på titelskärmen
    gt.save()                                                           # skriver inte medan man är på titeln
    ev(gt, pygame.MOUSEBUTTONDOWN, gt.buttons[1][0].center)             # New game
    assert gt.mode == "reset"; gt.draw()
    labels = [r for r, cb in gt.buttons]
    ev(gt, pygame.MOUSEBUTTONDOWN, labels[1].center)                    # I want to play some more
    assert gt.mode == "title" and save.exists() and save.load()["money"] == 99
    gt.draw(); ev(gt, pygame.MOUSEBUTTONDOWN, gt.buttons[1][0].center); gt.draw()
    gt.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert gt.mode == "title" and gt.running and save.load()["money"] == 99    # Esc i bekräftelsen = tillbaka
    gt.draw(); ev(gt, pygame.MOUSEBUTTONDOWN, gt.buttons[1][0].center); gt.draw()
    ev(gt, pygame.MOUSEBUTTONDOWN, gt.buttons[0][0].center)             # Yes!!!!!!!!
    assert gt.mode == "play" and gt.money == config.START_MONEY and gt.owned == {} and gt.unlocked == set()
    assert gt.shelf_level == 0 and gt.inv_level == 0 and save.load()["money"] == config.START_MONEY
    gt = Game(screen, title=True); gt.draw()
    assert gt.has_save
    gt.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert not gt.running                                                # Esc på titeln stänger spelet
    save.delete()
    gn2 = Game(screen, title=True); gn2.draw()
    assert not gn2.has_save and len(gn2.buttons) == 1
    gn2.save(); assert not save.exists()                                # titeln skapar ingen sparfil
    ev(gn2, pygame.MOUSEBUTTONDOWN, gn2.buttons[0][0].center)
    assert gn2.mode == "play"
    save.write({})

    # 6. sparning
    g.save()
    g2 = Game(screen)
    assert g2.owned == g.owned and g2.shelf[2][0] == mid and abs(g2.money - g.money) < 1e-6
    assert os.path.exists(save.save_path())
    print("OK")


if __name__ == "__main__":
    main()
