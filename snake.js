(() => {
  "use strict";

  const canvas = document.getElementById("game");
  const ctx = canvas.getContext("2d");
  const scoreEl = document.getElementById("score");

  // Nokia 3310 ekranas: 84 x 48 pikseliai.
  const CELL = 4;                       // vienos ląstelės dydis pikseliais
  const COLS = canvas.width / CELL;     // 21
  const ROWS = canvas.height / CELL;    // 12

  const DARK = "#1b2606";   // tamsūs LCD pikseliai
  const LIGHT = "#9bbc0f";  // šviesus LCD fonas

  const STATE = { READY: "ready", PLAYING: "playing", PAUSED: "paused", OVER: "over" };

  let snake, dir, nextDir, food, score, state, tickTimer, speed;

  function reset() {
    snake = [
      { x: 5, y: 6 },
      { x: 4, y: 6 },
      { x: 3, y: 6 },
    ];
    dir = { x: 1, y: 0 };
    nextDir = { x: 1, y: 0 };
    score = 0;
    speed = 160;
    state = STATE.READY;
    placeFood();
    updateScore();
    draw();
  }

  function placeFood() {
    let spot;
    do {
      spot = {
        x: Math.floor(Math.random() * COLS),
        y: Math.floor(Math.random() * ROWS),
      };
    } while (snake.some((s) => s.x === spot.x && s.y === spot.y));
    food = spot;
  }

  function updateScore() {
    scoreEl.textContent = score;
  }

  function px(cell) {
    return cell * CELL;
  }

  // Nupiešia užpildytą "pikselį" su tarpeliu, kad atrodytų kaip LCD taškai.
  function drawCell(x, y) {
    ctx.fillStyle = DARK;
    ctx.fillRect(px(x), px(y), CELL - 1, CELL - 1);
  }

  function draw() {
    ctx.fillStyle = LIGHT;
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // maistas (mirksintis taškas)
    if (state === STATE.PLAYING || state === STATE.PAUSED) {
      drawCell(food.x, food.y);
    }

    // gyvatė
    for (const seg of snake) {
      drawCell(seg.x, seg.y);
    }

    if (state === STATE.READY) {
      banner(["SNAKE", "OK = START"]);
    } else if (state === STATE.PAUSED) {
      banner(["PAUSE"]);
    } else if (state === STATE.OVER) {
      banner(["GAME OVER", "OK = START"]);
    }
  }

  function banner(lines) {
    ctx.fillStyle = "rgba(27, 38, 6, 0.85)";
    ctx.fillRect(0, canvas.height / 2 - lines.length * 6, canvas.width, lines.length * 12);
    ctx.fillStyle = LIGHT;
    ctx.font = "7px 'Courier New', monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    lines.forEach((line, i) => {
      const y = canvas.height / 2 - (lines.length - 1) * 5 + i * 10;
      ctx.fillText(line, canvas.width / 2, y);
    });
  }

  function tick() {
    dir = nextDir;
    const head = { x: snake[0].x + dir.x, y: snake[0].y + dir.y };

    // sienos pereinamos kiaurai (klasikinis Nokia elgesys)
    head.x = (head.x + COLS) % COLS;
    head.y = (head.y + ROWS) % ROWS;

    // susidūrimas su savimi
    if (snake.some((s) => s.x === head.x && s.y === head.y)) {
      gameOver();
      return;
    }

    snake.unshift(head);

    if (head.x === food.x && head.y === food.y) {
      score += 1;
      updateScore();
      placeFood();
      // šiek tiek pagreitėja
      if (speed > 70) speed -= 4;
      restartTimer();
    } else {
      snake.pop();
    }

    draw();
  }

  function restartTimer() {
    clearInterval(tickTimer);
    tickTimer = setInterval(tick, speed);
  }

  function startGame() {
    reset();
    state = STATE.PLAYING;
    restartTimer();
    draw();
  }

  function gameOver() {
    clearInterval(tickTimer);
    state = STATE.OVER;
    draw();
  }

  function togglePause() {
    if (state === STATE.PLAYING) {
      state = STATE.PAUSED;
      clearInterval(tickTimer);
      draw();
    } else if (state === STATE.PAUSED) {
      state = STATE.PLAYING;
      restartTimer();
      draw();
    }
  }

  function setDirection(x, y) {
    // negalima apsisukti 180 laipsnių
    if (dir.x === -x && dir.y === -y) return;
    nextDir = { x, y };
  }

  function handleKey(key) {
    switch (key) {
      case "ArrowUp":
        if (state === STATE.PLAYING) setDirection(0, -1);
        break;
      case "ArrowDown":
        if (state === STATE.PLAYING) setDirection(0, 1);
        break;
      case "ArrowLeft":
        if (state === STATE.PLAYING) setDirection(-1, 0);
        break;
      case "ArrowRight":
        if (state === STATE.PLAYING) setDirection(1, 0);
        break;
      case " ":
      case "Enter":
        if (state === STATE.PLAYING || state === STATE.PAUSED) {
          togglePause();
        } else {
          startGame();
        }
        break;
    }
  }

  // ---- Įvestis ----
  document.addEventListener("keydown", (e) => {
    const keys = ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " ", "Enter"];
    if (keys.includes(e.key)) {
      e.preventDefault();
      handleKey(e.key);
    }
  });

  // Ekrane esantys mygtukai
  document.querySelectorAll("[data-key]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const k = btn.dataset.key;
      // OK mygtukas (soft) veikia kaip start/pauzė
      if (btn.classList.contains("soft")) {
        handleKey(" ");
      } else {
        handleKey(k);
      }
    });
  });

  // Mirksintis maistas
  setInterval(() => {
    if (state === STATE.PLAYING) {
      // perpiešiame, kad maistas mirksėtų
      const blink = Math.floor(Date.now() / 300) % 2 === 0;
      draw();
      if (!blink) {
        ctx.fillStyle = LIGHT;
        ctx.fillRect(px(food.x), px(food.y), CELL - 1, CELL - 1);
      }
    }
  }, 300);

  reset();
})();
