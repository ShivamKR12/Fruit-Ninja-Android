# Changelog — `Fruit-Ninja-Android`

All notable changes to this project are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Complete version control & release governance (`.gitignore`, `.gitattributes`, `VERSIONING.md`, `CONTRIBUTING.md`, `CHANGELOG.md`).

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
