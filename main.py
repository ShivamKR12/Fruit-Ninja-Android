# main.py

"""
IMPROVEMENTS TO BE MADE: 

1. [FIXED] No way to quit an ongoing match. 
2. [FIXED] Seperate highscores for different modes ?
3. [FIXED] Stop playing sounds such as explosion, etc after the game is over ?
4. [FIXED] A way to clear/reset the highscore ?
5. [FIXED] A proper settings menu/screen to move/have these functionalities, alongside already existing ones such as the volume slider, etc.
"""

import json
import os
import sys
import time
import random
import pygame
from settings import (
    FPS, WHITE, RED, GOLD, FRUIT_COLORS, FRUIT_NAMES, resource_path
)
from ui import Button, Slider, ComboText
from entities import Fruit, Particle


class Game:
    """Orchestrates the application window, state machine, loops, and inputs."""

    def __init__(self):
        pygame.init()
        pygame.mixer.init()

        # Use a logical portrait resolution with SCALED so Android notch cutouts
        # never clip the bottom UI and software blitting stays fast at 45 FPS.
        self.logical_w = 720
        self.logical_h = 1280
        self.display = pygame.display.set_mode(
            (self.logical_w, self.logical_h),
            pygame.SCALED | pygame.FULLSCREEN
        )
        self.screen_width, self.screen_height = self.display.get_size()
        self.scale = self.screen_width / 1080.0
        self.clock = pygame.time.Clock()

        print(f"[INIT] pygame={pygame.version.ver} SDL={pygame.get_sdl_version()} "
              f"logical={self.screen_width}x{self.screen_height}")

        # Pre-load & convert background once
        raw_bg = pygame.image.load(resource_path('background.jpg')).convert()
        self.background = pygame.transform.smoothscale(
            raw_bg, (self.screen_width, self.screen_height)
        ).convert()

        # Pre-load, scale & convert logo once
        raw_logo = pygame.image.load(resource_path('FruitNinja.png')).convert_alpha()
        target_logo_w = int(self.screen_width * 0.80)
        logo_ratio = target_logo_w / raw_logo.get_width()
        target_logo_h = int(raw_logo.get_height() * logo_ratio)
        self.raw_logo = pygame.transform.smoothscale(
            raw_logo, (target_logo_w, target_logo_h)
        ).convert_alpha()
        self.logo_rect = self.raw_logo.get_rect(
            center=(self.screen_width / 2, self.screen_height * 0.19)
        )

        # Font caches
        self.font_file = resource_path('comic.ttf')
        if not os.path.exists(self.font_file):
            self.font_file = None
        self._font_cache = {}
        self._text_cache = {}

        self.font = self.get_font(int(34 * (self.screen_width / 720.0)))
        self.score_font = self.get_font(int(44 * (self.screen_width / 720.0)))
        self.combo_font = self.get_font(int(52 * (self.screen_width / 720.0)))

        # Sounds
        self.snd_start = pygame.mixer.Sound(resource_path("Sounds/Game-start.wav"))
        self.snd_over = pygame.mixer.Sound(resource_path("Sounds/Game-over.wav"))
        self.snd_click = pygame.mixer.Sound(resource_path("Sounds/ui-button-push.wav"))
        self.snd_explode = pygame.mixer.Sound(resource_path("Sounds/Bomb-explode.wav"))
        self.snd_combo = pygame.mixer.Sound(resource_path("Sounds/combo-1.wav"))
        self.snd_highscore = pygame.mixer.Sound(resource_path("Sounds/New-best-score.wav"))
        self.snd_swipe = pygame.mixer.Sound(resource_path("Sounds/Sword-swipe-1.wav"))
        self.swipe_cooldown = 0

        self.slice_sounds = {
            'melon': pygame.mixer.Sound(resource_path("Sounds/Impact-Watermelon.wav")),
            'orange': pygame.mixer.Sound(resource_path("Sounds/Impact-Orange.wav")),
            'pomegranate': pygame.mixer.Sound(resource_path("Sounds/Clean-Slice-1.wav")),
            'guava': pygame.mixer.Sound(resource_path("Sounds/Visceral-impact-1.wav"))
        }

        # Pre-load and scale all fruit & bomb sprites once with convert_alpha()
        self.fruit_size = max(72, int(self.screen_width * 0.13))
        self.fruit_sprites = {}
        for name in FRUIT_NAMES:
            whole_raw = pygame.image.load(resource_path(f"{name}.png")).convert_alpha()
            whole = pygame.transform.smoothscale(
                whole_raw, (self.fruit_size, self.fruit_size)
            ).convert_alpha()
            sliced_name = "explosion.png" if name == 'bomb' else f"half_{name}.png"
            sliced_raw = pygame.image.load(resource_path(sliced_name)).convert_alpha()
            sliced = pygame.transform.smoothscale(
                sliced_raw, (self.fruit_size, self.fruit_size)
            ).convert_alpha()
            self.fruit_sprites[name] = (whole, sliced)

        # Life icons
        life_sz = max(28, int(self.screen_width * 0.05))
        self.white_life_img = pygame.transform.smoothscale(
            pygame.image.load(resource_path('white_lives.png')).convert_alpha(),
            (life_sz, life_sz)
        ).convert_alpha()
        self.red_life_img = pygame.transform.smoothscale(
            pygame.image.load(resource_path('red_lives.png')).convert_alpha(),
            (life_sz, life_sz)
        ).convert_alpha()
        self.life_step = life_sz + 8

        # Reusable blade trail surface (allocated once instead of every frame!)
        self.trail_surf = pygame.Surface(
            (self.screen_width, self.screen_height), pygame.SRCALPHA
        )

        # State
        self.active_touches = {}
        self.player_lives = 3
        self.score = 0
        self.highscores = self.load_highscores()
        self.is_new_highscore = False

        self.game_mode = 'classic'
        self.time_left = 0
        self.blade_theme = 'default'

        self.game_over = False
        self.in_menu = True
        self.in_mode_select = False
        self.running = True
        self.in_settings = False

        self.blade_paths = {}
        self.particles = []
        self.combo_texts = []
        self.touch_combo_counts = {}

        self.fruit_names = list(FRUIT_NAMES)
        self.fruits = [
            Fruit(name, self.screen_width, self.screen_height, self.fruit_sprites, self.fruit_size)
            for name in self.fruit_names
        ]

        # Score surface cache
        self._cached_score_val = None
        self._cached_score_surf = None
        self._cached_time_val = None
        self._cached_time_surf = None

        w, h = self.screen_width, self.screen_height
        btn_w = int(w * 0.48)
        btn_h = int(h * 0.068)
        btn_font = int(w * 0.058)
        small_font = int(w * 0.044)

        # Main Menu Buttons (clearly below header text at 0.36 * h)
        self.play_btn = Button("PLAY", btn_font, w / 2, h * 0.50, btn_w, btn_h, self.font_file)
        self.settings_btn = Button("SETTINGS", int(btn_font * 0.85), w / 2, h * 0.63, btn_w, btn_h, self.font_file)
        self.quit_btn = Button("QUIT", btn_font, w / 2, h * 0.76, btn_w, btn_h, self.font_file)

        # Settings Menu Elements (clear gap below "Settings" header at 0.36 * h)
        slider_w = int(w * 0.64)
        self.volume_slider = Slider(
            int(w / 2 - slider_w / 2), int(h * 0.52),
            slider_w, initial_val=0.7, scale=self.scale
        )
        self.reset_scores_btn = Button(
            "RESET SCORES", small_font, w / 2, h * 0.67, int(w * 0.54), int(h * 0.065), self.font_file
        )
        self.sync_volume()

        # Mode Selection Sub-Menu Buttons
        self.classic_btn = Button("CLASSIC", btn_font, w / 2, h * 0.49, btn_w, btn_h, self.font_file)
        self.arcade_btn = Button("ARCADE", btn_font, w / 2, h * 0.61, btn_w, btn_h, self.font_file)
        self.zen_btn = Button("ZEN", btn_font, w / 2, h * 0.73, btn_w, btn_h, self.font_file)
        self.back_btn = Button("BACK", small_font, w / 2, h * 0.87, int(w * 0.36), int(h * 0.058), self.font_file)

        # Game Over Screen Button
        self.continue_btn = Button("CONTINUE", btn_font, w / 2, h * 0.74, int(w * 0.54), btn_h, self.font_file)

        # In-Game Quit Button (safe margin from bottom edge)
        self.quit_match_btn = Button(
            "QUIT", small_font, int(w * 0.16), int(h * 0.91),
            int(w * 0.22), int(h * 0.055), self.font_file
        )

        self.shake_duration = 0
        self.shake_intensity = 0
        self._perf_last = time.monotonic()
        self._perf_frames = 0

    def get_font(self, size):
        size = int(size)
        f = self._font_cache.get(size)
        if f is None:
            f = pygame.font.Font(self.font_file, size)
            self._font_cache[size] = f
        return f

    def _to_logical(self, norm_x, norm_y):
        return int(norm_x * self.screen_width), int(norm_y * self.screen_height)

    def load_highscores(self):
        scores = {"classic": 0, "arcade": 0, "zen": 0}
        if os.path.exists("highscore.txt"):
            try:
                with open("highscore.txt", "r") as f:
                    scores["classic"] = int(f.read().strip())
                os.remove("highscore.txt")
            except Exception:
                pass
        try:
            with open("highscores.json", "r") as f:
                scores.update(json.load(f))
        except Exception:
            pass
        return scores

    def save_highscores(self):
        try:
            with open("highscores.json", "w") as f:
                json.dump(self.highscores, f)
        except Exception:
            pass

    def sync_volume(self):
        v = self.volume_slider.val
        self.snd_start.set_volume(v)
        self.snd_over.set_volume(v)
        self.snd_click.set_volume(v)
        self.snd_explode.set_volume(v)
        self.snd_combo.set_volume(v)
        self.snd_highscore.set_volume(v)
        self.snd_swipe.set_volume(v)
        for snd in self.slice_sounds.values():
            snd.set_volume(v)

    def draw_text(self, text, size, x, y, color=WHITE):
        key = (text, int(size), color)
        text_surface = self._text_cache.get(key)
        if text_surface is None:
            if len(self._text_cache) > 64:
                self._text_cache.clear()
            text_surface = self.get_font(size).render(text, True, color).convert_alpha()
            self._text_cache[key] = text_surface
        text_rect = text_surface.get_rect(midtop=(x, y))
        self.display.blit(text_surface, text_rect)

    def draw_lives(self):
        start_x = self.screen_width - (self.life_step * 3) - 20
        y_pos = int(self.screen_height * 0.028)

        for i in range(self.player_lives):
            self.display.blit(self.white_life_img, (start_x + self.life_step * i, y_pos))
        for i in range(3 - self.player_lives):
            x_pos = start_x + self.life_step * (2 - i)
            self.display.blit(self.red_life_img, (x_pos, y_pos))

    def start_game(self, mode):
        self.snd_click.play()
        self.snd_start.play()
        self.game_mode = mode
        self.in_menu = False
        self.reset_game()

    def show_menu_screen(self):
        waiting = True
        self.in_mode_select = False
        self.in_settings = False
        header_size = int(self.screen_width * 0.068)
        header_y = self.screen_height * 0.36

        while waiting and self.running:
            self.clock.tick(FPS)

            self.display.blit(self.background, (0, 0))
            self.display.blit(self.raw_logo, self.logo_rect)

            if self.in_mode_select:
                best_text = "Select a Mode"
            elif self.in_settings:
                best_text = "Settings"
            else:
                best = max(self.highscores.values()) if self.highscores else 0
                best_text = f"Highest Score: {best}"

            self.draw_text(best_text, header_size, self.screen_width / 2, header_y, color=GOLD)

            if self.in_mode_select:
                self.classic_btn.draw(self.display)
                self.arcade_btn.draw(self.display)
                self.zen_btn.draw(self.display)
                self.back_btn.draw(self.display)
            elif self.in_settings:
                self.volume_slider.draw(self.display, self.font)
                self.reset_scores_btn.draw(self.display)
                self.back_btn.draw(self.display)
            else:
                self.play_btn.draw(self.display)
                self.settings_btn.draw(self.display)
                self.quit_btn.draw(self.display)

            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_AC_BACK
                ):
                    if self.in_mode_select:
                        self.in_mode_select = False
                    elif self.in_settings:
                        self.in_settings = False
                    else:
                        self.running = False
                        waiting = False

                elif event.type == pygame.FINGERDOWN:
                    px, py = self._to_logical(event.x, event.y)

                    if self.in_settings:
                        if self.volume_slider.update_touch(px, py, True):
                            self.sync_volume()
                        elif self.reset_scores_btn.is_clicked(px, py):
                            self.snd_click.play()
                            self.highscores = {"classic": 0, "arcade": 0, "zen": 0}
                            self.save_highscores()
                        elif self.back_btn.is_clicked(px, py):
                            self.snd_click.play()
                            self.in_settings = False
                    elif self.in_mode_select:
                        if self.classic_btn.is_clicked(px, py):
                            self.start_game('classic')
                            waiting = False
                        elif self.arcade_btn.is_clicked(px, py):
                            self.start_game('arcade')
                            waiting = False
                        elif self.zen_btn.is_clicked(px, py):
                            self.start_game('zen')
                            waiting = False
                        elif self.back_btn.is_clicked(px, py):
                            self.snd_click.play()
                            self.in_mode_select = False
                    else:
                        if self.play_btn.is_clicked(px, py):
                            self.snd_click.play()
                            self.in_mode_select = True
                        elif self.settings_btn.is_clicked(px, py):
                            self.snd_click.play()
                            self.in_settings = True
                        elif self.quit_btn.is_clicked(px, py):
                            self.snd_click.play()
                            self.running = False
                            waiting = False

                elif event.type == pygame.FINGERMOTION:
                    if self.in_settings:
                        px, py = self._to_logical(event.x, event.y)
                        if self.volume_slider.update_touch(px, py, True):
                            self.sync_volume()

                elif event.type == pygame.FINGERUP:
                    if self.in_settings:
                        self.volume_slider.update_touch(0, 0, False)

    def show_results_screen(self):
        pygame.mixer.stop()
        current_highscore = self.highscores.get(self.game_mode, 0)
        if self.score > current_highscore:
            self.highscores[self.game_mode] = self.score
            self.is_new_highscore = True
            self.save_highscores()
            self.snd_highscore.play()
        else:
            self.is_new_highscore = False
            self.snd_over.play()

        w, h = self.screen_width, self.screen_height
        title_sz = int(w * 0.11)
        main_sz = int(w * 0.068)
        sub_sz = int(w * 0.058)

        waiting = True
        while waiting and self.running:
            self.clock.tick(FPS)

            self.display.blit(self.background, (0, 0))
            self.draw_text("GAME OVER", title_sz, w / 2, h * 0.20, color=RED)

            if self.is_new_highscore:
                self.draw_text("NEW HIGH SCORE!", main_sz, w / 2, h * 0.40, color=GOLD)
                self.draw_text(f"Score : {self.score}", sub_sz, w / 2, h * 0.52, color=WHITE)
            else:
                self.draw_text(f"Your Score : {self.score}", main_sz, w / 2, h * 0.42, color=WHITE)
                self.draw_text(f"Best Score : {current_highscore}", sub_sz, w / 2, h * 0.54, color=GOLD)

            self.continue_btn.draw(self.display)
            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_AC_BACK
                ):
                    self.running = False
                    waiting = False

                if event.type == pygame.FINGERUP:
                    px, py = self._to_logical(event.x, event.y)
                    if self.continue_btn.is_clicked(px, py):
                        self.snd_click.play()
                        waiting = False
                        self.in_menu = True

    def reset_game(self):
        self.game_over = False
        self.score = 0
        self._cached_score_val = None
        self._cached_time_val = None
        self.active_touches.clear()
        self.particles.clear()
        self.blade_paths.clear()
        self.combo_texts.clear()
        self.touch_combo_counts.clear()
        self.shake_duration = 0
        self.shake_intensity = 0
        self._perf_last = time.monotonic()
        self._perf_frames = 0

        if self.game_mode == 'classic':
            self.player_lives = 3
            self.time_left = 0
            self.fruit_names = list(FRUIT_NAMES)
        elif self.game_mode == 'arcade':
            self.player_lives = 3
            self.time_left = 60 * FPS
            self.fruit_names = list(FRUIT_NAMES)
        elif self.game_mode == 'zen':
            self.player_lives = 3
            self.time_left = 90 * FPS
            self.fruit_names = [name for name in FRUIT_NAMES if name != 'bomb']

        best = self.highscores.get(self.game_mode, 0)
        if best >= 300:
            self.blade_theme = 'poison'
        elif best >= 100:
            self.blade_theme = 'water'
        else:
            self.blade_theme = 'default'

        self.fruits = [
            Fruit(name, self.screen_width, self.screen_height, self.fruit_sprites, self.fruit_size)
            for name in self.fruit_names
        ]
        for fruit in self.fruits:
            fruit.reset(self.score)

    def process_slice_input(self, pixel_x, pixel_y, finger_id):
        if finger_id not in self.touch_combo_counts:
            self.touch_combo_counts[finger_id] = 0

        for fruit in self.fruits:
            if fruit.check_collision(pixel_x, pixel_y):
                color = FRUIT_COLORS.get(fruit.name, WHITE)
                p_x = fruit.x + (fruit.size // 2)
                p_y = fruit.y + (fruit.size // 2)
                if len(self.particles) < 120:
                    spawn_n = min(18, 120 - len(self.particles))
                    for _ in range(spawn_n):
                        self.particles.append(Particle(p_x, p_y, color, scale=self.scale))

                if fruit.name == 'bomb':
                    self.shake_duration = 14
                    self.shake_intensity = max(8, int(20 * self.scale))
                    self.snd_explode.play()

                    if self.game_mode == 'arcade':
                        self.score = max(0, self.score - 10)
                    elif self.game_mode == 'classic':
                        self.player_lives -= 1
                        if self.player_lives <= 0:
                            self.game_over = True
                else:
                    self.touch_combo_counts[finger_id] += 1
                    self.score += 1
                    snd = self.slice_sounds.get(fruit.name)
                    if snd is not None:
                        snd.play()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_AC_BACK
            ):
                self.in_menu = True
                self.snd_click.play()

            elif event.type == pygame.FINGERDOWN:
                px, py = self._to_logical(event.x, event.y)

                if self.quit_match_btn.is_clicked(px, py):
                    self.snd_click.play()
                    self.in_menu = True
                    return

                self.active_touches[event.finger_id] = (px, py)
                self.touch_combo_counts[event.finger_id] = 0
                self.process_slice_input(px, py, event.finger_id)
                self.blade_paths[event.finger_id] = [[px, py, 9]]

                if self.swipe_cooldown == 0:
                    self.snd_swipe.play()
                    self.swipe_cooldown = 8

            elif event.type == pygame.FINGERMOTION:
                px, py = self._to_logical(event.x, event.y)
                self.active_touches[event.finger_id] = (px, py)
                self.process_slice_input(px, py, event.finger_id)
                path = self.blade_paths.get(event.finger_id)
                if path is not None:
                    path.append([px, py, 9])
                    if len(path) > 12:
                        del path[0]

            elif event.type == pygame.FINGERUP:
                if event.finger_id in self.touch_combo_counts:
                    final_combo_count = self.touch_combo_counts.pop(event.finger_id)
                    if final_combo_count >= 3:
                        fx, fy = self.active_touches.get(
                            event.finger_id,
                            (self.screen_width / 2, self.screen_height / 2)
                        )
                        self.score += final_combo_count
                        fx = max(20, min(fx - 120, self.screen_width - 280))
                        self.combo_texts.append(
                            ComboText(fx, fy - 50, final_combo_count, self.combo_font)
                        )
                        self.snd_combo.play()

                self.active_touches.pop(event.finger_id, None)

    def update(self):
        if self.game_mode in ('arcade', 'zen'):
            self.time_left -= 1
            if self.time_left <= 0:
                self.game_over = True

        target_fruit_count = min(15, 5 + (self.score // 10))
        while len(self.fruits) < target_fruit_count:
            new_name = random.choice(self.fruit_names)
            new_fruit = Fruit(
                new_name, self.screen_width, self.screen_height, self.fruit_sprites, self.fruit_size
            )
            new_fruit.reset(self.score)
            self.fruits.append(new_fruit)

        for fruit in self.fruits:
            fruit.update(self.score)

        if self.shake_duration > 0:
            self.shake_duration -= 1
        if self.swipe_cooldown > 0:
            self.swipe_cooldown -= 1

        for finger_id in list(self.blade_paths.keys()):
            path = self.blade_paths[finger_id]
            kept = []
            for pt in path:
                pt[2] -= 1
                if pt[2] > 0:
                    kept.append(pt)
            if kept:
                self.blade_paths[finger_id] = kept
            elif finger_id not in self.active_touches:
                del self.blade_paths[finger_id]
            else:
                self.blade_paths[finger_id] = kept

        if self.particles:
            alive_p = []
            for p in self.particles:
                p.update()
                if p.life > 0:
                    alive_p.append(p)
            self.particles = alive_p

        if self.combo_texts:
            alive_c = []
            for ct in self.combo_texts:
                ct.update()
                if ct.life > 0:
                    alive_c.append(ct)
            self.combo_texts = alive_c

    def render(self):
        offset_x = 0
        offset_y = 0
        if self.shake_duration > 0:
            offset_x = random.randint(-self.shake_intensity, self.shake_intensity)
            offset_y = random.randint(-self.shake_intensity, self.shake_intensity)

        self.display.blit(self.background, (offset_x, offset_y))

        # Cached score surface
        if self.score != self._cached_score_val:
            self._cached_score_val = self.score
            self._cached_score_surf = self.score_font.render(
                f'Score : {self.score}', True, WHITE
            ).convert_alpha()
        self.display.blit(self._cached_score_surf, (int(self.screen_width * 0.038), int(self.screen_height * 0.022)))

        if self.game_mode == 'classic':
            self.draw_lives()
        elif self.game_mode in ('arcade', 'zen'):
            time_sec = max(0, self.time_left // FPS)
            if time_sec != self._cached_time_val:
                self._cached_time_val = time_sec
                self._cached_time_surf = self.score_font.render(
                    f'Time: {time_sec}s', True, GOLD
                ).convert_alpha()
            self.display.blit(
                self._cached_time_surf,
                (self.screen_width - self._cached_time_surf.get_width() - 24, int(self.screen_height * 0.022))
            )

        self.quit_match_btn.draw(self.display)

        for fruit in self.fruits:
            fruit.draw(self.display)

        for p in self.particles:
            p.draw(self.display)

        for ct in self.combo_texts:
            ct.draw(self.display)

        # Only clear & blit reusable trail surface when actively drawing trails
        if self.blade_paths:
            has_trails = False
            for path in self.blade_paths.values():
                num_points = len(path)
                if num_points >= 2:
                    if not has_trails:
                        self.trail_surf.fill((0, 0, 0, 0))
                        has_trails = True
                    for i in range(num_points - 1):
                        p1 = (path[i][0], path[i][1])
                        p2 = (path[i + 1][0], path[i + 1][1])
                        progress = (i + 1) / (num_points - 1)
                        thickness = max(2, int((3 + (24 * progress)) * self.scale))
                        alpha = int(30 + (225 * progress))

                        if self.blade_theme == 'water':
                            color = (int(30 * (1.0 - progress)), int(150 + (100 * progress)), 255, alpha)
                        elif self.blade_theme == 'poison':
                            color = (int(50 + (100 * progress)), 255, int(50 * (1.0 - progress)), alpha)
                        else:
                            color = (255, int(50 + (180 * progress)), int(30 * (1.0 - progress)), alpha)

                        pygame.draw.line(self.trail_surf, color, p1, p2, thickness)
                        pygame.draw.circle(self.trail_surf, color, p2, max(1, thickness // 2))

            if has_trails:
                self.display.blit(self.trail_surf, (offset_x, offset_y))

        pygame.display.flip()

        # Lightweight FPS telemetry every 2 seconds
        self._perf_frames += 1
        now = time.monotonic()
        if now - self._perf_last >= 2.0:
            fps = self._perf_frames / (now - self._perf_last)
            print(f"[PERF] fps={fps:.1f} fruits={len(self.fruits)} particles={len(self.particles)}")
            self._perf_last = now
            self._perf_frames = 0

    def run(self):
        while self.running:
            if self.in_menu:
                self.show_menu_screen()
            elif self.game_over:
                self.show_results_screen()
            else:
                self.handle_events()
                self.update()
                self.render()
                self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()
