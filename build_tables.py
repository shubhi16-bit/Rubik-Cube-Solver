"""
One-time helper script to generate RubikTwoPhase's lookup tables inside `solver_tables/`.

Run this once locally after installing requirements:
    python build_tables.py

The tables (~30 MB total) are saved to `solver_tables/` and reused on every
future startup, so solving a cube takes under a second afterwards.
"""

import time

from solver import TABLES_DIR, _get_solver, tables_ready


def main():
    if tables_ready():
        print(f"Lookup tables are already ready in: {TABLES_DIR}")
        return

    print(f"Generating RubikTwoPhase lookup tables in: {TABLES_DIR}")
    print("This is a one-time setup and may take a few minutes. Keep your computer awake...")
    start = time.monotonic()

    # Importing twophase.solver via _get_solver() builds any missing tables
    _get_solver()

    elapsed = time.monotonic() - start
    print(f"Done! Lookup tables generated in {elapsed:.1f} seconds.")


if __name__ == "__main__":
    main()
