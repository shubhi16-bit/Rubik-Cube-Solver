(() => {
  const COLOUR_NAMES = {
    U: "White",
    R: "Red",
    F: "Green",
    D: "Yellow",
    L: "Orange",
    B: "Blue",
  };

  const messages = {
    SERVER_UNREACHABLE: {
      type: "error",
      icon: "!",
      title: "Can't reach the solver",
      text: "The app isn't responding. Make sure it's running and try again.",
    },
    TIMEOUT: {
      type: "warning",
      icon: "!",
      title: "This is taking too long",
      text: "Try again, or rescan your cube.",
    },
    SERVER_ERROR: {
      type: "error",
      icon: "!",
      title: "Something went wrong",
      text: "The solver couldn't finish that request. Please try again.",
    },
    BAD_INPUT: {
      type: "warning",
      icon: "!",
      title: "Check what you entered",
      text: "Enter the cube's colours in face order, or use the colour picker.",
    },
    WRONG_LENGTH: {
      type: "warning",
      icon: "!",
      title: "That doesn't look like a cube state",
      text: (details) => `This box needs ${details.expected || 54} letters, one per sticker (${details.order || "U R F D L B"} order). You typed ${details.actual || 0}.`,
    },
    MOVES_INPUT: {
      type: "warning",
      icon: "!",
      title: "Those look like moves, not colours",
      text: "Choose the cube's colours on the face grids, then try solving again.",
    },
    COLOUR_COUNTS: {
      type: "warning",
      icon: "!",
      title: "Some colours don't add up",
      text: (details) => {
        const counts = details.counts || {};
        const expected = details.expected_per_colour || 9;
        const mismatches = Object.keys(counts)
          .filter((face) => counts[face] !== expected)
          .map((face) => `${COLOUR_NAMES[face] || face} needs ${expected}; you have ${counts[face]}`);
        return mismatches.length ? `${mismatches.join(". ")}.` : "Check that every face has the right number of stickers.";
      },
    },
    INVALID_CORNER: {
      type: "error",
      icon: "!",
      title: (details) => `The ${details.corner || "highlighted"} corner can't exist`,
      text: (details) => {
        const colours = (details.colours || []).map((face) => COLOUR_NAMES[face] || face);
        return `${colours.join(", ")} can't share a corner. Use the face arrows to inspect each highlighted sticker.`;
      },
    },
    DUPLICATE_CORNER: {
      type: "error",
      icon: "!",
      title: "A corner appears twice",
      text: (details) => `${details.corner || "This corner"} matches ${details.duplicate_of || "another corner"}. Check the highlighted stickers.`,
    },
    TWISTED_CORNER: {
      type: "warning",
      icon: "!",
      title: "One corner looks twisted",
      text: "Check the colours around each corner.",
    },
    IMPOSSIBLE_CUBE: {
      type: "error",
      icon: "!",
      title: "This cube can't be solved as scanned",
      text: "Check the colours or rescan the faces.",
    },
    VERIFICATION_FAILED: {
      type: "error",
      icon: "!",
      title: "We couldn't verify a solution",
      text: "Please rescan your cube. Nothing wrong was shown.",
    },
    ALREADY_SOLVED: {
      type: "info",
      icon: "i",
      title: "Already solved",
      text: "Nothing to do. Your cube is solved.",
    },
    SOLUTION_FOUND: {
      type: "success",
      icon: "✓",
      title: "Solution found",
      text: (details) => `${details.moveCount} ${details.moveCount === 1 ? "move" : "moves"} to solve your cube.`,
    },
    CAMERA_BLOCKED: {
      type: "warning",
      icon: "!",
      title: "Camera not available",
      text: "Allow camera access in your browser, or use Manual add cube.",
    },
    FACE_NOT_DETECTED: {
      type: "warning",
      icon: "!",
      title: "Couldn't read this face",
      text: "Hold the cube steady in good light and try again.",
    },
    CAMERA_LOADING: {
      type: "info",
      icon: "i",
      title: "Starting camera",
      text: "Getting your camera ready.",
    },
    CLASSIFYING_CUBE: {
      type: "info",
      icon: "i",
      title: "Reading your cube",
      text: "Checking the colours and preparing your solution.",
    },
  };

  window.CubeMessages = {
    resolve(code, details = {}) {
      const message = messages[code] || messages.SERVER_ERROR;
      return {
        code,
        type: message.type,
        icon: message.icon,
        title: typeof message.title === "function" ? message.title(details) : message.title,
        text: typeof message.text === "function" ? message.text(details) : message.text,
        closeLabel: "Dismiss message",
      };
    },
  };
})();
