"""Pure-Python game logic for Snake.

This module has no curses or terminal dependencies. The UI can read the public
state (snake, food, score, direction, game_over, won) and send directions.
Compatible with Python 3.10+.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from random import Random


@dataclass(frozen=True, slots=True)
class Point:
    """A cell coordinate on the board."""

    x: int
    y: int


class Direction(Enum):
    """Possible movement directions."""

    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

    @property
    def opposite(self) -> "Direction":
        """Return the direction directly opposite to this one."""
        return {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }[self]


class SnakeGame:
    """State and rules for a grid-based Snake game."""

    POINTS_PER_FOOD = 10
    MIN_MOVE_INTERVAL = 0.06
    SPEED_FACTOR_PER_FOOD = 0.96

    def __init__(
        self,
        width: int,
        height: int,
        *,
        initial_length: int = 3,
        move_interval: float = 0.16,
        rng: Random | None = None,
    ) -> None:
        if width < 4 or height < 3:
            raise ValueError("Board must be at least 4 cells wide and 3 cells high.")
        if initial_length < 1 or initial_length >= width:
            raise ValueError(
                "initial_length must be at least 1 and smaller than width."
            )
        if move_interval <= 0:
            raise ValueError("move_interval must be greater than zero.")

        self.width = width
        self.height = height
        self.initial_length = initial_length
        self.base_move_interval = move_interval
        self._rng = rng if rng is not None else random.Random()
        self.reset()

    def reset(self) -> None:
        """Start a fresh game using the same board and random generator."""
        center_x = self.width // 2
        center_y = self.height // 2
        self.snake: list[Point] = [
            Point(center_x - offset, center_y)
            for offset in range(self.initial_length)
        ]
        self.direction = Direction.RIGHT
        self.next_direction = Direction.RIGHT
        self.score = 0
        self.foods_eaten = 0
        self.elapsed = 0.0
        self.game_over = False
        self.won = False
        self.food: Point | None = self._spawn_food()

    @property
    def move_interval(self) -> float:
        """Current time between movement steps, decreasing as the snake grows."""
        interval = self.base_move_interval * (
            self.SPEED_FACTOR_PER_FOOD ** self.foods_eaten
        )
        return max(self.MIN_MOVE_INTERVAL, interval)

    @property
    def level(self) -> int:
        """A simple level counter: one level per five foods."""
        return self.foods_eaten // 5 + 1

    @property
    def is_running(self) -> bool:
        """Whether the game can still advance."""
        return not self.game_over and not self.won

    def change_direction(self, direction: Direction) -> bool:
        """Queue a legal direction; direct reversal is ignored.

        Returns True when the requested direction was accepted.
        """
        if not self.is_running or direction is self.direction.opposite:
            return False
        if direction is self.next_direction.opposite:
            return False
        self.next_direction = direction
        return True

    def update(self, dt: float) -> None:
        """Advance the game clock by dt seconds, moving when a step is due."""
        if dt < 0:
            raise ValueError("dt cannot be negative.")
        if not self.is_running:
            return

        self.elapsed += dt
        # The cap avoids a long catch-up loop after a paused or stalled UI frame.
        steps = 0
        while self.elapsed >= self.move_interval and self.is_running and steps < 5:
            self.elapsed -= self.move_interval
            self.step()
            steps += 1

        if steps == 5 and self.elapsed >= self.move_interval:
            self.elapsed = 0.0

    def step(self) -> None:
        """Move the snake exactly one cell."""
        if not self.is_running:
            return

        self.direction = self.next_direction
        head = self.snake[0]
        dx, dy = self.direction.value
        new_head = Point(head.x + dx, head.y + dy)

        if not self._inside_board(new_head):
            self.game_over = True
            return

        eating = new_head == self.food
        # Moving into the current tail cell is legal if the tail moves away.
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.game_over = True
            return

        self.snake.insert(0, new_head)
        if eating:
            self.score += self.POINTS_PER_FOOD
            self.foods_eaten += 1
            self.food = self._spawn_food()
            if self.food is None:
                self.won = True
        else:
            self.snake.pop()

    def _inside_board(self, point: Point) -> bool:
        return 0 <= point.x < self.width and 0 <= point.y < self.height

    def _spawn_food(self) -> Point | None:
        """Choose a free cell; return None if the snake fills the board."""
        occupied = set(self.snake)
        free_cells = [
            Point(x, y)
            for y in range(self.height)
            for x in range(self.width)
            if Point(x, y) not in occupied
        ]
        if not free_cells:
            return None
        return self._rng.choice(free_cells)

    def get_state(self) -> dict[str, object]:
        """Return a snapshot of the state for a UI or a test."""
        return {
            "width": self.width,
            "height": self.height,
            "snake": tuple(self.snake),
            "head": self.snake[0],
            "food": self.food,
            "direction": self.direction,
            "score": self.score,
            "foods_eaten": self.foods_eaten,
            "level": self.level,
            "move_interval": self.move_interval,
            "game_over": self.game_over,
            "won": self.won,
        }
