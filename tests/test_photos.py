"""
Tests the HSV colour classifier against photo fixtures in `tests/photos/`
and `tests/photos/ground_truth.json`.
"""

import json
import pathlib
from color_detector import classify_cube_hsv, sample_face_hsv
from puzzle_engine import is_solved


def test_photos_ground_truth():
    photos_dir = pathlib.Path(__file__).resolve().parent / "photos"
    truth = json.loads((photos_dir / "ground_truth.json").read_text())

    faces_hsv = {}
    for face in truth["faces"]:
        img_bytes = (photos_dir / f"{face}.jpg").read_bytes()
        faces_hsv[face] = sample_face_hsv(img_bytes, puzzle=truth["puzzle"])["hsv"]

    result = classify_cube_hsv(faces_hsv, puzzle=truth["puzzle"])
    assert result["faces"] == truth["faces"], (
        f"Classifier mismatch!\nExpected: {truth['faces']}\nGot:      {result['faces']}"
    )
    print("[PASS] tests/photos/ ground-truth classifier test: 54/54 stickers matched!")


def test_rotated_solved_orientations():
    """2x2 and 4x4 must be treated as solved in any whole-cube orientation."""
    # Rotated 2x2: F on U, B on D, U on R, D on L, L on F, R on B
    rot_2x2 = "FFFF" + "UUUU" + "LLLL" + "BBBB" + "DDDD" + "RRRR"
    assert is_solved("2x2", rot_2x2) is True

    # Rotated 4x4
    rot_4x4 = "F" * 16 + "U" * 16 + "L" * 16 + "B" * 16 + "D" * 16 + "R" * 16
    assert is_solved("4x4", rot_4x4) is True
    print("[PASS] Rotated solved orientations verified for 2x2 and 4x4!")


if __name__ == "__main__":
    test_photos_ground_truth()
    test_rotated_solved_orientations()
