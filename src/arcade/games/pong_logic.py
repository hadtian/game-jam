from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Literal


class PongState(Enum):
    SERVING = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()


@dataclass(slots=True)
class Vec2:
    x: float
    y: float


@dataclass(slots=True)
class Paddle:
    x: float
    y: float
    height: int = 4
    width: int = 1
    speed: float = 28.0  # cells per second

    def top(self) -> float:
        return self.y

    def bottom(self) -> float:
        return self.y + self.height

    def move(self, dy: float, min_y: float, max_y: float) -> None:
        self.y = max(min_y, min(max_y - self.height, self.y + dy))


@dataclass(slots=True)
class Ball:
    x: float
    y: float
    vx: float
    vy: float
    radius: float = 0.0  # point ball for simplicity

    def reset(
        self,
        cx: float,
        cy: float,
        serve_dir: Literal[-1, 1] = 1,
        speed: float = 22.0,
    ) -> None:
        self.x = cx
        self.y = cy

        angle = random.uniform(-0.6, 0.6)
        normalization = (1 + angle**2) ** 0.5

        self.vx = serve_dir * speed / normalization
        self.vy = angle * speed / normalization


@dataclass(slots=True)
class PongLogic:
    """Complete pure-Python simulation of Pong."""

    width: int
    height: int
    two_player: bool = False
    winning_score: int = 7

    paddle_left: Paddle = field(init=False)
    paddle_right: Paddle = field(init=False)
    ball: Ball = field(init=False)

    score_left: int = 0
    score_right: int = 0
    state: PongState = PongState.SERVING
    serve_to_right: bool = True  # True → serve toward right paddle

    @property
    def level(self) -> int:
        """Increase one level for every 3 points scored."""
        return 1 + (self.score_left + self.score_right) // 3

    @property
    def serve_speed(self) -> float:
        """Ball speed increases with level, up to a safe limit."""
        return min(22.0 + (self.level - 1) * 2.5, 36.0)

    # AI
    ai_reaction: float = 0.65  # 0..1 how perfectly it tracks
    ai_max_speed: float = 22.0

    # Input flags (set by handle_input, consumed in update)
    left_up: bool = False
    left_down: bool = False
    right_up: bool = False
    right_down: bool = False

    def __post_init__(self) -> None:
        self._init_entities()

    def _init_entities(self) -> None:
        margin = 2
        ph = max(3, min(6, self.height // 6))
        cy = self.height / 2 - ph / 2
        self.paddle_left = Paddle(x=margin, y=cy, height=ph)
        self.paddle_right = Paddle(x=self.width - margin - 1, y=cy, height=ph)
        self.ball = Ball(x=self.width / 2, y=self.height / 2, vx=0.0, vy=0.0)
        self.ball.reset(
            self.width / 2,
            self.height / 2,
            1 if self.serve_to_right else -1,
            self.serve_speed,
        )

    def resize(self, width: int, height: int) -> None:
        """Called when terminal size changes mid-game."""
        old_w, old_h = self.width, self.height
        self.width, self.height = width, height
        # Keep relative positions
        if old_w > 0 and old_h > 0:
            self.paddle_left.y = self.paddle_left.y * height / old_h
            self.paddle_right.y = self.paddle_right.y * height / old_h
            self.ball.x = self.ball.x * width / old_w
            self.ball.y = self.ball.y * height / old_h
        self.paddle_left.x = 2
        self.paddle_right.x = width - 3
        ph = max(3, min(6, height // 6))
        self.paddle_left.height = ph
        self.paddle_right.height = ph

    def start_serve(self) -> None:
        self.state = PongState.SERVING
        self.ball.reset(
            self.width / 2,
            self.height / 2,
            1 if self.serve_to_right else -1,
            self.serve_speed,
        )
        # Brief pause is handled by the Game layer if desired

    def launch_ball(self) -> None:
        if self.state == PongState.SERVING:
            self.state = PongState.PLAYING

    def update(self, dt: float) -> None:
        if self.state in (PongState.PAUSED, PongState.GAME_OVER):
            return

        # Move paddles from input
        dy_l = 0.0
        if self.left_up:
            dy_l -= self.paddle_left.speed * dt
        if self.left_down:
            dy_l += self.paddle_left.speed * dt
        self.paddle_left.move(dy_l, 6, self.height - 1)

        if self.two_player:
            dy_r = 0.0
            if self.right_up:
                dy_r -= self.paddle_right.speed * dt
            if self.right_down:
                dy_r += self.paddle_right.speed * dt
            self.paddle_right.move(dy_r, 6, self.height - 1)
        else:
            self._update_ai(dt)

        if self.state != PongState.PLAYING:
            return

        # Integrate ball
        self.ball.x += self.ball.vx * dt
        self.ball.y += self.ball.vy * dt

        # Top / bottom walls
        if self.ball.y <= 6:
            self.ball.y = 6
            self.ball.vy = abs(self.ball.vy)
        elif self.ball.y >= self.height - 2:
            self.ball.y = self.height - 2
            self.ball.vy = -abs(self.ball.vy)

        # Score first — once the ball is past the playfield edge it cannot be saved
        if self.ball.x < 0:
            self.score_right += 1
            self.serve_to_right = False
            self._check_win()
            if self.state != PongState.GAME_OVER:
                self.start_serve()
            return
        if self.ball.x > self.width:
            self.score_left += 1
            self.serve_to_right = True
            self._check_win()
            if self.state != PongState.GAME_OVER:
                self.start_serve()
            return

        # Paddle collisions (simple AABB + reflection with spin)
        self._collide_paddle(self.paddle_left, left=True)
        self._collide_paddle(self.paddle_right, left=False)

    def _collide_paddle(self, paddle: Paddle, left: bool) -> None:
        # Only collide when moving toward the paddle
        if left and self.ball.vx >= 0:
            return
        if not left and self.ball.vx <= 0:
            return

        bx, by = self.ball.x, self.ball.y
        px = paddle.x
        # Require the ball to still be near the paddle face (prevents catching a ball that already passed)
        if left:
            if (
                bx <= px + paddle.width
                and bx >= px - 1.5
                and by >= paddle.top()
                and by <= paddle.bottom()
            ):
                self.ball.x = px + paddle.width
                self._reflect(paddle)
        else:
            if (
                bx >= px
                and bx <= px + paddle.width + 1.5
                and by >= paddle.top()
                and by <= paddle.bottom()
            ):
                self.ball.x = px - 0.01
                self._reflect(paddle)

    def _reflect(self, paddle: Paddle) -> None:
        relative = (self.ball.y - paddle.top()) / max(1, paddle.height)
        spin = (relative - 0.5) * 2.0

        self.ball.vx = -self.ball.vx * 1.03
        self.ball.vy += spin * 12.0

        max_speed = 42.0
        speed = (self.ball.vx**2 + self.ball.vy**2) ** 0.5

        if speed > max_speed:
            scale = max_speed / speed
            self.ball.vx *= scale
            self.ball.vy *= scale

        if abs(self.ball.vx) < 12.0:
            self.ball.vx = 12.0 if self.ball.vx > 0 else -12.0

    def _update_ai(self, dt: float) -> None:
        """Simple predictive AI that tracks the ball with some lag/imperfection."""
        target_y = self.ball.y - self.paddle_right.height / 2
        # Only react strongly when ball is coming toward AI
        if self.ball.vx > 0:
            # Predict intercept roughly
            dist = self.paddle_right.x - self.ball.x
            if self.ball.vx != 0:
                t = dist / self.ball.vx
                pred_y = self.ball.y + self.ball.vy * t
                target_y = pred_y - self.paddle_right.height / 2
            # Add noise / reaction lag
            target_y += (random.random() - 0.5) * (1.0 - self.ai_reaction) * 6.0
        else:
            # Return to center slowly
            target_y = self.height / 2 - self.paddle_right.height / 2

        center = self.paddle_right.y + self.paddle_right.height / 2
        desired = target_y + self.paddle_right.height / 2
        diff = desired - center
        max_step = self.ai_max_speed * dt
        step = max(-max_step, min(max_step, diff))
        self.paddle_right.move(step, 6, self.height - 1)

    def _check_win(self) -> None:
        if (
            self.score_left >= self.winning_score
            or self.score_right >= self.winning_score
        ):
            self.state = PongState.GAME_OVER

    def toggle_pause(self) -> None:
        if self.state == PongState.PLAYING:
            self.state = PongState.PAUSED
        elif self.state == PongState.PAUSED:
            self.state = PongState.PLAYING

    def winner(self) -> str | None:
        if self.state != PongState.GAME_OVER:
            return None
        if self.score_left > self.score_right:
            return "P1"
        if self.score_right > self.score_left:
            return "P2"
        return "DRAW"
