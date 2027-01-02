# ui.py

import random
import pygame
from settings import WHITE, GOLD, COMBO_COLORS


class Button:
    """A 3D elevated button with warm wood/golden colors & touch-sink animations."""

    def __init__(self, text, size, center_x, center_y, width, height, font_file,
                 bg_color=(211, 84, 0),       # Vibrant Orange / Wood Top
                 bottom_color=(135, 54, 0),   # Dark Wood 3D Side/Shadow
                 hover_color=(243, 156, 18),  # Bright Golden-Yellow Touch Highlight
                 elevation=5):
        self.original_y_pos = int(center_y - height // 2)
        self.elevation = elevation
        self.dynamic_elevation = elevation
        self.pressed = False

        self.top_rect = pygame.Rect(int(center_x - width // 2), self.original_y_pos, int(width), int(height))
        self.bottom_rect = pygame.Rect(int(center_x - width // 2), self.original_y_pos, int(width), elevation)

        self.original_top_color = pygame.Color(bg_color)
        self.top_color = self.original_top_color
        self.bottom_color = pygame.Color(bottom_color)
        self.hover_color = pygame.Color(hover_color)

        self.font = pygame.font.Font(font_file, int(size))
        self.update_text(text, WHITE)

    def update_text(self, text, text_color):
        self.text_surface = self.font.render(text, True, text_color).convert_alpha()
        self.text_rect = self.text_surface.get_rect(center=self.top_rect.center)

    def reset_state(self):
        self.top_color = self.original_top_color
        self.dynamic_elevation = self.elevation
        self.pressed = False

    def draw(self, surface):
        self.top_rect.y = self.original_y_pos - self.dynamic_elevation
        self.text_rect.center = self.top_rect.center

        self.bottom_rect.midtop = self.top_rect.midtop
        self.bottom_rect.height = self.top_rect.height + self.dynamic_elevation

        pygame.draw.rect(surface, self.bottom_color, self.bottom_rect, border_radius=12)
        pygame.draw.rect(surface, self.top_color, self.top_rect, border_radius=12)
        # Warm bamboo/gold top gloss sheen
        sheen = pygame.Rect(
            self.top_rect.left + 8, self.top_rect.top + 5,
            max(1, self.top_rect.width - 16), max(4, self.top_rect.height // 3)
        )
        hi = (
            min(255, self.top_color.r + 32),
            min(255, self.top_color.g + 28),
            min(255, self.top_color.b + 18),
        )
        pygame.draw.rect(surface, hi, sheen, border_radius=8)
        pygame.draw.rect(surface, WHITE, self.top_rect, width=3, border_radius=12)
        surface.blit(self.text_surface, self.text_rect)

    def is_clicked(self, touch_x=None, touch_y=None):
        if touch_x is not None and touch_y is not None:
            if self.top_rect.collidepoint(touch_x, touch_y):
                self.reset_state()
                return True
            return False

        mouse_pos = pygame.mouse.get_pos()
        if self.top_rect.collidepoint(mouse_pos):
            if self.pressed and not pygame.mouse.get_pressed()[0]:
                self.reset_state()
                return True
        return False


class Slider:
    """A 3D elevated slider bar & coin-style knob with cached label rendering."""

    def __init__(self, x, y, width, initial_val=0.7, scale=1.0):
        self.track_height = max(14, int(24 * scale))
        self.track_elevation = max(2, int(4 * scale))
        self.bar_rect = pygame.Rect(int(x), int(y), int(width), self.track_height)
        self.bottom_bar_rect = pygame.Rect(
            int(x), int(y), int(width), self.track_height + self.track_elevation
        )

        self.val = initial_val
        self.handle_radius = max(16, int(26 * scale))
        self.handle_elevation = max(3, int(6 * scale))
        self.handle_x = int(self.bar_rect.x + (self.bar_rect.width * self.val))
        self.handle_y = self.bar_rect.centery
        self.is_dragging = False
        self.label_offset_y = max(48, int(72 * scale))

        self.track_top_color = (135, 54, 0)
        self.track_bottom_color = (60, 25, 0)
        self.knob_top_color = (211, 84, 0)
        self.knob_bottom_color = (135, 54, 0)
        self.knob_active_color = (243, 156, 18)

        self._cached_pct = None
        self._cached_label = None
        self._cached_label_rect = None

    def draw(self, surface, font_obj):
        pygame.draw.rect(surface, self.track_bottom_color, self.bottom_bar_rect, border_radius=12)
        pygame.draw.rect(surface, self.track_top_color, self.bar_rect, border_radius=12)
        pygame.draw.rect(surface, WHITE, self.bar_rect, width=3, border_radius=12)

        fill_width = max(0, self.handle_x - self.bar_rect.x)
        if fill_width > 0:
            fill_rect = pygame.Rect(self.bar_rect.x, self.bar_rect.y, fill_width, self.bar_rect.height)
            pygame.draw.rect(surface, GOLD, fill_rect, border_radius=12)
            pygame.draw.rect(surface, WHITE, fill_rect, width=2, border_radius=12)

        current_elevation = 0 if self.is_dragging else self.handle_elevation
        knob_y = self.handle_y - current_elevation
        knob_color = self.knob_active_color if self.is_dragging else self.knob_top_color

        pygame.draw.circle(surface, self.knob_bottom_color, (self.handle_x, self.handle_y), self.handle_radius)
        pygame.draw.circle(surface, knob_color, (self.handle_x, knob_y), self.handle_radius)
        pygame.draw.circle(surface, WHITE, (self.handle_x, knob_y), self.handle_radius, width=3)

        pct = int(self.val * 100)
        if pct != self._cached_pct or self._cached_label is None:
            self._cached_pct = pct
            self._cached_label = font_obj.render(f"VOLUME: {pct}%", True, WHITE).convert_alpha()
            self._cached_label_rect = self._cached_label.get_rect(
                midbottom=(self.bar_rect.centerx, self.bar_rect.top - self.label_offset_y // 2)
            )
        surface.blit(self._cached_label, self._cached_label_rect)

    def update_touch(self, touch_x, touch_y, state_down):
        if state_down:
            hit_pad = self.handle_radius + 32
            knob_dist_sq = (touch_x - self.handle_x) ** 2 + (touch_y - self.handle_y) ** 2
            on_bar = self.bar_rect.inflate(40, 60).collidepoint(touch_x, touch_y)
            if knob_dist_sq <= hit_pad ** 2 or on_bar:
                self.is_dragging = True
        else:
            self.is_dragging = False

        if self.is_dragging:
            self.handle_x = max(self.bar_rect.x, min(touch_x, self.bar_rect.x + self.bar_rect.width))
            self.val = (self.handle_x - self.bar_rect.x) / float(self.bar_rect.width)
            return True
        return False


class ComboText:
    """Floating text that flashes on screen when a combo is achieved (pre-rendered surfaces)."""

    def __init__(self, x, y, count, font_obj):
        self.x = x
        self.y = y
        self.count = count
        self.chosen_color = random.choice(COMBO_COLORS)
        text_str = f"COMBO x{count}! (+{count})"
        self.surface = font_obj.render(text_str, True, self.chosen_color).convert_alpha()
        self.shadow_surface = font_obj.render(text_str, True, (74, 42, 20)).convert_alpha()
        self.life = 30
        self.max_life = 30

    def update(self):
        self.y -= 1.5
        self.life -= 1

    def draw(self, surface):
        if self.life > 0:
            alpha = int((self.life / self.max_life) * 255)
            self.shadow_surface.set_alpha(alpha)
            self.surface.set_alpha(alpha)
            ix, iy = int(self.x), int(self.y)
            surface.blit(self.shadow_surface, (ix + 3, iy + 3))
            surface.blit(self.surface, (ix, iy))
