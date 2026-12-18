"""Curses interface for Breakout (Cell 03)."""
from __future__ import annotations

import curses
import time

from .base import Game, GameConfig, GameRegistry, GameResult
from .breakout_logic import BreakoutLogic, BreakoutState


@GameRegistry.register(cell=3)
class Breakout(Game):
    """Terminal Breakout — destroy every brick before losing all lives."""

    name = "Breakout"
    description = "Destroy all the colorful bricks before you run out of lives."
    supports_two_player = False

    def __init__(self, config: GameConfig) -> None:
        super().__init__(config)
        self.logic: BreakoutLogic | None = None
        self._start_time = 0.0
        self._width = 80
        self._height = 24
        self._colors_ready = False

    def setup(self, width: int, height: int) -> None:
        self._width, self._height = max(24, width), max(16, height)
        cols = max(5, min(14, (self._width - 8) // 5))
        rows = max(3, min(6, (self._height - 12) // 2))
        self.logic = BreakoutLogic(self._width, self._height, rows, cols, 3)
        self._start_time = time.monotonic()
        self._colors_ready = False
        self.is_running = True

    def handle_input(self, key: int) -> None:
        logic = self.logic
        if logic is None:
            return
        if key in (ord("q"), ord("Q"), 27):
            self.is_running = False
        elif key in (ord("p"), ord("P")):
            logic.toggle_pause()
        elif logic.state not in (BreakoutState.GAME_OVER, BreakoutState.WON):
            if key in (ord("a"), ord("A"), curses.KEY_LEFT):
                logic.move_paddle(-1)
            elif key in (ord("d"), ord("D"), curses.KEY_RIGHT):
                logic.move_paddle(1)
            elif key in (ord(" "), curses.KEY_ENTER, 10, 13):
                logic.launch_ball()

    def update(self, dt: float) -> None:
        if self.logic is not None:
            self.logic.update(dt)

    def render(self, stdscr: curses.window) -> None:
        logic = self.logic
        if logic is None:
            return
        height, width = stdscr.getmaxyx()
        if (width, height) != (self._width, self._height):
            self._width, self._height = width, height
            logic.resize(width, height)

        self._ensure_colors()
        stdscr.erase()
        title_rows = (
            "#####  ####   ###    #   #  #####  #   #  #####",
            "#      #   #  #  #   ## ##  #      #   #    #  ",
            "#####  ####   #  #   # # #  #####  #####    #  ",
            "    #  #  #   #  #   #   #  #      #   #    #  ",
            "#####  #   #  ###    #   #  #####  #   #    #  ",
        )
        if width >= 50 and height >= 16:
            for row, line in enumerate(title_rows):
                self._addstr(stdscr, row, max(1, (width - len(line)) // 2),
                             line, self._pair(8) | curses.A_BOLD)
        else:
            title = "B R E A K O U T"
            self._addstr(stdscr, 1, max(1, (width - len(title)) // 2),
                         title, self._pair(8) | curses.A_BOLD)

        hud = (f" SCORE {logic.score:06d}   LIVES {logic.lives_left}/{logic.lives}"
               f"   BRICKS {logic.bricks_remaining():02d} ")
        self._addstr(stdscr, 5, max(1, (width - len(hud)) // 2),
                     hud, self._pair(8) | curses.A_BOLD)

        left, right = 1, width - 2
        top, bottom = BreakoutLogic.COURT_TOP, height - 2
        self._draw_frame(stdscr, left, top, right, bottom)

        for brick in logic.bricks:
            if brick.alive:
                color = self._pair(brick.color_pair) | curses.A_BOLD
                for dx in range(brick.width):
                    x = brick.x + dx
                    if left < x < right and top < brick.y < bottom:
                        self._addch(stdscr, brick.y, x, "=", color)

        py, px = round(logic.paddle.y), round(logic.paddle.x)
        for dx in range(logic.paddle.width):
            if left < px + dx < right and top < py < bottom:
                self._addch(stdscr, py, px + dx, "=", self._pair(7) | curses.A_BOLD)

        bx, by = round(logic.ball.x), round(logic.ball.y)
        if left < bx < right and top < by < bottom:
            self._addch(stdscr, by, bx, "O", self._pair(9) | curses.A_BOLD)

        if logic.state == BreakoutState.SERVING:
            status = "A/D or arrows: move   SPACE: launch   P: pause   Q: quit"
        elif logic.state == BreakoutState.PAUSED:
            status = "PAUSED - press P to continue"
        elif logic.state == BreakoutState.GAME_OVER:
            status = "GAME OVER - press Q to return"
        elif logic.state == BreakoutState.WON:
            status = "YOU WIN! - press Q to return"
        else:
            status = "A/D or arrows: move   P: pause   Q: quit"
        self._addstr(stdscr, height - 1, max(1, (width - len(status)) // 2),
                     status[:max(0, width - 2)], self._pair(7) | curses.A_BOLD)
        stdscr.noutrefresh()

    def _draw_frame(self, win: curses.window, left: int, top: int,
                    right: int, bottom: int) -> None:
        color = self._pair(7)
        if right <= left or bottom <= top:
            return
        for x in range(left + 1, right):
            self._addch(win, top, x, "-", color)
            self._addch(win, bottom, x, "-", color)
        for y in range(top + 1, bottom):
            self._addch(win, y, left, "|", color)
            self._addch(win, y, right, "|", color)
        for y, x in ((top, left), (top, right), (bottom, left), (bottom, right)):
            self._addch(win, y, x, "+", color)

    def _ensure_colors(self) -> None:
        if self._colors_ready:
            return
        if curses.has_colors():
            try:
                curses.start_color()
                try:
                    curses.use_default_colors()
                    background = -1
                except curses.error:
                    background = curses.COLOR_BLACK
                # Use vivid 256-color tones when supported; otherwise use
                # the portable 8-color curses palette.
                if getattr(curses, "COLORS", 8) >= 256:
                    palette = (196, 208, 226, 46, 51, 201)
                else:
                    palette = (
                        curses.COLOR_RED, curses.COLOR_YELLOW, curses.COLOR_GREEN,
                        curses.COLOR_CYAN, curses.COLOR_MAGENTA, curses.COLOR_BLUE,
                    )
                for pair_id, foreground in enumerate(palette, start=1):
                    curses.init_pair(pair_id, foreground, background)
                curses.init_pair(7, curses.COLOR_BLUE, background)   # paddle/frame
                curses.init_pair(8, curses.COLOR_YELLOW, background) # title/HUD
                curses.init_pair(9, curses.COLOR_WHITE, background)  # ball
            except curses.error:
                pass
        self._colors_ready = True

    @staticmethod
    def _pair(pair_id: int) -> int:
        if not curses.has_colors():
            return curses.A_NORMAL
        try:
            return curses.color_pair(pair_id)
        except curses.error:
            return curses.A_NORMAL

    @staticmethod
    def _addstr(win: curses.window, y: int, x: int, value: str,
                attr: int = 0) -> None:
        try:
            height, width = win.getmaxyx()
            if 0 <= y < height and 0 <= x < width - 1:
                win.addstr(y, x, value[:width - x - 1], attr)
        except curses.error:
            pass

    @staticmethod
    def _addch(win: curses.window, y: int, x: int, value: str,
               attr: int = 0) -> None:
        try:
            height, width = win.getmaxyx()
            if 0 <= y < height and 0 <= x < width - 1:
                win.addch(y, x, value, attr)
        except curses.error:
            pass

    def get_result(self) -> GameResult:
        duration = time.monotonic() - self._start_time if self._start_time else 0.0
        logic = self.logic
        if logic is None:
            return GameResult(game_name=self.name, duration_sec=duration)
        return GameResult(
            game_name=self.name,
            score=logic.score,
            winner="P1" if logic.state == BreakoutState.WON else None,
            duration_sec=duration,
            metadata={
                "lives_left": logic.lives_left,
                "bricks_remaining": logic.bricks_remaining(),
                "state": logic.state.name,
            },
        )

    def teardown(self) -> None:
        self.logic = None


def _standalone_main() -> None:
    def main(stdscr: curses.window) -> None:
        curses.curs_set(0)
        stdscr.nodelay(True)
        stdscr.keypad(True)
        config = GameConfig(fps=30)
        game = Breakout(config)
        height, width = stdscr.getmaxyx()
        game.setup(width, height)
        previous = time.monotonic()
        while game.is_running:
            now = time.monotonic()
            dt = min(0.05, now - previous)
            previous = now
            key = stdscr.getch()
            if key != -1:
                game.handle_input(key)
            game.update(dt)
            game.render(stdscr)
            curses.doupdate()
            time.sleep(max(0.0, 1.0 / config.fps - (time.monotonic() - now)))
        game.teardown()
    curses.wrapper(main)


if __name__ == "__main__":
    _standalone_main()
