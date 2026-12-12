from datetime import datetime
import math
import os
import random
import sys
import pygame
from core import AppContext, FONT_STACK, SAMPLE_RATE, build_sound, capture_desktop, enable_dpi_awareness
from toys import TOY_CLASSES

# Calm, muted pastel accents (one per toy)
TOY_ACCENTS = [
    (204, 134, 126),  # Dusty terracotta
    (214, 186, 132),  # Warm sand
    (138, 174, 198),  # Misty slate blue
    (152, 188, 160),  # Soft sage
    (168, 152, 196),  # Muted lavender
    (184, 168, 126),  # Earthy olive
    (132, 180, 178),  # Seafoam teal
    (136, 184, 214),  # Soft rain sky
]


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
    """Pre-compute a soft blurred desktop backdrop once at startup (zero per-frame cost)."""
    w, h = surface.get_size()
    small = pygame.transform.smoothscale(surface, (max(1, w // 14), max(1, h // 14)))
    blurred = pygame.transform.smoothscale(small, (w, h)).convert()
    veil = pygame.Surface((w, h), pygame.SRCALPHA)
    veil.fill((16, 20, 22, 135))
    blurred.blit(veil, (0, 0))
    return blurred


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
    panel_w = min(760, primary_rect.width - 48)
    header_h = 104
    footer_h = 52
    card_gap = 9
    max_panel_h = primary_rect.height - 44
    avail_for_cards = max_panel_h - header_h - footer_h
    card_h = min(64, max(50, (avail_for_cards + card_gap) // max(1, count) - card_gap))
    panel_h = header_h + count * (card_h + card_gap) - card_gap + footer_h

    panel = pygame.Rect(0, 0, panel_w, panel_h)
    panel.center = primary_rect.center

    cards = []
    for i in range(count):
        r = pygame.Rect(
            panel.x + 28,
            panel.y + header_h + i * (card_h + card_gap),
            panel_w - 56,
            card_h,
        )
        cards.append(r)
    return panel, cards


def create_ambient_motes(primary_rect, count=22):
    motes = []
    for _ in range(count):
        motes.append([
            random.uniform(primary_rect.left, primary_rect.right),
            random.uniform(primary_rect.top, primary_rect.bottom),
            random.uniform(-8, 8),
            random.uniform(-16, -5),
            random.uniform(3, 9),
            random.uniform(0, math.tau),
            random.choice([(235, 232, 222), (168, 202, 182), (174, 196, 212)]),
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

    # Larger, clean sans-serif typography for the launcher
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

    # Pre-render soft drop shadow & frosted card panel
    shadow_surf = pygame.Surface((panel_rect.w + 40, panel_rect.h + 40), pygame.SRCALPHA)
    pygame.draw.rect(shadow_surf, (8, 10, 12, 95), shadow_surf.get_rect(), border_radius=28)

    panel_surf = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel_surf, (24, 29, 32, 224), panel_surf.get_rect(), border_radius=22)
    pygame.draw.rect(panel_surf, (145, 165, 158, 72), panel_surf.get_rect(), width=1, border_radius=22)

    max_text_w = card_rects[0].w - 96
    card_labels = []
    for idx, toy_cls in enumerate(TOY_CLASSES):
        t_surf = f_card_title.render(toy_cls.name, True, (240, 238, 232))
        clean_sub = truncate_text(f_card_sub, toy_cls.subtitle, max_text_w)
        s_surf = f_card_sub.render(clean_sub, True, (166, 178, 174))
        b_surf = f_badge.render(str(idx + 1), True, (22, 26, 28))
        card_labels.append((t_surf, s_surf, b_surf))

    title_surf = f_title.render("Desktop Toys", True, (244, 241, 234))
    tagline_surf = f_tagline.render("Select a calm sandbox to unwind   •   60 FPS", True, (158, 174, 168))
    footer_txt = truncate_text(
        f_footer,
        f"Click or press 1–{len(TOY_CLASSES)} to play   •   F12: Snapshot   •   Tab / Esc returns here   •   Esc quits",
        panel_rect.w - 48,
    )
    footer_surf = f_footer.render(footer_txt, True, (142, 156, 152))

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

            mote_layer = pygame.Surface(primary_rect.size, pygame.SRCALPHA)
            for m in motes:
                m[0] += (m[2] + math.sin(elapsed * 0.7 + m[5]) * 6.0) * dt
                m[1] += m[3] * dt
                if m[1] < primary_rect.top - 12:
                    m[1] = primary_rect.bottom + 12
                    m[0] = random.uniform(primary_rect.left, primary_rect.right)
                if m[0] < primary_rect.left - 12:
                    m[0] = primary_rect.right + 12
                elif m[0] > primary_rect.right + 12:
                    m[0] = primary_rect.left - 12

                alpha = int(22 + 16 * math.sin(elapsed * 1.1 + m[5]))
                rx = int(m[0] - primary_rect.left)
                ry = int(m[1] - primary_rect.top)
                pygame.draw.circle(mote_layer, (*m[6], alpha), (rx, ry), int(m[4]))
            screen.blit(mote_layer, primary_rect.topleft)

            screen.blit(shadow_surf, (panel_rect.x - 20, panel_rect.y - 14))
            screen.blit(panel_surf, panel_rect.topleft)

            screen.blit(title_surf, (panel_rect.x + 30, panel_rect.y + 18))
            screen.blit(tagline_surf, (panel_rect.x + 31, panel_rect.y + 60))
            pygame.draw.line(
                screen, (72, 86, 84),
                (panel_rect.x + 28, panel_rect.y + 89),
                (panel_rect.right - 28, panel_rect.y + 89), 1,
            )

            mx, my = pygame.mouse.get_pos()
            smooth = min(1.0, dt * 11.0)
            for idx, rect in enumerate(card_rects):
                target_h = 1.0 if rect.collidepoint((mx, my)) else 0.0
                hover_t[idx] += (target_h - hover_t[idx]) * smooth
                ht = hover_t[idx]

                accent = TOY_ACCENTS[idx % len(TOY_ACCENTS)]
                bg_col = lerp_color((32, 38, 42), (44, 54, 56), ht)
                border_col = lerp_color((56, 66, 68), accent, ht * 0.85)

                draw_rect = rect.move(int(round(ht * 3)), 0)
                pygame.draw.rect(screen, bg_col, draw_rect, border_radius=13)
                pygame.draw.rect(screen, border_col, draw_rect, width=1, border_radius=13)

                badge_rect = pygame.Rect(draw_rect.x + 15, draw_rect.centery - 17, 34, 34)
                badge_col = lerp_color(lerp_color(accent, (60, 70, 72), 0.35), accent, ht)
                pygame.draw.rect(screen, badge_col, badge_rect, border_radius=10)

                t_surf, s_surf, b_surf = card_labels[idx]
                screen.blit(b_surf, b_surf.get_rect(center=badge_rect.center))
                top_pad = max(6, (draw_rect.h - 46) // 2)
                screen.blit(t_surf, (draw_rect.x + 64, draw_rect.y + top_pad))
                screen.blit(s_surf, (draw_rect.x + 64, draw_rect.y + top_pad + 26))

                if ht > 0.05:
                    cx = draw_rect.right - 22
                    cy = draw_rect.centery
                    chev_col = lerp_color((60, 70, 72), accent, ht)
                    pygame.draw.lines(screen, chev_col, False, [(cx - 5, cy - 6), (cx + 2, cy), (cx - 5, cy + 6)], 2)

            screen.blit(footer_surf, footer_surf.get_rect(centerx=panel_rect.centerx, bottom=panel_rect.bottom - 16))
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
            lbl = ctx.hud_font.render(toast_text, True, (240, 238, 232))
            pw, ph = lbl.get_width() + 32, lbl.get_height() + 18
            pill = pygame.Surface((pw, ph), pygame.SRCALPHA)
            pygame.draw.rect(pill, (24, 29, 32, int(220 * alpha_mul)), pill.get_rect(), border_radius=14)
            pygame.draw.rect(pill, (152, 188, 160, int(130 * alpha_mul)), pill.get_rect(), width=1, border_radius=14)
            lbl.set_alpha(int(255 * alpha_mul))
            pill.blit(lbl, (16, 9))
            screen.blit(pill, pill.get_rect(centerx=primary_rect.centerx, bottom=primary_rect.bottom - 26))

        pygame.display.flip()

    if active_toy is not None:
        active_toy.on_exit()
    pygame.quit()


if __name__ == "__main__":
    main()
