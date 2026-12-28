# entities.py

import random
import pygame


class Fruit:
    """Represents an individual sliceable entity (fruit or bomb) in the game."""

    def __init__(self, name, screen_width, screen_height, sprites, size=120):
        self.name = name
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.size = size
        self.whole_image, self.sliced_image = sprites[name]
        self.image = self.whole_image
        self.wait_frames = 0
        self.reset()

    def reset(self, score=0):
        margin = max(20, int(self.screen_width * 0.08))
        max_x = max(margin + 1, self.screen_width - self.size - margin)
        self.x = random.randint(margin, max_x)
        self.y = self.screen_height + self.size

        difficulty_multiplier = min(2.0, 1.0 + (score / 50.0))
        vx_scale = self.screen_width / 1080.0
        self.speed_x = random.uniform(-4.0, 4.0) * vx_scale * random.uniform(1.0, difficulty_multiplier)

        low_vy = int(-self.screen_height * 0.046)
        high_vy = int(-self.screen_height * 0.036)
        base_speed_y = random.randint(low_vy, high_vy)
        self.speed_y = base_speed_y * difficulty_multiplier

        self.t = 0
        self.hit = False
        self.image = self.whole_image

        throw_gate = max(0.40, 0.65 - (score / 200.0))
        self.throw = random.random() >= throw_gate
        if self.throw:
            self.wait_frames = 0
        else:
            # Cooldown so we don't re-roll or reset every single frame
            self.wait_frames = random.randint(12, 45)

        self.gravity_modifier = (self.screen_height / 2240.0) * 0.35 * difficulty_multiplier

    def update(self, score=0):
        if self.throw:
            self.x += self.speed_x
            self.y += self.speed_y
            self.speed_y += self.gravity_modifier * self.t
            self.t += 1

            if self.y > self.screen_height + self.size * 2:
                self.reset(score)
        else:
            if self.wait_frames > 0:
                self.wait_frames -= 1
            else:
                self.reset(score)

    def check_collision(self, touch_x, touch_y):
        if not self.hit and self.throw:
            pad = int(self.size * 0.12)
            if (self.x - pad <= touch_x <= self.x + self.size + pad) and (
                self.y - pad <= touch_y <= self.y + self.size + pad
            ):
                self.hit = True
                self.speed_x += 3.0 * (self.screen_width / 1080.0)
                self.image = self.sliced_image
                return True
        return False

    def draw(self, surface):
        if self.throw and self.y <= self.screen_height + self.size:
            surface.blit(self.image, (int(self.x), int(self.y)))


class Particle:
    """A lightweight juice particle drawn directly without per-frame Surface allocation."""

    __slots__ = ('x', 'y', 'color', 'speed_x', 'speed_y', 'max_life', 'life', 'size')

    def __init__(self, x, y, color, scale=1.0):
        self.x = x
        self.y = y
        self.color = color
        self.speed_x = random.uniform(-12, 12) * scale
        self.speed_y = random.uniform(-18, -6) * scale
        self.max_life = random.randint(16, 28)
        self.life = self.max_life
        self.size = max(3, int(random.randint(6, 12) * scale))

    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.speed_y += 0.55
        self.life -= 1

    def draw(self, surface):
        if self.life > 0:
            radius = max(1, int(self.size * (self.life / self.max_life)))
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), radius)
