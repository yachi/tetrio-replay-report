/* pc6-openers.html: step a worked bag-2 + Perfect Clear example, piece by piece.
   Reads the JSON island #p6-ex; builds nodes only (never an HTML string sink). Constructed examples, in no count. */
(function () {
  "use strict";
  var isl = document.getElementById("p6-ex");
  if (!isl) return;
  var D = JSON.parse(isl.textContent), T = D.t, COL = D.col, NS = "http://www.w3.org/2000/svg";
  var CS = 16, W = 10, H = 6;

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  }
  function sv(tag, attrs) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  }

  /* rows: bottom first, each an object x -> kind */
  function frames(b, ex) {
    var rows = [], i;
    for (i = 0; i < H; i++) rows.push({});
    b.b1.forEach(function (p) {
      p[1].forEach(function (c) { rows[Math.floor(c / 10)][c % 10] = p[0]; });
    });
    var hold = b.h, atk = 0, out = [];
    function snap(rs, hl, cap, nw, cur) {
      out.push({ rows: rs.map(function (r) { var o = {}; for (var k in r) o[k] = r[k]; return o; }),
                 hold: hl, cap: cap, nw: nw || [], cur: cur, atk: atk });
    }
    snap(rows, hold, T.step_b1, [], -1);
    ex.st.forEach(function (s, d) {
      var deal = s[0], act = s[1], kind = s[2], cells = s[3], lines = s[4], spin = s[5], a = s[6];
      var bag = (d < 7 ? T.bag2 : T.bag3) + " · ";
      if (act === "h") { hold = deal; snap(rows, hold, bag + deal + " " + T.step_hold, [], d); return; }
      if (act === "s") { hold = deal; }
      var nw = [];
      cells.forEach(function (c) { var y = Math.floor(c / 10), x = c % 10; rows[y][x] = kind; nw.push([x, y]); });
      atk += a;
      var cap = bag + (act === "s" ? T.step_swap : T.step_place) + " " + kind;
      if (spin) cap += " · " + (spin === 2 ? T.spin_full : T.spin_mini);
      if (lines) cap += " · " + T.step_clear + " " + lines + " " + T.lines;
      if (a) cap += " · +" + a;
      snap(rows, hold, cap, nw, d);
      if (lines) out[out.length - 1].clr = 1;
      if (lines) rows = rows.filter(function (r) { return Object.keys(r).length < W; });
    });
    out.push({ rows: [], hold: hold, cap: T.step_pc + " · " + T.hud_atk + " " + atk, nw: [], cur: ex.st.length, atk: atk });
    return out;
  }

  function board(f) {
    var g = sv("svg", { width: W * CS, height: H * CS, viewBox: "0 0 " + W * CS + " " + H * CS, role: "img", "class": "p6-bd",
                        "aria-label": T.board_l + " · " + f.cap });
    g.appendChild(sv("rect", { x: 0, y: 0, width: W * CS, height: H * CS, fill: "none", stroke: "#8a8f9c", "stroke-opacity": ".4" }));
    var isNew = {};
    f.nw.forEach(function (p) { isNew[p[0] + "," + p[1]] = 1; });
    f.rows.forEach(function (r, y) {
      for (var k in r) {
        var x = +k, at = { x: x * CS + 1, y: (H - 1 - y) * CS + 1, width: CS - 2, height: CS - 2, rx: 2, fill: COL[r[k]] || "#8a8f9c" };
        if (isNew[x + "," + y]) { at.stroke = "currentColor"; at["stroke-width"] = 2; }
        g.appendChild(sv("rect", at));
      }
      if (f.clr && Object.keys(r).length >= W)
        g.appendChild(sv("rect", { x: 0, y: (H - 1 - y) * CS, width: W * CS, height: CS, fill: "#ffffff", "fill-opacity": ".35" }));
    });
    return g;
  }

  function player(host, b, ex) {
    while (host.firstChild) host.removeChild(host.firstChild);
    var fs = frames(b, ex), i = 0;
    var hud = el("div", { "class": "p6-hud" });
    var hold = el("span"), hk = el("b"), seq = el("span", { "class": "p6-seq" }), atk = el("span");
    hud.appendChild(hold); hud.appendChild(el("span", {}, T.hud_seq + " ")); hud.appendChild(seq); hud.appendChild(atk);
    var sp = [];
    ex.s.split("").forEach(function (k, j) {
      if (j === 7) seq.appendChild(el("span", { "class": "sep", "aria-hidden": "true" }, "|"));
      var s = el("span", {}, k); s.style.color = COL[k]; seq.appendChild(s); sp.push(s);
    });
    var bw = el("div"), cap = el("div", { "class": "p6-cap", "aria-live": "polite" }), nav = el("div", { "class": "p6-nav" });
    host.appendChild(hud); host.appendChild(bw); host.appendChild(cap); host.appendChild(nav);
    function show() {
      var f = fs[i];
      hold.textContent = T.hud_hold + " ";
      hk.textContent = f.hold || "–"; hk.style.color = f.hold ? COL[f.hold] : ""; hold.appendChild(hk);
      atk.textContent = T.hud_atk + " " + f.atk;
      sp.forEach(function (s, j) {
        var end = f.cur >= ex.st.length;
        s.className = (j === f.cur && !end) ? "cur" : (j < f.cur && j < ex.st.length) ? "done" : (end && j >= ex.st.length) ? "un" : "";
      });
      while (bw.firstChild) bw.removeChild(bw.firstChild);
      bw.appendChild(board(f));
      cap.textContent = (i ? i + "/" + (fs.length - 1) + " · " : "") + f.cap;
    }
    [[T.nav_first, T.nav_first_l, function () { i = 0; }], [T.nav_prev, T.nav_prev_l, function () { if (i) i--; }],
     [T.nav_next, T.nav_next_l, function () { if (i < fs.length - 1) i++; }], [T.nav_last, T.nav_last_l, function () { i = fs.length - 1; }]]
      .forEach(function (n) {
        var bt = el("button", { type: "button", "aria-label": n[1] }, n[0]);
        bt.addEventListener("click", function () { n[2](); show(); });
        nav.appendChild(bt);
      });
    show();
  }

  Array.prototype.forEach.call(document.querySelectorAll("details.p6-ex"), function (det) {
    var b = D.b[det.getAttribute("data-ex")];
    if (!b) return;
    var host = det.querySelector(".p6-pl"), bts = det.querySelectorAll(".p6-tabs button");
    function pick(j) {
      Array.prototype.forEach.call(bts, function (bt) { bt.setAttribute("aria-pressed", String(+bt.getAttribute("data-i") === j)); });
      player(host, b, b.ex[j]);
    }
    Array.prototype.forEach.call(bts, function (bt) {
      if (bt.disabled) return;
      bt.addEventListener("click", function () { pick(+bt.getAttribute("data-i")); });
    });
    det.addEventListener("toggle", function () {
      if (!det.open || host.firstChild) return;
      for (var j = 0; j < b.ex.length; j++) if (!b.ex[j].m) { pick(j); return; }
    });
  });
})();
