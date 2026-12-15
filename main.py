"""Mellow Collect – starta spelet med:  python main.py"""
import pygame

import focus
from config import HEIGHT, WIDTH
from game import Game


def make_icon():
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (235, 130, 150), (6, 10, 52, 48))
    for x in (22, 42):
        pygame.draw.circle(s, (60, 40, 70), (x, 30), 4)
    pygame.draw.arc(s, (60, 40, 70), (24, 32, 16, 12), 3.5, 5.9, 2)
    return s


def main():
    pygame.init()
    pygame.display.set_icon(make_icon())
    flags = pygame.SCALED | pygame.RESIZABLE
    try:                       # liten skärm (t.ex. laptop med 125-150 % skalning): starta i helskärm
        dw, dh = pygame.display.get_desktop_sizes()[0]
        if dh < HEIGHT + 150 or dw < WIDTH + 40:
            flags |= pygame.FULLSCREEN
    except Exception:
        pass
    try:
        screen = pygame.display.set_mode((WIDTH, HEIGHT), flags, vsync=1)
    except pygame.error:
        screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
    pygame.display.set_caption("Mellow Collect")
    game = Game(screen, title=True)
    clock = pygame.time.Clock()
    focus.bring_to_front()
    frames = 0
    while game.running:
        # Tid i sekunder sedan förra bilden: farten blir densamma oavsett skärmens Hz.
        dt = min(clock.tick(240) / 1000.0, 0.25)
        for event in pygame.event.get():
            game.handle_event(event)
        game.update(dt)
        game.draw()
        pygame.display.flip()
        frames += 1
        if frames == 5:          # igen när fönstret visats på riktigt (macOS kan behöva det)
            focus.bring_to_front()
    game.save()
    pygame.quit()


if __name__ == "__main__":
    main()
