"""Mellow Collect – spelet: butik, hylla och samling."""
import pygame

import save
from audio import Audio
from config import (HEIGHT, INCOME_PER_SEC, SHELF_COLS, SHELF_ROWS, START_MONEY, WIDTH)
from mellows import RARITY, RENAMED, load_catalog

BG = (253, 243, 236)
INK = (70, 55, 90)
SOFT = (140, 125, 160)
PANEL = (255, 250, 246)
WOOD = (196, 150, 108)
WOOD_DARK = (150, 106, 70)
GREEN = (110, 190, 130)
GREY = (200, 195, 205)
TABS = ["Butik", "Hylla", "Samling"]
TOP = 70


def kr(n):
    return f"{int(n):,}".replace(",", " ") + " kr"


class Game:
    def __init__(self, screen, catalog=None):
        self.screen = screen
        self.running = True
        self.audio = Audio()
        self.catalog = catalog if catalog is not None else load_catalog()
        self.by_id = {m.id: m for m in self.catalog}
        self.f_big = pygame.font.Font(None, 44)
        self.f = pygame.font.Font(None, 28)
        self.f_small = pygame.font.Font(None, 22)
        self.tab = 0
        self.scroll = [0.0, 0.0, 0.0]          # butik, (hylla-fack), samling
        self.tray_scroll = 0.0
        self.drag = None                       # {"id", "from": ("tray",) | ("slot", r, c)}
        self.mouse = (0, 0)
        self.flash = ("", 0.0)
        self.save_timer = 0.0
        self.clock_t = 0.0
        self.buttons = []                      # (rect, callback) för det som ritades senast

        data = save.load()
        self.money = float(data.get("money", START_MONEY))
        self.owned = {}
        for k, v in data.get("owned", {}).items():
            if isinstance(v, int) and v > 0:
                k = RENAMED.get(k, k)
                self.owned[k] = self.owned.get(k, 0) + v
        self.shelf = [[None] * SHELF_COLS for _ in range(SHELF_ROWS)]
        for r, row in enumerate(data.get("shelf", [])[:SHELF_ROWS]):
            for c, mid in enumerate(row[:SHELF_COLS]):
                self.shelf[r][c] = RENAMED.get(mid, mid) if isinstance(mid, str) else None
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

    def placed(self, mid):
        return sum(row.count(mid) for row in self.shelf)

    def save(self):
        save.write({"money": self.money, "owned": self.owned, "shelf": self.shelf})

    def say(self, text):
        self.flash = (text, 3.0)

    def buy(self, m):
        if self.money >= m.price:
            self.money -= m.price
            self.owned[m.id] = self.owned.get(m.id, 0) + 1
            self.audio.play("rare" if RARITY[m.rarity]["order"] >= 3 else "buy")
            self.say(f"Du köpte {m.name}!")
            self.save()
        else:
            self.audio.play("no")
            self.say(f"Det saknas {kr(m.price - self.money)} för {m.name}")

    # ---------- layout ----------
    def tab_rect(self, i):
        return pygame.Rect(20 + i * 130, 14, 120, 44)

    def shelf_rect(self):
        return pygame.Rect(30, TOP + 10, WIDTH - 60, 410)

    def slot_rect(self, r, c):
        sr = self.shelf_rect()
        w = (sr.w - 40) / SHELF_COLS
        h = (sr.h - 20) / SHELF_ROWS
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
        for r in range(SHELF_ROWS):
            for c in range(SHELF_COLS):
                if self.slot_rect(r, c).collidepoint(pos):
                    return r, c
        return None

    # ---------- indata ----------
    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.tab = e.key - pygame.K_1
                self.drag = None
            elif e.key == pygame.K_m:
                self.say("Ljud av" if self.audio.toggle_mute() else "Ljud på")
            elif e.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
        elif e.type == pygame.MOUSEMOTION:
            self.mouse = e.pos
        elif e.type == pygame.MOUSEWHEEL:
            d = -e.y * 50
            if self.tab == 1:
                self.tray_scroll = max(0, self.tray_scroll + d)
            else:
                i = 0 if self.tab == 0 else 2
                self.scroll[i] = max(0, self.scroll[i] + d)
        elif e.type == pygame.MOUSEBUTTONDOWN:
            self.mouse = e.pos
            if e.button == 1:
                self.click(e.pos)
            elif e.button == 3 and self.tab == 1:
                s = self.slot_at(e.pos)
                if s and self.shelf[s[0]][s[1]]:
                    self.shelf[s[0]][s[1]] = None
                    self.audio.play("drop")
                    self.save()
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.mouse = e.pos
            self.release(e.pos)

    def click(self, pos):
        for i in range(3):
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
        self.money += INCOME_PER_SEC * dt            # dt i sekunder: samma fart på alla skärmar
        self.clock_t += dt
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

    def button(self, rect, label, cb, enabled=True, color=GREEN):
        hot = enabled and rect.collidepoint(self.mouse)
        col = color if enabled else GREY
        if hot:
            col = tuple(min(255, c + 25) for c in col)
        pygame.draw.rect(self.screen, col, rect, border_radius=10)
        self.text(label, self.f, (255, 255, 255) if enabled else (130, 125, 140), rect.center, center=True)
        if cb:
            self.buttons.append((rect, cb))

    def draw(self):
        s = self.screen
        self.buttons = []
        self.tray_hits = []
        s.fill(BG)
        if self.tab == 0:
            self.draw_shop()
        elif self.tab == 1:
            self.draw_shelf()
        else:
            self.draw_collection()
        self.draw_top()
        if self.drag:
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
        self.text(kr(self.money), self.f_big, INK, (WIDTH - 226, 14))
        self.text(f"+{INCOME_PER_SEC:g} kr/s", self.f_small, SOFT, (WIDTH - 226, 46))

    def card(self, rect, m, owned, big=True):
        s = self.screen
        pygame.draw.rect(s, PANEL, rect, border_radius=14)
        pygame.draw.rect(s, m.color, rect, 4, border_radius=14)
        return s

    def draw_shop(self):
        s = self.screen
        area = pygame.Rect(0, TOP + 4, WIDTH, HEIGHT - TOP - 4)
        cw, ch, gap, cols = 184, 250, 14, 5
        rows = (len(self.catalog) + cols - 1) // cols
        total = rows * (ch + gap) + 20
        self.scroll[0] = min(self.scroll[0], max(0, total - area.h))
        x0 = (WIDTH - (cols * cw + (cols - 1) * gap)) // 2
        s.set_clip(area)
        for i, m in enumerate(self.catalog):
            r, c = divmod(i, cols)
            rect = pygame.Rect(x0 + c * (cw + gap), area.y + 12 + r * (ch + gap) - self.scroll[0], cw, ch)
            if rect.bottom < area.y or rect.y > area.bottom:
                continue
            self.card(rect, m, 0)
            sp = m.sprite(120)
            s.blit(sp, sp.get_rect(center=(rect.centerx, rect.y + 76)))
            self.text(m.name, self.f, INK, (rect.centerx, rect.y + 150), center=True)
            self.text(RARITY[m.rarity]["name"], self.f_small, m.color, (rect.centerx, rect.y + 170), center=True)
            n = self.owned.get(m.id, 0)
            self.text(f"Har: {n}" if n else "Ny!", self.f_small, SOFT, (rect.centerx, rect.y + 188), center=True)
            ok = self.money >= m.price
            br = pygame.Rect(rect.x + 14, rect.bottom - 48, rect.w - 28, 36)
            if br.bottom > area.y and br.y < area.bottom and area.collidepoint(br.center):
                self.button(br, f"Köp  {kr(m.price)}", (lambda m=m: self.buy(m)), ok)
            else:
                self.button(br, f"Köp  {kr(m.price)}", None, ok)
        s.set_clip(None)
        if self.catalog and self.catalog[0].placeholder:
            self.text("Platshållare – lägg Junis bilder i assets/mellows/ (se README)", self.f_small, (200, 90, 90),
                      (WIDTH // 2, HEIGHT - 60), center=True)

    def draw_shelf(self):
        s = self.screen
        sr = self.shelf_rect()
        pygame.draw.rect(s, (232, 205, 175), sr, border_radius=16)
        pygame.draw.rect(s, WOOD_DARK, sr, 8, border_radius=16)
        hover = self.slot_at(self.mouse) if self.drag else None
        tip = None
        for r in range(SHELF_ROWS):
            first = self.slot_rect(r, 0)
            plank_y = first.bottom - 8
            pygame.draw.rect(s, WOOD, (sr.x + 8, plank_y, sr.w - 16, 14), border_radius=4)
            pygame.draw.rect(s, WOOD_DARK, (sr.x + 8, plank_y + 10, sr.w - 16, 5), border_radius=3)
            for c in range(SHELF_COLS):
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
        tr = self.tray_rect()
        pygame.draw.rect(s, PANEL, tr, border_radius=14)
        pygame.draw.rect(s, (230, 210, 205), tr, 3, border_radius=14)
        items = self.tray_items()
        if self.drag and self.drag["from"][0] == "tray":      # det som dras visas inte dubbelt
            for i, m in enumerate(items):
                if m.id == self.drag["id"]:
                    del items[i]
                    break
        self.text("Din samling – dra Mellows upp på hyllan (högerklick tar ner)", self.f_small, SOFT, (tr.x + 14, tr.y + 8))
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
            self.text("Du har inga Mellows än – köp några i butiken!", self.f, SOFT, tr.center, center=True)
        elif not items:
            self.text("Alla dina Mellows står på hyllan.", self.f_small, SOFT, tr.center, center=True)
        if tip:
            m, pos = tip
            img = self.f_small.render(f"{m.name} ({RARITY[m.rarity]['name']})", True, (255, 255, 255))
            r = img.get_rect(topleft=(min(pos[0] + 14, WIDTH - img.get_width() - 20), pos[1] + 14))
            pygame.draw.rect(s, INK, r.inflate(14, 10), border_radius=8)
            s.blit(img, r)

    def draw_collection(self):
        s = self.screen
        have = sum(1 for m in self.catalog if self.owned.get(m.id, 0) > 0)
        self.text(f"Samlat {have} av {len(self.catalog)} Mellows", self.f_big, INK, (30, TOP + 12))
        x = 30
        for k, info in RARITY.items():
            tot = [m for m in self.catalog if m.rarity == k]
            if not tot:
                continue
            got = sum(1 for m in tot if self.owned.get(m.id, 0) > 0)
            pygame.draw.circle(s, info["color"], (x + 8, TOP + 64), 8)
            r = self.text(f"{info['name']} {got}/{len(tot)}", self.f_small, INK, (x + 22, TOP + 56))
            x = r.right + 24
        area = pygame.Rect(0, TOP + 84, WIDTH, HEIGHT - TOP - 84)
        cw, ch, gap, cols = 128, 150, 12, 7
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
            pygame.draw.rect(s, m.color if n else (215, 205, 215), rect, 3, border_radius=12)
            if n:
                sp = m.sprite(84)
                s.blit(sp, sp.get_rect(center=(rect.centerx, rect.y + 56)))
                self.text(m.name, self.f_small, INK, (rect.centerx, rect.y + 108), center=True)
                self.text(f"x{n}  {RARITY[m.rarity]['name']}", self.f_small, m.color, (rect.centerx, rect.y + 128), center=True)
            else:
                sp = m.silhouette(84)
                s.blit(sp, sp.get_rect(center=(rect.centerx, rect.y + 56)))
                self.text("???", self.f_small, SOFT, (rect.centerx, rect.y + 108), center=True)
                self.text(RARITY[m.rarity]["name"], self.f_small, (190, 180, 195), (rect.centerx, rect.y + 128), center=True)
        s.set_clip(None)
