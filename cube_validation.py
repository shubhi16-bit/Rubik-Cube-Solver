"""Focused legality checks for standard-color 2x2 and 3x3 corner states."""

from face_state import FACE_ORDERS, STICKERS_PER_FACE


_CORNER_POSITIONS = {
    "3x3": (
        ("URF", (("U", 8), ("R", 0), ("F", 2))),
        ("UFL", (("U", 6), ("F", 0), ("L", 2))),
        ("ULB", (("U", 0), ("L", 0), ("B", 2))),
        ("UBR", (("U", 2), ("B", 0), ("R", 2))),
        ("DFR", (("D", 2), ("F", 8), ("R", 6))),
        ("DLF", (("D", 0), ("L", 8), ("F", 6))),
        ("DBL", (("D", 6), ("B", 8), ("L", 6))),
        ("DRB", (("D", 8), ("R", 8), ("B", 6))),
    ),
    "2x2": (
        ("URF", (("U", 3), ("R", 0), ("F", 1))),
        ("UFL", (("U", 2), ("F", 0), ("L", 1))),
        ("ULB", (("U", 0), ("L", 0), ("B", 1))),
        ("UBR", (("U", 1), ("B", 0), ("R", 1))),
        ("DFR", (("D", 1), ("F", 3), ("R", 2))),
        ("DLF", (("D", 0), ("L", 3), ("F", 2))),
        ("DBL", (("D", 2), ("B", 3), ("L", 2))),
        ("DRB", (("D", 3), ("R", 3), ("B", 2))),
    ),
}
_OPPOSITES = {"U": "D", "D": "U", "R": "L", "L": "R", "F": "B", "B": "F"}


def validate_corner_state(solver_state: str, puzzle: str) -> dict | None:
    """Return a structured corner error, or None when all corner checks pass."""
    if puzzle not in _CORNER_POSITIONS:
        return None

    face_order = FACE_ORDERS[puzzle]
    stickers_per_face = STICKERS_PER_FACE[puzzle]

    def read_sticker(face: str, index: int) -> str:
        face_index = face_order.index(face)
        return solver_state[face_index * stickers_per_face + index]

    corners = []
    for name, positions in _CORNER_POSITIONS[puzzle]:
        colours = tuple(read_sticker(face, index) for face, index in positions)
        details = {
            "corner": name,
            "colours": list(colours),
            "stickers": [{"face": face, "index": index} for face, index in positions],
        }
        if (
            len(set(colours)) != 3
            or any(_OPPOSITES.get(colour) in colours for colour in colours)
        ):
            return {"error": "INVALID_CORNER", "details": details}
        corners.append((name, positions, colours, details))

    seen_corners = {}
    for name, positions, colours, details in corners:
        identity = tuple(sorted(colours))
        if identity in seen_corners:
            previous = seen_corners[identity]
            details["duplicate_of"] = previous["corner"]
            details["stickers"] = previous["stickers"] + details["stickers"]
            return {"error": "DUPLICATE_CORNER", "details": details}
        seen_corners[identity] = details

    twist_total = sum(
        next(index for index, colour in enumerate(colours) if colour in ("U", "D"))
        for _, _, colours, _ in corners
    )
    if twist_total % 3:
        twisted = next(
            details
            for _, _, colours, details in corners
            if next(index for index, colour in enumerate(colours) if colour in ("U", "D"))
        )
        return {"error": "TWISTED_CORNER", "details": twisted}

    return None
