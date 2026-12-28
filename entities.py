# entities.py

import math
import random
import pygame


class Fruit:
    """
    Represents an individual sliceable entity (fruit or bomb) using real-time
    (delta-time) parabolic kinematics matching classic Fruit Ninja arcs.
    """

    def __init__(self, name, screen_width, screen_height, sprites, size=120):
        self.name = name
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.size = size
        self.whole_image, self.sliced_image = sprites[name]
        self.image = self.whole_image

        self.x = 0.0
        self.y = float(screen_height + size)
        self.speed_x = 0.0
        self.speed_y = 0.0
        self.gravity = 1050.0 * (screen_height / 1080.0)
        self.hit = False
        self.throw = False
        self.wait_time = 0.0
        self.entered_screen = False
        self.sliced_timer = 0.0

    def reset(self, difficulty=1.0, launch_now=False, delay_range=(0.35, 1.4)):
        """
        Reset fruit to bottom launch position.
        `difficulty` starts at 1.0 and ramps gently up to ~1.5 over minutes.
        """
        difficulty = max(1.0, min(1.5, float(difficulty)))
        margin = max(24, int(self.screen_width * 0.10))
        max_x = max(margin + 1, self.screen_width - self.size - margin)
        self.x = float(random.randint(margin, max_x))
        self.y = float(self.screen_height + self.size)

        # Constant parabolic gravity (px/s^2) scaled to logical height (~1.9s total air time at 1.0x).
        # Slightly faster arc at higher difficulty without ever exploding speed.
        base_g = 1680.0 * (self.screen_height / 1080.0)
        self.gravity = base_g * (0.95 + 0.35 * (difficulty - 1.0))

        # Target peak height between 16% and 34% from top of screen
        rise = random.uniform(0.68, 0.88) * self.screen_height + self.size * 0.5
        # v0 = -sqrt(2 * g * rise) gives an exact smooth classic Fruit Ninja arc
        self.speed_y = -math.sqrt(2.0 * self.gravity * rise)

        # Aim horizontal velocity gently toward center so fruit stays inside screen
        center_x = (self.screen_width - self.size) * 0.5
        bias = (center_x - self.x) / max(1.0, self.screen_width)
        vx_base = self.screen_width * 0.24
        self.speed_x = (bias * vx_base * 1.4) + random.uniform(-0.45, 0.45) * vx_base

        self.hit = False
        self.entered_screen = False
        self.sliced_timer = 0.0
        self.image = self.whole_image

        if launch_now:
            self.throw = True
            self.wait_time = 0.0
        else:
            self.throw = False
            # Faster stagger at higher difficulty, always calm at difficulty=1.0
            lo, hi = delay_range
            scale = 1.0 / (0.85 + 0.45 * (difficulty - 1.0))
            self.wait_time = random.uniform(lo * scale, hi * scale)

    def update(self, dt, difficulty=1.0):
        """
        Advance fruit by `dt` seconds.
        Returns True if an unsliced fruit fell off the bottom of the screen
        (used by Classic mode to deduct a life).
        """
        if self.throw:
            self.x += self.speed_x * dt
            self.y += self.speed_y * dt
            self.speed_y += self.gravity * dt

            if self.y < self.screen_height - self.size * 0.25:
                self.entered_screen = True

            if self.hit:
                self.sliced_timer += dt

            # Off the bottom after being launched
            if self.y > self.screen_height + self.size * 1.5 and self.speed_y > 0:
                missed = self.entered_screen and not self.hit
                self.throw = False
                self.wait_time = 0.0
                return missed
            return False

        # Waiting to be thrown
        if self.wait_time > 0.0:
            self.wait_time -= dt
            if self.wait_time <= 0.0:
                self.reset(difficulty=difficulty, launch_now=True)
        return False

    def check_collision(self, touch_x, touch_y):
        if not self.hit and self.throw and self.y <= self.screen_height + self.size * 0.4:
            pad = int(self.size * 0.16)
            if (self.x - pad <= touch_x <= self.x + self.size + pad) and (
                self.y - pad <= touch_y <= self.y + self.size + pad
            ):
                self.hit = True
                self.speed_x += random.uniform(40.0, 110.0) * (1 if random.random() < 0.5 else -1)
                self.speed_y = max(self.speed_y * 0.5, -140.0 * (self.screen_height / 1080.0))
                self.image = self.sliced_image
                return True
        return False

    def draw(self, surface):
        if self.throw and self.y <= self.screen_height + self.size:
            surface.blit(self.image, (int(self.x), int(self.y)))


class Particle:
    """A lightweight juice particle using real delta-time physics."""

    __slots__ = ('x', 'y', 'color', 'speed_x', 'speed_y', 'gravity', 'max_life', 'life', 'size')

    def __init__(self, x, y, color, scale=1.0):
        self.x = float(x)
        self.y = float(y)
        self.color = color
        self.speed_x = random.uniform(-340.0, 340.0) * scale
        self.speed_y = random.uniform(-520.0, -140.0) * scale
        self.gravity = 980.0 * scale
        self.max_life = random.uniform(0.30, 0.52)
        self.life = self.max_life
        self.size = max(3, int(random.randint(6, 12) * scale))

    def update(self, dt):
        self.x += self.speed_x * dt
        self.y += self.speed_y * dt
        self.speed_y += self.gravity * dt
        self.life -= dt

    def draw(self, surface):
        if self.life > 0:
            radius = max(1, int(self.size * (self.life / self.max_life)))
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), radius)
