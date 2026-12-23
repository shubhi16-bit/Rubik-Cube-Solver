"""
HSV colour sampling and classification for 2x2, 3x3, 4x4, and Pyraminx.

- `sample_face_hsv(image_bytes, puzzle)` samples the inner core of each sticker
  in the cropped grid (2x2 = 4, 3x3 = 9, 4x4 = 16, Pyraminx = 9 triangles).
- `classify_puzzle_hsv(faces_hsv, puzzle)` classifies all stickers into face
  letters:
  * For 3x3: uses the 6 fixed centre stickers as lighting-adaptive references.
  * For 2x2, 4x4, and Pyraminx: uses HSV hue/saturation/value distance against
    standard cube colour prototypes (since 2x2/4x4 have no fixed single centre).
"""

import math
import cv2
import numpy as np

from face_state import FACE_ORDERS

FACE_ORDER_CUBE = list(FACE_ORDERS["3x3"])
FACE_ORDER_PYRAMINX = list(FACE_ORDERS["pyraminx"])  # Front (Green), Left (Red), Right (Blue), Down (Yellow)

# Standard HSV prototypes (OpenCV H: 0..179, S: 0..255, V: 0..255)
STANDARD_HSV_PROTOS = {
    "U": [0.0, 15.0, 235.0],     # White
    "R": [2.0, 210.0, 200.0],    # Red
    "F": [60.0, 190.0, 165.0],   # Green
    "D": [28.0, 215.0, 230.0],   # Yellow
    "L": [12.0, 220.0, 235.0],   # Orange
    "B": [108.0, 205.0, 190.0],  # Blue
}

PYRAMINX_HSV_PROTOS = {
    "F": [60.0, 190.0, 165.0],   # Green
    "L": [2.0, 210.0, 200.0],    # Red
    "R": [108.0, 205.0, 190.0],  # Blue
    "D": [28.0, 215.0, 230.0],   # Yellow
}


def _circular_median_hue(hues: np.ndarray) -> float:
    """Circular mean for OpenCV Hue (0..179) so Red (0/179) doesn't average to Cyan."""
    angles = hues.astype(np.float64) * (2.0 * math.pi / 180.0)
    mean_sin = float(np.mean(np.sin(angles)))
    mean_cos = float(np.mean(np.cos(angles)))
    angle = math.atan2(mean_sin, mean_cos)
    if angle < 0:
        angle += 2.0 * math.pi
    return round(angle * (180.0 / (2.0 * math.pi)), 2)


def _sample_patch(hsv_image: np.ndarray, bgr_image: np.ndarray, y1: int, y2: int, x1: int, x2: int):
    hsv_patch = hsv_image[y1:y2, x1:x2]
    bgr_patch = bgr_image[y1:y2, x1:x2]

    h_val = _circular_median_hue(hsv_patch[:, :, 0])
    s_val = round(float(np.median(hsv_patch[:, :, 1])), 2)
    v_val = round(float(np.median(hsv_patch[:, :, 2])), 2)

    b_med = int(np.median(bgr_patch[:, :, 0]))
    g_med = int(np.median(bgr_patch[:, :, 1]))
    r_med = int(np.median(bgr_patch[:, :, 2]))
    return [h_val, s_val, v_val], f"#{r_med:02X}{g_med:02X}{b_med:02X}"


def sample_face_hsv(image_bytes: bytes, puzzle: str = "3x3") -> dict:
    """
    Decodes an uploaded face image and samples HSV + hex previews for the
    given puzzle ('2x2', '3x3', '4x4', or 'pyraminx').
    """
    buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    bgr_image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)

    if bgr_image is None:
        raise ValueError("Could not decode the uploaded image. Please try again.")

    height, width = bgr_image.shape[:2]
    if height < 30 or width < 30:
        raise ValueError("Captured image is too small to read stickers.")

    # Brighten dark room photos before reading HSV so colours stay distinct
    hsv_check = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2HSV)
    if float(np.median(hsv_check[:, :, 2])) < 110.0:
        bgr_image = cv2.convertScaleAbs(bgr_image, alpha=1.35, beta=22)

    blurred_bgr = cv2.GaussianBlur(bgr_image, (5, 5), 0)
    hsv_image = cv2.cvtColor(blurred_bgr, cv2.COLOR_BGR2HSV)

    hsv_samples = []
    preview_hex = []

    if puzzle == "pyraminx":
        # 3 rows of triangles: row 0 has 1, row 1 has 3, row 2 has 5 (total 9)
        row_counts = [1, 3, 5]
        cell_h = height / 3.0
        for row, count in enumerate(row_counts):
            y1 = int((row + 0.30) * cell_h)
            y2 = max(y1 + 1, int((row + 0.70) * cell_h))
            # Row width narrows toward the top of the triangle
            row_frac = (row + 1) / 3.0
            row_w = width * row_frac
            start_x = (width - row_w) / 2.0
            sub_w = row_w / count
            for col in range(count):
                x1 = int(start_x + (col + 0.30) * sub_w)
                x2 = max(x1 + 1, int(start_x + (col + 0.70) * sub_w))
                hsv, hx = _sample_patch(hsv_image, blurred_bgr, y1, y2, x1, x2)
                hsv_samples.append(hsv)
                preview_hex.append(hx)
    else:
        grid_n = {"2x2": 2, "3x3": 3, "4x4": 4}.get(puzzle, 3)
        cell_h = height / float(grid_n)
        cell_w = width / float(grid_n)
        for row in range(grid_n):
            for col in range(grid_n):
                # Sample only the middle 25% of each square so black gaps are never read
                y1 = int((row + 0.375) * cell_h)
                y2 = max(y1 + 1, int((row + 0.625) * cell_h))
                x1 = int((col + 0.375) * cell_w)
                x2 = max(x1 + 1, int((col + 0.625) * cell_w))
                hsv, hx = _sample_patch(hsv_image, blurred_bgr, y1, y2, x1, x2)
                hsv_samples.append(hsv)
                preview_hex.append(hx)

    return {
        "hsv": hsv_samples,
        "preview_hex": preview_hex,
        "width": width,
        "height": height,
    }


def _hsv_to_lab(hsv: list[float]) -> tuple[float, float, float]:
    """Converts a single OpenCV [H, S, V] sample to perceptual CIE Lab (L, a, b)."""
    pixel = np.uint8([[[int(round(hsv[0])) % 180, int(round(hsv[1])), int(round(hsv[2]))]]])
    bgr = cv2.cvtColor(pixel, cv2.COLOR_HSV2BGR)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)[0, 0]
    return float(lab[0]), float(lab[1]), float(lab[2])


def _hsv_distance(sample: list[float], reference: list[float], ref_is_white: bool) -> float:
    """
    Perceptual CIE Lab distance between a sticker and a centre reference.
    - `a` (Green-Red) and `b` (Blue-Yellow) separate all 6 cube colours cleanly,
      including Red vs Orange vs Yellow, without Hue wrap-around.
    - `L` (lightness) is down-weighted so shadows don't confuse colours.
    - For White, low Saturation (`S`) + high `L` dominates.
    """
    l1, a1, b1 = _hsv_to_lab(sample)
    l2, a2, b2 = _hsv_to_lab(reference)

    da = a1 - a2
    db = b1 - b2
    dl = l1 - l2

    if ref_is_white:
        ds = (sample[1] - reference[1]) * 0.6
        return math.sqrt(ds * ds + (da * 0.8) ** 2 + (db * 0.8) ** 2 + (dl * 0.35) ** 2)

    # Coloured stickers: a & b chromaticity dominate; lightness L is down-weighted
    return math.sqrt((da * 1.4) ** 2 + (db * 1.4) ** 2 + (dl * 0.22) ** 2)


def classify_cube_hsv(faces_hsv: dict[str, list[list[float]]], puzzle: str = "3x3") -> dict:
    """
    Classifies all scanned stickers for '2x2', '3x3', '4x4', or 'pyraminx'.
    """
    if puzzle == "pyraminx":
        face_order = FACE_ORDER_PYRAMINX
        expected_len = 9
        protos = PYRAMINX_HSV_PROTOS
    else:
        face_order = FACE_ORDER_CUBE
        expected_len = {"2x2": 4, "3x3": 9, "4x4": 16}[puzzle]
        protos = STANDARD_HSV_PROTOS

    missing = [f for f in face_order if f not in faces_hsv]
    if missing:
        raise ValueError(f"Missing scanned faces: {', '.join(missing)}")

    for face in face_order:
        if len(faces_hsv[face]) != expected_len:
            raise ValueError(f"Face '{face}' must have {expected_len} stickers.")

    # For 3x3, use the 6 fixed centre stickers as adaptive references
    if puzzle == "3x3":
        references = {face: faces_hsv[face][4] for face in face_order}
        white_face = min(face_order, key=lambda f: references[f][1])
    else:
        references = protos
        white_face = "U" if "U" in protos else None

    classified_faces: dict[str, list[str]] = {}
    counts = {f: 0 for f in face_order}

    for face in face_order:
        face_result = []
        for idx, hsv in enumerate(faces_hsv[face]):
            if puzzle == "3x3" and idx == 4:
                best_face = face
            else:
                best_face = min(
                    face_order,
                    key=lambda ref_face: _hsv_distance(
                        hsv,
                        references[ref_face],
                        ref_is_white=(ref_face == white_face),
                    ),
                )
            face_result.append(best_face)
            counts[best_face] += 1
        classified_faces[face] = face_result

    cube_string = "".join("".join(classified_faces[f]) for f in face_order)
    return {
        "faces": classified_faces,
        "cube_string": cube_string,
        "counts": counts,
    }
