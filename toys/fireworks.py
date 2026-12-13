import math
import random
import pygame
from core import BaseToy, SAMPLE_RATE, build_sound

PALETTES = [
    [(255, 95, 110), (255, 185, 90), (255, 240, 175)],   # Crimson & Gold
    [(80, 215, 255), (120, 130, 255), (225, 245, 255)],  # Electric Cyan
    [(110, 245, 165), (70, 210, 220), (220, 255, 210)],  # Emerald Mint
    [(235, 110, 255), (255, 120, 185), (255, 225, 250)], # Neon Orchid
    [(255, 210, 105), (255, 160, 70), (255, 248, 215)],  # Warm Willow Gold
]


def create_firework_sounds():
    sounds = {}
    if not pygame.mixer.get_init():
        return sounds

    # Rising whistle
    n = int(SAMPLE_RATE * 0.42)
    s_whis = []
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 920.0 + 680.0 * (t / 0.42)
        env = math.sin(math.pi * (t / 0.42)) * 0.22
        hiss = random.uniform(-1, 1) * 0.04 * env
        s_whis.append(math.sin(math.tau * freq * t) * env + hiss)
    sounds["whistle"] = build_sound(s_whis)

    # Deep sky burst boom
    n = int(SAMPLE_RATE * 0.55)
    s_boom, lp = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        lp = lp * 0.88 + random.uniform(-1, 1) * 0.12
        punch = math.sin(math.tau * (95 * math.exp(-t * 11) + 28) * t) * math.exp(-t * 8.5) * 0.7
        rumble = lp * math.exp(-t * 5.2) * 1.65
        s_boom.append(punch + rumble)
    sounds["boom"] = build_sound(s_boom)
    sounds["boom"].set_volume(0.65)

    # Sparkle crackle pop
    n = int(SAMPLE_RATE * 0.36)
    s_crk = [0.0] * n
    for _ in range(16):
        start = random.randint(0, max(0, n - 240))
        amp = random.uniform(0.25, 0.55)
        for j in range(min(180, n - start)):
            t = j / SAMPLE_RATE
            s_crk[start + j] += random.uniform(-1, 1) * math.exp(-t * 190.0) * amp
    sounds["crackle"] = build_sound(s_crk)
    sounds["crackle"].set_volume(0.55)

    return sounds


class DesktopFireworks(BaseToy):
    name = "Desktop Fireworks"
    subtitle = "Whistling shells, willow bursts, crackle finales & ground fountains"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.sounds = create_firework_sounds()

        self.tool = 1
        self.dim_modes = [("Night", 155), ("Dusk", 90), ("Clear", 0)]
        self.dim_idx = 0
        self.auto_show = False
        self.auto_timer = 0.6
        self.show_hud = True

        self.shells = []     # [x, y, vx, vy, target_y, kind, colors]
        self.sparks = []     # [x, y, ox, oy, vx, vy, life, max_life, color, drag, grav, strobe]
        self.fountains = []  # [x, y, color_idx]
        self.flash_alpha = 0.0
        self.flash_color = (255, 240, 210)
        self.tick = 0

        self.dim_surf = pygame.Surface(ctx.size, pygame.SRCALPHA)
        self._update_dim()

        self.tool_names = {
            1: "Peony Burst",
            2: "Golden Willow",
            3: "Double Ring",
            4: "Crackle Strobe",
            5: "Place Fountain",
        }

    def _update_dim(self):
        self.dim_surf.fill((8, 10, 18, self.dim_modes[self.dim_idx][1]))

    def on_enter(self):
        pygame.mouse.set_visible(True)

    def on_exit(self):
        pygame.mouse.set_visible(True)

    def _play_sfx(self, name):
        if not self.ctx.muted and name in self.sounds:
            self.sounds[name].play()

    def _launch_shell(self, tx, ty, kind=None):
        if kind is None:
            kind = random.randint(1, 4)
        w, h = self.ctx.size
        sx = max(40.0, min(w - 40.0, tx + random.uniform(-110, 110)))
        sy = float(h - 6)
        ty = max(60.0, min(h - 140.0, float(ty)))
        flight_t = random.uniform(0.48, 0.72)
        grav = 520.0
        vx = (tx - sx) / flight_t
        vy = (ty - sy - 0.5 * grav * flight_t * flight_t) / flight_t
        colors = PALETTES[4] if kind == 2 else random.choice(PALETTES)
        self.shells.append([sx, sy, vx, vy, ty, kind, colors])
        self._play_sfx("whistle")

    def _explode(self, x, y, kind, colors):
        self._play_sfx("boom")
        self.flash_alpha = 52.0
        self.flash_color = colors[0]

        if kind == 1:  # Classic Peony
            count = 72
            for _ in range(count):
                ang = random.uniform(0, math.tau)
                spd = random.uniform(90, 340)
                life = random.uniform(0.85, 1.45)
                col = random.choice(colors)
                self.sparks.append([x, y, x, y, math.cos(ang) * spd, math.sin(ang) * spd, life, life, col, 0.972, 230.0, False])

        elif kind == 2:  # Golden Willow (long drooping trails)
            count = 80
            for _ in range(count):
                ang = random.uniform(0, math.tau)
                spd = random.uniform(60, 260)
                life = random.uniform(1.5, 2.3)
                col = random.choice(PALETTES[4])
                self.sparks.append([x, y, x, y, math.cos(ang) * spd, math.sin(ang) * spd, life, life, col, 0.968, 310.0, False])

        elif kind == 3:  # Double Ring
            c1, c2 = colors[0], colors[1]
            for ring_i, (spd, col, n_pts) in enumerate(((260.0, c1, 44), (150.0, c2, 28))):
                for i in range(n_pts):
                    ang = (i / n_pts) * math.tau + ring_i * 0.12
                    s = spd * random.uniform(0.94, 1.06)
                    life = random.uniform(0.95, 1.35)
                    self.sparks.append([x, y, x, y, math.cos(ang) * s, math.sin(ang) * s, life, life, col, 0.974, 195.0, False])

        else:  # Crackle Strobe
            self._play_sfx("crackle")
            for _ in range(88):
                ang = random.uniform(0, math.tau)
                spd = random.uniform(80, 370)
                life = random.uniform(0.8, 1.45)
                col = random.choice(colors)
                self.sparks.append([x, y, x, y, math.cos(ang) * spd, math.sin(ang) * spd, life, life, col, 0.965, 250.0, True])

        if len(self.sparks) > 900:
            self.sparks = self.sparks[-900:]

    def _trigger_finale(self):
        pr = self.ctx.primary_rect
        for i in range(6):
            tx = pr.left + pr.width * (0.15 + 0.14 * i) + random.uniform(-30, 30)
            ty = pr.top + pr.height * random.uniform(0.18, 0.44)
            self._launch_shell(tx, ty, kind=random.randint(1, 4))

    def handle_event(self, event):
        mx, my = pygame.mouse.get_pos()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.shells.clear()
                self.sparks.clear()
                self.fountains.clear()
            elif event.key == pygame.K_SPACE:
                self._trigger_finale()
            elif event.key == pygame.K_a:
                self.auto_show = not self.auto_show
                self.auto_timer = 0.25
            elif event.key == pygame.K_d:
                self.dim_idx = (self.dim_idx + 1) % len(self.dim_modes)
                self._update_dim()
            elif event.key == pygame.K_h:
                self.show_hud = not self.show_hud
            elif event.key == pygame.K_m:
                self.ctx.muted = not self.ctx.muted
            elif pygame.K_1 <= event.key <= pygame.K_5:
                self.tool = event.key - pygame.K_0
        elif event.type == pygame.MOUSEWHEEL:
            self.tool = ((self.tool - 1 - event.y) % 5) + 1
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                if self.tool == 5:
                    if len(self.fountains) < 8:
                        self.fountains.append([mx, my, len(self.fountains) % len(PALETTES)])
                        self._play_sfx("crackle")
                else:
                    self._launch_shell(mx, my, kind=self.tool)
            elif event.button == 3 and self.tool == 5 and self.fountains:
                self.fountains.sort(key=lambda f: math.hypot(f[0] - mx, f[1] - my))
                if math.hypot(self.fountains[0][0] - mx, self.fountains[0][1] - my) < 90:
                    self.fountains.pop(0)

    def update(self, dt):
        self.tick += 1
        self.flash_alpha = max(0.0, self.flash_alpha - 210.0 * dt)

        if self.auto_show:
            self.auto_timer -= dt
            if self.auto_timer <= 0.0:
                pr = self.ctx.primary_rect
                tx = random.uniform(pr.left + 120, pr.right - 120)
                ty = random.uniform(pr.top + 90, pr.top + pr.height * 0.5)
                self._launch_shell(tx, ty)
                self.auto_timer = random.uniform(0.45, 1.15)

        # Ground fountains emit continuous upward spark plumes
        for fx, fy, pidx in self.fountains:
            cols = PALETTES[pidx]
            for _ in range(3):
                if len(self.sparks) < 900:
                    ang = -math.pi * 0.5 + random.uniform(-0.32, 0.32)
                    spd = random.uniform(220, 460)
                    life = random.uniform(0.55, 0.95)
                    self.sparks.append([
                        fx, fy, fx, fy,
                        math.cos(ang) * spd, math.sin(ang) * spd,
                        life, life, random.choice(cols), 0.985, 520.0, False,
                    ])

        # Rising shells
        alive_shells = []
        for s in self.shells:
            ox, oy = s[0], s[1]
            s[3] += 520.0 * dt
            s[0] += s[2] * dt
            s[1] += s[3] * dt

            # Small golden tail spark
            if len(self.sparks) < 900:
                self.sparks.append([
                    ox, oy, ox, oy,
                    random.uniform(-25, 25), random.uniform(20, 75),
                    0.22, 0.22, (255, 220, 150), 0.96, 120.0, False,
                ])

            if s[1] <= s[4] or s[3] >= 0.0:
                self._explode(s[0], s[1], s[5], s[6])
            else:
                alive_shells.append(s)
        self.shells = alive_shells

        # Update sparks
        alive_sparks = []
        for sp in self.sparks:
            sp[6] -= dt
            if sp[6] <= 0.0:
                continue
            sp[2], sp[3] = sp[0], sp[1]
            drag = sp[9] ** (dt * 60.0)
            sp[4] *= drag
            sp[5] = sp[5] * drag + sp[10] * dt
            sp[0] += sp[4] * dt
            sp[1] += sp[5] * dt
            alive_sparks.append(sp)
        self.sparks = alive_sparks

    def draw(self, screen, fps):
        screen.blit(self.ctx.original, (0, 0))

        if self.dim_modes[self.dim_idx][1] > 0:
            screen.blit(self.dim_surf, (0, 0))

        if self.flash_alpha > 1.0:
            fl = pygame.Surface(self.ctx.size, pygame.SRCALPHA)
            fl.fill((*self.flash_color, int(self.flash_alpha)))
            screen.blit(fl, (0, 0))

        # Fountain nozzles
        for fx, fy, pidx in self.fountains:
            pygame.draw.circle(screen, (36, 40, 48), (int(fx), int(fy)), 8)
            pygame.draw.circle(screen, PALETTES[pidx][0], (int(fx), int(fy)), 5)

        # Rising shells
        for s in self.shells:
            pygame.draw.circle(screen, (255, 245, 210), (int(s[0]), int(s[1])), 3)

        # Glowing spark trails
        for x, y, ox, oy, vx, vy, life, max_life, col, drag, grav, strobe in self.sparks:
            if strobe and life < max_life * 0.45 and (self.tick + int(x)) % 3 == 0:
                continue
            fade = max(0.0, min(1.0, life / max_life))
            c = (int(col[0] * fade), int(col[1] * fade), int(col[2] * fade))
            ix, iy = int(x), int(y)
            pygame.draw.line(screen, c, (int(ox), int(oy)), (ix, iy), 2 if fade > 0.45 else 1)
            if fade > 0.65:
                pygame.draw.circle(screen, (255, 252, 240), (ix, iy), 1)

        if self.show_hud:
            d_tag = self.dim_modes[self.dim_idx][0]
            a_tag = "ON" if self.auto_show else "OFF"
            mute_tag = "MUTED" if self.ctx.muted else "SFX ON"
            hud_text = (
                f"[{self.tool}:{self.tool_names[self.tool]}]  1-5/Scroll:Type  SPACE:Finale  "
                f"A:AutoShow({a_tag})  D:Sky({d_tag})  R:Reset  F12:Snap  M:{mute_tag}  H:Hide  TAB/ESC:Menu  [{int(fps)} FPS]"
            )
            self.ctx.draw_hud(screen, hud_text)
