# 🕹 Terminal Arcade (`game-jam`)

> Atari classics, reborn in your terminal.

[[https://img.shields.io/badge/python-3.10%2B-blue.svg]](https://www.python.org/downloads/)
[[https://img.shields.io/badge/License-MIT-green.svg]](LICENSE)
[[https://img.shields.io/github/actions/workflow/status/YOUR_USERNAME/game-jam/ci.yml?label=CI]](.github/workflows/ci.yml)
[[https://img.shields.io/badge/coverage-80%25%2B-brightgreen.svg]](#)

```text
╔═════════════════════════════════════════════════════════════════════════════╗
║  _____                   _             _     _                              ║
║ |_   _|__ _ __ _ __ ___ (_)_ __   __ _| |   / \   _ __ ___ __ _  __| | ___  ║
║   | |/ _ \ '__| '_ ` _ \| | '_ \ / _` | |  / _ \ | '__/ __/ _` |/ _` |/ _ \ ║
║   | |  __/ |  | | | | | | | | | | (_| | | / ___ \| | | (_| (_| | (_| |  __/ ║
║   |_|\___|_|  |_| |_| |_|_|_| |_|\__,_|_|/_/   \_\_|  \___\__,_|\__,_|\___| ║
╚═════════════════════════════════════════════════════════════════════════════╝
```

[Terminal Arcade Demo](https://www.google.com/search?q=docs/screenshots/demo.gif&authuser=1)

  

## ✨ Features

- **Full-Screen CRT Experience**: Fixed logical playfield centered inside a decorative ASCII CRT border with flicker-free double-buffered `curses` rendering (`noutrefresh`).
    
- **Terminal Size Guard**: Checks terminal dimensions on startup and resize, showing a friendly diagnostic box if the window is too small.
    
- **Plugin-Based Game Registry**: Add new games via `@GameRegistry.register` with zero changes to core engine code.
    
- **Single-Player & Local 2-Player**: Play solo or head-to-head on one keyboard (`WASD` vs Arrow keys).
    
- **Switchable Retro Themes**: Classic Green (CRT), Amber, CGA, and Modern palettes with 256-color support and 8-color/monochrome fallback.
    
- **Persistence & Progression**: High scores (`~/.terminal-arcade/scores.json`), TOML config (`~/.config/terminal-arcade/config.toml`), achievements, and stats dashboard.
    
- **Zero Heavy Dependencies**: Pure Python 3.10+ standard library (`curses`), plus `windows-curses` on Windows.
    

## 🎮 Games

|**Game**|**Players**|**Status**|
|---|---|---|
|**Snake**|1P / 2P|🚧 In Progress|
|**Pong**|1P / 2P|🚧 In Progress|
|**Breakout**|1P|📋 Planned|
|**Tetris**|1P|📋 Planned|
|**Space Invaders**|1P|📋 Planned|

## 🚀 Installation

Bash

```shell
git clone [https://github.com/YOUR_USERNAME/game-jam.git](https://github.com/YOUR_USERNAME/game-jam.git)
cd game-jam
python -m venv .venv

# Linux / macOS / WSL
source .venv/bin/activate
# Windows (PowerShell)
# .venv\Scripts\Activate.ps1

pip install -e ".[dev]"
```

## ▶️ Usage

Bash

```shell
# Launch the arcade
python -m arcade

# Quick-launch a specific game or theme
python -m arcade --game snake --theme amber
```

## ⌨️ Controls

|**Action**|**Player 1**|**Player 2**|**Global**|
|---|---|---|---|
|**Move / Steer**|`W` `A` `S` `D`|`↑` `←` `↓` `→`|—|
|**Action / Select**|`Space` / `Enter`|`Enter`|`Enter`|
|**Pause**|—|—|`P` / `Esc`|
|**Quit to Menu**|—|—|`Q`|

## 🎨 Themes

- **Classic Green (CRT)** — Phosphor green on deep black
    
- **Amber** — Warm vintage amber terminal glow
    
- **CGA** — High-contrast cyan/magenta/white retro palette
    
- **Modern** — Clean, vibrant 256-color palette
    

## 🏗 Architecture

Game logic (pure Python, unit-testable) is strictly separated from `curses` rendering:

  

- **Singleton**: `Engine` owns the terminal, fixed-FPS loop, and active state.
    
- **State Machine**: `SPLASH → MENU → GAME_SELECT → PLAYING → PAUSED → GAME_OVER → SCORES`.
    
- **Plugin / Registry & Factory**: `@GameRegistry.register` + `GameFactory.create(name)`.
    
- **Template Method**: `Game` ABC defines `setup()`, `update(dt)`, `render(renderer)`, and `teardown()`.
    
- **Strategy**: Per-game input mapping from keys to semantic actions.
    
- **Observer**: Event bus for scores, sound (`curses.beep()`), and achievements.
    

See [docs/ARCHITECTURE.md](https://www.google.com/search?q=docs/ARCHITECTURE.md&authuser=1) for diagrams and details.

  

## 🗺 Roadmap

- [ ] **Day 1**: Repo setup, `pyproject.toml`, CI, `[invalid URL]` (fullscreen + size guard)
    
- [ ] **Day 2**: `[invalid URL]`, state machine, splash screen, menu, and Snake (1P/2P)
    
- [ ] **Day 3**: Pong (1P/2P), high-score persistence, and TOML config
    
- [ ] **Day 4**: Themes, achievements, pause menu, and ASCII polish
    
- [ ] **Day 5**: Unit tests (≥80% coverage), docs, and demo GIF
    
- [ ] **Day 6–7**: Bugfixes, edge-case hardening, and `v0.1.0` release
    

## 🤝 Contributing

See [[invalid URL]](https://gemini.google.com/u/1/app/CONTRIBUTING.md) for branching rules, Conventional Commits, code style, and how to add a new game plugin.

  

## 👥 Team

Built for the **ATU CE Game Jam** (Deadline: 26 Azar 1405).

  

## 📄 License

Licensed under the MIT License — see [LICENSE](https://www.google.com/search?q=LICENSE&authuser=1).

  
