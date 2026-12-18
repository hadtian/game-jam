"""Pixel-art medieval dungeon interface preview for Tetris (curses)."""

from __future__ import annotations

import curses
import time

MIN_WIDTH = 112
MIN_HEIGHT = 40
FPS = 12

# Foreground/background pairs. The background colors create compact pixel-art blocks.
PAIRS = {
    "wall": 1, "wall_hi": 2, "wall_dark": 3, "mortar": 4,
    "floor": 5, "floor_hi": 6, "shadow": 7, "gold": 8,
    "gold_hi": 9, "flame": 10, "flame_hi": 11, "red": 12,
    "red_hi": 13, "bone": 14, "bone_hi": 15, "moss": 16,
    "panel": 17, "panel_edge": 18, "white": 19, "board": 20,
    "cyan": 21, "purple": 22, "orange": 23, "green": 24,
}

RGB = {
    "wall": (244, 236), "wall_hi": (250, 239), "wall_dark": (238, 233),
    "mortar": (232, 234), "floor": (240, 233), "floor_hi": (244, 235),
    "shadow": (232, 232), "gold": (178, 235), "gold_hi": (220, 235),
    "flame": (208, 235), "flame_hi": (226, 235), "red": (160, 235),
    "red_hi": (196, 235), "bone": (250, 235), "bone_hi": (255, 235),
    "moss": (65, 233), "panel": (238, 232), "panel_edge": (178, 235),
    "white": (255, 232), "board": (234, 232), "cyan": (45, 232),
    "purple": (133, 232), "orange": (208, 232), "green": (70, 232),
}


def safe_put(scr: curses.window, y: int, x: int, ch: str,
             attr: int = 0) -> None:
    h, w = scr.getmaxyx()
    if 0 <= y < h and 0 <= x < w:
        try:
            scr.addch(y, x, ch, attr)
        except curses.error:
            pass


def safe_text(scr: curses.window, y: int, x: int, value: str,
              attr: int = 0) -> None:
    h, w = scr.getmaxyx()
    if 0 <= y < h and x < w:
        try:
            scr.addnstr(y, max(0, x), value, max(0, w - max(0, x)), attr)
        except curses.error:
            pass


def init_palette() -> None:
    curses.start_color()
    try:
        curses.use_default_colors()
    except curses.error:
        pass
    colors = curses.COLORS
    for name, pair in PAIRS.items():
        fg, bg = RGB[name]
        if colors < 256:
            # Restrained fallback that remains readable on 8-color terminals.
            fallback = {
                "wall": (curses.COLOR_WHITE, curses.COLOR_BLACK),
                "wall_hi": (curses.COLOR_WHITE, curses.COLOR_BLACK),
                "wall_dark": (curses.COLOR_BLUE, curses.COLOR_BLACK),
                "mortar": (curses.COLOR_BLACK, curses.COLOR_BLACK),
                "floor": (curses.COLOR_WHITE, curses.COLOR_BLACK),
                "floor_hi": (curses.COLOR_YELLOW, curses.COLOR_BLACK),
                "shadow": (curses.COLOR_BLACK, curses.COLOR_BLACK),
                "gold": (curses.COLOR_YELLOW, curses.COLOR_BLACK),
                "gold_hi": (curses.COLOR_YELLOW, curses.COLOR_BLACK),
                "flame": (curses.COLOR_RED, curses.COLOR_BLACK),
                "flame_hi": (curses.COLOR_YELLOW, curses.COLOR_BLACK),
                "red": (curses.COLOR_RED, curses.COLOR_BLACK),
                "red_hi": (curses.COLOR_RED, curses.COLOR_BLACK),
                "bone": (curses.COLOR_WHITE, curses.COLOR_BLACK),
                "bone_hi": (curses.COLOR_WHITE, curses.COLOR_BLACK),
                "moss": (curses.COLOR_GREEN, curses.COLOR_BLACK),
                "panel": (curses.COLOR_WHITE, curses.COLOR_BLACK),
                "panel_edge": (curses.COLOR_YELLOW, curses.COLOR_BLACK),
                "white": (curses.COLOR_WHITE, curses.COLOR_BLACK),
                "board": (curses.COLOR_BLACK, curses.COLOR_BLACK),
                "cyan": (curses.COLOR_CYAN, curses.COLOR_BLACK),
                "purple": (curses.COLOR_MAGENTA, curses.COLOR_BLACK),
                "orange": (curses.COLOR_YELLOW, curses.COLOR_BLACK),
                "green": (curses.COLOR_GREEN, curses.COLOR_BLACK),
            }
            fg, bg = fallback[name]
        curses.init_pair(pair, fg, bg)


def attr(name: str, bold: bool = False) -> int:
    result = curses.color_pair(PAIRS[name])
    return result | (curses.A_BOLD if bold else 0)


def pixel(scr: curses.window, y: int, x: int, color: str,
          ch: str = " ", bold: bool = False) -> None:
    safe_put(scr, y, x, ch, attr(color, bold))


def brick_wall(scr: curses.window, width: int, height: int) -> None:
    """Irregular masonry: staggered broad blocks with shaded faces."""
    for y in range(0, height - 5):
        row = y // 3
        offset = -5 if row % 2 else 0
        for x in range(width):
            local = (x + offset) % 14
            edge = y % 3 == 0 or local == 0
            seed = (x * 17 + y * 31) % 29
            if edge:
                color, ch = "mortar", "·"
            elif seed in (0, 1):
                color, ch = "wall_hi", "▓"
            elif seed in (2, 3, 4):
                color, ch = "wall_dark", "▒"
            else:
                color, ch = "wall", " "
            pixel(scr, y, x, color, ch)


def floor_tiles(scr: curses.window, width: int, y0: int) -> None:
    for y in range(y0, y0 + 4):
        offset = 0 if (y - y0) % 2 == 0 else 6
        for x in range(width):
            seam = (x + offset) % 12 == 0 or (y - y0) % 2 == 0
            pixel(scr, y, x, "mortar" if seam else "floor",
                  "·" if seam else ("." if (x * 7 + y * 11) % 31 == 0 else " "))


def draw_torch(scr: curses.window, y: int, x: int, tick: int) -> None:
    """Dungeon-hub style wall torch: iron bracket, animated flame and warm halo."""
    # Subtle warm halo on the masonry, matching the hub's layered light effect.
    halo = (tick // 2) % 3
    for dy, span in ((-1, 1), (0, 2), (1, 1)):
        for dx in range(-span, span + 1):
            if (dx + dy + tick) % 3 == 0:
                pixel(scr, y + dy, x + dx, "gold" if halo else "wall_hi", "·")

    # Iron wall plate and projecting bracket.
    safe_text(scr, y + 2, x - 2, "╔═╗", attr("wall_dark", True))
    safe_text(scr, y + 3, x - 1, "╚╤╝", attr("wall_hi", True))
    safe_text(scr, y + 4, x, "║", attr("gold", True))
    safe_text(scr, y + 5, x - 2, "╧╧╧", attr("wall_dark", True))

    # Flame animation follows the dungeon hub's ▲ / ♦ / * cycle.
    flame_chars = ("▲", "♦", "▲", "*")
    spark_chars = ("·", "'", "°", " ")
    frame = tick % len(flame_chars)
    core = flame_chars[frame]
    spark = spark_chars[(tick * 2) % len(spark_chars)]
    safe_put(scr, y, x, core, attr("flame_hi" if frame in (0, 2) else "flame", True))
    if tick % 2 == 0:
        safe_put(scr, y, x - 1, "(", attr("flame", True))
        safe_put(scr, y, x + 1, ")", attr("flame", True))
    if spark != " ":
        safe_put(scr, y - 1, x, spark, attr("gold_hi", True))


def draw_arch(scr: curses.window, x: int, y: int) -> None:
    """Stone archway with a dark recess and iron portcullis."""
    safe_text(scr, y, x, "   ▄████████▄", attr("wall_hi", True))
    safe_text(scr, y + 1, x, " ▄██        ██▄", attr("wall", True))
    safe_text(scr, y + 2, x, "██            ██", attr("wall_dark", True))
    for yy in range(y + 3, y + 10):
        safe_text(scr, yy, x, "██  ", attr("wall_hi", True))
        safe_text(scr, yy, x + 4, "│ │ │ │ │", attr("gold"))
        safe_text(scr, yy, x + 14, "  ██", attr("wall_hi", True))
    safe_text(scr, y + 10, x, "██████████████████", attr("gold", True))



def panel(scr: curses.window, x: int, y: int, w: int, h: int,
          heading: str) -> None:
    safe_text(scr, y, x, "╔" + "═" * (w - 2) + "╗", attr("gold", True))
    safe_text(scr, y + 1, x, "║" + heading.center(w - 2) + "║",
              attr("gold_hi", True))
    for row in range(y + 2, y + h - 1):
        safe_text(scr, row, x, "║" + " " * (w - 2) + "║", attr("panel"))
    safe_text(scr, y + h - 1, x, "╚" + "═" * (w - 2) + "╝",
              attr("gold", True))


def draw_board(scr: curses.window, x: int, y: int) -> None:
    """Draw a wider 10x20 playfield inside a decorative gothic stone arch."""
    inner_w = 30  # 10 logical columns, each rendered three terminal cells wide.
    left = x
    right = x + inner_w + 1
    # Arch and pillars are scenery only; the logical board remains 10x20.
    safe_text(scr, y, x + 7, "▄████████████████▄", attr("wall_hi", True))
    safe_text(scr, y + 1, x + 4, "▄████████████████████▄", attr("wall", True))
    safe_text(scr, y + 2, left, "██" + " " * (inner_w + 2) + "██", attr("wall_hi", True))
    safe_text(scr, y + 3, left, "██", attr("wall_hi", True))
    safe_text(scr, y + 3, right, "██", attr("wall_hi", True))
    for row in range(20):
        yy = y + row + 4
        safe_text(scr, yy, left, "║", attr("gold", True))
        safe_text(scr, yy, right, "║", attr("gold", True))
        for col in range(10):
            for part in range(3):
                pixel(scr, yy, x + 1 + col * 3 + part, "board")
    safe_text(scr, y + 24, left, "╚" + "═" * (inner_w) + "╝", attr("gold", True))
    # Stone shoulders and keystone emphasize the window shape.
    safe_text(scr, y + 3, left - 1, "╔", attr("wall_hi", True))
    safe_text(scr, y + 3, right + 1, "╗", attr("wall_hi", True))
    safe_text(scr, y + 25, left - 1, "╚═" + "═" * (inner_w) + "═╝", attr("wall_hi", True))



def draw_title(scr: curses.window) -> None:
    """Large ASCII-art title plaque across the top of the dungeon."""
    art = [
        "████████╗███████╗████████╗██████╗ ██╗███████╗",
        "╚══██╔══╝██╔════╝╚══██╔══╝██╔══██╗██║██╔════╝",
        "   ██║   █████╗     ██║   ██████╔╝██║███████╗",
        "   ██║   ██╔══╝     ██║   ██╔══██╗██║╚════██║",
        "   ██║   ███████╗   ██║   ██║  ██║██║███████║",
        "   ╚═╝   ╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝╚══════╝",
    ]
    start_x = 5
    for i, line in enumerate(art):
        safe_text(scr, i, start_x, line, attr("gold_hi" if i in (0, 5) else "gold", True))
    safe_text(scr, 6, start_x + 8, "THE DUNGEON CHRONICLES", attr("wall_hi", True))


def draw_gothic_window(scr: curses.window, x: int, y: int) -> None:
    """A tall recessed medieval window with stone arch and iron bars."""
    safe_text(scr, y, x + 5, "▄██████████▄", attr("wall_hi", True))
    safe_text(scr, y + 1, x + 2, "▄████████████████▄", attr("wall", True))
    safe_text(scr, y + 2, x, "██", attr("wall_hi", True))
    safe_text(scr, y + 2, x + 18, "██", attr("wall_hi", True))
    for row in range(3, 15):
        safe_text(scr, y + row, x, "██", attr("wall_hi", True))
        safe_text(scr, y + row, x + 2, "║", attr("gold", True))
        safe_text(scr, y + row, x + 5, "│ │ │ │", attr("wall_dark", True))
        safe_text(scr, y + row, x + 16, "║", attr("gold", True))
        safe_text(scr, y + row, x + 17, "██", attr("wall_hi", True))
    safe_text(scr, y + 15, x, "████████████████████", attr("wall_hi", True))
    safe_text(scr, y + 16, x + 2, "╚════════════════╗", attr("gold", True))


def draw_scene(scr: curses.window, tick: int) -> None:
    scr.erase()
    height, width = scr.getmaxyx()
    if width < MIN_WIDTH or height < MIN_HEIGHT:
        safe_text(scr, 1, 2, f"Enlarge terminal to at least {MIN_WIDTH}x{MIN_HEIGHT}",
                  curses.A_BOLD)
        scr.noutrefresh()
        curses.doupdate()
        return

    brick_wall(scr, width, height)
    floor_tiles(scr, width, height - 5)

    # Large title at the top.
    draw_title(scr)

    # Main Tetris window: the arch is decorative and never part of the board.
    board_x, board_y = 4, 9
    draw_board(scr, board_x, board_y)

    # HUD panels remain between the playfield and the decorative window.
    right_x = 49
    panel_width = 28
    panel(scr, right_x, 10, panel_width, 5, "SCORE")
    safe_text(scr, 13, right_x + 8, "000000", attr("white", True))

    panel(scr, right_x, 17, panel_width, 8, "NEXT PIECE")
    for dy, line in enumerate(("      ▄▄", "      ██", "      ██")):
        safe_text(scr, 20 + dy, right_x + 1, line, attr("cyan", True))

    panel(scr, right_x, 27, panel_width, 5, "LEVEL  /  LINES")
    safe_text(scr, 30, right_x + 5, "01          000", attr("gold_hi", True))

    # Restore the gothic window on the far right, with a torch on each side.
    window_x, window_y = 84, 9
    draw_gothic_window(scr, window_x, window_y)
    draw_torch(scr, 13, window_x - 3, tick)
    draw_torch(scr, 13, window_x + 22, tick + 2)

    safe_text(scr, height - 2, 3,
              "←/→ MOVE   ↑ ROTATE   SPACE DROP   P PAUSE   Q QUIT",
              attr("gold_hi", True))
    scr.noutrefresh()
    curses.doupdate()


def main(scr: curses.window) -> None:
    curses.curs_set(0)
    scr.keypad(True)
    scr.nodelay(True)
    init_palette()
    tick = 0
    while True:
        draw_scene(scr, tick)
        key = scr.getch()
        if key in (ord("q"), ord("Q"), 27):
            break
        tick += 1
        time.sleep(1 / FPS)


if __name__ == "__main__":
    curses.wrapper(main)
