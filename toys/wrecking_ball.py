import math
import random
import pygame
from core import BaseToy, SAMPLE_RATE, build_sound

CHUNK = 36


def create_wrecking_sounds():
    sounds = {}
    if not pygame.mixer.get_init():
        return sounds

    # Heavy crunch / chunk break
    n = int(SAMPLE_RATE * 0.16)
    s_crunch = []
    for i in range(n):
        t = i / SAMPLE_RATE
        thud = math.sin(math.tau * (98 * math.exp(-t * 16) + 36) * t) * math.exp(-t * 18) * 0.7
        grit = random.uniform(-1, 1) * math.exp(-t * 28) * 0.55
        s_crunch.append(thud + grit)
    sounds["crunch"] = build_sound(s_crunch)
    sounds["crunch"].set_volume(0.55)

    # Cannon shot
    n = int(SAMPLE_RATE * 0.28)
    s_can, lp = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        boom = math.sin(math.tau * (100 * math.exp(-t * 10) + 28) * t) * math.exp(-t * 9) * 0.85
        lp = lp * 0.82 + random.uniform(-1, 1) * 0.18
        s_can.append(boom + lp * math.exp(-t * 14) * 1.1)
    sounds["cannon"] = build_sound(s_can)
    sounds["cannon"].set_volume(0.58)

    # Demolition blast
    n = int(SAMPLE_RATE * 0.55)
    s_blast, lp = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        sub = math.sin(math.tau * (72 * math.exp(-t * 6) + 24) * t) * math.exp(-t * 5) * 0.9
        lp = lp * 0.8 + random.uniform(-1, 1) * 0.2
        s_blast.append(sub + lp * math.exp(-t * 4.5) * 1.35)
    sounds["blast"] = build_sound(s_blast)
    sounds["blast"].set_volume(0.65)

    return sounds


class DesktopWreckingBall(BaseToy):
    name = "Desktop Wrecking Ball"
    subtitle = "Swinging steel chain, destructible desktop chunks, cannons, fans & blasts"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.sounds = create_wrecking_sounds()
        self.canvas = ctx.original.copy()
        w, h = ctx.size
        self.cols = w // CHUNK
        self.rows = h // CHUNK
        self.broken = set()

        self.tool = 1
        self.show_hud = True
        self.tick = 0
        self.shake_timer = 0.0
        self.crunch_cd = 0.0

        self.chunks = []   # [x, y, vx, vy, angle, vang, surf, life]
        self.balls = []    # [x, y, vx, vy, r, life]
        self.fans = []     # [x, y, dx, dy]
        self.particles = []
        self.fan_drag_start = None

        # 10-link Verlet chain + heavy ball at the end
        self.chain = []    # [[x, y, ox, oy], ...]
        self.link_len = 24.0
        self.ball_r = 26

        self.tool_names = {
            1: "Wrecking Ball",
            2: "Cannon",
            3: "Place Fan (Drag)",
            4: "Demolition Blast",
        }

        self._reset()

    def _reset(self):
        self.canvas = self.ctx.original.copy()
        self.broken.clear()
        self.chunks.clear()
        self.balls.clear()
        self.fans.clear()
        self.particles.clear()
        self.fan_drag_start = None

        cx = float(self.ctx.primary_rect.centerx)
        cy = float(self.ctx.primary_rect.y + 80)
        self.chain = [[cx, cy + i * self.link_len, cx, cy + i * self.link_len] for i in range(11)]

    def on_enter(self):
        pygame.mouse.set_visible(True)

    def on_exit(self):
        self.fan_drag_start = None
        pygame.mouse.set_visible(True)

    def _play_sfx(self, name):
        if not self.ctx.muted and name in self.sounds:
            self.sounds[name].play()

    def _break_at(self, x, y, radius, imp_vx, imp_vy):
        w, h = self.ctx.size
        c0 = max(0, int((x - radius) // CHUNK))
        c1 = min(self.cols - 1, int((x + radius) // CHUNK))
        r0 = max(0, int((y - radius) // CHUNK))
        r1 = min(self.rows - 1, int((y + radius) // CHUNK))

        broke_any = False
        for gy in range(r0, r1 + 1):
            for gx in range(c0, c1 + 1):
                if (gx, gy) in self.broken:
                    continue
                cx = gx * CHUNK + CHUNK * 0.5
                cy = gy * CHUNK + CHUNK * 0.5
                if math.hypot(cx - x, cy - y) > radius + CHUNK * 0.45:
                    continue

                self.broken.add((gx, gy))
                broke_any = True
                rect = pygame.Rect(gx * CHUNK, gy * CHUNK, CHUNK, CHUNK)
                if rect.right > w or rect.bottom > h:
                    continue
                tile = self.canvas.subsurface(rect).copy()

                # Exposed dark backing behind broken desktop tile
                pygame.draw.rect(self.canvas, (18, 20, 26), rect)
                pygame.draw.rect(self.canvas, (30, 34, 44), rect, 1)

                if len(self.chunks) >= 85:
                    self.chunks.pop(0)
                ang_out = math.atan2(cy - y, cx - x)
                kick = random.uniform(120, 280)
                self.chunks.append([
                    cx, cy,
                    imp_vx * 0.45 + math.cos(ang_out) * kick,
                    imp_vy * 0.45 + math.sin(ang_out) * kick - 90.0,
                    0.0, random.uniform(-340, 340), tile, 4.5,
                ])
                for _ in range(3):
                    a = random.uniform(0, math.tau)
                    sp = random.uniform(80, 260)
                    self.particles.append([cx, cy, math.cos(a) * sp, math.sin(a) * sp - 50, 0.35, (195, 205, 220), 2])

        if broke_any and self.crunch_cd <= 0.0:
            self._play_sfx("crunch")
            self.crunch_cd = 0.07
            self.shake_timer = max(self.shake_timer, 0.08)

    def handle_event(self, event):
        mx, my = pygame.mouse.get_pos()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self._reset()
            elif event.key == pygame.K_h:
                self.show_hud = not self.show_hud
            elif event.key == pygame.K_m:
                self.ctx.muted = not self.ctx.muted
            elif pygame.K_1 <= event.key <= pygame.K_4:
                self.tool = event.key - pygame.K_0
                self.fan_drag_start = None
        elif event.type == pygame.MOUSEWHEEL:
            self.tool = ((self.tool - 1 - event.y) % 4) + 1
            self.fan_drag_start = None
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                if self.tool == 2:
                    sx = float(self.ctx.primary_rect.centerx)
                    sy = float(self.ctx.primary_rect.bottom - 20)
                    ang = math.atan2(my - sy, mx - sx)
                    spd = 1320.0
                    self.balls.append([sx, sy, math.cos(ang) * spd, math.sin(ang) * spd, 18, 3.8])
                    self._play_sfx("cannon")
                    self.shake_timer = max(self.shake_timer, 0.1)
                elif self.tool == 3:
                    self.fan_drag_start = (mx, my)
                elif self.tool == 4:
                    self._break_at(mx, my, 92, 0.0, -240.0)
                    self._play_sfx("blast")
                    self.shake_timer = 0.24
                    for _ in range(28):
                        a = random.uniform(0, math.tau)
                        sp = random.uniform(120, 440)
                        col = random.choice([(255, 230, 110), (255, 130, 30), (105, 100, 96)])
                        self.particles.append([mx, my, math.cos(a) * sp, math.sin(a) * sp - 60, 0.45, col, random.randint(3, 7)])
            elif event.button == 3 and self.tool == 3 and self.fans:
                self.fans.sort(key=lambda f: math.hypot(f[0] - mx, f[1] - my))
                if math.hypot(self.fans[0][0] - mx, self.fans[0][1] - my) < 90:
                    self.fans.pop(0)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.tool == 3 and self.fan_drag_start is not None:
                fx, fy = self.fan_drag_start
                dx, dy = mx - fx, my - fy
                dist = math.hypot(dx, dy)
                if dist < 10:
                    dx, dy = 1.0, 0.0
                else:
                    dx, dy = dx / dist, dy / dist
                if len(self.fans) < 8:
                    self.fans.append([float(fx), float(fy), dx, dy])
                self.fan_drag_start = None

    def _fan_force(self, x, y):
        fx_tot, fy_tot = 0.0, 0.0
        for fx, fy, dx, dy in self.fans:
            rx, ry = x - fx, y - fy
            along = rx * dx + ry * dy
            if 0.0 < along < 460.0:
                perp = abs(rx * (-dy) + ry * dx)
                if perp < 75.0:
                    strength = (1.0 - along / 460.0) * (1.0 - perp / 75.0) * 1950.0
                    fx_tot += dx * strength
                    fy_tot += dy * strength
        return fx_tot, fy_tot

    def update(self, dt):
        self.tick += 1
        self.shake_timer = max(0.0, self.shake_timer - dt)
        self.crunch_cd = max(0.0, self.crunch_cd - dt)
        mx, my = pygame.mouse.get_pos()
        w, h = self.ctx.size
        mouse_down = pygame.mouse.get_pressed()[0]

        # 1. Update wrecking ball chain (Verlet)
        anchor = self.chain[0]
        if self.tool == 1 and mouse_down:
            anchor[0] += (mx - anchor[0]) * 0.45
            anchor[1] += (my - anchor[1]) * 0.45
            anchor[2], anchor[3] = anchor[0], anchor[1]

        g_step = 1650.0 * dt * dt
        for i in range(1, len(self.chain)):
            n = self.chain[i]
            vx = (n[0] - n[2]) * 0.994
            vy = (n[1] - n[3]) * 0.994
            wind_x, wind_y = self._fan_force(n[0], n[1])
            n[2], n[3] = n[0], n[1]
            n[0] += vx + wind_x * dt * dt * 0.4
            n[1] += vy + g_step + wind_y * dt * dt * 0.4

        for _ in range(7):
            for i in range(len(self.chain) - 1):
                a, b = self.chain[i], self.chain[i + 1]
                dx, dy = b[0] - a[0], b[1] - a[1]
                dist = math.hypot(dx, dy) or 0.0001
                diff = (self.link_len - dist) / dist
                if i == 0:
                    b[0] += dx * diff
                    b[1] += dy * diff
                else:
                    mx_c, my_c = dx * diff * 0.5, dy * diff * 0.5
                    a[0] -= mx_c
                    a[1] -= my_c
                    b[0] += mx_c
                    b[1] += my_c

            # Keep ball inside screen bounds
            ball = self.chain[-1]
            r = self.ball_r
            ball[0] = max(r, min(w - r, ball[0]))
            ball[1] = max(r, min(h - r, ball[1]))

        # Wrecking ball smashes desktop chunks when swinging fast
        ball = self.chain[-1]
        bvx = (ball[0] - ball[2]) / max(dt, 0.008)
        bvy = (ball[1] - ball[3]) / max(dt, 0.008)
        if math.hypot(bvx, bvy) > 320.0:
            self._break_at(ball[0], ball[1], self.ball_r + 10, bvx, bvy)

        # 2. Update cannonballs
        alive_balls = []
        for b in self.balls:
            b[5] -= dt
            if b[5] <= 0:
                continue
            wx, wy = self._fan_force(b[0], b[1])
            b[2] += wx * dt
            b[3] += (1050.0 + wy) * dt
            b[0] += b[2] * dt
            b[1] += b[3] * dt
            rad = b[4]
            if b[0] < rad:
                b[0], b[2] = rad, -b[2] * 0.72
            elif b[0] > w - rad:
                b[0], b[2] = w - rad, -b[2] * 0.72
            if b[1] < rad:
                b[1], b[3] = rad, -b[3] * 0.72
            elif b[1] > h - rad:
                b[1], b[3] = h - rad, -b[3] * 0.65
                b[2] *= 0.88
            if math.hypot(b[2], b[3]) > 240.0:
                self._break_at(b[0], b[1], rad + 8, b[2], b[3])
            alive_balls.append(b)
        self.balls = alive_balls

        # 3. Update flying desktop chunks
        alive_chunks = []
        for c in self.chunks:
            c[7] -= dt
            if c[7] <= 0:
                continue
            wx, wy = self._fan_force(c[0], c[1])
            c[2] += wx * dt
            c[3] += (1200.0 + wy) * dt
            c[0] += c[2] * dt
            c[1] += c[3] * dt
            c[4] += c[5] * dt
            if c[0] < 18:
                c[0], c[2] = 18, -c[2] * 0.55
            elif c[0] > w - 18:
                c[0], c[2] = w - 18, -c[2] * 0.55
            if c[1] > h - 18:
                c[1] = h - 18
                c[3] = -c[3] * 0.45
                c[2] *= 0.82
                c[5] *= 0.75
            alive_chunks.append(c)
        self.chunks = alive_chunks

        # Fan wind streak particles
        if self.fans and self.tick % 3 == 0:
            for fx, fy, dx, dy in self.fans:
                off = random.uniform(-24, 24)
                px, py = fx - dy * off + dx * 18, fy + dx * off + dy * 18
                self.particles.append([px, py, dx * 520, dy * 520, 0.32, (165, 230, 255), 2])

        alive_p = []
        for p in self.particles:
            p[4] -= dt
            if p[4] > 0:
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                alive_p.append(p)
        self.particles = alive_p[-240:]

    def draw(self, screen, fps):
        ox = random.randint(-6, 6) if self.shake_timer > 0 else 0
        oy = random.randint(-6, 6) if self.shake_timer > 0 else 0
        screen.fill((0, 0, 0))
        screen.blit(self.canvas, (ox, oy))

        # Fans
        for fx, fy, dx, dy in self.fans:
            ix, iy = int(fx + ox), int(fy + oy)
            pygame.draw.circle(screen, (28, 34, 46), (ix, iy), 22)
            pygame.draw.circle(screen, (95, 195, 255), (ix, iy), 22, 3)
            # Spinning blades
            base = self.tick * 0.35
            for k in range(3):
                a = base + k * (math.tau / 3.0)
                pygame.draw.line(screen, (210, 235, 255), (ix, iy), (ix + int(math.cos(a) * 15), iy + int(math.sin(a) * 15)), 4)
            # Direction nozzle arrow
            pygame.draw.line(screen, (255, 210, 80), (ix, iy), (ix + int(dx * 34), iy + int(dy * 34)), 3)

        # Fan aim preview while dragging
        if self.fan_drag_start is not None:
            fx, fy = self.fan_drag_start
            mx, my = pygame.mouse.get_pos()
            pygame.draw.circle(screen, (95, 195, 255), (fx, fy), 22, 2)
            pygame.draw.line(screen, (255, 220, 90), (fx, fy), (mx, my), 3)

        # Flying desktop chunks
        for x, y, vx, vy, ang, vang, surf, life in self.chunks:
            rot = pygame.transform.rotate(surf, ang)
            screen.blit(rot, rot.get_rect(center=(int(x + ox), int(y + oy))).topleft)

        # Cannonballs
        for bx, by, vx, vy, rad, life in self.balls:
            pygame.draw.circle(screen, (20, 22, 26), (int(bx + ox) + 2, int(by + oy) + 3), rad)
            pygame.draw.circle(screen, (48, 52, 62), (int(bx + ox), int(by + oy)), rad)
            pygame.draw.circle(screen, (140, 148, 165), (int(bx + ox) - 5, int(by + oy) - 5), 5)

        # Wrecking ball chain + spiked iron ball
        for i in range(len(self.chain) - 1):
            p1 = (int(self.chain[i][0] + ox), int(self.chain[i][1] + oy))
            p2 = (int(self.chain[i + 1][0] + ox), int(self.chain[i + 1][1] + oy))
            pygame.draw.line(screen, (22, 24, 28), p1, p2, 8)
            pygame.draw.line(screen, (145, 152, 165), p1, p2, 4)

        ax, ay = int(self.chain[0][0] + ox), int(self.chain[0][1] + oy)
        pygame.draw.circle(screen, (235, 175, 45), (ax, ay), 9)
        pygame.draw.circle(screen, (30, 32, 38), (ax, ay), 9, 2)

        bx, by = int(self.chain[-1][0] + ox), int(self.chain[-1][1] + oy)
        pygame.draw.circle(screen, (16, 18, 22), (bx + 4, by + 5), self.ball_r)
        pygame.draw.circle(screen, (46, 50, 58), (bx, by), self.ball_r)
        pygame.draw.circle(screen, (20, 22, 26), (bx, by), self.ball_r, 3)
        pygame.draw.circle(screen, (135, 142, 158), (bx - 8, by - 8), 7)

        # Particles
        for px, py, vx, vy, life, col, rad in self.particles:
            pygame.draw.circle(screen, col, (int(px + ox), int(py + oy)), rad)

        if self.show_hud:
            mute_tag = "MUTED" if self.ctx.muted else "SFX ON"
            extra = " (RClick:Remove)" if self.tool == 3 else ""
            hud_text = (
                f"[{self.tool}:{self.tool_names[self.tool]}{extra}]  1-4/Scroll:Tools  "
                f"Broken:{len(self.broken)}  R:Reset  M:{mute_tag}  H:Hide  TAB/ESC:Menu  [{int(fps)} FPS]"
            )
            label = self.ctx.font.render(hud_text, True, (240, 240, 240))
            bg = pygame.Surface((label.get_width() + 16, label.get_height() + 10), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 175))
            hx, hy = self.ctx.hud_origin
            screen.blit(bg, (hx, hy))
            screen.blit(label, (hx + 8, hy + 5))
