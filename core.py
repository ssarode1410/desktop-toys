import array
import sys
import mss
import pygame

SAMPLE_RATE = 22050
FONT_STACK = "segoeui,ubuntu,cantarell,notosans,dejavusans,arial"


def enable_dpi_awareness():
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()


def capture_desktop(primary_only=False):
    with mss.mss() as sct:
        primary = sct.monitors[1]
        target = primary if primary_only else sct.monitors[0]
        raw = sct.grab(target)
        primary_rect = pygame.Rect(
            primary["left"] - target["left"],
            primary["top"] - target["top"],
            primary["width"],
            primary["height"],
        )
        monitor_count = len(sct.monitors) - 1
        return target, raw.rgb, raw.size, primary_rect, monitor_count


def build_sound(samples):
    buf = array.array("h", (max(-32767, min(32767, int(s * 32767))) for s in samples))
    return pygame.mixer.Sound(buffer=buf)


class AppContext:
    def __init__(self, screen, original, size, primary_rect, monitor_count, primary_only):
        self.screen = screen
        self.original = original
        self.size = size
        self.primary_rect = primary_rect
        self.hud_origin = (primary_rect.x + 14, primary_rect.y + 14)
        self.monitor_count = monitor_count
        self.primary_only = primary_only
        self.muted = False
        self.active_accent = (152, 188, 160)

        self.font = pygame.font.SysFont("consolas", 15, bold=True)
        self.hud_font = pygame.font.SysFont(FONT_STACK, 14)
        self.title_font = pygame.font.SysFont("consolas", 24, bold=True)
        self.sub_font = pygame.font.SysFont("consolas", 14)

        self._hud_cache_key = None
        self._hud_cache_surf = None

    def draw_hud(self, screen, text, accent=None):
        """Render a calm frosted-glass pill HUD in the primary monitor's top-left."""
        col = accent if accent is not None else self.active_accent
        key = (text, col)
        if key != self._hud_cache_key:
            clean = text.replace("  ", "   •   ")
            label = self.hud_font.render(clean, True, (238, 236, 230))
            pad_x, pad_y = 14, 8
            dot_space = 16
            w = label.get_width() + pad_x * 2 + dot_space
            h = label.get_height() + pad_y * 2

            pill = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(pill, (24, 29, 32, 212), pill.get_rect(), border_radius=12)
            pygame.draw.rect(pill, (145, 165, 158, 78), pill.get_rect(), width=1, border_radius=12)
            pygame.draw.circle(pill, col, (pad_x + 4, h // 2), 4)
            pill.blit(label, (pad_x + dot_space, pad_y))

            self._hud_cache_key = key
            self._hud_cache_surf = pill

        screen.blit(self._hud_cache_surf, self.hud_origin)


class BaseToy:
    name = "Unnamed Toy"
    subtitle = ""

    def __init__(self, ctx: AppContext):
        self.ctx = ctx

    def on_enter(self):
        pass

    def on_exit(self):
        pygame.mouse.set_visible(True)

    def handle_event(self, event):
        pass

    def update(self, dt: float):
        pass

    def draw(self, screen: pygame.Surface, fps: float):
        pass
