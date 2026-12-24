//! MODE=exact: every dealt stream counted, by a forward walk over the tree of streams instead of one DFS per stream.
//!
//! A stream is bag 3 (seven pieces) then the first five of bag 4; there are 5040 x 2520 of them. The walk carries,
//! after each dealt piece, the SET of states a player could be in: (board, held piece, flags, frame). The hold rule is
//! `Ctx::rec`'s: the arriving piece is placed, or (hold empty) held without a placement, or (hold full, a different
//! piece) the held piece is placed and the arriving one held. Boards are interned and their edges (board, piece) ->
//! [(next board, flag bits)] cached, built from the same placements()/apply()/is_full_spin() the DFS uses, so a board
//! met under many streams is expanded once. A category is accepted at the first tree node where some state reaches
//! the empty board with its flags, and counts every stream below that node. Two frames run in one set: frame 5
//! (pc5) and frame 7 (pc7, tsd7, route7); `either` = pc5 or pc7 for the same stream.
use std::collections::HashMap;
use std::rc::Rc;

use pc_solver_rs::solver::{apply, cols_ok, filled, placements, FxBuild, NONE, W};
use pc_solver_rs::srs::PIECES;

use crate::{gen, ReachCache, QUAD, T, TSD};

const EMPTY: u32 = u32::MAX;
pub const PC5: u8 = 1;
pub const PC7: u8 = 2;
pub const TSD7: u8 = 4;
pub const ROUTE7: u8 = 8;
pub const EITHER: u8 = 16;
pub const ALL: u8 = 31;

fn pidx(p: u8) -> u64 { PIECES.iter().position(|&q| q == p).unwrap() as u64 }

pub struct Graph {
    ids: HashMap<u128, u32, FxBuild>,
    boards: Vec<(Vec<u16>, i32)>,
    edges: HashMap<u64, Rc<[(u32, u8)]>, FxBuild>,
    rc: ReachCache,
    live: HashMap<u32, bool, FxBuild>,
}

fn bkey(rows: &[u16], h: i32) -> u128 {
    let mut k = (h as u128) | (rows.len() as u128) << 4;
    for (i, &m) in rows.iter().enumerate() { k |= (m as u128 & 0x3ff) << (8 + 10 * i); }
    k
}

impl Graph {
    pub fn new() -> Self { Graph { ids: HashMap::default(), boards: vec![], edges: HashMap::default(), rc: ReachCache::default(), live: HashMap::default() } }
    pub fn intern(&mut self, rows: &[u16], h: i32) -> u32 {
        let k = bkey(rows, h);
        if let Some(&i) = self.ids.get(&k) { return i; }
        let i = self.boards.len() as u32;
        self.boards.push((rows.to_vec(), h));
        self.ids.insert(k, i);
        i
    }
    pub fn boards(&self) -> usize { self.boards.len() }
    /// Drop the edge, reach and liveness caches when the edge cache passes cap; board ids stay valid.
    pub fn trim(&mut self, cap: usize) { if self.edges.len() > cap { self.edges = HashMap::default(); self.rc = ReachCache::default(); self.live = HashMap::default(); } }
    /// Some sequence of pieces (any kinds, no queue) clears board b: a necessary condition for any PC from it.
    pub fn live(&mut self, b: u32) -> bool {
        if b == EMPTY { return true; }
        if let Some(&v) = self.live.get(&b) { return v; }
        let lim: i32 = std::env::var("LIVE_CELLS").ok().and_then(|v| v.parse().ok()).unwrap_or(16);
        { let (rows, h) = &self.boards[b as usize]; if h * W - filled(rows) > lim { return true; } }
        let mut ok = false;
        'outer: for &p in PIECES.iter() {
            for &(nb, _) in self.edges(b, p).iter() { if self.live(nb) { ok = true; break 'outer; } }
        }
        self.live.insert(b, ok);
        ok
    }
    fn edges(&mut self, b: u32, p: u8) -> Rc<[(u32, u8)]> {
        let k = (b as u64) << 3 | pidx(p);
        if let Some(e) = self.edges.get(&k) { return e.clone(); }
        let (rows, h) = self.boards[b as usize].clone();
        let mut out: Vec<(u32, u8)> = vec![];
        let mut a = Vec::new();
        for cells in placements(gen(), &rows, p, h).iter() {
            let ah = apply(&rows, cells, h, &mut a);
            let mut f = 0u8;
            if h - ah == 4 { f |= QUAD; }
            if p == T && h - ah == 2 && self.rc.is_full_spin(&rows, cells) { f |= TSD; }
            if ah == 0 && a.is_empty() { out.push((EMPTY, f)); }
            else if cols_ok(&a, ah) { let id = self.intern(&a, ah); out.push((id, f)); }
        }
        out.sort(); out.dedup();
        // drop (id, f) when (id, f') with f' a strict superset of f is present
        let keep: Vec<(u32, u8)> = out.iter().copied().filter(|&(id, f)| !out.iter().any(|&(j, g)| j == id && g != f && g & f == f)).collect();
        let e: Rc<[(u32, u8)]> = keep.into();
        self.edges.insert(k, e.clone());
        e
    }
}

// state: board << 8 | hold code (0 none, 1..7) << 3 | flags << 1 | frame (0 = frame 5, 1 = frame 7)
#[inline] fn st(b: u32, hold: u64, f: u8, fr: u64) -> u64 { (b as u64) << 8 | hold << 3 | (f as u64) << 1 | fr }

fn accept(fr: u64, f: u8) -> u8 {
    if fr == 0 { PC5 | EITHER } else {
        let mut c = PC7 | EITHER;
        if f & TSD != 0 { c |= TSD7; if f & QUAD != 0 { c |= ROUTE7; } }
        c
    }
}

/// One dealt piece: the next state set, and the categories some state reached the empty board with.
/// `left` = pieces still to be dealt after this one.
pub fn step(g: &mut Graph, states: &[u64], p: u8, acc: u8, left: i32) -> (Vec<u64>, u8) {
    let pc = pidx(p) + 1;
    let mut found = 0u8;
    let mut out: Vec<u64> = Vec::with_capacity(states.len() * 4);
    let need_fr0 = acc & PC5 == 0;
    let need_fr1 = acc & (PC7 | TSD7 | ROUTE7) != PC7 | TSD7 | ROUTE7;
    let mut push = |g: &Graph, out: &mut Vec<u64>, b: u32, hold: u64, f: u8, fr: u64| {
        if fr == 0 && !need_fr0 { return; }
        if fr == 1 && !need_fr1 { return; }
        let (rows, h) = &g.boards[b as usize];
        let avail = left + if hold != 0 { 1 } else { 0 };
        if avail * 4 < h * W - filled(rows) { return; }
        out.push(st(b, hold, f, fr));
    };
    for &s in states {
        let b = (s >> 8) as u32; let hold = s >> 3 & 7; let f = (s >> 1 & 3) as u8; let fr = s & 1;
        for &(nb, ef) in g.edges(b, p).iter() {
            let nf = f | ef;
            if nb == EMPTY { found |= accept(fr, nf); } else if g.live(nb) { push(g, &mut out, nb, hold, nf, fr); }
        }
        if hold == 0 { push(g, &mut out, b, pc, f, fr); }
        else if hold != pc {
            let hp = PIECES[hold as usize - 1];
            for &(nb, ef) in g.edges(b, hp).iter() {
                let nf = f | ef;
                if nb == EMPTY { found |= accept(fr, nf); } else if g.live(nb) { push(g, &mut out, nb, pc, nf, fr); }
            }
        }
    }
    out.sort_unstable(); out.dedup();
    // dominance: same (board, hold, frame), flags a strict subset of another present -> drop
    let mut res = Vec::with_capacity(out.len());
    let mut i = 0;
    while i < out.len() {
        let base = out[i] & !6; let mut j = i; let mut present = 0u8;
        while j < out.len() && out[j] & !6 == base { present |= 1 << (out[j] >> 1 & 3); j += 1; }
        for k in i..j { let f = (out[k] >> 1 & 3) as u8;
            let dominated = (0..4u8).any(|g| g != f && g & f == f && present >> g & 1 == 1);
            if !dominated { res.push(out[k]); } }
        i = j;
    }
    (res, found)
}

pub fn start(g: &mut Graph, rows: &[u16]) -> Vec<u64> {
    let b5 = g.intern(rows, 5); let b7 = g.intern(rows, 7);
    let mut v = vec![st(b5, 0, 0, 0), st(b7, 0, 0, 1)]; v.sort(); v
}

fn fact(n: u64) -> u64 { (1..=n).product() }
/// Streams below a node at which `d` pieces have been dealt.
pub fn leaves(d: usize) -> u64 { if d <= 7 { fact(7 - d as u64) * 2520 } else { fact(14 - d as u64) / 2 } }

/// Walk the subtree under `prefix` (pieces already dealt, at least one). counts[c] = streams accepting category bit c.
pub fn walk(g: &mut Graph, rows: &[u16], prefix: &[u8], counts: &mut [u64; 5], nodes: &mut u64) {
    let mut states = start(g, rows);
    let mut acc = 0u8;
    for (d, &p) in prefix.iter().enumerate() {
        let (s, f) = step(g, &states, p, acc, 12 - (d as i32 + 1));
        states = s; acc |= f;
    }
    // categories accepted on the prefix count the whole subtree
    for c in 0..5 { if acc >> c & 1 == 1 { counts[c] += leaves(prefix.len()); } }
    let mut seq = prefix.to_vec();
    rec(g, &mut seq, &states, acc, counts, nodes);
}

fn rec(g: &mut Graph, seq: &mut Vec<u8>, states: &[u64], acc: u8, counts: &mut [u64; 5], nodes: &mut u64) {
    let d = seq.len();
    if d == 12 || acc == ALL || states.is_empty() { return; }
    let kids: Vec<u8> = if d < 7 { b"IJLOSTZ".iter().copied().filter(|p| !seq[..d].contains(p)).collect() }
        else { b"IJLOSTZ".iter().copied().filter(|p| !seq[7..].contains(p)).collect() };
    for p in kids {
        *nodes += 1;
        let (s, f) = step(g, states, p, acc, 12 - (d as i32 + 1));
        let newc = f & !acc;
        seq.push(p);
        for c in 0..5 { if newc >> c & 1 == 1 { counts[c] += leaves(d + 1); } }
        if d + 1 == 7 && std::env::var("DEBUG").is_ok() { eprintln!("  d7 {} states {} acc {} boards {} nodes {}", String::from_utf8_lossy(seq), s.len(), acc | f, g.boards(), nodes); }
        rec(g, seq, &s, acc | f, counts, nodes);
        seq.pop();
    }
}

/// One stream's accepted categories (cross-check against the DFS).
pub fn single(g: &mut Graph, rows: &[u16], stream: &[u8]) -> u8 {
    let mut states = start(g, rows); let mut acc = 0u8;
    for (d, &p) in stream.iter().enumerate() {
        let (s, f) = step(g, &states, p, acc, 12 - (d as i32 + 1)); states = s; acc |= f;
        if std::env::var("DEBUG").is_ok() { let n1 = states.iter().filter(|&&x| x & 1 == 1).count(); eprintln!("d{} {} states {} (fr7 {}) acc {} boards {}", d + 1, p as char, states.len(), n1, acc, g.boards()); }
        if states.is_empty() { break; }
    }
    acc
}
#[allow(dead_code)] const _N: u8 = NONE;

// ---------------------------------------------------------------------------------------------------------------
// Bag 4 by memo. After bag 3 (seven dealt) only frame 7 can still accept, and only at the 11th or 12th dealt piece.
// The answer of one state (board, hold, flags) over every way the rest of the stream can go depends only on which
// bag-4 pieces are already dealt, so it is memoised as a bitset over the remaining orders: at `used` (k pieces of
// bag 4 dealt) the remaining 5 - k positions are filled from the 7 - k unused pieces, P(7 - k, 5 - k) orders, indexed
// lexicographically by piece index, so the orders starting with the j-th unused piece are block j. Three bitsets per
// state: pc7, tsd7, route7. A d7 tree node ORs the bitsets of its states.

const NCAT: usize = 3; // 0 pc7, 1 tsd7, 2 route7
fn nord(k: u32) -> usize { let a = 7 - k as usize; let r = 5 - k as usize; (a - r + 1..=a).product::<usize>().max(1) }
fn nw(k: u32) -> usize { (nord(k) + 63) / 64 }

fn cats(f: u8) -> u8 { let mut c = 1; if f & TSD != 0 { c |= 2; if f & QUAD != 0 { c |= 4; } } c }

fn or_block(dst: &mut [u64], off: usize, src: &[u64]) {
    let (q, sh) = (off / 64, off % 64);
    for (i, &w) in src.iter().enumerate() {
        if w == 0 { continue; }
        dst[q + i] |= w << sh;
        if sh > 0 && q + i + 1 < dst.len() { dst[q + i + 1] |= w >> (64 - sh); }
    }
}
fn set_block(dst: &mut [u64], off: usize, len: usize) { for b in off..off + len { dst[b / 64] |= 1 << (b % 64); } }
fn block_full(dst: &[u64], off: usize, len: usize) -> bool { (off..off + len).all(|b| dst[b / 64] >> (b % 64) & 1 == 1) }

pub struct WMemo { m: HashMap<u64, Rc<[u64]>, FxBuild>, pool: std::collections::HashSet<Rc<[u64]>, FxBuild>, zeros: Vec<Rc<[u64]>>, pub calls: u64 }
impl WMemo {
    pub fn new() -> Self { WMemo { m: HashMap::default(), pool: Default::default(), zeros: (0..=5).map(|k| vec![0u64; NCAT * nw(k)].into()).collect(), calls: 0 } }
    pub fn len(&self) -> usize { self.m.len() }
    /// Drop every entry; answers do not change, only recomputation time.
    pub fn clear(&mut self) { self.m = HashMap::default(); self.pool = Default::default(); }
    pub fn distinct(&self) -> usize { self.pool.len() }
}

/// bitsets (NCAT x nw(k) words) of the remaining orders under which state (b, hold, f) reaches a frame-7 PC.
fn w(g: &mut Graph, wm: &mut WMemo, b: u32, hold: u64, f: u8, used: u8) -> Rc<[u64]> {
    let k = used.count_ones();
    if k == 5 { return wm.zeros[5].clone(); }
    let key = (b as u64) << 16 | hold << 13 | (f as u64) << 11 | used as u64;
    if let Some(v) = wm.m.get(&key) { return v.clone(); }
    wm.calls += 1;
    let words = nw(k); let m = nord(k + 1);
    let mut out = vec![0u64; NCAT * words];
    let left = 5 - (k as i32 + 1); // pieces still to deal after this one
    let mut j = 0usize;
    for pi in 0..7u8 {
        if used >> pi & 1 == 1 { continue; }
        let p = PIECES[pi as usize]; let pc = pi as u64 + 1; let nu = used | 1 << pi; let off = j * m; j += 1;
        let mut moves: Vec<(u32, u64, u8)> = vec![]; // (next board or EMPTY, next hold, flags)
        for &(nb, ef) in g.edges(b, p).iter() { moves.push((nb, hold, f | ef)); }
        if hold == 0 { moves.push((b, pc, f)); }
        else if hold != pc { let hp = PIECES[hold as usize - 1]; for &(nb, ef) in g.edges(b, hp).iter() { moves.push((nb, pc, f | ef)); } }
        for (nb, nh, nf) in moves {
            if (0..NCAT).all(|c| block_full(&out[c * words..(c + 1) * words], off, m)) { break; }
            if nb == EMPTY { let cs = cats(nf); for c in 0..NCAT { if cs >> c & 1 == 1 { set_block(&mut out[c * words..(c + 1) * words], off, m); } } continue; }
            if left == 0 { continue; }
            if !g.live(nb) { continue; }
            let (rows, h) = &g.boards[nb as usize];
            let avail = left + if nh != 0 { 1 } else { 0 };
            if avail * 4 < *h * W - filled(rows) { continue; }
            let sub = w(g, wm, nb, nh, nf, nu);
            let sw = nw(k + 1);
            for c in 0..NCAT { or_block(&mut out[c * words..(c + 1) * words], off, &sub[c * sw..(c + 1) * sw]); }
        }
    }
    // Equal bitsets share one allocation (many states reach the same orders).
    let v: Rc<[u64]> = if out.iter().all(|&x| x == 0) { wm.zeros[k as usize].clone() }
        else if let Some(e) = wm.pool.get(&out[..]) { e.clone() }
        else { let e: Rc<[u64]> = out.into(); wm.pool.insert(e.clone()); e };
    wm.m.insert(key, v.clone());
    v
}

/// OR of w over a d7 node's frame-7 states: NCAT x nw(0) words.
pub fn bag4(g: &mut Graph, wm: &mut WMemo, states: &[u64]) -> Vec<u64> {
    let words = nw(0); let mut acc = vec![0u64; NCAT * words];
    let full = nord(0);
    let dbg = std::env::var("DEBUG").is_ok(); let t0 = std::time::Instant::now();
    let n7 = states.iter().filter(|&&s| s & 1 == 1).count(); let mut seen = 0usize;
    for &s in states {
        if s & 1 == 0 { continue; }
        seen += 1;
        if dbg && seen % 20000 == 0 { eprintln!("bag4 {}/{} memo {} calls {} r7 {} {:.0}s", seen, n7, wm.m.len(), wm.calls,
            acc[2 * words..].iter().map(|x| x.count_ones()).sum::<u32>(), t0.elapsed().as_secs_f64()); }
        let b = (s >> 8) as u32; let hold = s >> 3 & 7; let f = (s >> 1 & 3) as u8;
        let v = w(g, wm, b, hold, f, 0);
        for i in 0..acc.len() { acc[i] |= v[i]; }
        if acc[2 * words..].iter().map(|x| x.count_ones() as usize).sum::<usize>() == full { break; }
    }
    acc
}

/// index of a bag-4 prefix (5 pieces) among the 2520, in w's order.
pub fn ord_index(pre: &[u8]) -> usize {
    let mut used = 0u8; let mut idx = 0usize;
    for (k, &p) in pre.iter().enumerate() {
        let pi = pidx(p) as u8;
        let j = (0..pi).filter(|q| used >> q & 1 == 0).count();
        idx += j * nord(k as u32 + 1);
        used |= 1 << pi;
    }
    idx
}

/// MODE=exact with W=1: forward over bag 3, the memo over bag 4. counts as walk().
pub fn walk_w(g: &mut Graph, wm: &mut WMemo, rows: &[u16], prefix: &[u8], counts: &mut [u64; 5], nodes: &mut u64) {
    let mut states = start(g, rows);
    let mut acc = 0u8;
    for (d, &p) in prefix.iter().enumerate() {
        let (s, f) = step(g, &states, p, acc, 12 - (d as i32 + 1));
        states = s; acc |= f;
    }
    for c in 0..5 { if acc >> c & 1 == 1 { counts[c] += leaves(prefix.len()); } }
    let mut seq = prefix.to_vec();
    rec_w(g, wm, &mut seq, &states, acc, counts, nodes);
}

fn rec_w(g: &mut Graph, wm: &mut WMemo, seq: &mut Vec<u8>, states: &[u64], acc: u8, counts: &mut [u64; 5], nodes: &mut u64) {
    let d = seq.len();
    if d == 7 {
        let cap: usize = std::env::var("MEMO_CAP").ok().and_then(|s| s.parse().ok()).unwrap_or(usize::MAX);
        if wm.len() > cap { wm.clear(); }
        g.trim(std::env::var("EDGE_CAP").ok().and_then(|s| s.parse().ok()).unwrap_or(usize::MAX));
        let words = nw(0);
        let bits = bag4(g, wm, states);
        let pc7: Vec<u64> = bits[..words].to_vec();
        let cnt = |v: &[u64]| v.iter().map(|x| x.count_ones() as u64).sum::<u64>();
        counts[1] += cnt(&bits[..words]); counts[2] += cnt(&bits[words..2 * words]); counts[3] += cnt(&bits[2 * words..]);
        if acc & EITHER == 0 { counts[4] += cnt(&pc7); }
        if std::env::var("ORDERS").is_ok() {
            let hex: String = bits.iter().map(|w| format!("{:016x}", w)).collect();
            eprintln!("O {} {} {}", String::from_utf8_lossy(seq), acc, hex);
        }
        return;
    }
    if states.is_empty() {
        if std::env::var("ORDERS").is_ok() { eprintln!("E {} {}", String::from_utf8_lossy(seq), acc); }
        return;
    }
    for p in b"IJLOSTZ".iter().copied().filter(|p| !seq.contains(p)).collect::<Vec<u8>>() {
        *nodes += 1;
        let (s, f) = step(g, states, p, acc, 12 - (d as i32 + 1));
        let newc = f & !acc;
        seq.push(p);
        for c in 0..5 { if newc >> c & 1 == 1 { counts[c] += leaves(d + 1); } }
        if d + 1 == 7 && std::env::var("DEBUG").is_ok() { eprintln!("  d7 {} states {} memo {} distinct {} boards {}", String::from_utf8_lossy(seq), s.len(), wm.len(), wm.distinct(), g.boards()); }
        rec_w(g, wm, seq, &s, acc | f, counts, nodes);
        seq.pop();
    }
}

/// One stream through the memo (cross-check).
pub fn single_w(g: &mut Graph, wm: &mut WMemo, rows: &[u16], stream: &[u8]) -> u8 {
    let mut states = start(g, rows); let mut acc = 0u8;
    let t0 = std::time::Instant::now();
    for (d, &p) in stream[..7].iter().enumerate() { let (s, f) = step(g, &states, p, acc, 12 - (d as i32 + 1)); states = s; acc |= f;
        if std::env::var("DEBUG").is_ok() { eprintln!("d{} states {} boards {} live {} {:.0}s", d + 1, states.len(), g.boards(), g.live.len(), t0.elapsed().as_secs_f64()); } }
    let bits = bag4(g, wm, &states); let words = nw(0); let i = ord_index(&stream[7..]);
    let bit = |c: usize| bits[c * words + i / 64] >> (i % 64) & 1 == 1;
    if bit(0) { acc |= PC7 | EITHER; } if bit(1) { acc |= TSD7; } if bit(2) { acc |= ROUTE7; }
    acc
}
