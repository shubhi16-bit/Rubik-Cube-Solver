from unittest.mock import patch

from app import app
from face_state import solver_state_to_ui_faces, ui_faces_to_solver_state
from puzzle_engine import SOLVED_STATES, apply_move, apply_moves, is_solved
from puzzle_solvers import solve_2x2, solve_pyraminx


VALID_AFTER_R = "UUFUUFUUFRRRRRRRRRFFDFFDFFDDDBDDBDDBLLLLLLLLLUBBUBBUBB"
WRONG_COUNTS = "RUUUUUUUURRRRRRRRRFFFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB"
IMPOSSIBLE = "UUUUUUUFURRRRRRRRRFUFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB"


def test_health_and_json_http_errors():
    client = app.test_client()

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json() == {"ok": True}

    missing = client.get("/api/missing")
    assert missing.status_code == 404
    assert missing.get_json() == {"ok": False, "error": "NOT_FOUND"}

    wrong_method = client.get("/api/solve")
    assert wrong_method.status_code == 405
    assert wrong_method.get_json() == {"ok": False, "error": "METHOD_NOT_ALLOWED"}


def test_cube_input_errors_are_structured():
    client = app.test_client()

    too_short = client.post("/api/solve", json={"cube": "URF", "puzzle": "3x3"})
    assert too_short.status_code == 400
    assert too_short.get_json() == {
        "ok": False,
        "error": "WRONG_LENGTH",
        "details": {"expected": 54, "actual": 3, "order": "U R F D L B"},
    }

    wrong_counts = client.post("/api/solve", json={"cube": WRONG_COUNTS, "puzzle": "3x3"})
    assert wrong_counts.status_code == 400
    assert wrong_counts.get_json()["error"] == "COLOUR_COUNTS"

    impossible = client.post("/api/solve", json={"cube": IMPOSSIBLE, "puzzle": "3x3"})
    assert impossible.status_code == 400
    assert impossible.get_json()["error"] == "IMPOSSIBLE_CUBE"

    moves = client.post("/api/solve", json={"cube": "R U F D L B", "puzzle": "3x3"})
    assert moves.status_code == 400
    assert moves.get_json()["error"] == "MOVES_INPUT"


def test_supplied_cube_gets_single_move_solution():
    client = app.test_client()
    response = client.post("/api/solve", json={"cube": VALID_AFTER_R, "puzzle": "3x3"})

    assert response.status_code == 200
    solution = response.get_json()
    assert solution["ok"] is True
    assert solution["alg"] == "R'"
    assert solution["verified"] is True


def test_scan_corrections_are_applied_before_cube_validation():
    client = app.test_client()
    face_order = ("U", "R", "F", "D", "L", "B")
    faces = {face: [face] * 9 for face in face_order}
    faces["U"][0] = "R"
    hsv_faces = {face: [[0, 0, 0]] * 9 for face in face_order}
    classified = {"faces": faces, "cube_string": "", "counts": {}}

    with patch("app.classify_cube_hsv", return_value=classified):
        response = client.post(
            "/api/classify",
            json={
                "faces_hsv": hsv_faces,
                "puzzle": "3x3",
                "corrections": {"U": ["U"] + [None] * 8},
            },
        )

    assert response.status_code == 200
    result = response.get_json()
    assert result["cube_string"] == SOLVED_STATES["3x3"]
    assert result["counts"] == {face: 9 for face in face_order}


def test_scan_corrections_reject_invalid_face_or_sticker_values():
    client = app.test_client()
    hsv_faces = {face: [[0, 0, 0]] * 9 for face in ("U", "R", "F", "D", "L", "B")}
    classified = {
        "faces": {face: [face] * 9 for face in ("U", "R", "F", "D", "L", "B")},
        "cube_string": SOLVED_STATES["3x3"],
        "counts": {},
    }

    with patch("app.classify_cube_hsv", return_value=classified):
        response = client.post(
            "/api/classify",
            json={
                "faces_hsv": hsv_faces,
                "puzzle": "3x3",
                "corrections": {"U": ["X"] + [None] * 8},
            },
        )

    assert response.status_code == 400
    assert response.get_json() == {"ok": False, "error": "BAD_INPUT"}


def test_ui_face_conversion_round_trip_and_solving():
    client = app.test_client()
    scramble = ["R", "U", "R'", "U'"]
    for puzzle in ("2x2", "3x3", "pyraminx"):
        scrambled = apply_moves(puzzle, SOLVED_STATES[puzzle], scramble)
        ui_faces = solver_state_to_ui_faces(scrambled, puzzle)
        assert ui_faces_to_solver_state(ui_faces, puzzle) == scrambled

        response = client.post("/api/solve", json={"puzzle": puzzle, "faces": ui_faces})
        assert response.status_code == 200
        solution = response.get_json()
        assert solution["verified"] is True
        assert is_solved(puzzle, apply_moves(puzzle, scrambled, solution["moves"]))


def test_2x2_moves_match_the_3x3_corner_projection():
    face_corners = (0, 2, 6, 8)
    for move in ("U", "U2", "U'", "R", "R2", "R'", "F", "F2", "F'"):
        state_3x3 = apply_move("3x3", SOLVED_STATES["3x3"], move)
        projected = "".join(
            state_3x3[face_index * 9 + index]
            for face_index in range(6)
            for index in face_corners
        )
        assert apply_move("2x2", SOLVED_STATES["2x2"], move) == projected


def test_corner_errors_are_specific_and_include_sticker_positions():
    client = app.test_client()

    def cube_with_changes(puzzle, changes):
        stickers_per_face = 4 if puzzle == "2x2" else 9
        state = list(SOLVED_STATES[puzzle])
        for face, index, colour in changes:
            face_index = ("U", "R", "F", "D", "L", "B").index(face)
            state[face_index * stickers_per_face + index] = colour
        return "".join(state)

    invalid_corner = cube_with_changes(
        "3x3", [("R", 0, "U"), ("F", 0, "R"), ("D", 2, "F"), ("U", 6, "D")]
    )
    opposite_colours = cube_with_changes("3x3", [("R", 0, "D"), ("D", 0, "R")])
    duplicate_corner = cube_with_changes("3x3", [("R", 0, "L"), ("L", 8, "R")])
    twisted_corner = cube_with_changes("3x3", [("U", 8, "R"), ("R", 0, "F"), ("F", 2, "U")])
    impossible_edge = cube_with_changes("3x3", [("U", 7, "F"), ("F", 1, "U")])
    impossible_2x2_corner = cube_with_changes(
        "2x2", [("R", 0, "U"), ("F", 0, "R"), ("D", 1, "F"), ("U", 2, "D")]
    )
    opposite_2x2_colours = cube_with_changes("2x2", [("R", 0, "D"), ("D", 0, "R")])
    duplicate_2x2_corner = cube_with_changes("2x2", [("R", 0, "L"), ("L", 3, "R")])
    twisted_2x2_corner = cube_with_changes("2x2", [("U", 3, "R"), ("R", 0, "F"), ("F", 1, "U")])

    cases = (
        ("3x3", invalid_corner, "INVALID_CORNER"),
        ("3x3", opposite_colours, "INVALID_CORNER"),
        ("3x3", duplicate_corner, "DUPLICATE_CORNER"),
        ("3x3", twisted_corner, "TWISTED_CORNER"),
        ("3x3", impossible_edge, "IMPOSSIBLE_CUBE"),
        ("2x2", impossible_2x2_corner, "INVALID_CORNER"),
        ("2x2", opposite_2x2_colours, "INVALID_CORNER"),
        ("2x2", duplicate_2x2_corner, "DUPLICATE_CORNER"),
        ("2x2", twisted_2x2_corner, "TWISTED_CORNER"),
    )
    for puzzle, cube, expected_error in cases:
        response = client.post("/api/solve", json={"cube": cube, "puzzle": puzzle})
        assert response.status_code == 400
        result = response.get_json()
        assert result["error"] == expected_error
        if expected_error in {"INVALID_CORNER", "DUPLICATE_CORNER", "TWISTED_CORNER"}:
            assert result["details"]["stickers"]


def test_apply_moves_uses_the_shared_move_engine():
    client = app.test_client()
    response = client.post("/api/apply-moves", json={"moves": ["R"], "puzzle": "3x3"})

    assert response.status_code == 200
    result = response.get_json()
    assert result["ok"] is True
    assert result["cube"] == apply_move("3x3", SOLVED_STATES["3x3"], "R")


def test_search_solvers_enforce_their_deadlines():
    cases = (
        ("2x2", solve_2x2, apply_move("2x2", SOLVED_STATES["2x2"], "U")),
        (
            "pyraminx",
            solve_pyraminx,
            apply_move("pyraminx", SOLVED_STATES["pyraminx"], "U"),
        ),
    )
    for _, solver, scrambled in cases:
        try:
            solver(scrambled, timeout=0)
        except TimeoutError:
            continue
        raise AssertionError("Expected the search solver to enforce its deadline")
