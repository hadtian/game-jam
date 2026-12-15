#!/usr/bin/env python3
"""
THE DUNGEON ARCADE
A small, colorful, top-down terminal dungeon made with Python's curses.

Run:
    python3 dungeon_arcade.py

Controls:
    WASD / Arrow keys : Move
    ENTER             : Enter a numbered cell (when standing at its doorway)
    ESC / Q           : Quit
    R                 : Return from the selected game placeholder
"""

import curses
import time

# World dimensions. The camera shows only the part that fits in the terminal.
WORLD_W = 150
WORLD_H = 46

# ANSI terminal colors, mapped through curses color pairs.
PAIR = {
    "floor": 1,
    "wall": 2,
    "wall_hi": 3,
    "shadow": 4,
    "torch": 5,
    "gold": 6,
    "red": 7,
    "iron": 8,
    "bone": 9,
    "knight": 10,
    "green": 11,
    "water": 12,
}

def init_colors():
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(PAIR["floor"], curses.COLOR_YELLOW, -1)
    curses.init_pair(PAIR["wall"], curses.COLOR_MAGENTA, -1)
    curses.init_pair(PAIR["wall_hi"], curses.COLOR_YELLOW, -1)
    curses.init_pair(PAIR["shadow"], curses.COLOR_BLUE, -1)
    curses.init_pair(PAIR["torch"], curses.COLOR_YELLOW, -1)
    curses.init_pair(PAIR["gold"], curses.COLOR_YELLOW, -1)
    curses.init_pair(PAIR["red"], curses.COLOR_RED, -1)
    curses.init_pair(PAIR["iron"], curses.COLOR_CYAN, -1)
    curses.init_pair(PAIR["bone"], curses.COLOR_WHITE, -1)
    curses.init_pair(PAIR["knight"], curses.COLOR_WHITE, -1)
    curses.init_pair(PAIR["green"], curses.COLOR_GREEN, -1)
    curses.init_pair(PAIR["water"], curses.COLOR_BLUE, -1)

def make_world():
    # Each tile is [character, color-pair-name].
    world = [[[" ", "shadow"] for _ in range(WORLD_W)] for _ in range(WORLD_H)]

    def put(x, y, ch, color="floor"):
        if 0 <= x < WORLD_W and 0 <= y < WORLD_H:
            world[y][x] = [ch, color]

    def text(x, y, value, color="gold"):
        for offset, ch in enumerate(value):
            put(x + offset, y, ch, color)

    def hline(x1, x2, y, ch="─", color="wall"):
        for x in range(x1, x2 + 1):
            put(x, y, ch, color)

    def vline(x, y1, y2, ch="│", color="wall"):
        for y in range(y1, y2 + 1):
            put(x, y, ch, color)

    # Stone floor base with subtle repeating texture.
    for y in range(1, WORLD_H - 1):
        for x in range(1, WORLD_W - 1):
            if (x + y) % 13 == 0:
                put(x, y, ".", "shadow")
            elif (x * 3 + y) % 29 == 0:
                put(x, y, "`", "floor")
            else:
                put(x, y, " ", "floor")

    # Outer dungeon walls.
    hline(1, WORLD_W - 2, 1, "═", "wall")
    hline(1, WORLD_W - 2, WORLD_H - 2, "═", "wall")
    vline(1, 1, WORLD_H - 2, "║", "wall")
    vline(WORLD_W - 2, 1, WORLD_H - 2, "║", "wall")
    for x, y, ch in [(1,1,"╔"), (WORLD_W-2,1,"╗"),
                     (1,WORLD_H-2,"╚"), (WORLD_W-2,WORLD_H-2,"╝")]:
        put(x, y, ch, "wall_hi")

    # Five cells along the upper and lower sides.
    cell_xs = [5 + i * 28 for i in range(5)]
    cell_w = 22
    top_y1, top_y2 = 3, 16
    bot_y1, bot_y2 = 28, 41
    cell_centers = []

    for i, x in enumerate(cell_xs):
        cx = x + cell_w // 2
        cell_centers.append(cx)

        # Upper cell frame, leaving a doorway in the lower wall.
        hline(x, x + cell_w, top_y1, "─", "wall")
        vline(x, top_y1, top_y2, "│", "wall")
        vline(x + cell_w, top_y1, top_y2, "│", "wall")
        for xx, yy, ch in [(x,top_y1,"┌"), (x+cell_w,top_y1,"┐"),
                           (x,top_y2,"└"), (x+cell_w,top_y2,"┘")]:
            put(xx, yy, ch, "wall_hi")
        hline(x + 1, cx - 1, top_y2, "─", "wall")
        hline(cx + 1, x + cell_w - 1, top_y2, "─", "wall")
        put(cx, top_y2, " ", "floor")

        # Lower cell frame, with doorway in its upper wall.
        hline(x, x + cell_w, bot_y1, "─", "wall")
        vline(x, bot_y1, bot_y2, "│", "wall")
        vline(x + cell_w, bot_y1, bot_y2, "│", "wall")
        for xx, yy, ch in [(x,bot_y1,"┌"), (x+cell_w,bot_y1,"┐"),
                           (x,bot_y2,"└"), (x+cell_w,bot_y2,"┘")]:
            put(xx, yy, ch, "wall_hi")
        hline(x + 1, cx - 1, bot_y1, "─", "wall")
        hline(cx + 1, x + cell_w - 1, bot_y1, "─", "wall")
        put(cx, bot_y1, " ", "floor")

        # Cell number plaques.
        text(cx - 2, top_y1 + 1, f"{i+1:02d}", "gold")
        text(cx - 2, bot_y1 + 1, f"{i+6:02d}", "gold")

        # Iron bars at the back of each cell.
        for yy in range(top_y1 + 5, top_y1 + 10):
            for xx in range(cx - 4, cx + 5):
                put(xx, yy, "│" if xx in (cx-4, cx+4) or xx % 2 == 0 else "·", "iron")
        for yy in range(bot_y1 + 5, bot_y1 + 10):
            for xx in range(cx - 4, cx + 5):
                put(xx, yy, "│" if xx in (cx-4, cx+4) or xx % 2 == 0 else "·", "iron")

        # Torches between neighboring cells.
        if i < 4:
            tx = x + cell_w + 3
            put(tx, 7, "♨", "torch")
            put(tx, 34, "♨", "torch")
            put(tx, 8, "│", "wall_hi")
            put(tx, 35, "│", "wall_hi")

    # Main central corridor boundaries, with side passages toward the cells.
    hline(2, WORLD_W - 3, 18, "═", "wall")
    hline(2, WORLD_W - 3, 26, "═", "wall")
    for cx in cell_centers:
        put(cx, 18, " ", "floor")
        put(cx, 26, " ", "floor")
        # A small stone threshold just inside each doorway.
        put(cx - 1, 17, "·", "wall_hi")
        put(cx + 1, 17, "·", "wall_hi")
        put(cx - 1, 27, "·", "wall_hi")
        put(cx + 1, 27, "·", "wall_hi")

    # Side arches into the corridor.
    for side_x in (2, WORLD_W - 3):
        put(side_x, 21, "╬", "wall_hi")
        put(side_x, 22, " ", "floor")

    # Decorative drain grates in the corridor.
    for gx in (18, 74, 130):
        for yy in (20, 21):
            for xx in range(gx, gx + 5):
                put(xx, yy, "▓", "iron")

    # Banners at the far ends of the cell rows.
    for bx in (3, WORLD_W - 7):
        for yy in range(4, 10):
            put(bx, yy, "║", "red")
        text(bx - 1, 10, "†", "red")
        for yy in range(30, 36):
            put(bx, yy, "║", "red")
        text(bx - 1, 36, "†", "red")

    # Barrels, bones and crates as environmental decoration.
    for x, y in [(8, 13), (47, 13), (104, 13), (34, 31), (119, 39)]:
        put(x, y, "(", "gold"); put(x+1, y, "o", "gold"); put(x+2, y, ")", "gold")
        put(x+1, y+1, "┴", "wall_hi")
    for x, y in [(42, 17), (111, 30)]:
        text(x, y, "☠", "bone")
    for x, y in [(60, 17), (90, 30), (136, 17)]:
        text(x, y, "[#]", "wall_hi")

    # Bottom entrance, aligned with the corridor's central axis.
    entrance_x = WORLD_W // 2
    hline(entrance_x - 8, entrance_x + 8, WORLD_H - 5, "═", "wall")
    vline(entrance_x - 8, WORLD_H - 5, WORLD_H - 3, "║", "wall")
    vline(entrance_x + 8, WORLD_H - 5, WORLD_H - 3, "║", "wall")
    text(entrance_x - 4, WORLD_H - 4, "EXIT", "red")
    put(entrance_x - 10, WORLD_H - 5, "♨", "torch")
    put(entrance_x + 10, WORLD_H - 5, "♨", "torch")

    # Torches along the corridor walls.
    for tx in (3, 36, 65, 94, 123, 146):
        put(tx, 19, "♨", "torch")
        put(tx, 25, "♨", "torch")

    return world, cell_centers

def safe_addstr(stdscr, y, x, text, attr):
    try:
        h, w = stdscr.getmaxyx()
        if 0 <= y < h and x < w:
            stdscr.addnstr(y, max(0, x), text, max(0, w - max(0, x) - 1), attr)
    except curses.error:
        pass

def draw(stdscr, world, player, camera, selected_message):
    stdscr.erase()
    height, width = stdscr.getmaxyx()
    view_h = max(1, height - 2)
    view_w = max(1, width)

    px, py = player
    cam_x = max(0, min(WORLD_W - view_w, px - view_w // 2))
    cam_y = max(0, min(WORLD_H - view_h, py - view_h // 2))
    camera[:] = [cam_x, cam_y]

    for sy in range(view_h):
        wy = cam_y + sy
        if wy >= WORLD_H:
            break
        for sx in range(view_w):
            wx = cam_x + sx
            if wx >= WORLD_W:
                break
            ch, color_name = world[wy][wx]
            attr = curses.color_pair(PAIR.get(color_name, PAIR["floor"]))
            if ch != " ":
                safe_addstr(stdscr, sy, sx, ch, attr)

    # Tiny knight sprite, drawn over the map.
    sx, sy = px - cam_x, py - cam_y
    knight = [
        (" O ", curses.color_pair(PAIR["knight"]) | curses.A_BOLD),
        ("/|\\", curses.color_pair(PAIR["gold"]) | curses.A_BOLD),
        ("/ \\", curses.color_pair(PAIR["red"]) | curses.A_BOLD),
    ]
    for offset, (line, attr) in enumerate(knight):
        safe_addstr(stdscr, sy - 1 + offset, sx - 1, line, attr)

    # HUD.
    hud_y = height - 2
    safe_addstr(stdscr, hud_y, 0,
                " THE DUNGEON ARCADE  |  WASD/ARROWS: MOVE  |  ENTER: SELECT  |  Q/ESC: QUIT ",
                curses.color_pair(PAIR["gold"]) | curses.A_BOLD)
    if selected_message:
        safe_addstr(stdscr, height - 1, 0, selected_message,
                    curses.color_pair(PAIR["green"]) | curses.A_BOLD)
    else:
        safe_addstr(stdscr, height - 1, 0,
                    "Explore the corridor. Stand in a doorway and press ENTER to choose a cell.",
                    curses.color_pair(PAIR["bone"]))
    stdscr.refresh()

def is_blocked(world, x, y):
    if not (0 <= x < WORLD_W and 0 <= y < WORLD_H):
        return True
    ch, _ = world[y][x]
    return ch in "║═╔╗╚╝┌┐└┘─│╬"

def nearby_cell(player, centers):
    x, y = player
    for i, cx in enumerate(centers):
        # The doorway tiles are at y=16 and y=28.
        if abs(x - cx) <= 1 and y in (15, 16, 17, 27, 28, 29):
            if y <= 17:
                return i + 1
            return i + 6
    return None

def game(stdscr):
    curses.curs_set(0)
    stdscr.keypad(True)
    stdscr.timeout(90)
    init_colors()

    world, centers = make_world()
    player = [WORLD_W // 2, 22]
    camera = [0, 0]
    message = ""

    while True:
        draw(stdscr, world, player, camera, message)
        key = stdscr.getch()
        message = ""

        if key in (ord("q"), ord("Q"), 27):
            break

        dx = dy = 0
        if key in (curses.KEY_UP, ord("w"), ord("W")):
            dy = -1
        elif key in (curses.KEY_DOWN, ord("s"), ord("S")):
            dy = 1
        elif key in (curses.KEY_LEFT, ord("a"), ord("A")):
            dx = -1
        elif key in (curses.KEY_RIGHT, ord("d"), ord("D")):
            dx = 1

        if dx or dy:
            nx, ny = player[0] + dx, player[1] + dy
            # Check all three columns occupied by the knight sprite.
            if not any(is_blocked(world, nx + ox, ny + oy)
                       for ox, oy in [(0, 0), (0, -1), (0, 1)]):
                player[:] = [nx, ny]

        elif key in (10, 13, curses.KEY_ENTER):
            cell = nearby_cell(player, centers)
            if cell is None:
                message = "No cell entrance nearby. Walk to a doorway first."
            else:
                message = f" CELL {cell:02d} SELECTED  |  Game launch will be connected here. Press R to return."
                draw(stdscr, world, player, camera, message)
                while True:
                    k = stdscr.getch()
                    if k in (ord("r"), ord("R"), 10, 13, 27, ord("q"), ord("Q")):
                        break
                if k in (ord("q"), ord("Q"), 27):
                    break
        elif key in (ord("r"), ord("R")):
            message = "Back in the dungeon."

def main():
    try:
        curses.wrapper(game)
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
