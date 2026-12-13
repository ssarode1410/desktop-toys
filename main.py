from datetime import datetime
import math
import os
import random
import sys
import pygame
from core import AppContext, FONT_STACK, SAMPLE_RATE, build_sound, capture_desktop, enable_dpi_awareness
from toys import TOY_CLASSES

# Relaxing, softly vibrant pastel accents (one per toy)
TOY_ACCENTS = [
    (242, 126, 122),  # Coral rose      (Destroyer)
    (245, 198, 108),  # Warm honey      (Sand)
    (120, 186, 242),  # Sky blue        (Ragdoll)
    (134, 214, 158),  # Meadow mint     (Sheep)
    (186, 146, 245),  # Soft violet     (Glitch)
    (216, 194, 118),  # Sunlit ochre    (Ants)
    (108, 208, 202),  # Seafoam teal    (Wrecking Ball)
    (118, 196, 238),  # Raindrop azure  (Rain)
    (248, 158, 116),  # Sunset peach    (Fireworks)
    (116, 232, 206),  # Aurora aqua     (Fluid Paint)
]

# Short 2–3 word menu taglines (falls back to toy_cls.subtitle if a new toy is added)
SHORT_TAGLINES = {
    "Desktop Destroyer": "Smash & Wreck",
    "Desktop Sand": "Falling Elements",
    "Desktop Ragdoll": "Fling & Pin",
    "Desktop Sheep": "Fluffy Pets",
    "Desktop Glitch & Melt": "Melt & Warp",
    "Desktop Ant Colony": "Swarm Trails",
    "Desktop Wrecking Ball": "Chain & Smash",
    "Desktop Rain & Ripples": "Cozy Ripples",
    "Desktop Fireworks": "Night Sky",
    "Desktop Fluid Paint": "Neon Swirls",
}


def make_shutter_sound():
    if not pygame.mixer.get_init():
        return None
    n = int(SAMPLE_RATE * 0.11)
    samples = []
    for i in range(n):
        t = i / SAMPLE_RATE
        c1 = random.uniform(-1, 1) * math.exp(-t * 140.0) * 0.55
        c2 = random.uniform(-1, 1) * math.exp(-((t - 0.042) * 160.0) ** 2) * 0.45
        samples.append(c1 + c2)
    return build_sound(samples)


def get_snapshot_dir():
    home = os.path.expanduser("~")
    for folder in ("Pictures", "Desktop"):
        candidate = os.path.join(home, folder)
        if os.path.isdir(candidate):
            out = os.path.join(candidate, "DesktopToys")
            os.makedirs(out, exist_ok=True)
            return out
    out = os.path.join(os.getcwd(), "snapshots")
    os.makedirs(out, exist_ok=True)
    return out


def make_frosted_backdrop(surface):
    """Pre-compute a soft blurred desktop backdrop with a gentle twilight-aurora wash."""
    w, h = surface.get_size()
    small = pygame.transform.smoothscale(surface, (max(1, w // 14), max(1, h // 14)))
    blurred = pygame.transform.smoothscale(small, (w, h)).convert()

    veil = pygame.Surface((w, h), pygame.SRCALPHA)
    veil.fill((16, 20, 28, 145))
    blurred.blit(veil, (0, 0))

    # Subtle pastel aurora glows in corners (rendered once at startup)
    glow = pygame.Surface((max(2, w // 8), max(2, h // 8)), pygame.SRCALPHA)
    gw, gh = glow.get_size()
    pygame.draw.circle(glow, (110, 185, 235, 36), (int(gw * 0.18), int(gh * 0.22)), int(gw * 0.34))
    pygame.draw.circle(glow, (190, 140, 235, 32), (int(gw * 0.84), int(gh * 0.28)), int(gw * 0.32))
    pygame.draw.circle(glow, (115, 215, 185, 28), (int(gw * 0.52), int(gh * 0.86)), int(gw * 0.36))
    blurred.blit(pygame.transform.smoothscale(glow, (w, h)), (0, 0))
    return blurred


def make_bokeh_sprite(radius, color):
    """Pre-render a soft multi-ring glowing bokeh circle."""
    r = max(4, int(radius))
    sz = r * 2 + 4
    surf = pygame.Surface((sz, sz), pygame.SRCALPHA)
    c = sz // 2
    pygame.draw.circle(surf, (*color, 18), (c, c), r)
    pygame.draw.circle(surf, (*color, 34), (c, c), int(r * 0.68))
    pygame.draw.circle(surf, (*color, 55), (c, c), max(2, int(r * 0.36)))
    return surf


def truncate_text(font, text, max_width):
    if font.size(text)[0] <= max_width:
        return text
    ellipsis = "..."
    while text and font.size(text + ellipsis)[0] > max_width:
        text = text[:-1]
    return text.rstrip() + ellipsis


def lerp_color(c1, c2, t):
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def build_launcher_layout(primary_rect, count):
    cols = 2 if count > 6 else 1
    rows = math.ceil(count / cols)
    panel_w = min(840 if cols == 2 else 640, primary_rect.width - 48)
    header_h = 104
    footer_h = 54
    gap_x, gap_y = 16, 13
    card_h = min(76, max(60, (primary_rect.height - 72 - header_h - footer_h + gap_y) // rows - gap_y))
    panel_h = header_h + rows * (card_h + gap_y) - gap_y + footer_h

    panel = pygame.Rect(0, 0, panel_w, panel_h)
    panel.center = primary_rect.center

    inner_w = panel_w - 60 - gap_x * (cols - 1)
    card_w = inner_w // cols
    cards = []
    for i in range(count):
        col = i % cols
        row = i // cols
        r = pygame.Rect(
            panel.x + 30 + col * (card_w + gap_x),
            panel.y + header_h + row * (card_h + gap_y),
            card_w,
            card_h,
        )
        cards.append(r)
    return panel, cards


def create_ambient_motes(primary_rect, count=24):
    motes = []
    bokeh_colors = [
        (134, 214, 185),
        (136, 194, 245),
        (206, 164, 245),
        (248, 206, 146),
        (244, 162, 178),
    ]
    for _ in range(count):
        rad = random.randint(6, 15)
        col = random.choice(bokeh_colors)
        motes.append([
            random.uniform(primary_rect.left, primary_rect.right),
            random.uniform(primary_rect.top, primary_rect.bottom),
            random.uniform(-7, 7),
            random.uniform(-14, -4),
            random.uniform(0, math.tau),
            make_bokeh_sprite(rad, col),
        ])
    return motes


def main():
    enable_dpi_awareness()
    primary_only = "--primary" in sys.argv
    target, rgb_bytes, size, primary_rect, monitor_count = capture_desktop(primary_only)

    os.environ["SDL_VIDEO_WINDOW_POS"] = f"{target['left']},{target['top']}"

    pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 512)
    pygame.init()
    screen = pygame.display.set_mode(size, pygame.NOFRAME)
    pygame.display.set_caption("Desktop Toys")

    original = pygame.image.frombuffer(rgb_bytes, size, "RGB").convert()
    frosted_bg = make_frosted_backdrop(original)
    ctx = AppContext(screen, original, size, primary_rect, monitor_count, primary_only)
    shutter_sfx = make_shutter_sound()
    clock = pygame.time.Clock()

    f_title = pygame.font.SysFont(FONT_STACK, 34, bold=True)
    f_tagline = pygame.font.SysFont(FONT_STACK, 16)
    f_card_title = pygame.font.SysFont(FONT_STACK, 20, bold=True)
    f_card_sub = pygame.font.SysFont(FONT_STACK, 15)
    f_badge = pygame.font.SysFont(FONT_STACK, 17, bold=True)
    f_footer = pygame.font.SysFont(FONT_STACK, 14)

    instances = {}
    active_toy = None
    panel_rect, card_rects = build_launcher_layout(primary_rect, len(TOY_CLASSES))
    hover_t = [0.0] * len(TOY_CLASSES)
    motes = create_ambient_motes(primary_rect)
    elapsed = 0.0

    # Snapshot feedback state
    snapshot_requested = False
    snap_flash = 0.0
    toast_text = ""
    toast_timer = 0.0

    # Pre-render soft drop shadow & frosted glass panel
    shadow_surf = pygame.Surface((panel_rect.w + 44, panel_rect.h + 44), pygame.SRCALPHA)
    pygame.draw.rect(shadow_surf, (6, 8, 14, 105), shadow_surf.get_rect(), border_radius=30)

    panel_surf = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel_surf, (22, 26, 34, 224), panel_surf.get_rect(), border_radius=24)
    pygame.draw.rect(panel_surf, (170, 195, 215, 62), panel_surf.get_rect(), width=1, border_radius=24)

    # Subtle colorful header accent strip inside the panel
    strip_w = panel_rect.w - 60
    seg_colors = [(120, 196, 238), (134, 214, 176), (245, 198, 108), (242, 136, 152), (186, 146, 245)]
    seg_w = strip_w // len(seg_colors)
    for i, col in enumerate(seg_colors):
        rx = 30 + i * seg_w
        rw = strip_w - i * seg_w if i == len(seg_colors) - 1 else seg_w + 1
        pygame.draw.rect(panel_surf, (*col, 130), (rx, 88, rw, 2))

    max_text_w = card_rects[0].w - 102
    card_labels = []
    for idx, toy_cls in enumerate(TOY_CLASSES):
        accent = TOY_ACCENTS[idx % len(TOY_ACCENTS)]
        short_sub = SHORT_TAGLINES.get(toy_cls.name, toy_cls.subtitle)
        t_surf = f_card_title.render(toy_cls.name, True, (245, 246, 250))
        sub_col = lerp_color((192, 202, 212), accent, 0.55)
        s_surf = f_card_sub.render(truncate_text(f_card_sub, short_sub, max_text_w), True, sub_col)
        b_surf = f_badge.render("0" if idx == 9 else str(idx + 1), True, (20, 24, 30))
        card_labels.append((t_surf, s_surf, b_surf))

    title_surf = f_title.render("Desktop Toys", True, (248, 248, 252))
    tagline_surf = f_tagline.render("Pick a sandbox & unwind   •   60 FPS", True, (172, 192, 206))
    footer_txt = truncate_text(
        f_footer,
        "Click or press 1–9, 0 to play   •   F12: Snapshot   •   Tab / Esc returns here   •   Esc quits",
        panel_rect.w - 56,
    )
    footer_surf = f_footer.render(footer_txt, True, (152, 168, 182))

    def launch_toy(idx):
        nonlocal active_toy
        if idx < 0 or idx >= len(TOY_CLASSES):
            return
        ctx.active_accent = TOY_ACCENTS[idx % len(TOY_ACCENTS)]
        if idx not in instances:
            instances[idx] = TOY_CLASSES[idx](ctx)
        active_toy = instances[idx]
        active_toy.on_enter()

    def return_to_launcher():
        nonlocal active_toy
        if active_toy is not None:
            active_toy.on_exit()
            active_toy = None

    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, 0.05)
        fps = clock.get_fps()
        elapsed += dt
        snap_flash = max(0.0, snap_flash - dt)
        toast_timer = max(0.0, toast_timer - dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F12:
                snapshot_requested = True
            elif active_toy is None:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif pygame.K_1 <= event.key <= pygame.K_9:
                        launch_toy(event.key - pygame.K_1)
                    elif event.key == pygame.K_0:
                        launch_toy(9)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for idx, rect in enumerate(card_rects):
                        if rect.collidepoint(event.pos):
                            launch_toy(idx)
                            break
            else:
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_TAB):
                    return_to_launcher()
                else:
                    active_toy.handle_event(event)

        if active_toy is None:
            screen.blit(frosted_bg, (0, 0))

            # Floating pastel bokeh motes
            for m in motes:
                m[0] += (m[2] + math.sin(elapsed * 0.65 + m[4]) * 6.0) * dt
                m[1] += m[3] * dt
                if m[1] < primary_rect.top - 24:
                    m[1] = primary_rect.bottom + 24
                    m[0] = random.uniform(primary_rect.left, primary_rect.right)
                if m[0] < primary_rect.left - 24:
                    m[0] = primary_rect.right + 24
                elif m[0] > primary_rect.right + 24:
                    m[0] = primary_rect.left - 24
                sprite = m[5]
                screen.blit(sprite, (int(m[0]) - sprite.get_width() // 2, int(m[1]) - sprite.get_height() // 2))

            screen.blit(shadow_surf, (panel_rect.x - 22, panel_rect.y - 16))
            screen.blit(panel_surf, panel_rect.topleft)

            screen.blit(title_surf, (panel_rect.x + 32, panel_rect.y + 18))
            screen.blit(tagline_surf, (panel_rect.x + 33, panel_rect.y + 58))

            mx, my = pygame.mouse.get_pos()
            smooth = min(1.0, dt * 11.0)
            for idx, rect in enumerate(card_rects):
                target_h = 1.0 if rect.collidepoint((mx, my)) else 0.0
                hover_t[idx] += (target_h - hover_t[idx]) * smooth
                ht = hover_t[idx]

                accent = TOY_ACCENTS[idx % len(TOY_ACCENTS)]
                # Softly tinted dark-pastel card that blooms gently on hover
                base_bg = lerp_color((31, 36, 46), accent, 0.09)
                hover_bg = lerp_color((40, 46, 58), accent, 0.24)
                bg_col = lerp_color(base_bg, hover_bg, ht)

                base_border = lerp_color((56, 64, 78), accent, 0.32)
                border_col = lerp_color(base_border, accent, ht * 0.9)

                draw_rect = rect.move(0, -int(round(ht * 2)))
                pygame.draw.rect(screen, bg_col, draw_rect, border_radius=15)
                pygame.draw.rect(screen, border_col, draw_rect, width=1, border_radius=15)

                # Soft pastel accent bar on left edge
                bar_h = int(draw_rect.h * (0.48 + 0.18 * ht))
                bar_rect = pygame.Rect(draw_rect.x + 6, draw_rect.centery - bar_h // 2, 4, bar_h)
                pygame.draw.rect(screen, accent, bar_rect, border_radius=3)

                # Pastel numbered badge
                badge_rect = pygame.Rect(draw_rect.x + 20, draw_rect.centery - 18, 36, 36)
                badge_col = lerp_color(lerp_color(accent, (245, 248, 252), 0.12), accent, ht)
                pygame.draw.rect(screen, badge_col, badge_rect, border_radius=11)

                t_surf, s_surf, b_surf = card_labels[idx]
                screen.blit(b_surf, b_surf.get_rect(center=badge_rect.center))
                top_pad = max(8, (draw_rect.h - 46) // 2)
                screen.blit(t_surf, (draw_rect.x + 70, draw_rect.y + top_pad))
                screen.blit(s_surf, (draw_rect.x + 70, draw_rect.y + top_pad + 25))

                if ht > 0.05:
                    cx = draw_rect.right - 20
                    cy = draw_rect.centery
                    chev_col = lerp_color(base_border, accent, ht)
                    pygame.draw.lines(screen, chev_col, False, [(cx - 5, cy - 6), (cx + 2, cy), (cx - 5, cy + 6)], 2)

            screen.blit(footer_surf, footer_surf.get_rect(centerx=panel_rect.centerx, bottom=panel_rect.bottom - 17))
        else:
            active_toy.update(dt)
            active_toy.draw(screen, fps)

        # Save clean snapshot before drawing flash/toast overlays
        if snapshot_requested:
            snapshot_requested = False
            try:
                out_dir = get_snapshot_dir()
                fname = f"DesktopToys_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                full_path = os.path.join(out_dir, fname)
                pygame.image.save(screen, full_path)
                if not ctx.muted and shutter_sfx is not None:
                    shutter_sfx.play()
                snap_flash = 0.16
                toast_text = f"Snapshot saved  •  {os.path.basename(os.path.dirname(full_path))}/{fname}"
                toast_timer = 2.6
            except Exception as exc:
                toast_text = f"Snapshot failed: {exc}"
                toast_timer = 2.6

        # Camera shutter flash
        if snap_flash > 0.0:
            flash = pygame.Surface(size, pygame.SRCALPHA)
            flash.fill((245, 248, 250, int(135 * (snap_flash / 0.16))))
            screen.blit(flash, (0, 0))

        # Frosted bottom-center toast notification
        if toast_timer > 0.0 and toast_text:
            alpha_mul = min(1.0, toast_timer / 0.4)
            lbl = ctx.hud_font.render(toast_text, True, (244, 246, 250))
            pw, ph = lbl.get_width() + 32, lbl.get_height() + 18
            pill = pygame.Surface((pw, ph), pygame.SRCALPHA)
            pygame.draw.rect(pill, (22, 26, 34, int(224 * alpha_mul)), pill.get_rect(), border_radius=14)
            pygame.draw.rect(pill, (134, 214, 176, int(150 * alpha_mul)), pill.get_rect(), width=1, border_radius=14)
            lbl.set_alpha(int(255 * alpha_mul))
            pill.blit(lbl, (16, 9))
            screen.blit(pill, pill.get_rect(centerx=primary_rect.centerx, bottom=primary_rect.bottom - 26))

        pygame.display.flip()

    if active_toy is not None:
        active_toy.on_exit()
    pygame.quit()


if __name__ == "__main__":
    main()
