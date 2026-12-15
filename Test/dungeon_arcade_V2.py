#!/usr/bin/env python3
"""
THE DUNGEON ARCADE — High-Detail Edition
A rich, top-down, dynamically torch-lit terminal dungeon hub built with Python curses.

Run:
    python3 dungeon_arcade.py

Controls:
    WASD / Arrow keys : Move the knight
    ENTER             : Enter a numbered cell (01-10) or inspect the grand exit
    L                 : Toggle dynamic torchlight flicker
    ESC / Q           : Quit
"""

from __future__ import annotations

import curses
import math
import time
from dataclasses import dataclass

# Logical world dimensions (camera smoothly tracks the knight inside any terminal size).
WORLD_W = 152
WORLD_H = 52

MIN_TERM_W = 60
MIN_TERM_H = 20
TARGET_FPS = 15
FRAME_MS = int(1000 / TARGET_FPS)

# Game slot titles mapped to the 10 dungeon cells.
CELL_GAMES: dict[int, str] = {
    1: "SNAKE PIT (1P / 2P)",
    2: "PONG ARENA (1P / 2P)",
    3: "BREAKOUT VAULT (1P)",
    4: "TETRIS CRYPT (1P)",
    5: "SPACE INVADERS (1P)",
    6: "LOCKED CELL — COMING SOON",
    7: "LOCKED CELL — COMING SOON",
    8: "LOCKED CELL — COMING SOON",
    9: "LOCKED CELL — COMING SOON",
    10: "SECRET CELL — ???",
}


@dataclass(slots=True)
class Tile:
    """Single cell in the static dungeon map."""

    char: str = " "
    kind: str = "void"
    solid: bool = False
    bold: bool = False


@dataclass(frozen=True, slots=True)
class Torch:
    """Flickering light source mounted on a pillar, side arch, or pedestal."""

    x: int
    y: int
    radius: float = 18.0
    phase: float = 0.0
    pedestal: bool = False


@dataclass(frozen=True, slots=True)
class CellDoor:
    """Interactive doorway trigger for one of the 10 numbered cells."""

    number: int
    cx: int
    plaque_y: int
    door_y: int
    row: str  # "top" or "bottom"


# Color pair IDs.
CP: dict[str, int] = {
    "void": 1,
    # Floor lighting tiers (dark -> mid -> warm -> bright)
    "floor_dark": 2,
    "floor_mid": 3,
    "floor_warm": 4,
    "floor_bright": 5,
    # Wall lighting tiers
    "wall_dark": 6,
    "wall_mid": 7,
    "wall_warm": 8,
    "wall_bright": 9,
    # Architectural accents
    "arch_dark": 10,
    "arch_warm": 11,
    "iron": 12,
    "iron_hi": 13,
    "chain": 14,
    "grate": 15,
    # Banners & carpet
    "banner": 16,
    "banner_cross": 17,
    "carpet": 18,
    "carpet_trim": 19,
    # Props
    "wood": 20,
    "wood_dark": 21,
    "bone": 22,
    "cobweb": 23,
    "plaque": 24,
    "plaque_active": 25,
    # Torch flame layers
    "flame_core": 26,
    "flame_mid": 27,
    "flame_outer": 28,
    # Knight
    "knight_helm": 29,
    "knight_cape": 30,
    "knight_sword": 31,
    "knight_boots": 32,
    # HUD / Modal
    "hud_bg": 33,
    "hud_text": 34,
    "hud_accent": 35,
    "modal_border": 36,
}


def init_colors() -> bool:
    """Initialize 256-color dungeon palette with clean 8-color fallback."""
    curses.start_color()
    curses.use_default_colors()
    use_256 = curses.COLORS >= 256

    if use_256:
        palette: dict[str, tuple[int, int]] = {
            "void": (233, 16),
            "floor_dark": (238, 233),
            "floor_mid": (95, 234),
            "floor_warm": (137, 235),
            "floor_bright": (179, 58),
            "wall_dark": (237, 232),
            "wall_mid": (241, 234),
            "wall_warm": (137, 235),
            "wall_bright": (173, 52),
            "arch_dark": (240, 233),
            "arch_warm": (172, 235),
            "iron": (243, 16),
            "iron_hi": (249, 233),
            "chain": (242, 16),
            "grate": (240, 232),
            "banner": (160, 52),
            "banner_cross": (232, 52),
            "carpet": (124, 52),
            "carpet_trim": (220, 52),
            "wood": (130, 234),
            "wood_dark": (94, 233),
            "bone": (253, 234),
            "cobweb": (244, 233),
            "plaque": (222, 236),
            "plaque_active": (226, 94),
            "flame_core": (226, 208),
            "flame_mid": (208, 235),
            "flame_outer": (196, 234),
            "knight_helm": (255, 235),
            "knight_cape": (196, 235),
            "knight_sword": (220, 235),
            "knight_boots": (244, 234),
            "hud_bg": (252, 234),
            "hud_text": (250, 233),
            "hud_accent": (220, 233),
            "modal_border": (214, 233),
        }
    else:
        palette = {
            "void": (curses.COLOR_BLACK, -1),
            "floor_dark": (curses.COLOR_BLUE, -1),
            "floor_mid": (curses.COLOR_WHITE, -1),
            "floor_warm": (curses.COLOR_YELLOW, -1),
            "floor_bright": (curses.COLOR_YELLOW, -1),
            "wall_dark": (curses.COLOR_BLUE, -1),
            "wall_mid": (curses.COLOR_MAGENTA, -1),
            "wall_warm": (curses.COLOR_YELLOW, -1),
            "wall_bright": (curses.COLOR_YELLOW, -1),
            "arch_dark": (curses.COLOR_MAGENTA, -1),
            "arch_warm": (curses.COLOR_YELLOW, -1),
            "iron": (curses.COLOR_CYAN, -1),
            "iron_hi": (curses.COLOR_WHITE, -1),
            "chain": (curses.COLOR_CYAN, -1),
            "grate": (curses.COLOR_CYAN, -1),
            "banner": (curses.COLOR_RED, -1),
            "banner_cross": (curses.COLOR_BLACK, curses.COLOR_RED),
            "carpet": (curses.COLOR_RED, -1),
            "carpet_trim": (curses.COLOR_YELLOW, -1),
            "wood": (curses.COLOR_YELLOW, -1),
            "wood_dark": (curses.COLOR_MAGENTA, -1),
            "bone": (curses.COLOR_WHITE, -1),
            "cobweb": (curses.COLOR_WHITE, -1),
            "plaque": (curses.COLOR_YELLOW, -1),
            "plaque_active": (curses.COLOR_BLACK, curses.COLOR_YELLOW),
            "flame_core": (curses.COLOR_YELLOW, -1),
            "flame_mid": (curses.COLOR_YELLOW, -1),
            "flame_outer": (curses.COLOR_RED, -1),
            "knight_helm": (curses.COLOR_WHITE, -1),
            "knight_cape": (curses.COLOR_RED, -1),
            "knight_sword": (curses.COLOR_YELLOW, -1),
            "knight_boots": (curses.COLOR_CYAN, -1),
            "hud_bg": (curses.COLOR_WHITE, -1),
            "hud_text": (curses.COLOR_WHITE, -1),
            "hud_accent": (curses.COLOR_YELLOW, -1),
            "modal_border": (curses.COLOR_YELLOW, -1),
        }

    for name, (fg, bg) in palette.items():
        curses.init_pair(CP[name], fg, bg)
    return use_256


class DungeonWorld:
    """Pure-Python representation of the dungeon map, torches, cells, and lighting."""

    def __init__(self) -> None:
        self.grid: list[list[Tile]] = [
            [Tile(" ", "void", solid=True) for _ in range(WORLD_W)]
            for _ in range(WORLD_H)
        ]
        self.torches: list[Torch] = []
        self.cells: list[CellDoor] = []
        self.base_light: list[list[float]] = [
            [0.0 for _ in range(WORLD_W)] for _ in range(WORLD_H)
        ]
        self.exit_center_x = 74
        self.exit_trigger_y = 45
        self._build_dungeon()
        self._compute_base_lighting()

    # ------------------------------------------------------------------
    # Low-level drawing helpers
    # ------------------------------------------------------------------
    def put(
        self,
        x: int,
        y: int,
        char: str,
        kind: str,
        *,
        solid: bool = False,
        bold: bool = False,
    ) -> None:
        if 0 <= x < WORLD_W and 0 <= y < WORLD_H:
            self.grid[y][x] = Tile(char, kind, solid=solid, bold=bold)

    def fill_rect(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        char: str,
        kind: str,
        *,
        solid: bool = False,
        bold: bool = False,
    ) -> None:
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                self.put(x, y, char, kind, solid=solid, bold=bold)

    def draw_text(
        self,
        x: int,
        y: int,
        text: str,
        kind: str,
        *,
        solid: bool = False,
        bold: bool = False,
    ) -> None:
        for offset, ch in enumerate(text):
            self.put(x + offset, y, ch, kind, solid=solid, bold=bold)

    def draw_brick_block(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Fill a rectangular area with staggered stone brick texture."""
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                if y == y1 or y == y2:
                    ch = "═" if (x + y) % 5 != 0 else "╤"
                elif (x + (y % 2) * 2) % 4 == 0:
                    ch = "│"
                elif (x + y) % 3 == 0:
                    ch = "▒"
                else:
                    ch = "▓"
                self.put(x, y, ch, "wall", solid=True)

    def draw_flagstones(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Draw weathered stone flagstone slabs on walkable floor."""
        for y in range(y1, y2 + 1):
            for x in range(x1, x2 + 1):
                slab_row = (y - y1) % 3
                offset = 3 if ((y - y1) // 3) % 2 == 1 else 0
                slab_col = (x - x1 + offset) % 7
                if slab_row == 0 and slab_col == 0:
                    ch = "┼"
                elif slab_row == 0:
                    ch = "─" if (x * 7 + y) % 11 != 0 else "·"
                elif slab_col == 0:
                    ch = "│" if (x + y * 5) % 9 != 0 else ":"
                elif (x * 13 + y * 17) % 43 == 0:
                    ch = "·"
                elif (x * 19 + y * 7) % 59 == 0:
                    ch = ","
                else:
                    ch = " "
                self.put(x, y, ch, "floor", solid=False)

    # ------------------------------------------------------------------
    # Architectural builders matching the reference artwork
    # ------------------------------------------------------------------
    def _draw_chain(self, x: int, y1: int, y2: int) -> None:
        for idx, y in enumerate(range(y1, y2 + 1)):
            ch = "8" if idx % 2 == 0 else "0"
            self.put(x, y, ch, "chain", solid=True, bold=True)
            self.put(x + 1, y, "│" if idx % 2 == 0 else "║", "chain", solid=True)

    def _draw_banner(self, x: int, y: int) -> None:
        """Draw a tattered crimson banner with a dark cross emblem."""
        # Top rod
        self.draw_text(x - 1, y, "╤═════╤", "iron_hi", solid=True, bold=True)
        rows = [
            "█▓█▓█",
            "██┼██",
            "█─┼─█",
            "██┼██",
            "██┼██",
            "██▓██",
            "█▓ ▓█",
            "▼   ▼",
        ]
        for dy, row in enumerate(rows, start=1):
            for dx, ch in enumerate(row):
                if ch == " ":
                    continue
                if ch in ("┼", "─"):
                    self.put(x + dx, y + dy, ch, "banner_cross", solid=True, bold=True)
                else:
                    self.put(x + dx, y + dy, ch, "banner", solid=True, bold=True)

    def _draw_cobweb(self, x: int, y: int, flip_x: bool = False) -> None:
        """Draw a delicate corner cobweb."""
        pattern = [
            "\\|/",
            "-*-",
            "/·\\",
        ]
        for dy, line in enumerate(pattern):
            rendered = line[::-1] if flip_x else line
            for dx, ch in enumerate(rendered):
                if ch != " ":
                    self.put(x + dx, y + dy, ch, "cobweb", solid=False)

    def _draw_barrel(self, x: int, y: int) -> None:
        """Draw a 3x2 wooden dungeon barrel with iron hoops."""
        self.draw_text(x, y, "(≡)", "wood", solid=True, bold=True)
        self.draw_text(x, y + 1, "╰─╯", "wood_dark", solid=True)

    def _draw_crate(self, x: int, y: int) -> None:
        """Draw a 3x2 wooden supply crate."""
        self.draw_text(x, y, "┌─┐", "wood", solid=True, bold=True)
        self.draw_text(x, y + 1, "└╳┘", "wood_dark", solid=True)

    def _draw_skeleton(self, x: int, y: int) -> None:
        """Draw a sitting dungeon skeleton leaning against a pillar."""
        self.draw_text(x, y, " (o)", "bone", solid=True, bold=True)
        self.draw_text(x, y + 1, "/|≡|\\", "bone", solid=True)
        self.draw_text(x, y + 2, " / \\ ", "bone", solid=False)

    def _draw_skull(self, x: int, y: int) -> None:
        """Draw a loose skull and scattered bone."""
        self.draw_text(x, y, "(ö)·-", "bone", solid=False, bold=True)

    def _draw_grate(self, x: int, y: int, width: int = 7, height: int = 2) -> None:
        """Draw a walkable iron floor drain grate."""
        for dy in range(height):
            for dx in range(width):
                if dx == 0:
                    ch = "╠" if dy == 0 else "╚"
                elif dx == width - 1:
                    ch = "╣" if dy == 0 else "╝"
                elif dx % 2 == 1:
                    ch = "╬" if dy == 0 else "╩"
                else:
                    ch = "═"
                self.put(x + dx, y + dy, ch, "grate", solid=False)

    def _draw_cell(self, number: int, x: int, y: int, row: str) -> None:
        """Draw one arched stone prison cell with plaque, keystone arch, and iron bars."""
        cell_w = 20
        cx = x + cell_w // 2

        # Outer stone masonry surrounding the arch
        self.draw_brick_block(x, y, x + cell_w - 1, y + 10)

        # Recessed plaque above the arch: [ 01 ]
        plaque_y = y + 1
        self.draw_text(cx - 4, plaque_y, f"╡ {number:02d} ╞", "plaque", solid=True, bold=True)

        # Curved stone arch crown
        self.draw_text(cx - 6, y + 2, "╭──═══──╮", "arch", solid=True, bold=True)
        self.draw_text(cx - 7, y + 3, "╭╯       ╰╮", "arch", solid=True, bold=True)

        # Pitch-black cell interior + iron prison bars
        for yy in range(y + 4, y + 10):
            # Stone arch jambs on left/right
            self.put(cx - 7, yy, "║", "arch", solid=True, bold=True)
            self.put(cx - 6, yy, "▓", "wall", solid=True)
            self.put(cx + 6, yy, "▓", "wall", solid=True)
            self.put(cx + 7, yy, "║", "arch", solid=True, bold=True)

            # Vertical & horizontal iron bars inside the arch
            for xx in range(cx - 5, cx + 6):
                if yy in (y + 5, y + 8):
                    ch = "┼" if (xx - cx) % 2 == 0 else "─"
                else:
                    ch = "│" if (xx - cx) % 2 == 0 else " "
                self.put(xx, yy, ch, "iron", solid=True, bold=(ch == "│"))

        # Stone threshold right below the bars
        threshold_y = y + 10
        for xx in range(cx - 5, cx + 6):
            self.put(xx, threshold_y, "▄", "arch", solid=False)

        door_y = threshold_y + 1 if row == "top" else threshold_y + 1
        self.cells.append(CellDoor(number=number, cx=cx, plaque_y=plaque_y, door_y=door_y, row=row))

    def _draw_side_arch(self, side: str) -> None:
        """Draw the recessed left or right side-passage arch with mounted torch."""
        if side == "left":
            self.draw_brick_block(2, 18, 12, 29)
            self.draw_text(5, 20, "╭───╮", "arch", solid=True, bold=True)
            self.draw_text(4, 21, "╭╯   ╰╮", "arch", solid=True, bold=True)
            for yy in range(22, 28):
                self.put(4, yy, "║", "arch", solid=True, bold=True)
                self.put(10, yy, "║", "arch", solid=True, bold=True)
                for xx in range(5, 10):
                    ch = "░" if yy >= 26 else " "
                    self.put(xx, yy, ch, "void" if yy < 26 else "floor", solid=(yy < 26))
            # Side torch mounted on the left wall
            self.torches.append(Torch(x=3, y=22, radius=16.0, phase=0.4))
            self.put(3, 23, "┬", "iron_hi", solid=True, bold=True)
            self.put(3, 24, "│", "iron", solid=True)
        else:
            self.draw_brick_block(139, 18, 149, 29)
            self.draw_text(142, 20, "╭───╮", "arch", solid=True, bold=True)
            self.draw_text(141, 21, "╭╯   ╰╮", "arch", solid=True, bold=True)
            for yy in range(22, 28):
                self.put(141, yy, "║", "arch", solid=True, bold=True)
                self.put(147, yy, "║", "arch", solid=True, bold=True)
                for xx in range(142, 147):
                    ch = "░" if yy >= 26 else " "
                    self.put(xx, yy, ch, "void" if yy < 26 else "floor", solid=(yy < 26))
            # Side torch mounted on the right wall
            self.torches.append(Torch(x=148, y=22, radius=16.0, phase=1.9))
            self.put(148, 23, "┬", "iron_hi", solid=True, bold=True)
            self.put(148, 24, "│", "iron", solid=True)

    def _build_dungeon(self) -> None:
        # 1. Outer battlement walls & top void
        self.draw_brick_block(4, 4, 147, 45)

        # Crenellations / merlons along the top roof edge (y=2..4)
        for mx in (6, 36, 58, 86, 108, 138):
            self.draw_brick_block(mx, 2, mx + 6, 4)

        # Top-center barred skylight / upper prison gate above cell 03
        self.draw_brick_block(64, 0, 83, 4)
        for yy in range(1, 4):
            for xx in range(66, 82):
                ch = "┼" if yy == 2 and xx % 2 == 0 else ("│" if xx % 2 == 0 else " ")
                self.put(xx, yy, ch, "iron", solid=True, bold=(ch == "│"))

        # 4 heavy vertical chains hanging from the top ceiling void
        for cx in (18, 52, 98, 132):
            self._draw_chain(cx, 0, 4)

        # 2. Walkable interior stone flagstone floor
        # Upper walkway + main central corridor + side connectors + lower walkway
        self.draw_flagstones(13, 17, 138, 29)
        self.draw_flagstones(13, 41, 138, 44)
        # Side vertical connectors linking central corridor to bottom row walkway
        self.draw_flagstones(12, 29, 15, 44)
        self.draw_flagstones(136, 29, 139, 44)

        # 3. Top row (cells 01..05) and Bottom row (cells 06..10)
        cell_xs = [16 + i * 24 for i in range(5)]
        for i, cx_start in enumerate(cell_xs):
            self._draw_cell(i + 1, cx_start, 6, row="top")
            self._draw_cell(i + 6, cx_start, 30, row="bottom")

            # Thick stone pillars & wall-mounted torches between adjacent cells
            if i < 4:
                px = cx_start + 20
                self.draw_brick_block(px, 6, px + 3, 17)
                self.draw_brick_block(px, 30, px + 3, 41)

                # Top pillar torch & sconce
                tx = px + 1
                self.torches.append(Torch(x=tx, y=11, radius=20.0, phase=i * 1.1))
                self.put(tx, 12, "┬", "iron_hi", solid=True, bold=True)
                self.put(tx, 13, "│", "iron", solid=True)

                # Bottom pillar torch & sconce
                self.torches.append(Torch(x=tx, y=35, radius=20.0, phase=i * 1.1 + 2.3))
                self.put(tx, 36, "┬", "iron_hi", solid=True, bold=True)
                self.put(tx, 37, "│", "iron", solid=True)

        # 4. Left & right side-passage arches with torches
        self._draw_side_arch("left")
        self._draw_side_arch("right")

        # 5. Four tattered crimson banners at the four corners of the hall
        self._draw_banner(6, 6)
        self._draw_banner(140, 6)
        self._draw_banner(6, 31)
        self._draw_banner(140, 31)

        # 6. Three iron floor grates in the main corridor
        self._draw_grate(71, 20, width=7, height=2)   # Center grate above knight
        self._draw_grate(19, 25, width=6, height=2)   # Left corridor grate
        self._draw_grate(126, 25, width=6, height=2)  # Right corridor grate

        # 7. Environmental props matching the image placements
        # Cobwebs
        self._draw_cobweb(13, 7, flip_x=False)
        self._draw_cobweb(33, 17, flip_x=True)
        self._draw_cobweb(132, 13, flip_x=True)
        self._draw_cobweb(13, 38, flip_x=False)
        self._draw_cobweb(135, 38, flip_x=True)

        # Wooden barrels
        self._draw_barrel(16, 17)
        self._draw_barrel(112, 17)
        self._draw_barrel(32, 40)

        # Wooden crates
        self._draw_crate(61, 17)
        self._draw_crate(61, 40)
        self._draw_crate(85, 40)
        self._draw_crate(92, 40)

        # Sitting skeletons & loose skull
        self._draw_skeleton(40, 16)
        self._draw_skeleton(113, 39)
        self._draw_skull(127, 20)

        # Small stone pot / rubble near bottom-right
        self.draw_text(105, 43, "(●)", "wood_dark", solid=False)

        # 8. Bottom battlement ledge, hanging chains, and Grand Red-Carpet Exit
        # Clear void below y=45 first
        self.fill_rect(0, 46, WORLD_W - 1, WORLD_H - 1, " ", "void", solid=True)

        # Bottom battlement merlons
        for mx in (14, 34, 52, 94, 112, 132):
            self.draw_brick_block(mx, 45, mx + 6, 46)

        # Two heavy chains hanging into the bottom void beside the entrance
        self._draw_chain(54, 45, 50)
        self._draw_chain(95, 45, 50)

        # Grand South Exit Arch + Red Velvet Carpet + Pedestal Torches
        ex = self.exit_center_x
        self.draw_text(ex - 7, 44, "╭═══╩═══╩═══╮", "arch", solid=False, bold=True)
        for yy in range(45, 52):
            # Angled stone walls flanking the carpet stairs
            self.put(ex - 8, yy, "║", "arch", solid=True, bold=True)
            self.put(ex - 7, yy, "▓", "wall", solid=True)
            self.put(ex + 7, yy, "▓", "wall", solid=True)
            self.put(ex + 8, yy, "║", "arch", solid=True, bold=True)

            # Diagonal outer stair rail
            stair_offset = yy - 44
            if ex - 10 - stair_offset >= 0:
                self.put(ex - 10 - stair_offset, yy, "/", "wall", solid=True)
            if ex + 10 + stair_offset < WORLD_W:
                self.put(ex + 10 + stair_offset, yy, "\\", "wall", solid=True)

            # Iron portcullis bars at top of entrance (y=44..45), walkable red carpet below
            for xx in range(ex - 6, ex + 7):
                if yy == 45:
                    ch = "┼" if (xx - ex) % 2 == 0 else "─"
                    self.put(xx, yy, ch, "iron", solid=False, bold=True)
                elif xx in (ex - 6, ex + 6):
                    self.put(xx, yy, "│", "carpet_trim", solid=False, bold=True)
                elif xx in (ex - 5, ex + 5):
                    self.put(xx, yy, "┃", "carpet_trim", solid=False)
                else:
                    ch = "▓" if (xx + yy) % 2 == 0 else "▒"
                    self.put(xx, yy, ch, "carpet", solid=False)

        # Two standing pedestal torches flanking the red carpet
        for ptx, phase in ((ex - 10, 0.7), (ex + 10, 2.5)):
            self.torches.append(Torch(x=ptx, y=47, radius=18.0, phase=phase, pedestal=True))
            self.put(ptx, 48, "╦", "iron_hi", solid=True, bold=True)
            self.put(ptx, 49, "║", "wall", solid=True)
            self.put(ptx - 1, 50, "▄", "wall", solid=True)
            self.put(ptx, 50, "█", "wall", solid=True)
            self.put(ptx + 1, 50, "▄", "wall", solid=True)

    def _compute_base_lighting(self) -> None:
        """Precompute warm torchlight falloff across every tile in the dungeon."""
        for y in range(WORLD_H):
            for x in range(WORLD_W):
                total = 0.0
                for torch in self.torches:
                    dx = x - torch.x
                    dy = (y - torch.y) * 2.1  # Compensate for tall terminal cells
                    dist = math.hypot(dx, dy)
                    if dist < torch.radius:
                        falloff = 1.0 - (dist / torch.radius)
                        total += falloff * falloff
                self.base_light[y][x] = min(1.5, total)

    def is_blocked(self, x: int, y: int) -> bool:
        """Check whether a coordinate is outside bounds or occupied by a solid tile."""
        if not (0 <= x < WORLD_W and 0 <= y < WORLD_H):
            return True
        return self.grid[y][x].solid

    def nearby_cell(self, px: int, py: int) -> CellDoor | None:
        """Return the cell doorway the knight is currently standing in front of."""
        for cell in self.cells:
            if abs(px - cell.cx) <= 4 and abs(py - cell.door_y) <= 2:
                return cell
        return None

    def near_exit(self, px: int, py: int) -> bool:
        """Return True if the knight is standing on the grand red-carpet exit."""
        return abs(px - self.exit_center_x) <= 5 and py >= self.exit_trigger_y - 1


def safe_addstr(stdscr: curses.window, y: int, x: int, text: str, attr: int) -> None:
    """Safely draw text within terminal bounds without raising curses.error."""
    try:
        h, w = stdscr.getmaxyx()
        if 0 <= y < h and x < w:
            start = max(0, x)
            clipped = text[start - x :]
            max_len = w - start - 1
            if max_len > 0 and clipped:
                stdscr.addnstr(y, start, clipped, max_len, attr)
    except curses.error:
        pass


def resolve_tile_attr(tile: Tile, light: float) -> int:
    """Map a tile's semantic kind and local torchlight level to a curses attribute."""
    kind = tile.kind
    if kind == "floor":
        if light >= 0.85:
            pair = CP["floor_bright"]
        elif light >= 0.45:
            pair = CP["floor_warm"]
        elif light >= 0.18:
            pair = CP["floor_mid"]
        else:
            pair = CP["floor_dark"]
        return curses.color_pair(pair) | (curses.A_BOLD if light >= 0.9 else 0)

    if kind == "wall":
        if light >= 0.90:
            pair = CP["wall_bright"]
        elif light >= 0.42:
            pair = CP["wall_warm"]
        elif light >= 0.15:
            pair = CP["wall_mid"]
        else:
            pair = CP["wall_dark"]
        return curses.color_pair(pair) | (curses.A_BOLD if light >= 0.85 else 0)

    if kind == "arch":
        pair = CP["arch_warm"] if light >= 0.35 else CP["arch_dark"]
        return curses.color_pair(pair) | (curses.A_BOLD if tile.bold else 0)

    pair = CP.get(kind, CP["floor_dark"])
    return curses.color_pair(pair) | (curses.A_BOLD if tile.bold else 0)


def draw_size_guard(stdscr: curses.window, height: int, width: int) -> None:
    """Display a friendly ASCII diagnostic box if the terminal window is too small."""
    stdscr.erase()
    lines = [
        "╔══════════════════════════════════════════════╗",
        "║         TERMINAL WINDOW TOO SMALL            ║",
        "╠══════════════════════════════════════════════╣",
        f"║  Required : {MIN_TERM_W:>3} x {MIN_TERM_H:<3}                       ║",
        f"║  Current  : {width:>3} x {height:<3}                       ║",
        "║                                              ║",
        "║  Resize your terminal & press any key...     ║",
        "╚══════════════════════════════════════════════╝",
    ]
    start_y = max(0, (height - len(lines)) // 2)
    start_x = max(0, (width - len(lines[0])) // 2)
    attr = curses.color_pair(CP["modal_border"]) | curses.A_BOLD
    for i, line in enumerate(lines):
        safe_addstr(stdscr, start_y + i, start_x, line, attr)
    stdscr.noutrefresh()
    curses.doupdate()


def draw_modal(stdscr: curses.window, title: str, body_lines: list[str]) -> None:
    """Render a centered retro ASCII modal overlay over the dungeon."""
    h, w = stdscr.getmaxyx()
    inner_w = max(46, max(len(line) for line in [title, *body_lines]) + 4)
    box_h = len(body_lines) + 6
    start_y = max(1, (h - box_h) // 2)
    start_x = max(1, (w - (inner_w + 2)) // 2)

    border_attr = curses.color_pair(CP["modal_border"]) | curses.A_BOLD
    text_attr = curses.color_pair(CP["hud_text"]) | curses.A_BOLD
    accent_attr = curses.color_pair(CP["hud_accent"]) | curses.A_BOLD

    safe_addstr(stdscr, start_y, start_x, f"╔{'═' * inner_w}╗", border_attr)
    safe_addstr(stdscr, start_y + 1, start_x, f"║{title.center(inner_w)}║", accent_attr)
    safe_addstr(stdscr, start_y + 2, start_x, f"╠{'═' * inner_w}╣", border_attr)
    for idx, line in enumerate(body_lines):
        safe_addstr(stdscr, start_y + 3 + idx, start_x, f"║{line.center(inner_w)}║", text_attr)
    footer = "[R / ENTER] Return to Dungeon   |   [Q] Quit"
    safe_addstr(stdscr, start_y + 3 + len(body_lines), start_x, f"║{' ' * inner_w}║", border_attr)
    safe_addstr(stdscr, start_y + 4 + len(body_lines), start_x, f"║{footer.center(inner_w)}║", accent_attr)
    safe_addstr(stdscr, start_y + 5 + len(body_lines), start_x, f"╚{'═' * inner_w}╝", border_attr)


def render(
    stdscr: curses.window,
    world: DungeonWorld,
    player_x: int,
    player_y: int,
    facing: int,
    tick: int,
    dynamic_light: bool,
    status_msg: str,
) -> None:
    """Render the visible camera viewport, animated torches, knight sprite, and HUD."""
    stdscr.erase()
    height, width = stdscr.getmaxyx()
    view_h = max(1, height - 2)
    view_w = max(1, width)

    cam_x = max(0, min(WORLD_W - view_w, player_x - view_w // 2))
    cam_y = max(0, min(WORLD_H - view_h, player_y - view_h // 2))

    active_cell = world.nearby_cell(player_x, player_y)
    flicker_wave = math.sin(tick * 0.45) * 0.12 if dynamic_light else 0.0

    # 1. Render static world tiles with dynamic torchlight shading
    for sy in range(view_h):
        wy = cam_y + sy
        if wy >= WORLD_H:
            break
        row_tiles = world.grid[wy]
        row_light = world.base_light[wy]
        for sx in range(view_w):
            wx = cam_x + sx
            if wx >= WORLD_W:
                break
            tile = row_tiles[wx]
            light = max(0.0, row_light[wx] + (flicker_wave if row_light[wx] > 0.1 else 0.0))
            attr = resolve_tile_attr(tile, light)
            if tile.char != " " or tile.kind != "void":
                safe_addstr(stdscr, sy, sx, tile.char, attr)

    # 2. Highlight active cell plaque if knight is standing at its doorway
    if active_cell is not None:
        px_scr = active_cell.cx - 4 - cam_x
        py_scr = active_cell.plaque_y - cam_y
        if 0 <= py_scr < view_h:
            safe_addstr(
                stdscr,
                py_scr,
                px_scr,
                f"╡ {active_cell.number:02d} ╞",
                curses.color_pair(CP["plaque_active"]) | curses.A_BOLD,
            )

    # 3. Render animated flickering torches + rising ember sparks
    flame_chars = ("▲", "♦", "▲", "*")
    spark_chars = ("·", "'", "°", " ")
    for idx, torch in enumerate(world.torches):
        tx = torch.x - cam_x
        ty = torch.y - cam_y
        if not (0 <= tx < view_w and 0 <= ty < view_h):
            continue
        frame = (tick + idx) % len(flame_chars) if dynamic_light else 0
        core_ch = flame_chars[frame]
        spark_ch = spark_chars[(tick + idx * 2) % len(spark_chars)] if dynamic_light else "·"

        # Flame core
        safe_addstr(
            stdscr,
            ty,
            tx,
            core_ch,
            curses.color_pair(CP["flame_core"]) | curses.A_BOLD,
        )
        # Warm side glow / halo
        if dynamic_light and (tick + idx) % 2 == 0:
            safe_addstr(stdscr, ty, tx - 1, "(", curses.color_pair(CP["flame_outer"]))
            safe_addstr(stdscr, ty, tx + 1, ")", curses.color_pair(CP["flame_outer"]))
        # Rising spark above flame
        if ty - 1 >= 0 and spark_ch != " ":
            safe_addstr(
                stdscr,
                ty - 1,
                tx,
                spark_ch,
                curses.color_pair(CP["flame_mid"]) | curses.A_BOLD,
            )

    # 4. Render detailed directional Knight sprite (silver helm, crimson cape, golden sword)
    ksx = player_x - cam_x
    ksy = player_y - cam_y
    helm_attr = curses.color_pair(CP["knight_helm"]) | curses.A_BOLD
    cape_attr = curses.color_pair(CP["knight_cape"]) | curses.A_BOLD
    sword_attr = curses.color_pair(CP["knight_sword"]) | curses.A_BOLD
    boots_attr = curses.color_pair(CP["knight_boots"]) | curses.A_BOLD

    # Row -1: Visored steel helmet
    safe_addstr(stdscr, ksy - 1, ksx - 1, "[≡]", helm_attr)
    # Row 0: Flowing red cape + armored torso + golden sword
    if facing >= 0:
        safe_addstr(stdscr, ksy, ksx - 2, "◄", cape_attr)
        safe_addstr(stdscr, ksy, ksx - 1, "▓", cape_attr)
        safe_addstr(stdscr, ksy, ksx, "█", helm_attr)
        safe_addstr(stdscr, ksy, ksx + 1, "═►", sword_attr)
    else:
        safe_addstr(stdscr, ksy, ksx - 2, "◄═", sword_attr)
        safe_addstr(stdscr, ksy, ksx, "█", helm_attr)
        safe_addstr(stdscr, ksy, ksx + 1, "▓", cape_attr)
        safe_addstr(stdscr, ksy, ksx + 2, "►", cape_attr)
    # Row +1: Armored boots
    safe_addstr(stdscr, ksy + 1, ksx - 1, "/ \\", boots_attr)

    # 5. Bottom HUD bar
    hud_top = (
        f" ⚔ THE DUNGEON ARCADE  |  WASD/ARROWS: Move  |  ENTER: Select  |  "
        f"L: Light ({'ON' if dynamic_light else 'OFF'})  |  Q/ESC: Quit "
    )
    safe_addstr(
        stdscr,
        height - 2,
        0,
        hud_top.ljust(width - 1),
        curses.color_pair(CP["hud_accent"]) | curses.A_BOLD,
    )

    if status_msg:
        bottom_line = f" {status_msg}"
        bottom_attr = curses.color_pair(CP["plaque_active"]) | curses.A_BOLD
    elif active_cell is not None:
        game_title = CELL_GAMES.get(active_cell.number, "UNKNOWN CELL")
        bottom_line = (
            f" ▸ CELL {active_cell.number:02d}: {game_title}  —  Press ENTER to enter"
        )
        bottom_attr = curses.color_pair(CP["hud_accent"]) | curses.A_BOLD
    elif world.near_exit(player_x, player_y):
        bottom_line = " ▸ GRAND DUNGEON EXIT  —  Press ENTER to leave the arcade"
        bottom_attr = curses.color_pair(CP["banner"]) | curses.A_BOLD
    else:
        bottom_line = (
            " Explore the torchlit dungeon corridor. Walk to any cell doorway (01-10) "
            "and press ENTER."
        )
        bottom_attr = curses.color_pair(CP["hud_text"])

    safe_addstr(stdscr, height - 1, 0, bottom_line.ljust(width - 1), bottom_attr)

    stdscr.noutrefresh()
    curses.doupdate()


def game_loop(stdscr: curses.window) -> None:
    """Main fixed-FPS curses loop."""
    curses.curs_set(0)
    stdscr.keypad(True)
    stdscr.timeout(FRAME_MS)
    init_colors()

    world = DungeonWorld()
    player_x = 74
    player_y = 24
    facing = 1  # 1 = right, -1 = left
    dynamic_light = True
    status_msg = ""
    tick = 0

    while True:
        height, width = stdscr.getmaxyx()
        if height < MIN_TERM_H or width < MIN_TERM_W:
            draw_size_guard(stdscr, height, width)
            key = stdscr.getch()
            if key in (ord("q"), ord("Q"), 27):
                break
            continue

        render(stdscr, world, player_x, player_y, facing, tick, dynamic_light, status_msg)
        key = stdscr.getch()
        tick += 1

        if key == -1:
            continue

        status_msg = ""

        if key in (ord("q"), ord("Q"), 27):
            break

        if key in (ord("l"), ord("L")):
            dynamic_light = not dynamic_light
            status_msg = f"Dynamic torchlight {'ENABLED' if dynamic_light else 'DISABLED'}."
            continue

        dx = dy = 0
        if key in (curses.KEY_UP, ord("w"), ord("W")):
            dy = -1
        elif key in (curses.KEY_DOWN, ord("s"), ord("S")):
            dy = 1
        elif key in (curses.KEY_LEFT, ord("a"), ord("A")):
            dx = -1
            facing = -1
        elif key in (curses.KEY_RIGHT, ord("d"), ord("D")):
            dx = 1
            facing = 1

        if dx or dy:
            nx = player_x + dx
            ny = player_y + dy
            # Check knight footprint collision (center + shoulders + feet)
            footprint = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]
            if not any(world.is_blocked(nx + ox, ny + oy) for ox, oy in footprint):
                player_x, player_y = nx, ny
            continue

        if key in (10, 13, curses.KEY_ENTER):
            cell = world.nearby_cell(player_x, player_y)
            if cell is not None:
                title = f"CELL {cell.number:02d} — {CELL_GAMES.get(cell.number, 'ARCADE')}"
                body = [
                    "You unlock the heavy iron bars and step inside...",
                    "",
                    "Game plugin hook ready for GameFactory.create()",
                ]
                draw_modal(stdscr, title, body)
                stdscr.noutrefresh()
                curses.doupdate()
                while True:
                    k = stdscr.getch()
                    if k in (ord("r"), ord("R"), 10, 13, 27, ord("q"), ord("Q")):
                        break
                if k in (ord("q"), ord("Q"), 27):
                    break
                status_msg = f"Returned from Cell {cell.number:02d}."
            elif world.near_exit(player_x, player_y):
                break
            else:
                status_msg = "Walk up to a numbered cell doorway (01-10) and press ENTER."


def main() -> None:
    """Entry point with graceful Ctrl+C handling."""
    try:
        curses.wrapper(game_loop)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()