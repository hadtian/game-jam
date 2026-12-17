"""Unit tests for SnakeGame."""

import random

import pytest

try:
    from arcade.games.snake_logic import Direction, Point, SnakeGame
except ModuleNotFoundError:
    from snake_logic import Direction, Point, SnakeGame


def make_game(width: int = 12, height: int = 8) -> SnakeGame:
    return SnakeGame(width, height, rng=random.Random(7))


def test_initial_state_and_food_is_free() -> None:
    game = make_game()
    assert len(game.snake) == 3
    assert game.direction is Direction.RIGHT
    assert game.score == 0
    assert game.food not in game.snake
    assert game.is_running


def test_step_moves_one_cell_and_keeps_length() -> None:
    game = make_game()
    old_head = game.snake[0]
    game.step()
    assert game.snake[0] == Point(old_head.x + 1, old_head.y)
    assert len(game.snake) == 3


def test_turning_up_changes_position() -> None:
    game = make_game()
    assert game.change_direction(Direction.UP)
    old_head = game.snake[0]
    game.step()
    assert game.snake[0] == Point(old_head.x, old_head.y - 1)


def test_direct_reverse_is_rejected() -> None:
    game = make_game()
    assert not game.change_direction(Direction.LEFT)
    assert game.next_direction is Direction.RIGHT


def test_two_queued_turns_cannot_reverse_into_body() -> None:
    game = make_game()
    assert game.change_direction(Direction.UP)
    assert not game.change_direction(Direction.LEFT)
    game.step()
    assert game.direction is Direction.UP


def test_eating_food_grows_and_scores() -> None:
    game = make_game()
    head = game.snake[0]
    game.food = Point(head.x + 1, head.y)
    old_length = len(game.snake)
    game.step()
    assert len(game.snake) == old_length + 1
    assert game.score == 10
    assert game.foods_eaten == 1
    assert game.food not in game.snake


def test_speed_increases_after_food() -> None:
    game = make_game()
    old_interval = game.move_interval
    head = game.snake[0]
    game.food = Point(head.x + 1, head.y)
    game.step()
    assert game.move_interval < old_interval


def test_level_increases_every_five_foods() -> None:
    game = make_game()
    assert game.level == 1
    game.foods_eaten = 5
    assert game.level == 2
    game.foods_eaten = 10
    assert game.level == 3


def test_wall_collision_ends_game() -> None:
    game = make_game(6, 5)
    game.snake = [Point(5, 2), Point(4, 2), Point(3, 2)]
    game.step()
    assert game.game_over
    assert not game.is_running


def test_self_collision_ends_game() -> None:
    game = make_game()
    game.snake = [
        Point(3, 3), Point(3, 4), Point(2, 4),
        Point(2, 3), Point(2, 2), Point(3, 2),
    ]
    game.direction = Direction.LEFT
    game.next_direction = Direction.LEFT
    game.step()
    assert game.game_over


def test_moving_into_vacating_tail_cell_is_allowed() -> None:
    game = make_game()
    game.snake = [Point(2, 2), Point(2, 3), Point(1, 3), Point(1, 2)]
    game.direction = Direction.LEFT
    game.next_direction = Direction.LEFT
    game.step()
    assert not game.game_over
    assert game.snake[0] == Point(1, 2)


def test_update_moves_only_after_interval() -> None:
    game = make_game()
    old_head = game.snake[0]
    game.update(game.move_interval / 2)
    assert game.snake[0] == old_head
    game.update(game.move_interval)
    assert game.snake[0] != old_head


def test_negative_delta_is_rejected() -> None:
    with pytest.raises(ValueError):
        make_game().update(-0.1)


def test_reset_restores_initial_state() -> None:
    game = make_game()
    game.score = 50
    game.foods_eaten = 5
    game.game_over = True
    game.reset()
    assert game.score == 0
    assert game.foods_eaten == 0
    assert game.level == 1
    assert not game.game_over
    assert len(game.snake) == 3


def test_invalid_board_dimensions_are_rejected() -> None:
    with pytest.raises(ValueError):
        SnakeGame(3, 8)
    with pytest.raises(ValueError):
        SnakeGame(10, 2)


def test_invalid_initial_length_is_rejected() -> None:
    with pytest.raises(ValueError):
        SnakeGame(8, 6, initial_length=8)


def test_invalid_move_interval_is_rejected() -> None:
    with pytest.raises(ValueError):
        SnakeGame(8, 6, move_interval=0)


def test_state_snapshot_contains_ui_fields() -> None:
    state = make_game().get_state()
    assert state["width"] == 12
    assert state["height"] == 8
    assert "snake" in state
    assert "food" in state
    assert "score" in state
