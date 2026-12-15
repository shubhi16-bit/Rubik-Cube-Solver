"""Conversions between face-grid input and the solver's sticker-string order."""

from collections.abc import Mapping, Sequence


FACE_ORDERS = {
    "2x2": ("U", "R", "F", "D", "L", "B"),
    "3x3": ("U", "R", "F", "D", "L", "B"),
    "pyraminx": ("F", "L", "R", "D"),
}
STICKERS_PER_FACE = {"2x2": 4, "3x3": 9, "pyraminx": 9}


def ui_faces_to_solver_state(faces: Mapping[str, Sequence[str]], puzzle: str) -> str:
    """Flatten row-major face grids into the solver's canonical face order."""
    if puzzle not in FACE_ORDERS or not isinstance(faces, Mapping):
        raise ValueError("Unsupported puzzle or invalid face grids.")

    stickers_per_face = STICKERS_PER_FACE[puzzle]
    ordered_stickers = []
    for face in FACE_ORDERS[puzzle]:
        stickers = faces.get(face)
        if (
            not isinstance(stickers, (list, tuple))
            or len(stickers) != stickers_per_face
            or any(not isinstance(sticker, str) or len(sticker) != 1 for sticker in stickers)
        ):
            raise ValueError(f"Invalid sticker grid for face {face}.")
        ordered_stickers.extend(stickers)
    return "".join(ordered_stickers)


def solver_state_to_ui_faces(solver_state: str, puzzle: str) -> dict[str, list[str]]:
    """Split a canonical solver string into row-major face grids."""
    if puzzle not in FACE_ORDERS or not isinstance(solver_state, str):
        raise ValueError("Unsupported puzzle or invalid solver state.")

    order = FACE_ORDERS[puzzle]
    stickers_per_face = STICKERS_PER_FACE[puzzle]
    expected_length = len(order) * stickers_per_face
    if len(solver_state) != expected_length:
        raise ValueError(f"Expected {expected_length} stickers, got {len(solver_state)}.")

    ui_faces = {}
    for face_index, face in enumerate(order):
        ui_faces[face] = list(
            solver_state[
                face_index * stickers_per_face : (face_index + 1) * stickers_per_face
            ]
        )
    return ui_faces
