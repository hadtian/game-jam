"""Tests for the pure Python Tetris game logic."""

import pytest

from arcade.games.tetris_logic import Piece, TetrisGame


def test_board_has_correct_dimensions() -> None:
    game = TetrisGame()

    assert len(game.board) == 20
    assert all(len(row) == 10 for row in game.board)


def test_invalid_board_dimensions_raise_error() -> None:
    with pytest.raises(ValueError):
        TetrisGame(width=0)


def test_piece_has_four_cells() -> None:
    piece = Piece("T")

    assert len(piece.cells()) == 4


def test_piece_moves_right() -> None:
    game = TetrisGame()
    original_x = game.current_piece.x

    assert game.move(1, 0)
    assert game.current_piece.x == original_x + 1


def test_piece_cannot_move_through_left_wall() -> None:
    game = TetrisGame()
    game.current_piece = Piece("O", x=0, y=0)

    assert not game.move(-1, 0)


def test_piece_cannot_move_through_right_wall() -> None:
    game = TetrisGame()
    game.current_piece = Piece("O", x=8, y=0)

    assert not game.move(1, 0)


def test_piece_rotates() -> None:
    piece = Piece("T")
    original_rotation = piece.rotation

    game = TetrisGame()
    game.current_piece = piece

    assert game.rotate()
    assert game.current_piece.rotation == original_rotation + 1


def test_complete_line_is_cleared() -> None:
    game = TetrisGame()

    game.board[-1] = ["I"] * game.width

    cleared = game.clear_lines()

    assert cleared == 1
    assert all(cell is None for cell in game.board[0])
    assert game.lines_cleared == 1
    assert game.score == 100


def test_multiple_lines_are_cleared() -> None:
    game = TetrisGame()

    game.board[-1] = ["I"] * game.width
    game.board[-2] = ["O"] * game.width

    cleared = game.clear_lines()

    assert cleared == 2
    assert game.lines_cleared == 2
    assert game.score == 300


def test_hard_drop_locks_piece() -> None:
    game = TetrisGame()
    game.current_piece = Piece("O", x=3, y=0)

    game.hard_drop()

    assert any(cell is not None for row in game.board for cell in row)


def test_game_over_when_spawn_position_is_blocked() -> None:
    game = TetrisGame()
    game.current_piece = Piece("O", x=3, y=0)
    game.next_piece = Piece("O", x=3, y=0)

    game.board[0][4] = "I"

    game.spawn_piece()

    assert game.game_over

def test_piece_cannot_rotate_through_right_wall() -> None:
    game = TetrisGame()
    game.current_piece = Piece("I", x=7, y=5, rotation=1)

    assert not game.rotate()
    assert game.current_piece.rotation == 1

def test_piece_cannot_move_into_locked_block() -> None:
    game = TetrisGame()
    game.current_piece = Piece("O", x=3, y=0)

    game.board[1][5] = "T"

    assert not game.move(1, 0)
    assert game.current_piece.x == 3

def test_level_increases_after_ten_lines() -> None:
    game = TetrisGame()

    for _ in range(10):
        game.board[-1] = ["I"] * game.width
        game.clear_lines()

    assert game.lines_cleared == 10
    assert game.level == 2

def test_soft_drop_moves_piece_down_one_row() -> None:
    game = TetrisGame()
    game.current_piece = Piece("O", x=3, y=0)

    assert game.move(0, 1)
    assert game.current_piece.y == 1


def test_hard_drop_moves_piece_to_bottom() -> None:
    game = TetrisGame()
    game.current_piece = Piece("O", x=3, y=0)

    game.hard_drop()

    assert game.board[18][4] == "O"
    assert game.board[19][4] == "O"

def test_piece_locks_when_it_reaches_bottom() -> None:
    game = TetrisGame()
    game.current_piece = Piece("O", x=3, y=18)

    assert not game.move(0, 1)

    game.tick()

    assert game.board[18][4] == "O"
    assert game.board[19][4] == "O"

def test_game_over_when_new_piece_cannot_spawn() -> None:
    game = TetrisGame()
    game.current_piece = Piece("T", x=3, y=0)
    game.next_piece = Piece("O", x=3, y=0)

    game.board[0][4] = "I"
    game.board[0][5] = "I"
    game.board[1][4] = "I"
    game.board[1][5] = "I"

    game.spawn_piece()

    assert game.game_over

@pytest.mark.parametrize("shape", ["I", "O", "T", "S", "Z", "J", "L"])
def test_piece_returns_to_original_shape_after_four_rotations(
    shape: str,
) -> None:
    piece = Piece(shape)
    original_cells = piece.cells()

    piece.rotation = 4

    assert piece.cells() == original_cells

def test_three_lines_are_cleared() -> None:
    game = TetrisGame()

    for row in range(17, 20):
        game.board[row] = ["I"] * game.width

    cleared = game.clear_lines()

    assert cleared == 3
    assert game.lines_cleared == 3
    assert game.score == 500


def test_four_lines_are_cleared() -> None:
    game = TetrisGame()

    for row in range(16, 20):
        game.board[row] = ["I"] * game.width

    cleared = game.clear_lines()

    assert cleared == 4
    assert game.lines_cleared == 4
    assert game.score == 800

def test_level_increases_after_twenty_lines() -> None:
    game = TetrisGame()

    for _ in range(20):
        game.board[-1] = ["I"] * game.width
        game.clear_lines()

    assert game.lines_cleared == 20
    assert game.level == 3

def test_game_over_prevents_all_piece_actions() -> None:
    game = TetrisGame()
    game.current_piece = Piece("T", x=3, y=5)
    game.game_over = True

    original_x = game.current_piece.x
    original_y = game.current_piece.y
    original_rotation = game.current_piece.rotation
    original_score = game.score

    assert not game.move(1, 0)
    assert not game.rotate()
    assert game.hard_drop() == 0

    assert game.current_piece.x == original_x
    assert game.current_piece.y == original_y
    assert game.current_piece.rotation == original_rotation
    assert game.score == original_score