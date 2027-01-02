# Changelog — `Fruit-Ninja-Android`

## [2.3.0] - 2027-01-02
- Replaced harsh gold accent/combo text & black shadows with warm honey-cream tones harmonizing with the bamboo background.
- Replaced gold-rimmed social badges with clean red/white itch.io and cream/wood GitHub icons.

All notable changes to this project are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Complete version control & release governance (`.gitignore`, `.gitattributes`, `VERSIONING.md`, `CONTRIBUTING.md`, `CHANGELOG.md`).

## [2.2.0] - 2026-12-30

### Changed & Fixed
- Matched logical portrait height to device aspect ratio so the wood dojo background fills 100% edge-to-edge (zero top/bottom black bars).
- Replaced low-contrast dark life markers with crisp procedurally drawn ivory (remaining) and vivid red (lost) `X` markers inside a dark gold-rimmed tray so all 3 Classic lives are clearly visible.
- Restart looping BGM cleanly when returning to Menu or starting a new game after Game Over.

## [2.1.0] - 2026-12-30

### Changed & Added
- Added looping `bgm.ogg` synced to volume slider & Android audio ducking
- Added glossy bamboo/gold sheen on 3D wood buttons

### Fixed (CI)
- Replaced missing `curl`/`unzip` with Python stdlib `urllib.request` + `zipfile` in `.github/workflows/build.yml` for reliable automated itch.io deploys inside `kivy/buildozer:latest`.

## [2.0.0] - 2026-12-29

### Added
- Bespoke dojo `itch.io` & `GitHub` medallions
- Full publication assets & automated itch.io/GitHub releases

## [1.0.0]

- Initial Android port packaged with Buildozer + `pygame-ce`.
