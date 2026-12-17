"""Pure Python logic for a classic Tetris game."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

BOARD_WIDTH = 10
BOARD_HEIGHT = 20

# Each shape is represented by occupied (x, y) coordinates.
SHAPES: dict[str, tuple[tuple[int, int], ...]] = {
    "I": ((0, 1), (1, 1), (2, 1), (3, 1)),
    "O": ((1, 0), (2, 0), (1, 1), (2, 1)),
    "T": ((1, 0), (0, 1), (1, 1), (2, 1)),
    "S": ((1, 0), (2, 0), (0, 1), (1, 1)),
    "Z": ((0, 0), (1, 0), (1, 1), (2, 1)),
    "J": ((0, 0), (0, 1), (1, 1), (2, 1)),
    "L": ((2, 0), (0, 1), (1, 1), (2, 1)),
}


@dataclass
class Piece:
    """A falling Tetris piece."""

    shape: str
    x: int = 3
    y: int = 0
    rotation: int = 0

    def cells(self) -> tuple[tuple[int, int], ...]:
        """Return the piece's occupied cells after rotation."""
        cells = SHAPES[self.shape]

        for _ in range(self.rotation % 4):
            cells = tuple((3 - y, x) for x, y in cells)

        min_x = min(x for x, _ in cells)
        min_y = min(y for _, y in cells)

        return tuple((x - min_x, y - min_y) for x, y in cells)


@dataclass
class TetrisGame:
    """Classic Tetris rules without terminal or rendering dependencies."""

    width: int = BOARD_WIDTH
    height: int = BOARD_HEIGHT
    board: list[list[str | None]] = field(default_factory=list)
    score: int = 0
    lines_cleared: int = 0
    level: int = 1
    game_over: bool = False
    current_piece: Piece | None = None
    next_piece: Piece | None = None

    def __post_init__(self) -> None:
        """Initialize an empty board and the first pieces."""
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Board dimensions must be positive.")

        if not self.board:
            self.board = [[None for _ in range(self.width)] for _ in range(self.height)]

        if self.current_piece is None:
            self.current_piece = self._new_piece()

        if self.next_piece is None:
            self.next_piece = self._new_piece()

        if self.collides(self.current_piece):
            self.game_over = True

    def _new_piece(self) -> Piece:
        """Create a random piece."""
        return Piece(shape=random.choice(tuple(SHAPES)))

    def collides(self, piece: Piece) -> bool:
        """Check whether a piece overlaps a wall or locked cell."""
        for x, y in piece.cells():
            board_x = piece.x + x
            board_y = piece.y + y

            if board_x < 0 or board_x >= self.width:
                return True

            if board_y >= self.height:
                return True

            if board_y >= 0 and self.board[board_y][board_x] is not None:
                return True

        return False

    def move(self, dx: int, dy: int) -> bool:
        """Move the active piece if the destination is valid."""
        if self.game_over or self.current_piece is None:
            return False

        candidate = Piece(
            shape=self.current_piece.shape,
            x=self.current_piece.x + dx,
            y=self.current_piece.y + dy,
            rotation=self.current_piece.rotation,
        )

        if self.collides(candidate):
            return False

        self.current_piece = candidate
        return True

    def rotate(self) -> bool:
        """Rotate the active piece clockwise."""
        if self.game_over or self.current_piece is None:
            return False

        candidate = Piece(
            shape=self.current_piece.shape,
            x=self.current_piece.x,
            y=self.current_piece.y,
            rotation=self.current_piece.rotation + 1,
        )

        # Basic wall/floor collision handling; no advanced wall kicks.
        if self.collides(candidate):
            return False

        self.current_piece = candidate
        return True

    def lock_piece(self) -> None:
        """Lock the active piece into the board."""
        if self.current_piece is None:
            return

        for x, y in self.current_piece.cells():
            board_x = self.current_piece.x + x
            board_y = self.current_piece.y + y

            if board_y < 0:
                self.game_over = True
                return

            self.board[board_y][board_x] = self.current_piece.shape

        self.clear_lines()
        self.spawn_piece()

    def clear_lines(self) -> int:
        """Remove complete rows and update score and level."""
        remaining_rows = [
            row for row in self.board if any(cell is None for cell in row)
        ]

        cleared = self.height - len(remaining_rows)

        if cleared:
            empty_rows: list[list[str | None]] = [
                [None for _ in range(self.width)]
                for _ in range(cleared)
            ]
            self.board = empty_rows + remaining_rows

            self.lines_cleared += cleared
            self.score += (0, 100, 300, 500, 800)[cleared]
            self.level = self.lines_cleared // 10 + 1

        return cleared

    def spawn_piece(self) -> None:
        """Move the next piece into play and prepare another one."""
        self.current_piece = self.next_piece
        self.next_piece = self._new_piece()

        if self.current_piece is not None and self.collides(self.current_piece):
            self.game_over = True

    def hard_drop(self) -> int:
        """Drop the active piece to the lowest valid position."""
        if self.game_over or self.current_piece is None:
            return 0

        distance = 0

        while self.move(0, 1):
            distance += 1

        self.score += distance * 2
        self.lock_piece()
        return distance

    def tick(self) -> None:
        """Advance the falling piece by one row or lock it."""
        if self.game_over:
            return

        if not self.move(0, 1):
            self.lock_piece()
