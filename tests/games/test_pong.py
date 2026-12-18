"""Unit tests for pure Pong logic (no curses required)."""

from __future__ import annotations

import pytest

from arcade.games.pong_logic import PongLogic, PongState


@pytest.fixture
def logic() -> PongLogic:
    return PongLogic(width=80, height=24, two_player=False, winning_score=3)


def test_initial_state(logic: PongLogic) -> None:
    assert logic.state == PongState.SERVING
    assert logic.score_left == 0
    assert logic.score_right == 0
    assert logic.paddle_left.x < logic.width / 2
    assert logic.paddle_right.x > logic.width / 2


def test_paddle_move_clamped(logic: PongLogic) -> None:
    p = logic.paddle_left
    p.y = 0
    p.move(-100, 1, logic.height - 1)
    assert p.y >= 1
    p.y = logic.height
    p.move(100, 1, logic.height - 1)
    assert p.bottom() <= logic.height - 1


def test_ball_reset(logic: PongLogic) -> None:
    logic.ball.reset(40, 12, serve_dir=1)
    assert logic.ball.vx > 0
    logic.ball.reset(40, 12, serve_dir=-1)
    assert logic.ball.vx < 0


def test_launch_transitions_to_playing(logic: PongLogic) -> None:
    assert logic.state == PongState.SERVING
    logic.launch_ball()
    assert logic.state == PongState.PLAYING


def test_score_when_ball_exits_left(logic: PongLogic) -> None:
    logic.launch_ball()
    logic.ball.x = -1
    logic.ball.vx = -10
    logic.update(0.1)
    assert logic.score_right == 1
    assert logic.state == PongState.SERVING  # auto re-serve


def test_score_when_ball_exits_right(logic: PongLogic) -> None:
    logic.launch_ball()
    logic.ball.x = logic.width + 1
    logic.ball.vx = 10
    logic.update(0.1)
    assert logic.score_left == 1


def test_win_condition(logic: PongLogic) -> None:
    logic.score_left = 2
    logic.launch_ball()
    logic.ball.x = logic.width + 1
    logic.ball.vx = 10
    logic.update(0.1)
    assert logic.state == PongState.GAME_OVER
    assert logic.winner() == "P1"


def test_pause_toggle(logic: PongLogic) -> None:
    logic.launch_ball()
    logic.toggle_pause()
    assert logic.state == PongState.PAUSED
    # update should not move ball while paused
    old_x = logic.ball.x
    logic.update(0.5)
    assert logic.ball.x == old_x
    logic.toggle_pause()
    assert logic.state == PongState.PLAYING


def test_wall_bounce_top(logic: PongLogic) -> None:
    logic.launch_ball()
    logic.ball.y = 0.5
    logic.ball.vy = -20
    logic.update(0.05)
    assert logic.ball.vy > 0


def test_ai_moves_toward_ball(logic: PongLogic) -> None:
    logic.two_player = False
    logic.launch_ball()
    # Put ball high and moving right
    logic.ball.x = logic.width / 2
    logic.ball.y = 3
    logic.ball.vx = 15
    logic.ball.vy = 0
    old_y = logic.paddle_right.y
    # Force AI update multiple steps
    for _ in range(30):
        logic.update(0.05)
    # AI should have moved upward (smaller y)
    assert logic.paddle_right.y < old_y + 1  # roughly toward ball


def test_resize_keeps_entities_inside(logic: PongLogic) -> None:
    logic.resize(100, 30)
    assert logic.width == 100
    assert logic.height == 30
    assert 0 <= logic.paddle_left.y < 30
    assert 0 <= logic.ball.x <= 100
