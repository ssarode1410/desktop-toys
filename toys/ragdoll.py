import math
import random
import numpy as np
import pygame
from core import BaseToy, SAMPLE_RATE, build_sound

SHIRT_COLORS = [
    (66, 165, 245),
    (239, 83, 80),
    (102, 187, 106),
    (255, 167, 38),
    (171, 71, 188),
    (38, 198, 218),
    (255, 202, 40),
]

RAGDOLL_SCALE = 1.6
LEDGE_CELL = 4


def sc(val):
    return max(1, int(round(val * RAGDOLL_SCALE)))


def create_ragdoll_sounds():
    sounds = {}
    if not pygame.mixer.get_init():
        return sounds

    # Soft impact thud
    n = int(SAMPLE_RATE * 0.14)
    s_thud = []
    for i in range(n):
        t = i / SAMPLE_RATE
        body = math.sin(math.tau * (115 * math.exp(-t * 18) + 38) * t) * math.exp(-t * 24) * 0.65
        slap = random.uniform(-1, 1) * math.exp(-t * 55) * 0.25
        s_thud.append(body + slap)
    sounds["thud"] = build_sound(s_thud)
    sounds["thud"].set_volume(0.5)

    # Cannon blast
    n = int(SAMPLE_RATE * 0.32)
    s_can, lp = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        boom = math.sin(math.tau * (105 * math.exp(-t * 10) + 30) * t) * math.exp(-t * 9) * 0.85
        lp = lp * 0.82 + random.uniform(-1, 1) * 0.18
        s_can.append(boom + lp * math.exp(-t * 14) * 1.1)
    sounds["cannon"] = build_sound(s_can)
    sounds["cannon"].set_volume(0.6)

    # Trampoline boing
    n = int(SAMPLE_RATE * 0.28)
    s_boing = []
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 160 + 260 * (1.0 - math.exp(-t * 10)) + 28 * math.sin(math.tau * 22 * t)
        s_boing.append(math.sin(math.tau * freq * t) * math.exp(-t * 8) * 0.55)
    sounds["boing"] = build_sound(s_boing)

    # Pin click
    n = int(SAMPLE_RATE * 0.05)
    s_pin = [math.sin(math.tau * 1100 * (i / SAMPLE_RATE)) * math.exp(-(i / SAMPLE_RATE) * 95) * 0.45 for i in range(n)]
    sounds["pin"] = build_sound(s_pin)

    # Black hole looping hum
    n = int(SAMPLE_RATE * 0.55)
    s_vortex = []
    for i in range(n):
        t = i / SAMPLE_RATE
        wob = 0.7 + 0.3 * math.sin(math.tau * 5.5 * t)
        tone = math.sin(math.tau * 74 * t) * 0.35 + math.sin(math.tau * 111 * t) * 0.2
        s_vortex.append(tone * wob)
    sounds["vortex"] = build_sound(s_vortex)
    sounds["vortex"].set_volume(0.45)

    return sounds


class Point:
    __slots__ = ("x", "y", "ox", "oy", "pinned", "radius")

    def __init__(self, x, y, radius=6):
        self.x = float(x)
        self.y = float(y)
        self.ox = float(x)
        self.oy = float(y)
        self.pinned = False
        self.radius = radius


class Stick:
    __slots__ = ("a", "b", "length", "width", "visible", "soft")

    def __init__(self, a, b, width=6, visible=True, soft=False):
        self.a = a
        self.b = b
        self.length = math.hypot(b.x - a.x, b.y - a.y)
        self.width = width
        self.visible = visible
        self.soft = soft


class Ragdoll:
    def __init__(self, x, y, color):
        self.color = color
        self.dizzy_timer = 0.0
        s = RAGDOLL_SCALE

        # 11 Verlet joints (scaled by 25%)
        head = Point(x, y - 58 * s, radius=sc(15))
        neck = Point(x, y - 38 * s, radius=sc(6))
        hip = Point(x, y, radius=sc(7))
        l_elbow = Point(x - 22 * s, y - 24 * s, radius=sc(5))
        l_hand = Point(x - 40 * s, y - 8 * s, radius=sc(5))
        r_elbow = Point(x + 22 * s, y - 24 * s, radius=sc(5))
        r_hand = Point(x + 40 * s, y - 8 * s, radius=sc(5))
        l_knee = Point(x - 14 * s, y + 32 * s, radius=sc(5))
        l_foot = Point(x - 18 * s, y + 66 * s, radius=sc(6))
        r_knee = Point(x + 14 * s, y + 32 * s, radius=sc(5))
        r_foot = Point(x + 18 * s, y + 66 * s, radius=sc(6))

        self.points = [head, neck, hip, l_elbow, l_hand, r_elbow, r_hand, l_knee, l_foot, r_knee, r_foot]
        self.head = head
        self.neck = neck
        self.hip = hip

        self.sticks = [
            # Visible skeleton
            Stick(head, neck, width=sc(7)),
            Stick(neck, hip, width=sc(10)),
            Stick(neck, l_elbow, width=sc(7)),
            Stick(l_elbow, l_hand, width=sc(6)),
            Stick(neck, r_elbow, width=sc(7)),
            Stick(r_elbow, r_hand, width=sc(6)),
            Stick(hip, l_knee, width=sc(8)),
            Stick(l_knee, l_foot, width=sc(7)),
            Stick(hip, r_knee, width=sc(8)),
            Stick(r_knee, r_foot, width=sc(7)),
            # Soft structural braces
            Stick(head, hip, visible=False, soft=True),
            Stick(l_elbow, r_elbow, visible=False, soft=True),
            Stick(l_knee, r_knee, visible=False, soft=True),
        ]

        for p in self.points:
            p.ox -= random.uniform(-1.5, 1.5)

    def get_aabb(self):
        xs = [p.x for p in self.points]
        ys = [p.y for p in self.points]
        pad = sc(18)
        return min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad

    def integrate(self, dt, gravity):
        self.dizzy_timer = max(0.0, self.dizzy_timer - dt)
        drag = 0.996 if gravity == 0 else 0.992
        g_step = gravity * dt * dt

        for p in self.points:
            if p.pinned:
                p.ox, p.oy = p.x, p.y
                continue
            vx = (p.x - p.ox) * drag
            vy = (p.y - p.oy) * drag
            spd = math.hypot(vx, vy)
            if spd > 42.0:
                scale = 42.0 / spd
                vx *= scale
                vy *= scale
            p.ox, p.oy = p.x, p.y
            p.x += vx
            p.y += vy + g_step

    def solve_sticks(self):
        for s in self.sticks:
            dx = s.b.x - s.a.x
            dy = s.b.y - s.a.y
            dist = math.hypot(dx, dy) or 0.0001
            if s.soft and dist >= s.length * 0.72:
                continue
            target = s.length * 0.72 if s.soft else s.length
            diff = (target - dist) / dist
            stiff = 0.25 if s.soft else 0.5
            mx, my = dx * diff * stiff, dy * diff * stiff
            if not s.a.pinned and not s.b.pinned:
                s.a.x -= mx
                s.a.y -= my
                s.b.x += mx
                s.b.y += my
            elif s.a.pinned and not s.b.pinned:
                s.b.x += mx * 2
                s.b.y += my * 2
            elif s.b.pinned and not s.a.pinned:
                s.a.x -= mx * 2
                s.a.y -= my * 2

    def solve_environment(self, bounds, trampolines, ledge_mask, on_impact, on_bounce):
        w, h = bounds
        if ledge_mask is not None:
            gh, gw = ledge_mask.shape
        else:
            gh = gw = 0

        for p in self.points:
            if p.pinned:
                continue
            r = p.radius
            vx = p.x - p.ox
            vy = p.y - p.oy
            hit_speed = 0.0

            if p.x < r:
                p.x = r
                p.ox = p.x + vx * 0.65
                hit_speed = abs(vx)
            elif p.x > w - r:
                p.x = w - r
                p.ox = p.x + vx * 0.65
                hit_speed = abs(vx)

            if p.y < r:
                p.y = r
                p.oy = p.y + vy * 0.65
                hit_speed = max(hit_speed, abs(vy))
            elif p.y > h - r:
                p.y = h - r
                p.oy = p.y + vy * 0.55
                p.ox = p.x - vx * 0.85
                hit_speed = max(hit_speed, abs(vy))

            # One-way desktop ledge collision (taskbar, window bars, panels)
            if ledge_mask is not None and vy >= 0.0:
                gx = int(p.x // LEDGE_CELL)
                if 0 <= gx < gw:
                    prev_gy = int((p.oy + r - 2) // LEDGE_CELL)
                    curr_gy = int((p.y + r) // LEDGE_CELL)
                    y_start = max(1, min(prev_gy, curr_gy))
                    y_end = min(gh - 1, max(prev_gy, curr_gy))
                    if y_end - y_start > 8:
                        y_start = y_end - 8
                    for gy in range(y_start, y_end + 1):
                        if ledge_mask[gy, gx]:
                            ledge_y = gy * LEDGE_CELL
                            p.y = ledge_y - r
                            if vy > 4.5:
                                p.oy = p.y + vy * 0.35
                            else:
                                p.oy = p.y
                            p.ox = p.x - vx * 0.82
                            hit_speed = max(hit_speed, vy)
                            break

            if hit_speed > 9.5:
                on_impact(p.x, p.y, hit_speed)
                if p is self.head and hit_speed > 13.0:
                    self.dizzy_timer = 0.9

            # Trampoline bounce pads
            for pad in trampolines:
                px, py, pw = pad[0], pad[1], pad[2]
                if px - pw * 0.5 <= p.x <= px + pw * 0.5 and py - 10 <= p.y + r <= py + 12 and vy > 0:
                    p.y = py - r - 1
                    p.oy = p.y + max(16.0, min(28.0, abs(vy) * 1.45 + 10.0))
                    pad[3] = 0.2
                    on_bounce(px, py)

    def draw(self, screen):
        shx, shy = sc(3), sc(4)

        # Soft drop shadow
        for s in self.sticks:
            if not s.visible:
                continue
            pygame.draw.line(
                screen, (18, 20, 26),
                (int(s.a.x) + shx, int(s.a.y) + shy),
                (int(s.b.x) + shx, int(s.b.y) + shy),
                s.width + 2,
            )

        # Limbs + torso
        for idx, s in enumerate(self.sticks):
            if not s.visible:
                continue
            col = self.color if idx == 1 else (42, 46, 56)
            p1, p2 = (int(s.a.x), int(s.a.y)), (int(s.b.x), int(s.b.y))
            pygame.draw.line(screen, (20, 22, 28), p1, p2, s.width + sc(3))
            pygame.draw.line(screen, col, p1, p2, s.width)
            pygame.draw.circle(screen, col, p1, s.width // 2)
            pygame.draw.circle(screen, col, p2, s.width // 2)

        # Head
        hx, hy = int(self.head.x), int(self.head.y)
        pygame.draw.circle(screen, (20, 22, 28), (hx + shx, hy + shy), sc(16))
        pygame.draw.circle(screen, (25, 28, 34), (hx, hy), sc(16))
        pygame.draw.circle(screen, (245, 245, 250), (hx, hy), sc(13))

        # Expressive eyes
        eye_lim = sc(3)
        vx = max(-eye_lim, min(eye_lim, int((self.head.x - self.head.ox) * 0.4)))
        vy = max(-eye_lim, min(eye_lim, int((self.head.y - self.head.oy) * 0.4)))
        if self.dizzy_timer > 0:
            ex_off, arm = sc(5), sc(3)
            for ex in (hx - ex_off, hx + ex_off):
                pygame.draw.line(screen, (220, 45, 45), (ex - arm, hy - sc(4)), (ex + arm, hy + sc(2)), sc(2))
                pygame.draw.line(screen, (220, 45, 45), (ex + arm, hy - sc(4)), (ex - arm, hy + sc(2)), sc(2))
        else:
            pygame.draw.circle(screen, (25, 28, 36), (hx - sc(4) + vx, hy - sc(2) + vy), sc(2))
            pygame.draw.circle(screen, (25, 28, 36), (hx + sc(4) + vx, hy - sc(2) + vy), sc(2))

        # Thumbtacks for pinned joints
        for p in self.points:
            if p.pinned:
                px, py = int(p.x), int(p.y)
                pygame.draw.circle(screen, (20, 20, 24), (px, py), sc(8))
                pygame.draw.circle(screen, (235, 55, 55), (px, py), sc(6))
                pygame.draw.circle(screen, (255, 190, 190), (px - sc(2), py - sc(2)), sc(2))


class DesktopRagdoll(BaseToy):
    name = "Desktop Ragdoll"
    subtitle = "Verlet stickmen with desktop ledges, collisions, cannons & black holes"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.sounds = create_ragdoll_sounds()
        self.ledge_mask = self._build_ledge_mask(ctx.original)
        self._ledge_surf = None

        self.ragdolls = []
        self.cannonballs = []  # [x, y, vx, vy, r, life]
        self.trampolines = []  # [x, y, width, anim_timer]
        self.particles = []    # [x, y, vx, vy, life, color, r]

        self.tool = 1
        self.zero_g = False
        self.use_ledges = True
        self.show_ledges = False
        self.show_hud = True
        self.grabbed = None
        self.vortex_playing = False
        self.thud_cooldown = 0.0
        self.boing_cooldown = 0.0
        self.tick = 0

        self.tool_names = {
            1: "Grab & Pin",
            2: "Cannon",
            3: "Black Hole",
            4: "Trampoline",
            5: "Spawn Ragdoll",
        }

        self._reset()

    def _build_ledge_mask(self, surface):
        """Detect horizontal edges (taskbar, window bars) while ignoring tiny text speckles."""
        w, h = surface.get_size()
        gw, gh = max(4, w // LEDGE_CELL), max(4, h // LEDGE_CELL)
        small = pygame.transform.smoothscale(surface, (gw, gh))
        arr = pygame.surfarray.array3d(small).transpose(1, 0, 2).astype(np.float32)
        gray = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114

        # Strong vertical contrast = horizontal border
        gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
        raw = gy > 34.0

        # Keep only horizontal runs at least 4 cells (~16px) wide so small text doesn't snag limbs
        clean = np.zeros_like(raw)
        if gw >= 4:
            run4 = raw[:, :-3] & raw[:, 1:-2] & raw[:, 2:-1] & raw[:, 3:]
            clean[:, :-3] |= run4
            clean[:, 1:-2] |= run4
            clean[:, 2:-1] |= run4
            clean[:, 3:] |= run4
        clean[:6, :] = False  # Ignore very top edge of monitor
        return clean

    def _get_ledge_surf(self):
        if self._ledge_surf is None:
            gh, gw = self.ledge_mask.shape
            rgb = np.zeros((gh, gw, 3), dtype=np.uint8)
            rgb[self.ledge_mask] = (120, 220, 255)
            small = pygame.image.frombuffer(rgb, (gw, gh), "RGB")
            surf = pygame.transform.scale(small, self.ctx.size)
            surf.set_colorkey((0, 0, 0))
            surf.set_alpha(150)
            self._ledge_surf = surf
        return self._ledge_surf

    def _reset(self):
        self.ragdolls.clear()
        self.cannonballs.clear()
        self.trampolines.clear()
        self.particles.clear()
        self.grabbed = None
        cx, cy = self.ctx.primary_rect.center
        self.ragdolls.append(Ragdoll(cx, cy - 80, SHIRT_COLORS[0]))

    def on_enter(self):
        pygame.mouse.set_visible(True)

    def on_exit(self):
        self._stop_vortex()
        self.grabbed = None
        pygame.mouse.set_visible(True)

    def _play_sfx(self, name):
        if not self.ctx.muted and name in self.sounds:
            self.sounds[name].play()

    def _stop_vortex(self):
        if self.vortex_playing and "vortex" in self.sounds:
            self.sounds["vortex"].stop()
        self.vortex_playing = False

    def _on_impact(self, x, y, speed):
        if self.thud_cooldown <= 0.0:
            self._play_sfx("thud")
            self.thud_cooldown = 0.08
        for _ in range(min(8, int(speed * 0.4))):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(50, 180)
            self.particles.append([x, y, math.cos(ang) * spd, math.sin(ang) * spd - 40, 0.28, (235, 240, 255), 2])

    def _on_bounce(self, x, y):
        if self.boing_cooldown <= 0.0:
            self._play_sfx("boing")
            self.boing_cooldown = 0.1
        for _ in range(6):
            self.particles.append([
                x + random.uniform(-30, 30), y, random.uniform(-60, 60), random.uniform(-160, -60),
                0.3, (80, 235, 190), 3,
            ])

    def _find_nearest_point(self, mx, my, max_dist=42):
        best_p, best_d = None, max_dist
        for r in self.ragdolls:
            for p in r.points:
                d = math.hypot(p.x - mx, p.y - my)
                if d < best_d:
                    best_d = d
                    best_p = p
        return best_p

    def _solve_ragdoll_collisions(self):
        n = len(self.ragdolls)
        if n < 2:
            return
        aabbs = [r.get_aabb() for r in self.ragdolls]
        pad = sc(4)

        for i in range(n):
            ax0, ax1, ay0, ay1 = aabbs[i]
            ri = self.ragdolls[i]
            for j in range(i + 1, n):
                bx0, bx1, by0, by1 = aabbs[j]
                if ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0:
                    continue
                rj = self.ragdolls[j]
                for p1 in ri.points:
                    for p2 in rj.points:
                        dx = p2.x - p1.x
                        dy = p2.y - p1.y
                        min_d = p1.radius + p2.radius + pad
                        dist_sq = dx * dx + dy * dy
                        if 0.0001 < dist_sq < min_d * min_d:
                            dist = math.sqrt(dist_sq)
                            overlap = (min_d - dist) * 0.5
                            nx, ny = dx / dist, dy / dist
                            if not p1.pinned and not p2.pinned:
                                p1.x -= nx * overlap
                                p1.y -= ny * overlap
                                p2.x += nx * overlap
                                p2.y += ny * overlap
                            elif p1.pinned and not p2.pinned:
                                p2.x += nx * overlap * 2.0
                                p2.y += ny * overlap * 2.0
                            elif p2.pinned and not p1.pinned:
                                p1.x -= nx * overlap * 2.0
                                p1.y -= ny * overlap * 2.0

                            rel_v = math.hypot((p1.x - p1.ox) - (p2.x - p2.ox), (p1.y - p1.oy) - (p2.y - p2.oy))
                            if rel_v > 10.5:
                                self._on_impact((p1.x + p2.x) * 0.5, (p1.y + p2.y) * 0.5, rel_v)
                                if p1 is ri.head:
                                    ri.dizzy_timer = 0.7
                                if p2 is rj.head:
                                    rj.dizzy_timer = 0.7

    def handle_event(self, event):
        mx, my = pygame.mouse.get_pos()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self._reset()
            elif event.key == pygame.K_g:
                self.zero_g = not self.zero_g
            elif event.key == pygame.K_e:
                self.use_ledges = not self.use_ledges
            elif event.key == pygame.K_c:
                self.show_ledges = not self.show_ledges
            elif event.key == pygame.K_p:
                for r in self.ragdolls:
                    for p in r.points:
                        p.pinned = False
                self._play_sfx("pin")
            elif event.key == pygame.K_h:
                self.show_hud = not self.show_hud
            elif event.key == pygame.K_m:
                self.ctx.muted = not self.ctx.muted
                if self.ctx.muted:
                    self._stop_vortex()
            elif pygame.K_1 <= event.key <= pygame.K_5:
                self.tool = event.key - pygame.K_0
                self.grabbed = None
                self._stop_vortex()
        elif event.type == pygame.MOUSEWHEEL:
            self.tool = ((self.tool - 1 - event.y) % 5) + 1
            self.grabbed = None
            self._stop_vortex()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                if self.tool == 1:
                    self.grabbed = self._find_nearest_point(mx, my, max_dist=sc(42))
                elif self.tool == 2:
                    sx = self.ctx.primary_rect.centerx
                    sy = self.ctx.primary_rect.bottom - 20
                    ang = math.atan2(my - sy, mx - sx)
                    spd = 1350.0
                    self.cannonballs.append([sx, sy, math.cos(ang) * spd, math.sin(ang) * spd, 15, 4.0])
                    self._play_sfx("cannon")
                    for _ in range(12):
                        a = ang + random.uniform(-0.4, 0.4)
                        sp = random.uniform(120, 420)
                        self.particles.append([sx, sy, math.cos(a) * sp, math.sin(a) * sp, 0.35, (255, 190, 70), 4])
                elif self.tool == 4:
                    if len(self.trampolines) < 12:
                        self.trampolines.append([mx, my, 120, 0.0])
                        self._play_sfx("pin")
                elif self.tool == 5:
                    if len(self.ragdolls) < 10:
                        col = SHIRT_COLORS[len(self.ragdolls) % len(SHIRT_COLORS)]
                        self.ragdolls.append(Ragdoll(mx, my, col))
                        self._play_sfx("pin")
            elif event.button == 3:
                if self.tool == 1:
                    pt = self._find_nearest_point(mx, my, max_dist=sc(42))
                    if pt is not None:
                        pt.pinned = not pt.pinned
                        self._play_sfx("pin")
                elif self.tool == 4 and self.trampolines:
                    self.trampolines.sort(key=lambda t: math.hypot(t[0] - mx, t[1] - my))
                    if math.hypot(self.trampolines[0][0] - mx, self.trampolines[0][1] - my) < 90:
                        self.trampolines.pop(0)
                elif self.tool == 5 and len(self.ragdolls) > 1:
                    self.ragdolls.sort(key=lambda r: math.hypot(r.hip.x - mx, r.hip.y - my))
                    self.ragdolls.pop(0)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.grabbed = None
            self._stop_vortex()

    def update(self, dt):
        self.tick += 1
        self.thud_cooldown = max(0.0, self.thud_cooldown - dt)
        self.boing_cooldown = max(0.0, self.boing_cooldown - dt)
        mx, my = pygame.mouse.get_pos()
        mouse_down = pygame.mouse.get_pressed()[0]

        if self.grabbed is not None and mouse_down:
            self.grabbed.ox = self.grabbed.x + (self.grabbed.ox - self.grabbed.x) * 0.25
            self.grabbed.oy = self.grabbed.y + (self.grabbed.oy - self.grabbed.y) * 0.25
            self.grabbed.x += (mx - self.grabbed.x) * 0.55
            self.grabbed.y += (my - self.grabbed.y) * 0.55

        if self.tool == 3 and mouse_down:
            if not self.vortex_playing and not self.ctx.muted and "vortex" in self.sounds:
                self.sounds["vortex"].play(-1)
                self.vortex_playing = True
            for r in self.ragdolls:
                for p in r.points:
                    if p.pinned:
                        continue
                    dx, dy = mx - p.x, my - p.y
                    dist = math.hypot(dx, dy) + 18.0
                    pull = min(3.2, 620.0 / dist)
                    p.x += (dx / dist) * pull + (-dy / dist) * (pull * 0.45)
                    p.y += (dy / dist) * pull + (dx / dist) * (pull * 0.45)
            if self.tick % 2 == 0:
                ang = random.uniform(0, math.tau)
                rad = random.uniform(35, 95)
                self.particles.append([
                    mx + math.cos(ang) * rad, my + math.sin(ang) * rad,
                    -math.cos(ang) * 140 - math.sin(ang) * 90,
                    -math.sin(ang) * 140 + math.cos(ang) * 90,
                    0.3, random.choice([(170, 90, 255), (80, 220, 255)]), 2,
                ])
        else:
            self._stop_vortex()

        w, h = self.ctx.size
        alive_balls = []
        for b in self.cannonballs:
            b[5] -= dt
            if b[5] <= 0:
                continue
            b[3] += (0.0 if self.zero_g else 980.0) * dt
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
                b[2] *= 0.9

            for r in self.ragdolls:
                for p in r.points:
                    dx, dy = p.x - b[0], p.y - b[1]
                    dist = math.hypot(dx, dy)
                    min_d = rad + p.radius + 6
                    if 0.001 < dist < min_d:
                        nx, ny = dx / dist, dy / dist
                        if not p.pinned:
                            p.x += nx * (min_d - dist)
                            p.y += ny * (min_d - dist)
                            p.ox -= b[2] * dt * 0.65
                            p.oy -= b[3] * dt * 0.65
                        r.dizzy_timer = 1.0
                        self._on_impact(p.x, p.y, 16.0)
            alive_balls.append(b)
        self.cannonballs = alive_balls

        for pad in self.trampolines:
            pad[3] = max(0.0, pad[3] - dt)

        # Integrate all ragdolls, then iteratively solve sticks, ragdoll collisions & ledges
        gravity = 0.0 if self.zero_g else 1450.0
        for r in self.ragdolls:
            r.integrate(dt, gravity)

        ledges = self.ledge_mask if self.use_ledges else None
        for step in range(6):
            for r in self.ragdolls:
                r.solve_sticks()
            if step in (2, 5):
                self._solve_ragdoll_collisions()
            for r in self.ragdolls:
                r.solve_environment(self.ctx.size, self.trampolines, ledges, self._on_impact, self._on_bounce)

        alive_p = []
        for p in self.particles:
            p[4] -= dt
            if p[4] > 0:
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                alive_p.append(p)
        self.particles = alive_p[-240:]

    def draw(self, screen, fps):
        screen.blit(self.ctx.original, (0, 0))

        if self.show_ledges and self.use_ledges:
            screen.blit(self._get_ledge_surf(), (0, 0))

        for px, py, pw, anim in self.trampolines:
            dip = int(math.sin((anim / 0.2) * math.pi) * 8) if anim > 0 else 0
            half = pw // 2
            pygame.draw.line(screen, (20, 22, 28), (px - half, py + 4), (px + half, py + 4), 10)
            pygame.draw.line(screen, (45, 220, 175), (px - half, py + dip), (px + half, py + dip), 7)
            pygame.draw.circle(screen, (230, 240, 250), (px - half, py), 6)
            pygame.draw.circle(screen, (230, 240, 250), (px + half, py), 6)

        mx, my = pygame.mouse.get_pos()
        if self.tool == 3 and pygame.mouse.get_pressed()[0]:
            for ring in range(3):
                rad = 22 + ring * 18 + int(math.sin(self.tick * 0.2 + ring) * 5)
                col = (145, 75, 255) if ring % 2 == 0 else (70, 210, 255)
                pygame.draw.circle(screen, col, (mx, my), rad, 2)
            pygame.draw.circle(screen, (14, 10, 24), (mx, my), 18)

        for r in self.ragdolls:
            r.draw(screen)

        for bx, by, vx, vy, rad, life in self.cannonballs:
            pygame.draw.circle(screen, (16, 18, 22), (int(bx) + 2, int(by) + 3), rad)
            pygame.draw.circle(screen, (44, 48, 56), (int(bx), int(by)), rad)
            pygame.draw.circle(screen, (130, 138, 152), (int(bx) - 4, int(by) - 4), 4)

        for px, py, vx, vy, life, col, rad in self.particles:
            pygame.draw.circle(screen, col, (int(px), int(py)), rad)

        if self.show_hud:
            g_tag = "ZERO-G" if self.zero_g else "NORMAL"
            e_tag = "ON" if self.use_ledges else "OFF"
            mute_tag = "MUTED" if self.ctx.muted else "SFX ON"
            extra = " (RClick:Pin)" if self.tool == 1 else ""
            hud_text = (
                f"[{self.tool}:{self.tool_names[self.tool]}{extra}]  1-5/Scroll:Tools  "
                f"E:Ledges({e_tag})  C:ShowLedges  G:Gravity({g_tag})  P:Unpin  "
                f"R:Reset  M:{mute_tag}  H:Hide  TAB/ESC:Menu  [{int(fps)} FPS]"
            )
            self.ctx.draw_hud(screen, hud_text)
