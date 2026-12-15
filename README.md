# Cube Solver — 3D Rubik's Cube Camera Scanner & Solver

A portfolio-quality web application that scans a physical 3×3 Rubik's Cube with your webcam, classifies stickers adaptively in HSV colour space, lets you review and fix any sticker on an unfolded cube net, and guides you through a ~20-move solution on an interactive 3D cube.

Designed around a painterly **Starry Night Cube** dark theme with tactile controls, cube-layer screen transitions, and zero browser `alert()` popups.

---

## Features

- **6-Face Guided Camera Scanner** — Live webcam preview with a 3×3 overlay, face-by-face orientation guidance, progress checkmarks, mini-swatch preview, and one-tap **Rescan**.
- **Accurate HSV Colour Detection** — Crops the exact pixel rectangle covered by the 3×3 overlay (accounting for `object-fit: cover`), mirrors **only** the front camera, samples the inner 40% core of each sticker in HSV with circular-safe red hue math, and classifies all 54 stickers using the 6 centre stickers as lighting-adaptive references.
- **Manual Colour Entry Fallback** — Colour each face with the palette, using face tabs, previous/next arrows, keyboard arrows, or phone swipes; TOP guidance keeps orientation clear.
- **Interactive Unfolded Cube Review** — Colour one face at a time; centre stickers stay locked, and specific corner/count checks highlight likely mistakes before solving.
- **Animated 3D Solution Player (`cubing.js`)** — Draggable 3D cube synchronized with a scrollable written move list, featuring **Play, Pause, Next, Previous, Restart**, **Speed (`0.5×` – `2×`)**, and **Solve another**.
- **Accessible & Responsive** — Keyboard-friendly focus states, `aria-live` status updates, mobile-friendly layout, and full `prefers-reduced-motion` support.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.12, Flask |
| Computer Vision | OpenCV (`opencv-python`), NumPy |
| Cube Solver | `RubikTwoPhase` (pure-Python Kociemba two-phase algorithm) |
| Frontend | HTML5, CSS3 (`static/style.css`), Vanilla JavaScript (`static/script.js`) |
| 3D Visualization | [`cubing.js`](https://js.cubing.net/cubing/) (`<twisty-player>`) |

---

## Folder Structure

```text
rubik-cube-solver/
├── app.py                 # Flask server & JSON API endpoints
├── color_detector.py      # OpenCV HSV sticker sampling & centre-reference classification
├── solver.py              # Cube validation & RubikTwoPhase solver wrapper
├── build_tables.py        # One-time script to generate solver lookup tables
├── requirements.txt       # Python dependencies
├── .gitignore             # Excludes solver_tables/, caches, virtualenvs, and secrets
├── README.md              # Project documentation
├── templates/
│   └── index.html         # Single-page UI (Landing, Scan, Review, Solve)
├── static/
│   ├── style.css          # Starry Night Cube design system & responsive layout
│   ├── messages.js        # Friendly error and status message catalog
│   └── script.js          # Camera cropping, review net editor & 3D playback sync
└── solver_tables/         # Generated locally on first run (ignored by Git)
```

---

## How to Run Locally

### 1. Clone the repository & create a virtual environment

```bash
git clone <your-repo-url>
cd rubik-cube-solver
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Generate the solver lookup tables (one-time setup)

```bash
python build_tables.py
```

> **First-run wait:** `RubikTwoPhase` is a pure-Python implementation of Kociemba's two-phase algorithm (chosen so Windows users don't need Microsoft C++ Build Tools). On the very first run, `build_tables.py` generates pruning tables inside `solver_tables/`. Depending on your CPU, this one-time step can take **~15–40 minutes**—keep your laptop awake while it finishes. After that, the tables are cached on disk and every solve runs in ~1–2 seconds.

### 4. Start the Flask server

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.
Keep the Flask app running and visit this address; do not open `templates/index.html` directly.

---

## Deployment Notes (For Later)

Because `solver_tables/` is excluded from Git (it is large and machine-generated) and takes a long time to build on a cold start, keep these options in mind when deploying to a cloud host:

1. **Docker image build (Recommended for `RubikTwoPhase`):** Run `RUN python build_tables.py` during your Docker build (or attach a persistent disk/volume mounted at `/app/solver_tables`) so containers boot instantly instead of timing out on startup.
2. **Switch to C-compiled `kociemba` on Linux hosts:** Cloud Linux containers usually include `gcc`, where `pip install kociemba` compiles quickly and ships pre-packaged pruning tables with near-instant cold starts.

---

## Screenshots

> Replace these placeholders with your own screenshots from `http://127.0.0.1:5000`.

| Landing Screen | Guided 6-Face Camera Scan |
| --- | --- |
| ![Landing screen](docs/screenshots/landing.png) | ![Scan screen](docs/screenshots/scan.png) |

| Unfolded Cube Review | 3D Animated Solution Player |
| --- | --- |
| ![Review screen](docs/screenshots/review.png) | ![Solve screen](docs/screenshots/solve.png) |
