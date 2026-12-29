<p align="center">
  <img src="store_assets/banners/github_banner_1280x480.png" alt="Fruit Ninja Banner" width="100%"/>
</p>

<h1 align="center">Fruit Ninja</h1>
<p align="center"><b>Slice Fast. Avoid Bombs.</b></p>

<p align="center">
  <a href="https://shivamkr12.itch.io/fruit-ninja"><img src="https://img.shields.io/badge/Download_on-itch.io-FA5C5C?style=for-the-badge&logo=itchdotio&logoColor=white" alt="itch.io"/></a>
  <a href="https://shivamkr12.itch.io/"><img src="https://img.shields.io/badge/More_Games-shivamkr12.itch.io-222222?style=for-the-badge&logo=itchdotio&logoColor=FA5C5C" alt="More Games"/></a>
  <a href="https://github.com/ShivamKR12/Fruit-Ninja-Android/releases"><img src="https://img.shields.io/github/v/release/ShivamKR12/Fruit-Ninja-Android?style=for-the-badge&label=APK" alt="Latest Release"/></a>
  <img src="https://img.shields.io/badge/Built_with-pygame--ce_2.5.7-4B8BBE?style=for-the-badge&logo=python&logoColor=white" alt="pygame-ce"/>
</p>

## Gameplay Preview

<p align="center">
  <img src="store_assets/gifs/gameplay.gif" alt="Fruit Ninja Gameplay GIF" width="320"/>
</p>

## Screenshots

<table><tr><td align="center"><img src="store_assets/screenshots/01_menu.png" width="220" alt="Menu"/><br/><sub>Menu</sub></td><td align="center"><img src="store_assets/screenshots/02_settings.png" width="220" alt="Settings"/><br/><sub>Settings</sub></td><td align="center"><img src="store_assets/screenshots/03_gameplay_1.png" width="220" alt="Gameplay 1"/><br/><sub>Gameplay 1</sub></td><td align="center"><img src="store_assets/screenshots/04_gameplay_2.png" width="220" alt="Gameplay 2"/><br/><sub>Gameplay 2</sub></td></tr></table>

## Features

- Three authentic modes: **Classic** (3 lives, instant bomb KO), **Arcade** (60s), and **Zen** (90s)
- True delta-time parabolic gravity and smooth progressive difficulty ramp
- Multi-touch blade slicing, particle juice splashes, combo bonuses, and screen shake
- Persistent high scores per mode and volume slider in Settings
- Locked 60 FPS edge-to-edge portrait experience with audio-focus ducking

## Controls

Swipe across the screen to slice fruit and build combos. Avoid bombs in Classic & Arcade! Bottom navigation gesture area is guarded so exiting never triggers accidental slices.

## Publication Assets

All ready-to-upload store materials live in [`store_assets/`](store_assets/):
- `banners/itch_cover_630x500.png` — itch.io cover image
- `banners/playstore_feature_1024x500.png` — Google Play Store feature graphic
- `banners/github_banner_1280x480.png` — GitHub hero banner
- `videos/showcase.mp4` — trimmed H.264 gameplay showcase trailer
- `gifs/gameplay.gif` — optimized animated gameplay preview
- `screenshots/` — clean live Android device captures
- `PUBLISHING_COPY.md` — ready-to-paste itch.io & Play Store descriptions and tags

## Build from Source

Built automatically with **Buildozer + custom `pygame-ce 2.5.7` recipe + 2-tier GitHub Actions caching** (~2–3 min per cached push).

```bash
pip install buildozer
buildozer -v android debug
```

## More Games & Source

- Play all games: [shivamkr12.itch.io](https://shivamkr12.itch.io/)
- This game on itch.io: [https://shivamkr12.itch.io/fruit-ninja](https://shivamkr12.itch.io/fruit-ninja)
- GitHub repository: [https://github.com/ShivamKR12/Fruit-Ninja-Android](https://github.com/ShivamKR12/Fruit-Ninja-Android)
