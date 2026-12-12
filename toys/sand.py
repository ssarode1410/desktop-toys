import math
import random
import numpy as np
import pygame
from core import BaseToy, SAMPLE_RATE, build_sound

(
    EMPTY,
    SAND,
    WET_SAND,
    WATER,
    OIL,
    GUNPOWDER,
    WOOD,
    LAVA,
    STONE,
    ASH,
    FIRE,
    EMBER,
    SMOKE,
    STEAM,
) = range(14)

NUM_ELEMENTS = 14


def create_sand_sounds():
    sounds = {}
    if not pygame.mixer.get_init():
        return sounds

    n = int(SAMPLE_RATE * 0.45)
    s_pour, lp = [], 0.0
    for _ in range(n):
        lp = lp * 0.72 + random.uniform(-1, 1) * 0.28
        s_pour.append(lp * 0.42)
    sounds["pour"] = build_sound(s_pour)
    sounds["pour"].set_volume(0.3)

    n = int(SAMPLE_RATE * 0.28)
    s_pop, lp = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        thump = math.sin(math.tau * (95 * math.exp(-t * 10) + 30) * t) * math.exp(-t * 10) * 0.85
        lp = lp * 0.8 + random.uniform(-1, 1) * 0.2
        s_pop.append(thump + lp * math.exp(-t * 13) * 1.15)
    sounds["boom"] = build_sound(s_pop)
    sounds["boom"].set_volume(0.6)

    n = int(SAMPLE_RATE * 0.22)
    s_sizzle = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.sin(math.pi * min(1.0, t / 0.22))
        s_sizzle.append(random.uniform(-1, 1) * env * 0.28)
    sounds["sizzle"] = build_sound(s_sizzle)
    sounds["sizzle"].set_volume(0.35)

    return sounds


def build_color_lut():
    """8 shade/heat levels per element -> shape (NUM_ELEMENTS, 8, 3) RGB.
    (0, 0, 0) is reserved as the transparent colorkey for EMPTY."""
    lut = np.zeros((NUM_ELEMENTS, 8, 3), dtype=np.uint8)

    def ramp(elem, c0, c1):
        for i in range(8):
            t = i / 7.0
            lut[elem, i] = [max(1, int(c0[k] + (c1[k] - c0[k]) * t)) for k in range(3)]

    ramp(SAND,      (184, 144,  74), (250, 224, 162))
    ramp(WET_SAND,  (104,  76,  38), (156, 120,  66))
    ramp(WATER,     ( 22, 102, 218), ( 98, 196, 255))
    ramp(OIL,       ( 28,  20,  16), ( 84,  62,  42))
    ramp(GUNPOWDER, ( 36,  38,  44), (104, 108, 118))
    ramp(WOOD,      ( 78,  46,  24), (160, 108,  60))
    ramp(LAVA,      (175,  32,   8), (255, 218,  66))
    ramp(STONE,     ( 74,  78,  86), (152, 156, 164))
    ramp(ASH,       ( 98,  98, 104), (186, 186, 192))

    lut[FIRE] = [
        [145,  26,   8],
        [195,  44,  10],
        [235,  74,  14],
        [255, 118,  20],
        [255, 168,  34],
        [255, 212,  74],
        [255, 240, 148],
        [255, 252, 224],
    ]

    lut[EMBER] = [
        [ 58,  28,  20],
        [ 96,  32,  18],
        [142,  42,  16],
        [188,  58,  16],
        [226,  82,  18],
        [250, 115,  24],
        [255, 158,  42],
        [255, 204,  82],
    ]

    ramp(SMOKE, ( 78,  82,  88), (158, 162, 170))
    ramp(STEAM, (198, 218, 232), (246, 250, 255))

    return lut


class DesktopSand(BaseToy):
    name = "Desktop Sand"
    subtitle = "2px textured sand, water, oil, gunpowder, lava & glowing fire"

    def __init__(self, ctx):
        super().__init__(ctx)
        w, h = ctx.size
        # 2px cells on standard 1080p desktops; 3px on wide multi-monitor setups
        self.cell = 2 if (w * h) <= 2_500_000 else 3
        self.gw = max(4, w // self.cell)
        self.gh = max(4, h // self.cell)

        self.grid = np.zeros((self.gh, self.gw), dtype=np.uint8)
        self.meta = np.zeros((self.gh, self.gw), dtype=np.uint8)
        self.edge_mask = self._build_edge_mask(ctx.original)
        self._edge_surf = None
        self.lut = build_color_lut()
        self.sounds = create_sand_sounds()

        # Pre-allocated uint8 noise table (zero per-frame random allocations)
        self.noise = np.random.randint(0, 256, size=(self.gh + 32, self.gw + 32), dtype=np.uint8)
        self._rng_step = 0

        # Active bounding box [y0, y1, x0, x1] in grid coords (None when empty)
        self.active_box = None
        self.sparks = []

        self.tool = 1
        self.brush_radius = 12 if self.cell == 2 else 8
        self.use_edges = True
        self.show_edges = False
        self.use_glow = True
        self.show_hud = True
        self.tick = 0
        self.pouring_sfx = False
        self.boom_cooldown = 0.0
        self.sizzle_cooldown = 0.0
        self._has_water = False
        self._has_gas = False
        self._has_hot = False

        self.tool_map = {
            1: ("Sand",      SAND,      (240, 206, 130)),
            2: ("Water",     WATER,     ( 65, 175, 255)),
            3: ("Oil",       OIL,       (150, 114,  80)),
            4: ("Gunpowder", GUNPOWDER, (165, 170, 180)),
            5: ("Fire",      FIRE,      (255, 130,  30)),
            6: ("Wood",      WOOD,      (175, 120,  68)),
            7: ("Lava",      LAVA,      (255,  88,  20)),
            8: ("Eraser",    EMPTY,     (235, 240, 250)),
        }

    def _rand(self, shape):
        h, w = shape
        oy = (self.tick * 7 + self._rng_step * 13) & 31
        ox = (self.tick * 11 + self._rng_step * 17) & 31
        self._rng_step += 1
        return self.noise[oy:oy + h, ox:ox + w]

    def _build_edge_mask(self, surface):
        small = pygame.transform.smoothscale(surface, (self.gw, self.gh))
        arr = pygame.surfarray.array3d(small).transpose(1, 0, 2).astype(np.float32)
        gray = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
        gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
        gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
        mask = (gx + gy) > 42.0
        mask[:2, :] = False
        return mask

    def _get_edge_surf(self):
        if self._edge_surf is None:
            rgb = np.zeros((self.gh, self.gw, 3), dtype=np.uint8)
            rgb[self.edge_mask] = (0, 225, 255)
            small = pygame.image.frombuffer(rgb, (self.gw, self.gh), "RGB")
            surf = pygame.transform.scale(small, self.ctx.size)
            surf.set_colorkey((0, 0, 0))
            surf.set_alpha(120)
            self._edge_surf = surf
        return self._edge_surf

    def _expand_box(self, y0, y1, x0, x1):
        y0 = max(0, y0)
        y1 = min(self.gh, y1)
        x0 = max(0, x0)
        x1 = min(self.gw, x1)
        if y1 - y0 < 3:
            y1 = min(self.gh, y0 + 3)
            y0 = max(0, y1 - 3)
        if x1 - x0 < 3:
            x1 = min(self.gw, x0 + 3)
            x0 = max(0, x1 - 3)
        if self.active_box is None:
            self.active_box = [y0, y1, x0, x1]
        else:
            b = self.active_box
            b[0] = min(b[0], y0)
            b[1] = max(b[1], y1)
            b[2] = min(b[2], x0)
            b[3] = max(b[3], x1)

    def on_enter(self):
        pygame.mouse.set_visible(False)

    def on_exit(self):
        self._stop_pour()
        pygame.mouse.set_visible(True)

    def _stop_pour(self):
        if self.pouring_sfx and "pour" in self.sounds:
            self.sounds["pour"].stop()
        self.pouring_sfx = False

    def _play_sizzle(self):
        if self.sizzle_cooldown <= 0.0 and not self.ctx.muted and "sizzle" in self.sounds:
            self.sounds["sizzle"].play()
            self.sizzle_cooldown = 0.16

    def _spawn_spark(self, gx, gy, vx, vy, life, color):
        if len(self.sparks) < 240:
            self.sparks.append([
                gx * self.cell + self.cell * 0.5,
                gy * self.cell + self.cell * 0.5,
                vx, vy, life, life, color,
            ])

    def _paint_brush(self, mx, my):
        gx, gy = mx // self.cell, my // self.cell
        r = self.brush_radius
        y0, y1 = max(0, gy - r), min(self.gh, gy + r + 1)
        x0, x1 = max(0, gx - r), min(self.gw, gx + r + 1)
        if y0 >= y1 or x0 >= x1:
            return

        yy, xx = np.ogrid[y0:y1, x0:x1]
        circle = (xx - gx) ** 2 + (yy - gy) ** 2 <= r * r
        sub_g = self.grid[y0:y1, x0:x1]
        sub_m = self.meta[y0:y1, x0:x1]
        elem = self.tool_map[self.tool][1]

        if elem == EMPTY:
            sub_g[circle] = EMPTY
            sub_m[circle] = 0
            return

        if elem == WOOD:
            grain = (((yy * 29 + xx * 2) // 2) % 8) * 32
            jitter = np.random.randint(0, 32, size=sub_g.shape, dtype=np.uint8)
            sub_g[circle] = WOOD
            sub_m[circle] = np.clip(grain + jitter, 0, 255).astype(np.uint8)[circle]
            self._expand_box(y0 - 1, y1 + 1, x0 - 1, x1 + 1)
        elif elem == FIRE:
            spray = circle & (np.random.randint(0, 256, size=sub_g.shape, dtype=np.uint8) < 125)
            sub_g[spray] = FIRE
            sub_m[spray] = np.random.randint(185, 255, size=sub_g.shape, dtype=np.uint8)[spray]
            self._expand_box(y0 - 2, y1 + 2, x0 - 2, x1 + 2)
            if random.random() < 0.45:
                self._spawn_spark(
                    gx + random.randint(-r, r), gy + random.randint(-r, r),
                    random.uniform(-45, 45), random.uniform(-160, -70),
                    random.uniform(0.2, 0.45), (255, 230, 120),
                )
        else:
            thresh = 135 if elem in (SAND, GUNPOWDER) else 175
            spray = circle & (sub_g == EMPTY) & (np.random.randint(0, 256, size=sub_g.shape, dtype=np.uint8) < thresh)
            if np.any(spray):
                sub_g[spray] = elem
                if elem == SAND:
                    band = int((math.sin(self.tick * 0.08) * 0.5 + 0.5) * 125)
                    shades = np.clip(band + np.random.randint(0, 130, size=sub_g.shape), 0, 255).astype(np.uint8)
                    sub_m[spray] = shades[spray]
                else:
                    sub_m[spray] = np.random.randint(0, 256, size=sub_g.shape, dtype=np.uint8)[spray]
                self._expand_box(y0 - 1, y1 + 2, x0 - 2, x1 + 2)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.grid.fill(EMPTY)
                self.meta.fill(0)
                self.sparks.clear()
                self.active_box = None
            elif event.key == pygame.K_e:
                self.use_edges = not self.use_edges
            elif event.key == pygame.K_c:
                self.show_edges = not self.show_edges
            elif event.key == pygame.K_g:
                self.use_glow = not self.use_glow
            elif event.key == pygame.K_h:
                self.show_hud = not self.show_hud
            elif event.key == pygame.K_m:
                self.ctx.muted = not self.ctx.muted
                if self.ctx.muted:
                    self._stop_pour()
            elif event.key == pygame.K_LEFTBRACKET:
                self.brush_radius = max(4, self.brush_radius - 3)
            elif event.key == pygame.K_RIGHTBRACKET:
                self.brush_radius = min(40, self.brush_radius + 3)
            elif pygame.K_1 <= event.key <= pygame.K_8:
                self.tool = event.key - pygame.K_0
        elif event.type == pygame.MOUSEWHEEL:
            self.brush_radius = max(4, min(40, self.brush_radius + event.y * 3))

    @staticmethod
    def _neighbors_of(mask):
        adj = np.zeros_like(mask)
        adj[:-1, :] |= mask[1:, :]
        adj[1:, :] |= mask[:-1, :]
        adj[:, :-1] |= mask[:, 1:]
        adj[:, 1:] |= mask[:, :-1]
        return adj

    def _step_simulation(self):
        if self.active_box is None:
            self._has_water = False
            self._has_gas = False
            self._has_hot = False
            return

        # Expand active bounding box slightly for motion this frame
        y0, y1, x0, x1 = self.active_box
        y0 = max(0, y0 - 2)
        y1 = min(self.gh, y1 + 3)
        x0 = max(0, x0 - 4)
        x1 = min(self.gw, x1 + 4)
        if y1 - y0 < 3:
            y1 = min(self.gh, y0 + 3)
            y0 = max(0, y1 - 3)
        if x1 - x0 < 3:
            x1 = min(self.gw, x0 + 3)
            x0 = max(0, x1 - 3)

        g = self.grid[y0:y1, x0:x1]
        m = self.meta[y0:y1, x0:x1]
        edges = self.edge_mask[y0:y1, x0:x1] if self.use_edges else None

        has_ash = bool(np.any(g == ASH))
        has_wet = bool(np.any(g == WET_SAND))
        has_water = bool(np.any(g == WATER))
        has_oil = bool(np.any(g == OIL))
        has_lava = bool(np.any(g == LAVA))
        has_fire = bool(np.any(g == FIRE))
        has_ember = bool(np.any(g == EMBER))
        has_smoke_steam = bool(np.any((g == SMOKE) | (g == STEAM)))

        self._has_water = has_water
        self._has_gas = has_smoke_steam
        self._has_hot = has_fire or has_ember or has_lava

        p_order = (1, 0) if (self.tick % 2 == 0) else (0, 1)

        # 1. Gravity + density sinking
        for p in p_order:
            top_g, bot_g = g[p:-1:2], g[p + 1::2]
            top_m, bot_m = m[p:-1:2], m[p + 1::2]
            blk = edges[p + 1::2] if edges is not None else False

            heavy = (top_g == SAND) | (top_g == GUNPOWDER)
            if has_wet:
                heavy |= (top_g == WET_SAND)
            fallers = heavy
            if has_water:
                fallers = fallers | (top_g == WATER)
            if has_oil:
                fallers = fallers | (top_g == OIL)
            if has_lava:
                fallers = fallers | (top_g == LAVA)
            if has_ash:
                fallers = fallers | ((top_g == ASH) & (self._rand(top_g.shape) < 115))

            can_fall = fallers & (bot_g == EMPTY) & (~blk)
            if np.any(can_fall):
                bot_g[can_fall] = top_g[can_fall]
                bot_m[can_fall] = top_m[can_fall]
                top_g[can_fall] = EMPTY
                top_m[can_fall] = 0

            if has_water or has_oil:
                sink_src = heavy | (top_g == LAVA) if has_lava else heavy
                sink_dst = (bot_g == WATER) | (bot_g == OIL)
                can_sink = sink_src & sink_dst
                if has_water and has_oil:
                    can_sink |= (top_g == WATER) & (bot_g == OIL)
                if np.any(can_sink):
                    tg, tm = bot_g[can_sink].copy(), bot_m[can_sink].copy()
                    bot_g[can_sink], bot_m[can_sink] = top_g[can_sink], top_m[can_sink]
                    top_g[can_sink], top_m[can_sink] = tg, tm

        # 2. Diagonal slide
        dirs = (-1, 1) if (self.tick % 2 == 0) else (1, -1)
        for d in dirs:
            for p in p_order:
                if d == -1:
                    sg, sm = g[p:-1:2, 1:], m[p:-1:2, 1:]
                    dg, dm = g[p + 1::2, :-1], m[p + 1::2, :-1]
                    bel = g[p + 1::2, 1:]
                    blk_d = edges[p + 1::2, :-1] if edges is not None else False
                    blk_b = edges[p + 1::2, 1:] if edges is not None else False
                else:
                    sg, sm = g[p:-1:2, :-1], m[p:-1:2, :-1]
                    dg, dm = g[p + 1::2, 1:], m[p + 1::2, 1:]
                    bel = g[p + 1::2, :-1]
                    blk_d = edges[p + 1::2, 1:] if edges is not None else False
                    blk_b = edges[p + 1::2, :-1] if edges is not None else False

                movers = (sg == SAND) | (sg == GUNPOWDER)
                if has_water:
                    movers |= (sg == WATER)
                if has_oil:
                    movers |= (sg == OIL)
                if has_lava:
                    movers |= (sg == LAVA)
                if has_ash:
                    movers |= (sg == ASH)
                if has_wet:
                    movers |= (sg == WET_SAND) & (self._rand(sg.shape) < 72)

                can_slide = movers & ((bel != EMPTY) | blk_b) & (dg == EMPTY) & (~blk_d)
                if np.any(can_slide):
                    dg[can_slide], dm[can_slide] = sg[can_slide], sm[can_slide]
                    sg[can_slide], sm[can_slide] = EMPTY, 0

        # 3. Horizontal liquid dispersion
        if has_water or has_oil or has_lava:
            passes = 3 if has_water else (2 if has_oil else 1)
            for step_idx in range(passes):
                c_order = (0, 1) if ((self.tick + step_idx) % 2 == 0) else (1, 0)
                for c in c_order:
                    lg, lm = g[:, c:-1:2], m[:, c:-1:2]
                    rg, rm = g[:, c + 1::2], m[:, c + 1::2]
                    blk_l = edges[:, c:-1:2] if edges is not None else False
                    blk_r = edges[:, c + 1::2] if edges is not None else False

                    if step_idx == 0:
                        mov_l = (lg == WATER) | (lg == OIL) | ((lg == LAVA) if (self.tick % 2 == 0) else False)
                        mov_r = (rg == WATER) | (rg == OIL) | ((rg == LAVA) if (self.tick % 2 == 0) else False)
                    elif step_idx == 1:
                        mov_l = (lg == WATER) | (lg == OIL)
                        mov_r = (rg == WATER) | (rg == OIL)
                    else:
                        mov_l = lg == WATER
                        mov_r = rg == WATER

                    flow_r = mov_l & (rg == EMPTY) & (~blk_r)
                    flow_l = mov_r & (lg == EMPTY) & (~blk_l)
                    if np.any(flow_r):
                        rg[flow_r], rm[flow_r] = lg[flow_r], lm[flow_r]
                        lg[flow_r], lm[flow_r] = EMPTY, 0
                    if np.any(flow_l):
                        lg[flow_l], lm[flow_l] = rg[flow_l], rm[flow_l]
                        rg[flow_l], rm[flow_l] = EMPTY, 0

        # 4. Water reactions
        if has_water:
            water_mask = g == WATER
            w_adj = self._neighbors_of(water_mask)
            rn = self._rand(g.shape)

            wet = w_adj & (g == SAND) & (rn < 42)
            if np.any(wet):
                g[wet] = WET_SAND

            if has_lava:
                lava_hit = w_adj & (g == LAVA)
                if np.any(lava_hit):
                    g[lava_hit] = STONE
                    m[lava_hit] = rn[lava_hit]
                    boil = water_mask & self._neighbors_of(lava_hit)
                    g[boil] = STEAM
                    m[boil] = np.maximum(170, rn[boil])
                    self._play_sizzle()

            if has_fire or has_ember:
                ext = w_adj & ((g == FIRE) | (g == EMBER))
                if np.any(ext):
                    g[ext] = STEAM
                    m[ext] = np.maximum(165, rn[ext])
                    self._play_sizzle()

        # 5. Heat & Combustion
        blast_bounds = None
        if has_fire or has_ember or has_lava:
            heat_mask = (g == FIRE) | (g == EMBER) | (g == LAVA)
            h_adj = self._neighbors_of(heat_mask)
            rn = self._rand(g.shape)

            if has_oil:
                ign_oil = h_adj & (g == OIL) & (rn < 110)
                if np.any(ign_oil):
                    g[ign_oil] = FIRE
                    m[ign_oil] = np.maximum(200, rn[ign_oil])

            ign_wood = h_adj & (g == WOOD) & (rn < 12)
            if np.any(ign_wood):
                g[ign_wood] = EMBER
                m[ign_wood] = np.maximum(195, rn[ign_wood])

            ign_gp = h_adj & (g == GUNPOWDER)
            if np.any(ign_gp):
                ys, xs = np.nonzero(ign_gp)
                r = 14 if self.cell == 2 else 10
                for idx in range(0, len(ys), max(1, len(ys) // 6)):
                    gy_c, gx_c = y0 + int(ys[idx]), x0 + int(xs[idx])
                    by0, by1 = max(0, gy_c - r), min(self.gh, gy_c + r + 1)
                    bx0, bx1 = max(0, gx_c - r), min(self.gw, gx_c + r + 1)
                    yy, xx = np.ogrid[by0:by1, bx0:bx1]
                    blast = ((xx - gx_c) ** 2 + (yy - gy_c) ** 2 <= r * r)
                    sub_g, sub_m = self.grid[by0:by1, bx0:bx1], self.meta[by0:by1, bx0:bx1]
                    blast &= (sub_g != STONE)
                    sub_rn = self._rand(sub_g.shape)
                    sub_g[blast] = np.where(sub_rn < 185, FIRE, SMOKE)[blast]
                    sub_m[blast] = np.maximum(185, sub_rn)[blast]
                    if blast_bounds is None:
                        blast_bounds = [by0, by1, bx0, bx1]
                    else:
                        blast_bounds[0] = min(blast_bounds[0], by0)
                        blast_bounds[1] = max(blast_bounds[1], by1)
                        blast_bounds[2] = min(blast_bounds[2], bx0)
                        blast_bounds[3] = max(blast_bounds[3], bx1)
                    for _ in range(7):
                        ang = random.uniform(0, math.tau)
                        spd = random.uniform(110, 360)
                        self._spawn_spark(
                            gx_c, gy_c, math.cos(ang) * spd, math.sin(ang) * spd - 60,
                            random.uniform(0.2, 0.55),
                            random.choice([(255, 245, 160), (255, 165, 45), (255, 95, 25)]),
                        )
                if self.boom_cooldown <= 0.0 and not self.ctx.muted and "boom" in self.sounds:
                    self.sounds["boom"].play()
                    self.boom_cooldown = 0.12

        # 6. Embers -> flame & falling Ash
        if has_ember:
            ember_mask = g == EMBER
            rn = self._rand(g.shape)
            emit = ember_mask[1:, :] & (g[:-1, :] == EMPTY) & (rn[:-1, :] < 42)
            if np.any(emit):
                g[:-1, :][emit] = FIRE
                m[:-1, :][emit] = np.maximum(170, rn[:-1, :][emit])
            cool = (rn & 3) + 1
            burned = ember_mask & (m <= cool)
            alive_e = ember_mask & (~burned)
            m[alive_e] -= cool[alive_e]
            if np.any(burned):
                g[burned] = ASH
                m[burned] = rn[burned]

        if has_lava and (self.tick % 4 == 0):
            rn = self._rand(g.shape)
            churn = (g == LAVA) & (rn < 38)
            m[churn] = rn[churn]

        # 7. Fire cools -> Smoke or Empty
        if has_fire:
            fire_mask = g == FIRE
            rn = self._rand(g.shape)
            cool = (rn & 15) + 14
            dead = fire_mask & (m <= cool)
            alive_f = fire_mask & (~dead)
            m[alive_f] -= cool[alive_f]
            if np.any(dead):
                to_smoke = dead & (rn < 88)
                to_empty = dead & (~to_smoke)
                g[to_smoke] = SMOKE
                m[to_smoke] = np.maximum(120, rn[to_smoke])
                g[to_empty] = EMPTY
                m[to_empty] = 0

        # 8. Smoke & Steam fade
        if has_smoke_steam:
            gas_mask = (g == SMOKE) | (g == STEAM)
            rn = self._rand(g.shape)
            fade = (rn & 7) + 4
            gone = gas_mask & (m <= fade)
            stay = gas_mask & (~gone)
            m[stay] -= fade[stay]
            g[gone] = EMPTY
            m[gone] = 0

        # 9. Gases rise and drift
        if has_fire or has_smoke_steam:
            for p in p_order:
                bg, bm = g[p + 1::2], m[p + 1::2]
                tg, tm = g[p:-1:2], m[p:-1:2]
                rn = self._rand(bg.shape)
                rising = ((bg == FIRE) | (bg == SMOKE) | (bg == STEAM)) & (tg == EMPTY) & (rn < 160)
                if np.any(rising):
                    tg[rising], tm[rising] = bg[rising], bm[rising]
                    bg[rising], bm[rising] = EMPTY, 0

            c = self.tick % 2
            lg, lm = g[:, c:-1:2], m[:, c:-1:2]
            rg, rm = g[:, c + 1::2], m[:, c + 1::2]
            rn = self._rand(lg.shape)
            drift_r = ((lg == FIRE) | (lg == SMOKE) | (lg == STEAM)) & (rg == EMPTY) & (rn < 60)
            drift_l = ((rg == FIRE) | (rg == SMOKE) | (rg == STEAM)) & (lg == EMPTY) & (rn > 195)
            if np.any(drift_r):
                rg[drift_r], rm[drift_r] = lg[drift_r], lm[drift_r]
                lg[drift_r], lm[drift_r] = EMPTY, 0
            if np.any(drift_l):
                lg[drift_l], lm[drift_l] = rg[drift_l], rm[drift_l]
                rg[drift_l], rm[drift_l] = EMPTY, 0

        if blast_bounds is not None:
            y0 = min(y0, blast_bounds[0])
            y1 = max(y1, blast_bounds[1])
            x0 = min(x0, blast_bounds[2])
            x1 = max(x1, blast_bounds[3])

        # Periodically tighten the active bounding box around remaining particles
        if self.tick % 15 == 0:
            sub = self.grid[y0:y1, x0:x1]
            nz_y = np.flatnonzero(np.any(sub, axis=1))
            if nz_y.size == 0:
                self.active_box = None
                return
            nz_x = np.flatnonzero(np.any(sub, axis=0))
            ny0, ny1 = y0 + int(nz_y[0]), y0 + int(nz_y[-1]) + 1
            nx0, nx1 = x0 + int(nz_x[0]), x0 + int(nz_x[-1]) + 1
            y0, y1, x0, x1 = ny0, ny1, nx0, nx1
            if y1 - y0 < 3:
                y1 = min(self.gh, y0 + 3)
                y0 = max(0, y1 - 3)
            if x1 - x0 < 3:
                x1 = min(self.gw, x0 + 3)
                x0 = max(0, x1 - 3)

        self.active_box = [y0, y1, x0, x1]

    def update(self, dt):
        self.tick += 1
        self._rng_step = 0
        self.boom_cooldown = max(0.0, self.boom_cooldown - dt)
        self.sizzle_cooldown = max(0.0, self.sizzle_cooldown - dt)
        mx, my = pygame.mouse.get_pos()

        if pygame.mouse.get_pressed()[0]:
            self._paint_brush(mx, my)
            elem = self.tool_map[self.tool][1]
            if elem in (SAND, WATER, OIL, GUNPOWDER, FIRE, LAVA):
                if not self.pouring_sfx and not self.ctx.muted and "pour" in self.sounds:
                    self.sounds["pour"].play(-1)
                    self.pouring_sfx = True
            else:
                self._stop_pour()
        else:
            self._stop_pour()

        self._step_simulation()

        if self._has_water and (self.tick % 5 == 0):
            self.lut[WATER] = np.roll(self.lut[WATER], 1, axis=0)

        alive_sparks = []
        for s in self.sparks:
            s[4] -= dt
            if s[4] > 0:
                s[3] += 420 * dt
                s[0] += s[2] * dt
                s[1] += s[3] * dt
                alive_sparks.append(s)
        self.sparks = alive_sparks

    def draw(self, screen, fps):
        screen.blit(self.ctx.original, (0, 0))

        if self.show_edges and self.use_edges:
            screen.blit(self._get_edge_surf(), (0, 0))

        if self.active_box is not None:
            y0, y1, x0, x1 = self.active_box
            g_sub = self.grid[y0:y1, x0:x1]
            m_sub = self.meta[y0:y1, x0:x1]
            bh, bw = g_sub.shape

            # 3D depth shading: brighten top-exposed pixels, subtly darken buried grains
            shade = (m_sub >> 5).copy()
            matter = (g_sub >= SAND) & (g_sub <= ASH) & (g_sub != LAVA)
            if bh >= 2:
                top_lit = matter[1:, :] & (g_sub[:-1, :] == EMPTY)
                if np.any(top_lit):
                    s_top = shade[1:, :]
                    s_top[top_lit] = np.minimum(7, s_top[top_lit] + 2)
            if bh >= 3:
                buried = matter[2:, :] & matter[:-2, :]
                if np.any(buried):
                    s_bot = shade[2:, :]
                    can_dark = buried & (s_bot > 0)
                    s_bot[can_dark] -= 1

            rgb = self.lut[g_sub, shade]

            # Water surface foam highlight
            if self._has_water and bh >= 2:
                water_surface = (g_sub[1:, :] == WATER) & (g_sub[:-1, :] == EMPTY)
                if np.any(water_surface):
                    rgb[1:, :][water_surface] = (182, 232, 255)

            # Wispy stippled dissolve for fading smoke/steam
            if self._has_gas:
                gas_mask = (g_sub == SMOKE) | (g_sub == STEAM)
                dissolve = gas_mask & (self._rand(g_sub.shape) > m_sub)
                rgb[dissolve] = (0, 0, 0)

            dest_w, dest_h = bw * self.cell, bh * self.cell
            dest_pos = (x0 * self.cell, y0 * self.cell)

            sim_surf = pygame.image.frombuffer(rgb, (bw, bh), "RGB")
            scaled = pygame.transform.scale(sim_surf, (dest_w, dest_h))
            scaled.set_colorkey((0, 0, 0))
            screen.blit(scaled, dest_pos)

            # Soft additive bloom halo around Fire, Lava, and Embers
            if self.use_glow and self._has_hot and bw >= 4 and bh >= 4:
                hot = (g_sub == FIRE) | (g_sub == LAVA) | (g_sub == EMBER)
                if np.any(hot):
                    glow_rgb = np.zeros_like(rgb)
                    glow_rgb[hot] = rgb[hot] >> 1  # 50% intensity prevents harsh white clipping
                    glow_surf = pygame.image.frombuffer(glow_rgb, (bw, bh), "RGB")
                    tiny = pygame.transform.smoothscale(glow_surf, (max(1, bw // 6), max(1, bh // 6)))
                    bloom = pygame.transform.smoothscale(tiny, (dest_w, dest_h))
                    screen.blit(bloom, dest_pos, special_flags=pygame.BLEND_RGB_ADD)

        for sx, sy, vx, vy, life, max_life, col in self.sparks:
            r = 2 if (life / max_life) > 0.4 else 1
            pygame.draw.circle(screen, col, (int(sx), int(sy)), r)

        if self.show_hud:
            name = self.tool_map[self.tool][0]
            edge_tag = "ON" if self.use_edges else "OFF"
            glow_tag = "ON" if self.use_glow else "OFF"
            mute_tag = "MUTED" if self.ctx.muted else "SFX ON"
            hud_text = (
                f"[{self.tool}:{name}]  1-8:Element  Scroll/[/]:Size({self.brush_radius})  "
                f"E:Ledges({edge_tag})  C:ShowLedges  G:Glow({glow_tag})  R:Clear  M:{mute_tag}  H:Hide  TAB/ESC:Menu  [{int(fps)} FPS]"
            )
            label = self.ctx.font.render(hud_text, True, (240, 240, 240))
            bg = pygame.Surface((label.get_width() + 16, label.get_height() + 10), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 175))
            hx, hy = self.ctx.hud_origin
            screen.blit(bg, (hx, hy))
            screen.blit(label, (hx + 8, hy + 5))

        mx, my = pygame.mouse.get_pos()
        r_px = self.brush_radius * self.cell
        col = self.tool_map[self.tool][2]
        pygame.draw.circle(screen, (0, 0, 0), (mx, my), r_px, 3)
        pygame.draw.circle(screen, col, (mx, my), r_px, 2)
