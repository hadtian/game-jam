"""Base classes and contracts for Terminal Arcade games.

This module defines the exact plugin interface required by the Dungeon Hub.
Game authors must subclass Game and register with @GameRegistry.register.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import curses


@dataclass(frozen=True, slots=True)
class GameConfig:
    """Immutable configuration passed to every game instance."""

    theme: str = "classic_green"  # classic_green | amber | cga | modern
    sound_enabled: bool = True
    fps: int = 20
    two_player: bool = False


@dataclass(slots=True)
class GameResult:
    """Result returned when a game ends (or is quit)."""

    game_name: str
    score: int = 0
    player2_score: int | None = None
    winner: str | None = None  # "P1", "P2", "DRAW", or None
    duration_sec: float = 0.0
    metadata: dict[str, object] = field(default_factory=dict)


class Game(ABC):
    """Abstract base class that every arcade game must implement.

    The Dungeon Hub Hybrid Launcher will:
    1. Instantiate the game with a GameConfig
    2. Call setup(width, height)
    3. Run a loop: handle_input → update(dt) → render
    4. Call get_result() and teardown() on exit
    """

    name: str
    description: str
    supports_two_player: bool = False

    def __init__(self, config: GameConfig) -> None:
        self.config = config
        self.is_running: bool = True

    @abstractmethod
    def setup(self, width: int, height: int) -> None:
        """Called once before the game loop starts.

        Args:
            width: Terminal width in columns (from stdscr.getmaxyx()).
            height: Terminal height in rows.
        """

    @abstractmethod
    def handle_input(self, key: int) -> None:
        """Process a single key press (curses KEY_* or ord(char)).

        Must be non-blocking friendly; the hub polls getch().
        """

    @abstractmethod
    def update(self, dt: float) -> None:
        """Advance pure game logic by ``dt`` seconds.

        This method must not touch curses. It is unit-testable.
        """

    @abstractmethod
    def render(self, stdscr: curses.window) -> None:
        """Draw the current frame using only noutrefresh-compatible calls.

        Prefer stdscr.noutrefresh() and let the hub call doupdate().
        Never call stdscr.refresh() inside a tight loop.
        """

    @abstractmethod
    def get_result(self) -> GameResult:
        """Return the final result when the game ends or is quit."""

    def teardown(self) -> None:
        """Optional cleanup (restore state, free resources). Default is no-op."""
        pass


# Simple registry used by the hub (stub for standalone development)
class GameRegistry:
    """Minimal registry so games can be discovered without importing the hub."""

    _games: dict[int, type[Game]] = {}

    @classmethod
    def register(cls, cell: int):
        def decorator(game_cls: type[Game]) -> type[Game]:
            cls._games[cell] = game_cls
            return game_cls

        return decorator

    @classmethod
    def get(cls, cell: int) -> type[Game] | None:
        return cls._games.get(cell)
