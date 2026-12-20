// The hamster at the bottom of the page: walks, eats and sleeps, like in the app.
// Frames come from tools/render_sprites.py (paste its printed layout here after re-rendering).
(() => {
  const SHEET = {"frameW": 160, "frameH": 150, "cols": 10, "anims": {
    "walk": {"frames": 28, "fps": 24.51}, "walkLeft": {"frames": 28, "fps": 24.51}, "eat": {"frames": 75, "fps": 11.937}, "sleep": {"frames": 80, "fps": 12.0}}};
  const WALK_SPEED = 65;                 // px/s, same as the app
  const DURATION = { walk: [3, 9], eat: [4, 6], sleep: [12, 25] };
  const WEIGHTS = [["walk", 60], ["eat", 25], ["sleep", 15]];

  // Download buttons: highlight the one for the visitor's system.
  const ua = navigator.userAgent;
  document.getElementById(/Windows/i.test(ua) ? "dl-win" : "dl-mac").classList.add("primary");

  const floor = document.querySelector(".floor");
  const pet = document.querySelector(".pet");
  if (!floor || !pet) return;

  const { frameW, frameH, cols } = SHEET;
  for (const [name, a] of Object.entries(SHEET.anims)) {   // preload every sheet
    a.rows = Math.ceil(a.frames / cols);
    a.url = `sprites/${name}.webp`;
    new Image().src = a.url;
  }

  const rand = (lo, hi) => lo + Math.random() * (hi - lo);
  const maxX = () => Math.max(0, floor.clientWidth - frameW);

  let state = "walk", left = 0, animT = 0, facing = Math.random() < 0.5 ? -1 : 1;
  let x = rand(0, maxX());
  let shown = null;                      // the sheet on screen now

  // walking left has its own sheet (drawn facing left, so the bow keeps its ear)
  const sheetName = () => (state === "walk" && facing < 0 ? "walkLeft" : state);

  function setState(name) {
    state = name;
    animT = 0;
    left = rand(...DURATION[name]);
    if (name === "walk") {
      if (Math.random() < 0.4) facing *= -1;
      // don't start walking straight into an edge
      if ((facing < 0 && x < 40) || (facing > 0 && x > maxX() - 40)) facing *= -1;
    }
  }

  function nextState() {
    const total = WEIGHTS.reduce((s, [, w]) => s + w, 0);
    let r = Math.random() * total;
    for (const [name, w] of WEIGHTS) {
      if ((r -= w) < 0) return setState(name);
    }
  }

  function draw() {
    const name = sheetName();
    const a = SHEET.anims[name];
    if (name !== shown) {
      shown = name;
      pet.style.backgroundImage = `url(${a.url})`;
      pet.style.backgroundSize = `${Math.min(a.frames, cols) * frameW}px ${a.rows * frameH}px`;
    }
    const i = Math.floor(animT * a.fps) % a.frames;
    pet.style.backgroundPosition = `${-(i % cols) * frameW}px ${-Math.floor(i / cols) * frameH}px`;
    pet.style.transform = `translateX(${x}px)`;
  }

  function step(dt) {
    animT += dt;
    left -= dt;
    if (state === "walk") {
      x += facing * WALK_SPEED * dt;
      if (x <= 0 || x >= maxX()) {          // page edge: turn around
        x = Math.min(Math.max(x, 0), maxX());
        facing *= -1;
      }
    }
    if (left <= 0) nextState();
  }

  // Reduced motion: a sleeping hamster that stays in place.
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    setState("sleep");
    x = maxX() / 2;
    draw();
    return;
  }

  setState("walk");
  let last = performance.now();
  function frame(now) {
    step(Math.min(Math.max((now - last) / 1000, 0), 0.1));   // the first stamp can be < last
    last = now;
    draw();
    requestAnimationFrame(frame);
  }
  document.addEventListener("visibilitychange", () => { last = performance.now(); });
  window.addEventListener("resize", () => { x = Math.min(x, maxX()); });
  requestAnimationFrame(frame);
})();
