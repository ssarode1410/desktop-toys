import math
import random
import numpy as np
import pygame
from core import BaseToy, SAMPLE_RATE, build_sound


def create_glitch_sounds():
    sounds = {}
    if not pygame.mixer.get_init():
        return sounds

    # Looping digital glitch static
    n = int(SAMPLE_RATE * 0.35)
    s_glitch = []
    hold = 0.0
    for i in range(n):
        if i % 18 == 0:
            hold = random.uniform(-0.45, 0.45)
        s_glitch.append(hold * (0.6 + 0.4 * math.sin(math.tau * 32 * (i / SAMPLE_RATE))))
    sounds["glitch"] = build_sound(s_glitch)
    sounds["glitch"].set_volume(0.32)

    # Looping liquid warp hum
    n = int(SAMPLE_RATE * 0.45)
    s_warp = []
    for i in range(n):
        t = i / SAMPLE_RATE
        f = 120.0 + 48.0 * math.sin(math.tau * 6.5 * t)
        s_warp.append(math.sin(math.tau * f * t) * 0.28)
    sounds["warp"] = build_sound(s_warp)

    # Tile pop/shatter
    n = int(SAMPLE_RATE * 0.1)
    s_pop = [
        (math.sin(math.tau * (520 * math.exp(-(i / SAMPLE_RATE) * 28)) * (i / SAMPLE_RATE)) * 0.5
         + random.uniform(-0.3, 0.3)) * math.exp(-(i / SAMPLE_RATE) * 32)
        for i in range(n)
    ]
    sounds["tile"] = build_sound(s_pop)

    return sounds


class DesktopGlitch(BaseToy):
    name = "Desktop Glitch & Melt"
    subtitle = "Liquid melt, vortex swirl, RGB scanline glitch, tile shatter & Matrix rain"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.canvas = ctx.original.copy()
        self.sounds = create_glitch_sounds()

        self.tool = 1
        self.brush_radius = 68
        self.show_hud = True
        self.matrix_full = False
        self.loop_playing = None
        self.tick = 0

        self.tiles = []    # [x, y, vx, vy, angle, vang, surf, life]
        self.streams = []  # [x, y, speed, length, chars]
        self.m_font = pygame.font.SysFont("consolas", 16, bold=True)
        self.glyphs = [self.m_font.render(ch, True, (65, 255, 115)) for ch in "0123456789ABCDEF#$%@*+"]
        self.head_glyphs = [self.m_font.render(ch, True, (220, 255, 230)) for ch in "0123456789ABCDEF#$%@*+"]

        self.tool_names = {
            1: "Melt Brush",
            2: "Vortex Swirl",
            3: "RGB Glitch",
            4: "Tile Shatter",
            5: "Matrix Rain",
        }

    def on_enter(self):
        pygame.mouse.set_visible(False)

    def on_exit(self):
        self._stop_loop()
        pygame.mouse.set_visible(True)

    def _start_loop(self, key):
        if self.ctx.muted or key not in self.sounds:
            return
        if self.loop_playing != key:
            self._stop_loop()
            self.sounds[key].play(-1)
            self.loop_playing = key

    def _stop_loop(self):
        if self.loop_playing and self.loop_playing in self.sounds:
            self.sounds[self.loop_playing].stop()
        self.loop_playing = None

    def _apply_melt(self, mx, my):
        w, h = self.ctx.size
        r = self.brush_radius
        x0, x1 = max(0, mx - r), min(w, mx + r)
        y0, y1 = max(0, my - r), min(h, my + r + 14)
        if x1 - x0 < 6 or y1 - y0 < 10:
            return

        arr = pygame.surfarray.pixels3d(self.canvas)
        patch = arr[x0:x1, y0:y1]
        pw = x1 - x0
        for cx in range(pw):
            dx = abs((x0 + cx) - mx)
            if dx < r:
                falloff = 1.0 - (dx / r)
                drop = max(1, int(falloff * 7) + random.randint(0, 3))
                if drop < patch.shape[1]:
                    patch[cx, drop:] = patch[cx, :-drop]
        del arr

    def _apply_vortex(self, mx, my, direction=1.0):
        w, h = self.ctx.size
        r = self.brush_radius
        x0, x1 = max(0, mx - r), min(w, mx + r)
        y0, y1 = max(0, my - r), min(h, my + r)
        pw, ph = x1 - x0, y1 - y0
        if pw < 8 or ph < 8:
            return

        arr = pygame.surfarray.pixels3d(self.canvas)
        patch = arr[x0:x1, y0:y1]
        src = patch.copy()

        cx, cy = float(mx - x0), float(my - y0)
        xx = np.arange(pw, dtype=np.float32)[:, None] - cx
        yy = np.arange(ph, dtype=np.float32)[None, :] - cy
        dist = np.sqrt(xx * xx + yy * yy)
        mask = dist < r
        if np.any(mask):
            ang = ((1.0 - dist / r) ** 2) * (0.26 * direction)
            ca, sa = np.cos(ang), np.sin(ang)
            sx = np.clip(np.rint(cx + xx * ca - yy * sa).astype(np.int32), 0, pw - 1)
            sy = np.clip(np.rint(cy + xx * sa + yy * ca).astype(np.int32), 0, ph - 1)
            patch[mask] = src[sx[mask], sy[mask]]
        del arr

    def _apply_rgb_glitch(self, mx, my):
        w, h = self.ctx.size
        r = self.brush_radius
        x0, x1 = max(0, mx - r), min(w, mx + r)
        y0, y1 = max(0, my - r), min(h, my + r)
        pw, ph = x1 - x0, y1 - y0
        if pw < 16 or ph < 12:
            return

        arr = pygame.surfarray.pixels3d(self.canvas)
        patch = arr[x0:x1, y0:y1]
        for _ in range(5):
            bh = random.randint(3, min(14, ph))
            by = random.randint(0, ph - bh)
            shift = random.randint(-26, 26)
            band = patch[:, by:by + bh].copy()
            patch[:, by:by + bh, 0] = np.roll(band[:, :, 0], shift - 6, axis=0)
            patch[:, by:by + bh, 1] = np.roll(band[:, :, 1], shift, axis=0)
            patch[:, by:by + bh, 2] = np.roll(band[:, :, 2], shift + 6, axis=0)
        del arr

    def _spawn_tile(self, mx, my):
        w, h = self.ctx.size
        sz = 38
        x0 = max(0, min(w - sz, mx - sz // 2))
        y0 = max(0, min(h - sz, my - sz // 2))
        surf = self.canvas.subsurface(pygame.Rect(x0, y0, sz, sz)).copy()
        pygame.draw.rect(self.canvas, (14, 16, 22), (x0, y0, sz, sz))
        pygame.draw.rect(self.canvas, (30, 34, 44), (x0, y0, sz, sz), 1)
        if len(self.tiles) > 85:
            self.tiles.pop(0)
        self.tiles.append([
            float(x0 + sz // 2), float(y0 + sz // 2),
            random.uniform(-160, 160), random.uniform(-240, -60),
            0.0, random.uniform(-280, 280), surf, 4.5,
        ])
        if not self.ctx.muted and "tile" in self.sounds:
            self.sounds["tile"].play()

    def _spawn_stream(self, x, y):
        if len(self.streams) < 120:
            col_x = (int(x) // 16) * 16
            length = random.randint(7, 16)
            chars = [random.randrange(len(self.glyphs)) for _ in range(length)]
            self.streams.append([col_x, float(y), random.uniform(220, 440), length, chars])

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.canvas = self.ctx.original.copy()
                self.tiles.clear()
                self.streams.clear()
                self.matrix_full = False
            elif event.key == pygame.K_SPACE:
                self.matrix_full = not self.matrix_full
            elif event.key == pygame.K_h:
                self.show_hud = not self.show_hud
            elif event.key == pygame.K_m:
                self.ctx.muted = not self.ctx.muted
                if self.ctx.muted:
                    self._stop_loop()
            elif event.key == pygame.K_LEFTBRACKET:
                self.brush_radius = max(24, self.brush_radius - 12)
            elif event.key == pygame.K_RIGHTBRACKET:
                self.brush_radius = min(140, self.brush_radius + 12)
            elif pygame.K_1 <= event.key <= pygame.K_5:
                self.tool = event.key - pygame.K_0
                self._stop_loop()
        elif event.type == pygame.MOUSEWHEEL:
            self.tool = ((self.tool - 1 - event.y) % 5) + 1
            self._stop_loop()

    def update(self, dt):
        self.tick += 1
        mx, my = pygame.mouse.get_pos()
        buttons = pygame.mouse.get_pressed()
        left_down, right_down = buttons[0], buttons[2]

        if left_down or (right_down and self.tool == 2):
            if self.tool == 1:
                self._apply_melt(mx, my)
                self._start_loop("warp")
            elif self.tool == 2:
                self._apply_vortex(mx, my, -1.0 if right_down else 1.0)
                self._start_loop("warp")
            elif self.tool == 3:
                self._apply_rgb_glitch(mx, my)
                self._start_loop("glitch")
            elif self.tool == 4 and self.tick % 3 == 0:
                self._spawn_tile(mx, my)
            elif self.tool == 5 and self.tick % 2 == 0:
                self._spawn_stream(mx + random.randint(-self.brush_radius, self.brush_radius), my - 20)
        else:
            self._stop_loop()

        w, h = self.ctx.size

        # Full-screen Matrix rain mode
        if self.matrix_full and self.tick % 2 == 0:
            self._spawn_stream(random.randint(0, w), random.randint(-120, 0))

        # Update falling shattered tiles
        alive_tiles = []
        for t in self.tiles:
            t[7] -= dt
            if t[7] <= 0:
                continue
            t[3] += 1180.0 * dt
            t[0] += t[2] * dt
            t[1] += t[3] * dt
            t[4] += t[5] * dt
            if t[1] > h - 20:
                t[1] = h - 20
                t[3] = -t[3] * 0.48
                t[2] *= 0.82
                t[5] *= 0.75
            alive_tiles.append(t)
        self.tiles = alive_tiles

        # Update Matrix streams
        alive_streams = []
        for s in self.streams:
            s[1] += s[2] * dt
            if self.tick % 4 == 0:
                idx = random.randrange(s[3])
                s[4][idx] = random.randrange(len(self.glyphs))
            if s[1] - s[3] * 18 < h:
                alive_streams.append(s)
        self.streams = alive_streams

    def draw(self, screen, fps):
        screen.blit(self.canvas, (0, 0))

        # Falling tiles
        for x, y, vx, vy, ang, vang, surf, life in self.tiles:
            rot = pygame.transform.rotate(surf, ang)
            screen.blit(rot, rot.get_rect(center=(int(x), int(y))).topleft)

        # Matrix digital rain
        for sx, sy, spd, length, chars in self.streams:
            for i in range(length):
                cy = int(sy - i * 18)
                if -18 <= cy <= self.ctx.size[1]:
                    g = self.head_glyphs[chars[i]] if i == 0 else self.glyphs[chars[i]]
                    screen.blit(g, (sx, cy))

        if self.show_hud:
            mute_tag = "MUTED" if self.ctx.muted else "SFX ON"
            m_tag = "ON" if self.matrix_full else "OFF"
            extra = " (RClick:Reverse)" if self.tool == 2 else ""
            hud_text = (
                f"[{self.tool}:{self.tool_names[self.tool]}{extra}]  1-5/Scroll:Tools  [/]:Size({self.brush_radius})  "
                f"SPACE:Matrix({m_tag})  R:Reset  M:{mute_tag}  H:Hide  TAB/ESC:Menu  [{int(fps)} FPS]"
            )
            label = self.ctx.font.render(hud_text, True, (240, 240, 240))
            bg = pygame.Surface((label.get_width() + 16, label.get_height() + 10), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 175))
            hx, hy = self.ctx.hud_origin
            screen.blit(bg, (hx, hy))
            screen.blit(label, (hx + 8, hy + 5))

        mx, my = pygame.mouse.get_pos()
        r = 20 if self.tool == 4 else self.brush_radius
        col = (65, 255, 115) if self.tool == 5 else (110, 220, 255)
        pygame.draw.circle(screen, (0, 0, 0), (mx, my), r, 3)
        pygame.draw.circle(screen, col, (mx, my), r, 1)
