import math
import random
import numpy as np
import pygame
from core import BaseToy, SAMPLE_RATE, build_sound

LEDGE_CELL = 4


def create_rain_sounds():
    sounds = {}
    if not pygame.mixer.get_init():
        return sounds

    # Soft looping pink/brown-filtered rain ambience
    n = int(SAMPLE_RATE * 1.6)
    s_rain = []
    lp1 = lp2 = 0.0
    for i in range(n):
        raw = random.uniform(-1.0, 1.0)
        lp1 = lp1 * 0.84 + raw * 0.16
        lp2 = lp2 * 0.94 + lp1 * 0.06
        # Crossfade loop seam smoothly
        fade = 1.0
        if i < 600:
            fade = i / 600.0
        elif i > n - 600:
            fade = (n - i) / 600.0
        s_rain.append((lp1 * 0.35 + lp2 * 0.65) * 0.55 * fade)
    sounds["rain"] = build_sound(s_rain)
    sounds["rain"].set_volume(0.32)

    # Gentle water droplet plink (2 slight pitch variants)
    for key, base_f in (("drop1", 560.0), ("drop2", 720.0)):
        n = int(SAMPLE_RATE * 0.14)
        s_drop = []
        for i in range(n):
            t = i / SAMPLE_RATE
            freq = base_f * (1.0 + 0.55 * (1.0 - math.exp(-t * 28.0)))
            s_drop.append(math.sin(math.tau * freq * t) * math.exp(-t * 26.0) * 0.35)
        sounds[key] = build_sound(s_drop)

    # Soft rolling thunder
    n = int(SAMPLE_RATE * 1.45)
    s_thun = []
    lp = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        lp = lp * 0.94 + random.uniform(-1.0, 1.0) * 0.06
        crack = random.uniform(-1.0, 1.0) * math.exp(-t * 24.0) * 0.35
        swell = math.sin(math.tau * 2.2 * t) * 0.25 + 0.75
        rumble = lp * math.exp(-t * 1.8) * 2.4 * swell
        s_thun.append(rumble + crack)
    sounds["thunder"] = build_sound(s_thun)
    sounds["thunder"].set_volume(0.55)

    return sounds


class DesktopRain(BaseToy):
    name = "Desktop Rain & Ripples"
    subtitle = "Ambient rain on desktop ledges, water ripples, umbrella & distant thunder"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.sounds = create_rain_sounds()
        self.ledge_mask = self._build_ledge_mask(ctx.original)
        self._ledge_surf = None

        self.tool = 1
        self.intensity = 220  # Target number of raindrops (80..420)
        self.wind_modes = [("Calm", 0.0), ("Breeze", 95.0), ("Gust", 210.0), ("Left Breeze", -110.0)]
        self.wind_idx = 1
        self.tint_modes = [("Dusk", 55), ("Night", 110), ("Clear", 0)]
        self.tint_idx = 0
        self.use_ledges = True
        self.show_ledges = False
        self.show_hud = True

        self.drops = []     # [x, y, speed, length, shade]
        self.splashes = []  # [x, y, vx, vy, life]
        self.ripples = []   # [x, y, radius, max_r, life, max_life]
        self.bolts = []     # [points_list, life]
        self.flash_alpha = 0.0
        self.rain_playing = False
        self.drop_cd = 0.0
        self.tick = 0

        self.tint_surf = pygame.Surface(ctx.size, pygame.SRCALPHA)
        self._update_tint_surface()

        self.tool_names = {
            1: "Ripples",
            2: "Umbrella",
            3: "Lightning",
        }

        self._seed_rain()

    def _build_ledge_mask(self, surface):
        w, h = surface.get_size()
        gw, gh = max(4, w // LEDGE_CELL), max(4, h // LEDGE_CELL)
        small = pygame.transform.smoothscale(surface, (gw, gh))
        arr = pygame.surfarray.array3d(small).transpose(1, 0, 2).astype(np.float32)
        gray = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
        gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
        raw = gy > 34.0
        clean = np.zeros_like(raw)
        if gw >= 4:
            run4 = raw[:, :-3] & raw[:, 1:-2] & raw[:, 2:-1] & raw[:, 3:]
            clean[:, :-3] |= run4
            clean[:, 1:-2] |= run4
            clean[:, 2:-1] |= run4
            clean[:, 3:] |= run4
        clean[:6, :] = False
        return clean

    def _get_ledge_surf(self):
        if self._ledge_surf is None:
            gh, gw = self.ledge_mask.shape
            rgb = np.zeros((gh, gw, 3), dtype=np.uint8)
            rgb[self.ledge_mask] = (120, 200, 235)
            small = pygame.image.frombuffer(rgb, (gw, gh), "RGB")
            surf = pygame.transform.scale(small, self.ctx.size)
            surf.set_colorkey((0, 0, 0))
            surf.set_alpha(135)
            self._ledge_surf = surf
        return self._ledge_surf

    def _update_tint_surface(self):
        alpha = self.tint_modes[self.tint_idx][1]
        self.tint_surf.fill((12, 20, 32, alpha))

    def _new_drop(self, random_y=False):
        w, h = self.ctx.size
        x = random.uniform(-160, w + 160)
        y = random.uniform(-h, h) if random_y else random.uniform(-120, -10)
        speed = random.uniform(540.0, 920.0)
        length = random.uniform(12.0, 24.0)
        shade = random.randint(155, 225)
        return [x, y, speed, length, shade]

    def _seed_rain(self):
        self.drops = [self._new_drop(random_y=True) for _ in range(self.intensity)]

    def on_enter(self):
        pygame.mouse.set_visible(self.tool != 2)
        if not self.ctx.muted and "rain" in self.sounds and not self.rain_playing:
            self.sounds["rain"].play(-1)
            self.rain_playing = True

    def on_exit(self):
        self._stop_rain()
        pygame.mouse.set_visible(True)

    def _stop_rain(self):
        if self.rain_playing and "rain" in self.sounds:
            self.sounds["rain"].stop()
        self.rain_playing = False

    def _spawn_splash(self, x, y, count=3, spread=95.0):
        for _ in range(count):
            if len(self.splashes) < 260:
                self.splashes.append([
                    x, y,
                    random.uniform(-spread, spread),
                    random.uniform(-145.0, -45.0),
                    random.uniform(0.18, 0.38),
                ])

    def _spawn_ripple(self, x, y, play_sound=True):
        if len(self.ripples) >= 32:
            self.ripples.pop(0)
        max_r = random.uniform(48.0, 82.0)
        life = random.uniform(0.65, 0.95)
        self.ripples.append([float(x), float(y), 6.0, max_r, life, life])
        if play_sound and self.drop_cd <= 0.0 and not self.ctx.muted:
            key = random.choice(("drop1", "drop2"))
            if key in self.sounds:
                self.sounds[key].play()
                self.drop_cd = 0.08

    def _spawn_lightning(self, target_x, target_y):
        pts = [(float(target_x + random.uniform(-60, 60)), 0.0)]
        steps = 11
        for i in range(1, steps + 1):
            t = i / steps
            px = pts[0][0] + (target_x - pts[0][0]) * t + random.uniform(-34, 34) * (1.0 - t * 0.4)
            py = target_y * t
            pts.append((px, py))
        self.bolts.append([pts, 0.28])
        self.flash_alpha = 95.0
        self._spawn_ripple(target_x, target_y, play_sound=False)
        self._spawn_splash(target_x, target_y, count=10, spread=180.0)
        if not self.ctx.muted and "thunder" in self.sounds:
            self.sounds["thunder"].play()

    def handle_event(self, event):
        mx, my = pygame.mouse.get_pos()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.ripples.clear()
                self.splashes.clear()
                self.bolts.clear()
                self._seed_rain()
            elif event.key == pygame.K_e:
                self.use_ledges = not self.use_ledges
            elif event.key == pygame.K_c:
                self.show_ledges = not self.show_ledges
            elif event.key == pygame.K_w:
                self.wind_idx = (self.wind_idx + 1) % len(self.wind_modes)
            elif event.key == pygame.K_d:
                self.tint_idx = (self.tint_idx + 1) % len(self.tint_modes)
                self._update_tint_surface()
            elif event.key == pygame.K_h:
                self.show_hud = not self.show_hud
            elif event.key == pygame.K_m:
                self.ctx.muted = not self.ctx.muted
                if self.ctx.muted:
                    self._stop_rain()
                elif "rain" in self.sounds:
                    self.sounds["rain"].play(-1)
                    self.rain_playing = True
            elif event.key == pygame.K_LEFTBRACKET:
                self.intensity = max(80, self.intensity - 40)
            elif event.key == pygame.K_RIGHTBRACKET:
                self.intensity = min(420, self.intensity + 40)
            elif pygame.K_1 <= event.key <= pygame.K_3:
                self.tool = event.key - pygame.K_0
                pygame.mouse.set_visible(self.tool != 2)
        elif event.type == pygame.MOUSEWHEEL:
            self.intensity = max(80, min(420, self.intensity + event.y * 30))
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.tool == 1:
                self._spawn_ripple(mx, my, play_sound=True)
                self._spawn_splash(mx, my, count=4, spread=110.0)
            elif self.tool == 3:
                self._spawn_lightning(mx, my)

    def update(self, dt):
        self.tick += 1
        self.drop_cd = max(0.0, self.drop_cd - dt)
        self.flash_alpha = max(0.0, self.flash_alpha - 360.0 * dt)
        mx, my = pygame.mouse.get_pos()

        # Continuous ripples while dragging in Ripple mode
        if self.tool == 1 and pygame.mouse.get_pressed()[0] and self.tick % 5 == 0:
            self._spawn_ripple(mx, my, play_sound=True)

        # Match drop count to intensity
        if len(self.drops) < self.intensity:
            for _ in range(min(10, self.intensity - len(self.drops))):
                self.drops.append(self._new_drop(random_y=False))
        elif len(self.drops) > self.intensity:
            self.drops = self.drops[:self.intensity]

        w, h = self.ctx.size
        wind_vx = self.wind_modes[self.wind_idx][1]
        ledges = self.ledge_mask if self.use_ledges else None
        gh, gw = ledges.shape if ledges is not None else (0, 0)
        umb_active = (self.tool == 2)
        umb_r = 68.0

        for d in self.drops:
            prev_y = d[1]
            d[0] += wind_vx * dt
            d[1] += d[2] * dt

            hit = False
            # Umbrella dome deflection
            if umb_active and d[1] <= my + 12:
                dx = d[0] - mx
                dy = d[1] - (my + 8)
                if dx * dx + dy * dy <= umb_r * umb_r:
                    self._spawn_splash(d[0], d[1], count=2, spread=120.0)
                    hit = True

            # Desktop ledge splash
            if not hit and ledges is not None and 0 <= d[0] < w and d[1] > 24:
                gx = int(d[0] // LEDGE_CELL)
                if 0 <= gx < gw:
                    gy0 = max(1, int(prev_y // LEDGE_CELL))
                    gy1 = min(gh - 1, int(d[1] // LEDGE_CELL))
                    if gy1 - gy0 > 6:
                        gy0 = gy1 - 6
                    for gy in range(gy0, gy1 + 1):
                        if ledges[gy, gx] and random.random() < 0.38:
                            self._spawn_splash(d[0], gy * LEDGE_CELL, count=2, spread=85.0)
                            hit = True
                            break

            # Bottom of screen
            if not hit and d[1] >= h - 2:
                if random.random() < 0.45:
                    self._spawn_splash(d[0], h - 2, count=2, spread=90.0)
                hit = True

            if hit or d[0] < -200 or d[0] > w + 200:
                nd = self._new_drop(random_y=False)
                d[0], d[1], d[2], d[3], d[4] = nd

        # Update splashes
        alive_s = []
        for s in self.splashes:
            s[4] -= dt
            if s[4] > 0:
                s[3] += 540.0 * dt
                s[0] += s[2] * dt
                s[1] += s[3] * dt
                alive_s.append(s)
        self.splashes = alive_s

        # Update ripples
        alive_r = []
        for r in self.ripples:
            r[4] -= dt
            if r[4] > 0:
                progress = 1.0 - (r[4] / r[5])
                r[2] = 6.0 + (r[3] - 6.0) * (1.0 - (1.0 - progress) ** 2)
                alive_r.append(r)
        self.ripples = alive_r

        # Update lightning bolts
        self.bolts = [[pts, life - dt] for pts, life in self.bolts if life - dt > 0]

    def draw(self, screen, fps):
        screen.blit(self.ctx.original, (0, 0))

        # Calm dusk/night veil
        if self.tint_modes[self.tint_idx][1] > 0:
            screen.blit(self.tint_surf, (0, 0))

        if self.show_ledges and self.use_ledges:
            screen.blit(self._get_ledge_surf(), (0, 0))

        # Rain streaks
        wind_vx = self.wind_modes[self.wind_idx][1]
        for x, y, spd, length, shade in self.drops:
            dx = (wind_vx / spd) * length
            col = (shade - 25, shade, min(255, shade + 24))
            pygame.draw.line(screen, col, (int(x - dx), int(y - length)), (int(x), int(y)), 1)

        # Splash droplets
        for sx, sy, vx, vy, life in self.splashes:
            pygame.draw.circle(screen, (195, 226, 248), (int(sx), int(sy)), 2)

        # Concentric translucent ripples
        for rx, ry, rad, max_r, life, max_life in self.ripples:
            alpha = int(175 * (life / max_life))
            r_int = int(rad)
            sz = r_int * 2 + 6
            surf = pygame.Surface((sz, sz), pygame.SRCALPHA)
            c = sz // 2
            pygame.draw.circle(surf, (175, 224, 248, alpha), (c, c), r_int, 2)
            if r_int > 16:
                pygame.draw.circle(surf, (175, 224, 248, alpha // 2), (c, c), int(r_int * 0.62), 1)
            screen.blit(surf, (int(rx) - c, int(ry) - c))

        # Umbrella dome cursor
        if self.tool == 2:
            mx, my = pygame.mouse.get_pos()
            umb = pygame.Surface((144, 96), pygame.SRCALPHA)
            pygame.draw.arc(umb, (150, 210, 238, 220), (4, 12, 136, 136), 0.0, math.pi, 4)
            pygame.draw.polygon(
                umb, (90, 155, 195, 72),
                [(4, 80)] + [(72 + int(math.cos(a) * 68), 80 - int(math.sin(a) * 68)) for a in np.linspace(math.pi, 0, 18)] + [(140, 80)],
            )
            screen.blit(umb, (mx - 72, my - 72))
            pygame.draw.line(screen, (205, 220, 232), (mx, my + 8), (mx, my + 48), 3)
            pygame.draw.arc(screen, (205, 220, 232), (mx, my + 42, 14, 14), math.pi, math.tau, 3)

        # Lightning bolts + brief soft flash
        for pts, life in self.bolts:
            if len(pts) >= 2:
                pygame.draw.lines(screen, (150, 205, 255), False, pts, 5)
                pygame.draw.lines(screen, (245, 250, 255), False, pts, 2)

        if self.flash_alpha > 1.0:
            flash = pygame.Surface(self.ctx.size, pygame.SRCALPHA)
            flash.fill((220, 238, 255, int(self.flash_alpha)))
            screen.blit(flash, (0, 0))

        if self.show_hud:
            w_tag = self.wind_modes[self.wind_idx][0]
            t_tag = self.tint_modes[self.tint_idx][0]
            e_tag = "ON" if self.use_ledges else "OFF"
            mute_tag = "MUTED" if self.ctx.muted else "SFX ON"
            hud_text = (
                f"[{self.tool}:{self.tool_names[self.tool]}]  1-3:Tools  Scroll/[/]:Rain({self.intensity})  "
                f"W:Wind({w_tag})  D:Mood({t_tag})  E:Ledges({e_tag})  C:ShowLedges  "
                f"F12:Snap  M:{mute_tag}  H:Hide  TAB/ESC:Menu  [{int(fps)} FPS]"
            )
            self.ctx.draw_hud(screen, hud_text)
