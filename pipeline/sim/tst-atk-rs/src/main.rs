//! Expected-attack counter for the TST opener ranking 「頭三巡期望攻擊」 (pilot; CONSTRUCTED, quarantined like the rest).
//!
//! Per live `rows|left` line (tst-tsd's input) and each of the 5040 bag-3 dealt orders (start state = tst2bag-tp's `pc_rate`,
//! `start(left, b)`), the attack of the bag-3 locks after the TST. The TST itself is 6 (b2b 0 -> state b2b 0, combo 0 after it;
//! no earlier clear, so b2b was -1 and combo -1 before it). Three values per order:
//!   pc    a bag-3 Perfect Clear exists (pc_solver_rs::solver::check, frames <= 5, 2M nodes): the largest attack over every PC plan of
//!         every frame (exhaustive max search, PCNODES per order); if that search runs out the check's own first plan is used and `u` counts it
//!   clean no PC: best attack with ALL dealt pieces placed except at most one left in hold and a CLEAN final board
//!   free  no PC: the same without the final-board constraint (frame MAX_ROWS = 8)
//! Clean board: height <= 4 and no covered hole (an empty cell under a filled one), except that the covered cells may all lie inside one
//! T placement the engine credits as a FULL spin (oracle_rs::reach spin code 2) clearing 2 or 3 rows (an open TSD/TST slot).
//! Attack per lock = oracle-rs Engine::lock: combo += 1 on a clear else -1; b2b += 1 on a spin or >= 4 lines, else -1 (on a clear);
//! garbage_calc(max(b2b,0), max(combo,0), lines, spin, chaining = true), floor; a Perfect Clear adds floor(10 * 1).
//! Rule set = a corpus replay's options over oracle-source.ts TL_DEFAULTS: b2bchaining true, allclears true, allclear_garbage 10,
//! allclear_b2b 0, garbagemultiplier 1, spinbonuses T-spins, combotable multiplier, no garbage.
//! Search: memoised branch and bound; value = best future attack from (board, b2b, combo, cur, hold, remaining dealt suffix); the memo
//! is shared by every order of a line. Upper bound = a relaxation that ignores geometry but keeps the piece counts (T, I) and the
//! line budget floor((cells + 4 pieces)/10) (admissible). Every reported best plan is extracted and replayed by separate code
//! (hold rule, placements, clears, a fresh reach query for the spin, literal engine b2b/combo logic, the final-board condition).
//! Env: JOBS (threads, 4), NO180=1, NODES (per line and mode, 30M), PCNODES (per order, 2M), MODES (subset of "cf", both).
//! Output per line: JSON {"line","p5","a","pc_sum","fail_sum","free_sum","u",...}; `a` = 3 chars per order [pc][clean][free],
//! each 0-9a-zA-Z (attack 0..61), '-' not applicable, '.' undecided, '!' no plan (clean infeasible).
use std::collections::HashMap;
use std::io::{BufRead, Write};
use std::sync::{atomic::{AtomicUsize, Ordering}, Arc};

use oracle_rs::engine::{garbage_calc, Spin};
use oracle_rs::reach;
use pc_solver_rs::solver::{apply, check, filled, frames, placements, Budget, Gen, Memo, Pl, Verdict, FxBuild, MAX_ROWS, NONE, W};
use pc_solver_rs::srs::PIECES;

const T_SYM: usize = 5; // "ijlostz"
const T: u8 = b'T';
const I: u8 = b'I';
const NEG: i32 = -1000;
const FREE_H: i32 = MAX_ROWS as i32;

fn no180() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("NO180").map(|v| v == "1").unwrap_or(false)) }
fn gen() -> Gen { if no180() { Gen::EngineNo180 } else { Gen::Engine } }

// ───────────────────────── attack ─────────────────────────
/// (attack, b2b', combo') for one lock; b2b / combo as the engine's raw counters (-1 = none).
fn lock_attack(b2b: i32, combo: i32, lines: i32, spin: u8, pc: bool) -> (i32, i32, i32) {
    let (mut b2b, mut combo) = (b2b, combo);
    if lines > 0 {
        combo += 1;
        if spin > 0 || lines >= 4 { b2b += 1; } else { b2b = -1; }
    } else { combo = -1; }
    let sp = match spin { 0 => Spin::None, 1 => Spin::Mini, _ => Spin::Normal };
    let g = garbage_calc(b2b.max(0) as f64, combo.max(0) as f64, lines as f64, sp, true);
    let mut a = if g > 0.0 { g.floor() as i32 } else { 0 };
    if pc { a += 10; }
    (a, b2b, combo)
}

/// Relaxation: best attack from `m` more locks, `l` more lines, `t`/`i` pieces able to spin / make a quad, ignoring geometry.
#[derive(Default)]
struct UbT { m: HashMap<u64, i32, FxBuild> }
impl UbT {
    fn relax(&mut self, m: usize, l: usize, t: usize, i: usize, b2b: i32, combo: i32) -> i32 {
        if m == 0 { return 0; }
        let b2b = b2b.min(14); let combo = combo.min(14);
        let key = (m as u64) | (l as u64) << 4 | (t as u64) << 8 | (i as u64) << 10 | ((b2b + 1) as u64) << 12 | ((combo + 1) as u64) << 17;
        if let Some(&v) = self.m.get(&key) { return v; }
        let o = m - t - i; // pieces that are neither T nor I
        let mut best = 0;
        let mut go = |this: &mut Self, lines: usize, spin: u8, nt: usize, ni: usize, best: &mut i32| {
            if lines > l { return; }
            let (a, nb, nc) = lock_attack(b2b, combo, lines as i32, spin, false);
            let v = a + this.relax(m - 1, l - lines, nt, ni, nb, nc);
            if v > *best { *best = v; }
        };
        if t > 0 {
            go(self, 0, 0, t - 1, i, &mut best);
            for ln in 1..=3 { go(self, ln, 0, t - 1, i, &mut best); go(self, ln, 2, t - 1, i, &mut best); if ln <= 2 { go(self, ln, 1, t - 1, i, &mut best); } }
        }
        if i > 0 { for ln in 0..=4 { go(self, ln, 0, t, i - 1, &mut best); } }
        if o > 0 { for ln in 0..=3 { go(self, ln, 0, t, i, &mut best); } }
        self.m.insert(key, best);
        best
    }
}

// ───────────────────────── reach cache ─────────────────────────
#[derive(Default)]
struct ReachCache { m: HashMap<u128, Vec<([u16; 4], u8)>, FxBuild>, clean: HashMap<u128, bool, FxBuild> }
fn occ_of(rows: &[u16]) -> u128 { let mut occ = 0u128; for (y, &r) in rows.iter().enumerate() { occ |= ((r & 0x3ff) as u128) << (10 * y); } occ }
fn t_found(rows: &[u16]) -> Vec<([u16; 4], u8)> {
    let occ = occ_of(rows);
    let mut b = [[false; 10]; 40];
    for k in 0..120 { if occ >> k & 1 == 1 { b[k / 10][k % 10] = true; } }
    let mut v: Vec<([u16; 4], u8)> = Vec::new();
    for f in reach::search(&b, T_SYM, (3.0, 22.04, 0), no180()) {
        let mut c = f.cells; c.sort();
        match v.iter_mut().find(|e| e.0 == c) { Some(e) => e.1 = e.1.max(f.spin), None => v.push((c, f.spin)) }
    }
    v.sort(); v
}
impl ReachCache {
    fn found(&mut self, rows: &[u16]) -> &Vec<([u16; 4], u8)> {
        assert!(rows.len() <= 12);
        let occ = occ_of(rows);
        if self.m.len() > 300_000 { self.m.clear(); }
        self.m.entry(occ).or_insert_with(|| t_found(rows))
    }
    /// best spin code (0 none, 1 mini, 2 full) a T placed at `cells` is credited by some arrival.
    fn spin_of(&mut self, rows: &[u16], cells: &[u8; 4]) -> u8 {
        let mut c = [cells[0] as u16, cells[1] as u16, cells[2] as u16, cells[3] as u16]; c.sort();
        let f = self.found(rows);
        match f.binary_search_by(|e| e.0.cmp(&c)) { Ok(k) => f[k].1, Err(_) => 0 }
    }
    fn is_clean(&mut self, rows: &[u16]) -> bool {
        let occ = occ_of(rows);
        if let Some(&c) = self.clean.get(&occ) { return c; }
        let v = clean_with(rows, |r| self.found(r).clone());
        if self.clean.len() > 300_000 { self.clean.clear(); }
        self.clean.insert(occ, v);
        v
    }
}
/// Clean board test; `found` supplies the T placements (cells, spin) on a board.
fn clean_with(rows: &[u16], mut found: impl FnMut(&[u16]) -> Vec<([u16; 4], u8)>) -> bool {
    let mut n = rows.len(); while n > 0 && rows[n - 1] == 0 { n -= 1; }
    if n > 4 { return false; }
    let rows = &rows[..n];
    // covered empty cells (y*10+x): empty, a filled cell above it in its column
    let mut cov: Vec<u16> = vec![];
    for x in 0..10 {
        let top = (0..n).rev().find(|&y| rows[y] >> x & 1 == 1);
        if let Some(top) = top { for y in 0..top { if rows[y] >> x & 1 == 0 { cov.push((y * 10 + x) as u16); } } }
    }
    if cov.is_empty() { return true; }
    for (cells, spin) in found(rows) {
        if spin != 2 { continue; }
        if !cov.iter().all(|c| cells.contains(c)) { continue; }
        // rows the T completes
        let mut full = 0;
        for y in 0..(n + 4).min(12) {
            let mut m = rows.get(y).copied().unwrap_or(0);
            for &c in &cells { if c as usize / 10 == y { m |= 1 << (c % 10); } }
            if m & 0x3ff == 0x3ff { full += 1; }
        }
        if full == 2 || full == 3 { return true; }
    }
    false
}

// ───────────────────────── board ─────────────────────────
#[derive(Clone, Copy)]
struct Bd { r: [u16; 8], n: u8 }
impl Bd {
    fn from(rows: &[u16]) -> Bd { let mut r = [0u16; 8]; let mut n = rows.len(); while n > 0 && rows[n - 1] == 0 { n -= 1; } r[..n].copy_from_slice(&rows[..n]); Bd { r, n: n as u8 } }
    fn s(&self) -> &[u16] { &self.r[..self.n as usize] }
}
/// place `cells` on `bd` in frame `h`, clear rows, trim. Returns (board, lines).
fn place(bd: &Bd, cells: &[u8; 4], h: i32) -> (Bd, i32) {
    let mut t = [0u16; 8];
    t[..bd.n as usize].copy_from_slice(bd.s());
    for &c in cells { t[(c / 10) as usize] |= 1 << (c % 10); }
    let mut out = [0u16; 8]; let mut k = 0; let mut lines = 0;
    for y in 0..h as usize { if t[y] & 0x3ff == 0x3ff { lines += 1; } else { out[k] = t[y]; k += 1; } }
    while k > 0 && out[k - 1] == 0 { k -= 1; }
    (Bd { r: out, n: k as u8 }, lines)
}
fn rows_key(rows: &[u16]) -> u128 {
    let mut k: u128 = rows.len() as u128;
    for (i, &m) in rows.iter().enumerate() { k |= (m as u128 & 0x3ff) << (4 + 10 * i); }
    k
}
fn regions_ok(rows: &[u16], h: i32) -> bool {
    let n = (h * W) as usize;
    let mut empty = [0u8; 160];
    for y in 0..h as usize { let m = rows.get(y).copied().unwrap_or(0); for x in 0..W as usize { empty[y * 10 + x] = if m >> x & 1 != 0 { 0 } else { 1 }; } }
    let mut st: Vec<usize> = Vec::with_capacity(64);
    for s in 0..n {
        if empty[s] == 0 { continue; }
        let mut cnt = 0; empty[s] = 0; st.push(s);
        while let Some(c) = st.pop() {
            cnt += 1; let x = c % 10; let y = c / 10;
            if x > 0 && empty[c - 1] != 0 { empty[c - 1] = 0; st.push(c - 1); }
            if x < 9 && empty[c + 1] != 0 { empty[c + 1] = 0; st.push(c + 1); }
            if y > 0 && empty[c - 10] != 0 { empty[c - 10] = 0; st.push(c - 10); }
            if (y as i32) < h - 1 && empty[c + 10] != 0 { empty[c + 10] = 0; st.push(c + 10); }
        }
        if cnt % 4 != 0 { return false; }
    }
    true
}
#[inline] fn pcode(p: u8) -> u64 { PIECES.iter().position(|&q| q == p).map(|i| i as u64 + 1).unwrap_or(0) }

// ───────────────────────── search ─────────────────────────
#[derive(Clone, Copy, PartialEq)] enum Mode { Free, Clean, Pc }
#[derive(Clone, Copy)] enum Ent { Exact(i32), Ub(i32) }
type Memo2 = HashMap<(u128, u64), Ent, FxBuild>;
struct Child { bd: Bd, h: i32, cur: u8, hold: u8, ptr: usize, gain: i32, b2b: i32, combo: i32, pl: Pl, term: bool }

struct Se<'a> { mode: Mode, seq: &'a [u8], memo: &'a mut Memo2, nodes: i64, ub: &'a mut UbT, rc: &'a mut ReachCache, pcub: bool }

impl Se<'_> {
    #[inline] fn at(&self, i: usize) -> u8 { self.seq.get(i).copied().unwrap_or(NONE) }
    fn counts(&self, cur: u8, hold: u8, ptr: usize) -> (usize, usize, usize) {
        let (mut m, mut t, mut i) = (0, 0, 0);
        let mut add = |p: u8| { if p != NONE { m += 1; if p == T { t += 1; } if p == I { i += 1; } } };
        add(cur); add(hold);
        for k in ptr..self.seq.len() { add(self.seq[k]); }
        (m, t, i)
    }
    fn bound(&mut self, bd: &Bd, cur: u8, hold: u8, ptr: usize, b2b: i32, combo: i32) -> i32 {
        let (m, t, i) = self.counts(cur, hold, ptr);
        let l = ((filled(bd.s()) as usize + 4 * m) / 10).min(15);
        self.ub.relax(m, l, t, i, b2b, combo) + if self.mode == Mode::Pc || self.pcub { 10 } else { 0 }
    }
    fn children(&mut self, bd: &Bd, h: i32, cur: u8, hold: u8, ptr: usize, b2b: i32, combo: i32) -> Vec<Child> {
        let mut opts: [(u8, u8, u8, usize, bool); 2] = [(NONE, NONE, NONE, 0, false); 2];
        let mut no = 0;
        opts[no] = (cur, hold, self.at(ptr), ptr + 1, false); no += 1;
        if hold == NONE { if self.at(ptr) != NONE { opts[no] = (self.at(ptr), cur, self.at(ptr + 1), ptr + 2, true); no += 1; } }
        else if hold != cur { opts[no] = (hold, cur, self.at(ptr), ptr + 1, true); no += 1; }
        let mut out = Vec::with_capacity(64);
        for &(pc, nh, nc, np, held) in &opts[..no] {
            if pc == NONE { continue; }
            let list = placements(gen(), bd.s(), pc, h);
            for cells in list.iter() {
                let (nb, lines) = place(bd, cells, h);
                let spin = if pc == T && lines > 0 { self.rc.spin_of(bd.s(), cells) } else { 0 };
                let empty = nb.n == 0;
                let (a, b1, c1) = lock_attack(b2b, combo, lines, spin, empty);
                let nh_ = if self.mode == Mode::Pc { h - lines } else { h };
                let term = self.mode == Mode::Pc && empty;
                out.push(Child { bd: nb, h: nh_, cur: nc, hold: nh, ptr: np, gain: a, b2b: b1, combo: c1, pl: Pl { piece: pc, cells: *cells, held }, term });
            }
        }
        out
    }
    /// Best future attack (exact when > alpha, else some upper bound <= alpha). NEG = impossible.
    fn val(&mut self, bd: &Bd, h: i32, cur: u8, hold: u8, ptr: usize, b2b: i32, combo: i32, alpha: i32) -> Result<i32, Budget> {
        if cur == NONE {
            return Ok(match self.mode { Mode::Free => 0, Mode::Clean => if self.rc.is_clean(bd.s()) { 0 } else { NEG }, Mode::Pc => NEG });
        }
        if self.mode == Mode::Pc {
            if !regions_ok(bd.s(), h) { return Ok(NEG); }
            let need4 = (h * W - filled(bd.s())) as i64;
            let avail = (self.seq.len() - ptr.min(self.seq.len())) as i64 + 1 + if hold != NONE { 1 } else { 0 };
            if avail * 4 < need4 { return Ok(NEG); }
        }
        let mut suf: u64 = (self.seq.len() - ptr.min(self.seq.len())) as u64;
        for k in ptr..self.seq.len() { suf = suf << 3 | pcode(self.seq[k]); }
        let tag = (cur == NONE) as u64;
        let _ = tag;
        let key = (rows_key(bd.s()) | (h as u128) << 84 | ((b2b + 1) as u128) << 88 | ((combo + 1) as u128) << 93 | (pcode(cur) as u128) << 98 | (pcode(hold) as u128) << 101 | (self.mode as u128) << 104,
                   suf);
        let mut cap = self.bound(bd, cur, hold, ptr, b2b, combo);
        if let Some(&e) = self.memo.get(&key) {
            match e { Ent::Exact(v) => return Ok(v), Ent::Ub(u) => { if u <= alpha { return Ok(u); } cap = cap.min(u); } }
        }
        if cap <= alpha { return Ok(cap); }
        self.nodes -= 1;
        if self.nodes < 0 { return Err(Budget); }
        let mut kids = self.children(bd, h, cur, hold, ptr, b2b, combo);
        kids.sort_by(|a, b| b.gain.cmp(&a.gain).then(a.bd.n.cmp(&b.bd.n)));
        let mut best = alpha; let mut found = false;
        for c in &kids {
            let sub_alpha = best - c.gain;
            let v = if c.term { 0 } else {
                if c.cur == NONE && self.mode == Mode::Pc { continue; }
                let cb = self.bound(&c.bd, c.cur, c.hold, c.ptr, c.b2b, c.combo);
                if c.cur != NONE && cb <= sub_alpha { continue; }
                self.val(&c.bd, c.h, c.cur, c.hold, c.ptr, c.b2b, c.combo, sub_alpha)?
            };
            if v > sub_alpha { best = c.gain + v; found = true; if best >= cap { break; } }
        }
        if found { self.memo.insert(key, Ent::Exact(best)); Ok(best) } else { self.memo.insert(key, Ent::Ub(alpha)); Ok(alpha) }
    }
    /// A plan achieving exactly `total` from the state (the value must have been computed). None = could not rebuild.
    fn extract(&mut self, bd0: &Bd, h0: i32, cur0: u8, hold0: u8, b2b0: i32, combo0: i32, total: i32) -> Result<Option<Vec<Pl>>, Budget> {
        let (mut bd, mut h, mut cur, mut hold, mut ptr, mut b2b, mut combo, mut rem) = (*bd0, h0, cur0, hold0, 0usize, b2b0, combo0, total);
        let mut plan = vec![];
        loop {
            if cur == NONE { return Ok(if rem == 0 { Some(plan) } else { None }); }
            let kids = self.children(&bd, h, cur, hold, ptr, b2b, combo);
            let mut pick = None;
            for c in kids {
                if c.gain > rem { continue; }
                let need = rem - c.gain;
                let ok = if c.term { need == 0 } else if c.cur == NONE && self.mode == Mode::Pc { false } else {
                    let v = self.val(&c.bd, c.h, c.cur, c.hold, c.ptr, c.b2b, c.combo, need - 1)?;
                    v == need
                };
                if ok { pick = Some(c); break; }
            }
            let Some(c) = pick else { return Ok(None); };
            plan.push(c.pl);
            rem -= c.gain;
            if c.term { return Ok(if rem == 0 { Some(plan) } else { None }); }
            bd = c.bd; h = c.h; cur = c.cur; hold = c.hold; ptr = c.ptr; b2b = c.b2b; combo = c.combo;
        }
    }
}


// ───────────────────────── beam (clean / free) ─────────────────────────
struct BS { bd: Bd, cur: u8, hold: u8, ptr: usize, b2b: i32, combo: i32, gain: i32, score: i32, plan: Vec<Pl> }
fn holes_h(rows: &[u16]) -> (i32, i32) {
    let n = rows.len() as i32; let mut holes = 0;
    for x in 0..10 { if let Some(top) = (0..rows.len()).rev().find(|&y| rows[y] >> x & 1 == 1) { for y in 0..top { if rows[y] >> x & 1 == 0 { holes += 1; } } } }
    (holes, n)
}
/// Lower bound of the best attack placing every dealt piece (hold may keep one) under `mode`'s terminal rule. None = no terminal found.
fn beam(mode: Mode, bd0: &Bd, cur: u8, hold: u8, seq: &[u8], w: usize, ub: &mut UbT, rc: &mut ReachCache) -> Option<(i32, Vec<Pl>)> {
    let mut memo = Memo2::default();
    let mut se = Se { mode, seq, memo: &mut memo, nodes: i64::MAX, ub, rc, pcub: false };
    let mut cur_layer = vec![BS { bd: *bd0, cur, hold, ptr: 0, b2b: 0, combo: 0, gain: 0, score: 0, plan: vec![] }];
    let mut best: Option<(i32, Vec<Pl>)> = None;
    for _ in 0..9 {
        let mut next: HashMap<(u128, u64), BS, FxBuild> = HashMap::default();
        for s in &cur_layer {
            for c in se.children(&s.bd, FREE_H, s.cur, s.hold, s.ptr, s.b2b, s.combo) {
                let gain = s.gain + c.gain;
                if c.cur == NONE {
                    if mode == Mode::Clean && !se.rc.is_clean(c.bd.s()) { continue; }
                    if best.as_ref().map_or(true, |b| gain > b.0) { let mut pl = s.plan.clone(); pl.push(c.pl); best = Some((gain, pl)); }
                    continue;
                }
                let (holes, hgt) = holes_h(c.bd.s());
                let pen = if mode == Mode::Clean {
                    let hp = if holes > 0 && hgt <= 4 && se.rc.is_clean(c.bd.s()) { 0 } else { holes * 3 };
                    hp + (hgt - 4).max(0) * 4
                } else { hgt };
                let score = gain * 8 - pen;
                let key = (rows_key(c.bd.s()) | ((c.b2b + 1) as u128) << 84 | ((c.combo + 1) as u128) << 90 | (pcode(c.cur) as u128) << 96 | (pcode(c.hold) as u128) << 99 | (c.ptr as u128) << 102, 0u64);
                if next.get(&key).map_or(true, |o| gain > o.gain) {
                    let mut pl = s.plan.clone(); pl.push(c.pl);
                    next.insert(key, BS { bd: c.bd, cur: c.cur, hold: c.hold, ptr: c.ptr, b2b: c.b2b, combo: c.combo, gain, score, plan: pl });
                }
            }
        }
        if next.is_empty() { break; }
        let mut v: Vec<BS> = next.into_values().collect();
        v.sort_by(|a, b| b.score.cmp(&a.score).then(a.gain.cmp(&b.gain).reverse()).then(a.plan.len().cmp(&b.plan.len())));
        v.truncate(w);
        cur_layer = v;
    }
    best
}

// ───────────────────────── independent replay ─────────────────────────
/// Replays `plan` from the start state with separate code: hold rule, listed placements, row clears by `apply`, a fresh reach query for
/// the T spin, the engine's literal b2b / combo bookkeeping, the end condition. Returns the attack (bag 3 only) or None.
fn replay(rows0: &[u16], h0: i32, cur0: u8, hold0: u8, seq: &[u8], plan: &[Pl], mode: Mode) -> Option<i32> {
    let at = |i: usize| seq.get(i).copied().unwrap_or(NONE);
    let (mut cur, mut hold, mut ptr) = (cur0, hold0, 0usize);
    let (mut rows, mut h) = (rows0.to_vec(), h0);
    let (mut b2b, mut combo) = (0f64, 0f64);
    let mut total = 0i32; let mut tmp = Vec::new();
    for (i, p) in plan.iter().enumerate() {
        if cur == NONE { return None; }
        if p.held {
            if hold == NONE { if p.piece != at(ptr) { return None; } hold = cur; cur = at(ptr + 1); ptr += 2; }
            else { if p.piece != hold { return None; } hold = cur; cur = at(ptr); ptr += 1; }
        } else { if p.piece != cur { return None; } cur = at(ptr); ptr += 1; }
        let legal = pc_solver_rs::engine_gen::engine_placements_with(&rows, p.piece, h as usize, no180());
        let mut cs = [p.cells[0] as u16, p.cells[1] as u16, p.cells[2] as u16, p.cells[3] as u16]; cs.sort();
        if !legal.iter().any(|l| { let mut l = l.clone(); l.sort(); l == cs }) { return None; }
        let ah = apply(&rows, &p.cells, h, &mut tmp);
        let lines = (h - ah) as f64;
        let mut spin = Spin::None;
        if p.piece == T && lines > 0.0 {
            let mut padded = rows.clone(); while padded.len() < 4 { padded.push(0); }
            let f = t_found(&padded);
            match f.iter().find(|e| e.0 == cs) { Some(e) => spin = match e.1 { 0 => Spin::None, 1 => Spin::Mini, _ => Spin::Normal }, None => {} }
        }
        let empty = tmp.is_empty();
        let mut broke = true;
        if lines > 0.0 {
            combo += 1.0;
            if spin != Spin::None || lines >= 4.0 { b2b += 1.0; broke = false; }
            if broke { b2b = -1.0; }
        } else { combo = -1.0; }
        let g = garbage_calc(b2b.max(0.0), combo.max(0.0), lines, spin, true);
        let mut a = if g > 0.0 { g.floor() as i32 } else { 0 };
        if empty { a += 10; }
        total += a;
        rows = tmp.clone(); h = if mode == Mode::Pc { ah } else { h };
        if mode == Mode::Pc && i + 1 == plan.len() { return if empty { Some(total) } else { None }; }
    }
    match mode {
        Mode::Pc => None,
        Mode::Free => if cur == NONE { Some(total) } else { None },
        Mode::Clean => if cur == NONE && clean_with(&rows, |r| { let mut p = r.to_vec(); while p.len() < 4 { p.push(0); } t_found(&p) }) { Some(total) } else { None },
    }
}

fn start(left: &[u8], b: &[u8]) -> (u8, u8, Vec<u8>) {
    match left.len() {
        0 => (b[0], NONE, b[1..].to_vec()), 1 => (left[0], NONE, b.to_vec()), 2 => (left[0], left[1], b.to_vec()),
        _ => { let mut s = left[2..].to_vec(); s.extend(b); (left[0], left[1], s) }
    }
}
fn perms() -> Vec<Vec<u8>> {
    let mut out = vec![];
    fn r(p: &mut Vec<u8>, rest: &mut Vec<u8>, out: &mut Vec<Vec<u8>>) {
        if rest.is_empty() { out.push(p.clone()); return; }
        for i in 0..rest.len() { let c = rest.remove(i); p.push(c); r(p, rest, out); p.pop(); rest.insert(i, c); }
    }
    r(&mut vec![], &mut b"IOTSZJL".to_vec(), &mut out); out
}
fn ch(v: i32) -> char {
    match v { 0..=9 => (b'0' + v as u8) as char, 10..=35 => (b'a' + (v - 10) as u8) as char, 36..=61 => (b'A' + (v - 36) as u8) as char, _ => '?' }
}

const RULES: &str = "oracle-rs Engine::lock: combo+=1 on a clear else -1; b2b+=1 on a spin or >=4 lines else -1 (clear only); garbage_calc(max(b2b,0),max(combo,0),lines,spin,chaining=true) floored; Perfect Clear +10 (allclear_garbage 10, allclear_b2b 0); gmult 1; no garbage; spin = best engine arrival credit of a T placement (reach::search); after the TST b2b=0 combo=0 (TST itself 6, not counted); clean = height<=4, no covered hole except cells inside one engine-full T-spin placement clearing 2-3 rows; all dealt pieces placed except at most one left in hold. clean/free values are a LOWER BOUND from a per-order beam search (width BEAM, env, default 32; ranked by 8*attack minus covered holes/height penalty); an order with no clean terminal found is counted in u_clean with attack 0. PC values are the exhaustive max over plans within PCNODES nodes per order (default 500); an order that hits the cap takes the best plan found so far and counts in u_pc. Defaults BEAM=32, PCNODES=500 (recorded in the output as beam, pcnodes).";

struct Cfg { beam: usize, nodes: i64, pcnodes: i64, do_clean: bool, do_free: bool }

fn run(l: &str, ps: &[Vec<u8>], cfg: &Cfg, rc: &mut ReachCache, ub: &mut UbT) -> String {
    let mut it = l.split('|');
    let rows: Vec<u16> = it.next().unwrap().split(',').filter(|s| !s.is_empty()).map(|s| s.parse().unwrap()).collect();
    let left: Vec<u8> = it.next().unwrap_or("").bytes().collect();
    assert_eq!(filled(&rows), 26 - 4 * left.len() as i32, "residue parity for {l}");
    let t0 = std::time::Instant::now();
    let bd0 = Bd::from(&rows);
    let mut a = String::with_capacity(ps.len() * 3);
    let (mut p5, mut u, mut bad, mut n_noclean) = (0, 0, 0, 0);
    let (mut u_pc, mut u_clean, mut u_free) = (0, 0, 0);
    let (mut pc_sum, mut fail_sum, mut free_sum) = (0i64, 0i64, 0i64);
    let mut memo_c: Memo2 = HashMap::default(); let mut memo_f: Memo2 = HashMap::default();
    let (mut nodes_c, mut nodes_f) = (cfg.nodes, cfg.nodes);
    let mut nodes_used = 0i64; let (mut t_clean, mut t_free, mut t_pc) = (0f64, 0f64, 0f64);
    let fr = frames(&rows, 5);
    for b in ps {
        let (c, h, s) = start(&left, b);
        let verdict = check(&rows, c, h, &s, 0, &mut Memo::default(), 5, 2_000_000, gen());
        let (mut pcv, mut clv, mut frv) = ('-', '-', '-');
        match verdict {
            Verdict::Ok { h: hh, plan } => {
                p5 += 1; let tp = std::time::Instant::now();
                // exhaustive max over every frame; the check's own plan is the fallback
                let mut best = NEG; let mut best_plan: Option<(Vec<Pl>, i32)> = None; let mut gave_up = false;
                let mut memo_p: Memo2 = HashMap::default();
                let mut left_nodes = cfg.pcnodes;
                for &fh in &fr {
                    let mut se = Se { mode: Mode::Pc, seq: &s, memo: &mut memo_p, nodes: left_nodes, ub, rc, pcub: true };
                    match se.val(&bd0, fh, c, h, 0, 0, 0, best.max(-1)) {
                        Ok(v) if v > best.max(-1) => {
                            match se.extract(&bd0, fh, c, h, 0, 0, v) { Ok(Some(pl)) => { best = v; best_plan = Some((pl, fh)); } _ => gave_up = true }
                        }
                        Ok(_) => {}
                        Err(_) => gave_up = true,
                    }
                    left_nodes = se.nodes.max(1);
                    nodes_used += cfg.pcnodes - left_nodes.min(cfg.pcnodes);
                }
                let (pl, fh, claimed) = match (best_plan, gave_up) {
                    (Some((pl, fh)), false) => (pl, fh, best),
                    (Some((pl, fh)), true) => { u += 1; u_pc += 1; (pl, fh, best) }
                    _ => {
                        u += 1; u_pc += 1;
                        // fallback: the check's plan, its attack from the replay itself
                        let r = replay(&rows, hh, c, h, &s, &plan, Mode::Pc);
                        match r { Some(v) => (plan, hh, v), None => { bad += 1; (Vec::new(), hh, 0) } }
                    }
                };
                match replay(&rows, fh, c, h, &s, &pl, Mode::Pc) {
                    Some(v) if v == claimed => { pc_sum += v as i64; pcv = ch(v); }
                    _ => { bad += 1; }
                }
                t_pc += tp.elapsed().as_secs_f64();
                if cfg.beam > 0 && cfg.do_free {
                    let tb = std::time::Instant::now();
                    if let Some((v, pl)) = beam(Mode::Free, &bd0, c, h, &s, cfg.beam, ub, rc) {
                        if replay(&rows, FREE_H, c, h, &s, &pl, Mode::Free) == Some(v) { frv = ch(v.max(val_of(pcv) )); } else { bad += 1; }
                    }
                    t_free += tb.elapsed().as_secs_f64();
                    if frv == '-' { frv = pcv; }
                    free_sum += val_of(frv) as i64;
                }
            }
            v => {
                let pcub = matches!(v, Verdict::Short);
                if pcub { u += 1; u_pc += 1; }
                for (mode, on) in [(Mode::Clean, cfg.do_clean), (Mode::Free, cfg.do_free)] {
                    if !on { continue; }
                    if cfg.beam > 0 {
                        let tb = std::time::Instant::now();
                        let r = beam(mode, &bd0, c, h, &s, cfg.beam, ub, rc);
                        let dt = tb.elapsed().as_secs_f64();
                        if mode == Mode::Clean { t_clean += dt } else { t_free += dt }
                        let cell = match r {
                            Some((v, pl)) => match replay(&rows, FREE_H, c, h, &s, &pl, mode) { Some(x) if x == v => ch(v), _ => { bad += 1; '?' } },
                            None => '.',
                        };
                        if mode == Mode::Clean { clv = cell; if cell == '.' { u_clean += 1; u += 1; } else if cell != '?' { fail_sum += val_of(cell) as i64; } }
                        else { frv = cell; if cell == '.' { u_free += 1; u += 1; } else if cell != '?' { free_sum += val_of(cell) as i64; } }
                        if mode == Mode::Free && cfg.do_clean {
                            // free >= clean per order (a clean finish is also a free one)
                            let (cv, fv) = (val_of(clv), val_of(frv));
                            if cv > fv && clv != '?' && clv != '.' { free_sum += (cv - fv) as i64; frv = clv; }
                        }
                        continue;
                    }
                    let (memo, nodes) = if mode == Mode::Clean { (&mut memo_c, &mut nodes_c) } else { (&mut memo_f, &mut nodes_f) };
                    if *nodes <= 0 { if mode == Mode::Clean { clv = '.'; u_clean += 1; } else { frv = '.'; u_free += 1; } continue; }
                    let mut se = Se { mode, seq: &s, memo, nodes: *nodes, ub, rc, pcub };
                    let r = se.val(&bd0, FREE_H, c, h, 0, 0, 0, -1);
                    let (res, plan) = match r {
                        Ok(v) if v >= 0 => (Some(v), se.extract(&bd0, FREE_H, c, h, 0, 0, v).ok().flatten()),
                        Ok(_) => (None, None),
                        Err(_) => { *nodes = 0; se.nodes = 0; if mode == Mode::Clean { clv = '.'; u_clean += 1; } else { frv = '.'; u_free += 1; } continue; }
                    };
                    nodes_used += *nodes - se.nodes;
                    *nodes = se.nodes;
                    let cell = match (res, plan) {
                        (Some(v), Some(pl)) => match replay(&rows, FREE_H, c, h, &s, &pl, mode) { Some(r) if r == v => ch(v), _ => { bad += 1; '?' } },
                        (Some(_), None) => { bad += 1; '?' }
                        (None, _) => '!',
                    };
                    if mode == Mode::Clean { clv = cell; if cell == '!' { n_noclean += 1; } else if cell != '?' { fail_sum += val_of(cell) as i64; } }
                    else { frv = cell; if cell != '?' && cell != '!' { free_sum += val_of(cell) as i64; } }
                }
            }
        }
        a.push(pcv); a.push(clv); a.push(frv);
    }
    if cfg.do_free { assert!(free_sum >= pc_sum + fail_sum, "free < pc+clean for {l}"); }
    eprintln!("{l}: {:.2}s [pc {:.2} clean {:.2} free {:.2}] p5={p5} u={u} (pc {u_pc}, clean {u_clean}, free {u_free}) bad={bad} nodes={nodes_used} memo={}+{}", t0.elapsed().as_secs_f64(), t_pc, t_clean, t_free, memo_c.len(), memo_f.len());
    format!("{{\"line\":{:?},\"p5\":{},\"a\":{:?},\"pc_sum\":{},\"fail_sum\":{},\"free_sum\":{},\"n_noclean\":{},\"u\":{},\"u_pc\":{},\"u_clean\":{},\"u_free\":{},\"bad_plans\":{},\"nodes\":{},\"no180\":{},\"beam\":{},\"pcnodes\":{},\"rules\":{:?}}}",
            l, p5, a, pc_sum, fail_sum, free_sum, n_noclean, u, u_pc, u_clean, u_free, bad, nodes_used, no180(), cfg.beam, cfg.pcnodes, RULES)
}
fn val_of(c: char) -> i32 { match c { '0'..='9' => c as i32 - 48, 'a'..='z' => c as i32 - 97 + 10, 'A'..='Z' => c as i32 - 65 + 36, _ => 0 } }

fn main() {
    let nt: usize = std::env::var("JOBS").ok().and_then(|s| s.parse().ok()).unwrap_or(4);
    let envn = |k: &str, d: i64| std::env::var(k).ok().and_then(|s| s.parse().ok()).unwrap_or(d);
    let modes = std::env::var("MODES").unwrap_or_else(|_| "cf".into());
    let cfg = Arc::new(Cfg { beam: envn("BEAM", 32) as usize, nodes: envn("NODES", 30_000_000), pcnodes: envn("PCNODES", 500), do_clean: modes.contains('c'), do_free: modes.contains('f') });
    let lines: Arc<Vec<String>> = Arc::new(std::io::stdin().lock().lines().map(|l| l.unwrap()).filter(|l| !l.is_empty()).collect());
    let ps = Arc::new(perms()); let next = Arc::new(AtomicUsize::new(0));
    let (tx, rx) = std::sync::mpsc::channel();
    for _ in 0..nt {
        let (ps, lines, next, tx, cfg) = (ps.clone(), lines.clone(), next.clone(), tx.clone(), cfg.clone());
        std::thread::Builder::new().stack_size(64 << 20).spawn(move || {
            let mut rc = ReachCache::default(); let mut ub = UbT::default();
            loop {
                let i = next.fetch_add(1, Ordering::SeqCst); if i >= lines.len() { break; }
                tx.send(run(&lines[i], &ps, &cfg, &mut rc, &mut ub)).unwrap();
            }
        }).unwrap();
    }
    drop(tx);
    let so = std::io::stdout(); let mut so = so.lock();
    for s in rx { writeln!(so, "{}", s).unwrap(); so.flush().unwrap(); }
}
