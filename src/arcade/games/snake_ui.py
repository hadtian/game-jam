"""Continuous, outlined green Snake UI for the terminal."""

from __future__ import annotations

import curses
import random
import time
from typing import Final

from .base import Game, GameConfig, GameRegistry, GameResult
from .snake_logic import Direction, Point, SnakeGame

MIN_WIDTH: Final = 64
MIN_HEIGHT: Final = 25
FPS: Final = 18
CELL_WIDTH: Final = 4
CELL_HEIGHT: Final = 4


class Palette:
    """Curses color-pair identifiers."""

    BORDER = 1
    GREEN = 2
    DARK_GREEN = 3
    BRIGHT_GREEN = 4
    RED = 5
    TEXT = 6


def init_palette() -> None:
    """Set up green shades for the snake and red for the fruit."""
    curses.start_color()
    try:
        curses.use_default_colors()
        background = -1
    except curses.error:
        background = curses.COLOR_BLACK

    if curses.COLORS >= 256:
        color_map = {
            Palette.BORDER: 28,
            Palette.GREEN: 34,
            Palette.DARK_GREEN: 22,
            Palette.BRIGHT_GREEN: 46,
            Palette.RED: 196,
            Palette.TEXT: 40,
        }
    else:
        color_map = {
            Palette.BORDER: curses.COLOR_GREEN,
            Palette.GREEN: curses.COLOR_GREEN,
            Palette.DARK_GREEN: curses.COLOR_GREEN,
            Palette.BRIGHT_GREEN: curses.COLOR_GREEN,
            Palette.RED: curses.COLOR_RED,
            Palette.TEXT: curses.COLOR_GREEN,
        }

    for pair, color in color_map.items():
        try:
            curses.init_pair(pair, color, background)
        except curses.error:
            pass


def put(
    window: curses.window,
    y: int,
    x: int,
    char: str,
    pair: int,
    attr: int = curses.A_NORMAL,
) -> None:
    """Draw one character if it fits inside the terminal."""
    height, width = window.getmaxyx()
    if 0 <= y < height and 0 <= x < width - 1:
        try:
            window.addstr(y, x, char[:1], curses.color_pair(pair) | attr)
        except curses.error:
            pass


def put_text(
    window: curses.window,
    y: int,
    x: int,
    value: str,
    pair: int,
    attr: int = curses.A_NORMAL,
) -> None:
    """Draw clipped single-width text."""
    height, width = window.getmaxyx()
    if not 0 <= y < height or x >= width - 1:
        return
    clipped = value[:max(0, width - x - 1)]
    try:
        window.addstr(y, x, clipped, curses.color_pair(pair) | attr)
    except curses.error:
        pass


TITLE_FONT: Final = {
    "S": ("01111", "10000", "01110", "00001", "11110"),
    "N": ("10001", "11001", "10101", "10011", "10001"),
    "A": ("01110", "10001", "11111", "10001", "10001"),
    "K": ("10001", "10010", "11100", "10010", "10001"),
    "E": ("11111", "10000", "11110", "10000", "11111"),
}


def draw_title(window: curses.window, width: int) -> None:
    """Draw a large SNAKE title above the playfield."""
    title_width = 5 * 5 + 4 * 2
    start_x = max(1, (width - title_width) // 2)
    for row in range(5):
        x = start_x
        for letter in "SNAKE":
            for bit in TITLE_FONT[letter][row]:
                if bit == "1":
                    put(window, row, x, "#", Palette.BRIGHT_GREEN, curses.A_BOLD)
                x += 1
            x += 2


def draw_hud(window: curses.window, game: SnakeGame, width: int) -> None:
    """Draw score, level, length and controls."""
    stats = (
        f"SCORE {game.score:05d}   |   LEVEL {game.level:02d}"
        f"   |   LENGTH {len(game.snake):03d}"
    )
    help_line = "ARROWS / WASD: MOVE    P: PAUSE    R: RESTART    Q: QUIT"
    put_text(window, 5, max(1, (width - len(stats)) // 2), stats, Palette.TEXT)
    put_text(
        window, 6, max(1, (width - len(help_line)) // 2),
        help_line, Palette.TEXT,
    )


def draw_border(
    window: curses.window, top: int, left: int, bottom: int, right: int
) -> None:
    """Draw the thin rectangular playfield border."""
    for x in range(left + 1, right):
        put(window, top, x, "-", Palette.BORDER)
        put(window, bottom, x, "-", Palette.BORDER)
    for y in range(top + 1, bottom):
        put(window, y, left, "|", Palette.BORDER)
        put(window, y, right, "|", Palette.BORDER)
    for y, x in (
        (top, left), (top, right), (bottom, left), (bottom, right)
    ):
        put(window, y, x, "+", Palette.BORDER)


def draw_grass(
    window: curses.window, top: int, left: int, right: int, bottom: int
) -> None:
    """Draw sparse, dim green grass marks."""
    rng = random.Random(731)
    area = max(1, (right - left) * (bottom - top))
    for _ in range(max(12, area // 22)):
        x = rng.randrange(left + 1, right)
        y = rng.randrange(top + 1, bottom)
        put(window, y, x, rng.choice(".,'`"), Palette.DARK_GREEN)


def expanded_snake(
    game: SnakeGame, left: int, top: int
) -> tuple[set[tuple[int, int]], dict[tuple[int, int], int]]:
    """Expand logical snake cells into a continuous four-by-four body."""
    occupied: set[tuple[int, int]] = set()
    owners: dict[tuple[int, int], int] = {}
    for index, point in enumerate(game.snake):
        x0 = left + 1 + point.x * CELL_WIDTH
        y0 = top + 1 + point.y * CELL_HEIGHT
        for dy in range(CELL_HEIGHT):
            for dx in range(CELL_WIDTH):
                pos = (x0 + dx, y0 + dy)
                occupied.add(pos)
                owners[pos] = index
    return occupied, owners


def draw_snake(
    window: curses.window,
    game: SnakeGame,
    frame: int,
    left: int,
    top: int,
) -> None:
    """Draw a continuous four-character-wide snake with only an outer outline."""
    occupied, _owners = expanded_snake(game, left, top)
    rng = random.Random(frame // 3 + game.foods_eaten * 97)
    texture = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ@#$%&*+="
    interior_shades = (
        Palette.DARK_GREEN, Palette.GREEN, Palette.GREEN, Palette.BRIGHT_GREEN
    )

    for x, y in occupied:
        up = (x, y - 1) not in occupied
        down = (x, y + 1) not in occupied
        left_edge = (x - 1, y) not in occupied
        right_edge = (x + 1, y) not in occupied

        if (up or down) and (left_edge or right_edge):
            char = "+"
            pair = Palette.BRIGHT_GREEN
            attr = curses.A_BOLD
        elif up or down:
            char = "-"
            pair = Palette.BRIGHT_GREEN
            attr = curses.A_BOLD
        elif left_edge or right_edge:
            char = "|"
            pair = Palette.BRIGHT_GREEN
            attr = curses.A_BOLD
        else:
            char = rng.choice(texture)
            pair = interior_shades[rng.randrange(len(interior_shades))]
            attr = curses.A_NORMAL

        put(window, y, x, char, pair, attr)

    # Eyes are drawn over the green head, facing the current travel direction.
    head = game.snake[0]
    hx = left + 1 + head.x * CELL_WIDTH
    hy = top + 1 + head.y * CELL_HEIGHT
    eye_positions = {
        Direction.RIGHT: ((hx + 2, hy + 1), (hx + 2, hy + 2)),
        Direction.LEFT: ((hx + 1, hy + 1), (hx + 1, hy + 2)),
        Direction.UP: ((hx + 1, hy + 1), (hx + 2, hy + 1)),
        Direction.DOWN: ((hx + 1, hy + 2), (hx + 2, hy + 2)),
    }[game.direction]
    for eye_x, eye_y in eye_positions:
        put(window, eye_y, eye_x, "o", Palette.BRIGHT_GREEN, curses.A_BOLD)


def cell_origin(point: Point, left: int, top: int) -> tuple[int, int]:
    """Return the top-left coordinate of a logical board cell."""
    return (
        left + 1 + point.x * CELL_WIDTH,
        top + 1 + point.y * CELL_HEIGHT,
    )


def draw_food(
    window: curses.window, food: Point | None, left: int, top: int
) -> None:
    """Draw a small red fruit with a green leaf, like the reference image."""
    if food is None:
        return
    x, y = cell_origin(food, left, top)
    put_text(window, y, x, " ^ ", Palette.BRIGHT_GREEN, curses.A_BOLD)
    put_text(window, y + 1, x, "(##)", Palette.RED, curses.A_BOLD)
    put_text(window, y + 2, x, " \\/ ", Palette.RED, curses.A_BOLD)
    put_text(window, y + 3, x, "  ", Palette.RED)


def draw_overlay(
    window: curses.window, message: str, submessage: str
) -> None:
    """Draw a centered pause or end-of-game message."""
    height, width = window.getmaxyx()
    y = height // 2
    put_text(
        window, y, max(1, (width - len(message)) // 2),
        message, Palette.BRIGHT_GREEN, curses.A_BOLD,
    )
    put_text(
        window, y + 1, max(1, (width - len(submessage)) // 2),
        submessage, Palette.TEXT,
    )


def render(
    window: curses.window, game: SnakeGame, frame: int, paused: bool
) -> None:
    """Render a complete frame without intermediate screen refreshes."""
    height, width = window.getmaxyx()
    window.erase()

    if width < MIN_WIDTH or height < MIN_HEIGHT:
        warning = f"Resize terminal to at least {MIN_WIDTH}x{MIN_HEIGHT}."
        put_text(window, height // 2, 1, warning, Palette.RED)
        window.noutrefresh()
        return

    top, left = 8, 2
    bottom, right = height - 2, width - 3
    draw_title(window, width)
    draw_hud(window, game, width)
    draw_border(window, top, left, bottom, right)
    draw_grass(window, top, left, right, bottom)
    draw_food(window, game.food, left, top)
    draw_snake(window, game, frame, left, top)

    if paused:
        draw_overlay(window, "[ PAUSED ]", "Press P to continue")
    elif game.game_over:
        draw_overlay(window, "[ GAME OVER ]", "Press R to restart  |  Q to quit")
    elif game.won:
        draw_overlay(window, "[ YOU WIN ]", "Press R to restart  |  Q to quit")

    window.noutrefresh()


def handle_key(key: int, game: SnakeGame) -> str | None:
    """Translate keyboard input; restart and quit also work after game over."""
    if 0 <= key <= 255:
        key = ord(chr(key).lower())

    movement = {
        curses.KEY_UP: Direction.UP,
        curses.KEY_DOWN: Direction.DOWN,
        curses.KEY_LEFT: Direction.LEFT,
        curses.KEY_RIGHT: Direction.RIGHT,
        ord("w"): Direction.UP,
        ord("s"): Direction.DOWN,
        ord("a"): Direction.LEFT,
        ord("d"): Direction.RIGHT,
    }
    if key in movement:
        game.change_direction(movement[key])
    elif key in (ord("q"), 27):
        return "quit"
    elif key == ord("r"):
        return "restart"
    elif key == ord("p"):
        return "pause"
    return None


@GameRegistry.register(cell=1)
class Snake(Game):
    """Snake game plugin for Dungeon Hub cell 01."""

    name = "Snake"
    description = "A classic Snake game in the dungeon."
    supports_two_player = False

    def __init__(self, config: GameConfig) -> None:
        super().__init__(config)
        self.logic: SnakeGame | None = None
        self._width = 0
        self._height = 0
        self._paused = False
        self._frame = 0
        self._colors_ready = False
        self._start_time = 0.0
        self._board_width = 8
        self._board_height = 6

    def setup(self, width: int, height: int) -> None:
        """Initialize the logic board using the available terminal size."""
        self._width = width
        self._height = height
        if width < MIN_WIDTH or height < MIN_HEIGHT:
            self._board_width, self._board_height = 8, 6
        else:
            top, left = 8, 2
            bottom, right = height - 2, width - 3
            self._board_width = max(4, (right - left - 1) // CELL_WIDTH)
            self._board_height = max(3, (bottom - top - 1) // CELL_HEIGHT)

        self.logic = SnakeGame(self._board_width, self._board_height)
        self._paused = False
        self._frame = 0
        self._colors_ready = False
        self._start_time = time.monotonic()
        self.is_running = True

    def handle_input(self, key: int) -> None:
        """Handle movement and standard Hub controls without blocking."""
        if self.logic is None:
            return

        command = handle_key(key, self.logic)
        if command == "quit":
            self.is_running = False
        elif command == "restart":
            self.logic.reset()
            self._paused = False
            self._start_time = time.monotonic()
        elif command == "pause" and self.logic.is_running:
            self._paused = not self._paused

    def update(self, dt: float) -> None:
        """Advance Snake logic; pause freezes the simulation."""
        if self.logic is not None and not self._paused:
            self.logic.update(dt)
        self._frame += 1

    def render(self, stdscr: curses.window) -> None:
        """Render one frame; the Hub owns the final curses.doupdate call."""
        if self.logic is None:
            return
        if not self._colors_ready:
            init_palette()
            self._colors_ready = True
        height, width = stdscr.getmaxyx()
        if width != self._width or height != self._height:
            self._width, self._height = width, height
        render(stdscr, self.logic, self._frame, self._paused)

    def get_result(self) -> GameResult:
        """Return the current score and completion state to the Hub."""
        duration = time.monotonic() - self._start_time if self._start_time else 0.0
        logic = self.logic
        if logic is None:
            return GameResult(game_name=self.name, duration_sec=duration)
        return GameResult(
            game_name=self.name,
            score=logic.score,
            duration_sec=duration,
            metadata={
                "length": len(logic.snake),
                "foods_eaten": logic.foods_eaten,
                "level": logic.level,
                "won": logic.won,
                "game_over": logic.game_over,
            },
        )

    def teardown(self) -> None:
        """Release the logic state before the Hub resumes."""
        self.logic = None
        self._paused = False


def _standalone_main() -> None:
    """Optional standalone runner using the same Game plugin implementation."""
    def main(stdscr: curses.window) -> None:
        curses.curs_set(0)
        stdscr.nodelay(True)
        stdscr.keypad(True)
        config = GameConfig(fps=FPS)
        game = Snake(config)
        height, width = stdscr.getmaxyx()
        game.setup(width, height)
        previous_time = time.monotonic()
        frame_interval = 1.0 / max(1, config.fps)
        while game.is_running:
            loop_start = time.monotonic()
            key = stdscr.getch()
            while key != -1:
                game.handle_input(key)
                key = stdscr.getch()
            now = time.monotonic()
            dt = min(now - previous_time, 0.1)
            previous_time = now
            game.update(dt)
            game.render(stdscr)
            curses.doupdate()
            delay = frame_interval - (time.monotonic() - loop_start)
            if delay > 0:
                time.sleep(delay)
        game.teardown()

    curses.wrapper(main)


if __name__ == "__main__":
    _standalone_main()
