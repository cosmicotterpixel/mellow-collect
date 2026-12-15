"""Mellow Collect – spelet: butik, hylla och samling."""
import math
import random

import pygame

import save
from audio import Audio
from config import (HEIGHT, INCOME_BASE, SECRET_COLOR, INCOME_INTERVAL, INVENTORY_LEVELS, SHELF_LEVELS, START_MONEY, WIDTH)
from mellows import RARITY, load_catalog, migrate_id

BG = (253, 243, 236)
INK = (70, 55, 90)
SOFT = (140, 125, 160)
PANEL = (255, 250, 246)
WOOD = (196, 150, 108)
WOOD_DARK = (150, 106, 70)
GREEN = (110, 190, 130)
GREY = (200, 195, 205)
TABS = ["Shop", "Shelf", "Collection", "Upgrades"]
MAX_ROWS = max(r for r, _, _ in SHELF_LEVELS)
MAX_COLS = max(c for _, c, _ in SHELF_LEVELS)
FLOAT_TIME = 1.6                  # sekunder som en flytande siffra syns
TOP = 70


def num(n):
    return f"{int(n):,}"


def coins(n):
    return f"{num(n)} coin" + ("" if int(n) == 1 else "s")


class Game:
    def __init__(self, screen, catalog=None, title=False):
        self.screen = screen
        self.running = True
        self.audio = Audio()
        self.catalog = catalog if catalog is not None else load_catalog()
        self.by_id = {m.id: m for m in self.catalog}
        self.f_big = pygame.font.Font(None, 44)
        self.f = pygame.font.Font(None, 28)
        self.f_small = pygame.font.Font(None, 22)
        self.f_title = pygame.font.Font(None, 110)
        self.mode = "title" if title else "play"     # "title" | "reset" (bekräftelsen) | "play"
        self.has_save = save.exists()
        self.mouse = (0, 0)
        self.clock_t = 0.0
        self.buttons = []                      # (rect, callback) för det som ritades senast
        self._load_state()

    def _load_state(self):
        """Läser sparfilen (eller startar från början om den saknas)."""
        self.tab = 0
        self.scroll = [0.0, 0.0, 0.0, 0.0]          # butik, (hylla-fack), samling
        self.tray_scroll = 0.0
        self.celebrations = []                 # väntande upplåsningar: {"ms", "ungiven", "t"}
        self.confetti = []
        self.confirm = None                    # Mellow som man håller på att sälja
        self.drag = None                       # {"id", "from": ("tray",) | ("slot", r, c)}
        self.flash = ("", 0.0)
        self.save_timer = 0.0
        self.pay_timer = 0.0
        self.floats = []                       # flytande "+N" från Mellows på hyllan: {"r", "c", "text", "t"}

        data = save.load()
        self.money = float(data.get("money", START_MONEY))
        self.owned = {}
        for k, v in data.get("owned", {}).items():
            if isinstance(v, int) and v > 0:
                k = migrate_id(k)
                self.owned[k] = self.owned.get(k, 0) + v
        self.shelf = [[None] * MAX_COLS for _ in range(MAX_ROWS)]
        for r, row in enumerate(data.get("shelf", [])[:MAX_ROWS]):
            for c, mid in enumerate(row[:MAX_COLS]):
                self.shelf[r][c] = migrate_id(mid) if isinstance(mid, str) else None
        self.unlocked = {k for k in data.get("unlocked", []) if isinstance(k, str)}
        self.shelf_claimed = bool(data.get("shelf_claimed", False))   # hyllan är full och har redan gett sin hemliga Mellow
        self.shelf_level = self._clamp(data.get("shelf_level", 0), SHELF_LEVELS)
        self.inv_level = self._clamp(data.get("inv_level", 0), INVENTORY_LEVELS)
        for r, row in enumerate(self.shelf):          # gammal sparfil: hyllan växer så att inget hamnar utanför
            for c, mid in enumerate(row):
                while mid and self.shelf_level < len(SHELF_LEVELS) - 1 and (
                        r >= SHELF_LEVELS[self.shelf_level][0] or c >= SHELF_LEVELS[self.shelf_level][1]):
                    self.shelf_level += 1
        self._fix_shelf()

    # ---------- data ----------
    def _fix_shelf(self):
        """Hyllan får aldrig ha fler av en Mellow än man äger."""
        used = {}
        for row in self.shelf:
            for c, mid in enumerate(row):
                if mid is None:
                    continue
                used[mid] = used.get(mid, 0) + 1
                if used[mid] > self.owned.get(mid, 0):
                    row[c] = None

    @staticmethod
    def _clamp(v, levels):
        return max(0, min(int(v) if isinstance(v, (int, float)) else 0, len(levels) - 1))

    def rows(self):
        return SHELF_LEVELS[self.shelf_level][0]

    def cols(self):
        return SHELF_LEVELS[self.shelf_level][1]

    def capacity(self):
        return INVENTORY_LEVELS[self.inv_level][0]

    def total_owned(self):
        return sum(self.owned.values())

    def upgrade(self, what):
        levels, lvl = (SHELF_LEVELS, self.shelf_level) if what == "shelf" else (INVENTORY_LEVELS, self.inv_level)
        if lvl >= len(levels) - 1:
            return
        price = levels[lvl + 1][-1]
        if self.money < price:
            self.audio.play("no")
            self.say(f"You need {coins(price - self.money)} more")
            return
        self.money -= price
        if what == "shelf":
            self.shelf_level += 1
            self.say(f"Bigger shelf! Now {self.rows() * self.cols()} slots")
        else:
            self.inv_level += 1
            self.say(f"Bigger inventory! Room for {self.capacity()} Mellows")
        self.audio.play("rare")
        self.save()

    def shop_items(self):
        """Allt som går att köpa: vanliga Mellows och de hemliga som är upplåsta."""
        return [m for m in self.catalog if not m.secret or m.id in self.unlocked]

    def shelf_full(self):
        return all(self.shelf[r][c] in self.by_id for r in range(self.rows()) for c in range(self.cols()))

    def check_unlock(self):
        """Största hyllan helt fylld -> ALLA låsta hemliga Mellows låses upp på en gång (ett firande) och ges
        till spelaren så långt inventory räcker; resten blir köpbara. Tar man ner något och fyller igen
        låses eventuella nya hemliga upp."""
        if self.shelf_level < len(SHELF_LEVELS) - 1 or not self.shelf_full():
            if self.shelf_claimed:
                self.shelf_claimed = False
                self.save()
            return
        if self.shelf_claimed:
            return
        locked = [m for m in self.catalog if m.secret and m.id not in self.unlocked]
        if not locked:
            return
        self.shelf_claimed = True
        given, ungiven = [], []
        for m in locked:
            self.unlocked.add(m.id)
            if self.total_owned() < self.capacity():
                self.owned[m.id] = self.owned.get(m.id, 0) + 1
                given.append(m)
            else:
                ungiven.append(m)
        self.celebrations.append({"ms": locked, "ungiven": ungiven, "t": 0.0})
        if len(self.celebrations) == 1:
            self._start_confetti()
            self.audio.play("unlock")
        self.save()

    def _start_confetti(self):
        rnd = random.Random(7)
        cols = [(240, 185, 60), (230, 110, 175), (110, 170, 225), (150, 200, 110), (160, 120, 215)]
        self.confetti = [(rnd.uniform(0, WIDTH), rnd.uniform(60, 260), rnd.choice(cols), rnd.uniform(6, 14), rnd.uniform(0, HEIGHT),
                          rnd.uniform(-1, 1)) for _ in range(90)]

    def dismiss_celebration(self):
        if self.celebrations and self.celebrations[0]["t"] > 0.7:
            self.celebrations.pop(0)
            if self.celebrations:
                self._start_confetti()
                self.audio.play("unlock")

    def placed(self, mid):
        return sum(row.count(mid) for row in self.shelf)

    def save(self):
        if self.mode != "play":                # titelskärmen får aldrig skriva över eller skapa en sparfil
            return
        save.write({"money": self.money, "owned": self.owned, "shelf": self.shelf,
                    "shelf_level": self.shelf_level, "inv_level": self.inv_level,
                    "unlocked": sorted(self.unlocked), "shelf_claimed": self.shelf_claimed})

    def say(self, text):
        self.flash = (text, 3.0)

    def buy(self, m):
        if self.total_owned() >= self.capacity():
            self.audio.play("no")
            self.say("Inventory full! Buy a bigger one under Upgrades")
        elif self.money >= m.price:
            self.money -= m.price
            self.owned[m.id] = self.owned.get(m.id, 0) + 1
            self.audio.play("rare" if RARITY[m.rarity]["order"] >= 3 else "buy")
            self.say(f"You bought {m.name}!")
            self.save()
        else:
            self.audio.play("no")
            self.say(f"You need {coins(m.price - self.money)} more for {m.name}")

    def income(self):
        """Kronor per utbetalning: grundinkomst + vad varje Mellow som STÅR PÅ HYLLAN ger (övriga ger inget)."""
        return INCOME_BASE + sum(self.by_id[mid].income for row in self.shelf for mid in row if mid in self.by_id)

    def sell(self, m):
        """Säljer ett exemplar; står det på hyllan försvinner det därifrån."""
        if self.owned.get(m.id, 0) < 1:
            return
        self.owned[m.id] -= 1
        if self.owned[m.id] <= 0:
            del self.owned[m.id]
        self._fix_shelf()
        self.money += m.sell_price
        self.audio.play("coin")
        self.say(f"You sold {m.name} for {coins(m.sell_price)}")
        self.save()

    def ask_sell(self, m):
        self.confirm = m
        self.audio.play("click")

    def answer_sell(self, yes):
        m, self.confirm = self.confirm, None
        if yes and m:
            self.sell(m)
        else:
            self.audio.play("click")

    # ---------- layout ----------
    def tab_rect(self, i):
        return pygame.Rect(20 + i * 150, 14, 140, 44)

    def shelf_rect(self):
        return pygame.Rect(30, TOP + 10, WIDTH - 60, 410)

    def slot_rect(self, r, c):
        sr = self.shelf_rect()
        w = (sr.w - 40) / self.cols()
        h = (sr.h - 20) / self.rows()
        return pygame.Rect(int(sr.x + 20 + c * w), int(sr.y + 10 + r * h), int(w), int(h))

    def tray_rect(self):
        return pygame.Rect(30, TOP + 430, WIDTH - 60, HEIGHT - TOP - 440)

    def tray_items(self):
        """Ägda Mellows som inte står på hyllan (en post per exemplar)."""
        out = []
        for m in self.catalog:
            n = self.owned.get(m.id, 0) - self.placed(m.id)
            out += [m] * max(0, n)
        return out

    def slot_at(self, pos):
        for r in range(self.rows()):
            for c in range(self.cols()):
                if self.slot_rect(r, c).collidepoint(pos):
                    return r, c
        return None

    # ---------- titelskärm ----------
    def start_playing(self):
        self.mode = "play"
        self.audio.play("click")

    def ask_reset(self):
        self.mode = "reset"
        self.audio.play("click")

    def reset_game(self):
        """Raderar sparfilen och börjar om från början (pengar, samling, hylla, upplåsningar, uppgraderingar)."""
        save.delete()
        self.has_save = False
        self._load_state()
        self.mode = "play"
        self.audio.play("unlock")
        self.save()
        self.has_save = True

    def handle_title_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            if self.mode == "reset":
                self.mode = "title"                 # som "I want to play some more"
            else:
                self.running = False
        elif e.type == pygame.MOUSEMOTION:
            self.mouse = e.pos
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.mouse = e.pos
            for rect, cb in self.buttons:
                if rect.collidepoint(e.pos):
                    cb()
                    break

    # ---------- indata ----------
    def handle_event(self, e):
        if self.mode != "play":
            self.handle_title_event(e)
        elif e.type == pygame.QUIT:
            self.running = False
        elif self.celebrations and e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.dismiss_celebration()
        elif self.celebrations and e.type in (pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL):
            pass
        elif e.type == pygame.KEYDOWN and self.confirm:
            if e.key == pygame.K_ESCAPE:
                self.answer_sell(False)
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:           # Esc stänger spelet (sparar först)
                self.save()
                self.running = False
            elif e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                self.tab = e.key - pygame.K_1
                self.drag = None
            elif e.key == pygame.K_m:
                self.say("Sound off" if self.audio.toggle_mute() else "Sound on")
            elif e.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
        elif e.type == pygame.MOUSEMOTION:
            self.mouse = e.pos
        elif e.type == pygame.MOUSEWHEEL and not self.confirm:
            d = -e.y * 50
            if self.tab == 1:
                self.tray_scroll = max(0, self.tray_scroll + d)
            else:
                i = self.tab
                self.scroll[i] = max(0, self.scroll[i] + d)
        elif e.type == pygame.MOUSEBUTTONDOWN:
            self.mouse = e.pos
            if e.button == 1:
                self.click(e.pos)
            elif e.button == 3 and self.tab == 1 and not self.confirm:
                s = self.slot_at(e.pos)
                if s and self.shelf[s[0]][s[1]]:
                    self.shelf[s[0]][s[1]] = None
                    self.audio.play("drop")
                    self.save()
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.mouse = e.pos
            self.release(e.pos)

    def click(self, pos):
        if self.confirm:                       # bara dialogens knappar fungerar
            for rect, cb in self.buttons:
                if rect.collidepoint(pos):
                    cb()
            return
        for i in range(len(TABS)):
            if self.tab_rect(i).collidepoint(pos):
                self.tab = i
                self.audio.play("click")
                return
        for rect, cb in self.buttons:
            if rect.collidepoint(pos):
                cb()
                return
        if self.tab == 1:
            s = self.slot_at(pos)
            if s and self.shelf[s[0]][s[1]] in self.by_id:
                self.drag = {"id": self.shelf[s[0]][s[1]], "from": ("slot",) + s}
                self.shelf[s[0]][s[1]] = None
                self.audio.play("pick")
                return
            for rect, mid in self.tray_hits:
                if rect.collidepoint(pos):
                    self.drag = {"id": mid, "from": ("tray",)}
                    self.audio.play("pick")
                    return

    def release(self, pos):
        d = self.drag
        if not d:
            return
        self.drag = None
        s = self.slot_at(pos)
        if s:
            r, c = s
            other = self.shelf[r][c]
            self.shelf[r][c] = d["id"]
            if d["from"][0] == "slot" and other:        # byt plats
                self.shelf[d["from"][1]][d["from"][2]] = other
            self.audio.play("drop")
        elif d["from"][0] == "slot" and self.shelf_rect().collidepoint(pos):
            f = d["from"]                                # sluppen mellan fack: tillbaka
            self.shelf[f[1]][f[2]] = d["id"]
        elif d["from"][0] == "slot":
            self.audio.play("drop")                      # släppt utanför: ner i samlingen
        self._fix_shelf()
        self.save()

    # ---------- uppdatering ----------
    def update(self, dt):
        if self.mode != "play":                # inga pengar tickar in på titelskärmen
            self.clock_t += dt
            return
        for f in self.floats:
            f["t"] += dt
        self.floats = [f for f in self.floats if f["t"] < FLOAT_TIME]
        self.pay_timer += dt                          # dt i sekunder: samma takt på alla skärmar
        while self.pay_timer >= INCOME_INTERVAL:
            self.pay_timer -= INCOME_INTERVAL
            self.money += self.income()
            for r, row in enumerate(self.shelf):          # siffror som stiger från varje Mellow som ger pengar
                for c, mid in enumerate(row):
                    if mid in self.by_id:
                        self.floats.append({"r": r, "c": c, "text": f"+{self.by_id[mid].income}", "t": 0.0})
        self.clock_t += dt
        if self.celebrations:
            self.celebrations[0]["t"] += dt
        else:
            self.check_unlock()
        t, left = self.flash
        self.flash = (t, max(0.0, left - dt))
        self.save_timer += dt
        if self.save_timer > 10:
            self.save_timer = 0
            self.save()

    # ---------- ritning ----------
    def text(self, s, font, color, pos, center=False, right=False):
        img = font.render(s, True, color)
        r = img.get_rect()
        if center:
            r.center = pos
        elif right:
            r.topright = pos
        else:
            r.topleft = pos
        self.screen.blit(img, r)
        return r

    def button(self, rect, label, cb, enabled=True, color=GREEN, font=None, coin=False):
        hot = enabled and rect.collidepoint(self.mouse)
        col = color if enabled else GREY
        if hot:
            col = tuple(min(255, c + 25) for c in col)
        pygame.draw.rect(self.screen, col, rect, border_radius=10)
        fnt = font or self.f
        ink = (255, 255, 255) if enabled else (130, 125, 140)
        if coin:                                     # liten mynt-ikon före siffran
            img = fnt.render(label, True, ink)
            x = rect.centerx - (img.get_width() + 24) // 2
            pygame.draw.circle(self.screen, (240, 185, 60) if enabled else (170, 165, 175), (x + 9, rect.centery), 9)
            pygame.draw.circle(self.screen, (255, 215, 110) if enabled else (190, 185, 195), (x + 9, rect.centery), 5)
            self.screen.blit(img, img.get_rect(midleft=(x + 24, rect.centery)))
        else:
            self.text(label, fnt, ink, rect.center, center=True)
        if cb:
            self.buttons.append((rect, cb))

    def draw_title(self):
        s = self.screen
        s.fill(BG)
        t = self.clock_t
        pretty = [m for m in self.catalog if not m.secret][:7]
        for i, m in enumerate(pretty):             # Mellows som guppar i bakgrunden
            x = 90 + i * (WIDTH - 180) / max(1, len(pretty) - 1)
            y = 120 + 12 * math.sin(t * 2 + i) + (i % 2) * 50
            sp = m.sprite(110)
            s.blit(sp, sp.get_rect(center=(x, y)))
        title = self.f_title.render("Mellow Collect", True, (225, 110, 160))
        shadow = self.f_title.render("Mellow Collect", True, (240, 200, 215))
        bob = 6 * math.sin(t * 2)
        s.blit(shadow, shadow.get_rect(center=(WIDTH // 2 + 4, 292 + bob + 4)))
        s.blit(title, title.get_rect(center=(WIDTH // 2, 292 + bob)))
        self.text("collect them all!", self.f, SOFT, (WIDTH // 2, 352), center=True)
        self.buttons = []
        if self.has_save:
            self.button(pygame.Rect(WIDTH // 2 - 160, 410, 320, 64), "Continue", self.start_playing)
            self.button(pygame.Rect(WIDTH // 2 - 160, 494, 320, 56), "New game", self.ask_reset, True, (225, 140, 120))
        else:
            self.button(pygame.Rect(WIDTH // 2 - 160, 430, 320, 70), "Play", self.start_playing)
        self.text("Esc: quit", self.f_small, SOFT, (WIDTH // 2, HEIGHT - 30), center=True)
        if self.mode == "reset":
            veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            veil.fill((60, 40, 80, 170))
            s.blit(veil, (0, 0))
            self.buttons = []
            box = pygame.Rect(0, 0, 780, 300)
            box.center = (WIDTH // 2, HEIGHT // 2)
            pygame.draw.rect(s, PANEL, box, border_radius=20)
            pygame.draw.rect(s, (225, 140, 120), box, 5, border_radius=20)
            self.text("Do you really want to reset the game?", self.f_big, INK, (box.centerx, box.y + 80), center=True)
            self.text("All your Mellows, coins and upgrades will be gone.", self.f_small, SOFT, (box.centerx, box.y + 130), center=True)
            self.button(pygame.Rect(box.x + 40, box.bottom - 90, 300, 56), "Yes!!!!!!!!", self.reset_game, True, (225, 110, 100))
            self.button(pygame.Rect(box.right - 380, box.bottom - 90, 340, 56), "I want to play some more",
                        lambda: setattr(self, "mode", "title"))

    def draw(self):
        if self.mode != "play":
            self.draw_title()
            return
        s = self.screen
        self.buttons = []
        self.tray_hits = []
        s.fill(BG)
        if self.tab == 0:
            self.draw_shop()
        elif self.tab == 1:
            self.draw_shelf()
        elif self.tab == 2:
            self.draw_collection()
        else:
            self.draw_upgrades()
        self.draw_top()
        if self.confirm:
            self.draw_confirm()
        if self.celebrations:
            self.draw_celebration()
        elif self.drag:
            m = self.by_id[self.drag["id"]]
            sp = m.sprite(110)
            s.blit(sp, sp.get_rect(center=self.mouse))
        text, left = self.flash
        if left > 0 and text:
            img = self.f.render(text, True, (255, 255, 255))
            r = img.get_rect(center=(WIDTH // 2, HEIGHT - 28))
            box = r.inflate(30, 16)
            pygame.draw.rect(s, INK, box, border_radius=14)
            s.blit(img, r)

    def draw_top(self):
        s = self.screen
        pygame.draw.rect(s, (255, 226, 214), (0, 0, WIDTH, TOP))
        pygame.draw.line(s, (235, 200, 190), (0, TOP), (WIDTH, TOP), 3)
        for i, name in enumerate(TABS):
            r = self.tab_rect(i)
            on = i == self.tab
            hot = r.collidepoint(self.mouse)
            col = (235, 130, 150) if on else ((255, 245, 240) if hot else (255, 238, 232))
            pygame.draw.rect(s, col, r, border_radius=12)
            self.text(name, self.f, (255, 255, 255) if on else INK, r.center, center=True)
        pygame.draw.circle(s, (240, 185, 60), (WIDTH - 250, 28), 14)
        pygame.draw.circle(s, (255, 215, 110), (WIDTH - 250, 28), 9)
        self.text(num(self.money), self.f_big, INK, (WIDTH - 226, 14))
        inc = f"+{self.income():.1f} coins / {INCOME_INTERVAL:g} s".replace(".0 ", " ")
        full = self.total_owned() >= self.capacity()
        self.text(f"{inc}   {self.total_owned()}/{self.capacity()} Mellows", self.f_small,
                  (200, 90, 90) if full else SOFT, (WIDTH - 226, 46))

    def card(self, rect, m, owned, big=True):
        s = self.screen
        pygame.draw.rect(s, PANEL, rect, border_radius=14)
        pygame.draw.rect(s, m.color, rect, 4, border_radius=14)
        return s

    def draw_shop(self):
        s = self.screen
        area = pygame.Rect(0, TOP + 4, WIDTH, HEIGHT - TOP - 4)
        cw, ch, gap, cols = 184, 276, 14, 5
        items = self.shop_items()
        rows = (len(items) + cols - 1) // cols
        total = rows * (ch + gap) + 20
        self.scroll[0] = min(self.scroll[0], max(0, total - area.h))
        x0 = (WIDTH - (cols * cw + (cols - 1) * gap)) // 2
        s.set_clip(area)
        for i, m in enumerate(items):
            r, c = divmod(i, cols)
            rect = pygame.Rect(x0 + c * (cw + gap), area.y + 12 + r * (ch + gap) - self.scroll[0], cw, ch)
            if rect.bottom < area.y or rect.y > area.bottom:
                continue
            self.card(rect, m, 0)
            sp = m.sprite(120)
            s.blit(sp, sp.get_rect(center=(rect.centerx, rect.y + 76)))
            self.text(m.name, self.f, INK, (rect.centerx, rect.y + 150), center=True)
            self.text(m.rarity_name, self.f_small, m.color, (rect.centerx, rect.y + 170), center=True)
            n = self.owned.get(m.id, 0)
            self.text(f"Owned: {n}" if n else "New!", self.f_small, INK, (rect.centerx, rect.y + 188), center=True)
            self.text(f"+{coins(m.income)} / {INCOME_INTERVAL:g} s", self.f_small, SOFT, (rect.centerx, rect.y + 206), center=True)
            ok = self.money >= m.price and self.total_owned() < self.capacity()
            br = pygame.Rect(rect.x + 14, rect.bottom - 48, rect.w - 28, 36)
            if br.bottom > area.y and br.y < area.bottom and area.collidepoint(br.center):
                self.button(br, f"Buy {num(m.price)}", (lambda m=m: self.buy(m)), ok, coin=True)
            else:
                self.button(br, f"Buy {num(m.price)}", None, ok, coin=True)
        s.set_clip(None)
        if self.total_owned() >= self.capacity():
            self.text(f"Inventory full ({self.total_owned()}/{self.capacity()}) – buy a bigger one under Upgrades",
                      self.f_small, (200, 90, 90), (WIDTH // 2, HEIGHT - 84), center=True)
        if items and items[0].placeholder:
            self.text("Placeholder pictures – put the real drawings in assets/mellows/ (see README)", self.f_small, (200, 90, 90),
                      (WIDTH // 2, HEIGHT - 60), center=True)

    def draw_shelf(self):
        s = self.screen
        sr = self.shelf_rect()
        pygame.draw.rect(s, (232, 205, 175), sr, border_radius=16)
        pygame.draw.rect(s, WOOD_DARK, sr, 8, border_radius=16)
        hover = self.slot_at(self.mouse) if self.drag else None
        tip = None
        for r in range(self.rows()):
            first = self.slot_rect(r, 0)
            plank_y = first.bottom - 8
            pygame.draw.rect(s, WOOD, (sr.x + 8, plank_y, sr.w - 16, 14), border_radius=4)
            pygame.draw.rect(s, WOOD_DARK, (sr.x + 8, plank_y + 10, sr.w - 16, 5), border_radius=3)
            for c in range(self.cols()):
                rect = self.slot_rect(r, c)
                if hover == (r, c):
                    pygame.draw.rect(s, (255, 235, 200), rect.inflate(-8, -10), border_radius=12)
                mid = self.shelf[r][c]
                m = self.by_id.get(mid)
                if m:
                    sp = m.sprite(min(rect.w - 20, rect.h - 20))
                    s.blit(sp, sp.get_rect(midbottom=(rect.centerx, plank_y + 2)))
                    if rect.collidepoint(self.mouse) and not self.drag:
                        tip = (m, self.mouse)
        for f in self.floats:                          # flytande "+N" som stiger och tonar bort
            if f["r"] >= self.rows() or f["c"] >= self.cols():
                continue
            rect = self.slot_rect(f["r"], f["c"])
            k = f["t"] / FLOAT_TIME
            alpha = int(255 * min(1.0, (1 - k) * 2.2))
            y = rect.centery + 10 - 95 * (1 - (1 - k) ** 2)
            img = self.f_big.render(f["text"], True, (255, 205, 80))
            edge = self.f_big.render(f["text"], True, (110, 70, 20))
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                edge.set_alpha(alpha)
                s.blit(edge, edge.get_rect(center=(rect.centerx + dx, y + dy)))
            img.set_alpha(alpha)
            s.blit(img, img.get_rect(center=(rect.centerx, y)))
        tr = self.tray_rect()
        pygame.draw.rect(s, PANEL, tr, border_radius=14)
        pygame.draw.rect(s, (230, 210, 205), tr, 3, border_radius=14)
        items = self.tray_items()
        if self.drag and self.drag["from"][0] == "tray":      # det som dras visas inte dubbelt
            for i, m in enumerate(items):
                if m.id == self.drag["id"]:
                    del items[i]
                    break
        self.text("Drag Mellows onto the shelf – only Mellows on the shelf earn coins (right-click takes one down)", self.f_small, SOFT, (tr.x + 14, tr.y + 8))
        iw = 110
        total = len(items) * iw
        self.tray_scroll = min(self.tray_scroll, max(0, total - tr.w + 20))
        s.set_clip(tr.inflate(-6, -6))
        for i, m in enumerate(items):
            rect = pygame.Rect(tr.x + 10 + i * iw - self.tray_scroll, tr.y + 32, iw - 6, tr.h - 40)
            if rect.right < tr.x or rect.x > tr.right:
                continue
            sp = m.sprite(min(rect.w - 10, rect.h - 28))
            s.blit(sp, sp.get_rect(center=(rect.centerx, rect.y + (rect.h - 18) // 2)))
            pygame.draw.rect(s, m.color, (rect.x + 8, rect.bottom - 14, rect.w - 16, 6), border_radius=3)
            self.tray_hits.append((rect, m.id))
            if rect.collidepoint(self.mouse) and not self.drag:
                tip = (m, self.mouse)
        s.set_clip(None)
        if not items and not any(any(row) for row in self.shelf):
            self.text("You have no Mellows yet – buy some in the shop!", self.f, SOFT, tr.center, center=True)
        elif not items:
            self.text("All your Mellows are on the shelf.", self.f_small, SOFT, tr.center, center=True)
        if tip:
            m, pos = tip
            img = self.f_small.render(f"{m.name} ({m.rarity_name})", True, (255, 255, 255))
            r = img.get_rect(topleft=(min(pos[0] + 14, WIDTH - img.get_width() - 20), pos[1] + 14))
            pygame.draw.rect(s, INK, r.inflate(14, 10), border_radius=8)
            s.blit(img, r)

    def draw_collection(self):
        s = self.screen
        have = sum(1 for m in self.catalog if self.owned.get(m.id, 0) > 0)
        self.text(f"Collected {have} of {len(self.catalog)} Mellows", self.f_big, INK, (30, TOP + 12))
        x = 30
        groups = [(info["name"], info["color"], [m for m in self.catalog if m.rarity == k and not m.secret])
                  for k, info in RARITY.items()]
        groups.append(("Secret", SECRET_COLOR, [m for m in self.catalog if m.secret]))
        for name, color, tot in groups:
            if not tot:
                continue
            got = sum(1 for m in tot if self.owned.get(m.id, 0) > 0)
            pygame.draw.circle(s, color, (x + 8, TOP + 64), 8)
            r = self.text(f"{name} {got}/{len(tot)}", self.f_small, INK, (x + 22, TOP + 56))
            x = r.right + 24
        area = pygame.Rect(0, TOP + 84, WIDTH, HEIGHT - TOP - 84)
        cw, ch, gap, cols = 128, 182, 12, 7
        rows = (len(self.catalog) + cols - 1) // cols
        total = rows * (ch + gap) + 10
        self.scroll[2] = min(self.scroll[2], max(0, total - area.h))
        x0 = (WIDTH - (cols * cw + (cols - 1) * gap)) // 2
        s.set_clip(area)
        for i, m in enumerate(self.catalog):
            r, c = divmod(i, cols)
            rect = pygame.Rect(x0 + c * (cw + gap), area.y + 4 + r * (ch + gap) - self.scroll[2], cw, ch)
            if rect.bottom < area.y or rect.y > area.bottom:
                continue
            n = self.owned.get(m.id, 0)
            pygame.draw.rect(s, PANEL if n else (240, 232, 236), rect, border_radius=12)
            pygame.draw.rect(s, m.color if n else ((190, 160, 220) if m.secret else (215, 205, 215)), rect, 3, border_radius=12)
            if n:
                sp = m.sprite(84)
                s.blit(sp, sp.get_rect(center=(rect.centerx, rect.y + 56)))
                self.text(m.name, self.f_small, INK, (rect.centerx, rect.y + 108), center=True)
                self.text(f"x{n}  {m.rarity_name}", self.f_small, m.color, (rect.centerx, rect.y + 128), center=True)
                br = pygame.Rect(rect.x + 10, rect.bottom - 34, rect.w - 20, 26)
                self.button(br, f"Sell +{num(m.sell_price)}", (lambda m=m: self.ask_sell(m)) if area.collidepoint(br.center) else None,
                            True, (225, 140, 120), self.f_small, coin=True)
            else:
                sp = m.silhouette(84)
                s.blit(sp, sp.get_rect(center=(rect.centerx, rect.y + 56)))
                if m.secret:
                    for j, line in enumerate(("Unlock:", "fill the", "biggest shelf")):
                        self.text(line, self.f_small, (150, 110, 190), (rect.centerx, rect.y + 108 + 20 * j), center=True)
                else:
                    self.text("???", self.f_small, SOFT, (rect.centerx, rect.y + 108), center=True)
                    self.text(m.rarity_name, self.f_small, (190, 180, 195), (rect.centerx, rect.y + 128), center=True)
        s.set_clip(None)

    def draw_confirm(self):
        s = self.screen
        m = self.confirm
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((60, 40, 80, 150))
        s.blit(veil, (0, 0))
        self.buttons = []
        box = pygame.Rect(0, 0, 560, 300)
        box.center = (WIDTH // 2, HEIGHT // 2)
        pygame.draw.rect(s, PANEL, box, border_radius=20)
        pygame.draw.rect(s, m.color, box, 5, border_radius=20)
        sp = m.sprite(100)
        s.blit(sp, sp.get_rect(center=(box.x + 100, box.y + 120)))
        self.text(f"Sell {m.name}?", self.f_big, INK, (box.x + 190, box.y + 40))
        self.text(f"You get {coins(m.sell_price)}.", self.f, INK, (box.x + 190, box.y + 90))
        if self.owned.get(m.id, 0) <= self.placed(m.id):          # den som säljs står på hyllan
            self.text(f"It will leave the shelf: income drops by {coins(m.income)} / {INCOME_INTERVAL:g} s.", self.f_small, SOFT,
                      (box.x + 190, box.y + 122))
        self.button(pygame.Rect(box.x + 40, box.bottom - 80, 230, 52), "Yes, sell!", lambda: self.answer_sell(True),
                    True, (225, 140, 120))
        self.button(pygame.Rect(box.right - 270, box.bottom - 80, 230, 52), "No, keep it", lambda: self.answer_sell(False))

    def draw_upgrades(self):
        s = self.screen
        def desc_shelf(i):
            r, c, _ = SHELF_LEVELS[i]
            return f"{r * c} slots ({r} shelves x {c})"

        def desc_inv(i):
            return f"room for {INVENTORY_LEVELS[i][0]} Mellows"

        panels = [("Bigger shelf", "shelf", SHELF_LEVELS, self.shelf_level, desc_shelf,
                   "More room to show off your Mellows."),
                  ("Bigger inventory", "inv", INVENTORY_LEVELS, self.inv_level, desc_inv,
                   f"How many Mellows you can own. Now: {self.total_owned()}/{self.capacity()}.")]
        for n, (title, key, levels, lvl, desc, sub) in enumerate(panels):
            box = pygame.Rect(30 + n * 490, TOP + 20, 464, 560)
            pygame.draw.rect(s, PANEL, box, border_radius=18)
            pygame.draw.rect(s, (230, 190, 200), box, 4, border_radius=18)
            self.text(title, self.f_big, INK, (box.x + 24, box.y + 20))
            self.text(sub, self.f_small, SOFT, (box.x + 24, box.y + 62))
            y = box.y + 100
            for i in range(len(levels)):
                price = levels[i][-1]
                have = i <= lvl
                row = pygame.Rect(box.x + 20, y, box.w - 40, 46)
                pygame.draw.rect(s, (225, 245, 228) if have else (248, 240, 244), row, border_radius=10)
                if i == lvl:
                    pygame.draw.rect(s, GREEN, row, 3, border_radius=10)
                self.text(f"Level {i + 1}: {desc(i)}", self.f_small, INK, (row.x + 14, row.y + 14))
                label = "done" if have else coins(price)
                self.text(label, self.f_small, GREEN if have else (200, 130, 40), (row.right - 14, row.y + 14), right=True)
                y += 54
            if lvl >= len(levels) - 1:
                self.text("Max level reached!", self.f, GREEN, (box.centerx, box.bottom - 60), center=True)
            else:
                price = levels[lvl + 1][-1]
                self.text(f"Next: {desc(lvl + 1)}", self.f, INK, (box.centerx, box.bottom - 110), center=True)
                self.button(pygame.Rect(box.x + 60, box.bottom - 84, box.w - 120, 54), f"Buy for {num(price)}",
                            (lambda k=key: self.upgrade("shelf" if k == "shelf" else "inv")), self.money >= price,
                            (235, 130, 150), coin=True)

    def draw_celebration(self):
        """Glad upplåsning: konfetti, Mellows poppar fram och det spelas en fanfar."""
        s = self.screen
        cel = self.celebrations[0]
        ms, t = cel["ms"], cel["t"]
        self.buttons = []
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((60, 40, 80, min(190, int(t * 600))))
        s.blit(veil, (0, 0))
        for x, speed, col, size, off, sway in self.confetti:
            y = (t * speed + off) % (HEIGHT + 40) - 20
            px = x + math.sin(t * 3 + off) * 30 * sway
            pygame.draw.rect(s, col, (px, y, size, size * 0.6))
        box = pygame.Rect(0, 0, 760, 500)
        box.center = (WIDTH // 2, HEIGHT // 2)
        k = min(1.0, t / 0.5)                          # rutan poppar upp med lite studs
        scale = 1 + 2.70158 * (k - 1) ** 3 + 1.70158 * (k - 1) ** 2 if k < 1 else 1.0
        r = pygame.Rect(0, 0, max(1, int(box.w * scale)), max(1, int(box.h * scale)))
        r.center = box.center
        pygame.draw.rect(s, PANEL, r, border_radius=24)
        pygame.draw.rect(s, SECRET_COLOR, r, 6, border_radius=24)
        if k < 1:
            return
        title = "Secret Mellow unlocked!" if len(ms) == 1 else f"{len(ms)} Secret Mellows unlocked!"
        self.text(title, self.f_big, (225, 110, 160), (box.centerx, box.y + 44), center=True)
        n = len(ms)
        cols = min(n, 4)
        rows = (n + cols - 1) // cols
        size = min(230 if n == 1 else 200, (box.w - 80) // cols - 20, (300 if n == 1 else 290) // rows - 30)
        cw = (box.w - 80) // cols
        ch = size + 36
        y0 = box.y + 90 + (300 - rows * ch) // 2
        for i, m in enumerate(ms):
            rr, cc = divmod(i, cols)
            inrow = min(cols, n - rr * cols)
            cx = box.centerx + (cc - (inrow - 1) / 2) * cw
            base = m.sprite(size)
            w, h = base.get_size()
            pulse = 1 + 0.04 * math.sin(t * 5 + i)
            sp = pygame.transform.smoothscale(base, (max(1, int(w * pulse)), max(1, int(h * pulse))))
            s.blit(sp, sp.get_rect(center=(cx, y0 + rr * ch + size // 2)))
            self.text(m.name, self.f if n == 1 else self.f_small, INK, (cx, y0 + rr * ch + size + 14), center=True)
        note = "Secret  –  Added to your collection!"
        if cel["ungiven"]:
            note = "Inventory full for: " + ", ".join(m.name for m in cel["ungiven"]) + " – buy them in the shop!"
        self.text(note, self.f_small, SECRET_COLOR if not cel["ungiven"] else (200, 90, 90), (box.centerx, box.bottom - 62), center=True)
        if t > 0.7:
            self.text("Click to continue", self.f_small, SOFT, (box.centerx, box.bottom - 30), center=True)
