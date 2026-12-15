/**
 * Generates `pyraminx_tables.json` directly from cubing.js's Pyraminx KPuzzle
 * so our Python state engine matches cubing.js 100% with zero hand-typed cycles.
 *
 * Usage: node scripts/generate_pyraminx_tables.mjs
 */

import fs from "node:fs";
import { puzzles } from "cubing/puzzles";

// One small mapping from cubing.js KPuzzle pieces to our 36 sticker indices:
// F: 0..8, L: 9..17, R: 18..26, D: 27..35
const EDGE_STICKERS = [
  [1, 12],   // Edge 0: FL (F[1], L[3])
  [3, 19],   // Edge 1: FR (F[3], R[1])
  [6, 28],   // Edge 2: FD (F[6], D[1])
  [10, 21],  // Edge 3: LR (L[1], R[3])
  [16, 33],  // Edge 4: LD (L[7], D[6])
  [25, 30],  // Edge 5: RD (R[7], D[3])
];

const CENTER_STICKERS = [
  [2, 11, 20],  // Corner 0 (U): F[2], L[2], R[2]
  [5, 32, 15],  // Corner 1 (L): F[5], D[5], L[6]
  [7, 23, 34],  // Corner 2 (R): F[7], R[5], D[7]
  [14, 29, 24], // Corner 3 (B): L[5], D[2], R[6]
];

const TIP_STICKERS = [
  [0, 9, 18],   // CORNERS2[0] (u): F[0], L[0], R[0]
  [13, 27, 26], // CORNERS2[1] (b): L[4], D[0], R[8]
  [8, 22, 35],  // CORNERS2[2] (r): F[8], R[4], D[8]
  [4, 31, 17],  // CORNERS2[3] (l): F[4], D[4], L[8]
];

const MOVES = [
  "U", "U'", "L", "L'", "R", "R'", "B", "B'",
  "u", "u'", "l", "l'", "r", "r'", "b", "b'",
];

const kp = await puzzles["pyraminx"].kpuzzle();
const tables = {};

for (const mv of MOVES) {
  const pat = kp.defaultPattern().applyAlg(mv).patternData;
  const perm = Array(36).fill(-1);

  // Map EDGES (mod 2)
  for (let i = 0; i < 6; i++) {
    const srcPiece = pat.EDGES.pieces[i];
    const ori = pat.EDGES.orientation[i];
    for (let s = 0; s < 2; s++) {
      perm[EDGE_STICKERS[i][s]] = EDGE_STICKERS[srcPiece][(s + ori) % 2];
    }
  }

  // Map CORNERS (axial centres, mod 3)
  for (let i = 0; i < 4; i++) {
    const srcPiece = pat.CORNERS.pieces[i];
    const ori = pat.CORNERS.orientation[i];
    for (let s = 0; s < 3; s++) {
      perm[CENTER_STICKERS[i][s]] = CENTER_STICKERS[srcPiece][(s + ori) % 3];
    }
  }

  // Map CORNERS2 (tips, mod 3)
  for (let i = 0; i < 4; i++) {
    const srcPiece = pat.CORNERS2.pieces[i];
    const ori = pat.CORNERS2.orientation[i];
    for (let s = 0; s < 3; s++) {
      perm[TIP_STICKERS[i][s]] = TIP_STICKERS[srcPiece][(s + ori) % 3];
    }
  }

  tables[mv] = perm;
}

fs.writeFileSync("pyraminx_tables.json", JSON.stringify(tables, null, 2));
console.log("Generated pyraminx_tables.json for", Object.keys(tables).length, "moves.");
