import fs from "node:fs";
import { puzzles } from "cubing/puzzles";

const cases = JSON.parse(fs.readFileSync("tests/kpuzzle_cases.json", "utf8"));

async function checkPuzzle(name, puzzleLoader, ignorePuzzleOrientation) {
  const kpuzzle = await puzzleLoader.kpuzzle();
  const list = cases[name];
  let passed = 0;
  const failures = [];

  for (let i = 0; i < list.length; i++) {
    const { scramble, solution } = list[i];
    const pattern = kpuzzle
      .defaultPattern()
      .applyAlg(scramble)
      .applyAlg(solution);

    const ok = ignorePuzzleOrientation
      ? pattern.experimentalIsSolved({
          ignorePuzzleOrientation: true,
          ignoreCenterOrientation: true,
        })
      : pattern.isIdentical(kpuzzle.defaultPattern());

    if (ok) {
      passed++;
    } else {
      failures.push({ index: i, scramble, solution });
    }
  }

  console.log(`${name}: ${passed}/${list.length} cases passed in cubing.js KPuzzle`);
  if (failures.length > 0) {
    console.log(`First 5 failures for ${name}:`, failures.slice(0, 5));
  }
}

await checkPuzzle("2x2", puzzles["2x2x2"], true);
await checkPuzzle("pyraminx", puzzles["pyraminx"], false);
