"""Syntetiserad musik och ljud (inga ljudfiler behövs). Tyst om ingen ljudenhet finns."""
import array
import math
import threading

import pygame

RATE = 22050


def _tone(dur, freq, amp=0.3, attack=0.01, release=0.7, wave="sine"):
    n = int(dur * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        f = freq(i / n) if callable(freq) else freq
        ph = f * t
        v = math.sin(6.2832 * ph) if wave == "sine" else 4 * abs(ph % 1 - 0.5) - 1
        a = min(1.0, t / attack) * min(1.0, max(0.0, (dur - t) / (dur * release)))
        out.append(v * amp * a)
    return out


def _mix(parts):
    n = max(int(o * RATE) + len(p) for p, o in parts)
    out = [0.0] * n
    for p, o in parts:
        s = int(o * RATE)
        for i, v in enumerate(p):
            out[s + i] += v
    return out


def _sound(samples):
    data = array.array("h", (int(max(-1.0, min(1.0, v)) * 32767) for v in samples))
    return pygame.mixer.Sound(buffer=data.tobytes())


def _note(semi):      # semitoner från A3 (220 Hz)
    return 220.0 * 2 ** (semi / 12)


def make_music():
    """Lugn, loopande pentatonisk melodi över mjuka ackord (~16 s)."""
    beat = 0.5
    chords = [(0, 4, 7), (-3, 0, 4), (-5, -1, 2), (-7, -3, 0)]
    pent = [0, 2, 4, 7, 9, 12, 14, 16]
    parts = []
    for bar, ch in enumerate(chords):
        t0 = bar * 4 * beat * 2
        for k in ch:
            parts.append((_tone(8 * beat * 0.98, _note(k - 12), 0.07, 0.4, 0.5), t0))
        for i in range(8):
            if (bar * 8 + i) % 3 == 2:
                continue
            semi = pent[(bar * 5 + i * 3 + (i // 2)) % len(pent)]
            parts.append((_tone(beat * 1.6, _note(semi), 0.10, 0.02, 0.9), t0 + i * beat))
    return _sound(_mix(parts))


def make_sounds():
    s = {}
    s["coin"] = _sound(_mix([(_tone(0.08, 1320, 0.25, release=0.8), 0), (_tone(0.16, 1760, 0.25, release=0.9), 0.07)]))
    s["buy"] = _sound(_mix([(_tone(0.12, _note(12 + k), 0.25, release=0.8), i * 0.07) for i, k in enumerate((0, 4, 7, 12))]))
    s["rare"] = _sound(_mix([(_tone(0.35, _note(12 + k), 0.2, release=0.9), i * 0.09) for i, k in enumerate((0, 4, 7, 12, 16, 19))]))
    s["unlock"] = _sound(_mix([(_tone(0.45, _note(12 + k), 0.22, release=0.9), i * 0.11) for i, k in enumerate((0, 4, 7, 12, 16, 19, 24))]
                              + [(_tone(1.2, _note(24 + k), 0.12, release=0.9), 0.8) for k in (0, 4, 7)]))
    s["pick"] = _sound(_tone(0.08, lambda x: 500 + 300 * x, 0.25))
    s["drop"] = _sound(_tone(0.12, lambda x: 520 - 220 * x, 0.3, release=0.9))
    s["no"] = _sound(_tone(0.18, lambda x: 200 - 40 * x, 0.25, wave="tri", release=0.9))
    s["click"] = _sound(_tone(0.04, 900, 0.18, release=0.9))
    return s


class Audio:
    def __init__(self):
        self.ok = False
        self.muted = False
        self.sounds = {}
        self.music = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=RATE, size=-16, channels=1, buffer=512)
            self.sounds = make_sounds()
            self.ok = True
        except Exception:
            return
        threading.Thread(target=self._music_thread, daemon=True).start()

    def _music_thread(self):
        try:
            self.music = make_music()
            self.music.set_volume(0.0 if self.muted else 0.5)
            self.music.play(loops=-1)
        except Exception:
            pass

    def play(self, name):
        if self.ok and not self.muted and name in self.sounds:
            self.sounds[name].play()

    def toggle_mute(self):
        self.muted = not self.muted
        if self.music:
            self.music.set_volume(0.0 if self.muted else 0.5)
        return self.muted
