"""
Flask backend for the Rubik's Cube Solver web app.

The page and all API requests are served from this same local Flask origin.
"""

import re
from functools import wraps

from flask import Flask, current_app, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from color_detector import (
    classify_cube_hsv,
    sample_face_hsv,
)
from cube_validation import validate_corner_state
from face_state import FACE_ORDERS, STICKERS_PER_FACE, solver_state_to_ui_faces, ui_faces_to_solver_state
from puzzle_engine import PUZZLE_MOVES, SOLVED_STATES, apply_moves
from solver import solve_puzzle, validate_cube_string

app = Flask(__name__)
SUPPORTED_PUZZLES = {"2x2", "3x3", "pyraminx"}
MOVE_SEQUENCE = re.compile(r"[URFDLB](?:2|')?(?:\s+[URFDLB](?:2|')?)*", re.IGNORECASE)


class ApiRequestError(Exception):
    def __init__(self, code, status=400, details=None):
        super().__init__(code)
        self.code = code
        self.status = status
        self.details = details or {}


def _error_response(code, status, details=None):
    payload = {"ok": False, "error": code}
    if details:
        payload["details"] = details
    return jsonify(payload), status


def _api_endpoint(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except ApiRequestError as error:
            return _error_response(error.code, error.status, error.details)
        except TimeoutError:
            current_app.logger.exception("Solver request timed out")
            return _error_response("TIMEOUT", 504)
        except Exception:
            current_app.logger.exception("Unhandled API error at %s", request.path)
            return _error_response("SERVER_ERROR", 500)

    return wrapped


def _json_payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiRequestError("BAD_INPUT")
    return payload


def _validate_puzzle(puzzle):
    if puzzle not in SUPPORTED_PUZZLES:
        raise ApiRequestError("BAD_INPUT")


def _apply_scan_corrections(classified, corrections, puzzle):
    if not isinstance(corrections, dict):
        raise ApiRequestError("BAD_INPUT")

    face_order = FACE_ORDERS[puzzle]
    stickers_per_face = STICKERS_PER_FACE[puzzle]
    for face, face_corrections in corrections.items():
        if (
            face not in face_order
            or not isinstance(face_corrections, list)
            or len(face_corrections) != stickers_per_face
            or any(value is not None and value not in face_order for value in face_corrections)
        ):
            raise ApiRequestError("BAD_INPUT")

    faces = classified["faces"]
    for face, face_corrections in corrections.items():
        for index, value in enumerate(face_corrections):
            if value is not None:
                faces[face][index] = value

    classified["cube_string"] = "".join(
        "".join(faces[face]) for face in face_order
    )
    classified["counts"] = {
        colour: sum(sticker == colour for values in faces.values() for sticker in values)
        for colour in face_order
    }


def _cube_error(cube_string, puzzle, validation_error=""):
    if not isinstance(cube_string, str):
        return ApiRequestError("BAD_INPUT")

    cleaned = cube_string.strip().upper()
    if MOVE_SEQUENCE.fullmatch(cleaned):
        return ApiRequestError("MOVES_INPUT")

    stickers_per_face = STICKERS_PER_FACE[puzzle]
    face_order = FACE_ORDERS[puzzle]
    expected_length = stickers_per_face * len(face_order)
    if len(cleaned) != expected_length:
        return ApiRequestError(
            "WRONG_LENGTH",
            details={"expected": expected_length, "actual": len(cleaned), "order": " ".join(face_order)},
        )

    invalid_chars = sorted(set(cleaned) - set(face_order))
    if invalid_chars:
        return ApiRequestError("BAD_INPUT")

    counts = {face: cleaned.count(face) for face in face_order}
    if any(count != stickers_per_face for count in counts.values()):
        return ApiRequestError(
            "COLOUR_COUNTS",
            details={"counts": counts, "expected_per_colour": stickers_per_face},
        )

    corner_error = validate_corner_state(cleaned, puzzle)
    if corner_error:
        return ApiRequestError(corner_error["error"], details=corner_error["details"])

    if puzzle == "3x3":
        is_valid, validation_error = validate_cube_string(cleaned)
        if not is_valid:
            return ApiRequestError("IMPOSSIBLE_CUBE", details={"reason": validation_error})
    elif validation_error:
        return ApiRequestError("IMPOSSIBLE_CUBE", details={"reason": validation_error})
    return None


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/health", methods=["GET"])
@_api_endpoint
def api_health():
    return jsonify({"ok": True})


@app.route("/api/sample-face", methods=["POST"])
@_api_endpoint
def api_sample_face():
    if "photo" not in request.files:
        raise ApiRequestError("FACE_NOT_DETECTED")

    photo_bytes = request.files["photo"].read()
    if not photo_bytes:
        raise ApiRequestError("FACE_NOT_DETECTED")

    puzzle = request.form.get("puzzle", "3x3")
    _validate_puzzle(puzzle)
    try:
        result = sample_face_hsv(photo_bytes, puzzle=puzzle)
    except ValueError as error:
        current_app.logger.info("Face image could not be read: %s", error)
        raise ApiRequestError("FACE_NOT_DETECTED") from error
    return jsonify({"ok": True, **result})


@app.route("/api/classify", methods=["POST"])
@_api_endpoint
def api_classify():
    payload = _json_payload()
    faces_hsv = payload.get("faces_hsv")
    puzzle = payload.get("puzzle", "3x3")
    _validate_puzzle(puzzle)
    if not isinstance(faces_hsv, dict):
        raise ApiRequestError("FACE_NOT_DETECTED")

    try:
        classified = classify_cube_hsv(faces_hsv, puzzle=puzzle)
    except (ValueError, KeyError, TypeError) as error:
        current_app.logger.info("Face classification failed: %s", error)
        raise ApiRequestError("FACE_NOT_DETECTED") from error

    _apply_scan_corrections(classified, payload.get("corrections", {}), puzzle)
    cube_error = _cube_error(classified["cube_string"], puzzle)
    if cube_error:
        raise cube_error
    return jsonify({"ok": True, **classified, "is_valid": True, "validation_error": ""})


@app.route("/api/solve", methods=["POST"])
@_api_endpoint
def api_solve():
    payload = _json_payload()
    puzzle = payload.get("puzzle", "3x3")
    _validate_puzzle(puzzle)
    cube_string = payload.get("cube")

    if cube_string is None and isinstance(payload.get("faces"), dict):
        faces = payload["faces"]
        try:
            cube_string = ui_faces_to_solver_state(faces, puzzle)
        except (TypeError, ValueError):
            raise ApiRequestError("BAD_INPUT") from None

    if cube_string is None:
        raise ApiRequestError("BAD_INPUT")
    if isinstance(payload.get("faces"), dict):
        current_app.logger.info(
            "UI sticker state puzzle=%s face_order=%s orientation=%s faces=%s solver_state=%s",
            puzzle,
            " ".join(FACE_ORDERS[puzzle]),
            "row-major from each face's top-left when viewed head-on; top row is the TOP edge",
            payload["faces"],
            cube_string,
        )
    cube_error = _cube_error(cube_string, puzzle)
    if cube_error:
        raise cube_error

    try:
        solution = solve_puzzle(cube_string, puzzle=puzzle)
    except TimeoutError:
        raise
    except ValueError as error:
        current_app.logger.info("Solver rejected the cube state: %s", error)
        if "verification failed" in str(error).lower():
            raise ApiRequestError("VERIFICATION_FAILED", status=500) from error
        if "timeout" in str(error).lower():
            raise ApiRequestError("TIMEOUT", status=504) from error
        raise ApiRequestError("IMPOSSIBLE_CUBE", details={"reason": str(error)}) from error
    return jsonify({"ok": True, **solution})


@app.route("/api/apply-moves", methods=["POST"])
@_api_endpoint
def api_apply_moves():
    payload = _json_payload()
    puzzle = payload.get("puzzle", "3x3")
    _validate_puzzle(puzzle)
    moves_value = payload.get("moves")
    if isinstance(moves_value, str):
        moves = moves_value.split()
    elif isinstance(moves_value, list) and all(isinstance(move, str) for move in moves_value):
        moves = moves_value
    else:
        raise ApiRequestError("BAD_INPUT")

    if not moves or any(move not in PUZZLE_MOVES[puzzle] for move in moves):
        raise ApiRequestError("BAD_MOVES")

    cube_string = apply_moves(puzzle, SOLVED_STATES[puzzle], moves)
    return jsonify({
        "ok": True,
        "cube": cube_string,
        "faces": solver_state_to_ui_faces(cube_string, puzzle),
        "moves": moves,
    })


@app.errorhandler(400)
def handle_bad_request(error):
    return _error_response("BAD_INPUT", 400)


@app.errorhandler(404)
def handle_not_found(error):
    return _error_response("NOT_FOUND", 404)


@app.errorhandler(405)
def handle_method_not_allowed(error):
    return _error_response("METHOD_NOT_ALLOWED", 405)


@app.errorhandler(500)
def handle_internal_server_error(error):
    current_app.logger.error("Unhandled server error: %s", error)
    return _error_response("SERVER_ERROR", 500)


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return _error_response("SERVER_ERROR", error.code or 500)
    current_app.logger.exception("Unhandled application error")
    return _error_response("SERVER_ERROR", 500)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False, threaded=True)
