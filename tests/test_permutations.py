"""
Tests every move in puzzle_engine.py for:
  a) valid permutation (every index 0..N-1 appears exactly once),
  b) order check (3x == identity for Pyraminx; 4x == identity for 2x2 and 3x3),
  c) move + inverse == identity.
"""

from puzzle_engine import PUZZLE_MOVES, SOLVED_STATES, apply_move, apply_moves


def check_puzzle_moves(puzzle: str, order: int):
    moves = PUZZLE_MOVES[puzzle]
    n = len(SOLVED_STATES[puzzle])
    failures = []

    for name, perm in moves.items():
        # a) Valid permutation
        if sorted(perm) != list(range(n)):
            failures.append((name, "not a valid permutation (missing/duplicate index)"))
            continue

        # b) Applying move `order` times gives identity
        s = SOLVED_STATES[puzzle]
        cur = apply_moves(puzzle, s, [name] * order)
        if cur != s:
            failures.append((name, f"applying {order}x did not return identity"))

        # c) Move then inverse gives identity
        inv = name[:-1] if name.endswith("'") else (name if name.endswith("2") else f"{name}'")
        if inv in moves:
            cur2 = apply_move(puzzle, apply_move(puzzle, s, name), inv)
            if cur2 != s:
                failures.append((name, f"{name} + {inv} did not return identity"))

    if failures:
        print(f"[FAIL] {puzzle}: {len(failures)} move failures: {failures}")
    else:
        print(f"[PASS] {puzzle}: all {len(moves)} moves passed (a, b, c)!")


if __name__ == "__main__":
    check_puzzle_moves("pyraminx", 3)
    check_puzzle_moves("2x2", 4)
    check_puzzle_moves("3x3", 4)
