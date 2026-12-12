import math
import random
import numpy as np
import pygame
from core import BaseToy, SAMPLE_RATE, build_sound

CELL = 8


def create_ant_sounds():
    sounds = {}
    if not pygame.mixer.get_init():
        return sounds

    # Crumb drop tap
    n = int(SAMPLE_RATE * 0.05)
    sounds["crumb"] = build_sound(
        [math.sin(math.tau * 760 * (i / SAMPLE_RATE)) * math.exp(-(i / SAMPLE_RATE) * 85) * 0.3 for i in range(n)]
    )

    # Swat slap
    n = int(SAMPLE_RATE * 0.14)
    s_swat = []
    for i in range(n):
        t = i / SAMPLE_RATE
        thump = math.sin(math.tau * (140 * math.exp(-t * 25)) * t) * math.exp(-t * 28) * 0.65
        snap = random.uniform(-1, 1) * math.exp(-t * 45) * 0.55
        s_swat.append(thump + snap)
    sounds["swat"] = build_sound(s_swat)

    # Nest delivery chime
    n = int(SAMPLE_RATE * 0.07)
    sounds["deliver"] = build_sound(
        [math.sin(math.tau * 1040 * (i / SAMPLE_RATE)) * math.exp(-(i / SAMPLE_RATE) * 55) * 0.16 for i in range(n)]
    )

    return sounds


class DesktopAnts(BaseToy):
    name = "Desktop Ant Colony"
    subtitle = "Swarm pheromone trails, foraging crumbs, obstacle walls & swat scatter"

    def __init__(self, ctx):
        super().__init__(ctx)
        w, h = ctx.size
        self.gw = max(4, w // CELL)
        self.gh = max(4, h // CELL)

        self.pher = np.zeros((self.gh, self.gw), dtype=np.float32)
        self.walls = np.zeros((self.gh, self.gw), dtype=np.bool_)
        self.sounds = create_ant_sounds()

        self.nest = (ctx.primary_rect.centerx, ctx.primary_rect.bottom - 58)
        self.ants = []    # [x, y, angle, carrying, panic_timer]
        self.crumbs = []  # [x, y, amount]
        self.ripples = [] # [x, y, radius, life]
        self.delivered = 0

        self.tool = 1
        self.show_pher = True
        self.show_hud = True
        self.tick = 0
        self.deliver_cd = 0.0

        self.tool_names = {
            1: "Drop Crumbs",
            2: "Draw Wall",
            3: "Swat / Scatter",
            4: "Spawn Ants",
        }

        self._reset()

    def _reset(self):
        self.pher.fill(0.0)
        self.walls.fill(False)
        self.crumbs.clear()
        self.ripples.clear()
        self.ants.clear()
        self.delivered = 0

        nx, ny = self.nest
        for _ in range(130):
            ang = random.uniform(0, math.tau)
            dist = random.uniform(8, 36)
            self.ants.append([nx + math.cos(ang) * dist, ny + math.sin(ang) * dist, ang, False, 0.0])

        # Seed two starter crumb piles on the primary monitor
        pr = self.ctx.primary_rect
        self.crumbs.append([float(pr.x + pr.width * 0.28), float(pr.y + pr.height * 0.42), 30])
        self.crumbs.append([float(pr.x + pr.width * 0.72), float(pr.y + pr.height * 0.35), 30])

    def on_enter(self):
        pygame.mouse.set_visible(True)

    def on_exit(self):
        pygame.mouse.set_visible(True)

    def _play_sfx(self, name):
        if not self.ctx.muted and name in self.sounds:
            self.sounds[name].play()

    def _paint_wall(self, mx, my, erase=False):
        gx, gy = mx // CELL, my // CELL
        r = 2
        y0, y1 = max(0, gy - r), min(self.gh, gy + r + 1)
        x0, x1 = max(0, gx - r), min(self.gw, gx + r + 1)
        self.walls[y0:y1, x0:x1] = not erase

    def _sense(self, x, y, ang):
        sx = int((x + math.cos(ang) * 20.0) // CELL)
        sy = int((y + math.sin(ang) * 20.0) // CELL)
        if sx < 0 or sx >= self.gw or sy < 0 or sy >= self.gh or self.walls[sy, sx]:
            return -1.0
        return float(self.pher[sy, sx])

    def handle_event(self, event):
        mx, my = pygame.mouse.get_pos()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self._reset()
            elif event.key == pygame.K_p:
                self.show_pher = not self.show_pher
            elif event.key == pygame.K_h:
                self.show_hud = not self.show_hud
            elif event.key == pygame.K_m:
                self.ctx.muted = not self.ctx.muted
            elif pygame.K_1 <= event.key <= pygame.K_4:
                self.tool = event.key - pygame.K_0
        elif event.type == pygame.MOUSEWHEEL:
            self.tool = ((self.tool - 1 - event.y) % 4) + 1
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.tool == 1:
                if len(self.crumbs) < 40:
                    self.crumbs.append([float(mx), float(my), 24])
                    self._play_sfx("crumb")
            elif self.tool == 3:
                self._play_sfx("swat")
                self.ripples.append([mx, my, 12.0, 0.35])
                for a in self.ants:
                    dx, dy = a[0] - mx, a[1] - my
                    dist = math.hypot(dx, dy)
                    if dist < 170:
                        a[2] = math.atan2(dy, dx) + random.uniform(-0.35, 0.35)
                        a[4] = random.uniform(0.9, 1.5)
                        a[3] = False

    def update(self, dt):
        self.tick += 1
        self.deliver_cd = max(0.0, self.deliver_cd - dt)
        mx, my = pygame.mouse.get_pos()
        buttons = pygame.mouse.get_pressed()

        if buttons[0]:
            if self.tool == 1 and self.tick % 6 == 0 and len(self.crumbs) < 40:
                self.crumbs.append([float(mx + random.randint(-12, 12)), float(my + random.randint(-12, 12)), 18])
            elif self.tool == 2:
                self._paint_wall(mx, my, erase=False)
            elif self.tool == 4 and self.tick % 2 == 0 and len(self.ants) < 350:
                for _ in range(3):
                    if len(self.ants) < 350:
                        self.ants.append([float(mx), float(my), random.uniform(0, math.tau), False, 0.0])
        elif buttons[2] and self.tool == 2:
            self._paint_wall(mx, my, erase=True)

        # Evaporate pheromones smoothly
        if self.tick % 2 == 0:
            self.pher *= 0.988
            self.pher[self.pher < 0.02] = 0.0

        w, h = self.ctx.size
        nx, ny = self.nest
        gw, gh = self.gw, self.gh
        pher = self.pher
        walls = self.walls

        for a in self.ants:
            x, y, ang, carrying, panic = a
            if panic > 0.0:
                panic = max(0.0, panic - dt)
                ang += random.uniform(-0.45, 0.45)
                spd = 235.0
            elif carrying:
                # Head back to nest while laying strong food pheromone trail
                gx = max(0, min(gw - 1, int(x // CELL)))
                gy = max(0, min(gh - 1, int(y // CELL)))
                pher[gy, gx] = min(1.0, pher[gy, gx] + 0.32)

                target_ang = math.atan2(ny - y, nx - x)
                diff = (target_ang - ang + math.pi) % math.tau - math.pi
                ang += max(-4.8 * dt, min(4.8 * dt, diff)) + random.uniform(-0.14, 0.14)
                spd = 128.0

                if math.hypot(nx - x, ny - y) < 24:
                    carrying = False
                    ang += math.pi + random.uniform(-0.4, 0.4)
                    self.delivered += 1
                    if self.deliver_cd <= 0.0:
                        self._play_sfx("deliver")
                        self.deliver_cd = 0.15
            else:
                # Foraging: sense pheromone trails ahead (left, center, right)
                s_c = self._sense(x, y, ang)
                s_l = self._sense(x, y, ang - 0.55)
                s_r = self._sense(x, y, ang + 0.55)
                if s_c >= s_l and s_c >= s_r and s_c > 0.04:
                    pass
                elif s_l > s_r and s_l > 0.04:
                    ang -= 4.2 * dt
                elif s_r > s_l and s_r > 0.04:
                    ang += 4.2 * dt
                ang += random.uniform(-0.24, 0.24)
                spd = 135.0

                # Check crumb pickup
                for c in self.crumbs:
                    if abs(c[0] - x) < 18 and abs(c[1] - y) < 18:
                        c[2] -= 1
                        carrying = True
                        ang += math.pi
                        if c[2] <= 0:
                            self.crumbs.remove(c)
                        break

            nx_pos = x + math.cos(ang) * spd * dt
            ny_pos = y + math.sin(ang) * spd * dt

            # Screen & wall collision bounce
            hit = False
            if nx_pos < 6 or nx_pos > w - 6:
                ang = math.pi - ang
                nx_pos = max(6.0, min(w - 6.0, nx_pos))
                hit = True
            if ny_pos < 6 or ny_pos > h - 6:
                ang = -ang
                ny_pos = max(6.0, min(h - 6.0, ny_pos))
                hit = True

            gx = max(0, min(gw - 1, int(nx_pos // CELL)))
            gy = max(0, min(gh - 1, int(ny_pos // CELL)))
            if walls[gy, gx]:
                ang += random.choice([-1.4, 1.4])
                nx_pos, ny_pos = x, y
                hit = True

            if hit:
                ang += random.uniform(-0.25, 0.25)

            a[0], a[1], a[2], a[3], a[4] = nx_pos, ny_pos, ang, carrying, panic

        self.ripples = [[rx, ry, rad + 420 * dt, life - dt] for rx, ry, rad, life in self.ripples if life - dt > 0]

    def draw(self, screen, fps):
        screen.blit(self.ctx.original, (0, 0))

        # Pheromone trails & walls overlay (coarse 8px grid -> fast colorkey scale)
        overlay_needed = (self.show_pher and np.any(self.pher > 0.04)) or np.any(self.walls)
        if overlay_needed:
            rgb = np.zeros((self.gh, self.gw, 3), dtype=np.uint8)
            if self.show_pher:
                p_val = np.clip(self.pher * 255.0, 0, 255).astype(np.uint8)
                active = p_val > 12
                if np.any(active):
                    rgb[active, 0] = p_val[active] // 4
                    rgb[active, 1] = p_val[active]
                    rgb[active, 2] = np.minimum(255, p_val[active].astype(np.uint16) * 2).astype(np.uint8)
            if np.any(self.walls):
                rgb[self.walls] = (185, 192, 205)
            surf = pygame.image.frombuffer(rgb, (self.gw, self.gh), "RGB")
            scaled = pygame.transform.scale(surf, self.ctx.size)
            scaled.set_colorkey((0, 0, 0))
            screen.blit(scaled, (0, 0))

        # Colony nest mound
        nx, ny = self.nest
        pygame.draw.circle(screen, (72, 48, 28), (nx, ny), 28)
        pygame.draw.circle(screen, (112, 76, 44), (nx, ny), 22)
        pygame.draw.circle(screen, (20, 14, 10), (nx, ny), 10)

        # Crumb piles
        for cx, cy, amt in self.crumbs:
            rad = max(5, min(18, 4 + amt // 2))
            ix, iy = int(cx), int(cy)
            pygame.draw.circle(screen, (135, 92, 36), (ix, iy), rad + 2)
            pygame.draw.circle(screen, (238, 196, 102), (ix, iy), rad)
            pygame.draw.circle(screen, (255, 232, 165), (ix - 2, iy - 2), max(2, rad // 3))

        # Ants
        for x, y, ang, carrying, panic in self.ants:
            ca, sa = math.cos(ang), math.sin(ang)
            ix, iy = int(x), int(y)
            bx, by = int(x - ca * 5), int(y - sa * 5)
            hx, hy = int(x + ca * 4), int(y + sa * 4)
            col = (180, 45, 35) if panic > 0 else (28, 22, 20)
            pygame.draw.circle(screen, col, (bx, by), 3)
            pygame.draw.circle(screen, col, (ix, iy), 2)
            pygame.draw.circle(screen, col, (hx, hy), 2)
            if carrying:
                pygame.draw.circle(screen, (245, 208, 110), (int(x + ca * 7), int(y + sa * 7)), 3)

        # Swat shockwaves
        for rx, ry, rad, life in self.ripples:
            pygame.draw.circle(screen, (255, 225, 120), (int(rx), int(ry)), int(rad), 2)

        if self.show_hud:
            p_tag = "ON" if self.show_pher else "OFF"
            mute_tag = "MUTED" if self.ctx.muted else "SFX ON"
            extra = " (RClick:Erase)" if self.tool == 2 else ""
            hud_text = (
                f"[{self.tool}:{self.tool_names[self.tool]}{extra}]  1-4/Scroll:Tools  "
                f"Ants:{len(self.ants)}  Food:{self.delivered}  P:Trails({p_tag})  "
                f"R:Reset  M:{mute_tag}  H:Hide  TAB/ESC:Menu  [{int(fps)} FPS]"
            )
            label = self.ctx.font.render(hud_text, True, (240, 240, 240))
            bg = pygame.Surface((label.get_width() + 16, label.get_height() + 10), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 175))
            hx, hy = self.ctx.hud_origin
            screen.blit(bg, (hx, hy))
            screen.blit(label, (hx + 8, hy + 5))
