import math
import random
import numpy as np
import pygame
from core import BaseToy, SAMPLE_RATE, build_sound

PALETTES = [
    ("Aurora", [(45, 225, 195), (65, 155, 255), (175, 95, 255)]),
    ("Sunset", [(255, 105, 85), (255, 185, 70), (225, 75, 155)]),
    ("Cyber",  [(0, 240, 255), (255, 55, 175), (120, 95, 255)]),
    ("Pastel", [(145, 215, 185), (165, 195, 235), (235, 175, 195)]),
]


def create_fluid_sounds():
    sounds = {}
    if not pygame.mixer.get_init():
        return sounds
    # Soft airy swoosh loop
    n = int(SAMPLE_RATE * 1.2)
    s_whoosh, lp = [], 0.0
    for i in range(n):
        lp = lp * 0.95 + random.uniform(-1.0, 1.0) * 0.05
        fade = min(1.0, i / 500.0, (n - i) / 500.0)
        s_whoosh.append(lp * 0.65 * fade)
    sounds["whoosh"] = build_sound(s_whoosh)
    sounds["whoosh"].set_volume(0.22)
    return sounds


class DesktopFluid(BaseToy):
    name = "Desktop Fluid Paint"
    subtitle = "Real-time Navier-Stokes neon smoke, swirling eddies & vortex emitters"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.sounds = create_fluid_sounds()

        w, h = ctx.size
        # Target ~160 cells wide so NumPy projection stays locked at 60 FPS
        self.gw = 160
        self.gh = max(48, int(round(160 * (h / max(1, w)))))

        self.vx = np.zeros((self.gh, self.gw), dtype=np.float32)
        self.vy = np.zeros((self.gh, self.gw), dtype=np.float32)
        self.dye = np.zeros((self.gh, self.gw, 3), dtype=np.float32)
        self.p = np.zeros((self.gh, self.gw), dtype=np.float32)

        self.grid_x, self.grid_y = np.meshgrid(
            np.arange(self.gw, dtype=np.float32),
            np.arange(self.gh, dtype=np.float32),
        )

        self.tool = 1
        self.palette_idx = 0
        self.glow_blend = True
        self.dim_modes = [("Dark", 135), ("Soft", 65), ("Clear", 0)]
        self.dim_idx = 0
        self.brush_radius = 6.5
        self.show_hud = True

        self.emitters = []  # [gx, gy, phase, dir]
        self.last_mouse = None
        self.whoosh_playing = False
        self.elapsed = 0.0

        self.dim_surf = pygame.Surface(ctx.size, pygame.SRCALPHA)
        self._update_dim()

        self.tool_names = {
            1: "Neon Smoke",
            2: "Swirl Push",
            3: "Vortex Emitter",
        }

    def _update_dim(self):
        self.dim_surf.fill((10, 12, 18, self.dim_modes[self.dim_idx][1]))

    def on_enter(self):
        pygame.mouse.set_visible(True)
        self.last_mouse = pygame.mouse.get_pos()

    def on_exit(self):
        self._stop_whoosh()
        pygame.mouse.set_visible(True)

    def _stop_whoosh(self):
        if self.whoosh_playing and "whoosh" in self.sounds:
            self.sounds["whoosh"].stop()
        self.whoosh_playing = False

    def _current_color(self, offset=0.0):
        cols = PALETTES[self.palette_idx][1]
        t = (self.elapsed * 0.45 + offset) % len(cols)
        i0 = int(t) % len(cols)
        i1 = (i0 + 1) % len(cols)
        f = t - int(t)
        c0, c1 = cols[i0], cols[i1]
        return np.array([
            c0[0] + (c1[0] - c0[0]) * f,
            c0[1] + (c1[1] - c0[1]) * f,
            c0[2] + (c1[2] - c0[2]) * f,
        ], dtype=np.float32)

    def _splat(self, gx, gy, dvx, dvy, color=None, radius=None):
        rad = radius if radius is not None else self.brush_radius
        r2 = rad * rad
        dist2 = (self.grid_x - gx) ** 2 + (self.grid_y - gy) ** 2
        mask = np.exp(-dist2 / max(1.0, r2)).astype(np.float32)
        self.vx += dvx * mask
        self.vy += dvy * mask
        if color is not None:
            self.dye += mask[:, :, None] * color[None, None, :]

    def _advect(self, field, vx, vy, dt):
        sx = np.clip(self.grid_x - vx * dt, 0.0, self.gw - 1.001)
        sy = np.clip(self.grid_y - vy * dt, 0.0, self.gh - 1.001)
        x0 = sx.astype(np.int32)
        y0 = sy.astype(np.int32)
        fx = sx - x0
        fy = sy - y0
        if field.ndim == 3:
            fx = fx[:, :, None]
            fy = fy[:, :, None]
        top = field[y0, x0] * (1.0 - fx) + field[y0, x0 + 1] * fx
        bot = field[y0 + 1, x0] * (1.0 - fx) + field[y0 + 1, x0 + 1] * fx
        return top * (1.0 - fy) + bot * fy

    def _project(self):
        div = -0.5 * (
            (self.vx[1:-1, 2:] - self.vx[1:-1, :-2]) +
            (self.vy[2:, 1:-1] - self.vy[:-2, 1:-1])
        )
        self.p.fill(0.0)
        for _ in range(6):
            self.p[1:-1, 1:-1] = 0.25 * (
                div +
                self.p[1:-1, :-2] + self.p[1:-1, 2:] +
                self.p[:-2, 1:-1] + self.p[2:, 1:-1]
            )
        self.vx[1:-1, 1:-1] -= 0.5 * (self.p[1:-1, 2:] - self.p[1:-1, :-2])
        self.vy[1:-1, 1:-1] -= 0.5 * (self.p[2:, 1:-1] - self.p[:-2, 1:-1])
        self.vx[0, :] = self.vx[-1, :] = self.vx[:, 0] = self.vx[:, -1] = 0.0
        self.vy[0, :] = self.vy[-1, :] = self.vy[:, 0] = self.vy[:, -1] = 0.0

    def handle_event(self, event):
        mx, my = pygame.mouse.get_pos()
        w, h = self.ctx.size
        gx, gy = (mx / max(1, w)) * self.gw, (my / max(1, h)) * self.gh

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.vx.fill(0.0)
                self.vy.fill(0.0)
                self.dye.fill(0.0)
                self.emitters.clear()
            elif event.key == pygame.K_p:
                self.palette_idx = (self.palette_idx + 1) % len(PALETTES)
            elif event.key == pygame.K_g:
                self.glow_blend = not self.glow_blend
            elif event.key == pygame.K_d:
                self.dim_idx = (self.dim_idx + 1) % len(self.dim_modes)
                self._update_dim()
            elif event.key == pygame.K_LEFTBRACKET:
                self.brush_radius = max(3.0, self.brush_radius - 1.5)
            elif event.key == pygame.K_RIGHTBRACKET:
                self.brush_radius = min(14.0, self.brush_radius + 1.5)
            elif event.key == pygame.K_h:
                self.show_hud = not self.show_hud
            elif event.key == pygame.K_m:
                self.ctx.muted = not self.ctx.muted
                if self.ctx.muted:
                    self._stop_whoosh()
            elif pygame.K_1 <= event.key <= pygame.K_3:
                self.tool = event.key - pygame.K_0
        elif event.type == pygame.MOUSEWHEEL:
            self.brush_radius = max(3.0, min(14.0, self.brush_radius + event.y * 1.2))
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.tool == 3:
                if len(self.emitters) < 6:
                    self.emitters.append([gx, gy, random.uniform(0, math.tau), random.choice((-1.0, 1.0))])
            elif event.button == 3 and self.tool == 3 and self.emitters:
                self.emitters.sort(key=lambda e: math.hypot(e[0] - gx, e[1] - gy))
                if math.hypot(self.emitters[0][0] - gx, self.emitters[0][1] - gy) < 18.0:
                    self.emitters.pop(0)

    def update(self, dt):
        self.elapsed += dt
        w, h = self.ctx.size
        mx, my = pygame.mouse.get_pos()
        gx = (mx / max(1, w)) * self.gw
        gy = (my / max(1, h)) * self.gh

        if self.last_mouse is None:
            self.last_mouse = (mx, my)
        dx = mx - self.last_mouse[0]
        dy = my - self.last_mouse[1]
        self.last_mouse = (mx, my)

        buttons = pygame.mouse.get_pressed()
        moving_fast = math.hypot(dx, dy) > 2.5

        if buttons[0] and self.tool in (1, 2):
            dvx = np.clip(dx * 1.45, -75.0, 75.0)
            dvy = np.clip(dy * 1.45, -75.0, 75.0)
            if abs(dvx) < 1.0 and abs(dvy) < 1.0:
                ang = self.elapsed * 3.5
                dvx, dvy = math.cos(ang) * 14.0, math.sin(ang) * 14.0
            col = self._current_color() * 0.75 if self.tool == 1 else None
            self._splat(gx, gy, dvx, dvy, color=col)
            if moving_fast and not self.ctx.muted and not self.whoosh_playing and "whoosh" in self.sounds:
                self.sounds["whoosh"].play(-1)
                self.whoosh_playing = True
        else:
            self._stop_whoosh()

        # Autonomous spinning vortex emitters
        for i, (ex, ey, phase, direction) in enumerate(self.emitters):
            ang = self.elapsed * 2.4 * direction + phase
            self._splat(
                ex, ey,
                math.cos(ang) * 24.0, math.sin(ang) * 24.0,
                color=self._current_color(offset=i * 0.9) * 0.42,
                radius=4.5,
            )

        # Navier-Stokes step: project -> advect velocity -> project -> advect dye
        step_dt = min(dt, 0.025) * 1.4
        self._project()
        self.vx = self._advect(self.vx, self.vx, self.vy, step_dt) * 0.992
        self.vy = self._advect(self.vy, self.vx, self.vy, step_dt) * 0.992
        self._project()
        self.dye = np.clip(self._advect(self.dye, self.vx, self.vy, step_dt) * 0.986, 0.0, 255.0)

    def draw(self, screen, fps):
        screen.blit(self.ctx.original, (0, 0))

        if self.dim_modes[self.dim_idx][1] > 0:
            screen.blit(self.dim_surf, (0, 0))

        rgb = np.ascontiguousarray(self.dye.astype(np.uint8))
        small = pygame.image.frombuffer(rgb, (self.gw, self.gh), "RGB")
        fluid_surf = pygame.transform.smoothscale(small, self.ctx.size)

        if self.glow_blend:
            screen.blit(fluid_surf, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        else:
            fluid_surf.set_colorkey((0, 0, 0))
            fluid_surf.set_alpha(225)
            screen.blit(fluid_surf, (0, 0))

        # Subtle rings for placed vortex emitters
        w, h = self.ctx.size
        for ex, ey, phase, direction in self.emitters:
            px, py = int((ex / self.gw) * w), int((ey / self.gh) * h)
            pygame.draw.circle(screen, (210, 235, 245), (px, py), 6, 1)

        if self.show_hud:
            p_name = PALETTES[self.palette_idx][0]
            b_tag = "GLOW" if self.glow_blend else "PAINT"
            d_tag = self.dim_modes[self.dim_idx][0]
            mute_tag = "MUTED" if self.ctx.muted else "SFX ON"
            hud_text = (
                f"[{self.tool}:{self.tool_names[self.tool]}]  1-3:Tools  Scroll/[/]:Size  "
                f"P:Palette({p_name})  G:Blend({b_tag})  D:Backdrop({d_tag})  R:Clear  F12:Snap  M:{mute_tag}  H:Hide  TAB/ESC:Menu  [{int(fps)} FPS]"
            )
            self.ctx.draw_hud(screen, hud_text)
