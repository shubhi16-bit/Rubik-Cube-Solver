"""
Pure-Python solvers for 2x2 Cube, Pyraminx, and 4x4 Cube,
all powered by `puzzle_engine.py`.
"""

from collections import deque
import time
from puzzle_engine import (
    MOVES_2X2,
    MOVES_PYRAMINX,
    SOLVED_STATES,
    apply_move,
    is_solved,
)


# ==========================================================================
# 1. 2x2 CUBE SOLVER (Bidirectional BFS over U, R, F -> shortest solution)
# ==========================================================================

def solve_2x2(cube_str: str, timeout: float = 8.0) -> list[str]:
    cleaned = cube_str.strip().upper()
    if len(cleaned) != 24:
        raise ValueError(f"2x2 cube must have 24 stickers (got {len(cleaned)}).")
    for ch in "URFDLB":
        if cleaned.count(ch) != 4:
            raise ValueError(f"2x2 cube needs 4 stickers of each colour (check {ch}: {cleaned.count(ch)}/4).")

    solved = SOLVED_STATES["2x2"]
    if is_solved("2x2", cleaned):
        return []

    deadline = time.monotonic() + timeout
    move_names = list(MOVES_2X2.keys())
    inv_map = {
        "U": "U'", "U'": "U", "U2": "U2",
        "R": "R'", "R'": "R", "R2": "R2",
        "F": "F'", "F'": "F", "F2": "F2",
    }

    fwd_visited = {cleaned: []}
    bwd_visited = {solved: []}
    fwd_q = deque([cleaned])
    bwd_q = deque([solved])

    for _depth in range(7):
        for _ in range(len(fwd_q)):
            if time.monotonic() >= deadline:
                raise TimeoutError("2x2 solver timed out.")
            cur = fwd_q.popleft()
            path = fwd_visited[cur]
            last_face = path[-1][0] if path else ""
            for mv in move_names:
                if mv[0] == last_face:
                    continue
                nxt = apply_move("2x2", cur, mv)
                if nxt in bwd_visited:
                    bwd_path = [inv_map[m] for m in reversed(bwd_visited[nxt])]
                    return path + [mv] + bwd_path
                if nxt not in fwd_visited:
                    fwd_visited[nxt] = path + [mv]
                    fwd_q.append(nxt)

        for _ in range(len(bwd_q)):
            if time.monotonic() >= deadline:
                raise TimeoutError("2x2 solver timed out.")
            cur = bwd_q.popleft()
            path = bwd_visited[cur]
            last_face = path[-1][0] if path else ""
            for mv in move_names:
                if mv[0] == last_face:
                    continue
                nxt = apply_move("2x2", cur, mv)
                if nxt in fwd_visited:
                    bwd_path = [inv_map[m] for m in reversed(path + [mv])]
                    return fwd_visited[nxt] + bwd_path
                if nxt not in bwd_visited:
                    bwd_visited[nxt] = path + [mv]
                    bwd_q.append(nxt)

    raise ValueError("This 2x2 cube state could not be solved. Please check your stickers.")


# ==========================================================================
# 2. PYRAMINX SOLVER (4 tips + bidirectional BFS over U, L, R, B)
# ==========================================================================

def _mask_pyra_tips(s: str) -> str:
    """Replaces the 12 tip stickers with '.' so layer BFS ignores tip orientation."""
    chars = list(s)
    for idx in (0, 9, 18, 4, 31, 17, 8, 22, 35, 13, 27, 26):
        chars[idx] = "."
    return "".join(chars)


def solve_pyraminx(pyra_str: str, timeout: float = 8.0) -> list[str]:
    """
    Validates and solves a 36-character F L R D Pyraminx string.
    1. Solves the 24 non-tip stickers using bidirectional BFS over {U, U', L, L', R, R', B, B'}.
    2. Solves the 4 tips (u, l, r, b) at the end.
    """
    cleaned = pyra_str.strip().upper()
    if len(cleaned) != 36:
        raise ValueError(f"Pyraminx must have 36 stickers (got {len(cleaned)}).")
    for ch in "FLRD":
        if cleaned.count(ch) != 9:
            raise ValueError(f"Pyraminx needs 9 stickers of each colour (check {ch}: {cleaned.count(ch)}/9).")

    solved = SOLVED_STATES["pyraminx"]
    if cleaned == solved:
        return []

    deadline = time.monotonic() + timeout
    start_masked = _mask_pyra_tips(cleaned)
    goal_masked = _mask_pyra_tips(solved)

    layer_moves = [m for m in MOVES_PYRAMINX.keys() if m[0].isupper()]
    inv_map = {m: (m[0] if m.endswith("'") else f"{m}'") for m in layer_moves}

    layer_path: list[str] = []
    if start_masked != goal_masked:
        fwd_visited = {start_masked: []}
        bwd_visited = {goal_masked: []}
        fwd_q = deque([start_masked])
        bwd_q = deque([goal_masked])
        found = False

        for _depth in range(7):
            if found:
                break
            for _ in range(len(fwd_q)):
                if time.monotonic() >= deadline:
                    raise TimeoutError("Pyraminx solver timed out.")
                state = fwd_q.popleft()
                path = fwd_visited[state]
                last_face = path[-1][0] if path else ""
                for mv in layer_moves:
                    if mv[0] == last_face:
                        continue
                    nxt = apply_move("pyraminx", state, mv)
                    if nxt in bwd_visited:
                        bwd_path = [inv_map[m] for m in reversed(bwd_visited[nxt])]
                        layer_path = path + [mv] + bwd_path
                        found = True
                        break
                    if nxt not in fwd_visited:
                        fwd_visited[nxt] = path + [mv]
                        fwd_q.append(nxt)
                if found:
                    break

            if found:
                break

            for _ in range(len(bwd_q)):
                if time.monotonic() >= deadline:
                    raise TimeoutError("Pyraminx solver timed out.")
                state = bwd_q.popleft()
                path = bwd_visited[state]
                last_face = path[-1][0] if path else ""
                for mv in layer_moves:
                    if mv[0] == last_face:
                        continue
                    nxt = apply_move("pyraminx", state, mv)
                    if nxt in fwd_visited:
                        bwd_path = [inv_map[m] for m in reversed(path + [mv])]
                        layer_path = fwd_visited[nxt] + bwd_path
                        found = True
                        break
                    if nxt not in bwd_visited:
                        bwd_visited[nxt] = path + [mv]
                        bwd_q.append(nxt)
                if found:
                    break

        if not found:
            raise ValueError("This Pyraminx state could not be solved. Please check your stickers.")

    # Apply layer moves to the full state, then fix the 4 tips
    cur = cleaned
    for mv in layer_path:
        cur = apply_move("pyraminx", cur, mv)

    tip_moves = []
    for idx, target, m1, m2 in ((0, "F", "u", "u'"), (4, "F", "l", "l'"), (8, "F", "r", "r'"), (13, "L", "b", "b'")):
        if cur[idx] != target:
            for mv in (m1, m2):
                cand = apply_move("pyraminx", cur, mv)
                if cand[idx] == target:
                    tip_moves.append(mv)
                    cur = cand
                    break

    return layer_path + tip_moves


# ==========================================================================
# 3. 4x4 CUBE VALIDATION — 4x4 solver planned for version 2
# ==========================================================================

def solve_4x4(cube_str: str) -> list[str]:
    cleaned = cube_str.strip().upper()
    if len(cleaned) != 96:
        raise ValueError(f"4x4 cube must have 96 stickers (got {len(cleaned)}).")
    for ch in "URFDLB":
        if cleaned.count(ch) != 16:
            raise ValueError(f"4x4 cube needs 16 stickers of each colour (check {ch}: {cleaned.count(ch)}/16).")

    if is_solved("4x4", cleaned):
        return []

    raise ValueError(
        "4x4 full reduction solving is not yet available offline. "
        "Please use 2x2, 3x3, or Pyraminx for guaranteed exact solutions."
    )
