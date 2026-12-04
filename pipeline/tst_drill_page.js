// docs/tst-openers-drill.html: practise a TST ending from a dealt bag 2 (no 180). The engine is CCE
// (cutcopy_practice_engine.js, inlined before this file); this script never asks it for a 180.
// Constructed practice boards only: nothing here is corpus data or in any count.
(function () {
  "use strict";
  const E = globalThis.CCE;
  const $ = id => document.getElementById(id);
  const DATA = JSON.parse($("drill-data").textContent);
  const TX = JSON.parse($("drill-prose").textContent);
  const TILE = "0123456789abcdefghijklmnopqrstuvwxyz";
  const fill = (s, o) => s.replace(/\{(\w+)\}/g, (_m, k) => String(o[k]));

  // the 5040 bag-2 orders, in the counter's order (remove the i-th of the rest, recurse)
  const PERMS = [];
  (function r(pre, rest) {
    if (!rest) { PERMS.push(pre); return; }
    for (let i = 0; i < rest.length; i++) r(pre + rest[i], rest.slice(0, i) + rest.slice(i + 1));
  })("", "IOTSZJL");
  const pc = DATA.perm_check;
  if (PERMS.length !== 5040 || PERMS[0] !== pc[0] || PERMS[1] !== pc[1] || PERMS[2] !== pc[2] || PERMS[5039] !== pc[3])
    throw new Error("drill: the order table does not match the page's");

  // artefact cell (row*10+col, y up) -> engine [x, y] (y down, floor row 39)
  const xy = c => [c % 10, E.H - 1 - Math.floor(c / 10)];
  const key = cells => cells.map(([x, y]) => y * 10 + x).sort((a, b) => a - b).join(",");

  const VIS0 = 18, VROWS = E.H - VIS0;
  let CS = 22;
  const bc = $("board"), bx = bc.getContext("2d");
  const hc = $("hold"), hx = hc.getContext("2d");
  const nc = $("next"), nx = nc.getContext("2d");
  const css = v => getComputedStyle(document.body).getPropertyValue(v).trim();
  const col = p => css("--" + p) || css("--G") || "#888";

  let card = null, targets = [], st = null, hist = [], hintOn = false, orderIdx = -1;

  function loadCard(k) {
    card = DATA.cards[k];
    targets = card.cls.map(c => {
      const cells = [];
      for (const [_p, cs] of card.b1) for (const v of cs) cells.push(xy(v));
      for (const [_p, cs] of c.o) for (const v of cs) cells.push(xy(v));
      return { set: new Set(cells.map(([x, y]) => y * 10 + x)), cells, key: key(cells) };
    });
  }

  function deal(idx) {
    if (idx === undefined) {
      const ok = [];
      for (let i = 0; i < card.plan.length; i++) if (card.plan[i] !== ".") ok.push(i);
      idx = ok[Math.floor(Math.random() * ok.length)];
    }
    orderIdx = idx;
    let board = E.emptyBoard();
    for (const [p, cs] of card.b1) for (const v of cs) { const [x, y] = xy(v); board[y][x] = p; }
    const queue = PERMS[idx].split("");
    st = { board, hold: card.held, held: false, queue, cur: null, done: false, failed: null, msgs: [] };
    hist = [];
    next();
    say(TX.dealt + PERMS[idx].split("").join(" "), null);
    $("order").textContent = PERMS[idx].split("").join(" ");
    status("", null);
    draw();
  }

  function next() {
    const p = st.queue.shift();
    if (!p) { st.cur = null; return; }
    st.cur = E.spawn(st.board, p);
    st.held = false;
    if (!st.cur) fail(TX.topout);
  }

  function snapshot() {
    hist.push(JSON.stringify({ board: st.board, hold: st.hold, held: st.held, queue: st.queue, cur: st.cur, done: st.done, failed: st.failed, msgs: st.msgs }));
    if (hist.length > 200) hist.shift();
  }
  function undo() {
    if (!hist.length) return;
    st = JSON.parse(hist.pop());
    say(TX.undone, null);
    status(st.failed || "", st.failed ? false : null);
    draw();
  }

  function status(text, good) {
    const s = $("status");
    s.textContent = text;
    s.className = "fb" + (good === true ? " good" : good === false ? " bad" : "");
  }
  function say(text, good) {
    st.msgs.push({ text, good });
    renderLog();
  }
  function renderLog() {
    const log = $("log");
    while (log.firstChild) log.removeChild(log.firstChild);
    for (const m of st.msgs) {
      const li = document.createElement("li");
      li.textContent = m.text;
      if (m.good === true) li.style.color = css("--ok");
      if (m.good === false) li.style.color = css("--bad");
      log.appendChild(li);
    }
    log.scrollTop = log.scrollHeight;
  }
  function fail(text) { st.failed = text; status(text, false); say(text, false); }

  function occupied(board) {
    const out = [];
    for (let y = 0; y < E.H; y++) for (let x = 0; x < E.W; x++) if (board[y][x] !== null) out.push(y * 10 + x);
    return out;
  }

  function act(a) {
    if (a === "undo") { undo(); return; }
    if (!st || st.done || st.failed || !st.cur) return;
    const b = st.board;
    let n = null;
    if (a === "left") n = E.shift(b, st.cur, -1);
    else if (a === "right") n = E.shift(b, st.cur, 1);
    else if (a === "soft") n = E.dropped(b, st.cur);
    else if (a === "cw") n = E.rotate(st.board, st.cur, 1);
    else if (a === "ccw") n = E.rotate(st.board, st.cur, -1);
    else if (a === "hold") { doHold(); return; }
    else if (a === "hard") { hardDrop(); return; }
    if (n) { if (a === "soft" && n.y !== st.cur.y) n.spin = "none"; st.cur = n; draw(); }
  }

  function doHold() {
    if (st.held) { status(TX.hold_used, null); return; }
    snapshot();
    const p = st.cur.p, h = st.hold;
    st.hold = p;
    if (h) { st.cur = E.spawn(st.board, h); if (!st.cur) fail(TX.topout); }
    else next();
    st.held = true;
    say(fill(TX.hold, { p }), null);
    draw();
  }

  function hardDrop() {
    snapshot();
    const s = E.dropped(st.board, st.cur);
    if (s.y !== st.cur.y) s.spin = "none";
    const before = occupied(st.board);
    const r = E.lock(st.board, s);
    const placed = r.cells.map(([x, y]) => y * 10 + x);
    if (s.p === "T" && r.spin === "full" && r.lines === 3) {
      const pre = before.slice().sort((a, b) => a - b).join(",");
      const j = targets.findIndex(t => t.key === pre);
      st.board = r.board;
      if (j >= 0) {
        st.done = true;
        const msg = fill(TX.solved, { n: j + 1 });
        status(msg, true); say(msg, true);
      } else fail(TX.tst_other);
      st.cur = null;
      draw();
      return;
    }
    st.board = r.board;
    say(fill(TX.lock, { p: s.p }), null);
    if (r.lines > 0) { fail(TX.cleared); draw(); return; }
    const now = before.concat(placed);
    if (!targets.some(t => now.every(c => t.set.has(c)))) {
      fail(s.p === "T" ? TX.t_wrong + " " + TX.off : TX.off); draw(); return;
    }
    next();
    if (!st.cur && !st.failed) fail(TX.empty);
    draw();
  }

  function planned() {
    const ch = card.plan[orderIdx];
    return ch === "." ? -1 : TILE.indexOf(ch);
  }

  function draw() {
    const dpr = window.devicePixelRatio || 1;
    bc.width = 10 * CS * dpr; bc.height = VROWS * CS * dpr;
    bc.style.width = 10 * CS + "px"; bc.style.height = VROWS * CS + "px";
    bx.setTransform(dpr, 0, 0, dpr, 0, 0);
    bx.fillStyle = css("--well") || "#111"; bx.fillRect(0, 0, 10 * CS, VROWS * CS);
    bx.strokeStyle = css("--wellgrid") || "#222"; bx.lineWidth = 1;
    for (let x = 1; x < 10; x++) { bx.beginPath(); bx.moveTo(x * CS + .5, 0); bx.lineTo(x * CS + .5, VROWS * CS); bx.stroke(); }
    for (let y = 1; y < VROWS; y++) { bx.beginPath(); bx.moveTo(0, y * CS + .5); bx.lineTo(10 * CS, y * CS + .5); bx.stroke(); }
    const cell = (ctx, x, y, s, c, a) => { ctx.globalAlpha = a === undefined ? 1 : a; ctx.fillStyle = c; ctx.fillRect(x * s + 1, y * s + 1, s - 2, s - 2); ctx.globalAlpha = 1; };
    for (let y = VIS0; y < E.H; y++) for (let x = 0; x < 10; x++) { const c = st.board[y][x]; if (c) cell(bx, x, y - VIS0, CS, col(c)); }
    if (hintOn && !st.done) {
      const j = planned();
      if (j >= 0) {
        bx.save(); bx.setLineDash([4, 3]); bx.lineWidth = 2;
        for (const [p, cs] of card.cls[j].o) {
          bx.strokeStyle = col(p);
          for (const v of cs) { const [x, y] = xy(v); if (y >= VIS0 && st.board[y][x] === null) bx.strokeRect(x * CS + 3, (y - VIS0) * CS + 3, CS - 6, CS - 6); }
        }
        bx.restore();
      }
    }
    if (st.cur) {
      const g = E.dropped(st.board, st.cur);
      for (const [x, y] of E.cellsOf(g.p, g.x, g.y, g.r)) if (y >= VIS0) cell(bx, x, y - VIS0, CS, col(g.p), .25);
      for (const [x, y] of E.cellsOf(st.cur.p, st.cur.x, st.cur.y, st.cur.r)) if (y >= VIS0) cell(bx, x, y - VIS0, CS, col(st.cur.p));
    }
    mini(hx, hc, st.hold ? [st.hold] : [], st.held);
    mini(nx, nc, st.queue.slice(0, 7), false);
    $("hint").setAttribute("aria-pressed", hintOn ? "true" : "false");
    const j = planned();
    $("order").textContent = PERMS[orderIdx].split("").join(" ") + (hintOn && j >= 0 ? " · " + fill(TX.planned, { n: j + 1 }) : "");
  }

  function mini(ctx, cv, ps, dim) {
    const s = 10;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, cv.width, cv.height);
    ps.forEach((p, i) => {
      const cs = E.cellsOf(p, 0, 0, 0);
      const minx = Math.min(...cs.map(c => c[0])), maxx = Math.max(...cs.map(c => c[0]));
      const miny = Math.min(...cs.map(c => c[1]));
      const ox = (cv.width - (maxx - minx + 1) * s) / 2;
      ctx.globalAlpha = dim ? .35 : 1; ctx.fillStyle = col(p);
      for (const [x, y] of cs) ctx.fillRect(ox + (x - minx) * s + 1, 6 + i * 42 + (y - miny) * s + 1, s - 2, s - 2);
      ctx.globalAlpha = 1;
    });
  }

  function size() {
    const narrow = window.innerWidth <= 760;
    const byW = Math.floor(Math.min(window.innerWidth - (narrow ? 120 : 520), 300) / 10);
    const byH = Math.floor((window.innerHeight - (narrow ? 360 : 160)) / VROWS);
    CS = Math.max(12, Math.min(26, byW, byH));
  }

  $("card").addEventListener("change", e => { loadCard(+e.target.value); deal(); });
  $("deal").addEventListener("click", () => deal());
  $("retry").addEventListener("click", () => deal(orderIdx));
  $("undo").addEventListener("click", undo);
  $("hint").addEventListener("click", () => { hintOn = !hintOn; draw(); });
  for (const b of $("pad").querySelectorAll("button")) b.addEventListener("click", () => act(b.dataset.a));
  const KEYS = { ArrowLeft: "left", ArrowRight: "right", ArrowDown: "soft", ArrowUp: "cw", x: "cw", X: "cw", z: "ccw", Z: "ccw", " ": "hard", c: "hold", C: "hold", Shift: "hold" };
  document.addEventListener("keydown", e => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.target && e.target.tagName === "SELECT") return;
    if (e.key === "Backspace") { e.preventDefault(); undo(); return; }
    if (e.key === "r" || e.key === "R") { deal(orderIdx); return; }
    if (e.key === "n" || e.key === "N") { deal(); return; }
    const a = KEYS[e.key]; if (!a) return;
    e.preventDefault();
    if ((a === "hard" || a === "hold") && e.repeat) return;
    act(a);
  });
  window.addEventListener("resize", () => { size(); draw(); });

  // test hook: play a listed ending's build through the same engine (used by the page check, never by a player)
  globalThis.__drill = { get state() { return st; }, card: () => card, deal, act, PERMS, targets: () => targets };

  size();
  const h = /^#c(\d+)$/.exec(location.hash);
  const k0 = h && +h[1] < DATA.cards.length ? +h[1] : 0;
  $("card").value = String(k0);
  loadCard(k0);
  deal();
})();
