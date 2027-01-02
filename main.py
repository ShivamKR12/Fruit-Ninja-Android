# main.py

"""
Classic Fruit Ninja for Android (pygame-ce):
- Classic mode: 3 lives (missed fruit = -1 life, bomb = instant Game Over)
- Arcade mode: 60s countdown (bombs = -10 pts, no lives lost)
- Zen mode: 90s countdown (no bombs, no lives lost)
- True delta-time parabolic gravity & smooth progressive speed-up
- Full Android lifecycle, pause/resume, audio focus & ducking support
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
from android_lifecycle import LifecycleManager, is_back_event, is_edge_touch, open_url


class Game:
    """Orchestrates the application window, state machine, loops, and inputs."""

    def __init__(self):
        pygame.init()
        pygame.mixer.init()

        self.logical_w = 540
        _info = pygame.display.Info()
        _pw = _info.current_w if _info.current_w > 0 else 1080
        _ph = _info.current_h if _info.current_h > 0 else 2340
        # Match physical portrait aspect ratio so wood dojo background fills 100% edge-to-edge!
        if _ph > _pw:
            self.logical_h = max(1080, int(round(self.logical_w * (_ph / float(_pw)))))
        else:
            self.logical_h = 1080
        self.display = pygame.display.set_mode(
            (self.logical_w, self.logical_h),
            pygame.SCALED | pygame.FULLSCREEN
        )
        self.screen_width, self.screen_height = self.display.get_size()
        self.scale = self.screen_width / 1080.0
        self.clock = pygame.time.Clock()

        print(f"[INIT] pygame={pygame.version.ver} SDL={pygame.get_sdl_version()} "
              f"logical={self.screen_width}x{self.screen_height}")

        raw_bg = pygame.image.load(resource_path('background.jpg')).convert()
        self.background = pygame.transform.smoothscale(
            raw_bg, (self.screen_width, self.screen_height)
        ).convert()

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
        self.snd_bgm = None
        try:
            self.snd_bgm = pygame.mixer.Sound(resource_path("Sounds/bgm.ogg"))
            self.snd_bgm.play(-1)
        except Exception:
            pass
        self.swipe_cooldown = 0.0

        self.slice_sounds = {
            'melon': pygame.mixer.Sound(resource_path("Sounds/Impact-Watermelon.wav")),
            'orange': pygame.mixer.Sound(resource_path("Sounds/Impact-Orange.wav")),
            'pomegranate': pygame.mixer.Sound(resource_path("Sounds/Clean-Slice-1.wav")),
            'guava': pygame.mixer.Sound(resource_path("Sounds/Visceral-impact-1.wav"))
        }

        # Pre-load and scale all fruit & bomb sprites once
        self.fruit_size = max(72, int(self.screen_width * 0.135))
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

        life_sz = max(30, int(self.screen_width * 0.056))
        # Render crisp high-contrast life X markers (bright ivory = remaining, vivid red = lost!)
        def _make_life_x(color, border):
            s = pygame.Surface((life_sz, life_sz), pygame.SRCALPHA, 32)
            p = max(5, life_sz // 6)
            w = max(5, life_sz // 5)
            pygame.draw.line(s, border, (p, p), (life_sz - p, life_sz - p), w + 4)
            pygame.draw.line(s, border, (life_sz - p, p), (p, life_sz - p), w + 4)
            pygame.draw.line(s, color, (p, p), (life_sz - p, life_sz - p), w)
            pygame.draw.line(s, color, (life_sz - p, p), (p, life_sz - p), w)
            return s.convert_alpha()
        self.white_life_img = _make_life_x((255, 252, 240), (50, 34, 20))
        self.red_life_img = _make_life_x((255, 62, 54), (72, 12, 12))
        self.life_step = life_sz + 8

        # State
        self.active_touches = {}
        self.ignored_fingers = set()
        self.player_lives = 3
        self.score = 0
        self.highscores = self.load_highscores()
        self.is_new_highscore = False

        self.game_mode = 'classic'
        self.time_left = 0.0
        self.elapsed_time = 0.0
        self.wave_timer = 0.6
        self.bomb_gameover_timer = 0.0
        self.miss_flash = 0.0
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
        self.fruits = []
        self.fruit_pool_names = [n for n in FRUIT_NAMES if n != 'bomb']

        # Score/time surface cache
        self._cached_score_val = None
        self._cached_score_surf = None
        self._cached_time_val = None
        self._cached_time_surf = None

        w, h = self.screen_width, self.screen_height
        btn_w = int(w * 0.48)
        btn_h = int(h * 0.068)
        btn_font = int(w * 0.058)
        small_font = int(w * 0.044)

        self.play_btn = Button("PLAY", btn_font, w / 2, h * 0.50, btn_w, btn_h, self.font_file)
        self.settings_btn = Button("SETTINGS", int(btn_font * 0.85), w / 2, h * 0.63, btn_w, btn_h, self.font_file)
        self.quit_btn = Button("QUIT", btn_font, w / 2, h * 0.76, btn_w, btn_h, self.font_file)

        # Clean natural wood-cream itch.io & GitHub medallions below QUIT (above Android gesture bar)
        self._social_icons = {}
        self._social_rects = {}
        _icon_sz = max(56, int(w * 0.13))
        _base = os.path.dirname(os.path.abspath(__file__))
        for _k, _ox in (('itch', -int(w * 0.14)), ('github', int(w * 0.14))):
            try:
                _s = pygame.image.load(os.path.join(_base, 'social', f'{_k}.png')).convert_alpha()
                _s = pygame.transform.smoothscale(_s, (_icon_sz, _icon_sz))
                self._social_icons[_k] = _s
                self._social_rects[_k] = _s.get_rect(center=(int(w / 2) + _ox, int(h * 0.86)))
            except Exception:
                pass

        slider_w = int(w * 0.64)
        self.volume_slider = Slider(
            int(w / 2 - slider_w / 2), int(h * 0.52),
            slider_w, initial_val=0.7, scale=self.scale
        )
        self.reset_scores_btn = Button(
            "RESET SCORES", small_font, w / 2, h * 0.67, int(w * 0.54), int(h * 0.065), self.font_file
        )

        self.classic_btn = Button("CLASSIC", btn_font, w / 2, h * 0.49, btn_w, btn_h, self.font_file)
        self.arcade_btn = Button("ARCADE", btn_font, w / 2, h * 0.61, btn_w, btn_h, self.font_file)
        self.zen_btn = Button("ZEN", btn_font, w / 2, h * 0.73, btn_w, btn_h, self.font_file)
        self.back_btn = Button("BACK", small_font, w / 2, h * 0.86, int(w * 0.36), int(h * 0.058), self.font_file)

        self.continue_btn = Button("CONTINUE", btn_font, w / 2, h * 0.74, int(w * 0.54), btn_h, self.font_file)

        # In-game QUIT button placed cleanly above Android's bottom gesture zone
        self.quit_match_btn = Button(
            "QUIT", small_font, int(w * 0.16), int(h * 0.865),
            int(w * 0.22), int(h * 0.055), self.font_file
        )

        self.shake_duration = 0.0
        self.shake_intensity = 0
        self._perf_last = time.monotonic()
        self._perf_frames = 0

        # Android lifecycle & audio focus manager
        self.lifecycle = LifecycleManager(
            has_audio=True,
            on_pause=self._on_lifecycle_pause,
            on_resume=self._on_lifecycle_resume,
            on_volume_scale=lambda _s: self.sync_volume(),
        )
        self.sync_volume()

    def _on_lifecycle_pause(self):
        self.active_touches.clear()
        self.ignored_fingers.clear()
        self.save_highscores()

    def _on_lifecycle_resume(self):
        self.sync_volume()
        self.clock.tick()

    def get_font(self, size):
        size = int(size)
        f = self._font_cache.get(size)
        if f is None:
            f = pygame.font.Font(self.font_file, size)
            self._font_cache[size] = f
        return f

    def _to_logical(self, norm_x, norm_y):
        return int(norm_x * self.screen_width), int(norm_y * self.screen_height)

    def _current_difficulty(self):
        """
        Smooth, classic progressive speed-up starting at 1.0 in every mode.
        Reaches ~1.25 after ~30-45s or ~60 points, caps gently at 1.50.
        """
        return min(1.50, 1.0 + (self.elapsed_time / 135.0) + (self.score / 260.0))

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
        duck = self.lifecycle.volume_scale if hasattr(self, 'lifecycle') else 1.0
        v = max(0.0, min(1.0, self.volume_slider.val * duck))
        self.snd_start.set_volume(v)
        self.snd_over.set_volume(v)
        self.snd_click.set_volume(v)
        self.snd_explode.set_volume(v)
        self.snd_combo.set_volume(v)
        self.snd_highscore.set_volume(v)
        self.snd_swipe.set_volume(v)
        if getattr(self, 'snd_bgm', None) is not None:
            self.snd_bgm.set_volume(v * 0.24)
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
        start_x = self.screen_width - (self.life_step * 3) - 22
        y_pos = int(self.screen_height * 0.024)
        tray = pygame.Rect(start_x - 8, y_pos - 6, self.life_step * 3 + 12, self.white_life_img.get_height() + 12)
        pygame.draw.rect(self.display, (24, 14, 8, 165), tray, 0, 10)
        pygame.draw.rect(self.display, (220, 184, 110), tray, 2, 10)

        for i in range(3):
            x_pos = start_x + self.life_step * i
            if i < self.player_lives:
                self.display.blit(self.white_life_img, (x_pos, y_pos))
            else:
                self.display.blit(self.red_life_img, (x_pos, y_pos))

    def start_game(self, mode):
        self.snd_click.play()
        self.snd_start.play()
        if getattr(self, 'snd_bgm', None) is not None and self.snd_bgm.get_num_channels() == 0:
            try:
                self.snd_bgm.play(-1)
            except Exception:
                pass
        self.game_mode = mode
        self.in_menu = False
        self.reset_game()

    def _draw_menu_frame(self):
        self.display.blit(self.background, (0, 0))
        self.display.blit(self.raw_logo, self.logo_rect)
        header_size = int(self.screen_width * 0.068)
        header_y = self.screen_height * 0.36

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
            for _k, _surf in self._social_icons.items():
                self.display.blit(_surf, self._social_rects[_k])

    def show_menu_screen(self):
        waiting = True
        self.in_mode_select = False
        self.in_settings = False
        if getattr(self, 'snd_bgm', None) is not None and self.snd_bgm.get_num_channels() == 0:
            try:
                self.snd_bgm.play(-1)
            except Exception:
                pass

        while waiting and self.running:
            res = self.lifecycle.wait_if_paused(self.display, self.clock, redraw_fn=self._draw_menu_frame)
            if res == 'quit':
                self.running = False
                return

            self.clock.tick(FPS)
            self._draw_menu_frame()
            pygame.display.flip()

            for event in pygame.event.get():
                if self.lifecycle.handle_event(event):
                    continue
                if event.type == pygame.QUIT or is_back_event(event):
                    if self.in_mode_select:
                        self.in_mode_select = False
                    elif self.in_settings:
                        self.in_settings = False
                    else:
                        self.running = False
                        waiting = False

                elif event.type == pygame.FINGERDOWN:
                    if is_edge_touch(event, bottom_margin=0.06, top_margin=0.03):
                        continue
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
                        elif self._social_rects.get('itch') and self._social_rects['itch'].inflate(16, 16).collidepoint(px, py):
                            self.snd_click.play()
                            open_url('https://shivamkr12.itch.io/')
                        elif self._social_rects.get('github') and self._social_rects['github'].inflate(16, 16).collidepoint(px, py):
                            self.snd_click.play()
                            open_url('https://github.com/ShivamKR12/Fruit-Ninja-Android')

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

        def draw_results():
            self.display.blit(self.background, (0, 0))
            self.draw_text("GAME OVER", title_sz, w / 2, h * 0.20, color=RED)
            if self.is_new_highscore:
                self.draw_text("NEW HIGH SCORE!", main_sz, w / 2, h * 0.40, color=GOLD)
                self.draw_text(f"Score : {self.score}", sub_sz, w / 2, h * 0.52, color=WHITE)
            else:
                self.draw_text(f"Your Score : {self.score}", main_sz, w / 2, h * 0.42, color=WHITE)
                self.draw_text(f"Best Score : {current_highscore}", sub_sz, w / 2, h * 0.54, color=GOLD)
            self.continue_btn.draw(self.display)

        waiting = True
        while waiting and self.running:
            res = self.lifecycle.wait_if_paused(self.display, self.clock, redraw_fn=draw_results)
            if res == 'quit':
                self.running = False
                return

            self.clock.tick(FPS)
            draw_results()
            pygame.display.flip()

            for event in pygame.event.get():
                if self.lifecycle.handle_event(event):
                    continue
                if event.type == pygame.QUIT or is_back_event(event):
                    self.in_menu = True
                    waiting = False

                elif event.type == pygame.FINGERUP:
                    if is_edge_touch(event, bottom_margin=0.06, top_margin=0.03):
                        continue
                    px, py = self._to_logical(event.x, event.y)
                    if self.continue_btn.is_clicked(px, py):
                        self.snd_click.play()
                        waiting = False
                        self.in_menu = True

    def reset_game(self):
        self.game_over = False
        self.score = 0
        self.elapsed_time = 0.0
        self.wave_timer = 0.45
        self.bomb_gameover_timer = 0.0
        self.miss_flash = 0.0
        self._cached_score_val = None
        self._cached_time_val = None
        self.active_touches.clear()
        self.ignored_fingers.clear()
        self.particles.clear()
        self.blade_paths.clear()
        self.combo_texts.clear()
        self.touch_combo_counts.clear()
        self.fruits.clear()
        self.shake_duration = 0.0
        self.shake_intensity = 0
        self._perf_last = time.monotonic()
        self._perf_frames = 0

        if self.game_mode == 'classic':
            self.player_lives = 3
            self.time_left = 0.0
        elif self.game_mode == 'arcade':
            self.player_lives = 3
            self.time_left = 60.0
        elif self.game_mode == 'zen':
            self.player_lives = 3
            self.time_left = 90.0

        best = self.highscores.get(self.game_mode, 0)
        if best >= 300:
            self.blade_theme = 'poison'
        elif best >= 100:
            self.blade_theme = 'water'
        else:
            self.blade_theme = 'default'

        # Reset clock so initial wave dt starts cleanly at 0
        self.clock.tick()
        self._spawn_wave(initial=True)

    def _spawn_wave(self, initial=False):
        """
        Launch a calm, classic Fruit Ninja wave whose size & bomb odds ramp
        smoothly with elapsed time and score.
        """
        diff = self._current_difficulty()
        if initial:
            wave_size = 2
            allow_bomb = False
        else:
            min_n = 1 if diff < 1.2 else 2
            max_n = min(5, 2 + int((diff - 1.0) * 6.0) + (1 if self.score >= 30 else 0))
            wave_size = random.randint(min_n, max_n)
            allow_bomb = (self.game_mode != 'zen')

        # Classic bomb chance: ~10% early, rising gently to ~17% max
        bomb_chance = 0.10 + min(0.07, (diff - 1.0) * 0.14) if allow_bomb else 0.0
        active_bombs = sum(1 for f in self.fruits if f.name == 'bomb' and f.throw and not f.hit)

        for i in range(wave_size):
            if allow_bomb and active_bombs < 2 and random.random() < bomb_chance:
                name = 'bomb'
                active_bombs += 1
            else:
                name = random.choice(self.fruit_pool_names)

            fruit = Fruit(
                name, self.screen_width, self.screen_height, self.fruit_sprites, self.fruit_size
            )
            if i == 0:
                fruit.reset(difficulty=diff, launch_now=True)
            else:
                # Slight stagger within each wave so fruits fan out naturally
                fruit.reset(difficulty=diff, launch_now=False, delay_range=(0.12 * i, 0.28 * i + 0.10))
            self.fruits.append(fruit)

        # Time until next wave starts calm (~2.4s) and tightens gently (~1.45s)
        base_gap = max(1.40, 2.45 - (diff - 1.0) * 2.0)
        self.wave_timer = random.uniform(base_gap * 0.85, base_gap * 1.15)

    def process_slice_input(self, pixel_x, pixel_y, finger_id):
        if self.bomb_gameover_timer > 0.0:
            return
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
                    self.shake_duration = 0.35
                    self.shake_intensity = max(10, int(22 * self.scale))
                    self.snd_explode.play()

                    if self.game_mode == 'arcade':
                        self.score = max(0, self.score - 10)
                    elif self.game_mode == 'classic':
                        # Classic rule: slicing a bomb ends the round cleanly after explosion beat
                        self.bomb_gameover_timer = 0.55
                        return
                else:
                    self.touch_combo_counts[finger_id] += 1
                    self.score += 1
                    snd = self.slice_sounds.get(fruit.name)
                    if snd is not None:
                        snd.play()

    def handle_events(self):
        for event in pygame.event.get():
            if self.lifecycle.handle_event(event):
                continue
            if event.type == pygame.QUIT or is_back_event(event):
                self.in_menu = True
                self.snd_click.play()

            elif event.type == pygame.FINGERDOWN:
                px, py = self._to_logical(event.x, event.y)

                if self.quit_match_btn.is_clicked(px, py):
                    self.snd_click.play()
                    self.in_menu = True
                    return

                if is_edge_touch(event, bottom_margin=0.07, top_margin=0.03):
                    self.ignored_fingers.add(event.finger_id)
                    continue

                self.active_touches[event.finger_id] = (px, py)
                self.touch_combo_counts[event.finger_id] = 0
                self.process_slice_input(px, py, event.finger_id)
                self.blade_paths[event.finger_id] = [[px, py, 0.16]]

                if self.swipe_cooldown <= 0.0:
                    self.snd_swipe.play()
                    self.swipe_cooldown = 0.14

            elif event.type == pygame.FINGERMOTION:
                if event.finger_id in self.ignored_fingers:
                    continue
                px, py = self._to_logical(event.x, event.y)
                self.active_touches[event.finger_id] = (px, py)
                self.process_slice_input(px, py, event.finger_id)
                path = self.blade_paths.get(event.finger_id)
                if path is not None:
                    path.append([px, py, 0.16])
                    if len(path) > 12:
                        del path[0]

            elif event.type == pygame.FINGERUP:
                if event.finger_id in self.ignored_fingers:
                    self.ignored_fingers.discard(event.finger_id)
                    continue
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

    def update(self, dt):
        # Finish classic bomb explosion beat before switching to Game Over screen
        if self.bomb_gameover_timer > 0.0:
            self.bomb_gameover_timer -= dt
            if self.bomb_gameover_timer <= 0.0:
                self.game_over = True
                return

        self.elapsed_time += dt

        if self.game_mode in ('arcade', 'zen'):
            self.time_left -= dt
            if self.time_left <= 0.0:
                self.time_left = 0.0
                self.game_over = True
                return

        # Spawn waves smoothly on a real-time timer
        if self.bomb_gameover_timer <= 0.0:
            self.wave_timer -= dt
            active_count = sum(1 for f in self.fruits if f.throw or f.wait_time > 0.0)
            if self.wave_timer <= 0.0 or active_count == 0:
                self._spawn_wave(initial=False)

        diff = self._current_difficulty()
        alive_fruits = []
        for fruit in self.fruits:
            missed = fruit.update(dt, difficulty=diff)
            if missed and self.game_mode == 'classic' and fruit.name != 'bomb' and self.bomb_gameover_timer <= 0.0:
                self.player_lives -= 1
                self.miss_flash = 0.25
                if self.player_lives <= 0:
                    self.player_lives = 0
                    self.game_over = True
            if fruit.throw or fruit.wait_time > 0.0:
                alive_fruits.append(fruit)
        self.fruits = alive_fruits

        if self.shake_duration > 0.0:
            self.shake_duration = max(0.0, self.shake_duration - dt)
        if self.swipe_cooldown > 0.0:
            self.swipe_cooldown = max(0.0, self.swipe_cooldown - dt)
        if self.miss_flash > 0.0:
            self.miss_flash = max(0.0, self.miss_flash - dt)

        for finger_id in list(self.blade_paths.keys()):
            path = self.blade_paths[finger_id]
            kept = []
            for pt in path:
                pt[2] -= dt
                if pt[2] > 0.0:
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
                p.update(dt)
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

    def _draw_game_frame(self):
        offset_x = 0
        offset_y = 0
        if self.shake_duration > 0.0:
            offset_x = random.randint(-self.shake_intensity, self.shake_intensity)
            offset_y = random.randint(-self.shake_intensity, self.shake_intensity)

        self.display.blit(self.background, (offset_x, offset_y))

        if self.score != self._cached_score_val:
            self._cached_score_val = self.score
            self._cached_score_surf = self.score_font.render(
                f'Score : {self.score}', True, WHITE
            ).convert_alpha()
        self.display.blit(
            self._cached_score_surf,
            (int(self.screen_width * 0.038), int(self.screen_height * 0.022))
        )

        if self.game_mode == 'classic':
            self.draw_lives()
        elif self.game_mode in ('arcade', 'zen'):
            time_sec = max(0, int(self.time_left + 0.999))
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

        if self.blade_paths:
            for path in self.blade_paths.values():
                num_points = len(path)
                if num_points >= 2:
                    denom = float(num_points - 1)
                    for i in range(num_points - 1):
                        p1 = (path[i][0] + offset_x, path[i][1] + offset_y)
                        p2 = (path[i + 1][0] + offset_x, path[i + 1][1] + offset_y)
                        progress = (i + 1) / denom
                        thickness = max(2, int((3 + (24 * progress)) * self.scale))

                        if self.blade_theme == 'water':
                            outer = (int(20 + 40 * progress), int(120 + 135 * progress), 255)
                        elif self.blade_theme == 'poison':
                            outer = (int(40 + 120 * progress), 255, int(40 + 60 * (1.0 - progress)))
                        else:
                            outer = (255, int(70 + 170 * progress), int(20 + 100 * progress))

                        pygame.draw.line(self.display, outer, p1, p2, thickness)
                        if progress > 0.45:
                            core_w = max(1, thickness // 2)
                            pygame.draw.line(self.display, (255, 255, 235), p1, p2, core_w)
                            pygame.draw.circle(self.display, outer, p2, max(1, thickness // 2))

        if self.miss_flash > 0.0:
            flash_surf = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA, 32)
            flash_surf.fill((220, 40, 40, int(90 * (self.miss_flash / 0.25))))
            self.display.blit(flash_surf, (0, 0))

    def render(self):
        self._draw_game_frame()
        pygame.display.flip()

        self._perf_frames += 1
        now = time.monotonic()
        if now - self._perf_last >= 2.0:
            fps = self._perf_frames / (now - self._perf_last)
            print(f"[PERF] fps={fps:.1f} mode={self.game_mode} diff={self._current_difficulty():.2f} "
                  f"fruits={len(self.fruits)} particles={len(self.particles)}")
            self._perf_last = now
            self._perf_frames = 0

    def run(self):
        while self.running:
            if self.in_menu:
                self.show_menu_screen()
            elif self.game_over:
                self.show_results_screen()
            else:
                res = self.lifecycle.wait_if_paused(self.display, self.clock, redraw_fn=self._draw_game_frame)
                if res == 'quit':
                    self.running = False
                    break
                dt = min(0.05, self.clock.tick(FPS) / 1000.0)
                self.handle_events()
                if not self.in_menu and not self.lifecycle.paused:
                    self.update(dt)
                    self.render()

        self.lifecycle.shutdown()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()
