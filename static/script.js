/**
 * Multi-Puzzle Cube Solver Controller (2x2, 3x3, 4x4, Pyraminx)
 * Matches the user's sketch:
 *  - Landing: Title, context, Select your cube (2x2, 3x3, 4x4, Pyraminx),
 *    and two separate page buttons ("Scan your cube", "Manual add cube").
 *  - Scan & Manual: Face 1..N tabs at the top with each saved face's
 *    mini-preview rendered right underneath its tab.
 *  - Tutorial (Solve): Animated 3D cubing.js player + written steps.
 */

if (window.location.protocol === "file:") {
  window.location.replace("http://127.0.0.1:5000/");
}

const PUZZLES = {
  "2x2": {
    twistyPuzzle: "2x2x2",
    gridSize: 2,
    sampleAlg: "R U R' U'",
    faces: [
      { code: "U", label: "Face 1", name: "White", colour: "#EDE7D4" },
      { code: "F", label: "Face 2", name: "Green", colour: "#4F945F" },
      { code: "R", label: "Face 3", name: "Red", colour: "#C6462E" },
      { code: "B", label: "Face 4", name: "Blue", colour: "#347AC0" },
      { code: "L", label: "Face 5", name: "Orange", colour: "#D9772B" },
      { code: "D", label: "Face 6", name: "Yellow", colour: "#E5B63F" },
    ],
    solveOrder: ["U", "R", "F", "D", "L", "B"],
  },
  "3x3": {
    twistyPuzzle: "3x3x3",
    gridSize: 3,
    sampleAlg: "R U R' U' F2 D' L B2",
    faces: [
      { code: "U", label: "Face 1", name: "White", colour: "#EDE7D4" },
      { code: "F", label: "Face 2", name: "Green", colour: "#4F945F" },
      { code: "R", label: "Face 3", name: "Red", colour: "#C6462E" },
      { code: "B", label: "Face 4", name: "Blue", colour: "#347AC0" },
      { code: "L", label: "Face 5", name: "Orange", colour: "#D9772B" },
      { code: "D", label: "Face 6", name: "Yellow", colour: "#E5B63F" },
    ],
    solveOrder: ["U", "R", "F", "D", "L", "B"],
  },
  pyraminx: {
    twistyPuzzle: "pyraminx",
    gridSize: 3,
    sampleAlg: "U L R' B",
    faces: [
      { code: "F", label: "Face 1", name: "Green", colour: "#4F945F" },
      { code: "L", label: "Face 2", name: "Red", colour: "#C6462E" },
      { code: "R", label: "Face 3", name: "Blue", colour: "#347AC0" },
      { code: "D", label: "Face 4", name: "Yellow", colour: "#E5B63F" },
    ],
    solveOrder: ["F", "L", "R", "D"],
  },
};

const PYRAMINX_FACE_ROWS = [[0], [1, 2, 3], [4, 5, 6, 7, 8]];
const PYRAMINX_TRIANGLE_POINTS = [
  "150,0 100,86.6 200,86.6",
  "100,86.6 50,173.2 150,173.2",
  "100,86.6 200,86.6 150,173.2",
  "200,86.6 150,173.2 250,173.2",
  "50,173.2 0,260 100,260",
  "50,173.2 150,173.2 100,260",
  "150,173.2 100,260 200,260",
  "150,173.2 250,173.2 200,260",
  "250,173.2 200,260 300,260",
];

const state = {
  puzzle: "3x3",
  lastEntryPage: "manual",
  lastSolveScreen: "manual",
  scanFaceIndex: 0,
  manualFaceIndex: 0,
  facingMode: "user",
  cameraStream: null,
  cameraReady: false,
  isBusy: false,
  isTransitioning: false,
  scannedHsv: {},
  previewHex: {},
  scanCorrections: {},
  cubeFaces: {},
  invalidStickers: [],
  activeBrush: "U",
  solution: null,
  playback: { stepIndex: 0, isPlaying: false, speed: 1, timerId: null },
};

function resetPuzzleData() {
  const cfg = PUZZLES[state.puzzle];
  const count = state.puzzle === "pyraminx" ? 9 : cfg.gridSize * cfg.gridSize;
  state.cubeFaces = {};
  cfg.faces.forEach((f) => {
    state.cubeFaces[f.code] = Array(count).fill(f.code);
  });
  state.scannedHsv = {};
  state.previewHex = {};
  state.scanCorrections = {};
  state.invalidStickers = [];
  state.scanFaceIndex = 0;
  state.manualFaceIndex = 0;
  state.activeBrush = cfg.faces[0].code;
}

resetPuzzleData();

/* ---------- DOM ---------- */
const landingScreen = document.getElementById("screen-landing");
const scanScreen = document.getElementById("screen-scan");
const manualScreen = document.getElementById("screen-manual");
const solveScreen = document.getElementById("screen-solve");

const heroTwisty = document.getElementById("hero-twisty");
const puzzleBtns = document.querySelectorAll(".puzzle-btn");
const startScanBtn = document.getElementById("btn-start-scan");
const startManualBtn = document.getElementById("btn-start-manual");

// Scan DOM
const backLandingBtn = document.getElementById("btn-back-landing");
const scanFaceProgress = document.getElementById("scan-face-progress");
const scanCounter = document.getElementById("scan-counter");
const cameraVideo = document.getElementById("camera-video");
const cameraLoading = document.getElementById("camera-loading");
const cameraRecoveryActions = document.getElementById("camera-recovery-actions");
const cameraModeNote = document.getElementById("camera-mode-note");
const faceKickerText = document.getElementById("face-kicker-text");
const scanHeadline = document.getElementById("scan-headline");
const scanInstruction = document.getElementById("scan-instruction");
const scanFaceReview = document.getElementById("scan-face-review");
const landingMessageSlot = document.getElementById("landing-message-slot");
const scanMessageSlot = document.getElementById("scan-message-slot");
const captureBtn = document.getElementById("btn-capture-face");
const autoCaptureBtn = document.getElementById("btn-auto-capture");
const rescanBtn = document.getElementById("btn-rescan-face");
const switchCameraBtn = document.getElementById("btn-switch-camera");
const retryCameraBtn = document.getElementById("btn-retry-camera");
const errorManualBtn = document.getElementById("btn-error-manual");
const scanPreviewBtn = document.getElementById("btn-preview-scan");
const scanSolveBtn = document.getElementById("btn-scan-solve");

// Manual DOM
const manualBackBtn = document.getElementById("btn-manual-back");
const manualFaceProgress = document.getElementById("manual-face-progress");
const manualCounter = document.getElementById("manual-counter");
const manualFaceTitle = document.getElementById("manual-face-title");
const manualFaceDisplay = document.getElementById("manual-face-display");
const manualFaceGrid = document.getElementById("manual-face-grid");
const manualGridNavigation = document.getElementById("manual-grid-navigation");
const manualFaceCaption = document.getElementById("manual-face-caption");
const previousManualFaceBtn = document.getElementById("btn-manual-previous");
const nextManualFaceBtn = document.getElementById("btn-manual-next");
const colourPaletteEl = document.getElementById("colour-palette");
const manualMessageSlot = document.getElementById("manual-message-slot");
const resetSolvedBtn = document.getElementById("btn-reset-solved");
const manualSolveBtn = document.getElementById("btn-manual-solve");

// Solve DOM
const backEditBtn = document.getElementById("btn-back-edit");
const solveCountBadge = document.getElementById("solve-count-badge");
const solveAnotherBtn = document.getElementById("btn-solve-another");
const solveAnotherFooterBtn = document.getElementById("btn-solve-another-footer");
const solutionTwisty = document.getElementById("solution-twisty");
const currentMoveBadge = document.getElementById("current-move-badge");
const currentMoveTitle = document.getElementById("current-move-title");
const currentMoveDesc = document.getElementById("current-move-desc");
const currentStepCounter = document.getElementById("current-step-counter");
const stepsListEl = document.getElementById("steps-list");
const solveMessageSlot = document.getElementById("solve-message-slot");
const restartStepBtn = document.getElementById("btn-step-restart");
const prevStepBtn = document.getElementById("btn-step-prev");
const playPauseBtn = document.getElementById("btn-play-pause");
const nextStepBtn = document.getElementById("btn-step-next");
const speedBtns = document.querySelectorAll(".speed-btn");

const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

class ApiError extends Error {
  constructor(code, details = {}, status = 0) {
    super(code);
    this.code = code;
    this.details = details;
    this.status = status;
  }
}

async function apiCall(url, body) {
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), 10000);
  const options = {
    method: body === undefined ? "GET" : "POST",
    signal: controller.signal,
  };

  if (body instanceof FormData) {
    options.body = body;
  } else if (body !== undefined) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(body);
  }

  let response;
  let data;
  try {
    response = await fetch(url, options);
    data = await response.json();
  } catch (error) {
    const code = error.name === "AbortError"
      ? "TIMEOUT"
      : response
        ? (response.status >= 500 ? "SERVER_ERROR" : "BAD_INPUT")
        : "SERVER_UNREACHABLE";
    console.error("[CubeSolver API]", { url, code }, error);
    throw new ApiError(code, {}, response ? response.status : 0);
  } finally {
    window.clearTimeout(timeoutId);
  }

  if (response.status >= 500) {
    const apiError = new ApiError(data.error || "SERVER_ERROR", data.details || {}, response.status);
    console.error("[CubeSolver API]", { url, status: response.status, code: apiError.code });
    throw apiError;
  }
  if (!response.ok || data.ok === false) {
    const apiError = new ApiError(data.error || "BAD_INPUT", data.details || {}, response.status);
    console.error("[CubeSolver API]", { url, status: response.status, code: apiError.code });
    throw apiError;
  }
  return data;
}

let messageElement = null;
let currentMessageCode = null;
let messageVersion = 0;
let messageHideTimer = null;

function showMessage(slot, code, details = {}) {
  if (!slot) return;
  const message = window.CubeMessages.resolve(code, details);
  messageVersion += 1;
  const thisVersion = messageVersion;
  window.clearTimeout(messageHideTimer);

  if (!messageElement) {
    messageElement = document.createElement("div");
    messageElement.className = "site-message";
    messageElement.setAttribute("role", "alert");
    messageElement.setAttribute("aria-live", "assertive");

    const icon = document.createElement("span");
    icon.className = "site-message-icon";
    icon.setAttribute("aria-hidden", "true");

    const content = document.createElement("div");
    content.className = "site-message-content";
    const title = document.createElement("p");
    title.className = "site-message-title";
    const text = document.createElement("p");
    text.className = "site-message-text";
    content.append(title, text);

    const close = document.createElement("button");
    close.className = "site-message-close";
    close.type = "button";
    close.textContent = "×";
    close.addEventListener("click", () => hideMessage());
    messageElement.append(icon, content, close);
  }

  messageElement.hidden = false;
  messageElement.className = `site-message is-${message.type}`;
  messageElement.dataset.code = code;
  messageElement.querySelector(".site-message-icon").textContent = message.icon;
  messageElement.querySelector(".site-message-title").textContent = message.title;
  messageElement.querySelector(".site-message-text").textContent = message.text;
  const closeButton = messageElement.querySelector(".site-message-close");
  closeButton.setAttribute("aria-label", message.closeLabel);
  closeButton.title = message.closeLabel;
  slot.appendChild(messageElement);
  currentMessageCode = code;

  window.requestAnimationFrame(() => {
    if (thisVersion === messageVersion) messageElement.classList.add("is-visible");
  });
}

function hideMessage(expectedCode) {
  if (!messageElement || (expectedCode && currentMessageCode !== expectedCode)) return;
  messageVersion += 1;
  const thisVersion = messageVersion;
  currentMessageCode = null;
  messageElement.classList.remove("is-visible");
  messageHideTimer = window.setTimeout(() => {
    if (thisVersion !== messageVersion) return;
    messageElement.hidden = true;
    messageElement.remove();
  }, 200);
}

function activeMessageSlot() {
  const activeScreen = document.querySelector(".screen.is-active");
  return activeScreen ? activeScreen.querySelector(".message-slot") : landingMessageSlot;
}

async function checkServerHealth() {
  try {
    await apiCall("/api/health");
    hideMessage("SERVER_UNREACHABLE");
  } catch (error) {
    showMessage(activeMessageSlot(), "SERVER_UNREACHABLE");
  }
}

/* ---------- Screen Transitions ---------- */
function turnToScreen(fromScreen, toScreen, direction) {
  if (state.isTransitioning || fromScreen === toScreen) return;
  if (prefersReducedMotion.matches) {
    fromScreen.classList.remove("is-active");
    toScreen.classList.add("is-active");
    return;
  }
  state.isTransitioning = true;
  const outClass = direction === "forward" ? "turn-out-left" : "turn-out-right";
  const inClass = direction === "forward" ? "turn-in-right" : "turn-in-left";
  fromScreen.classList.add(outClass);
  toScreen.classList.add(inClass);
  window.setTimeout(() => {
    fromScreen.classList.remove("is-active", outClass);
    toScreen.classList.remove(inClass);
    toScreen.classList.add("is-active");
    state.isTransitioning = false;
  }, 420);
}

/* ---------- Landing Puzzle Picker ---------- */
puzzleBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    state.puzzle = btn.dataset.puzzle;
    puzzleBtns.forEach((b) => {
      const active = b === btn;
      b.classList.toggle("is-active", active);
      b.setAttribute("aria-checked", active ? "true" : "false");
    });
    const cfg = PUZZLES[state.puzzle];
    if (heroTwisty) {
      heroTwisty.puzzle = cfg.twistyPuzzle;
      heroTwisty.alg = cfg.sampleAlg;
    }
    resetPuzzleData();
  });
});

/* ---------- Shared Face 1..N Progress Row ---------- */
function renderFaceProgressRow(container, activeIdx, onSelect, sourceMap, isHex) {
  const cfg = PUZZLES[state.puzzle];
  container.innerHTML = "";
  container.style.gridTemplateColumns = `repeat(${cfg.faces.length}, 1fr)`;

  cfg.faces.forEach((f, i) => {
    const tab = document.createElement("button");
    tab.type = "button";
    tab.className = "face-tab" + (i === activeIdx ? " is-current" : "");
    tab.dataset.targetFace = f.code;
    const saved = sourceMap[f.code];
    if (isHex && saved && saved.length) tab.classList.add("is-captured");

    const bar = document.createElement("span");
    bar.className = "face-tab-bar";
    bar.style.backgroundColor = f.colour;

    const label = document.createElement("span");
    label.textContent = `${f.label} · ${f.name}`;

    tab.appendChild(bar);
    tab.appendChild(label);

    tab.addEventListener("click", () => onSelect(i));
    container.appendChild(tab);
  });
}

/* ---------- Camera & Scan Screen ---------- */
function stopCamera() {
  if (state.cameraStream) {
    state.cameraStream.getTracks().forEach((t) => t.stop());
    state.cameraStream = null;
  }
  cameraVideo.srcObject = null;
  state.cameraReady = false;
}

async function startCamera() {
  stopCamera();
  hideMessage();
  cameraRecoveryActions.classList.add("is-hidden");
  cameraLoading.classList.remove("is-hidden");
  captureBtn.disabled = true;

  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    cameraLoading.classList.add("is-hidden");
    cameraRecoveryActions.classList.remove("is-hidden");
    showMessage(scanMessageSlot, "CAMERA_BLOCKED");
    return;
  }

  showMessage(scanMessageSlot, "CAMERA_LOADING");
  const isFront = state.facingMode === "user";
  cameraVideo.classList.toggle("is-mirrored", isFront);
  cameraModeNote.textContent = isFront ? "Front camera (mirrored)" : "Rear camera (not mirrored)";

  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: state.facingMode }, width: { ideal: 1280 }, height: { ideal: 720 } },
      audio: false,
    });
    state.cameraStream = stream;
    cameraVideo.srcObject = stream;
    await cameraVideo.play();
    state.cameraReady = true;
    cameraLoading.classList.add("is-hidden");
    cameraRecoveryActions.classList.add("is-hidden");
    hideMessage("CAMERA_LOADING");
    captureBtn.disabled = false;
  } catch (err) {
    cameraLoading.classList.add("is-hidden");
    cameraRecoveryActions.classList.remove("is-hidden");
    console.error("[CubeSolver camera]", err);
    showMessage(scanMessageSlot, "CAMERA_BLOCKED");
  }
}

function createPyraminxFaceLines(className) {
  const svgNamespace = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNamespace, "svg");
  svg.setAttribute("viewBox", "0 0 300 260");
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add(className);
  PYRAMINX_TRIANGLE_POINTS.forEach((points) => {
    const polygon = document.createElementNS(svgNamespace, "polygon");
    polygon.setAttribute("points", points);
    svg.appendChild(polygon);
  });
  return svg;
}

function updateScanUI() {
  const cfg = PUZZLES[state.puzzle];
  const face = cfg.faces[state.scanFaceIndex];
  const faceScanned = Boolean(state.scannedHsv[face.code]);
  scanScreen.dataset.face = face.code;
  scanCounter.textContent = `Face ${state.scanFaceIndex + 1} of ${cfg.faces.length}`;
  faceKickerText.textContent = `${face.label} · ${face.name}`;
  scanHeadline.textContent = `Scan ${face.label.toLowerCase()} (${face.name}).`;
  scanInstruction.textContent = faceScanned
    ? "Face preview captured. Continue scanning or review all faces when complete."
    : `Hold the side with the ${face.name.toUpperCase()} middle sticker facing the camera, line up the 9 squares, and press Space or Auto-capture.`;

  const debugBox = document.getElementById("hsv-debug-box");
  const debugList = document.getElementById("hsv-debug-list");
  if (debugBox && debugList) {
    const hsvArr = state.scannedHsv[face.code];
    const hexArr = state.previewHex[face.code];
    if (hsvArr && hexArr) {
      debugBox.classList.remove("is-hidden");
      debugList.innerHTML = hsvArr
        .map(
          (hsv, i) =>
            `<div class="hsv-debug-item"><strong>#${i + 1}</strong> H:${Math.round(hsv[0])} S:${Math.round(hsv[1])} V:${Math.round(hsv[2])} <span style="color:${hexArr[i]}">■</span></div>`
        )
        .join("");
    } else {
      debugBox.classList.add("is-hidden");
    }
  }

  renderFaceProgressRow(
    scanFaceProgress,
    state.scanFaceIndex,
    (idx) => {
      state.scanFaceIndex = idx;
      updateScanUI();
    },
    state.previewHex,
    true
  );

  captureBtn.classList.toggle("is-hidden", faceScanned);
  captureBtn.disabled = !state.cameraReady || faceScanned || state.isBusy;
  rescanBtn.disabled = !faceScanned || !state.cameraReady;
  const allDone = cfg.faces.every((item) => Boolean(state.scannedHsv[item.code]));
  scanSolveBtn.classList.toggle("is-hidden", !faceScanned);
  scanPreviewBtn.classList.toggle("is-hidden", !allDone);
  if (faceScanned) {
    const nextIdx = cfg.faces.findIndex((f) => !state.scannedHsv[f.code]);
    scanSolveBtn.textContent = allDone
      ? "Solve directly"
      : `Continue to ${cfg.faces[nextIdx].label}`;
  }
  scanSolveBtn.disabled = state.isBusy;
  scanPreviewBtn.disabled = state.isBusy;
  scanFaceReview.classList.toggle("is-hidden", !faceScanned);
  if (faceScanned) renderScanFaceReview(face);
}

function renderScanFaceReview(face) {
  scanFaceReview.innerHTML = "";

  const heading = document.createElement("strong");
  heading.className = "scan-face-review-title";
  heading.textContent = "Preview";
  scanFaceReview.appendChild(heading);

  scanFaceReview.appendChild(createScanStickerGrid(face));
}

function createScanStickerGrid(face) {
  const cfg = PUZZLES[state.puzzle];
  const grid = document.createElement("div");
  grid.className = "scan-face-review-grid";
  grid.setAttribute("role", "img");
  grid.setAttribute("aria-label", `${face.name} face color preview`);
  grid.style.setProperty("--scan-sticker-size", "44px");
  grid.style.setProperty("--scan-pyramid-width", "210px");
  if (state.puzzle === "pyraminx") grid.classList.add("is-pyraminx");

  const correctedHex = state.previewHex[face.code] || [];
  const addSticker = (index, parent, column = 0) => {
    const isFixedCenter = state.puzzle === "3x3" && index === 4;
    const sticker = document.createElement("span");
    sticker.className = "scan-review-sticker";
    if (state.puzzle === "pyraminx") {
      sticker.classList.add(
        "pyraminx-sticker",
        column % 2 === 0 ? "is-triangle-up" : "is-triangle-down"
      );
    }
    if (isFixedCenter) sticker.classList.add("is-fixed-center");
    sticker.style.backgroundColor = isFixedCenter
      ? face.colour
      : correctedHex[index] || "#202a38";
    sticker.setAttribute(
      "aria-label",
      isFixedCenter ? `${face.name} fixed centre sticker` : `Sticker ${index + 1}`
    );
    parent.appendChild(sticker);
  };

  if (state.puzzle === "pyraminx") {
    PYRAMINX_FACE_ROWS.forEach((indices) => {
      const row = document.createElement("div");
      row.className = `pyraminx-row pyraminx-row--${indices.length}`;
      indices.forEach((index, column) => addSticker(index, row, column));
      grid.appendChild(row);
    });
    grid.appendChild(createPyraminxFaceLines("scan-pyraminx-lines"));
  } else {
    grid.style.gridTemplateColumns = `repeat(${cfg.gridSize}, var(--scan-sticker-size))`;
    grid.style.gridTemplateRows = `repeat(${cfg.gridSize}, var(--scan-sticker-size))`;
    correctedHex.forEach((_, index) => addSticker(index, grid));
  }
  return grid;
}

function continueScanOrSolve() {
  if (state.isBusy) return;
  const cfg = PUZZLES[state.puzzle];
  const nextIdx = cfg.faces.findIndex((face) => !state.scannedHsv[face.code]);
  if (nextIdx >= 0) {
    state.scanFaceIndex = nextIdx;
    updateScanUI();
    return;
  }
  classifyAndSolveFromScan();
}

function cropCameraViewToBlob() {
  return new Promise((resolve, reject) => {
    const natW = cameraVideo.videoWidth;
    const natH = cameraVideo.videoHeight;
    if (!natW || !natH) return reject(new Error("Camera frame not ready."));
    const videoRect = cameraVideo.getBoundingClientRect();
    const coverScale = Math.max(videoRect.width / natW, videoRect.height / natH);
    const sw = videoRect.width / coverScale;
    const sh = videoRect.height / coverScale;
    const sx = (natW - sw) / 2;
    const sy = (natH - sh) / 2;

    const canvas = document.createElement("canvas");
    canvas.width = 300;
    canvas.height = 300;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(cameraVideo, sx, sy, sw, sh, 0, 0, 300, 300);
    canvas.toBlob((b) => (b ? resolve(b) : reject(new Error("Encode failed."))), "image/jpeg", 0.92);
  });
}

async function captureCurrentFace() {
  if (!state.cameraReady || state.isBusy) return;
  const cfg = PUZZLES[state.puzzle];
  const face = cfg.faces[state.scanFaceIndex];
  state.isBusy = true;
  captureBtn.disabled = true;
  captureBtn.textContent = "Scanning...";
  hideMessage();

  try {
    const blob = await cropCameraViewToBlob();
    const fd = new FormData();
    fd.append("photo", blob, `${face.code}.jpg`);
    fd.append("puzzle", state.puzzle);
    const data = await apiCall("/api/sample-face", fd);

    state.scannedHsv[face.code] = data.hsv;
    state.previewHex[face.code] = [...data.preview_hex];
    state.scanCorrections[face.code] = Array(data.preview_hex.length).fill(null);
    updateScanUI();
  } catch (err) {
    showMessage(scanMessageSlot, err.code || "FACE_NOT_DETECTED", err.details);
  } finally {
    state.isBusy = false;
    captureBtn.textContent = "Capture face";
    updateScanUI();
  }
}

async function classifyScannedFaces() {
  const cfg = PUZZLES[state.puzzle];
  const corrections = Object.fromEntries(
    cfg.faces
      .filter((face) => state.scanCorrections[face.code]?.some(Boolean))
      .map((face) => [face.code, state.scanCorrections[face.code]])
  );
  return apiCall("/api/classify", {
    faces_hsv: state.scannedHsv,
    corrections,
    puzzle: state.puzzle,
  });
}

async function classifyAndSolveFromScan() {
  if (state.isBusy) return;
  state.isBusy = true;
  showMessage(scanMessageSlot, "CLASSIFYING_CUBE");
  try {
    const clsData = await classifyScannedFaces();
    state.cubeFaces = clsData.faces;
    await solveAndOpenTutorial(scanMessageSlot, scanScreen);
  } catch (err) {
    showMessage(scanMessageSlot, err.code || "FACE_NOT_DETECTED", err.details);
  } finally {
    state.isBusy = false;
    updateScanUI();
  }
}

async function previewAndEditScannedCube() {
  const cfg = PUZZLES[state.puzzle];
  if (
    state.isBusy
    || !cfg.faces.every((face) => Boolean(state.scannedHsv[face.code]))
  ) {
    return;
  }

  state.isBusy = true;
  showMessage(scanMessageSlot, "CLASSIFYING_CUBE");
  try {
    const clsData = await classifyScannedFaces();
    state.cubeFaces = clsData.faces;
    state.manualFaceIndex = 0;
    state.invalidStickers = [];
    state.lastEntryPage = "scan";
    stopCamera();
    hideMessage();
    renderManualScreen();
    turnToScreen(scanScreen, manualScreen, "forward");
  } catch (err) {
    showMessage(scanMessageSlot, err.code || "FACE_NOT_DETECTED", err.details);
  } finally {
    state.isBusy = false;
    updateScanUI();
  }
}

function syncManualEditsToScanCorrections() {
  if (state.lastEntryPage !== "scan") return;
  const cfg = PUZZLES[state.puzzle];
  cfg.faces.forEach((face) => {
    const stickers = state.cubeFaces[face.code];
    state.scanCorrections[face.code] = [...stickers];
    state.previewHex[face.code] = stickers.map(
      (code) => cfg.faces.find((item) => item.code === code).colour
    );
  });
}

/* ---------- Manual Add Cube Screen ---------- */
function selectManualFace(index) {
  state.manualFaceIndex = index;
  renderManualScreen();
}

function renderManualScreen() {
  const cfg = PUZZLES[state.puzzle];
  const face = cfg.faces[state.manualFaceIndex];
  manualFaceDisplay.classList.toggle("is-pyraminx", state.puzzle === "pyraminx");

  manualCounter.textContent = `Face ${state.manualFaceIndex + 1} of ${cfg.faces.length}`;
  manualFaceTitle.textContent = `${face.label} · ${face.name} — tap any sticker to colour it`;
  manualFaceCaption.textContent = `Face ${state.manualFaceIndex + 1} of ${cfg.faces.length} · ${face.name}`;
  previousManualFaceBtn.disabled = state.manualFaceIndex === 0;
  nextManualFaceBtn.disabled = state.manualFaceIndex === cfg.faces.length - 1;

  renderFaceProgressRow(
    manualFaceProgress,
    state.manualFaceIndex,
    selectManualFace,
    state.cubeFaces,
    false
  );
  manualFaceProgress.querySelectorAll(".face-tab").forEach((tab) => {
    if (state.invalidStickers.some((sticker) => sticker.face === tab.dataset.targetFace)) {
      tab.classList.add("has-invalid");
    }
  });

  // Render single-face grid (2x2, 3x3, 4x4, or Pyraminx)
  manualFaceGrid.innerHTML = "";
  const stickers = state.cubeFaces[face.code];

  if (state.puzzle === "pyraminx") {
    manualFaceGrid.className = "manual-face-grid is-pyraminx";
    PYRAMINX_FACE_ROWS.forEach((indices) => {
      const rowEl = document.createElement("div");
      rowEl.className = `pyraminx-row pyraminx-row--${indices.length}`;
      indices.forEach((idx, column) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `net-sticker pyraminx-sticker ${
          column % 2 === 0 ? "is-triangle-up" : "is-triangle-down"
        }`;
        if (state.invalidStickers.some((sticker) => sticker.face === face.code && sticker.index === idx)) {
          btn.classList.add("is-invalid");
        }
        const faceObj = cfg.faces.find((x) => x.code === stickers[idx]);
        btn.style.backgroundColor = faceObj ? faceObj.colour : "#4F945F";
        btn.addEventListener("click", () => {
          state.invalidStickers = [];
          hideMessage();
          stickers[idx] = state.activeBrush;
          renderManualScreen();
        });
        rowEl.appendChild(btn);
      });
      manualFaceGrid.appendChild(rowEl);
    });
    manualFaceGrid.appendChild(createPyraminxFaceLines("manual-pyraminx-lines"));
  } else {
    manualFaceGrid.className = "manual-face-grid";
    manualFaceGrid.style.gridTemplateColumns = `repeat(${cfg.gridSize}, 1fr)`;
    manualFaceGrid.style.gridTemplateRows = `repeat(${cfg.gridSize}, 1fr)`;
    stickers.forEach((col, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      const isCentre = state.puzzle === "3x3" && idx === 4;
      const isInvalid = state.invalidStickers.some(
        (sticker) => sticker.face === face.code && sticker.index === idx
      );
      btn.className = `net-sticker sticker-${col}` +
        (isCentre ? " is-centre" : "") +
        (isInvalid ? " is-invalid" : "");
      if (isCentre) {
        btn.disabled = true;
      } else {
        btn.addEventListener("click", () => {
          state.invalidStickers = [];
          hideMessage();
          stickers[idx] = state.activeBrush;
          renderManualScreen();
        });
      }
      manualFaceGrid.appendChild(btn);
    });
  }

  manualSolveBtn.classList.remove("is-hidden");
  colourPaletteEl.innerHTML = "";
  cfg.faces.forEach((f) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "palette-btn" + (state.activeBrush === f.code ? " is-active" : "");
    btn.innerHTML = `
      <span class="palette-btn-left">
        <span class="palette-swatch" style="background-color: ${f.colour}" aria-hidden="true"></span>
        <span>${f.name}</span>
      </span>
    `;
    btn.addEventListener("click", () => {
      state.activeBrush = f.code;
      renderManualScreen();
    });
    colourPaletteEl.appendChild(btn);
  });
}

/* ---------- Solve & Tutorial Screen ---------- */
function invertMoves(moves) {
  return [...moves].reverse().map((m) => {
    if (m.endsWith("2")) return m;
    if (m.endsWith("'")) return m.slice(0, -1);
    return `${m}'`;
  });
}

async function solveAndOpenTutorial(messageSlot, fromScreen) {
  hideMessage();
  state.lastSolveScreen = fromScreen === scanScreen ? "scan" : "manual";
  const cfg = PUZZLES[state.puzzle];
  const uiFaces = Object.fromEntries(
    cfg.faces.map((face) => [face.code, [...state.cubeFaces[face.code]]])
  );
  const solverState = {
    puzzle: state.puzzle,
    uiFaceOrder: cfg.faces.map((face) => face.code),
    solverFaceOrder: cfg.solveOrder,
    orientation: "White (U) is top and green (F) is front; faces are row-major when viewed head-on, with row 0 at TOP.",
    faces: uiFaces,
  };
  console.info("[CubeSolver UI sticker state]", solverState);
  try {
    const data = await apiCall("/api/solve", { puzzle: state.puzzle, faces: uiFaces });

    stopCamera();
    setupSolutionPlayer(data);
    showMessage(
      solveMessageSlot,
      data.already_solved ? "ALREADY_SOLVED" : "SOLUTION_FOUND",
      { moveCount: data.move_count }
    );
    turnToScreen(fromScreen, solveScreen, "forward");
  } catch (err) {
    if (fromScreen === manualScreen && Array.isArray(err.details?.stickers)) {
      state.invalidStickers = err.details.stickers;
      renderManualScreen();
    }
    showMessage(messageSlot, err.code || "SERVER_ERROR", err.details);
  }
}

function stopPlayback() {
  state.playback.isPlaying = false;
  if (state.playback.timerId) {
    window.cancelAnimationFrame(state.playback.timerId);
    state.playback.timerId = null;
  }
  if (typeof solutionTwisty.pause === "function") {
    solutionTwisty.pause();
  }
  playPauseBtn.textContent = "Play";
}

function setupSolutionPlayer(data) {
  stopPlayback();
  state.solution = data;
  state.playback.stepIndex = 0;

  const cfg = PUZZLES[state.puzzle];
  solutionTwisty.puzzle = cfg.twistyPuzzle;
  solutionTwisty.experimentalSetupAlg = invertMoves(data.moves).join(" ");
  solutionTwisty.alg = data.alg;
  solutionTwisty.tempoScale = state.playback.speed;
  solutionTwisty.timestamp = 0;

  solveCountBadge.textContent = data.already_solved
    ? "0 moves"
    : `${data.move_count} ${data.move_count === 1 ? "move" : "moves"}`;

  stepsListEl.innerHTML = "";
  if (!data.already_solved) {
    data.steps.forEach((step) => {
      const li = document.createElement("li");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "step-item-btn";
      btn.dataset.stepIndex = String(step.index);
      btn.innerHTML = `<span class="step-num">${step.index}.</span><span class="step-move-chip">${step.move}</span><span class="step-desc">${step.description}</span>`;
      btn.addEventListener("click", () => {
        stopPlayback();
        goToSolutionStep(step.index);
      });
      li.appendChild(btn);
      stepsListEl.appendChild(li);
    });
  }
  updateSolutionUI();
}

function goToSolutionStep(idx) {
  if (!state.solution) return;
  const clamped = Math.max(0, Math.min(state.solution.move_count, idx));
  state.playback.stepIndex = clamped;
  solutionTwisty.timestamp = clamped * 1000;
  updateSolutionUI();
}

function updateSolutionUI() {
  const sol = state.solution;
  if (!sol) return;
  const idx = state.playback.stepIndex;
  const total = sol.move_count;
  currentStepCounter.textContent = `${idx} / ${total}`;

  if (sol.already_solved) {
    currentMoveBadge.textContent = "✓";
    currentMoveTitle.textContent = "";
    currentMoveDesc.textContent = "";
    restartStepBtn.disabled = prevStepBtn.disabled = playPauseBtn.disabled = nextStepBtn.disabled = true;
    return;
  }

  restartStepBtn.disabled = idx === 0;
  prevStepBtn.disabled = idx === 0;
  nextStepBtn.disabled = idx === total;
  playPauseBtn.disabled = false;

  if (idx === 0) {
    currentMoveBadge.textContent = "Start";
    currentMoveTitle.textContent = "Ready to solve";
    currentMoveDesc.textContent = "Press Play or Next to follow each move.";
  } else {
    const step = sol.steps[idx - 1];
    currentMoveBadge.textContent = step.move;
    currentMoveTitle.textContent = idx === total ? `Final move (${step.move}) — Solved!` : `Move ${idx}: ${step.move}`;
    currentMoveDesc.textContent = step.description;
  }

  stepsListEl.querySelectorAll(".step-item-btn[data-step-index]").forEach((btn) => {
    const num = Number(btn.dataset.stepIndex);
    btn.classList.toggle("is-current", num === idx);
    btn.classList.toggle("is-done", num < idx);
  });
}

function togglePlayback() {
  if (!state.solution || state.solution.already_solved) return;
  if (state.playback.isPlaying) return stopPlayback();
  if (state.playback.stepIndex >= state.solution.move_count) goToSolutionStep(0);

  state.playback.isPlaying = true;
  playPauseBtn.textContent = "Pause";
  solutionTwisty.tempoScale = state.playback.speed;
  if (typeof solutionTwisty.play === "function") {
    solutionTwisty.play();
  }

  const totalMs = state.solution.move_count * 1000;
  let lastTs = -1;
  let staleFrames = 0;
  const syncLoop = () => {
    if (!state.playback.isPlaying) return;
    const ts = Number(solutionTwisty.timestamp || 0);
    const step = Math.min(state.solution.move_count, Math.max(0, Math.round(ts / 1000)));
    if (step !== state.playback.stepIndex) {
      state.playback.stepIndex = step;
      updateSolutionUI();
    }
    if (ts === lastTs && ts > 0) {
      staleFrames += 1;
    } else {
      staleFrames = 0;
      lastTs = ts;
    }
    if (staleFrames > 15 && ts >= totalMs * 0.8) {
      state.playback.stepIndex = state.solution.move_count;
      updateSolutionUI();
      stopPlayback();
      return;
    }
    state.playback.timerId = window.requestAnimationFrame(syncLoop);
  };
  state.playback.timerId = window.requestAnimationFrame(syncLoop);
}

/* ---------- Navigation & Events ---------- */
startScanBtn.addEventListener("click", () => {
  state.lastEntryPage = "scan";
  updateScanUI();
  turnToScreen(landingScreen, scanScreen, "forward");
  startCamera();
});

startManualBtn.addEventListener("click", () => {
  state.lastEntryPage = "manual";
  renderManualScreen();
  turnToScreen(landingScreen, manualScreen, "forward");
});

backLandingBtn.addEventListener("click", () => {
  stopCamera();
  turnToScreen(scanScreen, landingScreen, "backward");
});

manualBackBtn.addEventListener("click", () => {
  if (state.lastEntryPage === "scan") {
    syncManualEditsToScanCorrections();
    turnToScreen(manualScreen, scanScreen, "backward");
    startCamera();
  } else {
    turnToScreen(manualScreen, landingScreen, "backward");
  }
});

backEditBtn.addEventListener("click", () => {
  stopPlayback();
  if (state.lastSolveScreen === "scan") {
    turnToScreen(solveScreen, scanScreen, "backward");
    startCamera();
  } else {
    turnToScreen(solveScreen, manualScreen, "backward");
  }
});

function resetAndGoHome() {
  stopPlayback();
  stopCamera();
  resetPuzzleData();
  turnToScreen(solveScreen, landingScreen, "backward");
}

solveAnotherBtn.addEventListener("click", resetAndGoHome);
solveAnotherFooterBtn.addEventListener("click", resetAndGoHome);

captureBtn.addEventListener("click", captureCurrentFace);

let autoTimer = null;
autoCaptureBtn.addEventListener("click", () => {
  if (!state.cameraReady || state.isBusy) return;
  if (autoTimer) {
    clearInterval(autoTimer);
    autoTimer = null;
    autoCaptureBtn.textContent = "Auto-capture (3s)";
    return;
  }
  let secs = 3;
  autoCaptureBtn.textContent = `Hold steady... ${secs}`;
  autoTimer = setInterval(() => {
    secs -= 1;
    if (secs > 0) {
      autoCaptureBtn.textContent = `Hold steady... ${secs}`;
    } else {
      clearInterval(autoTimer);
      autoTimer = null;
      autoCaptureBtn.textContent = "Auto-capture (3s)";
      captureCurrentFace();
    }
  }, 1000);
});

// Press Spacebar to capture hands-free on Scan screen
window.addEventListener("keydown", (e) => {
  if (e.code === "Space" && scanScreen.classList.contains("is-active") && state.cameraReady && !state.isBusy) {
    e.preventDefault();
    captureCurrentFace();
  }
});
rescanBtn.addEventListener("click", () => {
  const code = PUZZLES[state.puzzle].faces[state.scanFaceIndex].code;
  delete state.scannedHsv[code];
  delete state.previewHex[code];
  delete state.scanCorrections[code];
  updateScanUI();
});
switchCameraBtn.addEventListener("click", () => {
  state.facingMode = state.facingMode === "user" ? "environment" : "user";
  startCamera();
});
retryCameraBtn.addEventListener("click", startCamera);
errorManualBtn.addEventListener("click", () => {
  stopCamera();
  state.lastEntryPage = "manual";
  renderManualScreen();
  turnToScreen(scanScreen, manualScreen, "forward");
});
scanSolveBtn.addEventListener("click", continueScanOrSolve);
scanPreviewBtn.addEventListener("click", previewAndEditScannedCube);

resetSolvedBtn.addEventListener("click", () => {
  resetPuzzleData();
  hideMessage();
  renderManualScreen();
});
manualSolveBtn.addEventListener("click", () => solveAndOpenTutorial(manualMessageSlot, manualScreen));

previousManualFaceBtn.addEventListener("click", () => {
  if (state.manualFaceIndex > 0) selectManualFace(state.manualFaceIndex - 1);
});
nextManualFaceBtn.addEventListener("click", () => {
  if (state.manualFaceIndex < PUZZLES[state.puzzle].faces.length - 1) {
    selectManualFace(state.manualFaceIndex + 1);
  }
});

document.addEventListener("keydown", (event) => {
  if (!manualScreen.classList.contains("is-active") || event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.target instanceof HTMLElement && (event.target.isContentEditable || /INPUT|TEXTAREA|SELECT/.test(event.target.tagName))) {
    return;
  }
  if (event.key === "ArrowLeft" && state.manualFaceIndex > 0) {
    event.preventDefault();
    selectManualFace(state.manualFaceIndex - 1);
  } else if (event.key === "ArrowRight" && state.manualFaceIndex < PUZZLES[state.puzzle].faces.length - 1) {
    event.preventDefault();
    selectManualFace(state.manualFaceIndex + 1);
  }
});

let manualSwipeStartX = null;
manualGridNavigation.addEventListener("touchstart", (event) => {
  manualSwipeStartX = event.changedTouches[0]?.clientX ?? null;
}, { passive: true });
manualGridNavigation.addEventListener("touchend", (event) => {
  if (manualSwipeStartX === null) return;
  const deltaX = event.changedTouches[0].clientX - manualSwipeStartX;
  manualSwipeStartX = null;
  if (Math.abs(deltaX) < 60) return;
  if (deltaX < 0 && state.manualFaceIndex < PUZZLES[state.puzzle].faces.length - 1) {
    selectManualFace(state.manualFaceIndex + 1);
  } else if (deltaX > 0 && state.manualFaceIndex > 0) {
    selectManualFace(state.manualFaceIndex - 1);
  }
}, { passive: true });

restartStepBtn.addEventListener("click", () => { stopPlayback(); goToSolutionStep(0); });
prevStepBtn.addEventListener("click", () => { stopPlayback(); goToSolutionStep(state.playback.stepIndex - 1); });
nextStepBtn.addEventListener("click", () => { stopPlayback(); goToSolutionStep(state.playback.stepIndex + 1); });
playPauseBtn.addEventListener("click", togglePlayback);
speedBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    state.playback.speed = Number(btn.dataset.speed);
    solutionTwisty.tempoScale = state.playback.speed;
    speedBtns.forEach((b) => b.classList.toggle("is-active", b === btn));
  });
});

checkServerHealth();
window.setInterval(checkServerHealth, 15000);
