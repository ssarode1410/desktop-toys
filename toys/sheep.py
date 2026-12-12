import math
import random
import pygame
from core import BaseToy, SAMPLE_RATE, build_sound

FLEECE_COLORS = [
    (248, 248, 244),
    (248, 248, 244),
    (248, 248, 244),
    (242, 236, 222),
    (222, 224, 230),
    (255, 222, 232),  # rare pastel pink
    (255, 232, 165),  # rare golden
]


def create_sheep_sounds():
    sounds = {}
    if not pygame.mixer.get_init():
        return sounds

    # Procedural "baa" at two slight pitch variations
    for key, base_f in (("baa1", 215.0), ("baa2", 265.0)):
        n = int(SAMPLE_RATE * 0.34)
        samples = []
        phase = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.sin(math.pi * min(1.0, t / 0.34)) ** 0.7
            vib = 1.0 + 0.055 * math.sin(math.tau * 26.0 * t)
            freq = base_f * vib * (1.0 - 0.12 * t)
            phase = (phase + freq / SAMPLE_RATE) % 1.0
            wave = (2.0 * phase - 1.0) * 0.45 + math.sin(math.tau * freq * 2.0 * t) * 0.3
            samples.append(wave * env * 0.38)
        sounds[key] = build_sound(samples)

    # Happy pet / snack chime
    n = int(SAMPLE_RATE * 0.16)
    s_chime = []
    for i in range(n):
        t = i / SAMPLE_RATE
        f = 620.0 if t < 0.07 else 840.0
        s_chime.append(math.sin(math.tau * f * t) * math.exp(-t * 14) * 0.32)
    sounds["chime"] = build_sound(s_chime)

    # Soft bounce pop
    n = int(SAMPLE_RATE * 0.09)
    s_pop = [
        math.sin(math.tau * (180 + 220 * (i / n)) * (i / SAMPLE_RATE)) * math.exp(-(i / SAMPLE_RATE) * 30) * 0.35
        for i in range(n)
    ]
    sounds["pop"] = build_sound(s_pop)

    # UFO tractor beam warble
    n = int(SAMPLE_RATE * 0.5)
    s_ufo = []
    for i in range(n):
        t = i / SAMPLE_RATE
        f = 340.0 + 95.0 * math.sin(math.tau * 8.0 * t)
        s_ufo.append(math.sin(math.tau * f * t) * 0.25)
    sounds["ufo"] = build_sound(s_ufo)

    return sounds


class Sheep:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.choice([-1, 1]) * random.uniform(45, 75)
        self.vy = 0.0
        self.facing = 1 if self.vx >= 0 else -1
        self.fleece = random.choice(FLEECE_COLORS)
        self.state = "WALK"  # WALK, IDLE, SLEEP, FALL, GRABBED, ABDUCTED
        self.state_timer = random.uniform(2.0, 5.0)
        self.walk_phase = random.uniform(0, math.tau)
        self.blink_timer = random.uniform(1.5, 4.5)
        self.z_timer = 0.0
        self.spin = 0.0

    def pick_next_ground_state(self):
        roll = random.random()
        if roll < 0.55:
            self.state = "WALK"
            self.facing = random.choice([-1, 1])
            self.vx = self.facing * random.uniform(48, 82)
            self.state_timer = random.uniform(2.2, 5.5)
        elif roll < 0.80:
            self.state = "IDLE"
            self.vx = 0.0
            self.state_timer = random.uniform(1.4, 3.0)
        else:
            self.state = "SLEEP"
            self.vx = 0.0
            self.state_timer = random.uniform(3.5, 7.0)


class DesktopSheep(BaseToy):
    name = "Desktop Sheep"
    subtitle = "Fluffy desktop pets that walk, hop, nap, eat clover & get abducted by UFOs"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.sounds = create_sheep_sounds()
        self.sheep = []
        self.foods = []      # [x, y, vy]
        self.particles = []  # [x, y, vx, vy, life, kind, text_or_col]

        self.tool = 1
        self.grabbed = None
        self.prev_mouse = (0, 0)
        self.ufo_playing = False
        self.show_hud = True
        self.tick = 0
        self.z_font = pygame.font.SysFont("consolas", 14, bold=True)

        self.tool_names = {
            1: "Hand (Grab/Pet)",
            2: "Drop Clover",
            3: "Spawn Sheep",
            4: "UFO Beam",
        }

        self._reset()

    def _reset(self):
        self.sheep.clear()
        self.foods.clear()
        self.particles.clear()
        self.grabbed = None
        pr = self.ctx.primary_rect
        floor_y = self.ctx.size[1] - 28
        for i in range(6):
            sx = pr.x + int(pr.width * (0.18 + 0.13 * i))
            self.sheep.append(Sheep(sx, floor_y))

    def on_enter(self):
        pygame.mouse.set_visible(True)

    def on_exit(self):
        self._stop_ufo()
        self.grabbed = None
        pygame.mouse.set_visible(True)

    def _play_sfx(self, name):
        if not self.ctx.muted and name in self.sounds:
            self.sounds[name].play()

    def _play_baa(self):
        self._play_sfx(random.choice(("baa1", "baa2")))

    def _stop_ufo(self):
        if self.ufo_playing and "ufo" in self.sounds:
            self.sounds["ufo"].stop()
        self.ufo_playing = False

    def _spawn_heart(self, x, y):
        self.particles.append([x + random.uniform(-10, 10), y - 22, random.uniform(-15, 15), -45.0, 0.9, "heart", (255, 85, 125)])

    def _find_sheep(self, mx, my, radius=34):
        for s in reversed(self.sheep):
            if math.hypot(s.x - mx, s.y - my) <= radius:
                return s
        return None

    def handle_event(self, event):
        mx, my = pygame.mouse.get_pos()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self._reset()
            elif event.key == pygame.K_h:
                self.show_hud = not self.show_hud
            elif event.key == pygame.K_m:
                self.ctx.muted = not self.ctx.muted
                if self.ctx.muted:
                    self._stop_ufo()
            elif pygame.K_1 <= event.key <= pygame.K_4:
                self.tool = event.key - pygame.K_0
                self.grabbed = None
                self._stop_ufo()
        elif event.type == pygame.MOUSEWHEEL:
            self.tool = ((self.tool - 1 - event.y) % 4) + 1
            self.grabbed = None
            self._stop_ufo()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                if self.tool == 1:
                    s = self._find_sheep(mx, my)
                    if s is not None:
                        self.grabbed = s
                        s.state = "GRABBED"
                        s.vx = s.vy = 0.0
                        self._play_baa()
                elif self.tool == 2:
                    if len(self.foods) < 20:
                        self.foods.append([float(mx), float(my), 0.0])
                        self._play_sfx("pop")
                elif self.tool == 3:
                    if len(self.sheep) < 40:
                        ns = Sheep(mx, my)
                        ns.state = "FALL"
                        self.sheep.append(ns)
                        self._play_baa()
            elif event.button == 3 and self.tool == 1:
                s = self._find_sheep(mx, my, radius=42)
                if s is not None:
                    self._play_baa()
                    for _ in range(3):
                        self._spawn_heart(s.x, s.y)
                    if s.state == "SLEEP":
                        s.state = "IDLE"
                        s.state_timer = 1.5
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.grabbed is not None:
                self.grabbed.state = "FALL"
                self.grabbed = None
            self._stop_ufo()

    def update(self, dt):
        self.tick += 1
        mx, my = pygame.mouse.get_pos()
        mvx = (mx - self.prev_mouse[0]) / max(dt, 0.008)
        mvy = (my - self.prev_mouse[1]) / max(dt, 0.008)
        self.prev_mouse = (mx, my)

        w, h = self.ctx.size
        floor_y = h - 28
        mouse_down = pygame.mouse.get_pressed()[0]

        # Update dropped food (clover)
        for f in self.foods:
            if f[1] < floor_y + 10:
                f[2] += 950.0 * dt
                f[1] = min(floor_y + 10, f[1] + f[2] * dt)
            else:
                f[2] = 0.0

        # UFO tractor beam
        ufo_active = (self.tool == 4 and mouse_down)
        if ufo_active:
            if not self.ufo_playing and not self.ctx.muted and "ufo" in self.sounds:
                self.sounds["ufo"].play(-1)
                self.ufo_playing = True
        else:
            self._stop_ufo()

        # Update each sheep
        for s in self.sheep:
            s.blink_timer -= dt
            if s.blink_timer <= -0.14:
                s.blink_timer = random.uniform(2.0, 5.5)

            if s is self.grabbed and mouse_down:
                s.x += (mx - s.x) * 0.45
                s.y += (my - s.y) * 0.45
                s.vx = max(-1100.0, min(1100.0, mvx * 0.65))
                s.vy = max(-1100.0, min(1100.0, mvy * 0.65))
                s.facing = 1 if s.vx >= 0 else -1
                continue

            # Check UFO beam capture cone
            in_beam = False
            if ufo_active and s.y > my + 20:
                dy = s.y - my
                half_w = 24 + dy * 0.22
                if abs(s.x - mx) <= half_w:
                    in_beam = True
                    s.state = "ABDUCTED"
                    s.x += (mx - s.x) * 3.5 * dt
                    s.vy = max(-220.0, s.vy - 520.0 * dt)
                    s.y += s.vy * dt
                    s.spin += 5.5 * dt
                    if s.y < my + 42:
                        s.y = my + 42
                        s.vy = 0.0
                    if self.tick % 6 == 0:
                        self.particles.append([s.x + random.uniform(-16, 16), s.y, 0, -40, 0.4, "spark", (120, 255, 180)])

            if s.state == "ABDUCTED" and not in_beam:
                s.state = "FALL"
                s.spin = 0.0

            if s.state == "FALL":
                s.vy += 1250.0 * dt
                s.x += s.vx * dt
                s.y += s.vy * dt
                if s.x < 24:
                    s.x, s.vx = 24, abs(s.vx) * 0.65
                    s.facing = 1
                elif s.x > w - 24:
                    s.x, s.vx = w - 24, -abs(s.vx) * 0.65
                    s.facing = -1
                if s.y < 24:
                    s.y, s.vy = 24, abs(s.vy) * 0.5
                if s.y >= floor_y:
                    s.y = floor_y
                    if abs(s.vy) > 220:
                        s.vy = -s.vy * 0.38
                        s.vx *= 0.72
                        self._play_sfx("pop")
                    else:
                        s.vy = 0.0
                        s.pick_next_ground_state()
                continue

            if s.state == "ABDUCTED":
                continue

            # Ground AI: chase nearest food if any is on screen
            target_food = None
            if self.foods and s.state != "SLEEP":
                best_d = 460.0
                for f in self.foods:
                    d = abs(f[0] - s.x)
                    if d < best_d and f[1] >= floor_y - 20:
                        best_d = d
                        target_food = f

            if target_food is not None:
                dx = target_food[0] - s.x
                if abs(dx) < 22:
                    self.foods.remove(target_food)
                    self._play_sfx("chime")
                    for _ in range(3):
                        self._spawn_heart(s.x, s.y)
                    for _ in range(6):
                        self.particles.append([
                            target_food[0], target_food[1],
                            random.uniform(-70, 70), random.uniform(-110, -40),
                            0.35, "spark", (95, 220, 85),
                        ])
                    s.vy = -190.0
                    s.state = "FALL"
                else:
                    s.facing = 1 if dx > 0 else -1
                    s.vx = s.facing * 135.0
                    s.x += s.vx * dt
                    s.walk_phase += 14.0 * dt
                continue

            # Regular ground states
            s.state_timer -= dt
            if s.state == "WALK":
                s.x += s.vx * dt
                s.walk_phase += abs(s.vx) * 0.14 * dt
                if s.x < 28:
                    s.x, s.facing, s.vx = 28, 1, abs(s.vx)
                elif s.x > w - 28:
                    s.x, s.facing, s.vx = w - 28, -1, -abs(s.vx)
                # Occasional happy hop
                if random.random() < 0.004:
                    s.vy = -250.0
                    s.state = "FALL"
                    self._play_sfx("pop")
            elif s.state == "SLEEP":
                s.z_timer -= dt
                if s.z_timer <= 0:
                    s.z_timer = 0.85
                    self.particles.append([s.x + s.facing * 14, s.y - 18, 14.0, -32.0, 1.3, "z", (220, 235, 255)])

            if s.state_timer <= 0:
                s.pick_next_ground_state()

        # Update particles
        alive_p = []
        for p in self.particles:
            p[4] -= dt
            if p[4] > 0:
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                alive_p.append(p)
        self.particles = alive_p[-160:]

    def _draw_sheep(self, screen, s):
        x, y = int(s.x), int(s.y)
        f = s.facing
        sleeping = s.state == "SLEEP"
        scared = s.state in ("GRABBED", "ABDUCTED")
        bob = int(abs(math.sin(s.walk_phase)) * 3) if s.state == "WALK" else 0
        body_y = y + (7 if sleeping else -bob)

        # Ground shadow
        if s.y >= self.ctx.size[1] - 42:
            sh = pygame.Surface((46, 12), pygame.SRCALPHA)
            pygame.draw.ellipse(sh, (0, 0, 0, 75), (0, 0, 46, 12))
            screen.blit(sh, (x - 23, self.ctx.size[1] - 11))

        # Animated stubby legs (tucked under when sleeping)
        if not sleeping:
            swing = int(math.sin(s.walk_phase) * 5) if s.state == "WALK" else 0
            for lx, off in ((-12, swing), (-5, -swing), (5, swing), (12, -swing)):
                pygame.draw.line(screen, (34, 34, 40), (x + lx, body_y + 8), (x + lx + off, body_y + 22), 5)

        # Fluffy cloud-wool body (outline pass + fill pass)
        puffs = [(-14, 0, 12), (-5, -7, 13), (6, -6, 13), (14, 1, 11), (4, 6, 12), (-7, 6, 12)]
        for px, py, pr in puffs:
            pygame.draw.circle(screen, (45, 45, 52), (x + px, body_y + py), pr + 2)
        for px, py, pr in puffs:
            pygame.draw.circle(screen, s.fleece, (x + px, body_y + py), pr)

        # Head + floppy ear
        hx = x + f * 18
        hy = body_y + (4 if sleeping else -3)
        pygame.draw.ellipse(screen, (38, 38, 44), (hx - 10, hy - 8, 20, 16))
        # Floppy ear
        ear_x = hx - f * 7
        pygame.draw.ellipse(screen, (28, 28, 34), (ear_x - 4, hy - 3, 8, 10))
        # Cute wool tuft on forehead
        pygame.draw.circle(screen, s.fleece, (hx - f * 2, hy - 8), 5)

        # Eyes
        ex = hx + f * 3
        ey = hy - 1
        if sleeping:
            pygame.draw.line(screen, (220, 220, 230), (ex - 3, ey), (ex + 3, ey), 2)
        elif scared:
            pygame.draw.circle(screen, (255, 255, 255), (ex, ey), 4)
            pygame.draw.circle(screen, (20, 20, 24), (ex, ey), 2)
        elif s.blink_timer > 0:
            pygame.draw.circle(screen, (255, 255, 255), (ex, ey), 3)
            pygame.draw.circle(screen, (20, 20, 24), (ex + f, ey), 1)
        else:
            pygame.draw.line(screen, (210, 210, 220), (ex - 2, ey), (ex + 2, ey), 2)

    def draw(self, screen, fps):
        screen.blit(self.ctx.original, (0, 0))

        # Clover snacks
        for fx, fy, _ in self.foods:
            ix, iy = int(fx), int(fy)
            for ox, oy in ((-5, -2), (5, -2), (0, -7)):
                pygame.draw.circle(screen, (30, 95, 35), (ix + ox, iy + oy), 6)
                pygame.draw.circle(screen, (95, 220, 90), (ix + ox, iy + oy), 4)
            pygame.draw.line(screen, (55, 160, 55), (ix, iy - 1), (ix, iy + 6), 2)

        # Sheep herd
        for s in self.sheep:
            self._draw_sheep(screen, s)

        # UFO saucer + translucent tractor beam
        mx, my = pygame.mouse.get_pos()
        if self.tool == 4 and pygame.mouse.get_pressed()[0]:
            beam_h = max(40, self.ctx.size[1] - my)
            top_w = 24
            bot_w = int(24 + beam_h * 0.22)
            beam = pygame.Surface((bot_w * 2, beam_h), pygame.SRCALPHA)
            pts = [(bot_w - top_w, 0), (bot_w + top_w, 0), (bot_w * 2, beam_h), (0, beam_h)]
            pygame.draw.polygon(beam, (95, 255, 175, 65), pts)
            screen.blit(beam, (mx - bot_w, my + 8))

            # Saucer body
            pygame.draw.ellipse(screen, (115, 235, 255), (mx - 20, my - 18, 40, 22))
            pygame.draw.ellipse(screen, (75, 85, 102), (mx - 38, my - 6, 76, 20))
            pygame.draw.ellipse(screen, (160, 175, 195), (mx - 36, my - 4, 72, 12))
            for i in range(-2, 3):
                col = (255, 235, 80) if (self.tick // 4 + i) % 2 == 0 else (90, 255, 170)
                pygame.draw.circle(screen, col, (mx + i * 13, my + 4), 3)

        # Floating hearts, Zzz, and crumbs
        for px, py, vx, vy, life, kind, val in self.particles:
            ix, iy = int(px), int(py)
            if kind == "heart":
                pygame.draw.circle(screen, val, (ix - 3, iy), 4)
                pygame.draw.circle(screen, val, (ix + 3, iy), 4)
                pygame.draw.polygon(screen, val, [(ix - 7, iy + 1), (ix + 7, iy + 1), (ix, iy + 9)])
            elif kind == "z":
                lbl = self.z_font.render("Z", True, val)
                screen.blit(lbl, (ix, iy))
            else:
                pygame.draw.circle(screen, val, (ix, iy), 3)

        if self.show_hud:
            mute_tag = "MUTED" if self.ctx.muted else "SFX ON"
            extra = " (RClick:Pet)" if self.tool == 1 else ""
            hud_text = (
                f"[{self.tool}:{self.tool_names[self.tool]}{extra}]  1-4/Scroll:Tools  "
                f"Herd:{len(self.sheep)}  R:Reset  M:{mute_tag}  H:Hide  TAB/ESC:Menu  [{int(fps)} FPS]"
            )
            label = self.ctx.font.render(hud_text, True, (240, 240, 240))
            bg = pygame.Surface((label.get_width() + 16, label.get_height() + 10), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 175))
            hx, hy = self.ctx.hud_origin
            screen.blit(bg, (hx, hy))
            screen.blit(label, (hx + 8, hy + 5))
