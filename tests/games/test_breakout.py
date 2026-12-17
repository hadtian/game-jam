"""Unit tests for Breakout logic; no curses terminal is required."""
from __future__ import annotations

from arcade.games.breakout_logic import BreakoutLogic, BreakoutState


def make_logic() -> BreakoutLogic:
    return BreakoutLogic(width=80, height=24, rows=3, cols=6, lives=3)


def test_initial_state() -> None:
    game = make_logic()
    assert game.state == BreakoutState.SERVING
    assert game.score == 0
    assert game.lives_left == 3
    assert len(game.bricks) == 18
    assert all(brick.alive for brick in game.bricks)


def test_paddle_clamps_to_both_edges() -> None:
    game = make_logic()
    game.paddle.move(-1000, 2, game.court_right - 1)
    assert game.paddle.x == 2
    game.paddle.move(1000, 2, game.court_right - 1)
    assert game.paddle.right() <= game.court_right - 1


def test_paddle_moves_and_ball_follows_during_serve() -> None:
    game = make_logic()
    old_x = game.paddle.x
    game.move_paddle(1)
    assert game.paddle.x > old_x
    assert game.ball.x == game.paddle.x + game.paddle.width / 2


def test_legacy_movement_flags_remain_supported() -> None:
    game = make_logic()
    game.move_right = True
    old_x = game.paddle.x
    game.update(0.1)
    assert game.paddle.x > old_x


def test_launch_changes_state_and_direction() -> None:
    game = make_logic()
    game.launch_ball()
    assert game.state == BreakoutState.PLAYING
    assert game.ball.vy < 0


def test_losing_ball_costs_one_life_and_resets_serve() -> None:
    game = make_logic()
    game.launch_ball()
    game.ball.y = game.court_bottom
    game.ball.vy = 10
    game.update(0.01)
    assert game.lives_left == 2
    assert game.state == BreakoutState.SERVING


def test_losing_final_life_ends_game() -> None:
    game = make_logic()
    game.lives_left = 1
    game.launch_ball()
    game.ball.y = game.court_bottom
    game.ball.vy = 10
    game.update(0.01)
    assert game.state == BreakoutState.GAME_OVER
    assert game.lives_left == 0


def test_brick_collision_scores_and_removes_brick() -> None:
    game = make_logic()
    brick = game.bricks[0]
    game.launch_ball()
    game.ball.x = brick.x + brick.width / 2
    game.ball.y = brick.y + 0.1
    game.ball.vx = 0
    game.ball.vy = -5
    game.update(0.001)
    assert not brick.alive
    assert game.score == brick.points


def test_horizontal_brick_collision_reflects_x_velocity() -> None:
    game = make_logic()
    brick = game.bricks[0]
    game.launch_ball()
    game.ball.x = brick.x - 0.4
    game.ball.y = brick.y + 0.1
    game.ball.vx = 10
    game.ball.vy = 0
    game._collide_bricks(brick.x - 1.0, game.ball.y)
    assert not brick.alive
    assert game.ball.vx < 0


def test_destroying_all_bricks_wins() -> None:
    game = make_logic()
    for brick in game.bricks:
        brick.alive = False
    game.launch_ball()
    game.update(0.01)
    assert game.state == BreakoutState.WON


def test_pause_freezes_ball() -> None:
    game = make_logic()
    game.launch_ball()
    game.toggle_pause()
    position = (game.ball.x, game.ball.y)
    game.update(0.5)
    assert (game.ball.x, game.ball.y) == position


def test_side_wall_bounces_ball() -> None:
    game = make_logic()
    game.launch_ball()
    game.ball.x = 1.5
    game.ball.vx = -10
    game.ball.vy = 0
    game.update(0.01)
    assert game.ball.vx > 0


def test_bricks_remaining_counts_live_bricks() -> None:
    game = make_logic()
    assert game.bricks_remaining() == 18
    game.bricks[0].alive = False
    assert game.bricks_remaining() == 17


def test_resize_updates_playfield_and_paddle() -> None:
    game = make_logic()
    game.resize(100, 30)
    assert game.width == 100
    assert game.height == 30
    assert game.paddle.y == 26
    assert game.ball.x <= game.court_right - 1


def test_brick_rows_use_different_rainbow_colors() -> None:
    game = make_logic()
    assert {brick.color_pair for brick in game.bricks} == {1, 2, 3}
