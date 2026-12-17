"""Pong — Cell 02 (1P vs AI / 2P).

Pure game logic lives in PongLogic / Ball / Paddle.
Curses rendering is isolated in the Pong Game subclass.
"""

from __future__ import annotations

import curses
import time

from .base import Game, GameConfig, GameRegistry, GameResult
from .pong_logic import Paddle, PongLogic, PongState


@GameRegistry.register(cell=2)
class Pong(Game):
    """Terminal Pong — 1P vs AI or local 2P."""

    name = "Pong"
    description = "Classic Pong. Beat the AI or a friend."
    supports_two_player = True

    def __init__(self, config: GameConfig) -> None:
        super().__init__(config)
        self.logic: PongLogic | None = None
        self._start_time: float = 0.0
        self._serve_timer: float = 0.0
        self._width = 80
        self._height = 24
        self._colors_ready = False

    def setup(self, width: int, height: int) -> None:
        self._width = max(40, width)
        self._height = max(12, height)
        self.logic = PongLogic(
            width=self._width,
            height=self._height,
            two_player=self.config.two_player,
        )
        self._start_time = time.monotonic()
        self._serve_timer = 0.8  # brief delay before first serve launches
        self.is_running = True

    def handle_input(self, key: int) -> None:
        if self.logic is None:
            return

        # Quit
        if key in (ord("q"), ord("Q"), 27):  # ESC
            self.is_running = False
            return

        # Pause
        if key in (ord("p"), ord("P")):
            self.logic.toggle_pause()
            return

        # Launch on space / enter while serving
        if self.logic.state == PongState.SERVING:
            if key in (ord(" "), curses.KEY_ENTER, 10, 13):
                self.logic.launch_ball()
            return

        if self.logic.state != PongState.PLAYING:
            return

        # Player 1 (left) — WASD
        if key in (ord("w"), ord("W")):
            self.logic.left_up = True
            self.logic.left_down = False
        elif key in (ord("s"), ord("S")):
            self.logic.left_down = True
            self.logic.left_up = False
        elif key in (ord("a"), ord("A"), ord("d"), ord("D")):
            # horizontal not used, ignore
            pass

        # Player 2 (right) — arrows (or AI ignores)
        if self.config.two_player:
            if key == curses.KEY_UP:
                self.logic.right_up = True
                self.logic.right_down = False
            elif key == curses.KEY_DOWN:
                self.logic.right_down = True
                self.logic.right_up = False

    def update(self, dt: float) -> None:
        if self.logic is None:
            return

        # Clear one-shot movement flags after applying?
        # We keep them sticky while key is conceptually held;
        # for simplicity in terminal we treat as discrete taps with hold simulation.
        # Better: treat as continuous while "pressed", but since getch is polled,
        # we reset after each update and rely on repeated key events if auto-repeat.

        if self.logic.state == PongState.SERVING:
            self._serve_timer -= dt
            if self._serve_timer <= 0:
                self.logic.launch_ball()
                self._serve_timer = 0.0

        self.logic.update(dt)

        # Reset directional flags so continuous hold requires repeated keys
        # (most terminals auto-repeat). For smoother feel we could keep them,
        # but this avoids sticky movement after a single press.
        self.logic.left_up = False
        self.logic.left_down = False
        self.logic.right_up = False
        self.logic.right_down = False

        if self.logic.state == PongState.GAME_OVER:
            # keep running until player quits
            pass

    def render(self, stdscr: curses.window) -> None:
        if self.logic is None:
            return

        h, w = stdscr.getmaxyx()

        if w != self._width or h != self._height:
            self._width, self._height = w, h
            self.logic.resize(w, h)

        self._ensure_colors(stdscr)
        stdscr.erase()

        # Border
        try:
            stdscr.attron(curses.color_pair(5))
            stdscr.border()
            stdscr.attroff(curses.color_pair(5))
        except curses.error:
            pass

        # Large PONG title
        title = [
            "PPPP   OOO  N   N  GGG",
            "P   P O   O NN  N G",
            "PPPP  O   O N N N G  GG",
        ]

        for i, line in enumerate(title):
            x = max(1, (w - len(line)) // 2)
            try:
                stdscr.addstr(
                    1 + i,
                    x,
                    line,
                    curses.color_pair(1) | curses.A_BOLD,
                )
            except curses.error:
                pass

        # Scoreboard
        left_name = "PLAYER 1"
        right_name = "PLAYER 2" if self.config.two_player else "CPU"

        try:
            stdscr.addstr(
                4, 3,
                f"{left_name}: {self.logic.score_left}",
                curses.color_pair(2) | curses.A_BOLD,
            )

            stdscr.addstr(
                4,
                max(1, w - len(right_name) - 12),
                f"{right_name}: {self.logic.score_right}",
                curses.color_pair(3) | curses.A_BOLD,
            )

            level_text = f"LEVEL {self.logic.level}"
            stdscr.addstr(
                4,
                max(1, (w - len(level_text)) // 2),
                level_text,
                curses.color_pair(1) | curses.A_BOLD,
            )
        except curses.error:
            pass

        # Center line
        mid_x = w // 2

        for y in range(6, h - 1):
            try:
                if y % 2 == 0:
                    stdscr.addch(
                        y,
                        mid_x,
                        "|",
                        curses.color_pair(4),
                    )
            except curses.error:
                pass

        # Paddles
        self._draw_paddle(
            stdscr,
            self.logic.paddle_left,
            2,
        )

        self._draw_paddle(
            stdscr,
            self.logic.paddle_right,
            3,
        )

        # Ball
        bx = round(self.logic.ball.x)
        by = round(self.logic.ball.y)

        if 0 < bx < w - 1 and 6 <= by < h - 1:
            try:
                stdscr.addch(
                    by,
                    bx,
                    "O",
                    curses.color_pair(4) | curses.A_BOLD,
                )
            except curses.error:
                pass

        # Status
        if self.logic.state == PongState.PAUSED:
            status = "PAUSED - Press P to resume"

        elif self.logic.state == PongState.SERVING:
            status = "Serving... Press SPACE"

        elif self.logic.state == PongState.GAME_OVER:
            status = f"GAME OVER - {self.logic.winner()} wins! - Q to quit"

        else:
            mode = "2P" if self.config.two_player else "VS AI"
            status = f"{mode} | WASD / Arrows | P: Pause | Q: Quit"

        try:
            stdscr.addstr(
                h - 1,
                max(1, (w - len(status)) // 2),
                status[:w - 2],
                curses.color_pair(5) | curses.A_BOLD,
            )
        except curses.error:
            pass

        stdscr.noutrefresh()

    def _draw_paddle(
        self,
        stdscr: curses.window,
        paddle: Paddle,
        color: int,
    ) -> None:
        x = round(paddle.x)
        y0 = round(paddle.y)

        for i in range(paddle.height):
            y = y0 + i

            if 6 <= y < self._height - 1 and 0 < x < self._width - 1:
                try:
                    stdscr.addch(
                        y,
                        x,
                        "|",
                        curses.color_pair(color) | curses.A_BOLD,
                    )
                except curses.error:
                    pass

    def _ensure_colors(self, stdscr: curses.window) -> None:
        if self._colors_ready:
            return

        if curses.has_colors():
            curses.start_color()

            try:
                curses.use_default_colors()
            except curses.error:
                pass

            try:
                if curses.COLORS >= 256:
                    curses.init_pair(1, 226, -1)  # Yellow
                    curses.init_pair(2, 39, -1)   # Blue
                    curses.init_pair(3, 196, -1)  # Red
                    curses.init_pair(4, 255, -1)  # White
                    curses.init_pair(5, 46, -1)   # Green
                else:
                    curses.init_pair(1, curses.COLOR_YELLOW, -1)
                    curses.init_pair(2, curses.COLOR_BLUE, -1)
                    curses.init_pair(3, curses.COLOR_RED, -1)
                    curses.init_pair(4, curses.COLOR_WHITE, -1)
                    curses.init_pair(5, curses.COLOR_GREEN, -1)
            except curses.error:
                pass

        self._colors_ready = True

    def get_result(self) -> GameResult:
        duration = time.monotonic() - self._start_time if self._start_time else 0.0
        logic = self.logic
        if logic is None:
            return GameResult(game_name=self.name, duration_sec=duration)
        return GameResult(
            game_name=self.name,
            score=logic.score_left,
            player2_score=logic.score_right,
            winner=logic.winner(),
            duration_sec=duration,
            metadata={
                "two_player": self.config.two_player,
                "winning_score": logic.winning_score,
                "level": logic.level,
                "ball_speed": round(
                    (logic.ball.vx**2 + logic.ball.vy**2) ** 0.5,
                    2,
                ),
            },
        )

    def teardown(self) -> None:
        self.logic = None


# ---------------------------------------------------------------------------
# Standalone fallback (python -m arcade.games.pong or python pong.py)
# ---------------------------------------------------------------------------


def _standalone_main() -> None:
    def main(stdscr: curses.window) -> None:
        curses.curs_set(0)
        stdscr.nodelay(True)
        stdscr.keypad(True)
        config = GameConfig(two_player=False, fps=30)
        game = Pong(config)
        h, w = stdscr.getmaxyx()
        game.setup(w, h)
        last = time.monotonic()
        while game.is_running:
            now = time.monotonic()
            dt = min(0.05, now - last)
            last = now
            try:
                key = stdscr.getch()
            except curses.error:
                key = -1
            if key != -1:
                game.handle_input(key)
            game.update(dt)
            game.render(stdscr)
            curses.doupdate()
            time.sleep(max(0.0, 1.0 / config.fps - (time.monotonic() - now)))

    curses.wrapper(main)


if __name__ == "__main__":
    _standalone_main()
