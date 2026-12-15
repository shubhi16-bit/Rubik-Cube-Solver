"""
Pure state & move permutation engine for 2x2, 3x3, 4x4, and Pyraminx.
Zero UI or Flask dependencies — shared by solvers, verification, and tests.

Sticker indexing conventions:
- 2x2 (24): U(0..3), R(4..7), F(8..11), D(12..15), L(16..19), B(20..23),
  with each face's corners in row-major order
- 3x3 (54): U(0..8), R(9..17), F(18..26), D(27..35), L(36..44), B(45..53)
- 4x4 (96): U(0..15), R(16..31), F(32..47), D(48..63), L(64..79), B(80..95)
- Pyraminx (36): F(0..8), L(9..17), R(18..26), D(27..35)
  Per face (9 triangles):
    Row 0: 0 (top tip)
    Row 1: 1 (left), 2 (axial centre), 3 (right)
    Row 2: 4 (bottom-left tip), 5 (bottom-left inner), 6 (bottom centre), 7 (bottom-right inner), 8 (bottom-right tip)
"""

SOLVED_STATES = {
    "2x2": "UUUURRRRFFFFDDDDLLLLBBBB",
    "3x3": "UUUUUUUUURRRRRRRRRFFFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB",
    "4x4": "U" * 16 + "R" * 16 + "F" * 16 + "D" * 16 + "L" * 16 + "B" * 16,
    "pyraminx": "FFFFFFFFFLLLLLLLLLRRRRRRRRRDDDDDDDDD",
}


def _build_perm(cycles: list[tuple[int, ...]], n: int) -> tuple[int, ...]:
    """Builds a permutation tuple from a list of cyclic index tuples."""
    p = list(range(n))
    for cyc in cycles:
        for i in range(len(cyc)):
            p[cyc[(i + 1) % len(cyc)]] = cyc[i]
    return tuple(p)


def _compose(p1: tuple[int, ...], p2: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(p1[i] for i in p2)


def _expand_variants(base_cycles: dict[str, list[tuple[int, ...]]], n: int) -> dict[str, tuple[int, ...]]:
    moves: dict[str, tuple[int, ...]] = {}
    for name, cyc in base_cycles.items():
        p1 = _build_perm(cyc, n)
        p2 = _compose(p1, p1)
        p3 = _compose(p2, p1)
        moves[name] = p1
        moves[f"{name}2"] = p2
        moves[f"{name}'"] = p3
    return moves


# ==========================================================================
# 3x3 PERMUTATIONS (54)
# ==========================================================================
_3X3_BASE = {
    "U": [(0, 2, 8, 6), (1, 5, 7, 3), (18, 36, 45, 9), (19, 37, 46, 10), (20, 38, 47, 11)],
    "R": [(9, 11, 17, 15), (10, 14, 16, 12), (2, 51, 29, 20), (5, 48, 32, 23), (8, 45, 35, 26)],
    "F": [(18, 20, 26, 24), (19, 23, 25, 21), (6, 9, 29, 44), (7, 12, 28, 41), (8, 15, 27, 38)],
    "D": [(27, 29, 35, 33), (28, 32, 34, 30), (24, 15, 51, 42), (25, 16, 52, 43), (26, 17, 53, 44)],
    "L": [(36, 38, 44, 42), (37, 41, 43, 39), (0, 18, 27, 53), (3, 21, 30, 50), (6, 24, 33, 47)],
    "B": [(45, 47, 53, 51), (46, 50, 52, 48), (0, 42, 35, 11), (1, 39, 34, 14), (2, 36, 33, 17)],
}
MOVES_3X3 = _expand_variants(_3X3_BASE, 54)


# ==========================================================================
# 2x2 PERMUTATIONS (24), projected from the 3x3 corner facelets
# ==========================================================================
def _project_3x3_corner_moves() -> dict[str, tuple[int, ...]]:
    """Keep 2x2 corner stickers in the same row-major convention as 3x3."""
    corner_facelets = (0, 2, 6, 8)
    facelet_to_2x2 = {}
    ordered_facelets = []
    for face_index in range(6):
        for corner_index, facelet_index in enumerate(corner_facelets):
            facelet = face_index * 9 + facelet_index
            facelet_to_2x2[facelet] = face_index * 4 + corner_index
            ordered_facelets.append(facelet)

    projected = {}
    for face in ("U", "R", "F"):
        for suffix in ("", "2", "'"):
            move = f"{face}{suffix}"
            permutation = MOVES_3X3[move]
            projected[move] = tuple(
                facelet_to_2x2[permutation[facelet]]
                for facelet in ordered_facelets
            )
    return projected


MOVES_2X2 = _project_3x3_corner_moves()


# ==========================================================================
# 4x4 PERMUTATIONS (96) — 4x4 solver planned for version 2
# ==========================================================================
def _face_cycles_4x4(offset: int) -> list[tuple[int, ...]]:
    return [
        (offset + 0, offset + 3, offset + 15, offset + 12),
        (offset + 1, offset + 7, offset + 14, offset + 8),
        (offset + 2, offset + 11, offset + 13, offset + 4),
        (offset + 5, offset + 6, offset + 10, offset + 9),
    ]


_4X4_BASE = {
    "U": _face_cycles_4x4(0) + [(32, 64, 80, 16), (33, 65, 81, 17), (34, 66, 82, 18), (35, 67, 83, 19)],
    "R": _face_cycles_4x4(16) + [(3, 92, 51, 35), (7, 88, 55, 39), (11, 84, 59, 43), (15, 80, 63, 47)],
    "F": _face_cycles_4x4(32) + [(12, 16, 51, 79), (13, 20, 50, 75), (14, 24, 49, 71), (15, 28, 48, 67)],
    "D": _face_cycles_4x4(48) + [(44, 28, 92, 76), (45, 29, 93, 77), (46, 30, 94, 78), (47, 31, 95, 79)],
    "L": _face_cycles_4x4(64) + [(0, 32, 48, 95), (4, 36, 52, 91), (8, 40, 56, 87), (12, 44, 60, 83)],
    "B": _face_cycles_4x4(80) + [(0, 76, 63, 19), (1, 72, 62, 23), (2, 68, 61, 27), (3, 64, 60, 31)],
}
MOVES_4X4 = _expand_variants(_4X4_BASE, 96)


# ==========================================================================
# PYRAMINX PERMUTATIONS (36: F 0..8, L 9..17, R 18..26, D 27..35)
# Loaded from pyraminx_tables.json (generated directly from cubing.js KPuzzle)
# ==========================================================================
import json
import pathlib

_PYRA_TABLES_PATH = pathlib.Path(__file__).resolve().parent / "pyraminx_tables.json"
_RAW_PYRA = json.loads(_PYRA_TABLES_PATH.read_text(encoding="utf-8"))
MOVES_PYRAMINX: dict[str, tuple[int, ...]] = {
    k: tuple(v) for k, v in _RAW_PYRA.items()
}


PUZZLE_MOVES = {
    "2x2": MOVES_2X2,
    "3x3": MOVES_3X3,
    "4x4": MOVES_4X4,
    "pyraminx": MOVES_PYRAMINX,
}


def apply_move(puzzle: str, state: str, move: str) -> str:
    """Applies a single move to `state` using the puzzle's permutation table."""
    moves_table = PUZZLE_MOVES[puzzle]
    if move not in moves_table:
        raise ValueError(f"Unknown move '{move}' for puzzle '{puzzle}'.")
    perm = moves_table[move]
    return "".join(state[i] for i in perm)


def apply_moves(puzzle: str, state: str, moves: list[str]) -> str:
    """Applies a sequence of moves to `state`."""
    cur = state
    for m in moves:
        cur = apply_move(puzzle, cur, m)
    return cur


def is_solved(puzzle: str, state: str) -> bool:
    """
    Returns True if `state` is solved for `puzzle`.
    For 2x2 and 4x4 (no fixed centres), any whole-cube orientation where all
    6 faces are uniform and distinct counts as solved.
    """
    if puzzle in ("2x2", "4x4"):
        per_face = 4 if puzzle == "2x2" else 16
        if len(state) != per_face * 6:
            return False
        face_colours = []
        for i in range(6):
            face = state[i * per_face : (i + 1) * per_face]
            if len(set(face)) != 1:
                return False
            face_colours.append(face[0])
        return set(face_colours) == set("URFDLB")
    return state == SOLVED_STATES[puzzle]
