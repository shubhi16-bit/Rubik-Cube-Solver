"""
Automated test suite for the Rubik's Cube Solver:
1. Tests ', 2, and normal moves separately in puzzle_engine.
2. Runs 1000 random scrambles each for 2x2, 3x3, and Pyraminx, solving and
   verifying every single one reaches SOLVED_STATES[puzzle].
3. Tests a hard-coded known 3x3 state through the full HSV scan -> classify -> solve API.
"""

import io
import random
import cv2
import numpy as np

from app import app
from puzzle_engine import (
    PUZZLE_MOVES,
    SOLVED_STATES,
    apply_move,
    apply_moves,
    is_solved,
)
from solver import solve_puzzle


def test_move_variants():
    """Test normal, ', and 2 moves separately."""
    for puzzle in ("2x2", "3x3", "4x4"):
        s0 = SOLVED_STATES[puzzle]
        for face in ("U", "R", "F"):
            # Normal + ' == identity
            s1 = apply_move(puzzle, s0, face)
            assert s1 != s0
            assert apply_move(puzzle, s1, f"{face}'") == s0
            # 2 + 2 == identity
            s2 = apply_move(puzzle, s0, f"{face}2")
            assert s2 != s0
            assert apply_move(puzzle, s2, f"{face}2") == s0

    # Pyraminx: normal + ' == identity
    p0 = SOLVED_STATES["pyraminx"]
    for mv in ("U", "L", "R", "B", "u", "l", "r", "b"):
        p1 = apply_move("pyraminx", p0, mv)
        assert p1 != p0
        assert apply_move("pyraminx", p1, f"{mv}'") == p0
    print("[PASS] Move variants (normal, ', 2) verified for all puzzles.")


def test_1000_scrambles(puzzle: str, count: int = 1000, scramble_len: int = 12):
    rng = random.Random(42)
    move_names = list(PUZZLE_MOVES[puzzle].keys())
    for i in range(count):
        scramble = [rng.choice(move_names) for _ in range(scramble_len)]
        scrambled = apply_moves(puzzle, SOLVED_STATES[puzzle], scramble)
        sol = solve_puzzle(scrambled, puzzle=puzzle)
        assert sol["verified"] is True
        final_state = apply_moves(puzzle, scrambled, sol["moves"])
        assert is_solved(puzzle, final_state), f"{puzzle} scramble #{i} failed!"
    print(f"[PASS] {puzzle}: {count}/{count} random scrambles solved & verified!")


def test_known_scan_api():
    """Tests a hard-coded known 3x3 scramble through /api/sample-face -> /api/classify -> /api/solve."""
    known_scramble = ["R", "U", "R'", "U'", "F2", "D'", "L", "B2"]
    expected_str = apply_moves("3x3", SOLVED_STATES["3x3"], known_scramble)

    bgr_palette = {
        "U": (245, 245, 245),
        "R": (35, 30, 210),
        "F": (60, 170, 50),
        "D": (30, 225, 240),
        "L": (20, 125, 245),
        "B": (195, 85, 25),
    }

    client = app.test_client()
    faces_hsv = {}
    for idx, face in enumerate(["U", "R", "F", "D", "L", "B"]):
        face_chars = expected_str[idx * 9 : (idx + 1) * 9]
        img = np.zeros((300, 300, 3), dtype=np.uint8)
        for cell_i, ch in enumerate(face_chars):
            r, c = divmod(cell_i, 3)
            img[r * 100 : (r + 1) * 100, c * 100 : (c + 1) * 100] = bgr_palette[ch]
        ok, buf = cv2.imencode(".jpg", img)
        assert ok
        resp = client.post(
            "/api/sample-face",
            data={"photo": (io.BytesIO(buf.tobytes()), f"{face}.jpg"), "puzzle": "3x3"},
            content_type="multipart/form-data",
        )
        assert resp.status_code == 200
        faces_hsv[face] = resp.get_json()["hsv"]

    cls_data = client.post("/api/classify", json={"faces_hsv": faces_hsv, "puzzle": "3x3"}).get_json()
    assert cls_data["cube_string"] == expected_str
    assert cls_data["is_valid"] is True

    sol = client.post("/api/solve", json={"faces": cls_data["faces"], "puzzle": "3x3"}).get_json()
    assert sol["verified"] is True
    assert is_solved("3x3", apply_moves("3x3", expected_str, sol["moves"]))
    print(f"[PASS] Known 3x3 scan API test solved in {sol['move_count']} moves: {sol['alg']}")


if __name__ == "__main__":
    test_move_variants()
    test_1000_scrambles("2x2", 1000, scramble_len=10)
    test_1000_scrambles("pyraminx", 1000, scramble_len=10)
    test_1000_scrambles("3x3", 1000, scramble_len=15)
    test_known_scan_api()
    print("ALL AUTOMATED TESTS PASSED!")
