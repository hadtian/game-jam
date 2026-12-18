"""Pure Python logic for the terminal Breakout game."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum, auto


class BreakoutState(Enum):
    SERVING = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()
    WON = auto()


@dataclass(slots=True)
class Brick:
    x: int
    y: int
    width: int = 4
    height: int = 1
    alive: bool = True
    points: int = 10
    color_pair: int = 1


@dataclass(slots=True)
class Paddle:
    x: float
    y: float
    width: int = 8
    height: int = 1
    speed: float = 36.0

    def left(self) -> float:
        return self.x

    def right(self) -> float:
        return self.x + self.width

    def move(self, dx: float, min_x: float, max_x: float) -> None:
        self.x = max(min_x, min(max_x - self.width, self.x + dx))


@dataclass(slots=True)
class Ball:
    x: float
    y: float
    vx: float
    vy: float

    def reset(self, cx: float, cy: float) -> None:
        self.x, self.y = cx, cy
        self.vx = random.uniform(-6.0, 6.0)
        self.vy = -18.0


@dataclass(slots=True)
class BreakoutLogic:
    """Curses-independent simulation and rules."""
    width: int
    height: int
    rows: int = 5
    cols: int = 10
    lives: int = 3
    paddle: Paddle = field(init=False)
    ball: Ball = field(init=False)
    bricks: list[Brick] = field(default_factory=list)
    score: int = 0
    state: BreakoutState = BreakoutState.SERVING
    lives_left: int = field(init=False)
    move_left: bool = False
    move_right: bool = False

    COURT_LEFT = 1
    COURT_TOP = 7

    def __post_init__(self) -> None:
        self.width = max(24, self.width)
        self.height = max(16, self.height)
        self.rows = max(1, self.rows)
        self.cols = max(1, self.cols)
        self.lives_left = self.lives
        self._init_entities()
        self._build_bricks()

    @property
    def court_right(self) -> int:
        return self.width - 2

    @property
    def court_bottom(self) -> int:
        return self.height - 2

    def _init_entities(self) -> None:
        pw = max(6, min(12, self.width // 8))
        py = float(self.height - 4)
        self.paddle = Paddle((self.width - pw) / 2, py, pw)
        self.ball = Ball(self.paddle.x + pw / 2, py - 1, 0.0, -18.0)
        self.ball.reset(self.paddle.x + pw / 2, py - 1)

    def _build_bricks(self) -> None:
        self.bricks.clear()
        margin = 3
        cell_w = max(3, (self.width - 2 * margin) // self.cols)
        brick_w = max(2, cell_w - 1)
        total_w = self.cols * cell_w - 1
        start_x = max(2, (self.width - total_w) // 2)
        points = (60, 50, 40, 30, 20, 10)
        for row in range(self.rows):
            for col in range(self.cols):
                self.bricks.append(Brick(
                    x=start_x + col * cell_w,
                    y=self.COURT_TOP + 2 + row,
                    width=brick_w,
                    points=points[row] if row < len(points) else 10,
                    color_pair=(row % 6) + 1,
                ))

    def resize(self, width: int, height: int) -> None:
        old_w, old_h = self.width, self.height
        width, height = max(24, width), max(16, height)
        self.ball.x *= width / old_w
        self.ball.y *= height / old_h
        self.paddle.x *= width / old_w
        self.width, self.height = width, height
        self.paddle.width = max(6, min(12, width // 8))
        self.paddle.y = float(height - 4)
        self.paddle.move(0, 2, self.court_right - 1)
        self.ball.x = max(2, min(self.court_right - 1, self.ball.x))
        self.ball.y = max(self.COURT_TOP + 1, min(self.court_bottom - 1, self.ball.y))
        if self.state == BreakoutState.SERVING and self.score == 0:
            self._build_bricks()
            self.ball.x = self.paddle.x + self.paddle.width / 2
            self.ball.y = self.paddle.y - 1

    def move_paddle(self, direction: int, distance: float = 2.5) -> None:
        if direction not in (-1, 1):
            return
        self.paddle.move(direction * distance, 2, self.court_right - 1)
        if self.state == BreakoutState.SERVING:
            self.ball.x = self.paddle.x + self.paddle.width / 2
            self.ball.y = self.paddle.y - 1

    def start_serve(self) -> None:
        self.state = BreakoutState.SERVING
        self.ball.reset(self.paddle.x + self.paddle.width / 2, self.paddle.y - 1)

    def launch_ball(self) -> None:
        if self.state != BreakoutState.SERVING:
            return
        self.state = BreakoutState.PLAYING
        offset = (self.ball.x - (self.paddle.x + self.paddle.width / 2)) / max(1, self.paddle.width / 2)
        self.ball.vx = max(-12.0, min(12.0, self.ball.vx + offset * 12.0))
        self.ball.vy = -max(14.0, abs(self.ball.vy))

    def update(self, dt: float) -> None:
        if self.state in (BreakoutState.PAUSED, BreakoutState.GAME_OVER, BreakoutState.WON):
            return
        direction = int(self.move_right) - int(self.move_left)
        if direction:
            self.move_paddle(direction, self.paddle.speed * min(dt, 0.05))
        if self.state == BreakoutState.SERVING:
            self.ball.x = self.paddle.x + self.paddle.width / 2
            self.ball.y = self.paddle.y - 1
            return
        if self.state != BreakoutState.PLAYING:
            return

        dt = max(0.0, min(dt, 0.05))
        old_x, old_y = self.ball.x, self.ball.y
        self.ball.x += self.ball.vx * dt
        self.ball.y += self.ball.vy * dt

        if self.ball.x <= 2:
            self.ball.x, self.ball.vx = 2.0, abs(self.ball.vx)
        elif self.ball.x >= self.court_right - 1:
            self.ball.x, self.ball.vx = float(self.court_right - 1), -abs(self.ball.vx)
        if self.ball.y <= self.COURT_TOP + 1:
            self.ball.y, self.ball.vy = float(self.COURT_TOP + 1), abs(self.ball.vy)

        if self.ball.y >= self.court_bottom:
            self.lives_left -= 1
            if self.lives_left <= 0:
                self.state = BreakoutState.GAME_OVER
            else:
                self.start_serve()
            return

        self._collide_paddle()
        self._collide_bricks(old_x, old_y)
        if self.bricks_remaining() == 0:
            self.state = BreakoutState.WON

    def _collide_paddle(self) -> None:
        if self.ball.vy <= 0:
            return
        if (self.paddle.y - 0.5 <= self.ball.y <= self.paddle.y + 1
                and self.paddle.left() - 0.5 <= self.ball.x <= self.paddle.right() + 0.5):
            self.ball.y = self.paddle.y - 0.1
            self.ball.vy = -abs(self.ball.vy)
            offset = (self.ball.x - (self.paddle.x + self.paddle.width / 2)) / max(1, self.paddle.width / 2)
            self.ball.vx = max(-26.0, min(26.0, self.ball.vx + offset * 9.0))
            self._ensure_minimum_speed()

    def _collide_bricks(self, old_x: float, old_y: float) -> None:
        for brick in self.bricks:
            if not brick.alive:
                continue
            inside = (brick.x - 0.5 <= self.ball.x <= brick.x + brick.width - 0.5
                      and brick.y - 0.5 <= self.ball.y <= brick.y + brick.height - 0.5)
            if not inside:
                continue
            brick.alive = False
            self.score += brick.points
            if old_y < brick.y - 0.5 and self.ball.vy > 0:
                self.ball.vy = -abs(self.ball.vy)
                self.ball.y = brick.y - 0.6
            elif old_y > brick.y + brick.height - 0.5 and self.ball.vy < 0:
                self.ball.vy = abs(self.ball.vy)
                self.ball.y = brick.y + brick.height
            elif old_x < brick.x - 0.5 and self.ball.vx > 0:
                self.ball.vx = -abs(self.ball.vx)
                self.ball.x = brick.x - 0.6
            elif old_x > brick.x + brick.width - 0.5 and self.ball.vx < 0:
                self.ball.vx = abs(self.ball.vx)
                self.ball.x = brick.x + brick.width
            else:
                self.ball.vy = -self.ball.vy
            speed = (self.ball.vx ** 2 + self.ball.vy ** 2) ** 0.5
            target = min(30.0, speed * 1.025)
            if speed:
                self.ball.vx *= target / speed
                self.ball.vy *= target / speed
            break

    def _ensure_minimum_speed(self) -> None:
        speed = (self.ball.vx ** 2 + self.ball.vy ** 2) ** 0.5
        if 0 < speed < 14:
            factor = 14 / speed
            self.ball.vx *= factor
            self.ball.vy *= factor

    def toggle_pause(self) -> None:
        if self.state == BreakoutState.PLAYING:
            self.state = BreakoutState.PAUSED
        elif self.state == BreakoutState.PAUSED:
            self.state = BreakoutState.PLAYING

    def bricks_remaining(self) -> int:
        return sum(brick.alive for brick in self.bricks)
