import math
import random
import pygame
from core import BaseToy, SAMPLE_RATE, build_sound

ICON_SCALE = 1.25
PAINT_COLORS = [
    (255, 45, 85),
    (50, 215, 75),
    (10, 132, 255),
    (255, 214, 10),
    (191, 90, 242),
    (255, 159, 10),
    (100, 210, 255),
]


def sc(val):
    return max(1, int(round(val * ICON_SCALE)))


def create_sound_bank():
    sounds = {}
    if not pygame.mixer.get_init():
        return sounds

    n = int(SAMPLE_RATE * 0.28)
    s_hammer = []
    for i in range(n):
        t = i / SAMPLE_RATE
        thud = math.sin(math.tau * (110 * math.exp(-t * 14)) * t) * math.exp(-t * 16) * 0.75
        crack = random.uniform(-1, 1) * math.exp(-t * 28) * 0.55 if t < 0.16 else 0.0
        s_hammer.append(thud + crack)
    sounds["hammer"] = build_sound(s_hammer)

    n = int(SAMPLE_RATE * 0.09)
    s_gun = []
    for i in range(n):
        t = i / SAMPLE_RATE
        pop = math.sin(math.tau * (180 * math.exp(-t * 35)) * t) * math.exp(-t * 30) * 0.5
        noise = random.uniform(-1, 1) * math.exp(-t * 42) * 0.85
        s_gun.append(pop + noise)
    sounds["gun"] = build_sound(s_gun)

    n = int(SAMPLE_RATE * 0.6)
    s_fire, lp = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        lp = lp * 0.88 + random.uniform(-1, 1) * 0.12
        wobble = 0.75 + 0.25 * math.sin(math.tau * 7.0 * t)
        s_fire.append(lp * 2.2 * wobble)
    sounds["fire"] = build_sound(s_fire)
    sounds["fire"].set_volume(0.55)

    n = int(SAMPLE_RATE * 0.45)
    s_saw, phase = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 68.0 + 14.0 * math.sin(math.tau * 11.0 * t)
        phase = (phase + freq / SAMPLE_RATE) % 1.0
        s_saw.append((2.0 * phase - 1.0) * 0.35 + random.uniform(-0.22, 0.22))
    sounds["chainsaw"] = build_sound(s_saw)
    sounds["chainsaw"].set_volume(0.5)

    n = int(SAMPLE_RATE * 0.14)
    s_paint = []
    for i in range(n):
        t = i / SAMPLE_RATE
        thwip = math.sin(math.tau * (420 * math.exp(-t * 24) + 90) * t) * math.exp(-t * 25) * 0.65
        splat = random.uniform(-1, 1) * math.exp(-((t - 0.035) * 45) ** 2) * 0.45
        s_paint.append(thwip + splat)
    sounds["paintball"] = build_sound(s_paint)

    n = int(SAMPLE_RATE * 0.05)
    sounds["termite"] = build_sound(
        [math.sin(math.tau * 900 * (i / SAMPLE_RATE)) * math.exp(-(i / SAMPLE_RATE) * 90) * 0.35 for i in range(n)]
    )

    n = int(SAMPLE_RATE * 0.18)
    sounds["wash"] = build_sound([
        (math.sin(math.tau * 520 * (i / SAMPLE_RATE)) + math.sin(math.tau * 780 * (i / SAMPLE_RATE)))
        * 0.2 * math.exp(-(i / SAMPLE_RATE) * 14)
        for i in range(n)
    ])

    n = int(SAMPLE_RATE * 0.14)
    s_stamp = []
    for i in range(n):
        t = i / SAMPLE_RATE
        chunk = math.sin(math.tau * (135 * math.exp(-t * 22)) * t) * math.exp(-t * 28) * 0.85
        slap = random.uniform(-1, 1) * math.exp(-t * 65) * 0.4
        s_stamp.append(chunk + slap)
    sounds["stamp"] = build_sound(s_stamp)

    n = int(SAMPLE_RATE * 0.4)
    s_laser = []
    for i in range(n):
        t = i / SAMPLE_RATE
        hum = math.sin(math.tau * 185 * t) * 0.28 + math.sin(math.tau * 370 * t) * 0.18
        mod = 0.8 + 0.2 * math.sin(math.tau * 22 * t)
        s_laser.append(hum * mod + random.uniform(-0.18, 0.18))
    sounds["laser"] = build_sound(s_laser)
    sounds["laser"].set_volume(0.5)

    n = int(SAMPLE_RATE * 0.22)
    s_fuse = []
    for i in range(n):
        t = i / SAMPLE_RATE
        beep = math.sin(math.tau * 880 * t) * math.exp(-t * 35) * 0.4
        hiss = random.uniform(-1, 1) * math.exp(-t * 10) * 0.22
        s_fuse.append(beep + hiss)
    sounds["fuse"] = build_sound(s_fuse)

    n = int(SAMPLE_RATE * 0.75)
    s_boom, lp = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        sub = math.sin(math.tau * (78 * math.exp(-t * 6.5) + 28) * t) * math.exp(-t * 4.5) * 0.9
        lp = lp * 0.82 + random.uniform(-1, 1) * 0.18
        rumble = lp * math.exp(-t * 3.8) * 1.4
        crack = random.uniform(-1, 1) * math.exp(-t * 35) * 0.5
        s_boom.append(sub + rumble + crack)
    sounds["explosion"] = build_sound(s_boom)

    return sounds


def make_ghost(surface):
    ghost = surface.copy()
    ghost.fill((255, 255, 255, 150), special_flags=pygame.BLEND_RGBA_MULT)
    return ghost


def make_rubber_stamp(text, color):
    font = pygame.font.SysFont("impact", 34)
    txt = font.render(text, True, color)
    pad_x, pad_y = 18, 10
    w, h = txt.get_width() + pad_x * 2, txt.get_height() + pad_y * 2
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(surf, (*color, 28), (4, 4, w - 8, h - 8), border_radius=8)
    pygame.draw.rect(surf, (*color, 230), (3, 3, w - 6, h - 6), width=5, border_radius=8)
    pygame.draw.rect(surf, (*color, 180), (9, 9, w - 18, h - 18), width=2, border_radius=5)
    surf.blit(txt, (pad_x, pad_y))
    for _ in range(90):
        rx, ry = random.randint(0, w - 1), random.randint(0, h - 1)
        if surf.get_at((rx, ry)).a > 0:
            surf.set_at((rx, ry), (0, 0, 0, 0))
    return surf


def create_stickers():
    stickers = []

    s1 = make_rubber_stamp("DESTROYED", (220, 35, 35))
    stickers.append(("DESTROYED", s1, make_ghost(s1)))

    s2 = make_rubber_stamp("TOP SECRET", (30, 85, 210))
    stickers.append(("TOP SECRET", s2, make_ghost(s2)))

    s3 = pygame.Surface((160, 140), pygame.SRCALPHA)
    cx, cy = 80, 70
    outer_pts, inner_pts = [], []
    for i in range(28):
        ang = (i / 28) * math.tau
        r_out = 68 if i % 2 == 0 else 44
        r_in = 58 if i % 2 == 0 else 36
        outer_pts.append((cx + math.cos(ang) * r_out, cy + math.sin(ang) * (r_out * 0.85)))
        inner_pts.append((cx + math.cos(ang) * r_in, cy + math.sin(ang) * (r_in * 0.85)))
    pygame.draw.polygon(s3, (255, 255, 255), outer_pts)
    pygame.draw.polygon(s3, (225, 35, 35), inner_pts)
    pygame.draw.polygon(s3, (255, 215, 20), [(cx + (x - cx) * 0.82, cy + (y - cy) * 0.82) for x, y in inner_pts])
    b_font = pygame.font.SysFont("impact", 32)
    b_shd = b_font.render("BOOM!", True, (25, 20, 20))
    b_txt = b_font.render("BOOM!", True, (220, 30, 30))
    s3.blit(b_shd, (cx - b_txt.get_width() // 2 + 2, cy - b_txt.get_height() // 2 + 2))
    s3.blit(b_txt, (cx - b_txt.get_width() // 2, cy - b_txt.get_height() // 2))
    stickers.append(("BOOM!", s3, make_ghost(s3)))

    s4 = pygame.Surface((130, 118), pygame.SRCALPHA)
    pygame.draw.polygon(s4, (255, 255, 255), [(65, 6), (124, 112), (6, 112)])
    pygame.draw.polygon(s4, (25, 25, 28), [(65, 11), (118, 108), (12, 108)])
    pygame.draw.polygon(s4, (255, 205, 15), [(65, 18), (112, 104), (18, 104)])
    pygame.draw.rect(s4, (25, 25, 28), (60, 40, 10, 36), border_radius=4)
    pygame.draw.circle(s4, (25, 25, 28), (65, 89), 6)
    stickers.append(("DANGER", s4, make_ghost(s4)))

    s5 = pygame.Surface((116, 124), pygame.SRCALPHA)
    pygame.draw.circle(s5, (255, 255, 255), (58, 52), 44)
    pygame.draw.rect(s5, (255, 255, 255), (30, 74, 56, 38), border_radius=12)
    pygame.draw.circle(s5, (30, 30, 36), (58, 52), 38)
    pygame.draw.rect(s5, (30, 30, 36), (36, 74, 44, 32), border_radius=8)
    pygame.draw.circle(s5, (240, 240, 245), (43, 52), 11)
    pygame.draw.circle(s5, (240, 240, 245), (73, 52), 11)
    pygame.draw.polygon(s5, (240, 240, 245), [(58, 62), (52, 74), (64, 74)])
    for tx in (46, 54, 62, 70):
        pygame.draw.line(s5, (240, 240, 245), (tx, 88), (tx, 104), 3)
    stickers.append(("SKULL", s5, make_ghost(s5)))

    s6 = pygame.Surface((110, 110), pygame.SRCALPHA)
    pygame.draw.circle(s6, (255, 255, 255), (55, 55), 50)
    pygame.draw.circle(s6, (25, 25, 28), (55, 55), 46)
    pygame.draw.circle(s6, (255, 215, 35), (55, 55), 42)
    pygame.draw.ellipse(s6, (25, 25, 28), (36, 35, 10, 16))
    pygame.draw.ellipse(s6, (25, 25, 28), (64, 35, 10, 16))
    pygame.draw.arc(s6, (25, 25, 28), (28, 32, 54, 48), math.pi * 1.15, math.pi * 1.85, 5)
    pygame.draw.circle(s6, (255, 245, 170), (36, 26), 6)
    stickers.append(("SMILEY", s6, make_ghost(s6)))

    return stickers


class DesktopDestroyer(BaseToy):
    name = "Desktop Destroyer"
    subtitle = "10 classic weapons, stamps, procedural SFX & screen shake"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.canvas = ctx.original.copy()
        self.sounds = create_sound_bank()
        self.stickers = create_stickers()

        self.scorch = pygame.Surface((52, 52), pygame.SRCALPHA)
        pygame.draw.circle(self.scorch, (10, 8, 6, 16), (26, 26), 26)
        pygame.draw.circle(self.scorch, (5, 4, 3, 28), (26, 26), 15)

        self.washer_radius = sc(32)
        d = self.washer_radius * 2
        self.washer_buf = pygame.Surface((d, d), pygame.SRCALPHA)
        self.washer_mask = pygame.Surface((d, d), pygame.SRCALPHA)
        pygame.draw.circle(self.washer_mask, (255, 255, 255, 255), (self.washer_radius, self.washer_radius), self.washer_radius)

        self.tool = 1
        self.sticker_idx = 0
        self.show_hud = True
        self.next_paint = random.choice(PAINT_COLORS)
        self.particles = []
        self.termites = []
        self.bombs = []
        self.laser_trails = []
        self.shake_timer = 0.0
        self.shake_amp = 5
        self.hammer_anim = 0.0
        self.fire_cooldown = 0.0
        self.loop_playing = None
        self.prev_mouse = None
        self.tick = 0

        self.tool_names = {
            1: "Hammer", 2: "Machine Gun", 3: "Flamethrower", 4: "Chainsaw",
            5: "Paintball", 6: "Termites", 7: "Washer", 8: "Stamps",
            9: "Laser", 10: "Time Bomb",
        }

    def on_enter(self):
        pygame.mouse.set_visible(False)

    def on_exit(self):
        self._stop_loop()
        pygame.mouse.set_visible(True)

    def _play_sfx(self, name):
        if not self.ctx.muted and name in self.sounds:
            self.sounds[name].play()

    def _stop_loop(self):
        if self.loop_playing and self.loop_playing in self.sounds:
            self.sounds[self.loop_playing].stop()
        self.loop_playing = None

    def _trigger_shake(self, duration, amp=5):
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_amp = max(self.shake_amp, amp)

    def _draw_crack(self, x, y):
        pygame.draw.circle(self.canvas, (18, 18, 22), (x, y), random.randint(5, 9))
        for _ in range(random.randint(9, 15)):
            angle = random.uniform(0, math.tau)
            cx, cy = float(x), float(y)
            length = random.randint(40, 125)
            steps = random.randint(4, 7)
            for _ in range(steps):
                angle += random.uniform(-0.35, 0.35)
                nx = cx + math.cos(angle) * (length / steps)
                ny = cy + math.sin(angle) * (length / steps)
                pygame.draw.line(self.canvas, (225, 240, 255), (cx, cy), (nx, ny), 2)
                pygame.draw.line(self.canvas, (25, 25, 30), (cx + 1, cy + 1), (nx + 1, ny + 1), 1)
                cx, cy = nx, ny

    def _draw_bullet_hole(self, x, y):
        pygame.draw.circle(self.canvas, (85, 85, 90), (x, y), random.randint(6, 9))
        pygame.draw.circle(self.canvas, (14, 14, 17), (x, y), random.randint(3, 5))
        for _ in range(5):
            ang = random.uniform(0, math.tau)
            r = random.randint(8, 17)
            pygame.draw.line(self.canvas, (45, 45, 50), (x, y), (x + math.cos(ang) * r, y + math.sin(ang) * r), 1)

    def _draw_chainsaw_cut(self, p1, p2):
        x1, y1 = p1
        x2, y2 = p2
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / 6))
        for i in range(steps + 1):
            t = i / steps
            px = int(x1 + (x2 - x1) * t + random.randint(-2, 2))
            py = int(y1 + (y2 - y1) * t + random.randint(-2, 2))
            pygame.draw.circle(self.canvas, (35, 32, 30), (px, py), random.randint(7, 10))
            pygame.draw.circle(self.canvas, (10, 10, 12), (px, py), random.randint(4, 6))
            if random.random() < 0.45:
                ang = random.uniform(0, math.tau)
                pygame.draw.line(
                    self.canvas, (70, 65, 60), (px, py),
                    (px + int(math.cos(ang) * 12), py + int(math.sin(ang) * 12)), 2
                )

    def _draw_paint_splat(self, x, y, color):
        dark = tuple(max(0, c - 45) for c in color)
        pygame.draw.circle(self.canvas, dark, (x + 2, y + 2), random.randint(15, 22))
        pygame.draw.circle(self.canvas, color, (x, y), random.randint(14, 21))
        for _ in range(7):
            ang = random.uniform(0, math.tau)
            dist = random.uniform(8, 22)
            rad = random.randint(5, 13)
            pygame.draw.circle(self.canvas, color, (int(x + math.cos(ang) * dist), int(y + math.sin(ang) * dist)), rad)
        for _ in range(14):
            ang = random.uniform(0, math.tau)
            dist = random.uniform(22, 52)
            rad = random.randint(2, 5)
            pygame.draw.circle(self.canvas, color, (int(x + math.cos(ang) * dist), int(y + math.sin(ang) * dist)), rad)
        pygame.draw.circle(self.canvas, (255, 255, 255), (x - 5, y - 5), 3)

    def _draw_laser_burn(self, p1, p2):
        pygame.draw.line(self.canvas, (42, 26, 18), p1, p2, 11)
        pygame.draw.line(self.canvas, (14, 12, 14), p1, p2, 6)
        pygame.draw.circle(self.canvas, (42, 26, 18), p2, 6)
        pygame.draw.circle(self.canvas, (14, 12, 14), p2, 3)

    def _draw_blast_crater(self, x, y):
        soot = pygame.Surface((190, 190), pygame.SRCALPHA)
        pygame.draw.circle(soot, (12, 10, 8, 95), (95, 95), 90)
        pygame.draw.circle(soot, (10, 8, 6, 155), (95, 95), 62)
        self.canvas.blit(soot, (x - 95, y - 95))
        for _ in range(18):
            ang = random.uniform(0, math.tau)
            r_end = random.randint(55, 115)
            tx, ty = x + int(math.cos(ang) * r_end), y + int(math.sin(ang) * r_end)
            pygame.draw.line(self.canvas, (28, 24, 22), (x, y), (tx, ty), random.randint(2, 5))
            if random.random() < 0.4:
                pygame.draw.line(self.canvas, (180, 195, 215), (x, y), (tx, ty), 1)
        pygame.draw.circle(self.canvas, (38, 34, 32), (x, y), random.randint(36, 44))
        pygame.draw.circle(self.canvas, (14, 13, 15), (x, y), random.randint(25, 32))
        pygame.draw.circle(self.canvas, (6, 6, 8), (x, y), random.randint(14, 20))

    def _apply_washer(self, mx, my):
        r = self.washer_radius
        d = r * 2
        ox, oy = mx - r, my - r
        w, h = self.ctx.original.get_size()
        dx, dy = max(0, -ox), max(0, -oy)
        sx, sy = max(0, ox), max(0, oy)
        sw, sh = min(d - dx, w - sx), min(d - dy, h - sy)
        if sw <= 0 or sh <= 0:
            return
        self.washer_buf.fill((0, 0, 0, 0))
        self.washer_buf.blit(self.ctx.original, (dx, dy), area=pygame.Rect(sx, sy, sw, sh))
        self.washer_buf.blit(self.washer_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        self.canvas.blit(self.washer_buf, (ox, oy))

    def handle_event(self, event):
        mx, my = pygame.mouse.get_pos()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.canvas = self.ctx.original.copy()
                self.particles.clear()
                self.termites.clear()
                self.bombs.clear()
                self.laser_trails.clear()
                self._play_sfx("wash")
            elif event.key == pygame.K_h:
                self.show_hud = not self.show_hud
            elif event.key == pygame.K_m:
                self.ctx.muted = not self.ctx.muted
                if self.ctx.muted:
                    self._stop_loop()
            elif event.key == pygame.K_q and self.tool == 8:
                self.sticker_idx = (self.sticker_idx - 1) % len(self.stickers)
            elif event.key == pygame.K_e and self.tool == 8:
                self.sticker_idx = (self.sticker_idx + 1) % len(self.stickers)
            elif pygame.K_1 <= event.key <= pygame.K_9:
                self.tool = event.key - pygame.K_0
                self._stop_loop()
            elif event.key == pygame.K_0:
                self.tool = 10
                self._stop_loop()
        elif event.type == pygame.MOUSEWHEEL:
            self.tool = ((self.tool - 1 - event.y) % 10) + 1
            self._stop_loop()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 3 and self.tool == 8:
                self.sticker_idx = (self.sticker_idx + 1) % len(self.stickers)
            elif event.button == 1:
                if self.tool == 1:
                    self._draw_crack(mx, my)
                    self._trigger_shake(0.14, 6)
                    self.hammer_anim = 0.12
                    self._play_sfx("hammer")
                    for _ in range(20):
                        ang = random.uniform(0, math.tau)
                        spd = random.uniform(80, 340)
                        self.particles.append([
                            mx, my, math.cos(ang) * spd, math.sin(ang) * spd - 90,
                            random.uniform(0.3, 0.7), (215, 235, 255), random.randint(2, 4), 650
                        ])
                elif self.tool == 5:
                    self._draw_paint_splat(mx, my, self.next_paint)
                    self._play_sfx("paintball")
                    for _ in range(14):
                        ang = random.uniform(0, math.tau)
                        spd = random.uniform(70, 260)
                        self.particles.append([
                            mx, my, math.cos(ang) * spd, math.sin(ang) * spd - 50,
                            random.uniform(0.2, 0.45), self.next_paint, random.randint(2, 5), 420
                        ])
                    self.next_paint = random.choice(PAINT_COLORS)
                elif self.tool == 6:
                    self._play_sfx("termite")
                    for _ in range(6):
                        if len(self.termites) < 120:
                            self.termites.append([float(mx), float(my), random.uniform(0, math.tau)])
                elif self.tool == 8:
                    _, sticker_surf, _ = self.stickers[self.sticker_idx]
                    rotated = pygame.transform.rotozoom(sticker_surf, random.uniform(-14, 14), 1.0)
                    self.canvas.blit(rotated, rotated.get_rect(center=(mx, my)).topleft)
                    self._trigger_shake(0.06, 3)
                    self._play_sfx("stamp")
                elif self.tool == 10:
                    if len(self.bombs) < 25:
                        self.bombs.append([mx, my, 1.15])
                        self._play_sfx("fuse")

    def update(self, dt):
        self.tick += 1
        self.fire_cooldown = max(0.0, self.fire_cooldown - dt)
        self.hammer_anim = max(0.0, self.hammer_anim - dt)
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer == 0.0:
                self.shake_amp = 5

        mx, my = pygame.mouse.get_pos()
        mouse_down = pygame.mouse.get_pressed()[0]

        if mouse_down:
            if self.tool == 2 and self.fire_cooldown <= 0.0:
                self.fire_cooldown = 0.075
                jx, jy = mx + random.randint(-12, 12), my + random.randint(-12, 12)
                self._draw_bullet_hole(jx, jy)
                self._trigger_shake(0.04, 3)
                self._play_sfx("gun")
                for _ in range(5):
                    ang = random.uniform(0, math.tau)
                    spd = random.uniform(70, 230)
                    self.particles.append([jx, jy, math.cos(ang) * spd, math.sin(ang) * spd,
                                           random.uniform(0.08, 0.2), (255, 210, 90), 2, 220])
                self.particles.append([
                    mx + 8, my + 4, random.uniform(110, 200), random.uniform(-220, -130),
                    0.75, (235, 195, 65), 3, 750
                ])
            elif self.tool == 3:
                if self.loop_playing != "fire" and not self.ctx.muted and "fire" in self.sounds:
                    self._stop_loop()
                    self.sounds["fire"].play(-1)
                    self.loop_playing = "fire"
                self.canvas.blit(self.scorch, (mx - 26, my - 26))
                for _ in range(4):
                    self.particles.append([
                        mx + random.randint(-9, 9), my + random.randint(-9, 9),
                        random.uniform(-45, 45), random.uniform(-170, -65),
                        random.uniform(0.25, 0.5),
                        random.choice([(255, 85, 20), (255, 170, 30), (255, 235, 110)]),
                        random.randint(4, 9), -45
                    ])
            elif self.tool == 4:
                if self.loop_playing != "chainsaw" and not self.ctx.muted and "chainsaw" in self.sounds:
                    self._stop_loop()
                    self.sounds["chainsaw"].play(-1)
                    self.loop_playing = "chainsaw"
                self._trigger_shake(0.05, 4)
                start_pt = self.prev_mouse if self.prev_mouse is not None else (mx, my)
                self._draw_chainsaw_cut(start_pt, (mx, my))
                for _ in range(4):
                    ang = random.uniform(0, math.tau)
                    spd = random.uniform(90, 280)
                    col = random.choice([(255, 200, 70), (255, 130, 30), (90, 85, 80)])
                    self.particles.append([mx, my, math.cos(ang) * spd, math.sin(ang) * spd - 60,
                                           random.uniform(0.15, 0.35), col, random.randint(2, 3), 500])
            elif self.tool == 7:
                self._apply_washer(mx, my)
                if self.tick % 3 == 0:
                    self.particles.append([
                        mx + random.randint(-20, 20), my + random.randint(-20, 20),
                        random.uniform(-30, 30), random.uniform(-70, -25),
                        random.uniform(0.35, 0.65), (180, 240, 255), random.randint(3, 6), -30
                    ])
            elif self.tool == 9:
                if self.loop_playing != "laser" and not self.ctx.muted and "laser" in self.sounds:
                    self._stop_loop()
                    self.sounds["laser"].play(-1)
                    self.loop_playing = "laser"
                start_pt = self.prev_mouse if self.prev_mouse is not None else (mx, my)
                self._draw_laser_burn(start_pt, (mx, my))
                self.laser_trails.append([start_pt, (mx, my), 0.45])
                if len(self.laser_trails) > 90:
                    self.laser_trails = self.laser_trails[-90:]
                for _ in range(3):
                    ang = random.uniform(0, math.tau)
                    spd = random.uniform(80, 260)
                    col = random.choice([(255, 255, 210), (255, 145, 35), (255, 55, 80)])
                    self.particles.append([
                        mx, my, math.cos(ang) * spd, math.sin(ang) * spd - 40,
                        random.uniform(0.12, 0.3), col, random.randint(2, 3), 380
                    ])
            self.prev_mouse = (mx, my)
        else:
            self.prev_mouse = None
            self._stop_loop()

        self.laser_trails = [[p1, p2, life - dt] for p1, p2, life in self.laser_trails if life - dt > 0]

        active_bombs = []
        for b in self.bombs:
            b[2] -= dt
            if b[2] > 0:
                active_bombs.append(b)
                if self.tick % 2 == 0:
                    self.particles.append([
                        b[0] + 10, b[1] - 18, random.uniform(-55, 55), random.uniform(-110, -40),
                        random.uniform(0.12, 0.25), random.choice([(255, 235, 90), (255, 110, 30)]), 2, 260
                    ])
            else:
                bx, by = b[0], b[1]
                self._draw_blast_crater(bx, by)
                self._trigger_shake(0.28, 14)
                self._play_sfx("explosion")
                for _ in range(42):
                    ang = random.uniform(0, math.tau)
                    spd = random.uniform(70, 440)
                    col = random.choice([(255, 240, 140), (255, 150, 30), (235, 65, 25), (80, 75, 72), (45, 42, 40)])
                    self.particles.append([
                        bx, by, math.cos(ang) * spd, math.sin(ang) * spd - 70,
                        random.uniform(0.25, 0.75), col, random.randint(3, 9), 420
                    ])
        self.bombs = active_bombs

        w, h = self.ctx.size
        for t in self.termites:
            t[2] += random.uniform(-0.35, 0.35)
            t[0] = (t[0] + math.cos(t[2]) * 95 * dt) % w
            t[1] = (t[1] + math.sin(t[2]) * 95 * dt) % h
            pygame.draw.circle(self.canvas, (12, 12, 14), (int(t[0]), int(t[1])), 3)

        if len(self.particles) > 500:
            self.particles = self.particles[-500:]
        alive = []
        for p in self.particles:
            p[4] -= dt
            if p[4] > 0:
                p[3] += p[7] * dt
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                alive.append(p)
        self.particles = alive

    def _draw_cursor(self, screen, mx, my, active):
        if self.tool == 1:
            angle = -0.75 if active else -0.25
            ca, sa = math.cos(angle), math.sin(angle)
            hx, hy = mx + int(ca * sc(24)), my + int(sa * sc(24))
            sh = sc(2)
            pygame.draw.line(screen, (60, 35, 15), (mx + sh, my + sh), (hx + sh, hy + sh), sc(6))
            pygame.draw.line(screen, (165, 110, 55), (mx, my), (hx, hy), sc(5))
            px, py = -sa * sc(12), ca * sc(12)
            p1, p2 = (int(mx - px), int(my - py)), (int(mx + px), int(my + py))
            pygame.draw.line(screen, (40, 44, 52), p1, p2, sc(11))
            pygame.draw.line(screen, (180, 190, 205), p1, p2, sc(7))
        elif self.tool == 2:
            gap, arm = sc(10 if active else 6), sc(16)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pygame.draw.line(screen, (0, 0, 0), (mx + dx * gap, my + dy * gap), (mx + dx * arm, my + dy * arm), sc(4))
                pygame.draw.line(screen, (255, 65, 65), (mx + dx * gap, my + dy * gap), (mx + dx * arm, my + dy * arm), sc(2))
            pygame.draw.circle(screen, (255, 220, 80), (mx, my), sc(2))
        elif self.tool == 3:
            pygame.draw.line(screen, (50, 50, 55), (mx + sc(6), my + sc(6)), (mx + sc(26), my + sc(24)), sc(8))
            pygame.draw.line(screen, (210, 90, 30), (mx + sc(12), my + sc(12)), (mx + sc(22), my + sc(20)), sc(5))
            flicker = sc(4 + (self.tick % 4))
            pygame.draw.circle(screen, (255, 140, 20), (mx, my), flicker + sc(2))
            pygame.draw.circle(screen, (255, 240, 140), (mx, my), max(2, flicker - sc(2)))
        elif self.tool == 4:
            jit = sc(2)
            jx = random.randint(-jit, jit) if active else 0
            jy = random.randint(-jit, jit) if active else 0
            pygame.draw.line(screen, (220, 140, 20), (mx + sc(16) + jx, my + sc(16) + jy), (mx + sc(28) + jx, my + sc(28) + jy), sc(12))
            pygame.draw.line(screen, (40, 40, 45), (mx + jx, my + jy), (mx + sc(18) + jx, my + sc(18) + jy), sc(10))
            pygame.draw.line(screen, (190, 195, 205), (mx + jx, my + jy), (mx + sc(16) + jx, my + sc(16) + jy), sc(5))
            pygame.draw.circle(screen, (235, 235, 240), (mx + jx, my + jy), sc(4), sc(2))
        elif self.tool == 5:
            pygame.draw.circle(screen, (0, 0, 0), (mx, my), sc(13), sc(4))
            pygame.draw.circle(screen, self.next_paint, (mx, my), sc(13), sc(2))
            pygame.draw.circle(screen, self.next_paint, (mx, my), sc(4))
        elif self.tool == 6:
            pygame.draw.circle(screen, (0, 0, 0), (mx, my), sc(12), sc(3))
            pygame.draw.circle(screen, (190, 115, 55), (mx, my), sc(12), 1)
            pygame.draw.circle(screen, (150, 75, 30), (mx, my), sc(4))
        elif self.tool == 7:
            pygame.draw.circle(screen, (0, 0, 0), (mx, my), sc(32), sc(3))
            pygame.draw.circle(screen, (110, 225, 255), (mx, my), sc(32), sc(2))
            pygame.draw.circle(screen, (255, 255, 255), (mx - sc(10), my - sc(10)), sc(4), 1)
        elif self.tool == 8:
            ghost = self.stickers[self.sticker_idx][2]
            screen.blit(ghost, ghost.get_rect(center=(mx, my)).topleft)
            pygame.draw.circle(screen, (255, 255, 255), (mx, my), sc(3), 1)
        elif self.tool == 9:
            r = sc(15 if active else 12)
            pygame.draw.circle(screen, (0, 0, 0), (mx, my), r, sc(4))
            pygame.draw.circle(screen, (255, 55, 85) if active else (0, 235, 255), (mx, my), r, sc(2))
            if active:
                pygame.draw.circle(screen, (255, 90, 40), (mx, my), sc(9))
                pygame.draw.circle(screen, (255, 255, 230), (mx, my), sc(5))
            else:
                pygame.draw.circle(screen, (0, 235, 255), (mx, my), sc(3))
        elif self.tool == 10:
            pygame.draw.circle(screen, (255, 255, 255), (mx, my), sc(14), sc(2))
            pygame.draw.circle(screen, (32, 34, 40), (mx, my), sc(12))
            pygame.draw.circle(screen, (85, 90, 100), (mx - sc(4), my - sc(4)), sc(3))
            pygame.draw.line(screen, (180, 150, 95), (mx + sc(4), my - sc(11)), (mx + sc(12), my - sc(19)), sc(2))
            spark_col = (255, 220, 70) if (self.tick // 3) % 2 == 0 else (255, 95, 30)
            pygame.draw.circle(screen, spark_col, (mx + sc(12), my - sc(19)), sc(3))

    def draw(self, screen, fps):
        ox = random.randint(-self.shake_amp, self.shake_amp) if self.shake_timer > 0 else 0
        oy = random.randint(-self.shake_amp, self.shake_amp) if self.shake_timer > 0 else 0
        screen.fill((0, 0, 0))
        screen.blit(self.canvas, (ox, oy))

        for p1, p2, life in self.laser_trails:
            heat = min(1.0, life / 0.45)
            glow_col = (255, int(190 * heat), int(80 * heat * heat))
            q1, q2 = (p1[0] + ox, p1[1] + oy), (p2[0] + ox, p2[1] + oy)
            pygame.draw.line(screen, glow_col, q1, q2, max(2, int(6 * heat)))
            if heat > 0.55:
                pygame.draw.line(screen, (255, 255, 220), q1, q2, 2)

        for bx, by, fuse in self.bombs:
            px, py = bx + ox, by + oy
            pygame.draw.circle(screen, (20, 20, 24), (px + 2, py + 3), 15)
            pygame.draw.circle(screen, (38, 40, 48), (px, py), 14)
            pygame.draw.circle(screen, (90, 95, 108), (px - 4, py - 4), 4)
            pygame.draw.line(screen, (185, 155, 100), (px + 4, py - 12), (px + 10, py - 19), 2)
            if int(fuse * (18 if fuse < 0.4 else 8)) % 2 == 0:
                pygame.draw.circle(screen, (255, 45, 45), (px, py + 2), 4)

        for t in self.termites:
            pygame.draw.circle(screen, (155, 78, 32), (int(t[0] + ox), int(t[1] + oy)), 3)

        for p in self.particles:
            pygame.draw.circle(screen, p[5], (int(p[0] + ox), int(p[1] + oy)), p[6])

        if self.show_hud:
            mute_tag = "MUTED" if self.ctx.muted else "SFX ON"
            mon_tag = "1 Mon" if self.ctx.primary_only else f"{self.ctx.monitor_count} Mon"
            key_label = "0" if self.tool == 10 else str(self.tool)
            extra = f" ({self.stickers[self.sticker_idx][0]} - RClick/Q/E)" if self.tool == 8 else ""
            hud_text = (
                f"[{key_label}:{self.tool_names[self.tool]}{extra}]  1-0/Scroll:Tools  R:Reset  "
                f"M:{mute_tag}  H:Hide  TAB/ESC:Menu  [{mon_tag} | {int(fps)} FPS]"
            )
            label = self.ctx.font.render(hud_text, True, (240, 240, 240))
            bg = pygame.Surface((label.get_width() + 16, label.get_height() + 10), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 175))
            hx, hy = self.ctx.hud_origin
            screen.blit(bg, (hx, hy))
            screen.blit(label, (hx + 8, hy + 5))

        mx, my = pygame.mouse.get_pos()
        self._draw_cursor(screen, mx, my, pygame.mouse.get_pressed()[0] or self.hammer_anim > 0)
