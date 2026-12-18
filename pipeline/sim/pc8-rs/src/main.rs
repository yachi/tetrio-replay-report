//! Eight-line Perfect Clear openers: per bag-1 board, which bag-1 orders build it and how often an 8-line PC follows over
//! bags 2 and 3, with its attack. CONSTRUCTED and quarantined like the six-line counts (pc6-rs). No 180 rotation anywhere.
//!
//! Input lines `name#K:c,c,c,c/...` (6 or 7 pieces, cell = y*10+x, y up from the floor, every cell below row 8).
//! Denominator: 5040 bag-2 orders x 5040 bag-3 orders. A deal counts when some play (place, hold, swap) clears all eight
//! rows with no earlier PC; the search sees the whole deal, so every figure is an upper bound.
//! Method: bag 2 is walked layer by layer with one 5040-bit set of bag-2 order prefixes per state (pc6-rs fwd_bits2);
//! every state after the 7th bag-2 piece is solved over all 5040 bag-3 orders (memoised `solve`), and a bag-2 order's
//! PC deals are the OR of the bag-3 sets of the states it reaches.
use std::collections::HashMap;
use std::io::{BufRead, Write};
use std::sync::{atomic::{AtomicUsize, Ordering}, Arc, Mutex};

use oracle_rs::engine::{garbage_calc, Spin};
use oracle_rs::reach;
use pc_solver_rs::solver::{apply, Gen};
/// FxHash with a mixing finish. pc-solver-rs's Fx returns the raw product, whose low bits (the table index) see only
/// the low bits of the last word written; for a Key that word is hold/flags, so nearly every Key collided.
#[derive(Default, Clone, Copy)]
struct Mx(u64);
impl std::hash::Hasher for Mx {
    #[inline] fn write(&mut self, bytes: &[u8]) { for &b in bytes { self.write_u64(b as u64); } }
    #[inline] fn write_u8(&mut self, i: u8) { self.write_u64(i as u64); }
    #[inline] fn write_u64(&mut self, i: u64) { self.0 = (self.0.rotate_left(5) ^ i).wrapping_mul(0x51_7c_c1_b7_27_22_0a_95); }
    #[inline] fn write_u128(&mut self, i: u128) { self.write_u64(i as u64); self.write_u64((i >> 64) as u64); }
    #[inline] fn finish(&self) -> u64 { let mut x = self.0; x ^= x >> 33; x = x.wrapping_mul(0xff51afd7ed558ccd); x ^= x >> 33; x }
}
type FxBuild = std::hash::BuildHasherDefault<Mx>;
mod fastgen;
mod tpl;
mod plprof { use std::sync::atomic::AtomicU64; pub static CALLS: AtomicU64 = AtomicU64::new(0); pub static OH: AtomicU64 = AtomicU64::new(0); pub static HIT: AtomicU64 = AtomicU64::new(0); pub static NS: AtomicU64 = AtomicU64::new(0);
 pub fn dump() { use std::sync::atomic::Ordering::Relaxed; if std::env::var("PLPROF").is_ok() { eprintln!("PLPROF calls={} overhang={} hits={} gen2_ms={}", CALLS.load(Relaxed), OH.load(Relaxed), HIT.load(Relaxed), NS.load(Relaxed)/1_000_000); } } }


fn env_flag(v: &'static std::sync::OnceLock<bool>, name: &str) -> bool { *v.get_or_init(|| std::env::var(name).is_ok()) }
/// engine movegen without 180: fastgen's bit-parallel gen2 behind a per-thread cache. FASTGEN_CHECK compares every list
/// with pc-solver-rs's movegen (MAX_ROWS 8), GEN2_CHECK with fastgen's cell-by-cell gen.
fn placements(gen: Gen, rows: &[u16], pk: u8, h: i32) -> std::rc::Rc<[[u8; 4]]> {
    assert!(gen == Gen::EngineNo180);
    type C = HashMap<(u128, u8, i32), std::rc::Rc<[[u8; 4]]>, FxBuild>;
    thread_local! { static CACHE: std::cell::RefCell<C> = Default::default(); }
    static CHECK: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    static CHECK2: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    assert!(rows.len() <= 8);
    let mut rk: u128 = rows.len() as u128;
    for (i, &m) in rows.iter().enumerate() { rk |= (m as u128 & 0x3ff) << (4 + 10 * i); }
    let key = (rk, pk, h);
    static PROF: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    let prof = env_flag(&PROF, "PLPROF");
    if prof { let mut above = 0u16; let mut oh = false; for &m in rows.iter().rev() { if !m & above & 0x3ff != 0 { oh = true; } above |= m; }
        let c = plprof::CALLS.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if c & ((1u64<<23)-1) == 0 { plprof::dump(); } if oh { plprof::OH.fetch_add(1, std::sync::atomic::Ordering::Relaxed); } }
    static NOC: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); let noc = !env_flag(&NOC, "PLCACHE");
    if !noc { if let Some(v) = CACHE.with(|c| c.borrow().get(&key).cloned()) { if prof { plprof::HIT.fetch_add(1, std::sync::atomic::Ordering::Relaxed); } return v; } }
    let t0 = if prof { Some(std::time::Instant::now()) } else { None };
    let v: std::rc::Rc<[[u8; 4]]> = fastgen::gen2(rows, pk, h).into();
    if let Some(t0) = t0 { plprof::NS.fetch_add(t0.elapsed().as_nanos() as u64, std::sync::atomic::Ordering::Relaxed); }
    if env_flag(&CHECK2, "GEN2_CHECK") { assert!(&*fastgen::gen(rows, pk, h) == &*v, "gen2 differs rows={:?} p={} h={}", rows, pk, h); }
    if env_flag(&CHECK, "FASTGEN_CHECK") { assert!(&*pc_solver_rs::solver::placements(gen, rows, pk, h) == &*v, "fastgen differs rows={:?} p={} h={}", rows, pk as char, h); }
    if !noc { CACHE.with(|c| { let mut c = c.borrow_mut(); if c.len() > 2_000_000 { c.clear(); } c.insert(key, v.clone()); }); }
    v
}

const K: &[u8] = b"IOTSZJL";
const REACH: &[u8] = b"ijlostz";
const INF: u8 = 255;
const T_SYM: usize = 5;
const NONE: u8 = 0;

fn sym_of(k: u8) -> usize { REACH.iter().position(|&c| c == k.to_ascii_lowercase()).expect("piece kind") }
fn bits(cs: &[u16; 4]) -> u128 { cs.iter().fold(0u128, |a, &c| a | 1u128 << c) }

// ───────── bag 1 ─────────
struct Reach { cache: HashMap<(usize, u128), Vec<[u16; 4]>> }
impl Reach {
    fn get(&mut self, occ: u128, sym: usize) -> &Vec<[u16; 4]> {
        self.cache.entry((sym, occ)).or_insert_with(|| {
            let mut b = [[false; 10]; 40];
            for i in 0..128 { if occ >> i & 1 == 1 { b[i / 10][i % 10] = true; } }
            let start = if REACH[sym] == b'o' { (4.0, 22.04, 0) } else { (3.0, 22.04, 0) };
            reach::search(&b, sym, start, true).into_iter().map(|f| { let mut c = f.cells; c.sort(); c }).collect()
        })
    }
}
fn sd_cost(occ: u128, c: &[u16; 4]) -> u8 {
    for &cc in c { let x = cc % 10; let mut y = cc / 10 + 1; while y < 12 { let k = y * 10 + x; if occ >> k & 1 == 1 && !c.contains(&k) { return 1; } y += 1; } }
    0
}
fn perms() -> Vec<Vec<u8>> {
    let mut out = vec![];
    fn r(p: &mut Vec<u8>, rest: &mut Vec<u8>, out: &mut Vec<Vec<u8>>) {
        if rest.is_empty() { out.push(p.clone()); return; }
        for i in 0..rest.len() { let c = rest.remove(i); p.push(c); r(p, rest, out); p.pop(); rest.insert(i, c); }
    }
    r(&mut vec![], &mut K.to_vec(), &mut out);
    out
}
fn edges(ps: &[(u8, [u16; 4])], rc: &mut Reach) -> Vec<Vec<Option<u8>>> {
    let n = ps.len();
    let mut e = vec![vec![None; n]; 1 << n];
    for m in 0..(1u32 << n) {
        let occ = (0..n).filter(|&i| m >> i & 1 == 1).fold(0u128, |a, i| a | bits(&ps[i].1));
        for i in 0..n {
            if m >> i & 1 == 1 { continue; }
            if rc.get(occ, sym_of(ps[i].0)).iter().any(|c| *c == ps[i].1) { e[m as usize][i] = Some(sd_cost(occ, &ps[i].1)); }
        }
    }
    e
}
/// (f=0 string, f=1 string)
fn b1vec(ps: &[(u8, [u16; 4])], rc: &mut Reach, pm: &[Vec<u8>]) -> (String, String) {
    let n = ps.len();
    let e = edges(ps, rc);
    let idx: Vec<Option<usize>> = K.iter().map(|&k| ps.iter().position(|p| p.0 == k)).collect();
    let full = (1usize << n) - 1;
    let sz = (1usize << n) * 16;
    let (mut o0, mut o1) = (String::new(), String::new());
    for order in pm {
        let mut cur = vec![INF; sz];
        cur[0] = 0;
        for &kc in order {
            let c = K.iter().position(|&k| k == kc).unwrap();
            let mut nx = vec![INF; sz];
            let put = |nx: &mut Vec<u8>, m: usize, h: usize, f: usize, s: u8| { let i = m * 16 + h * 2 + f; if s < nx[i] { nx[i] = s; } };
            for m in 0..=full { for h in 0..8usize { for f in 0..2usize {
                let s = cur[m * 16 + h * 2 + f];
                if s == INF { continue; }
                if let Some(pi) = idx[c] { if let Some(cost) = e[m][pi] { put(&mut nx, m | 1 << pi, h, 0, s + cost); } }
                if f == 1 { continue; }
                if h == 0 { put(&mut nx, m, c + 1, 1, s); }
                else if let Some(pi) = idx[h - 1] { if let Some(cost) = e[m][pi] { put(&mut nx, m | 1 << pi, c + 1, 0, s + cost); } }
            }}}
            cur = nx;
        }
        let (mut b0, mut b1) = (INF, INF);
        for h in 0..8 { b0 = b0.min(cur[full * 16 + h * 2]); b1 = b1.min(cur[full * 16 + h * 2 + 1]); }
        let ch = |b: u8| if b == INF { '.' } else { (b'0' + b.min(9)) as char };
        o0.push(ch(b0)); o1.push(ch(b1));
    }
    (o0, o1)
}


// ───────── attack ─────────
// ───────── attack ─────────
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
#[derive(Default)]
struct SpinCache { m: HashMap<u128, Vec<([u16; 4], u8)>, FxBuild> }
fn pack(rows: &[u16]) -> u128 { rows.iter().enumerate().fold(0u128, |a, (y, &r)| a | ((r & 0x3ff) as u128) << (10 * y)) }
impl SpinCache {
    fn spin_of(&mut self, rows: &[u16], cells: &[u8; 4]) -> u8 {
        // sound pre-filter: detect_spin needs >= 3 of the T centre's 4 diagonal cells occupied
        // (walls and floor count), so fewer than 3 means spin 0 whatever path reached it
        static NOPF: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        if !env_flag(&NOPF, "NOSPINPF") {
            let mut ctr = None;
            for &a in cells.iter() {
                let (ax, ay) = ((a % 10) as i32, (a / 10) as i32);
                let n = cells.iter().filter(|&&b| { let (bx, by) = ((b % 10) as i32, (b / 10) as i32); (bx - ax).abs() + (by - ay).abs() == 1 }).count();
                if n == 3 { ctr = Some((ax, ay)); }
            }
            if let Some((cx, cy)) = ctr {
                let occ = |x: i32, y: i32| x < 0 || x > 9 || y < 0 || (y < rows.len() as i32 && rows[y as usize] >> x & 1 == 1);
                let c = [(-1, -1), (1, -1), (1, 1), (-1, 1)].iter().filter(|&&(dx, dy)| occ(cx + dx, cy + dy)).count();
                if c < 3 { return 0; }
            }
        }
        let key = pack(rows);
        if self.m.len() > 200_000 { self.m.clear(); }
        let f = self.m.entry(key).or_insert_with(|| {
            let mut b = [[false; 10]; 40];
            for k in 0..80 { if key >> k & 1 == 1 { b[k / 10][k % 10] = true; } }
            let mut v: Vec<([u16; 4], u8)> = Vec::new();
            for f in reach::search(&b, T_SYM, (3.0, 22.04, 0), true) {
                let mut c = f.cells; c.sort();
                match v.iter_mut().find(|e| e.0 == c) { Some(e) => e.1 = e.1.max(f.spin), None => v.push((c, f.spin)) }
            }
            v.sort(); v
        });
        let mut c = [cells[0] as u16, cells[1] as u16, cells[2] as u16, cells[3] as u16]; c.sort();
        match f.binary_search_by(|e| e.0.cmp(&c)) { Ok(k) => f[k].1, Err(_) => 0 }
    }
}

// ───────── completion ─────────
// state key: rows 80 bits | h 4 bits <<80 | hold 3 bits <<84 | f <<87 | (b2b+1) 5 bits <<88 | (combo+1) 5 bits <<93
type Key = u128;
const SUCC: Key = u128::MAX;
fn key(rows: &[u16], h: i32, hold: u8, f: u8, b2b: i32, combo: i32) -> Key {
    pack(rows) | (h as u128) << 80 | (hold as u128) << 84 | (f as u128) << 87 | ((b2b + 1).min(31) as u128) << 88 | ((combo + 1).min(31) as u128) << 93
}
fn unkey(k: Key) -> (Vec<u16>, i32, u8, u8, i32, i32) {
    let h = (k >> 80 & 15) as i32;
    let mut rows: Vec<u16> = (0..8).map(|y| (k >> (10 * y) & 0x3ff) as u16).collect();
    while rows.last() == Some(&0) { rows.pop(); }
    (rows, h, (k >> 84 & 7) as u8, (k >> 87 & 1) as u8, (k >> 88 & 31) as i32 - 1, (k >> 93 & 31) as i32 - 1)
}
type Set = HashMap<Key, i32, FxBuild>;

struct Ctx { sc: SpinCache, tmp: Vec<u16>, gen: Gen }
impl Ctx {
    fn place(&mut self, rows: &[u16], h: i32, p: u8, b2b: i32, combo: i32, atk: i32, nhold: u8, nf: u8, out: &mut Set) { self.place_f(rows, h, p, b2b, combo, atk, nhold, nf, 0, out) }
    fn place_f(&mut self, rows: &[u16], h: i32, p: u8, b2b: i32, combo: i32, atk: i32, nhold: u8, nf: u8, tsf: u8, out: &mut Set) {
        let pk = K[(p - 1) as usize];
        let list = placements(self.gen, rows, pk, h);
        for cells in list.iter() {
            let nh = apply(rows, cells, h, &mut self.tmp);
            let lines = h - nh;
            let empty = self.tmp.is_empty();
            if empty && nh > 0 { continue; } // an earlier PC does not count
            if !empty && !(if env_flag(&COLS, "WALLS") { walls_ok(&self.tmp, nh) } else { cols_ok(&self.tmp, nh) }) { continue; }
            let (tot, k) = if noatk() {
                // TSPIN=1: a PC counts only if the route holds a full T-spin clearing >= 2 lines (bit 98 carries it)
                let ts = if ts_on() { ts_step(tsf, lines, pk == b'T' && lines >= 2 && self.sc.spin_of(rows, cells) == 2) } else { 0 };
                if empty && !ts_done(ts) { continue; }
                (atk, if empty { SUCC } else { key(&self.tmp, nh, nhold, nf, -1, -1) | (ts as u128) << 98 })
            } else {
                let spin = if lines > 0 && pk == b'T' { self.sc.spin_of(rows, cells) } else { 0 };
                let (a, nb, nc) = lock_attack(b2b, combo, lines, spin, empty);
                (atk + a, if empty { SUCC } else { key(&self.tmp, nh, nhold, nf, nb, nc) })
            };
            let e = out.entry(k).or_insert(i32::MIN);
            if tot > *e { *e = tot; }
        }
    }
    /// children of one state under dealt piece `c`: child key -> best lock attack on the way
    fn kids(&mut self, k: Key, c: u8) -> Vec<(Key, i32)> {
        let mut nx: Set = HashMap::default();
        let (rows, h, hold, f, b2b, combo) = unkey(k);
        let tsf = if k != SUCC { (k >> 98 & 3) as u8 } else { 0 };
        self.place_f(&rows, h, c, b2b, combo, 0, hold, 0, tsf, &mut nx);
        if f == 0 {
            if hold == NONE { nx.entry(key(&rows, h, c, 1, b2b, combo) | (tsf as u128) << 98).or_insert(0); }
            else { self.place_f(&rows, h, hold, b2b, combo, 0, c, 0, tsf, &mut nx); }
        }
        nx.into_iter().collect()
    }
}

/// bag-3 suffix count below `depth` (7..=14): orders of the bag-3 pieces left.
fn suff(depth: usize) -> usize { (1..=(14 - depth)).product::<usize>().max(1) }
type Vec8 = std::rc::Rc<Vec<i8>>;
struct Memo { m: HashMap<(Key, u8), Vec8, FxBuild>, bytes: usize, nodes: u64 }
/// best future attack for every bag-3 suffix (-1 = no 8-line PC), indexed in suff order (next piece by kind rank).
fn solve(ctx: &mut Ctx, memo: &mut Memo, k: Key, depth: usize, b3: u8) -> Vec8 {
    let n = suff(depth);
    if k == SUCC { return std::rc::Rc::new(vec![0; n]); }
    if depth == 14 { return std::rc::Rc::new(vec![-1]); }
    if let Some(v) = memo.m.get(&(k, b3)) { return v.clone(); }
    memo.nodes += 1;
    let mut res = vec![-1i8; n];
    let blk = suff(depth + 1);
    let mut j = 0usize;
    for c in 1..=7u8 {
        let bit = 1u8 << (c - 1);
        if b3 & bit != 0 { continue; }
        for (ck, a) in ctx.kids(k, c) {
            let sub = solve(ctx, memo, ck, depth + 1, b3 | bit);
            let out = &mut res[j * blk..(j + 1) * blk];
            for i in 0..blk { if sub[i] >= 0 { let v = (sub[i] as i32 + a).min(127) as i8; if v > out[i] { out[i] = v; } } }
        }
        j += 1;
    }
    let v = std::rc::Rc::new(res);
    memo.bytes += n + 64;
    if memo.bytes > memo_cap() { memo.m.clear(); memo.bytes = 0; }
    memo.m.insert((k, b3), v.clone());
    v
}

/// compact memo for seq_solve: open addressing, one u128 per slot (Neon r10: ~49 B/entry in HashMap -> 16 B).
/// slot = key bits 0..99 | depth << 100 | (value as u8) << 108 | 1 << 127. Sized once from MC_BUDGET, reused per deal.
struct Flat { t: Vec<u128>, n: usize, cap: usize, log: Option<Vec<u32>> }
impl Flat {
    fn new() -> Flat {
        let want = budget().min(1usize << 40);
        let slots = if want >= 1usize << 40 { 1usize << 24 } else { (want + want / 4 + 1024).max(1 << 16) };
        Flat { t: vec![0u128; slots], n: 0, cap: slots, log: None }
    }
    /// BLIND: many small solves per deal; log inserted slots so clear() touches only those.
    fn logged() -> Flat { let mut f = Flat::new(); assert!(f.cap < 1 << 32); f.log = Some(Vec::new()); f }
    fn clear(&mut self) {
        if self.n == 0 { return; }
        match &mut self.log {
            Some(l) if l.len() < self.cap / 8 => { for &i in l.iter() { self.t[i as usize] = 0; } l.clear(); }
            Some(l) => { self.t.fill(0); l.clear(); }
            None => self.t.fill(0),
        }
        self.n = 0;
    }
    fn len(&self) -> usize { self.n }
    /// one more insert would trip the 7/8 load guard
    fn full(&self) -> bool { self.n + 2 > self.cap - self.cap / 8 }
    #[inline] fn tag(k: &(Key, u8)) -> u128 { (k.0 & ((1u128 << 100) - 1)) | (k.1 as u128) << 100 }
    #[inline] fn slot(&self, tag: u128) -> usize {
        let x = (tag as u64) ^ ((tag >> 64) as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15);
        ((x.wrapping_mul(0xBF58_476D_1CE4_E5B9) as u128 * self.cap as u128) >> 64) as usize
    }
    fn get(&self, k: &(Key, u8)) -> Option<i8> {
        let tag = Self::tag(k); let mut i = self.slot(tag);
        loop { let e = self.t[i]; if e == 0 { return None; } if e & ((1u128 << 108) - 1) == tag { return Some((e >> 108) as u8 as i8); } i += 1; if i == self.cap { i = 0; } }
    }
    fn insert(&mut self, k: (Key, u8), v: i8) {
        assert!(k.0 >> 100 == 0, "key uses bits >= 100");
        let tag = Self::tag(&k); let mut i = self.slot(tag);
        let full = self.n + 1 > self.cap - self.cap / 8;
        // a full table drops NEW entries (sound: only caching is lost; callers see full() and answer unknown)
        loop { let e = self.t[i]; if e == 0 { if full { return; } self.n += 1; if let Some(l) = &mut self.log { l.push(i as u32); } break; } if e & ((1u128 << 108) - 1) == tag { break; } i += 1; if i == self.cap { i = 0; } }
        self.t[i] = tag | (v as u8 as u128) << 108 | 1u128 << 127;
    }
    fn dead(&self) -> impl Iterator<Item = (Key, u8)> + '_ {
        self.t.iter().filter(|&&e| e != 0 && (e >> 108) as u8 as i8 == -1).map(|&e| (e & ((1u128 << 100) - 1), (e >> 100 & 0xff) as u8))
    }
}
/// one fixed deal (bag-2 then bag-3 order): best attack of an 8-line PC, -1 if none. Memo keyed by (state, depth).
fn seq_solve(ctx: &mut Ctx, memo: &mut Flat, k: Key, seq: &[u8; 14], depth: usize, first: bool) -> i8 {
    if k == SUCC { return 0; }
    if depth == 14 { return -1; }
    if let Some(v) = memo.get(&(k, depth as u8)) { return v; }
    // TSPIN: sound prune - no T-spin yet and no T left to play (none dealt ahead, none held), or under 2 lines left
    if ttd() && !ts_done((k >> 98 & 3) as u8) && !env_flag(&NOPRUNE, "TSPIN_NOPRUNE") {
        // TTD: bit 0 = a full TST seen, bit 1 = a full TSD seen; both needed before the PC (any order)
        let m = (k >> 98 & 3) as u8;
        let need_tst = m & 1 == 0; let need_tsd = m & 2 == 0;
        let tk = (K.iter().position(|&c| c == b'T').unwrap() + 1) as u8;
        // only the pieces still to be placed before the PC count: pn = (10h - filled)/4 placements, drawn from the
        // held piece plus the next pn dealt pieces (one of those pn+1 stays unplaced). TTD_LOOSE=1 restores the old bound.
        let hh = (k >> 80 & 15) as u32; let filled = (k & ((1u128 << 80) - 1)).count_ones();
        let pn = if envc("TTD_LOOSE") || 10 * hh < filled { 14 } else { ((10 * hh - filled) / 4) as usize };
        let end = (depth + pn).min(14);
        let ts_left = ((k >> 84 & 7) as u8 == tk) as u32 + seq[depth..end].iter().filter(|&&p| p == tk).count() as u32;
        // lines only go down, and each missing spin clears its own lines inside the 8-line frame
        let lines_need = 3 * need_tst as u128 + 2 * need_tsd as u128;
        if (k >> 80 & 15) < lines_need { return -1; }
        if ts_left < need_tst as u32 + need_tsd as u32 { return -1; }
        // forced spin (sound): when the T's in reach are exactly the spins still needed, every T placed before the PC
        // must be a full spin. With a T held and a T dealt now, this placement is a T either way (place it, or swap and
        // place the held one), so it must clear the lines of a missing spin. No T placement anywhere in the frame that
        // completes 3 (TST) or 2 (TSD) rows => no child can succeed. FORCED_OFF=1 disables it.
        if !forced_off() && ts_left == need_tst as u32 + need_tsd as u32 && (k >> 84 & 7) as u8 == tk && seq[depth] == tk
            && !t_clear_exists(k, hh as i32, need_tst, need_tsd) {
            return -1;
        }
        // dominance: the same state with a superset mask has a superset of successes
        for m2 in [1u8, 2, 3] {
            if m2 != m && m2 & m == m && memo.get(&(k & !(3u128 << 98) | (m2 as u128) << 98, depth as u8)) == Some(-1) { return -1; }
        }
    }
    if !ttd() && (k >> 98 & 3) < tspin() as u128 && !env_flag(&NOPRUNE, "TSPIN_NOPRUNE") {
        let c = (k >> 98 & 3) as u8; let rem = (tspin() - c) as u128;
        let tk = (K.iter().position(|&c| c == b'T').unwrap() + 1) as u8;
        let ts_left = ((k >> 84 & 7) as u8 == tk) as u128 + seq[depth..].iter().filter(|&&p| p == tk).count() as u128;
        // a full T-spin clearing >=2 needs >=3 rows (Neon r10 kick proof), and the first of two leaves >=3: h >= 2*rem+1
        if (k >> 80 & 15) < 2 * rem + 1 || ts_left < rem { return -1; }
        // dominance (Neon r9): the same state with more T-spins already seen has a superset of successes
        for c2 in c + 1..=tspin() {
            if memo.get(&(k & !(3u128 << 98) | (c2 as u128) << 98, depth as u8)) == Some(-1) { return -1; }
        }
    }
    // a full table answers 'unknown' (-2) instead of panicking: only runs that used to panic change
    if memo.len() >= budget() || memo.full() || past_deadline() { return -2; }
    let mut best = -1i8;
    NODES.with(|c| c.set(c.get() + 1));
    let mut ks = ctx.kids(k, seq[depth]);
    if first && ts_on() { ks.sort_by_key(|&(ck, _)| (std::cmp::Reverse(if ck == SUCC { 3 } else { ((ck >> 98 & 3) as u32).count_ones() as u128 }), low_score(ck))); }
    else if first && order_on() { ks.sort_by_key(|&(ck, _)| low_score(ck)); }
    for (ck, a) in ks {
        let sub = seq_solve(ctx, memo, ck, seq, depth + 1, first);
        if sub == -2 { if best < 0 { best = -2; } continue; }
        if sub >= 0 { let v = (sub as i32 + a).min(127) as i8; if v > best { best = v; if first { break; } } }
    }
    if best != -2 && !(ts_on() && depth >= 12 && !memo_all()) { memo.insert((k, depth as u8), best); }
    best
}

// ───────── sound attack upper bound (Neon round 3) ─────────
/// Geometry-free relaxation: from `r` lines left, `l` locks left (exact: empties/4), at most `t` T-spins and `q` quads
/// available (T / I among hold + pieces still to come), B2B `b` and combo `c` as lock_attack keeps them, the best
/// attack any sequence of abstract locks earns, the PC's +10 included. Every real play is one such sequence (minis are
/// actions too), so this bounds the real future attack from above. i16::MIN = no sequence clears exactly r in l.
struct Ub { m: HashMap<u32, i16, FxBuild>, q: HashMap<u64, i16, FxBuild>, qs: [u8; 14] }
impl Ub {
    fn get(&mut self, r: i32, l: i32, t: i32, q: i32, b: i32, c: i32) -> i16 { self.getx(r, l, t, q, b, c, 1) }
    /// x = 1: a T-spin Triple is still possible; 0: no column has 3 empty cells left, so none is.
    fn getx(&mut self, r: i32, l: i32, t: i32, q: i32, b: i32, c: i32, x: i32) -> i16 {
        if r == 0 { return if l == 0 { 0 } else { i16::MIN }; }
        if l <= 0 { return i16::MIN; }
        let (b, c) = (b.min(14), c.min(14));
        let k = (r as u32) | (l as u32) << 4 | (t as u32) << 9 | (q as u32) << 11 | ((b + 1) as u32) << 13 | ((c + 1) as u32) << 17 | (x as u32) << 21;
        if let Some(&v) = self.m.get(&k) { return v; }
        let mut best = i16::MIN;
        // a lock that clears nothing (b2b kept, combo broken)
        if l > 1 { let s = self.getx(r, l - 1, t, q, b, -1, x); if s > best { best = s; } }
        // clears: (lines, spin, uses T, uses I)
        for &(n, sp, ut, ui) in &[(1,0,0,0),(2,0,0,0),(3,0,0,0),(4,0,0,1),(1,1,1,0),(2,1,1,0),(1,2,1,0),(2,2,1,0),(3,2,1,0)] {
            if n > r || ut > t || ui > q || (sp == 2 && n == 3 && x == 0) { continue; }
            let last = n == r;
            if last != (l == 1) { continue; }
            let (a, nb, nc) = lock_attack(b, c, n, sp as u8, last);
            let s = if last { 0 } else { self.getx(r - n, l - 1, t - ut, q - ui, nb, nc, x) };
            if s == i16::MIN { continue; }
            let v = s + a as i16;
            if v > best { best = v; }
        }
        self.m.insert(k, best);
        best
    }
    /// queue-aware bound for fixed deal `qs`: d pieces consumed, hold piece, f = just held, r rows, l locks left.
    /// Same action set as `get`, but each lock's piece is the current or the held one (I: up to 4 lines, O: up to 2,
    /// others up to 3; only T spins), so the T's and I's must arrive in the deal's order through one hold slot.
    fn qget(&mut self, d: i32, hold: u8, f: u8, r: i32, l: i32, b: i32, c: i32) -> i16 {
        if r == 0 { return if l == 0 { 0 } else { i16::MIN }; }
        if l <= 0 || d >= 14 { return i16::MIN; }
        let (b, c) = (b.min(14), c.min(14));
        let k = (d as u64) | (hold as u64) << 4 | (f as u64) << 8 | (r as u64) << 9 | (l as u64) << 13 | ((b + 1) as u64) << 18 | ((c + 1) as u64) << 22;
        if let Some(&v) = self.q.get(&k) { return v; }
        let cur = self.qs[d as usize];
        let mut best = i16::MIN;
        // (piece placed, next hold)
        let mut opts: [(u8, u8); 2] = [(cur, hold), (0, 0)]; let mut no = 1;
        if f == 0 {
            if hold == NONE { let s = self.qget(d + 1, cur, 1, r, l, b, c); if s > best { best = s; } }
            else if hold != cur { opts[1] = (hold, cur); no = 2; }
        }
        for &(pc, nh) in &opts[..no] {
            if l > 1 { let s = self.qget(d + 1, nh, 0, r, l - 1, b, -1); if s > best { best = s; } }
            let maxn = match pc { 1 => 4, 2 => 2, _ => 3 };
            for &(n, sp) in &[(1, 0u8), (2, 0), (3, 0), (4, 0), (1, 1), (2, 1), (1, 2), (2, 2), (3, 2)] {
                if n > r || n > maxn || (sp > 0 && pc != 3) { continue; }
                let last = n == r;
                if last != (l == 1) { continue; }
                let (a, nb, nc) = lock_attack(b, c, n, sp, last);
                let s = if last { 0 } else { self.qget(d + 1, nh, 0, r - n, l - 1, nb, nc) };
                if s == i16::MIN { continue; }
                let v = s + a as i16;
                if v > best { best = v; }
            }
        }
        self.q.insert(k, best);
        best
    }
    fn deal(&mut self, seq: &[u8; 14]) { if self.qs != *seq { self.qs = *seq; self.q.clear(); } }
    /// bound for a live state at `depth` of fixed deal `seq`.
    fn of(&mut self, k: Key, seq: &[u8; 14], depth: usize) -> i16 {
        if envc("QUB") {
            self.deal(seq);
            let (rows, h, hold, f, b2b, combo) = unkey(k);
            let filled: u32 = (0..h as usize).map(|y| rows.get(y).copied().unwrap_or(0).count_ones()).sum();
            let l = (10 * h - filled as i32) / 4;
            return self.qget(depth as i32, hold, f, h, l, b2b, combo);
        }
        let (rows, h, hold, _f, b2b, combo) = unkey(k);
        let filled: u32 = (0..h as usize).map(|y| rows.get(y).copied().unwrap_or(0).count_ones()).sum();
        let l = (10 * h - filled as i32) / 4;
        let left = &seq[depth..];
        let t = (left.iter().filter(|&&p| p == 3).count() + (hold == 3) as usize).min(3) as i32;
        let mut q = (left.iter().filter(|&&p| p == 1).count() + (hold == 1) as usize).min(3) as i32;
        let mut t = t; let mut x = 1;
        if envc("COLCAP") {
            // empty cells only disappear, and a vertical I / a stood T / any T needs 4 / 3 / 2 empty cells in one column
            let m = (0..10).map(|c| (0..h as usize).filter(|&y| rows.get(y).copied().unwrap_or(0) >> c & 1 == 0).count()).max().unwrap_or(0);
            if m < 4 { q = 0; } if m < 3 { x = 0; } if m < 2 { t = 0; }
        }
        self.getx(h, l, t, q, b2b, combo, x)
    }
}
/// decision query: is there an 8-line PC from `k` earning at least `need` more attack? Returns the witness's future
/// attack. memo holds a proven upper bound on the future attack of (state, depth); it stays valid across queries.
fn dfs_need(ctx: &mut Ctx, ub: &mut Ub, memo: &mut HashMap<(Key, u8), i16, FxBuild>, k: Key, seq: &[u8; 14], depth: usize, need: i32, nodes: &mut u64) -> Option<i32> {
    if k == SUCC { return if need <= 0 { Some(0) } else { None }; }
    if depth == 14 { return None; }
    if DEAD.with(|d| d.borrow().contains(&(k, depth as u8))) { return None; }
    let mut cap = ub.of(k, seq, depth) as i32;
    if let Some(&m) = memo.get(&(k, depth as u8)) { cap = cap.min(m as i32); }
    if cap < need { return None; }
    if memo.len() >= budget() || *nodes >= LIM.with(|c| c.get()) { return Some(-1000); }
    *nodes += 1;
    let mut ks = ctx.kids(k, seq[depth]);
    if order_on() {
        if need <= 10 { ks.sort_by_key(|&(ck, _)| low_score(ck)); }
        else if let Some(o) = ord_env() {
            let mut v: Vec<(u8, i32, u64, Key, i32)> = ks.into_iter().map(|(ck, a)| {
                let close = if need - a <= 10 { 0 } else { 1 };
                match o { "1" => (close, -a, low_score(ck), ck, a), "2" => (0, 0, low_score(ck), ck, a), _ => (close, 0, low_score(ck), ck, a) }
            }).collect();
            v.sort(); ks = v.into_iter().map(|(_, _, _, ck, a)| (ck, a)).collect();
        }
        else { let mut v: Vec<(i32, Key, i32)> = ks.into_iter().map(|(ck, a)| (-(a + if ck == SUCC { 0 } else { ub.of(ck, seq, depth + 1) as i32 }), ck, a)).collect(); v.sort(); ks = v.into_iter().map(|(_, ck, a)| (ck, a)).collect(); }
    }
    let mut best = -1i32;
    for (ck, a) in ks {
        if let Some(w) = dfs_need(ctx, ub, memo, ck, seq, depth + 1, need - a, nodes) {
            if w == -1000 { return Some(-1000); }
            return Some(w + a);
        }
        // the child's proven bound on its future attack (-1 = no PC)
        let cb = if ck == SUCC { 0 } else {
            let mut v = ub.of(ck, seq, depth + 1) as i32;
            if let Some(&m) = memo.get(&(ck, depth as u8 + 1)) { v = v.min(m as i32); }
            v
        };
        if cb >= 0 { best = best.max(cb + a); }
    }
    // every child failed: future attack < need; any PC earns >= 10, so a bound under 10 means no PC
    let mut v = best.min(need - 1);
    if v < 10 { v = -1; }
    let e = memo.entry((k, depth as u8)).or_insert(i16::MAX);
    *e = (*e).min(v as i16);
    None
}
/// the remaining bag suffix seq[depth..] as one integer (3 bits a piece, length in bits 48..): dfs_need2's memo key,
/// valid across deals and orders because a state's future attack depends only on the pieces still to come.
fn sfx(seq: &[u8; 14], depth: usize) -> u64 { let mut v = 0u64; for &p in &seq[depth..] { v = v << 3 | p as u64; } v | ((14 - depth) as u64) << 48 }
/// dfs_need with the memo keyed by (state, remaining suffix) instead of (state, depth), so one memo serves every query.
/// PCNT=1 prune counters per depth: 0 enter, 1 dead, 2 ican, 3 ub/memo cut, 4 expanded, 5 failed (memo write)
static PCN: [std::sync::atomic::AtomicU64; 6 * 15] = [const { std::sync::atomic::AtomicU64::new(0) }; 6 * 15];
#[inline] fn pc_inc(kind: usize, depth: usize) { if envc("PCNT") { PCN[kind * 15 + depth].fetch_add(1, std::sync::atomic::Ordering::Relaxed); } }
fn pc_dump() { if !envc("PCNT") { return; } for d in 0..15 { let v: Vec<u64> = (0..6).map(|k| PCN[k * 15 + d].load(std::sync::atomic::Ordering::Relaxed)).collect(); if v[0] > 0 { eprintln!("pcnt d{:2} enter {} dead {} ican {} cut {} exp {} fail {}", d, v[0], v[1], v[2], v[3], v[4], v[5]); } } }
thread_local! { static MEMOD: std::cell::Cell<usize> = std::cell::Cell::new(std::env::var("MEMOD").ok().and_then(|v| v.parse().ok()).unwrap_or(99)); }
thread_local! { static WIT: std::cell::RefCell<(bool, Vec<(usize, Key, i32)>)> = std::cell::RefCell::new((false, Vec::new())); }
fn dfs_need2(ctx: &mut Ctx, ub: &mut Ub, memo: &mut HashMap<(Key, u64), i16, FxBuild>, k: Key, seq: &[u8; 14], depth: usize, need: i32, nodes: &mut u64) -> Option<i32> {
    if k == SUCC { return if need <= 0 { Some(0) } else { None }; }
    if depth == 14 { return None; }
    pc_inc(0, depth);
    if DEAD.with(|d| d.borrow().contains(&(k, depth as u8))) { pc_inc(1, depth); return None; }
    if !envc("NOICAN") && i_short(k, seq, depth) { pc_inc(2, depth); return None; }
    if !envc("NOPAR") && par_short(k, seq, depth) { pc_inc(1, depth); return None; }
    let mut cap = ub.of(k, seq, depth) as i32;
    if let Some(&m) = memo.get(&(k, sfx(seq, depth))) { cap = cap.min(m as i32); }
    if cap < need { pc_inc(3, depth); return None; }
    if *nodes >= LIM.with(|c| c.get()) || (envc("MEMOFULLUNK") && memo.len() >= budget()) || past_deadline() { return Some(-1000); }
    *nodes += 1;
    pc_inc(4, depth);
    let mut ks = ctx.kids(k, seq[depth]);
    if order_on() {
        if need <= 10 { ks.sort_by_key(|&(ck, _)| low_score(ck)); }
        else if let Some(o) = ord_env() {
            let mut v: Vec<(u8, i32, u64, Key, i32)> = ks.into_iter().map(|(ck, a)| {
                let close = if need - a <= 10 { 0 } else { 1 };
                match o { "1" => (close, -a, low_score(ck), ck, a), "2" => (0, 0, low_score(ck), ck, a), _ => (close, 0, low_score(ck), ck, a) }
            }).collect();
            v.sort(); ks = v.into_iter().map(|(_, _, _, ck, a)| (ck, a)).collect();
        }
        else { let mut v: Vec<(i32, Key, i32)> = ks.into_iter().map(|(ck, a)| (-(a + if ck == SUCC { 0 } else { ub.of(ck, seq, depth + 1) as i32 }), ck, a)).collect(); v.sort(); ks = v.into_iter().map(|(_, ck, a)| (ck, a)).collect(); }
    }
    let mut best = -1i32;
    for (ck, a) in ks {
        if let Some(w) = dfs_need2(ctx, ub, memo, ck, seq, depth + 1, need - a, nodes) {
            if w == -1000 { return Some(-1000); }
            WIT.with(|v| { let mut v = v.borrow_mut(); if v.0 { v.1.push((depth, ck, a)); } });
            return Some(w + a);
        }
        // the child's proven bound on its future attack (-1 = no PC)
        let cb = if ck == SUCC { 0 } else {
            let mut v = ub.of(ck, seq, depth + 1) as i32;
            if let Some(&m) = memo.get(&(ck, sfx(seq, depth + 1))) { v = v.min(m as i32); }
            v
        };
        if cb >= 0 { best = best.max(cb + a); }
    }
    // every child failed: future attack < need; any PC earns >= 10, so a bound under 10 means no PC
    let mut v = best.min(need - 1);
    if v < 10 { v = -1; }
    // lossy table: a full memo is emptied (every entry is only an upper bound, so dropping any is sound)
    if memo.len() >= budget() { memo.clear(); }
    if depth < MEMOD.with(|c| c.get()) { let e = memo.entry((k, sfx(seq, depth))).or_insert(i16::MAX); *e = (*e).min(v as i16); }
    pc_inc(5, depth);
    None
}
/// exact best attack of a fixed deal by rising thresholds: -1 = no PC, -2 = budget hit (then lo = proven lower bound).
fn exact_max(ctx: &mut Ctx, ub: &mut Ub, start: Key, seq: &[u8; 14], nodes: &mut u64) -> (i32, i32) {
    let mut memo: HashMap<(Key, u8), i16, FxBuild> = HashMap::default();
    let mut need = 0; let mut lo = -1;
    loop {
        match dfs_need(ctx, ub, &mut memo, start, seq, 0, need, nodes) {
            None => return (lo, lo),
            Some(-1000) => return (-2, lo),
            Some(w) => { if envc("PER") { eprintln!("  hit {} nodes {} memo {} t {:.1}", w, nodes, memo.len(), now()); } lo = w; need = w + 1; }
        }
    }
}

/// witness search (never a proof of NO): beam over depth, states scored by attack so far + sound bound; returns the
/// best PC attack any beam path reached, -1 if none. Skips states the exact first-hit search proved dead.
fn beam_witness(ctx: &mut Ctx, ub: &mut Ub, start: Key, seq: &[u8; 14], w: usize, need: i32) -> i32 {
    let mut cur: Vec<(Key, i32)> = vec![(start, 0)]; let mut best = -1;
    for depth in 0..14 {
        let mut nx: HashMap<Key, i32, FxBuild> = HashMap::default();
        for &(k, a0) in &cur {
            for (ck, a) in ctx.kids(k, seq[depth]) {
                let v = a0 + a;
                if ck == SUCC { best = best.max(v); continue; }
                if DEAD.with(|d| d.borrow().contains(&(ck, depth as u8 + 1))) { continue; }
                let e = nx.entry(ck).or_insert(-1); if v > *e { *e = v; }
            }
        }
        if best >= need { return best; }
        let mut sc: Vec<(i32, i32, u64, Key, i32)> = nx.into_iter().filter_map(|(ck, v)| { let u = ub.of(ck, seq, depth + 1) as i32; if u < 0 || v + u < need { None } else { let ls = low_score(ck); Some(if envc("BLOW") { ((ls >> 20) as i32, -(v + u), ls, ck, v) } else { (-(v + u), -v, ls, ck, v) }) } }).collect();
        sc.sort(); sc.truncate(w);
        cur = sc.into_iter().map(|(_, _, _, ck, v)| (ck, v)).collect();
        if cur.is_empty() { break; }
    }
    best
}
thread_local! { static DEAD: std::cell::RefCell<std::collections::HashSet<(Key, u8), FxBuild>> = Default::default(); }
thread_local! { static LIM: std::cell::Cell<u64> = std::cell::Cell::new(u64::MAX); }
// ORDER_SECS: per-solve wall-clock cap; past it seq_solve answers 'unknown' (-2), which callers treat as a failure (sound LB)
thread_local! { static DL: std::cell::Cell<(f64, u32)> = std::cell::Cell::new((f64::INFINITY, 0)); }
fn envc(name: &'static str) -> bool {
    use std::sync::OnceLock;
    macro_rules! flag { ($k:literal) => {{ static B: OnceLock<bool> = OnceLock::new(); *B.get_or_init(|| std::env::var($k).is_ok()) }} }
    match name {
        "TTD_LOOSE" => flag!("TTD_LOOSE"),
        // QUB (queue-aware bound) is on by default in ATK mode since 2026-12-09 (same answers; measured 6% faster on t436, no change on t7); NOQUB=1 turns it off
        "PCNT" => { static B: OnceLock<bool> = OnceLock::new(); *B.get_or_init(|| std::env::var("PCNT").is_ok()) }
        "NOPAR" => { static B: OnceLock<bool> = OnceLock::new(); *B.get_or_init(|| std::env::var("NOPAR").is_ok()) }
        "NOICAN" => { static B: OnceLock<bool> = OnceLock::new(); *B.get_or_init(|| std::env::var("NOICAN").is_ok()) }
        "QUB" => { static B: OnceLock<bool> = OnceLock::new(); *B.get_or_init(|| std::env::var("QUB").is_ok() || (std::env::var("ATK").is_ok() && std::env::var("NOQUB").is_err())) }
        "COLCAP" => flag!("COLCAP"),
        "ORD" => flag!("ORD"),
        "PER" => flag!("PER"),
        "BLOW" => flag!("BLOW"),
        _ => std::env::var(name).is_ok(),
    }
}
fn ord_env() -> Option<&'static str> { static V: std::sync::OnceLock<Option<String>> = std::sync::OnceLock::new(); V.get_or_init(|| std::env::var("ORD").ok()).as_deref() }
fn order_secs() -> f64 { static V: std::sync::OnceLock<f64> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("ORDER_SECS").ok().and_then(|v| v.parse().ok()).unwrap_or(f64::INFINITY)) }
fn arm_deadline() { let s = order_secs(); DL.with(|c| c.set((if s.is_finite() { now() + s } else { f64::INFINITY }, 0))); }
fn past_deadline() -> bool { DL.with(|c| { let (d, n) = c.get(); if d < 0.0 { return true; } if !d.is_finite() { return false; } let n = n.wrapping_add(1); if n & 1023 == 0 && now() > d { c.set((-1.0, n)); return true; } c.set((d, n)); false }) }
/// tiered queries on one deal: per tau, 1 = proven attack >= tau, 0 = proven < tau, 2 = undecided (node budget).
fn tiers(ctx: &mut Ctx, ub: &mut Ub, start: Key, seq: &[u8; 14], taus: &[i32], per: u64, nodes: &mut u64) -> (Vec<u8>, i32) {
    let mut memo: HashMap<(Key, u8), i16, FxBuild> = HashMap::default();
    let mut out = vec![]; let mut lo = -1; let mut dead = false;
    for &t in taus {
        if dead { out.push(0); continue; }
        if lo >= t { out.push(1); continue; }
        LIM.with(|c| c.set(*nodes + per));
        match dfs_need(ctx, ub, &mut memo, start, seq, 0, t, nodes) {
            None => { out.push(0); dead = true; }
            Some(-1000) => out.push(2),
            Some(w) => { lo = lo.max(w); out.push(1); }
        }
    }
    LIM.with(|c| c.set(u64::MAX));
    (out, lo)
}

fn order_on() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("NOORDER").is_err()) }
/// move ordering only (never a prune): prefer children whose low rows are fuller.
fn spin_score(k: Key, a: i32) -> i64 {
    // Neon r21 beam rank (heuristic only; soundness comes from exact scoring): attack + T-slot potential + row readiness.
    let rows: Vec<u16> = (0..8).map(|y| (k >> (10 * y) & 0x3ff) as u16).collect();
    let f = |x: i32, y: i32| -> bool { x < 0 || x > 9 || y < 0 || (y < 8 && rows[y as usize] >> x & 1 == 1) };
    const SH: [[(i32, i32); 4]; 4] = [[(-1,0),(0,0),(1,0),(0,1)], [(-1,0),(0,0),(1,0),(0,-1)], [(0,1),(0,0),(0,-1),(-1,0)], [(0,1),(0,0),(0,-1),(1,0)]];
    let mut tp = 0i64;
    for cy in 0..8 { for cx in 0..10 { for sh in SH.iter() {
        if sh.iter().any(|&(dx, dy)| f(cx + dx, cy + dy) || cy + dy >= 8) { continue; }
        let corners = [(-1,-1),(1,-1),(-1,1),(1,1)].iter().filter(|&&(dx, dy)| f(cx + dx, cy + dy)).count();
        if corners < 3 { continue; }
        let mut ys: Vec<i32> = sh.iter().map(|&(_, dy)| cy + dy).collect(); ys.sort(); ys.dedup();
        let mut c = 0; let mut fs = 0i64;
        for &y in &ys { let mut r = rows[y as usize]; for &(dx, dy) in sh.iter() { if cy + dy == y { r |= 1 << (cx + dx); } } fs += (rows[y as usize].count_ones()) as i64; if r == 0x3ff { c += 1; } }
        let v = if c >= 3 { 80 } else if c == 2 { 50 } else { 3 * fs / 2 };
        tp = tp.max(v);
    } } }
    let r: i64 = rows.iter().map(|&x| { let p = x.count_ones() as i64 - 6; if p > 0 { p * p } else { 0 } }).sum();
    let am = a.min(10) as i64;
    2 * (6 * am) + (120 - 12 * am).min(3 * tp / 2) + (12 * r) / 5
}
fn low_score(k: Key) -> u64 {
    if k == SUCC { return 0; }
    let h = (k >> 80 & 15) as u64;
    let mut s = 0u64;
    for y in 0..h.min(8) as u32 { let e = 10 - ((k >> (10 * y)) as u32 & 0x3ff).count_ones() as u64; s = s * 16 + e; }
    for _ in 8..h { s = s * 16 + 10; }
    s << (4 * (8 - h as u64))
}
fn budget() -> usize { static V: std::sync::OnceLock<usize> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("MC_BUDGET").ok().and_then(|s| s.parse().ok()).unwrap_or(usize::MAX)) }
fn mc(ctx: &mut Ctx, start: Key, n: usize, pm: &[Vec<u8>]) -> String {
    let mut x: u64 = std::env::var("MC_SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(12345);
    let mut rnd = || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
    let first = noatk();
    let (mut hit, mut atk, mut nodes, mut unk, mut p_yes) = (0u64, 0u64, 0u64, 0u64, 0u64);
    let (mut wup, mut wex) = (0u64, 0u64);
    let t0 = now(); let mut tmax = 0f64;
    let mut ub = Ub { m: HashMap::default(), q: HashMap::default(), qs: [0; 14] };
    let mut memo = Flat::new();
    let skip: usize = std::env::var("MC_SKIP").ok().and_then(|s| s.parse().ok()).unwrap_or(0);
    for di in 0..n {
        let (a, b) = ((rnd() % 5040) as usize, (rnd() % 5040) as usize);
        if di < skip { continue; }
        let mut seq = [0u8; 14];
        for i in 0..7 { seq[i] = K.iter().position(|&k| k == pm[a][i]).unwrap() as u8 + 1; seq[7 + i] = K.iter().position(|&k| k == pm[b][i]).unwrap() as u8 + 1; }
        memo.clear();
        let t = now();
        if let Ok(tau) = std::env::var("PC_TAU") {
            // stage 1: exact PC existence (first hit), then a node-budgeted query "attack >= tau" on PC deals
            let tau: i32 = tau.parse().unwrap();
            let per: u64 = std::env::var("TIER_NODES").ok().and_then(|s| s.parse().ok()).unwrap_or(200_000);
            let r = seq_solve(ctx, &mut memo, start, &seq, 0, true) as i32;
            nodes += memo.len() as u64;
            // states the exact first-hit search explored fully and found no PC from: proven dead (Neon round 5, idea 2)
            if std::env::var("NODEAD").is_err() { DEAD.with(|d| { let mut d = d.borrow_mut(); d.clear(); d.extend(memo.dead()); }); }
            if r >= 0 {
                hit += 1;
                let bw: usize = std::env::var("BEAM").ok().and_then(|s| s.parse().ok()).unwrap_or(0);
                if r >= tau { p_yes += 1; }
                else if bw > 0 && { let bv = beam_witness(ctx, &mut ub, start, &seq, bw, tau); if std::env::var("PER").is_ok() { eprint!("r{} b{} ", r, bv); } bv >= tau } { p_yes += 1; }
                else { match tiers(ctx, &mut ub, start, &seq, &[tau], per, &mut nodes).0[0] { 1 => p_yes += 1, 2 => unk += 1, _ => {} } }
            }
            DEAD.with(|d| d.borrow_mut().clear());
            tmax = tmax.max(now() - t);
            continue;
        }
        if let Ok(wn) = std::env::var("WIT") {
            // per deal: exact PC existence, then the best attack found under a node budget (a lower bound on the deal's
            // max attack; exact when the rising-threshold search finishes) and a proven upper bound.
            let per: u64 = wn.parse().unwrap_or(1_000_000);
            let r = seq_solve(ctx, &mut memo, start, &seq, 0, true) as i32;
            nodes += memo.len() as u64;
            if std::env::var("NODEAD").is_err() { DEAD.with(|d| { let mut d = d.borrow_mut(); d.clear(); d.extend(memo.dead()); }); }
            if r >= 0 {
                hit += 1;
                let bw: usize = std::env::var("BEAM").ok().and_then(|s| s.parse().ok()).unwrap_or(0);
                let mut lo = r;
                if bw > 0 { lo = lo.max(beam_witness(ctx, &mut ub, start, &seq, bw, r + 1)); }
                let mut wm: HashMap<(Key, u8), i16, FxBuild> = HashMap::default();
                LIM.with(|c| c.set(nodes + per));
                let mut exact = false;
                loop {
                    match dfs_need(ctx, &mut ub, &mut wm, start, &seq, 0, lo + 1, &mut nodes) {
                        None => { exact = true; break; }
                        Some(-1000) => break,
                        Some(w) => lo = w,
                    }
                }
                LIM.with(|c| c.set(u64::MAX));
                let mut up = ub.of(start, &seq, 0) as i32;
                if let Some(&m) = wm.get(&(start, 0)) { up = up.min(m as i32); }
                if exact { up = lo; }
                up = up.max(lo);
                atk += lo as u64; wup += up as u64; if exact { wex += 1; } else { unk += 1; }
                if std::env::var("PER").is_ok() { eprint!("r{} w{} u{}{} ", r, lo, up, if exact { "" } else { "?" }); }
            }
            DEAD.with(|d| d.borrow_mut().clear());
            tmax = tmax.max(now() - t);
            continue;
        }
        if let Ok(ts) = std::env::var("TIERS") {
            let taus: Vec<i32> = ts.split(',').map(|x| x.parse().unwrap()).collect();
            let per: u64 = std::env::var("TIER_NODES").ok().and_then(|s| s.parse().ok()).unwrap_or(2_000_000);
            let (o, lo) = tiers(ctx, &mut ub, start, &seq, &taus, per, &mut nodes);
            eprint!("{}:{} ", o.iter().map(|x| x.to_string()).collect::<String>(), lo);
            tmax = tmax.max(now() - t);
            continue;
        }
        let r = if std::env::var("EXACT").is_ok() { let (r, lo) = exact_max(ctx, &mut ub, start, &seq, &mut nodes); if std::env::var("PER").is_ok() { eprint!("{}:{} ", r, lo); } r as i8 } else { seq_solve(ctx, &mut memo, start, &seq, 0, first) };
        tmax = tmax.max(now() - t);
        nodes += memo.len() as u64;
        if r >= 0 { hit += 1; atk += r as u64; } else if r == -2 { unk += 1; }
        if std::env::var("DEAL").is_ok() { eprintln!("deal {} r {} t {:.1}", di, r, now() - t); }
        if r >= 0 && std::env::var("WITNESS").is_ok() { eprintln!("SEQ {}", seq.iter().map(|&c| K[(c-1) as usize] as char).collect::<String>()); eprintln!("WIT {}", witness(ctx, &mut memo, start, &seq)); }
    }
    format!("\"mc\":{},\"unk\":{},\"hit\":{},\"atk\":{},\"yes\":{},\"wup\":{},\"wex\":{},\"nodes\":{},\"t\":{:.2},\"tmax\":{:.3},", n, unk, hit, atk, p_yes, wup, wex, nodes, now() - t0, tmax)
}
/// sound prune: a column filled in every row still to clear is a wall no piece can cross (clears keep it full), so the
/// empty cells between two walls must be a whole number of pieces.
static COLS: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
static NOPRUNE: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
/// sound (pc-solver-rs claude/pc-prune-sound): empties linked horizontally in a row are joined, and
/// the column intervals they join must each hold a multiple of 4 empties.
fn cols_ok(rows: &[u16], h: i32) -> bool {
    let mut link: u16 = 0;
    let mut cnt = [0i32; 10];
    for y in 0..h as usize {
        let e = !rows.get(y).copied().unwrap_or(0) & 0x3ff;
        link |= e & (e >> 1);
        let mut m = e; while m != 0 { cnt[m.trailing_zeros() as usize] += 1; m &= m - 1; }
    }
    let mut s = 0;
    for c in 0..10 { s += cnt[c]; if c == 9 || link >> c & 1 == 0 { if s % 4 != 0 { return false; } s = 0; } }
    true
}
/// Neon r27 #2 (sound): if no row has both c and c+1 empty, no future piece crosses that boundary (every tetromino
/// spanning two adjacent columns has a row holding both) and clears only delete rows, so a width-1 region is filled
/// by vertical I's only: its empty cells / 4 I's must still be dealt (remaining deal + hold).
/// column parity (sound, Neon r27 #3): a placement changes (filled even-col cells − filled odd-col cells) by 0
/// (O, S, Z, flat I, flat T), ±2 (J, L, upright T) or ±4 (upright I); a cleared row holds 5 of each so changes nothing.
/// A PC ends at 0, so |D| must not exceed 4·#I + 2·#(T,J,L) over the pieces still to come (remaining deal + hold).
fn par_short(k: Key, seq: &[u8; 14], depth: usize) -> bool {
    let (rows, h, hold, _f, _b, _c) = unkey(k);
    let mut d = 0i32;
    for y in 0..h as usize {
        let r = rows.get(y).copied().unwrap_or(0) & 0x3ff;
        d += (r & 0x155).count_ones() as i32 - (r & 0x2aa).count_ones() as i32;
    }
    let cap = |p: u8| match p { 1 => 4, 3 | 6 | 7 => 2, _ => 0 };
    let have: i32 = seq[depth..].iter().map(|&p| cap(p)).sum::<i32>() + cap(hold);
    d.abs() > have
}
fn i_short(k: Key, seq: &[u8; 14], depth: usize) -> bool {
    let (rows, h, hold, _f, _b, _c) = unkey(k);
    let mut link: u16 = 0; let mut cnt = [0i32; 10];
    for y in 0..h as usize {
        let e = !rows.get(y).copied().unwrap_or(0) & 0x3ff;
        link |= e & (e >> 1);
        let mut m = e; while m != 0 { cnt[m.trailing_zeros() as usize] += 1; m &= m - 1; }
    }
    let mut need = 0;
    for c in 0..10 {
        let left_cut = c == 0 || link >> (c - 1) & 1 == 0;
        let right_cut = c == 9 || link >> c & 1 == 0;
        if left_cut && right_cut { need += cnt[c] / 4; }
    }
    if need == 0 { return false; }
    let have = seq[depth..].iter().filter(|&&p| p == 1).count() as i32 + (hold == 1) as i32;
    need > have
}
fn walls_ok(rows: &[u16], h: i32) -> bool {
    let mut full = 0x3ffu16;
    for y in 0..h as usize { full &= rows.get(y).copied().unwrap_or(0); }
    if full == 0 { return true; }
    let mut cnt = 0u32;
    for x in 0..=10 {
        if x == 10 || full >> x & 1 == 1 {
            if cnt % 4 != 0 { return false; }
            cnt = 0;
        } else {
            for y in 0..h as usize { if rows.get(y).copied().unwrap_or(0) >> x & 1 == 0 { cnt += 1; } }
        }
    }
    true
}
/// TTD=1: a PC counts only if the route holds a full TST and a full TSD (any order). Bits 98-99 are then a mask.
fn ttd() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("TTD").map(|v| v == "1").unwrap_or(false)) }
fn memo_all() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("MEMO_ALL").is_ok()) }
thread_local! { static NODES: std::cell::Cell<u64> = std::cell::Cell::new(0); }
fn ts_on() -> bool { ttd() || tspin() > 0 }
fn ts_done(t: u8) -> bool { if ttd() { t == 3 } else { t >= tspin() } }
fn forced_off() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("FORCED_OFF").is_ok()) }
/// does some T placement (any rotation, any position inside the h-row frame, on empty cells; reachability and the
/// spin itself ignored) complete exactly 3 rows (if a TST is still needed) or exactly 2 (if a TSD is)? A necessary
/// condition for the next lock being a full TST/TSD, so `false` is a sound reason to cut the state.
fn t_clear_exists(k: Key, h: i32, need_tst: bool, need_tsd: bool) -> bool {
    const T: [[(i32, i32); 4]; 4] = [
        [(0, 0), (1, 0), (2, 0), (1, 1)], [(0, 1), (1, 1), (2, 1), (1, 0)],
        [(0, 0), (0, 1), (0, 2), (1, 1)], [(1, 0), (1, 1), (1, 2), (0, 1)],
    ];
    let rows: Vec<u16> = (0..8).map(|y| (k >> (10 * y) & 0x3ff) as u16).collect();
    for sh in T.iter() {
        let w = sh.iter().map(|c| c.0).max().unwrap() + 1; let ht = sh.iter().map(|c| c.1).max().unwrap() + 1;
        for y in 0..=(h - ht).max(-1) { for x in 0..=(10 - w) {
            let mut r = [0u16; 3]; let mut ok = true;
            for &(dx, dy) in sh.iter() { let (cx, cy) = (x + dx, y + dy);
                if rows[cy as usize] >> cx & 1 == 1 { ok = false; break; } r[dy as usize] |= 1 << cx; }
            if !ok { continue; }
            let n = (0..ht).filter(|&d| rows[(y + d) as usize] | r[d as usize] == 0x3ff).count();
            if (need_tst && n == 3) || (need_tsd && n == 2) { return true; }
        } }
    }
    false
}

fn ts_step(t: u8, lines: i32, full_t: bool) -> u8 {
    if ttd() { t | (full_t && lines == 3) as u8 | ((full_t && lines == 2) as u8) << 1 }
    else { (t + (full_t && lines >= 2) as u8).min(tspin()) }
}
fn tspin() -> u8 { static V: std::sync::OnceLock<u8> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("TSPIN").ok().map(|v| v.parse::<u8>().unwrap_or(1).clamp(1, 3)).unwrap_or(0)) }
fn noatk() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("NOATK").is_ok()) }
fn memo_cap() -> usize {
    static V: std::sync::OnceLock<usize> = std::sync::OnceLock::new();
    *V.get_or_init(|| std::env::var("MEMO_MB").ok().and_then(|s| s.parse().ok()).unwrap_or(3000usize) << 20)
}

fn pieces(s: &str) -> Vec<(u8, [u16; 4])> {
    s.split('/').filter(|x| !x.is_empty()).map(|p| {
        let (k, cs) = p.split_once(':').expect("K:cells");
        let mut v: Vec<u16> = cs.split(',').map(|c| c.parse().unwrap()).collect();
        v.sort();
        assert!(v.len() == 4 && v[3] < 80, "piece cells");
        (k.as_bytes()[0], [v[0], v[1], v[2], v[3]])
    }).collect()
}

const OW: usize = 79; // 5040 bits
fn now() -> f64 { std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_secs_f64() }

/// bag 2 by layers with order-prefix bitsets; returns (per bag-2 order, number of bag-3 orders with a PC) and stats.
fn walk(ctx: &mut Ctx, start: Key, stats: &mut String) -> Vec<u16> {
    let mut prefs: Vec<Vec<[u8; 7]>> = vec![vec![[0u8; 7]]];
    let mut child: Vec<Vec<u16>> = Vec::new();
    for d in 0..7 {
        let mut nx: Vec<[u8; 7]> = Vec::new();
        let mut ch = vec![u16::MAX; prefs[d].len() * 8];
        for (pi, p) in prefs[d].iter().enumerate() {
            for c in 1..=7u8 {
                if p[..d].contains(&c) { continue; }
                let mut q = *p; q[d] = c; ch[pi * 8 + c as usize] = nx.len() as u16; nx.push(q);
            }
        }
        prefs.push(nx); child.push(ch);
    }
    let wd = |d: usize| (prefs[d].len() + 63) / 64;
    // SAMPLE2=S keeps every (5040/S)-th bag-2 order (a seeded stride); ok[d][i] marks prefixes of a kept order
    let s2: usize = std::env::var("SAMPLE2").ok().and_then(|s| s.parse().ok()).unwrap_or(5040);
    let mut ok: Vec<Vec<bool>> = (0..8).map(|d| vec![false; prefs[d].len()]).collect();
    {
        let step = (5040 / s2.max(1)).max(1);
        let off: usize = std::env::var("SAMPLE2_OFF").ok().and_then(|s| s.parse().ok()).unwrap_or(0) % step;
        let mut o = off;
        while o < 5040 {
            let mut idx = o; ok[7][idx] = true;
            for d in (0..7).rev() { let pi = (0..prefs[d].len()).find(|&pi| child[d][pi * 8 + prefs[7][o][d] as usize] == idx as u16).unwrap(); idx = pi; ok[d][idx] = true; }
            o += step;
        }
    }
    let mut cur_keys: Vec<Key> = vec![start];
    let mut cur_bits: Vec<u64> = vec![1u64];
    let mut m = vec![0u64; OW];
    let limit: usize = std::env::var("LIMIT7").ok().and_then(|s| s.parse().ok()).unwrap_or(usize::MAX);
    let t0 = now();
    for d in 0..7 {
        let (w0, w1) = (wd(d), wd(d + 1));
        let chd = &child[d];
        let mut ids: HashMap<Key, u32, FxBuild> = HashMap::default();
        let mut nkeys: Vec<Key> = Vec::new();
        let mut nbits: Vec<u64> = Vec::new();
        let mut edges = 0u64;
        for i in 0..cur_keys.len() {
            let k = cur_keys[i];
            for c in 1..=7u8 {
                for w in 0..w1 { m[w] = 0; }
                let mut any = 0u64;
                let b = &cur_bits[i * w0..(i + 1) * w0];
                for w in 0..w0 { let mut x = b[w]; while x != 0 { let t = x.trailing_zeros() as usize; x &= x - 1;
                    let q = chd[(w * 64 + t) * 8 + c as usize]; if q != u16::MAX && ok[d + 1][q as usize] { m[q as usize >> 6] |= 1 << (q & 63); any = 1; } } }
                if any == 0 { continue; }
                for (ck, _) in ctx.kids(k, c) {
                    assert!(ck != SUCC, "a PC inside bag 2");
                    edges += 1;
                    let q = *ids.entry(ck).or_insert_with(|| { nkeys.push(ck); nbits.resize(nbits.len() + w1, 0); nkeys.len() as u32 - 1 });
                    let nb = &mut nbits[q as usize * w1..(q as usize + 1) * w1];
                    for w in 0..w1 { nb[w] |= m[w]; }
                }
            }
        }
        *stats += &format!("\"U{}\":{},\"E{}\":{},\"t{}\":{:.1},", d + 1, nkeys.len(), d + 1, edges, d + 1, now() - t0);
        eprintln!("  depth {} states {} edges {} ({:.1}s) memo-bytes {}", d + 1, nkeys.len(), edges, now() - t0, nbits.len() * 8);
        cur_keys = nkeys; cur_bits = nbits;
    }
    // bag 3 for every state after the 7th bag-2 piece
    let mut memo = Memo { m: HashMap::default(), bytes: 0, nodes: 0 };
    let mut acc = vec![0u64; 5040 * OW];
    let (mut live, mut full, mut solved) = (0usize, 0usize, 0usize);
    let t1 = now();
    let n7 = cur_keys.len();
    // a seeded stride when LIMIT7 samples
    let stride = if limit < n7 { n7 / limit } else { 1 };
    let mut i = 0;
    while i < n7 {
        let r = solve(ctx, &mut memo, cur_keys[i], 7, 0);
        solved += 1;
        let mut mk = [0u64; OW];
        let mut cnt = 0;
        for j in 0..5040 { if r[j] >= 0 { mk[j >> 6] |= 1 << (j & 63); cnt += 1; } }
        if cnt > 0 { live += 1; }
        if cnt == 5040 { full += 1; }
        if cnt > 0 && stride == 1 {
            let b = &cur_bits[i * OW..(i + 1) * OW];
            for w in 0..OW { let mut x = b[w]; while x != 0 { let t = x.trailing_zeros() as usize; x &= x - 1;
                let a = &mut acc[(w * 64 + t) * OW..(w * 64 + t + 1) * OW]; for q in 0..OW { a[q] |= mk[q]; } } }
        }
        if solved % 20000 == 0 { eprintln!("  solved {} of {} ({:.0}s) memo {} nodes {}", solved, n7, now() - t1, memo.m.len(), memo.nodes); }
        i += stride;
    }
    *stats += &format!("\"solved7\":{},\"live7\":{},\"full7\":{},\"t_bag3\":{:.1},\"nodes\":{},\"memo\":{},", solved, live, full, now() - t1, memo.nodes, memo.m.len());
    if stride != 1 { return vec![]; }
    (0..5040).map(|o| acc[o * OW..(o + 1) * OW].iter().map(|x| x.count_ones()).sum::<u32>() as u16).collect()
}

fn run(l: &str, pm: &[Vec<u8>], rc: &mut Reach) -> String {
    let (name, rest) = l.split_once('#').expect("name#pieces");
    let rest = rest.split('\t').next().unwrap();
    let ps = pieces(rest);
    assert!(ps.len() == 6 || ps.len() == 7);
    let pconly = std::env::var("PCONLY").is_ok();
    let fs: String = l.split('\t').nth(1).unwrap_or("01").to_string();
    let (v0, v1) = if pconly { (String::new(), String::new()) } else { b1vec(&ps, rc, pm) };
    let mut rows = vec![0u16; 8];
    for p in &ps { for &c in &p.1 { rows[(c / 10) as usize] |= 1 << (c % 10); } }
    while rows.last() == Some(&0) { rows.pop(); }
    let hold = if ps.len() == 6 { (K.iter().position(|&k| !ps.iter().any(|p| p.0 == k)).unwrap() + 1) as u8 } else { NONE };
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let mut res = String::new();
    let t0 = std::time::Instant::now();
    for f in 0..2u8 {
        let want = if f == 0 { &v0 } else { &v1 };
        let skip = if std::env::var("B1ONLY").is_ok() { true } else if pconly { !fs.contains((b'0' + f) as char) } else { !want.bytes().any(|b| b != b'.') };
        if skip { res += &format!(",\"f{}\":null", f); continue; }
        let mut st = String::new();
        if let Some(n) = std::env::var("MC").ok().and_then(|s| s.parse::<usize>().ok()) {
            res += &format!(",\"f{}\":{{{}}}", f, mc(&mut ctx, key(&rows, 8, hold, f, -1, -1), n, pm).trim_end_matches(','));
            continue;
        }
        let per = walk(&mut ctx, key(&rows, 8, hold, f, -1, -1), &mut st);
        let n: u64 = per.iter().map(|&x| x as u64).sum();
        res += &format!(",\"f{}\":{{{}\"n\":{},\"per\":\"{}\"}}", f, st, n, if std::env::var("PER").is_ok() { per.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(",") } else { String::new() });
    }
    format!("{{\"name\":{:?},\"b1\":\"{}\",\"b1f\":\"{}\"{},\"secs\":{:.1}}}", name, v0, v1, res, t0.elapsed().as_secs_f64())
}

/// CSPIN_UB=1: the most attack any 8-line C-Spin PC route can send under the room rules, ignoring geometry:
/// clears summing to 8 lines, at most 3 T's (20 locks from 7-bags), a full TST and a later full TSD, the last clear a PC.
fn cspin_ub(left: i32, ts: i32, ph: u8, b2b: i32, combo: i32, path: &mut Vec<String>, best: &mut (i32, String), acc: i32) {
    if left == 0 { if ph == 2 && acc > best.0 { *best = (acc, path.join(" ")); } return; }
    if combo >= 0 { path.push("gap".into()); cspin_ub(left, ts, ph, b2b, -1, path, best, acc); path.pop(); }
    for lines in 1..=left.min(4) {
        for spin in 0..=2u8 {
            if spin > 0 && (ts == 0 || lines > 3) { continue; }
            if spin == 1 && lines > 2 { continue; }
            let nph = if spin == 2 && ((ph == 0 && lines == 3) || (ph == 1 && lines == 2)) { ph + 1 } else { ph };
            let (a, nb, nc) = lock_attack(b2b, combo, lines, spin, lines == left);
            path.push(format!("{}{}={}", lines, ["", "m", "T"][spin as usize], a));
            cspin_ub(left - lines, ts - (spin > 0) as i32, nph, nb, nc, path, best, acc + a);
            path.pop();
        }
    }
}
fn main() {
    if envc("CHECKMONO") { check_mono(); return; }
    if std::env::var("ENUM1").is_ok() { enum_bag1(); return; }
    if std::env::var("STAGE0").is_ok() { stage0(); return; }
    if std::env::var("RCIN").is_ok() { rcscore(); return; }
    if std::env::var("S1IN").is_ok() { s1score(); return; }
    if std::env::var("S2IN").is_ok() { s2score(); return; }
    if let Some(n) = std::env::var("DISCOVER").ok().and_then(|s| s.parse::<usize>().ok()) { discover(n); return; }
    if std::env::var("CSPIN_UB").is_ok() { let mut b = (i32::MIN, String::new()); cspin_ub(8, 3, 0, -1, -1, &mut vec![], &mut b, 0); println!("{} {}", b.0, b.1); return; }
    if let Some(n) = std::env::var("CHAIN").ok().and_then(|s| s.parse::<usize>().ok()) { println!("{}", chain_mc(n)); return; }
    if let Some(n) = std::env::var("BLIND").ok().and_then(|s| s.parse::<usize>().ok()) { println!("{}", blind_mc(n)); plprof::dump(); return; }
    if let Some(n) = std::env::var("TPLH").ok().and_then(|s| s.parse::<usize>().ok()) { tpl::harvest(n); return; }
    if let Ok(p) = std::env::var("TPLS") { tpl::score(&p); return; }
    if let Ok(p) = std::env::var("TPLW") { tpl::witness(&p); return; }
    if let Ok(p) = std::env::var("TPLP") { tpl::patterns(&p); return; }
    if let Ok(p) = std::env::var("TPLB") { tpl::bag1(&p); return; }
    if let Some(n) = std::env::var("UKX").ok().and_then(|s| s.parse::<usize>().ok()) { println!("{}", uk_exact(n)); return; }
    if let Some(n) = std::env::var("ONLINE").ok().and_then(|s| s.parse::<usize>().ok()) { println!("{}", online_mc(n)); return; }
    let lines: Vec<String> = std::io::stdin().lock().lines().map(|l| l.unwrap()).filter(|l| !l.is_empty()).collect();
    let nt: usize = std::env::var("JOBS").ok().and_then(|s| s.parse().ok()).unwrap_or(4);
    let lines = Arc::new(lines);
    let next = Arc::new(AtomicUsize::new(0));
    let out: Arc<Mutex<Vec<Option<String>>>> = Arc::new(Mutex::new(vec![None; lines.len()]));
    let mut hs = vec![];
    for _ in 0..nt {
        let (lines, next, out) = (lines.clone(), next.clone(), out.clone());
        hs.push(std::thread::Builder::new().stack_size(64 << 20).spawn(move || {
            let pm = perms();
            let mut rc = Reach { cache: HashMap::new() };
            loop {
                let i = next.fetch_add(1, Ordering::SeqCst);
                if i >= lines.len() { break; }
                let r = run(&lines[i], &pm, &mut rc);
                eprintln!("{}", &r[..r.len().min(400)]);
                out.lock().unwrap()[i] = Some(r);
                if rc.cache.len() > 200_000 { rc.cache.clear(); }
            }
        }).unwrap());
    }
    for h in hs { h.join().unwrap(); }
    let so = std::io::stdout(); let mut so = so.lock();
    for r in out.lock().unwrap().iter() { writeln!(so, "{}", r.as_ref().unwrap()).unwrap(); }
}

/// WITNESS=1 (with DEAL/MC, NOATK, TSPIN): after a deal answers yes, walk the solved memo and print one line of
/// placements as JSON to stderr: per lock the piece, its cells (y*10+x in the frame before the lock), whether the hold
/// was used, the board rows before it, lines cleared and the engine spin code. Debug output, not an artefact.
fn witness(ctx: &mut Ctx, memo: &mut Flat, start: Key, seq: &[u8; 14]) -> String {
    let mut k = start;
    let mut out: Vec<String> = Vec::new();
    for depth in 0..14 {
        let (rows, h, hold, f, _, _) = unkey(k);
        let tsf = (k >> 98 & 3) as u8;
        let c = seq[depth];
        // candidates: (piece, via_hold, new hold, cells) or a hold-only move
        let mut cand: Vec<(u8, bool, u8, Option<[u8; 4]>)> = Vec::new();
        for cells in placements(ctx.gen, &rows, K[(c - 1) as usize], h).iter() { cand.push((c, false, hold, Some(*cells))); }
        if f == 0 {
            if hold == NONE { cand.push((c, true, c, None)); }
            else { for cells in placements(ctx.gen, &rows, K[(hold - 1) as usize], h).iter() { cand.push((hold, true, c, Some(*cells))); } }
        }
        let mut chosen = None;
        for (p, vh, nhold, cells) in cand {
            let (ck, lines, spin) = match cells {
                None => (key(&rows, h, c, 1, -1, -1) | (tsf as u128) << 98, 0, 0),
                Some(cells) => {
                    let pk = K[(p - 1) as usize];
                    let nh = apply(&rows, &cells, h, &mut ctx.tmp);
                    let lines = h - nh;
                    let empty = ctx.tmp.is_empty();
                    if empty && nh > 0 { continue; }
                    if !empty && !cols_ok(&ctx.tmp, nh) { continue; }
                    let sp = if pk == b'T' && lines > 0 { ctx.sc.spin_of(&rows, &cells) } else { 0 };
                    let ts = ts_step(tsf, lines, lines >= 2 && pk == b'T' && sp == 2);
                    if empty { if !ts_done(ts) { continue; } (SUCC, lines, sp) }
                    else { (key(&ctx.tmp.clone(), nh, nhold, 0, -1, -1) | (ts as u128) << 98, lines, sp) }
                }
            };
            let ok = ck == SUCC || seq_solve(ctx, memo, ck, seq, depth + 1, true) >= 0;
            if ok { chosen = Some((ck, p, vh, cells, lines, spin)); break; }
        }
        let (ck, p, vh, cells, lines, spin) = chosen.expect("witness: no child keeps the yes");
        out.push(format!("{{\"d\":{},\"dealt\":\"{}\",\"piece\":\"{}\",\"hold_used\":{},\"cells\":{},\"rows\":{:?},\"h\":{},\"lines\":{},\"spin\":{},\"tspins\":{}}}",
            depth, K[(c - 1) as usize] as char, K[(p - 1) as usize] as char, vh,
            match cells { Some(c) => format!("{:?}", c), None => "null".into() }, rows, h, lines, spin, if ck == SUCC { if ttd() { 3 } else { tspin() as u128 } } else { ck >> 98 & 3 }));
        if ck == SUCC { break; }
        k = ck;
    }
    format!("[{}]", out.join(","))
}

// ───────── CHAIN: PC chains inside the first 20 locks (yachi 2026-12-07: 「搵攻擊勁過 cspin then pc 嘅 opening」) ─────────
// From an empty board, the player picks a frame height h from H_SET (default 2,4) whenever the board is empty, and must
// clear exactly that frame to empty (a Perfect Clear, +10). Hold, B2B and combo carry across PCs. At most CHAIN_LOCKS
// (20) locks. Value = total attack of the best chain; stopping on an empty board is worth 0 more; a frame left
// unfinished is worth nothing (the chain must end empty). Clairvoyant over the dealt 28 pieces: an upper bound.
const CDEAD: i32 = -10_000;
/// START="r0/r1/..." (bottom row first, '.' empty, any other char filled; column 0 = bit 0)
fn start_board() -> Option<Vec<u16>> {
    std::env::var("START").ok().map(|s| s.split('/').map(|r| { assert_eq!(r.len(), 10); r.bytes().enumerate().fold(0u16, |a, (x, c)| if c == b'.' { a } else { a | 1 << x }) }).collect())
}
fn chain_locks() -> usize { std::env::var("CHAIN_LOCKS").ok().and_then(|s| s.parse().ok()).unwrap_or(20) }
impl Ctx {
    fn place_c(&mut self, rows: &[u16], h: i32, p: u8, b2b: i32, combo: i32, nhold: u8, nf: u8, ph: u8, out: &mut Set) {
        let pk = K[(p - 1) as usize];
        let list = placements(self.gen, rows, pk, h);
        for cells in list.iter() {
            let nh = apply(rows, cells, h, &mut self.tmp);
            let lines = h - nh;
            let empty = self.tmp.is_empty();
            if empty && nh > 0 { continue; }
            if !empty && !cols_ok(&self.tmp, nh) { continue; }
            let spin = if lines > 0 && pk == b'T' { self.sc.spin_of(rows, cells) } else { 0 };
            let (a, nb, nc) = lock_attack(b2b, combo, lines, spin, empty);
            // CSPIN=1: phase (bits 98-99) 0 -> 1 on a full TST, 1 -> 2 on a later full TSD (looser than C-Spin)
            let nph = if cspin() && spin == 2 && ((ph == 0 && lines == 3) || (ph == 1 && lines == 2)) { ph + 1 } else { ph };
            let k = (if empty { key(&[], 0, nhold, nf, nb, nc) } else { key(&self.tmp, nh, nhold, nf, nb, nc) }) | (nph as u128) << 98;
            if nph != ph && std::env::var("DBGPH").is_ok() { eprintln!("PH {}->{} lines {} rows {:?}", ph, nph, lines, rows); }
            if pk == b'T' && lines >= 2 && std::env::var("DBGT").is_ok() { eprintln!("T lines {} spin {} ph {}", lines, spin, ph); }
            let e = out.entry(k).or_insert(i32::MIN);
            if a > *e { *e = a; }
        }
    }
    fn chain_kids(&mut self, k: Key, c: u8) -> Vec<(Key, i32)> {
        let mut nx: Set = HashMap::default();
        let (rows, h, hold, f, b2b, combo) = unkey(k);
        let ph = (k >> 98 & 3) as u8;
        self.place_c(&rows, h, c, b2b, combo, hold, 0, ph, &mut nx);
        if f == 0 {
            if hold == NONE { nx.entry(key(&rows, h, c, 1, b2b, combo) | (ph as u128) << 98).or_insert(0); }
            else { self.place_c(&rows, h, hold, b2b, combo, c, 0, ph, &mut nx); }
        }
        nx.into_iter().collect()
    }
}
fn cspin() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("CSPIN").map(|v| v == "1").unwrap_or(false)) }
fn with_h(k: Key, h: i32) -> Key { (k & !(15u128 << 80)) | (h as u128) << 80 }
fn chain(ctx: &mut Ctx, memo: &mut HashMap<(Key, u8), i16, FxBuild>, k: Key, seq: &[u8], depth: usize, hs: &[i32]) -> i32 {
    let h = (k >> 80 & 15) as i32;
    let hold = (k >> 84 & 7) as u8;
    let locks = depth - (hold != NONE) as usize;
    let rem = chain_locks().saturating_sub(locks);
    if let Some(&v) = memo.get(&(k, depth as u8)) { return v as i32; }
    let ph = (k >> 98 & 3) as usize;
    if cspin() && ph < 2 {
        // sound prune: the T's still to come (dealt inside the lock budget, or held) must cover the missing spins
        let end = (depth + rem + 1).min(seq.len());
        let ts = seq[depth.min(end)..end].iter().filter(|&&c| K[(c - 1) as usize] == b'T').count() + (hold != NONE && K[(hold - 1) as usize] == b'T') as usize;
        if ts < 2 - ph { memo.insert((k, depth as u8), CDEAD as i16); return CDEAD; }
    }
    let v = if h == 0 {
        let mut best = if cspin() && ph < 2 { CDEAD } else { 0 };
        for &nh in hs { if (10 * nh as usize) <= 4 * rem { let v = chain(ctx, memo, with_h(k, nh), seq, depth, hs); best = best.max(v); } }
        best
    } else {
        let filled = (k & ((1u128 << 80) - 1)).count_ones() as usize;
        let need = (10 * h as usize - filled) / 4;
        if need > rem || depth >= seq.len() { CDEAD } else {
            let mut best = CDEAD;
            for (ck, a) in ctx.chain_kids(k, seq[depth]) {
                let v = chain(ctx, memo, ck, seq, depth + 1, hs);
                if v > CDEAD && a + v > best { best = a + v; }
            }
            best
        }
    };
    memo.insert((k, depth as u8), v as i16);
    v
}
/// the best chain as text: frame picks [h] and each lock's attack (+a), PCs marked *
thread_local! { static CWIT: std::cell::RefCell<Vec<String>> = std::cell::RefCell::new(Vec::new()); }
/// CHAIN_WIT=1: one lock of the chosen chain as JSON (debug output, not an artefact): the piece placed, its cells
/// (y*10+x in the frame before the lock), whether hold was used, the board rows before it, the frame height, lines
/// cleared, the engine spin code and the lock's attack. The cells are found by re-placing the piece and matching the
/// child key's board, frame and hold, so any cells giving that same child are equally valid.
fn chain_wit_step(ctx: &mut Ctx, k: Key, c: u8, ck: Key, a: i32, depth: usize) -> String {
    let (rows, h, hold, _f, _, _) = unkey(k);
    let (rows2, h2, hold2, _, _, _) = unkey(ck);
    let mut cand: Vec<(u8, bool, u8)> = vec![(c, false, hold)];
    if hold != NONE { cand.push((hold, true, c)); }
    for (p, vh, nhold) in cand {
        if nhold != hold2 { continue; }
        for cells in placements(ctx.gen, &rows, K[(p - 1) as usize], h).iter() {
            let nh = apply(&rows, cells, h, &mut ctx.tmp);
            if nh != h2 || ctx.tmp != rows2 { continue; }
            let pk = K[(p - 1) as usize];
            let sp = if pk == b'T' && h - nh > 0 { ctx.sc.spin_of(&rows, cells) } else { 0 };
            return format!("{{\"d\":{},\"dealt\":\"{}\",\"piece\":\"{}\",\"hold_used\":{},\"cells\":{:?},\"rows\":{:?},\"h\":{},\"lines\":{},\"spin\":{},\"atk\":{}}}",
                depth, K[(c - 1) as usize] as char, pk as char, vh, cells, rows, h, h - nh, sp, a);
        }
    }
    // a hold-only move (the dealt piece goes to an empty hold)
    format!("{{\"d\":{},\"dealt\":\"{}\",\"piece\":null,\"hold_used\":true,\"cells\":null,\"rows\":{:?},\"h\":{},\"lines\":0,\"spin\":0,\"atk\":{}}}",
        depth, K[(c - 1) as usize] as char, rows, h, a)
}
fn chain_route(ctx: &mut Ctx, memo: &mut HashMap<(Key, u8), i16, FxBuild>, mut k: Key, seq: &[u8], mut depth: usize, hs: &[i32]) -> String {
    CWIT.with(|b| b.borrow_mut().clear());
    let mut s = String::new();
    loop {
        let v = chain(ctx, memo, k, seq, depth, hs);
        let h = (k >> 80 & 15) as i32;
        if h == 0 {
            if v == 0 { break; }
            let nh = *hs.iter().find(|&&nh| { let kk = with_h(k, nh); memo.get(&(kk, depth as u8)).map(|&x| x as i32) == Some(v) }).unwrap();
            s += &format!("[{}]", nh); k = with_h(k, nh); continue;
        }
        let c = seq[depth];
        let (ck, a) = ctx.chain_kids(k, c).into_iter().find(|&(ck, a)| { let w = chain(ctx, memo, ck, seq, depth + 1, hs); w > CDEAD && a + w == v }).unwrap();
        let ch = ck >> 80 & 15 == 0 && ck & ((1u128 << 80) - 1) == 0;
        let held = ck >> 87 & 1 == 1;
        if std::env::var("CHAIN_WIT").is_ok() { let w = chain_wit_step(ctx, k, c, ck, a, depth); CWIT.with(|b| b.borrow_mut().push(w)); }
        s += &format!("{}{}{} ", K[(c - 1) as usize] as char, if held { "h" } else if a > 0 { "" } else { "" }, if a > 0 { format!("+{}{}", a, if ch { "*" } else { "" }) } else { String::new() });
        k = ck; depth += 1;
    }
    s
}
// ───────── CHAIN B&B (BB=1): threshold search with a sound attack upper bound (Neon r13) ─────────
// UB(state) = 10·P_max + DP, where P_max bounds the Perfect Clears left and the DP maximises lock_attack over
// (locks left, lines left, T's left, I's left, b2b, combo): a T-spin needs a T, a quad an I, a plain clear any piece,
// and the lines are bounded by cells, L = (filled + 4·locks)/10. Every relaxation only raises the bound, so a branch
// whose bound is under the threshold cannot reach it.
struct CUb { v: Vec<i16>, lmax: usize }
impl CUb {
    fn new(rmax: usize) -> CUb { let lmax = (80 + 4 * rmax) / 10 + 1; CUb { v: vec![-1; (rmax + 1) * (lmax + 1) * 36 * 22 * 22], lmax } }
    fn f(&mut self, r: usize, l: usize, t: usize, i: usize, b: i32, c: i32) -> i32 {
        if r == 0 { return 0; }
        let (bi, ci) = ((b + 1).min(21) as usize, (c + 1).min(21) as usize);
        let ix = ((((r * (self.lmax + 1) + l) * 6 + t) * 6 + i) * 22 + bi) * 22 + ci;
        if self.v[ix] >= 0 { return self.v[ix] as i32; }
        let mut best = self.f(r - 1, l, t, i, b, -1);
        for x in 1..=l.min(3) as i32 {
            let (a, nb, nc) = lock_attack(b, c, x, 0, false); best = best.max(a + self.f(r - 1, l - x as usize, t, i, nb, nc));
            if t > 0 {
                let (a, nb, nc) = lock_attack(b, c, x, 2, false); best = best.max(a + self.f(r - 1, l - x as usize, t - 1, i, nb, nc));
                if x <= 2 { let (a, nb, nc) = lock_attack(b, c, x, 1, false); best = best.max(a + self.f(r - 1, l - x as usize, t - 1, i, nb, nc)); }
            }
        }
        if i > 0 && l >= 4 { let (a, nb, nc) = lock_attack(b, c, 4, 0, false); best = best.max(a + self.f(r - 1, l - 4, t, i - 1, nb, nc)); }
        self.v[ix] = best as i16; best
    }
    fn bound(&mut self, k: Key, seq: &[u8], depth: usize, hs: &[i32]) -> i32 {
        let h = (k >> 80 & 15) as usize;
        let hold = (k >> 84 & 7) as u8;
        let rem = chain_locks().saturating_sub(depth - (hold != NONE) as usize);
        let filled = (k & ((1u128 << 80) - 1)).count_ones() as usize;
        let end = (depth + rem + 1).min(seq.len());
        let cnt = |p: u8| seq[depth.min(end)..end].iter().filter(|&&c| K[(c - 1) as usize] == p).count() + (hold != NONE && K[(hold - 1) as usize] == p) as usize;
        let (t, i) = (cnt(b'T').min(5), cnt(b'I').min(5));
        let minlen = hs.iter().map(|&x| (10 * x as usize + 3) / 4).min().unwrap();
        let j1 = if h > 0 { (10 * h).saturating_sub(filled) / 4 } else { minlen };
        let pmax = if j1 <= rem { 1 + (rem - j1) / minlen } else { 0 };
        let l = ((filled + 4 * rem) / 10).min(self.lmax);
        10 * pmax as i32 + self.f(rem, l, t, i, (k >> 88 & 31) as i32 - 1, (k >> 93 & 31) as i32 - 1)
    }
}
type BMemo = HashMap<(Key, u8), (i16, i16), FxBuild>;
/// Some(v) with v >= need achievable from here (v is an achieved total), or None if nothing >= need is.
fn csolve(ctx: &mut Ctx, ub: &mut CUb, memo: &mut BMemo, k: Key, seq: &[u8], depth: usize, hs: &[i32], need: i32) -> Option<i32> {
    let h = (k >> 80 & 15) as i32;
    let hold = (k >> 84 & 7) as u8;
    let rem = chain_locks().saturating_sub(depth - (hold != NONE) as usize);
    let ph = (k >> 98 & 3) as usize;
    let mk = (k, depth as u8);
    let (lo, hi) = match memo.get(&mk) { Some(&e) => e, None => {
        let mut hi = ub.bound(k, seq, depth, hs);
        if cspin() && ph < 2 {
            let end = (depth + rem + 1).min(seq.len());
            let ts = seq[depth.min(end)..end].iter().filter(|&&c| K[(c - 1) as usize] == b'T').count() + (hold != NONE && K[(hold - 1) as usize] == b'T') as usize;
            if ts < 2 - ph { hi = CDEAD; }
        }
        if h > 0 { let filled = (k & ((1u128 << 80) - 1)).count_ones() as usize; if (10 * h as usize - filled) / 4 > rem || depth >= seq.len() { hi = CDEAD; } }
        (CDEAD as i16, hi.min(i16::MAX as i32) as i16)
    }};
    if lo as i32 >= need { return Some(lo as i32); }
    if (hi as i32) < need { memo.insert(mk, (lo, hi)); return None; }
    let mut found = None;
    if h == 0 {
        if !(cspin() && ph < 2) && need <= 0 { found = Some(0); }
        else { for &nh in hs { if (10 * nh as usize) <= 4 * rem { if let Some(v) = csolve(ctx, ub, memo, with_h(k, nh), seq, depth, hs, need) { found = Some(v); break; } } } }
    } else {
        let mut kids: Vec<(i32, Key, i32)> = ctx.chain_kids(k, seq[depth]).into_iter().map(|(ck, a)| (a + ub.bound(ck, seq, depth + 1, hs), ck, a)).filter(|e| e.0 >= need).collect();
        kids.sort_unstable_by(|x, y| y.0.cmp(&x.0));
        for (_, ck, a) in kids { if let Some(w) = csolve(ctx, ub, memo, ck, seq, depth + 1, hs, need - a) { found = Some(a + w); break; } }
    }
    let e = match found { Some(v) => ((lo as i32).max(v) as i16, hi), None => (lo, (need - 1).min(hi as i32) as i16) };
    memo.insert(mk, e);
    found
}
fn bb_best(ctx: &mut Ctx, ub: &mut CUb, memo: &mut BMemo, start: Key, seq: &[u8], hs: &[i32]) -> i32 {
    let mut best = CDEAD;
    let mut need = if cspin() { 1 } else { 0 };
    let t0 = now();
    while let Some(v) = csolve(ctx, ub, memo, start, seq, 0, hs, need) { best = v; need = v + 1; if std::env::var("BBV").is_ok() { eprintln!("  pass ok v={} states={} {:.1}s", v, memo.len(), now() - t0); } }
    best
}
fn bb_route(ctx: &mut Ctx, ub: &mut CUb, memo: &mut BMemo, mut k: Key, seq: &[u8], mut depth: usize, hs: &[i32], mut v: i32) -> String {
    let mut s = String::new();
    loop {
        let h = (k >> 80 & 15) as i32;
        let ph = (k >> 98 & 3) as usize;
        if h == 0 {
            if v == 0 && !(cspin() && ph < 2) { break; }
            let nh = *hs.iter().find(|&&nh| csolve(ctx, ub, memo, with_h(k, nh), seq, depth, hs, v).is_some()).unwrap();
            s += &format!("[{}]", nh); k = with_h(k, nh); continue;
        }
        let c = seq[depth];
        let (ck, a) = ctx.chain_kids(k, c).into_iter().find(|&(ck, a)| csolve(ctx, ub, memo, ck, seq, depth + 1, hs, v - a).is_some()).unwrap();
        let ch = ck >> 80 & 15 == 0 && ck & ((1u128 << 80) - 1) == 0;
        let held = ck >> 87 & 1 == 1;
        if std::env::var("CHAIN_WIT").is_ok() { let w = chain_wit_step(ctx, k, c, ck, a, depth); CWIT.with(|b| b.borrow_mut().push(w)); }
        s += &format!("{}{}{} ", K[(c - 1) as usize] as char, if held { "h" } else { "" }, if a > 0 { format!("+{}{}", a, if ch { "*" } else { "" }) } else { String::new() });
        k = ck; depth += 1; v -= a;
    }
    s
}
fn chain_mc(n: usize) -> String {
    let pm = perms();
    let hs: Vec<i32> = std::env::var("H_SET").unwrap_or("2,4".into()).split(',').map(|x| x.parse().unwrap()).collect();
    let mut x: u64 = std::env::var("MC_SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(12345);
    let mut rnd = || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let mut hist: std::collections::BTreeMap<i32, u32> = Default::default();
    let skip: usize = std::env::var("MC_SKIP").ok().and_then(|s| s.parse().ok()).unwrap_or(0);
    let mut dead = 0u32;
    let t0 = now();
    for di in 0..n {
        let mut seq = Vec::with_capacity(28);
        for _ in 0..4 { let a = (rnd() % 5040) as usize; for i in 0..7 { seq.push(K.iter().position(|&k| k == pm[a][i]).unwrap() as u8 + 1); } }
        if di < skip { continue; }
        let t = now();
        if let Some(st) = start_board() {
            // template-constrained (START): bag 1 already stands as the template board, as drawn (hand 0) and mirrored
            // (hand 1); bags 2+ are this deal's; every frame in START_H is tried from that board
            let sh: Vec<i32> = std::env::var("START_H").unwrap_or("6,8".into()).split(',').map(|x| x.parse().unwrap()).collect();
            let mut out = Vec::new();
            let mut best = CDEAD;
            for hand in 0..2 {
                let rows: Vec<u16> = st.iter().map(|&r| if hand == 0 { r } else { (0..10).fold(0u16, |a, x| a | (((r >> x) & 1) << (9 - x))) }).collect();
                let mut memo: HashMap<(Key, u8), i16, FxBuild> = HashMap::default();
                let mut hb = CDEAD; let mut hr = String::from("none"); let mut hw = String::new();
                for &nh in &sh {
                    if (nh as usize) < rows.len() { continue; }
                    let k0 = key(&rows, nh, NONE, 0, -1, -1);
                    let v = chain(&mut ctx, &mut memo, k0, &seq, 7, &hs);
                    if v > hb { hb = v; hr = format!("[{}]{}", nh, chain_route(&mut ctx, &mut memo, k0, &seq, 7, &hs)); hw = CWIT.with(|b| b.borrow().join(",")); }
                }
                if std::env::var("CHAIN_WIT").is_ok() && hb > CDEAD { eprintln!("CWIT {} hand{} start {:?} [{}]", di, hand, rows, hw); }
                best = best.max(hb);
                out.push(format!("hand{} {} {}", hand, hb, hr));
            }
            if best > CDEAD { *hist.entry(best).or_insert(0) += 1; } else { dead += 1; }
            eprintln!("DEAL {} {} atk {} {:.1}s  {}", di, seq.iter().map(|&c| K[(c - 1) as usize] as char).collect::<String>(), best, now() - t, out.join(" | "));
            continue;
        }
        let start = key(&[], 0, NONE, 0, -1, -1);
        let (v, states, route) = if std::env::var("BB").map(|x| x == "1").unwrap_or(false) {
            let mut ub = CUb::new(chain_locks());
            let mut memo: BMemo = HashMap::default();
            let v = bb_best(&mut ctx, &mut ub, &mut memo, start, &seq, &hs);
            let route = if v > CDEAD { bb_route(&mut ctx, &mut ub, &mut memo, start, &seq, 0, &hs, v) } else { "none".into() };
            (v, memo.len(), route)
        } else {
            let mut memo: HashMap<(Key, u8), i16, FxBuild> = HashMap::default();
            let v = chain(&mut ctx, &mut memo, start, &seq, 0, &hs);
            let route = if v > CDEAD { chain_route(&mut ctx, &mut memo, start, &seq, 0, &hs) } else { "none".into() };
            (v, memo.len(), route)
        };
        if v > CDEAD { *hist.entry(v).or_insert(0) += 1; } else { dead += 1; }
        eprintln!("DEAL {} {} atk {} states {} {:.1}s  {}", di, seq.iter().map(|&c| K[(c - 1) as usize] as char).collect::<String>(), v, states, now() - t, route);
        if std::env::var("CHAIN_WIT").is_ok() { CWIT.with(|b| eprintln!("CWIT {} [{}]", di, b.borrow().join(","))); }
    }
    let m = (n - skip.min(n)) as f64;
    // E over the deals that have a route; dead = deals with none (a C-Spin route needs two T's, a PC needs an end)
    let e: f64 = hist.iter().map(|(&k, &c)| k as f64 * c as f64).sum::<f64>() / (m - dead as f64).max(1.0);
    let ge = |t: i32| hist.iter().filter(|(&k, _)| k >= t).map(|(_, &c)| c).sum::<u32>();
    format!("{{\"h_set\":{:?},\"locks\":{},\"n\":{},\"E\":{:.3},\"ge24\":{},\"ge29\":{},\"dead\":{},\"hist\":{:?},\"t\":{:.1}}}", hs, chain_locks(), m, e, ge(24), ge(29), dead, hist, now() - t0)
}
// ───────── ONLINE (ONLINE=N): a non-clairvoyant policy for the PC chain, hold + PREVIEW (5) pieces seen ─────────
// Each decision: the current piece, the hold and the next PREVIEW pieces are known; the rest is sampled PIMC_N times
// consistent with 7-bags (the remainder of the current bag shuffled, then fresh bags). For each move of the current
// piece, value = its lock attack + mean over samples of seg(): the best attack still to come inside the current frame,
// ending on its Perfect Clear (+1 if B2B is live then), 0 if the sample cannot finish it inside the lock budget. On an
// empty board the frame is chosen from H_SET the same way. If every move is dead in every sample the deal stops and
// scores what was sent so far. Score = attack over the first CHAIN_LOCKS locks. Same deals as CHAIN (same MC_SEED).
/// ONLINE_PC=1: seg answers only "can this sample still finish the frame's Perfect Clear" (0 yes, CDEAD no), with the
/// first witness ending the search, and the policy ranks moves by that count first, attack second.
fn online_pc() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("ONLINE_PC").is_ok()) }
fn seg(ctx: &mut Ctx, memo: &mut HashMap<(Key, u8), i16, FxBuild>, k: Key, seq: &[u8], depth: usize) -> i32 {
    let h = (k >> 80 & 15) as i32;
    if h == 0 { let b2b = (k >> 88 & 31) as i32 - 1; return if b2b >= 0 { 1 } else { 0 }; }
    if let Some(&v) = memo.get(&(k, depth as u8)) { return v as i32; }
    let hold = (k >> 84 & 7) as u8;
    let locks = depth - (hold != NONE) as usize;
    let rem = chain_locks().saturating_sub(locks);
    let filled = (k & ((1u128 << 80) - 1)).count_ones() as usize;
    let need = (10 * h as usize - filled) / 4;
    let v = if need > rem || depth >= seq.len() { CDEAD } else {
        let mut best = CDEAD;
        for (ck, a) in ctx.chain_kids(k, seq[depth]) {
            let w = seg(ctx, memo, ck, seq, depth + 1);
            if w > CDEAD && a + w > best { best = a + w; if online_pc() { best = 0; break; } }
        }
        best
    };
    memo.insert((k, depth as u8), v as i16);
    v
}
/// START_LINE=<cands.tsv line> (+ START_F=0|1): the online deal starts on that bag-1 board inside an 8-row frame, the
/// missing kind (a 6-piece board) in the hold, at depth 7 (bag 1 consumed; its order does not matter to play from here).
/// Without it, from an empty board. FIRST_PC=1 stops a deal at its first Perfect Clear.
fn online_start() -> (Key, usize) {
    // START_HEX=<occupancy hex>[:P] (the S2IN board token; P = the piece already in hold): the same start from the
    // board's cells alone (play from here reads rows + hold only, never which piece owns a cell)
    if let Ok(t) = std::env::var("START_HEX") {
        let (hx, held) = match t.split_once(':') { Some((h, p)) => (h.to_string(), K.iter().position(|&c| c == p.as_bytes()[0]).expect("held piece") as u8 + 1), None => (t.clone(), NONE) };
        let occ = u128::from_str_radix(&hx, 16).expect("hex board");
        let mut rows = vec![0u16; 8];
        for c in 0..80 { if occ >> c & 1 == 1 { rows[c / 10] |= 1 << (c % 10); } }
        while rows.last() == Some(&0) { rows.pop(); }
        let f: u8 = std::env::var("START_F").ok().and_then(|s| s.parse().ok()).unwrap_or(0);
        return (key(&rows, 8, held, f, -1, -1), 7);
    }
    let Ok(l) = std::env::var("START_LINE") else { return (key(&[], 0, NONE, 0, -1, -1), 0) };
    let rest = l.split_once('#').expect("name#pieces").1.split('\t').next().unwrap();
    let ps = pieces(rest);
    assert!(ps.len() == 6 || ps.len() == 7);
    let mut rows = vec![0u16; 8];
    for p in &ps { for &c in &p.1 { rows[(c / 10) as usize] |= 1 << (c % 10); } }
    while rows.last() == Some(&0) { rows.pop(); }
    let hold = if ps.len() == 6 { (K.iter().position(|&k| !ps.iter().any(|p| p.0 == k)).unwrap() + 1) as u8 } else { NONE };
    let f: u8 = std::env::var("START_F").ok().and_then(|s| s.parse().ok()).unwrap_or(0);
    (key(&rows, 8, hold, f, -1, -1), 7)
}
fn online_mc(n: usize) -> String {
    let pm = perms();
    let hs: Vec<i32> = std::env::var("H_SET").unwrap_or("2,4".into()).split(',').map(|x| x.parse().unwrap()).collect();
    let seed0: u64 = std::env::var("MC_SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(12345);
    let mut x: u64 = seed0;
    let mut rnd = || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
    let npimc: usize = std::env::var("PIMC_N").ok().and_then(|s| s.parse().ok()).unwrap_or(32);
    let prev: usize = std::env::var("PREVIEW").ok().and_then(|s| s.parse().ok()).unwrap_or(5);
    let skip: usize = std::env::var("MC_SKIP").ok().and_then(|s| s.parse().ok()).unwrap_or(0);
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let nthreads: usize = std::env::var("THREADS").ok().and_then(|s| s.parse().ok()).unwrap_or_else(|| std::thread::available_parallelism().map(|x| x.get()).unwrap_or(1));
    let mut ctxs: Vec<Ctx> = (0..nthreads.max(1)).map(|_| Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 }).collect();
    let mut hist: std::collections::BTreeMap<i32, u32> = Default::default();
    let (mut pc1, mut pc2) = (0u32, 0u32);
    let t0 = now();
    for di in 0..n {
        let mut seq = Vec::with_capacity(28);
        for _ in 0..4 { let a = (rnd() % 5040) as usize; for i in 0..7 { seq.push(K.iter().position(|&k| k == pm[a][i]).unwrap() as u8 + 1); } }
        if di < skip { continue; }
        if std::env::var("ONLY").ok().map_or(false, |o| !o.split(',').any(|x| x.parse::<usize>().ok() == Some(di))) { continue; }
        let t = now();
        let (mut k, mut depth) = online_start();
        let (mut score, mut pcs) = (0i32, 0u32);
        let mut route = String::new();
        let mut stop = "locks";
        let mut owit: Vec<String> = Vec::new();
        loop {
            let hold = (k >> 84 & 7) as u8;
            let locks = depth - (hold != NONE) as usize;
            let rem = chain_locks().saturating_sub(locks);
            if rem == 0 || depth >= seq.len() { break; }
            // samples: known = seq[..=depth+prev], the rest drawn per bag
            let known = (depth + 1 + prev).min(seq.len());
            let mut samples: Vec<Vec<u8>> = Vec::with_capacity(npimc);
            for s in 0..npimc {
                let mut y: u64 = seed0 ^ (di as u64).wrapping_mul(0x9E3779B97F4A7C15) ^ (depth as u64).wrapping_mul(0xBF58476D1CE4E5B9) ^ (s as u64 + 1).wrapping_mul(0x94D049BB133111EB);
                let mut r = || { y ^= y << 13; y ^= y >> 7; y ^= y << 17; y };
                let mut sq: Vec<u8> = seq[..known].to_vec();
                while sq.len() < 28 {
                    let b = sq.len() / 7;
                    let mut left: Vec<u8> = (1..=7u8).filter(|p| !sq[7 * b..].contains(p)).collect();
                    for i in (1..left.len()).rev() { let j = (r() % (i as u64 + 1)) as usize; left.swap(i, j); }
                    sq.extend(left);
                }
                samples.push(sq);
            }
            let h = (k >> 80 & 15) as i32;
            // seg reads at most need+1 pieces past depth (each lock fills 4 cells, one hold), so samples equal on that
            // prefix give the same value: keep one per distinct prefix with its multiplicity (exact, fewer solves)
            let filled = (k & ((1u128 << 80) - 1)).count_ones() as usize;
            let needmax = if h == 0 { 10 * *hs.iter().max().unwrap() as usize / 4 } else { (10 * h as usize - filled) / 4 };
            let cut = (depth + needmax + 2).min(28);
            let mut grp: Vec<(Vec<u8>, i64)> = Vec::new();
            for sq in samples { match grp.iter_mut().find(|g| g.0[..cut] == sq[..cut]) { Some(g) => g.1 += 1, None => grp.push((sq, 1)) } }
            let samples = grp;
            // candidate next states: frame picks on an empty board, else the moves of the current piece
            let cands: Vec<(Key, i32, usize)> = if h == 0 {
                hs.iter().filter(|&&nh| 10 * nh as usize <= 4 * rem).map(|&nh| (with_h(k, nh), 0, depth)).collect()
            } else { ctx.chain_kids(k, seq[depth]).into_iter().map(|(ck, a)| (ck, a, depth + 1)).collect() };
            if cands.is_empty() { stop = "budget"; break; }
            let mut tot = vec![0i64; cands.len()];
            let mut alive = vec![0u32; cands.len()];
            // samples split over THREADS worker threads, each with its own Ctx (spin cache kept across decisions)
            let nt = ctxs.len();
            let parts: Vec<(Vec<i64>, Vec<u32>)> = std::thread::scope(|sc| {
                let hs: Vec<_> = ctxs.iter_mut().enumerate().map(|(ti, c)| {
                    let (samples, cands) = (&samples, &cands);
                    sc.spawn(move || {
                        let mut tt = vec![0i64; cands.len()]; let mut aa = vec![0u32; cands.len()];
                        let mut flat = if online_pc() { Some(Flat::new()) } else { None };
                        for (sq, m) in samples.iter().skip(ti).step_by(nt) {
                            if let Some(fl) = flat.as_mut() {
                                // ONLINE_PC: the pruned first-hit solver over this sample's bags 2-3; b2b/combo dropped from
                                // the key (they change attack, never whether a PC exists), so more states share the memo
                                fl.clear();
                                let mut arr = [0u8; 14]; arr.copy_from_slice(&sq[7..21]);
                                for (i, &(ck, _, d)) in cands.iter().enumerate() {
                                    let (rows, h2, hold2, f2, _, _) = unkey(ck);
                                    let ok = if h2 == 0 { true } else if d >= 21 { false } else {
                                        let sk = key(&rows, h2, hold2, f2, -1, -1) | (ck & (3u128 << 98));
                                        seq_solve(c, fl, sk, &arr, d - 7, true) >= 0
                                    };
                                    if ok { aa[i] += *m as u32; }
                                }
                                continue;
                            }
                            let mut memo: HashMap<(Key, u8), i16, FxBuild> = HashMap::default();
                            for (i, &(ck, _, d)) in cands.iter().enumerate() {
                                let w = seg(c, &mut memo, ck, sq, d);
                                if w > CDEAD { tt[i] += w as i64 * m; aa[i] += *m as u32; }
                            }
                        }
                        (tt, aa)
                    })
                }).collect();
                hs.into_iter().map(|h| h.join().unwrap()).collect()
            });
            for (tt, aa) in parts { for i in 0..cands.len() { tot[i] += tt[i]; alive[i] += aa[i]; } }
            let bi = (0..cands.len()).max_by_key(|&i| if online_pc() { (alive[i] as i64, cands[i].1 as i64, std::cmp::Reverse(i)) } else { (cands[i].1 as i64 * npimc as i64 + tot[i], alive[i] as i64, std::cmp::Reverse(i)) }).unwrap();
            if std::env::var("OSTEP").is_ok() { eprintln!("  step d {} cands {} groups {} alive {} {:.1}s", depth, cands.len(), samples.len(), alive[bi], now() - t); }
            if alive[bi] == 0 { stop = "dead"; break; }
            let (ck, a, d) = cands[bi];
            if h == 0 { route += &format!("[{}]", (ck >> 80 & 15)); }
            else {
                let ch = ck >> 80 & 15 == 0;
                if ch { pcs += 1; }
                let first_stop = ch && std::env::var("FIRST_PC").is_ok();
                let held = ck >> 87 & 1 == 1;
                if std::env::var("CHAIN_WIT").is_ok() { owit.push(chain_wit_step(&mut ctx, k, seq[depth], ck, a, depth)); }
                route += &format!("{}{}{} ", K[(seq[depth] - 1) as usize] as char, if held { "h" } else { "" }, if a > 0 { format!("+{}{}", a, if ch { "*" } else { "" }) } else { String::new() });
                score += a;
                if first_stop { k = ck; stop = "pc"; break; }
            }
            k = ck; depth = d;
        }
        if std::env::var("CHAIN_WIT").is_ok() { eprintln!("OWIT {} [{}]", di, owit.join(",")); }
        *hist.entry(score).or_insert(0) += 1;
        if pcs >= 1 { pc1 += 1; } if pcs >= 2 { pc2 += 1; }
        eprintln!("DEAL {} {} atk {} pcs {} stop {} d {} {:.1}s  {}", di, seq.iter().map(|&c| K[(c - 1) as usize] as char).collect::<String>(), score, pcs, stop, depth, now() - t, route);
    }
    let m = (n - skip.min(n)) as f64;
    let e: f64 = hist.iter().map(|(&k, &c)| k as f64 * c as f64).sum::<f64>() / m.max(1.0);
    let ge = |t: i32| hist.iter().filter(|(&k, _)| k >= t).map(|(_, &c)| c).sum::<u32>();
    format!("{{\"mode\":\"online\",\"pimc_n\":{},\"preview\":{},\"h_set\":{:?},\"locks\":{},\"n\":{},\"E\":{:.3},\"pc1\":{},\"pc2\":{},\"ge24\":{},\"ge25\":{},\"hist\":{:?},\"t\":{:.1}}}", npimc, prev, hs, chain_locks(), m, e, pc1, pc2, ge(24), ge(25), hist, now() - t0)
}

/// BLIND=N (Neon r15; NOATK, START_LINE/START_F as ONLINE): per deal a bag-2 order B2; the player commits to the state
/// after bag 2 (s7) knowing B2 only, then plays bag 3 knowing it. Candidate s7s are harvested by counterexample: solve
/// depth 14 on B2 + a training bag-3 order no candidate covers yet, take the solution's s7. The candidate covering most
/// of TRAIN training orders is scored on HELD held-out orders (depth-7 solves): a sound, non-clairvoyant lower bound on
/// P(8-line PC in bag 3 | B2) for the best fixed s7. MC_BUDGET caps every solve; unknown counts are printed.
fn blind_mc(n: usize) -> String {
    let pm = perms();
    let env = |k: &str, d: usize| std::env::var(k).ok().and_then(|s| s.parse::<usize>().ok()).unwrap_or(d);
    // ATK=a: a route counts only if the attack up to and including the PC is >= a (needs NOATK unset: keys carry b2b/combo)
    let atk = env("ATK", 0) as i32;
    assert!(if atk > 0 { !noatk() } else { noatk() }, "BLIND needs NOATK=1, or ATK>0 without NOATK");
    let mut ub = Ub { m: HashMap::default(), q: HashMap::default(), qs: [0; 14] };
    let (ntr, nho, rounds, max14) = (env("TRAIN", 64), env("HELD", 200), env("ROUNDS", 6), env("MAX14", 12));
    assert!(ntr <= 64);
    let seed0: u64 = std::env::var("MC_SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(12345);
    let mut x: u64 = seed0;
    let mut rnd = move || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
    let skip = env("MC_SKIP", 0);
    // SHUF_FROM=s: a sub-chunk starting past s reproduces the deals of a run started at MC_SKIP=s (only the TRAIN shuffle is skipped)
    let shuf_from = env("SHUF_FROM", skip);
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let mut memo = Flat::logged();
    let (start, _) = online_start();
    // one (state, suffix)-keyed memo for every ATK query of the run (cleared only when near the budget)
    let sm: std::cell::RefCell<HashMap<(Key, u64), i16, FxBuild>> = std::cell::RefCell::new(HashMap::default());
    let code = |p: &Vec<u8>| -> Vec<u8> { p.iter().map(|&c| K.iter().position(|&k| k == c).unwrap() as u8 + 1).collect() };
    let name = |s: &[u8]| -> String { s.iter().map(|&c| K[(c - 1) as usize] as char).collect() };
    let nva = env("VAL", 0);
    let (mut sum, mut sumn, mut out) = (0f64, 0usize, String::new());
    let mut used2: Vec<usize> = Vec::new();
    let t0 = now();
    for di in 0..n {
        let a2 = loop { let a = (rnd() % 5040) as usize; if !used2.contains(&a) { used2.push(a); break a; } };
        let b2 = code(&pm[a2]);
        let mut idx: Vec<usize> = Vec::new();
        while idx.len() < ntr + nho { let a = (rnd() % 5040) as usize; if !idx.contains(&a) { idx.push(a); } }
        { let mut z: u64 = seed0 ^ (di as u64 + 1).wrapping_mul(0xD1B54A32D192ED03) | 1;
          while idx.len() < ntr + nho + nva { z ^= z << 13; z ^= z >> 7; z ^= z << 17; let a = (z % 5040) as usize; if !idx.contains(&a) { idx.push(a); } } }
        if di < skip { if di >= shuf_from { for i in (1..ntr).rev() { let _ = rnd() % (i as u64 + 1); } } continue; }
        let t = now();
        let mk = |b3: &[u8]| -> [u8; 14] { let mut s = [0u8; 14]; s[..7].copy_from_slice(&b2); s[7..].copy_from_slice(b3); s };
        let tr: Vec<[u8; 14]> = idx[..ntr].iter().map(|&a| mk(&code(&pm[a]))).collect();
        let va: Vec<[u8; 14]> = idx[ntr + nho..].iter().map(|&a| mk(&code(&pm[a]))).collect();
        let ho: Vec<[u8; 14]> = idx[ntr..ntr + nho].iter().map(|&a| mk(&code(&pm[a]))).collect();
        let (mut cands, mut cover): (Vec<Key>, Vec<u64>) = (vec![], vec![]);
        let (mut infeas, mut unk, mut n14, mut nr, mut b2pc, mut unk7) = (0u64, 0u64, 0usize, 0usize, false, 0usize);
        let mut order: Vec<usize> = (0..ntr).collect();
        for i in (1..ntr).rev() { let j = (rnd() % (i as u64 + 1)) as usize; order.swap(i, j); }
        // score one s7 on a list of orders: bitset of PCs (+ unknown count)
        let mut a7s: Vec<i32> = vec![];
        let score = |ctx: &mut Ctx, memo: &mut Flat, ub: &mut Ub, s7: Key, a7: i32, qs: &[[u8; 14]], unk7: &mut usize| -> Vec<bool> {
            qs.iter().map(|q| {
                if atk > 0 {
                    let mut nodes = 0u64; let hm = &mut *sm.borrow_mut(); if hm.len() >= budget() * 9 / 10 { hm.clear(); }
                    arm_deadline(); let tq = now(); let r = dfs_need2(ctx, ub, hm, s7, q, 7, atk - a7, &mut nodes);
                    if std::env::var("QT").is_ok() { eprintln!("q7 need {} a7 {} -> {:?} nodes {} t {:.3}", atk - a7, a7, r, nodes, now() - tq); }
                    match r { Some(-1000) => { *unk7 += 1; false } Some(_) => true, None => false }
                } else { memo.clear(); arm_deadline(); let r = seq_solve(ctx, memo, s7, q, 7, true); if r == -2 { *unk7 += 1; } r >= 0 }
            }).collect()
        };
        if std::env::var("LAYER").is_ok() {
            let tq = now(); let mut lay: HashMap<Key, i32, FxBuild> = HashMap::default(); lay.insert(start, 0);
            for d in 0..7 { let mut nx: HashMap<Key, i32, FxBuild> = HashMap::default();
                for (&k, &a) in &lay { if k == SUCC { continue; } for (ck, ca) in ctx.kids(k, b2[d]) { let e = nx.entry(ck).or_insert(-1); *e = (*e).max(a + ca); } }
                eprintln!("layer {} size {} t {:.2}", d + 1, nx.len(), now() - tq); lay = nx; }
        }
        // BEAM=w (ATK mode, Neon r20): beam over bag 2 (dedup by state, max attack), then an exact depth-7 funnel on TRAIN
        // orders picks the candidates. Any generator is sound: candidates are still scored exactly on HELD orders.
        let beam = env("BEAM", 0);
        let diag = std::env::var("DIAG").is_ok();
        let mut bfull: Vec<HashMap<Key, (usize, usize, usize), FxBuild>> = Vec::new();
        if atk > 0 && beam > 0 {
            let (k7, cap1, keep2, ntr2) = (env("K7", 400), env("CAP1", 50_000) as u64, env("KEEP2", 50), env("TR2", 8).min(ntr));
            let tq = now();
            let pick = |m: HashMap<Key, i32, FxBuild>, w: usize| -> Vec<(Key, i32)> {
                let mut v: Vec<(Key, i32)> = m.into_iter().collect();
                if v.len() <= w { return v; }
                let mut s: std::collections::HashSet<Key> = Default::default(); let mut o = Vec::with_capacity(w);
                let sw = env("SPINW", 50) * w / 100;
                v.sort_by_key(|&(k, a)| (-spin_score(k, a), low_score(k), k));
                for &(k, a) in v.iter().take(sw) { s.insert(k); o.push((k, a)); }
                v.sort_by_key(|&(k, a)| (-a, low_score(k), k));
                for &(k, a) in v.iter() { if o.len() >= sw + (w - sw) / 2 { break; } if s.insert(k) { o.push((k, a)); } }
                v.sort_by_key(|&(k, a)| (low_score(k), -a, k));
                for &(k, a) in v.iter() { if o.len() >= w { break; } if s.insert(k) { o.push((k, a)); } }
                o
            };
            let mut lay: Vec<(Key, i32)> = vec![(start, 0)];
            for d in 0..7 {
                let mut nx: HashMap<Key, i32, FxBuild> = HashMap::default();
                for &(k, a) in &lay { for (ck, ca) in ctx.kids(k, b2[d]) { if ck == SUCC { continue; } let e = nx.entry(ck).or_insert(-1); *e = (*e).max(a + ca); } }
                let full = nx.len();
                let keep: std::collections::HashSet<Key> = if diag { pick(nx.clone(), if d == 6 { k7 } else { beam }).into_iter().map(|x| x.0).collect() } else { Default::default() };
                if diag { let mut v: Vec<(Key, i32)> = nx.iter().map(|(&k, &a)| (k, a)).collect(); v.sort_by_key(|&(k, a)| (-a, low_score(k), k)); let mut ra: HashMap<Key, usize, FxBuild> = HashMap::default(); for (i, x) in v.iter().enumerate() { ra.insert(x.0, i); } let mut rs: HashMap<Key, usize, FxBuild> = HashMap::default(); { let mut w2 = v.clone(); w2.sort_by_key(|&(k, a)| (-spin_score(k, a), low_score(k), k)); for (i, x) in w2.iter().enumerate() { rs.insert(x.0, i); } } v.sort_by_key(|&(k, a)| (low_score(k), -a, k)); let mut m: HashMap<Key, (usize, usize, usize), FxBuild> = HashMap::default(); for (i, x) in v.iter().enumerate() { m.insert(x.0, (ra[&x.0], i, rs[&x.0])); } let _ = &keep; bfull.push(m); }
                lay = pick(nx, if d == 6 { k7 } else { beam });
                if std::env::var("QT").is_ok() { eprintln!("beam d{} full {} kept {} t {:.2}", d + 1, full, lay.len(), now() - tq); }
            }
            // stage 2: two TRAIN orders, node cap per query
            let mut sc2: Vec<(usize, i32, usize)> = Vec::new();
            for (i, &(k, a)) in lay.iter().enumerate() {
                let mut c = 0usize;
                for &q in order.iter().take(2) {
                    let mut nodes = 0u64; let hm = &mut *sm.borrow_mut(); if hm.len() >= budget() * 9 / 10 { hm.clear(); }
                    arm_deadline(); LIM.with(|l| l.set(cap1));
                    if let Some(w) = dfs_need2(&mut ctx, &mut ub, hm, k, &tr[q], 7, atk - a, &mut nodes) { if w != -1000 { c += 1; } }
                    LIM.with(|l| l.set(u64::MAX));
                }
                sc2.push((c, a, i));
            }
            sc2.sort_by_key(|&(c, a, i)| (std::cmp::Reverse(c), std::cmp::Reverse(a), i));
            if std::env::var("QT").is_ok() { eprintln!("stage2 pool {} top {:?} t {:.2}", lay.len(), &sc2[..sc2.len().min(8)], now() - tq); }
            // stage 3: exact on ntr2 TRAIN orders, keep the top max14
            let qs: Vec<[u8; 14]> = order.iter().take(ntr2).map(|&q| tr[q]).collect();
            let mut sc3: Vec<(usize, u64, i32, Key)> = Vec::new();
            for &(_, a, i) in sc2.iter().take(keep2) {
                let k = lay[i].0;
                let bits = score(&mut ctx, &mut memo, &mut ub, k, a, &qs, &mut unk7);
                let b = bits.iter().enumerate().fold(0u64, |acc, (j, &x)| acc | (x as u64) << j);
                sc3.push((b.count_ones() as usize, b, a, k));
            }
            sc3.sort_by_key(|&(c, _, a, k)| (std::cmp::Reverse(c), std::cmp::Reverse(a), k));
            for &(_, b, a, k) in sc3.iter().take(max14) { if b != 0 { cands.push(k); a7s.push(a); cover.push(b); } }
            nr = cands.len();
            if std::env::var("QT").is_ok() { eprintln!("stage3 top {:?} t {:.2}", sc3.iter().take(8).map(|x| (x.0, x.2)).collect::<Vec<_>>(), now() - tq); }
        }
        'harvest: while (atk == 0 || env("BEAM", 0) == 0 || diag) && nr < rounds && n14 < max14 && !b2pc {
            let covered = cover.iter().fold(0u64, |a, &c| a | c);
            let Some(&q) = order.iter().find(|&&q| covered >> q & 1 == 0 && (infeas | unk) >> q & 1 == 0) else { break };
            memo.clear(); n14 += 1;
            let mut k = start; let mut a7 = 0i32;
            if atk > 0 {
                let mut nodes = 0u64; let mut hmb = sm.borrow_mut(); let hm = &mut *hmb; if hm.len() >= budget() * 9 / 10 { hm.clear(); }
                arm_deadline(); let tq = now(); let wit = std::env::var("NOWIT").is_err(); WIT.with(|v| { let mut v = v.borrow_mut(); v.0 = wit; v.1.clear(); }); let r0 = dfs_need2(&mut ctx, &mut ub, hm, start, &tr[q], 0, atk, &mut nodes); let path: Vec<(usize, Key, i32)> = WIT.with(|v| { let mut v = v.borrow_mut(); v.0 = false; let mut p = std::mem::take(&mut v.1); p.reverse(); p });
                if std::env::var("QT").is_ok() { eprintln!("h14 q {} -> {:?} nodes {} memo {} t {:.3}", q, r0, nodes, hm.len(), now() - tq); }
                match r0 {
                    None => { infeas |= 1 << q; continue; }
                    Some(-1000) => { unk |= 1 << q; continue; }
                    Some(_) => {}
                }
                // walk a witness down to depth 7 (the memo only holds proven upper bounds, so re-query per child)
                let mut lost = false;
                if wit && path.len() >= 1 && path.iter().enumerate().all(|(i, e)| e.0 == i) {
                    for &(d, ck, a) in path.iter().take(7) { let _ = d; if ck == SUCC { b2pc = true; break 'harvest; } k = ck; a7 += a; }
                    if path.len() < 7 { lost = true; }
                } else {
                for d in 0..7 {
                    let mut nk = None;
                    for (ck, a) in ctx.kids(k, tr[q][d]) {
                        let mut nodes = 0u64;
                        if let Some(w) = dfs_need2(&mut ctx, &mut ub, hm, ck, &tr[q], d + 1, atk - a7 - a, &mut nodes) { if w != -1000 { nk = Some((ck, a)); break; } }
                    }
                    match nk { Some((SUCC, _)) => { b2pc = true; break 'harvest; } Some((ck, a)) => { k = ck; a7 += a; if diag && d < bfull.len() { let (rw, hh, ho, ..) = unkey(ck); let bs: Vec<String> = (0..(hh as usize).min(rw.len())).rev().map(|y| (0..10).map(|x| if rw[y] >> x & 1 == 1 { '#' } else { '.' }).collect()).collect(); eprintln!("diag q {} d{} a {} hold {} rank {:?} of {} board {}", q, d + 1, a7, ho, bfull[d].get(&ck), bfull[d].len(), bs.join("/")); } } None => { lost = true; break; } }
                }
                }
                if lost { unk |= 1 << q; continue; }
            } else {
            arm_deadline(); let tq = now(); NODES.with(|c| c.set(0)); let r = seq_solve(&mut ctx, &mut memo, start, &tr[q], 0, true);
            if std::env::var("QT").is_ok() { eprintln!("h14 q {} -> {} nodes {} memo {} t {:.2}", q, r, NODES.with(|c| c.get()), memo.len(), now() - tq); }
            if r == -1 { infeas |= 1 << q; continue; }
            if r == -2 { unk |= 1 << q; continue; }
            // walk the solution down to depth 7
            for d in 0..7 {
                let nk = ctx.kids(k, tr[q][d]).into_iter().map(|c| c.0).find(|&ck| ck == SUCC || memo.get(&(ck, d as u8 + 1)).map_or(false, |v| v >= 0));
                match nk { Some(SUCC) => { b2pc = true; break 'harvest; } Some(ck) => k = ck, None => panic!("BLIND: lost the solution at depth {}", d) }
            }
            }
            nr += 1;
            if cands.contains(&k) { panic!("BLIND: candidate repeats but did not cover"); }
            let bits = score(&mut ctx, &mut memo, &mut ub, k, a7, &tr, &mut unk7);
            assert!(bits[q], "BLIND: s7 does not solve its own order");
            cands.push(k); a7s.push(a7); cover.push(bits.iter().enumerate().fold(0u64, |a, (i, &b)| a | (b as u64) << i));
        }
        let line = if b2pc {
            format!("deal {} b2={} b2pc 1 t={:.1}", di, name(&b2), now() - t)
        } else if cands.is_empty() {
            format!("deal {} b2={} rate 0/{} cands 0 infeas {} unk {} n14 {} t={:.1}", di, name(&b2), nho, infeas.count_ones(), unk.count_ones(), n14, now() - t)
        } else {
            let vs: Vec<usize> = if nva > 0 { cands.iter().map(|&c| { let ai = a7s[cands.iter().position(|&x| x == c).unwrap()]; score(&mut ctx, &mut memo, &mut ub, c, ai, &va, &mut unk7) }.iter().filter(|&&b| b).count()).collect() } else { vec![0; cands.len()] };
            let bi = (0..cands.len()).max_by_key(|&i| (vs[i], cover[i].count_ones(), std::cmp::Reverse(i))).unwrap();
            let u0 = unk7; let hits = score(&mut ctx, &mut memo, &mut ub, cands[bi], a7s[bi], &ho, &mut unk7).iter().filter(|&&b| b).count();
            let unionc = cover.iter().fold(0u64, |a, &c| a | c).count_ones();
            sum += hits as f64 / nho as f64; sumn += 1;
            format!("deal {} b2={} rate {}/{} train {}/{} union {} cands {} rounds {} infeas {} unk {} unk7 {} unkh {} n14 {} val {}/{} t={:.1}",
                di, name(&b2), hits, nho, cover[bi].count_ones(), ntr, unionc, cands.len(), nr, infeas.count_ones(), unk.count_ones(), unk7, unk7 - u0, n14, vs[bi], nva, now() - t)
        };
        pc_dump();
        if b2pc { sum += 1.0; sumn += 1; }
        eprintln!("{}", line);
        out.push_str(&line); out.push('\n');
    }
    out.push_str(&format!("summary deals {} mean_rate {:.4} t={:.1}", sumn, if sumn > 0 { sum / sumn as f64 } else { 0.0 }, now() - t0));
    out
}

/// UKX=N: per deal the same bag-2 order as BLIND (same MC_SEED, TRAIN, HELD: the RNG is consumed identically), then the
/// EXACT best committed state: every state s7 reachable after bag 2, each scored on all 5040 bag-3 orders by `solve`
/// (one memo shared across s7). max_s7 P(PC | s7) is the value BLIND's candidate search estimates from below.
fn uk_exact(n: usize) -> String {
    assert!(noatk(), "UKX needs NOATK=1");
    let pm = perms();
    let env = |k: &str, d: usize| std::env::var(k).ok().and_then(|s| s.parse::<usize>().ok()).unwrap_or(d);
    let (ntr, nho) = (env("TRAIN", 64), env("HELD", 200));
    let seed0: u64 = std::env::var("MC_SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(12345);
    let mut x: u64 = seed0;
    let mut rnd = move || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
    let skip = env("MC_SKIP", 0);
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let mut memo = Memo { m: HashMap::default(), bytes: 0, nodes: 0 };
    let mut flat = Flat::logged();
    let (start, _) = online_start();
    let code = |p: &Vec<u8>| -> Vec<u8> { p.iter().map(|&c| K.iter().position(|&k| k == c).unwrap() as u8 + 1).collect() };
    let name = |s: &[u8]| -> String { s.iter().map(|&c| K[(c - 1) as usize] as char).collect() };
    let (mut sum, mut sumn, mut out) = (0f64, 0usize, String::new());
    let mut used2: Vec<usize> = Vec::new();
    let t0 = now();
    for di in 0..n {
        let a2 = loop { let a = (rnd() % 5040) as usize; if !used2.contains(&a) { used2.push(a); break a; } };
        let b2 = code(&pm[a2]);
        let mut idx: Vec<usize> = Vec::new();
        while idx.len() < ntr + nho { let a = (rnd() % 5040) as usize; if !idx.contains(&a) { idx.push(a); } }
        for i in (1..ntr).rev() { let _ = rnd() % (i as u64 + 1); }
        if di < skip { continue; }
        let t = now();
        let mut fr: Vec<Key> = vec![start];
        let mut b2pc = false;
        for d in 0..7 {
            let mut nx: std::collections::HashSet<Key> = Default::default();
            for &k in &fr { for (ck, _) in ctx.kids(k, b2[d]) { if ck == SUCC { b2pc = true; } else { nx.insert(ck); } } }
            fr = nx.into_iter().collect();
        }
        let line = if b2pc { sum += 1.0; sumn += 1; format!("deal {} b2={} b2pc 1 t={:.1}", di, name(&b2), now() - t) } else {
            let n0 = memo.nodes;
            let mut best = 0usize; let mut nz = 0usize;
            eprintln!("deal {} s7 {} reach_t={:.1}", di, fr.len(), now() - t);
            let uk = env("UK_K", 0);
            if uk > 0 {
                // stage A (Neon): order-outer, K bag-3 orders stratified by first piece, one Flat memo per order
                let mut y: u64 = seed0 ^ (di as u64 + 1).wrapping_mul(0x9E37_79B9_7F4A_7C15);
                let mut r2 = move || { y ^= y << 13; y ^= y >> 7; y ^= y << 17; y };
                let mut qs: Vec<usize> = Vec::new();
                while qs.len() < uk { let f = qs.len() % 7; let a = (r2() % 720) as usize + f * 720; if !qs.contains(&a) { qs.push(a); } }
                let mut cnt = vec![0u8; fr.len()];
                let mut unk = 0usize;
                for (qi, &q) in qs.iter().enumerate() {
                    flat.clear();
                    let mut seq = [0u8; 14]; seq[..7].copy_from_slice(&b2); seq[7..].copy_from_slice(&code(&pm[q]));
                    let mut pass = 0usize;
                    for (i, &k) in fr.iter().enumerate() {
                        if (cnt[i] as usize) + 2 < qi { continue; } // drop s that already failed >2 more than... (keep near-perfect only)
                        let r = seq_solve(&mut ctx, &mut flat, k, &seq, 7, true);
                        if r == -2 { unk += 1; }
                        if r >= 0 { cnt[i] += 1; pass += 1; }
                    }
                    eprintln!("  order {} first {} pass {} t={:.1}", qi, K[(code(&pm[q])[0] - 1) as usize] as char, pass, now() - t);
                }
                let mut ord: Vec<usize> = (0..fr.len()).collect();
                ord.sort_by_key(|&i| std::cmp::Reverse(cnt[i]));
                let m = env("UK_M", 64).min(ord.len());
                let topk = cnt[ord[0]];
                for &i in &ord[..m] {
                    let v = solve(&mut ctx, &mut memo, fr[i], 7, 0);
                    let c = v.iter().filter(|&&a| a >= 0).count();
                    if c > best { best = c; }
                }
                sum += best as f64 / 5040.0; sumn += 1;
                let line = format!("deal {} b2={} uka {}/5040 topK {}/{} s7 {} unk {} t={:.1}", di, name(&b2), best, topk, uk, fr.len(), unk, now() - t);
                eprintln!("{}", line); out.push_str(&line); out.push('\n');
                continue;
            }
            for (i, &k) in fr.iter().enumerate() {
                if i % 50 == 0 { eprintln!("  {} / {} best {} nodes {} mb {} t={:.1}", i, fr.len(), best, memo.nodes - n0, memo.bytes >> 20, now() - t); }
                let v = solve(&mut ctx, &mut memo, k, 7, 0);
                let c = v.iter().filter(|&&a| a >= 0).count();
                if c > 0 { nz += 1; } if c > best { best = c; }
            }
            sum += best as f64 / 5040.0; sumn += 1;
            format!("deal {} b2={} ukx {}/5040 s7 {} live {} nodes {} memo_mb {} t={:.1}", di, name(&b2), best, fr.len(), nz, memo.nodes - n0, memo.bytes >> 20, now() - t)
        };
        eprintln!("{}", line);
        out.push_str(&line); out.push('\n');
    }
    out.push_str(&format!("summary deals {} mean_ukx {:.4} t={:.1}", sumn, if sumn > 0 { sum / sumn as f64 } else { 0.0 }, now() - t0));
    out
}

/// ENUM1: every no-180 bag-1 board (each of IJLOSZT placed at most once, in any order), no line clear, all cells below
/// row 8, cols_ok over 8 rows at every step. Prints per layer the number of (occupancy, kinds) states, and at the end the
/// distinct occupancies of the 6-piece (one held) and 7-piece boards, and the distinct coloured boards.
fn enum_bag1() {
    use std::collections::HashSet;
    let need_cols = std::env::var("ENUM_NOCOLS").is_err();
    let nohole = std::env::var("ENUM_NOHOLE").is_ok();
    let occ_only = std::env::var("ENUM_OCC").is_ok();
    // state: coloured board as 8 rows x 10 cols of kind index+1 (4 bits) packed in [u64;5]; plus kinds mask
    type Col = [u8; 80];
    let mut layer: HashMap<(u128, u8), Vec<Col>, FxBuild> = HashMap::default();
    layer.insert((0u128, 0u8), vec![[0u8; 80]]);
    for k in 1..=7 {
        let mut next: HashMap<(u128, u8), HashSet<Col>, FxBuild> = HashMap::default();
        for ((occ, mask), cols) in layer.iter() {
            let mut rows = [0u16; 8];
            for y in 0..8 { rows[y] = ((occ >> (10 * y)) & 0x3ff) as u16; }
            let h = (0..8).rev().find(|&y| rows[y] != 0).map(|y| y as i32 + 1).unwrap_or(0);
            for (ki, &pk) in K.iter().enumerate() {
                if mask >> ki & 1 == 1 { continue; }
                for pl in placements(Gen::EngineNo180, &rows[..h as usize], pk, 8).iter() {
                    if pl.iter().any(|&c| c >= 80) { continue; }
                    let mut no = *occ; for &c in pl { no |= 1u128 << c; }
                    let mut nr = [0u16; 8]; let mut full = false;
                    for y in 0..8 { nr[y] = ((no >> (10 * y)) & 0x3ff) as u16; if nr[y] == 0x3ff { full = true; } }
                    if full { continue; }
                    if need_cols && !cols_ok(&nr, 8) { continue; }
                    if nohole { let mut bad = false; for y in 1..8 { if nr[y] & !nr[y - 1] & 0x3ff != 0 { bad = true; } } if bad { continue; } }
                    if occ_only { next.entry((no, mask | 1 << ki)).or_default(); continue; }
                    let e = next.entry((no, mask | 1 << ki)).or_default();
                    for c in cols { let mut c2 = *c; for &x in pl { c2[x as usize] = ki as u8 + 1; } e.insert(c2); }
                }
            }
        }
        let ncol: usize = next.values().map(|v| v.len()).sum();
        let nocc: HashSet<u128> = next.keys().map(|k| k.0).collect();
        eprintln!("layer {}: states {} occupancies {} coloured {}", k, next.len(), nocc.len(), ncol);
        layer = next.into_iter().map(|(k, v)| (k, v.into_iter().collect())).collect();
        if occ_only { continue; }
        if k == 6 {
            let mut f = std::fs::File::create("/tmp/pc8/enum6.txt").unwrap();
            for ((occ, mask), cols) in layer.iter() { for c in cols { writeln!(f, "{:x} {:x} {}", occ, mask, c.iter().map(|&v| (b'.' + 0) .max(if v==0 {b'.'} else {K[v as usize - 1]}) as char).collect::<String>()).unwrap(); } }
        }
    }
    let mut f = std::fs::File::create("/tmp/pc8/enum7.txt").unwrap();
    for ((occ, mask), cols) in layer.iter() { for c in cols { writeln!(f, "{:x} {:x} {}", occ, mask, c.iter().map(|&v| if v==0 {'.'} else {K[v as usize - 1] as char}).collect::<String>()).unwrap(); } }
}

/// DISCOVER=N (Neon r36, yachi 2026-12-10: the method must find C-Spin by itself): N random deals (bag1+bag2+bag3,
/// seed MC_SEED, deals MC_SKIP..N). Per deal: every bag-1 end state from an empty board (hold, overhangs allowed),
/// filtered by covered <= COV and height <= HMAX, then a node-capped query (DLIM nodes, ORDER_SECS) for an 8-line PC
/// with total attack >= TAU (TETR.IO S1 table) given the deal's bags 2-3. Prints one line per (deal, bag-1 occupancy,
/// mirror-min): `D deal canon hold7 best_atk` for feasible, plus a per-deal summary `S deal states kept feas unk secs`.
/// A query that hits its cap counts as unknown, never feasible (no false positives).
fn discover(n: usize) {
    let env = |k: &str, d: usize| std::env::var(k).ok().and_then(|s| s.parse::<usize>().ok()).unwrap_or(d);
    let tau = env("TAU", 23) as i32;
    let (cov_max, hmax, dlim, skip) = (env("COV", 3), env("HMAX", 7), env("DLIM", 20000) as u64, env("MC_SKIP", 0));
    let pm = perms();
    let code = |p: &Vec<u8>| -> Vec<u8> { p.iter().map(|&c| K.iter().position(|&k| k == c).unwrap() as u8 + 1).collect() };
    let seed0: u64 = std::env::var("MC_SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(12345);
    let mut x: u64 = seed0;
    let mut rnd = move || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let mut ub = Ub { m: HashMap::default(), q: HashMap::default(), qs: [0; 14] };
    let mut hm: HashMap<(Key, u64), i16, FxBuild> = HashMap::default();
    let start = key(&[], 8, NONE, 0, -1, -1);
    let rev = |r: u16| -> u16 { let mut o = 0; for c in 0..10 { if r >> c & 1 == 1 { o |= 1 << (9 - c); } } o };
    LIM.with(|c| c.set(dlim));
    for di in 0..n {
        let (a1, a2, a3) = ((rnd() % 5040) as usize, (rnd() % 5040) as usize, (rnd() % 5040) as usize);
        if di < skip { continue; }
        let t = now();
        let b1 = code(&pm[a1]);
        let mut seq = [0u8; 14]; seq[..7].copy_from_slice(&code(&pm[a2])); seq[7..].copy_from_slice(&code(&pm[a3]));
        let mut lay: HashMap<Key, i32, FxBuild> = HashMap::default(); lay.insert(start, 0);
        for d in 0..7 {
            let mut nx: HashMap<Key, i32, FxBuild> = HashMap::default();
            for (&k, &a) in &lay { if k == SUCC { continue; } for (ck, ca) in ctx.kids(k, b1[d]) { if ck == SUCC { continue; }
                let (rows, ..) = unkey(ck);
                if rows.len() > hmax { continue; }
                let mut cov = 0; let mut above = 0u16;
                for y in (0..rows.len()).rev() { cov += (above & !rows[y] & 0x3ff).count_ones() as usize; above |= rows[y]; }
                if cov > cov_max { continue; }
                let e = nx.entry(ck).or_insert(i32::MIN); *e = (*e).max(a + ca); } }
            eprintln!("deal {} layer {} states {}", di, d + 1, nx.len());
            lay = nx;
        }
        let nstates = lay.len();
        // filter, group by canonical occupancy
        let mut groups: std::collections::BTreeMap<(Vec<u16>, u8), Vec<(Key, i32)>> = Default::default();
        for (&k, &a) in &lay {
            let (rows, _, hold, _, _, _) = unkey(k);
            if rows.len() > hmax { continue; }
            let mut cov = 0; let mut above = 0u16;
            for y in (0..rows.len()).rev() { cov += (above & !rows[y] & 0x3ff).count_ones() as usize; above |= rows[y]; }
            if cov > cov_max { continue; }
            let mut r8 = rows.clone(); r8.resize(8, 0);
            let m: Vec<u16> = r8.iter().map(|&r| rev(r)).collect();
            let canon = if m < r8 { m } else { r8 };
            groups.entry((canon, (hold == NONE) as u8)).or_default().push((k, a));
        }
        let kept: usize = groups.values().map(|v| v.len()).sum();
        let (mut nfeas, mut nunk) = (0usize, 0usize);
        for ((canon, is7), v) in groups.iter_mut() {
            v.sort_by_key(|&(k, a)| (-a, k));
            let mut best = -1; let mut unk = false;
            for &(k, a) in v.iter() {
                let need = (best + 1).max(tau) - a;
                if a + 36 < (best + 1).max(tau) { continue; }
                if hm.len() >= budget() * 9 / 10 { hm.clear(); }
                let mut nodes = 0u64; arm_deadline();
                match dfs_need2(&mut ctx, &mut ub, &mut hm, k, &seq, 0, need, &mut nodes) {
                    Some(-1000) => unk = true,
                    Some(w) => best = best.max(a + w),
                    None => {}
                }
                if best >= 0 && std::env::var("DFIRST").is_ok() { break; }
            }
            if best >= 0 { nfeas += 1; let hx: Vec<String> = canon.iter().map(|r| format!("{:03x}", r)).collect(); println!("D {} {} {} {}", di, hx.join(""), is7, best); }
            else if unk { nunk += 1; }
        }
        println!("S {} {} {} {} {} {} {:.1}", di, nstates, kept, groups.len(), nfeas, nunk, now() - t);
        use std::io::Write; std::io::stdout().flush().ok();
    }
}

/// STAGE0=1 (Neon r37): deal-independent bag-1 enumeration. Every board from an empty field built by placing each of
/// IJLOSZT exactly once (any order, no hold, no 180, overhangs allowed), no line clear, height <= HMAX, covered empty
/// cells <= COVI at every step and <= COV at the end, cols_ok. Dedupe by (occupancy, kinds placed); final boards are
/// mirror-canonicalised. CHECK=hex,... reports whether given occupancies (checks only, never inputs) were generated.
/// Writes the canonical final occupancies to S0OUT (hex, one per line). S0HOLD=1 also writes every 6-piece board
/// (cov filter) with the missing piece held, as hex:P, canonical over (board, held) and its mirror.
fn covered(rows: &[u16]) -> usize { let mut c = 0; let mut above = 0u16; for y in (0..rows.len()).rev() { c += (above & !rows[y] & 0x3ff).count_ones() as usize; above |= rows[y]; } c }
fn occ_rows(occ: u128) -> Vec<u16> { let mut r: Vec<u16> = (0..8).map(|y| ((occ >> (10 * y)) & 0x3ff) as u16).collect(); while r.last() == Some(&0) { r.pop(); } r }
/// The hold index of the mirrored piece (J<->L, S<->Z; NONE stays NONE).
fn mirror_piece(h: u8) -> u8 { if h == NONE { return NONE; } let c = match K[(h - 1) as usize] { b'J' => b'L', b'L' => b'J', b'S' => b'Z', b'Z' => b'S', c => c }; K.iter().position(|&k| k == c).unwrap() as u8 + 1 }
fn mirror_occ(occ: u128) -> u128 { let mut o = 0u128; for c in 0..80 { if occ >> c & 1 == 1 { let (x, y) = (c % 10, c / 10); o |= 1u128 << (y * 10 + 9 - x); } } o }
fn stage0() {
    use std::collections::HashSet;
    let env = |k: &str, d: usize| std::env::var(k).ok().and_then(|s| s.parse::<usize>().ok()).unwrap_or(d);
    let (cov, covi, hmax) = (env("COV", 3), env("COVI", 8), env("HMAX", 7));
    let t = now();
    let hold = std::env::var("S0HOLD").is_ok();
    let mut held: HashSet<(u128, u8), FxBuild> = HashSet::default();
    let mut layer: HashSet<(u128, u8), FxBuild> = HashSet::default();
    layer.insert((0, 0));
    for k in 1..=7 {
        let mut next: HashSet<(u128, u8), FxBuild> = HashSet::default();
        for &(occ, mask) in layer.iter() {
            let rows = occ_rows(occ);
            for (ki, &pk) in K.iter().enumerate() {
                if mask >> ki & 1 == 1 { continue; }
                for pl in placements(Gen::EngineNo180, &rows, pk, 8).iter() {
                    if pl.iter().any(|&c| c as usize >= 10 * hmax) { continue; }
                    let mut no = occ; for &c in pl { no |= 1u128 << c; }
                    let nr = occ_rows(no);
                    if nr.iter().any(|&r| r & 0x3ff == 0x3ff) { continue; }
                    if covered(&nr) > if k == 7 { cov } else { covi } { continue; }
                    if !cols_ok(&nr, 8) { continue; }
                    next.insert((no, mask | 1 << ki));
                }
            }
        }
        eprintln!("layer {} states {} ({:.0}s)", k, next.len(), now() - t);
        if k == 6 && hold {
            for &(o, m) in next.iter() {
                if covered(&occ_rows(o)) > cov { continue; }
                let h = (0..7).find(|&i| m >> i & 1 == 0).unwrap() as u8 + 1;
                let (mo, mh) = (mirror_occ(o), mirror_piece(h));
                held.insert(if (o, h) <= (mo, mh) { (o, h) } else { (mo, mh) });
            }
            eprintln!("held boards canonical {}", held.len());
        }
        layer = next;
    }
    let fin: HashSet<u128, FxBuild> = layer.iter().map(|&(o, _)| o.min(mirror_occ(o))).collect();
    eprintln!("final boards {} canonical {}", layer.len(), fin.len());
    if let Ok(cs) = std::env::var("CHECKH") { for h in cs.split(',') { let (o, p) = h.split_once(':').unwrap(); let o = u128::from_str_radix(o, 16).unwrap(); let p = K.iter().position(|&k| k == p.as_bytes()[0]).unwrap() as u8 + 1; let (mo, mp) = (mirror_occ(o), mirror_piece(p)); let c = if (o, p) <= (mo, mp) { (o, p) } else { (mo, mp) }; eprintln!("checkh {} generated={}", h, held.contains(&c)); } }
    if let Ok(cs) = std::env::var("CHECK") { for h in cs.split(',') { let o = u128::from_str_radix(h, 16).unwrap(); eprintln!("check {} generated={}", h, fin.contains(&o.min(mirror_occ(o)))); } }
    if let Ok(p) = std::env::var("S0OUT") { let mut f = std::io::BufWriter::new(std::fs::File::create(p).unwrap()); let mut v: Vec<u128> = fin.into_iter().collect(); v.sort(); for o in v { writeln!(f, "{:x}", o).unwrap(); } let mut hv: Vec<(u128, u8)> = held.into_iter().collect(); hv.sort(); for (o, h) in hv { writeln!(f, "{:x}:{}", o, K[(h - 1) as usize] as char).unwrap(); } }
}

// ───────── RC-Attack (Neon r37): relaxed-completion T-spin chain score of a bag-1 board ─────────
const T_OFF: [[(i32, i32); 4]; 4] = [
    [(-1, 0), (0, 0), (1, 0), (0, 1)], [(-1, 0), (0, 0), (1, 0), (0, -1)],
    [(0, -1), (0, 0), (0, 1), (1, 0)], [(0, -1), (0, 0), (0, 1), (-1, 0)],
];
fn rc_attack(sc: &mut SpinCache, occ: u128, b2b: i32, lines_left: i32, depth: u32) -> i32 {
    if depth == 0 || lines_left <= 0 || occ == 0 { return 0; }
    let filled = |o: u128, x: i32, y: i32| x < 0 || x > 9 || y < 0 || (y < 8 && o >> (10 * y + x) & 1 == 1);
    let mut best = 0;
    // apply: fill rows `rows_mask` completely, then delete them; returns new occ
    let clear = |o: u128, rmask: u32| -> u128 {
        let mut out = 0u128; let mut ny = 0;
        for y in 0..8 { if rmask >> y & 1 == 1 { continue; } out |= ((o >> (10 * y)) & 0x3ff) << (10 * ny); ny += 1; }
        out
    };
    for r in 0..4 { for cy in 0..8i32 { for cx in 0..10i32 {
        let cells: Vec<(i32, i32)> = T_OFF[r].iter().map(|&(dx, dy)| (cx + dx, cy + dy)).collect();
        if cells.iter().any(|&(x, y)| x < 0 || x > 9 || y < 0 || y > 7 || filled(occ, x, y)) { continue; }
        let mut rmask = 0u32; for &(_, y) in &cells { rmask |= 1 << y; }
        let nl = rmask.count_ones() as i32;
        if nl > lines_left { continue; }
        let tbits: u128 = cells.iter().fold(0, |a, &(x, y)| a | 1u128 << (10 * y + x));
        let mut rowbits = 0u128; for y in 0..8 { if rmask >> y & 1 == 1 { rowbits |= 0x3ffu128 << (10 * y); } }
        let base = (occ | rowbits) & !tbits;
        // cheap: need >= 3 corners possibly after roof fill (diagonals inside frame are fillable unless in T rows' T cells)
        let diag = [(-1, -1), (1, -1), (1, 1), (-1, 1)];
        let mut roof = 0u128;
        for &(dx, dy) in &diag { let (x, y) = (cx + dx, cy + dy); if x >= 0 && x <= 9 && y >= 0 && y <= 7 && !filled(base, x, y) { roof |= 1u128 << (10 * y + x); } }
        let ca: Vec<u8> = cells.iter().map(|&(x, y)| (10 * y + x) as u8).collect();
        let ca = [ca[0], ca[1], ca[2], ca[3]];
        for (k, extra) in [0u128, roof].iter().enumerate() {
            if k == 1 && roof == 0 { break; }
            let b = base | extra;
            let rows = occ_rows(b);
            let mut rr = rows.clone(); while rr.len() < 8 { rr.push(0); }
            if sc.spin_of(&rr, &ca) != 2 { continue; }
            let after = clear(b | tbits, rmask);
            let (a, nb2b, _) = lock_attack(b2b, -1, nl, 2, after == 0);
            let tot = a + rc_attack(sc, after, nb2b, lines_left - nl, depth - 1);
            if tot > best { best = tot; }
            break;
        }
    } } }
    // I quads: vertical I in column x, rows y..y+3 empty and open above
    for x in 0..10i32 { for y in 0..5i32 {
        if (y..8).any(|yy| filled(occ, x, yy)) { continue; }
        if y > 0 && !filled(occ, x, y - 1) { continue; }
        if lines_left < 4 { continue; }
        let rmask = 0xfu32 << y;
        let mut rowbits = 0u128; for yy in y..y + 4 { rowbits |= 0x3ffu128 << (10 * yy); }
        let after = clear(occ | rowbits, rmask);
        let (a, nb2b, _) = lock_attack(b2b, -1, 4, 0, after == 0);
        let tot = a + rc_attack(sc, after, nb2b, lines_left - 4, depth - 1);
        if tot > best { best = tot; }
    } }
    best
}
fn rcscore() {
    let env = |k: &str, d: usize| std::env::var(k).ok().and_then(|s| s.parse::<usize>().ok()).unwrap_or(d);
    let (limit, depth, smin, nth) = (env("LIMIT", usize::MAX), env("DEPTH", 3) as u32, env("SMIN", 11) as i32, env("THREADS", 4));
    let p = std::env::var("RCIN").unwrap();
    let t = now();
    let boards: Vec<u128> = std::io::BufReader::new(std::fs::File::open(p).unwrap()).lines().take(limit).map(|l| u128::from_str_radix(&l.unwrap(), 16).unwrap()).collect();
    eprintln!("read {} boards ({:.0}s)", boards.len(), now() - t);
    if let Ok(cs) = std::env::var("CHECK") { for h in cs.split(',') { let o = u128::from_str_radix(h, 16).unwrap(); let mut sc = SpinCache::default();
        eprintln!("check {} rc={} rc_mirror={}", h, rc_attack(&mut sc, o, -1, 8, depth), rc_attack(&mut sc, mirror_occ(o), -1, 8, depth)); } }
    let boards = Arc::new(boards); let next = Arc::new(AtomicUsize::new(0));
    let out = Arc::new(Mutex::new((vec![0usize; 64], Vec::<(i32, u128)>::new())));
    let hs: Vec<_> = (0..nth).map(|_| { let (b, n, o) = (boards.clone(), next.clone(), out.clone()); std::thread::spawn(move || {
        let mut sc = SpinCache::default(); let mut hist = vec![0usize; 64]; let mut keep = Vec::new();
        loop { let i = n.fetch_add(4096, Ordering::Relaxed); if i >= b.len() { break; }
            for &o in &b[i..(i + 4096).min(b.len())] { let s = rc_attack(&mut sc, o, -1, 8, depth); hist[s.clamp(0, 63) as usize] += 1; if s >= smin { keep.push((s, o)); } }
            if i % (4096 * 256) == 0 { eprintln!("  {} / {} ({:.0}s)", i, b.len(), now() - t); } }
        let mut g = o.lock().unwrap(); for k in 0..64 { g.0[k] += hist[k]; } g.1.extend(keep); }) }).collect();
    for h in hs { h.join().unwrap(); }
    let g = out.lock().unwrap();
    eprintln!("done ({:.0}s)", now() - t);
    for k in 0..64 { if g.0[k] > 0 { eprintln!("rc {:2}: {}", k, g.0[k]); } }
    if let Ok(p) = std::env::var("RCOUT") { let mut v = g.1.clone(); v.sort_by(|a, b| b.cmp(a)); let mut f = std::io::BufWriter::new(std::fs::File::create(p).unwrap()); for (s, o) in v { writeln!(f, "{} {:x}", s, o).unwrap(); } }
}

// ---- S1: cheap geometric two-spin score (Neon r38), no reachability search ----
// rows[y] bit x = cell (x,y), y=0 bottom. Template kinds: 0 TST nub east, 1 TST nub west, 2 TSD nub down.
#[derive(Clone, Copy)]
struct Tpl { t: [u16; 8], rows: u8, kind: u8, r: i32, c: i32 }
fn s1_templates() -> Vec<Tpl> {
    let mut v = Vec::new();
    for kind in 0..3u8 { for r in 0..8i32 { for c in 0..10i32 {
        let cells: Vec<(i32, i32)> = match kind {
            0 => vec![(r - 1, c), (r, c), (r + 1, c), (r, c + 1)],
            1 => vec![(r - 1, c), (r, c), (r + 1, c), (r, c - 1)],
            _ => vec![(r, c - 1), (r, c), (r, c + 1), (r - 1, c)],
        };
        if cells.iter().any(|&(y, x)| y < 0 || y > 7 || x < 0 || x > 9) { continue; }
        let mut t = [0u16; 8]; for &(y, x) in &cells { t[y as usize] |= 1 << x; }
        let rows: u8 = if kind < 2 { 0b111 << (r - 1) } else { 0b11 << (r - 1) };
        v.push(Tpl { t, rows, kind, r, c }); } } }
    v
}
#[inline] fn s1_get(rw: &[u16; 8], y: i32, x: i32) -> bool { y < 0 || x < 0 || x > 9 || (y <= 7 && rw[y as usize] >> x & 1 == 1) }
// returns (fill, geo, coveredfill) or None
#[inline] fn s1_eval(rw: &[u16; 8], p: &Tpl) -> Option<(i32, i32, i32)> {
    let mut fill = 0; let mut covf = 0;
    for y in 0..8 { if rw[y] & p.t[y] != 0 { return None; } }
    let mut above = 0u16; let mut abovemask = [0u16; 8];
    for y in (0..8).rev() { abovemask[y] = above; above |= rw[y]; }
    for y in 0..8 { if p.rows >> y & 1 == 1 { let f = 0x3ff & !rw[y] & !p.t[y]; fill += f.count_ones() as i32; covf += (f & abovemask[y]).count_ones() as i32; } }
    if fill > 16 { return None; }
    let (r, c) = (p.r, p.c);
    let mut geo = 0;
    for &(dy, dx) in &[(-1, -1), (-1, 1), (1, -1), (1, 1)] { if s1_get(rw, r + dy, c + dx) { geo += 4; } }
    match p.kind {
        0 | 1 => { let d = if p.kind == 0 { 1 } else { -1 };
            if !(s1_get(rw, r - 1, c + d) || s1_get(rw, r + 1, c + d)) { return None; }
            if s1_get(rw, r - 1, c + d) && s1_get(rw, r + 1, c + d) { geo += 6; }
            if !s1_get(rw, r - 2, c) { geo -= 8; } }
        _ => { if s1_get(rw, r - 1, c - 1) && s1_get(rw, r - 1, c + 1) { geo += 6; }
            if !s1_get(rw, r - 2, c) { geo -= 8; } }
    }
    Some((fill, geo, covf))
}
#[inline] fn s1_collapse(rw: &[u16; 8], rows: u8) -> [u16; 8] { let mut o = [0u16; 8]; let mut k = 0; for y in 0..8 { if rows >> y & 1 == 0 { o[k] = rw[y]; k += 1; } } o }
fn s1_score(tp: &[Tpl], occ: u128) -> i32 {
    let mut rw = [0u16; 8]; for y in 0..8 { rw[y] = ((occ >> (10 * y)) & 0x3ff) as u16; }
    let cf = std::env::var("S1COV").ok().and_then(|s| s.parse::<i32>().ok()).unwrap_or(6);
    let mut c1: Vec<(i32, usize, i32, i32, i32)> = Vec::new();
    for (i, p) in tp.iter().enumerate() { if let Some((f, g, cv)) = s1_eval(&rw, p) { let a = if p.kind < 2 { 6 } else { 4 }; c1.push((12 * a - 4 * f + g - cf * cv, i, f, g, cv)); } }
    c1.sort_by(|a, b| b.0.cmp(&a.0)); c1.truncate(4);
    let mut best = i32::MIN;
    for &(_, i, f1, g1, cv1) in &c1 { let p1 = &tp[i]; let r2 = s1_collapse(&rw, p1.rows); let a1 = if p1.kind < 2 { 6 } else { 4 };
        for p2 in tp { if let Some((f2, g2, cv2)) = s1_eval(&r2, p2) { let a2 = if p2.kind < 2 { 7 } else { 5 };
            let r3 = s1_collapse(&r2, p2.rows); let res: Vec<u16> = r3.to_vec();
            let pop: i32 = r3.iter().map(|x| x.count_ones() as i32).sum();
            let s = 12 * (a1 + a2) - 4 * (f1 + f2) + g1 + g2 - cf * (cv1 + cv2) - 10 * covered(&res) as i32 - 2 * pop;
            if s > best { best = s; } } } }
    best
}
fn s1score() {
    let env = |k: &str, d: usize| std::env::var(k).ok().and_then(|s| s.parse::<usize>().ok()).unwrap_or(d);
    let (limit, nth, keepn) = (env("LIMIT", usize::MAX), env("THREADS", 4), env("KEEP", 1_000_000));
    let tp = Arc::new(s1_templates());
    let t = now();
    // A token is hex or hex:P (P held, from S0HOLD); the score reads the occupancy only, the token is kept.
    let boards: Vec<(u128, u8)> = std::io::BufReader::new(std::fs::File::open(std::env::var("S1IN").unwrap()).unwrap()).lines().take(limit).map(|l| { let l = l.unwrap(); match l.split_once(':') { Some((h, p)) => (u128::from_str_radix(h, 16).unwrap(), p.as_bytes()[0]), None => (u128::from_str_radix(&l, 16).unwrap(), 0) } }).collect();
    eprintln!("read {} boards, {} templates ({:.0}s)", boards.len(), tp.len(), now() - t);
    let probes: Vec<u128> = std::env::var("CHECK").map(|cs| cs.split(',').map(|h| u128::from_str_radix(h, 16).unwrap()).collect()).unwrap_or_default();
    let boards = Arc::new(boards); let next = Arc::new(AtomicUsize::new(0));
    let out = Arc::new(Mutex::new(Vec::<(i32, u128, u8)>::new()));
    let hs: Vec<_> = (0..nth).map(|_| { let (b, n, o, tp) = (boards.clone(), next.clone(), out.clone(), tp.clone()); std::thread::spawn(move || {
        let mut v = Vec::with_capacity(b.len() / 4 + 1);
        loop { let i = n.fetch_add(65536, Ordering::Relaxed); if i >= b.len() { break; }
            for &(occ, hp) in &b[i..(i + 65536).min(b.len())] { let s = s1_score(&tp, occ).max(s1_score(&tp, mirror_occ(occ))); v.push((s, occ, hp)); }
            if i % (65536 * 64) == 0 { eprintln!("  {} / {} ({:.0}s)", i, b.len(), now() - t); } }
        o.lock().unwrap().extend(v); }) }).collect();
    for h in hs { h.join().unwrap(); }
    let mut v = out.lock().unwrap().clone();
    v.sort_by(|a, b| (b.0, b.1, b.2).cmp(&(a.0, a.1, a.2)));
    eprintln!("scored {} ({:.0}s); top score {}", v.len(), now() - t, v.first().map(|x| x.0).unwrap_or(0));
    for pr in &probes { let s = s1_score(&tp, *pr).max(s1_score(&tp, mirror_occ(*pr)));
        let canon = (*pr).min(mirror_occ(*pr)); let better = v.iter().filter(|x| x.0 > s).count(); let tie = v.iter().filter(|x| x.0 == s).count();
        eprintln!("probe {:x} s1={} rank={} (ties {}) in_set={}", pr, s, better + 1, tie, v.iter().any(|x| x.1 == canon && x.2 == 0)); }
    // KEEPH=n keeps the top KEEP placed boards and, separately, the top n held boards (a 6-piece board scores lower).
    let keeph = env("KEEPH", 0);
    if let Ok(p) = std::env::var("S1OUT") { let mut f = std::io::BufWriter::new(std::fs::File::create(p).unwrap());
        let sel: Vec<&(i32, u128, u8)> = if keeph > 0 { v.iter().filter(|x| x.2 == 0).take(keepn).chain(v.iter().filter(|x| x.2 != 0).take(keeph)).collect() } else { v.iter().take(keepn).collect() };
        for (s, o, hp) in sel { if *hp == 0 { writeln!(f, "{} {:x}", s, o).unwrap(); } else { writeln!(f, "{} {:x}:{}", s, o, *hp as char).unwrap(); } } }
}
/// S2 (Neon r39): beam over K fixed real deals (CRN), per-deal max attack (PC total if any PC found), board and its mirror.
fn s2_deals(k: usize, seed: u64) -> Vec<[u8; 14]> {
    let pm = perms(); let mut x = seed;
    let mut rnd = || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
    (0..k).map(|_| { let (a, b) = ((rnd() % 5040) as usize, (rnd() % 5040) as usize); let mut s = [0u8; 14];
        for i in 0..7 { s[i] = K.iter().position(|&c| c == pm[a][i]).unwrap() as u8 + 1; s[7 + i] = K.iter().position(|&c| c == pm[b][i]).unwrap() as u8 + 1; } s }).collect()
}
fn finsel() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("FINSEL").is_ok()) }
/// Neon r40 finisher pick: 10*holes + 3*bumpiness over the 8 low rows (heuristic order only).
fn fin_pen(k: Key) -> i64 {
    let mut hts = [0i64; 10]; let mut holes = 0i64;
    for x in 0..10 { let mut top = -1i64; for y in 0..8 { if k >> (10 * y + x) & 1 == 1 { top = y as i64; } } hts[x] = top + 1;
        for y in 0..(top.max(0) as usize) { if k >> (10 * y + x) & 1 == 0 { holes += 1; } } }
    let bump: i64 = (0..9).map(|x| (hts[x] - hts[x + 1]).abs()).sum();
    10 * holes + 3 * bump
}
// S2X: exact layered DP, grouped by board. Same transitions as Ctx::kids (place dealt piece; swap-place held piece;
// first hold), same sound prunes (early PC skip, cols_ok/walls_ok), no width cut. Movegen, apply, prune and spin run
// once per (board, h, piece); per-state work is a table lookup and one hash insert.
struct AtkTab { t: Vec<(i16, i8, i8)> }
impl AtkTab {
    fn new() -> Self {
        let mut t = Vec::with_capacity(32 * 32 * 9 * 3 * 2);
        for b in 0..32 { for c in 0..32 { for l in 0..9 { for s in 0..3u8 { for e in 0..2 {
            let (a, nb, nc) = lock_attack(b - 1, c - 1, l, s, e == 1); t.push((a as i16, nb as i8, nc as i8)); } } } } }
        AtkTab { t }
    }
    #[inline] fn get(&self, b1: usize, c1: usize, l: usize, s: u8, e: bool) -> (i32, i32, i32) {
        let x = self.t[(((b1 * 32 + c1) * 9 + l) * 3 + s as usize) * 2 + e as usize]; (x.0 as i32, x.1 as i32, x.2 as i32)
    }
}
/// Per-thread totals of one s2x layer.
#[derive(Default)]
struct XStat { npr: u64, ngr: u64, nfill: u64, nedge: u64, tpl: f64, tsp: f64, tfill: f64, nsp: u64, npl: u64, nspc: u64, pc: i32 }
/// One shard of the next layer: packed states `key << 8 | atk`, appended and compacted (sort, keep the max atk per key).
type XMap = Vec<u128>;
#[inline] fn xpk(k: Key, t: i32) -> u128 { assert!(k >> 112 == 0 && (0..256).contains(&t), "xpk range"); (k << 8) | t as u128 }
fn xcompact(v: &mut Vec<u128>) { v.sort_unstable(); let mut w = 0usize; for i in 0..v.len() { let x = v[i]; if w > 0 && v[w - 1] >> 8 == x >> 8 { v[w - 1] = x; } else { v[w] = x; w += 1; } } v.truncate(w); }
fn xpush(m: &mut Vec<u128>, x: u128) { if m.len() == m.capacity() && m.len() >= (1 << 20) { let n = m.len(); xcompact(m); if m.len() * 2 > n { m.reserve(m.len()); } } m.push(x); }
fn xshard(k: Key, n: usize) -> usize { if n == 1 { 0 } else { ((((k as u64) ^ ((k >> 64) as u64).rotate_left(29)).wrapping_mul(0x9E37_79B9_7F4A_7C15) >> 32) as usize) % n } }
/// Expands the parents of one group (one board and h) at depth `d` into the shard maps.
fn s2x_group(ctx: &mut Ctx, tab: &AtkTab, walls: bool, g: Key, par: &[(Key, i32)], pd: u8, maps: &mut [XMap], st: &mut XStat, spin_old: bool, spin_check: bool, ub: &mut Ub, seq: &[u8; 14], dn: usize, lb: i32) {
    let nsh = maps.len();
    let mut cache: [Option<Vec<(u128, u8, u8, bool)>>; 8] = Default::default();
    st.ngr += 1;
    let h = (g >> 80 & 15) as i32;
    let mut rows: Vec<u16> = (0..8).map(|y| (g >> (10 * y) & 0x3ff) as u16).collect();
    while rows.last() == Some(&0) { rows.pop(); }
    // physical bound: a child whose attack so far plus the sound future bound (Ub) cannot reach lb can never be
    // part of a line scoring >= lb, and lb is already reached (beam witness or a PC found), so the max is unchanged.
    let mut put = |maps: &mut [XMap], st: &mut XStat, ck: Key, t: i32| { if lb >= 0 { let u = ub.of(ck, seq, dn); if u == i16::MIN || t + (u as i32) < lb { st.npr += 1; return; } } xpush(&mut maps[xshard(ck & ((1u128 << 84) - 1), nsh)], xpk(ck, t)); };
    for &(k, a) in par {
        let hold = (k >> 84 & 7) as u8; let f = (k >> 87 & 1) as u8;
        let b1 = (k >> 88 & 31) as usize; let c1 = (k >> 93 & 31) as usize;
        let mut go = |ctx: &mut Ctx, p: u8, nhold: u8, maps: &mut [XMap], st: &mut XStat, cache: &mut [Option<Vec<(u128, u8, u8, bool)>>; 8], put: &mut dyn FnMut(&mut [XMap], &mut XStat, Key, i32)| {
            if cache[p as usize].is_none() { st.nfill += 1; let t0 = std::time::Instant::now();
                let pk = K[(p - 1) as usize];
                let tl: Vec<([u8; 4], u8)> = if pk == b'T' && !spin_old { fastgen::gen2_t(&rows, h) } else { placements(ctx.gen, &rows, pk, h).iter().map(|c| (*c, 0u8)).collect() };
                st.tpl += t0.elapsed().as_secs_f64(); st.npl += tl.len() as u64;
                let mut v = Vec::with_capacity(tl.len());
                for (cells, fsp) in tl.iter() {
                    let nh = apply(&rows, cells, h, &mut ctx.tmp);
                    let lines = h - nh;
                    let empty = ctx.tmp.is_empty();
                    if empty && nh > 0 { continue; }
                    if !empty && !(if walls { walls_ok(&ctx.tmp, nh) } else { cols_ok(&ctx.tmp, nh) }) { continue; }
                    let spin = if lines > 0 && pk == b'T' { let t1 = std::time::Instant::now();
                        let r = if spin_old { ctx.sc.spin_of(&rows, cells) } else { *fsp };
                        if spin_check { let o = ctx.sc.spin_of(&rows, cells); assert_eq!(o, *fsp, "SPINCHECK rows={:?} h={} cells={:?}", rows, h, cells); st.nspc += 1; }
                        st.tsp += t1.elapsed().as_secs_f64(); st.nsp += 1; r } else { 0 };
                    v.push((pack(&ctx.tmp) | (nh as u128) << 80, lines as u8, spin, empty));
                }
                cache[p as usize] = Some(v); st.tfill += t0.elapsed().as_secs_f64();
            }
            for &(base, l, s, e) in cache[p as usize].as_ref().unwrap().iter() { st.nedge += 1;
                let (la, nb, nc) = tab.get(b1, c1, l as usize, s, e);
                let t = a + la;
                if e { if t > st.pc { st.pc = t; } continue; }
                put(maps, st, base | (nhold as u128) << 84 | ((nb + 1).min(31) as u128) << 88 | ((nc + 1).min(31) as u128) << 93, t);
            }
        };
        go(ctx, pd, hold, maps, st, &mut cache, &mut put);
        if f == 0 {
            if hold == NONE { put(maps, st, (k & !((7u128 << 84) | (1u128 << 87))) | (pd as u128) << 84 | 1u128 << 87, a); }
            else { go(ctx, hold, pd, maps, st, &mut cache, &mut put); }
        }
    }
}
/// Children of one parent for dealt piece `pd`, exactly as `s2x_group` enumerates them (for S2PATH backtracking).
/// Each child: (child key, or None for a Perfect Clear; lock attack; piece locked; cells; kind 0 place / 1 swap / 2 hold only; lines; spin).
fn x_kids(ctx: &mut Ctx, tab: &AtkTab, walls: bool, k: Key, pd: u8, spin_old: bool) -> Vec<(Option<Key>, i32, u8, [u8; 4], u8, u8, u8)> {
    let h = (k >> 80 & 15) as i32;
    let mut rows: Vec<u16> = (0..8).map(|y| (k >> (10 * y) & 0x3ff) as u16).collect();
    while rows.last() == Some(&0) { rows.pop(); }
    let hold = (k >> 84 & 7) as u8; let f = (k >> 87 & 1) as u8;
    let b1 = (k >> 88 & 31) as usize; let c1 = (k >> 93 & 31) as usize;
    let mut out = Vec::new();
    let mut go = |ctx: &mut Ctx, p: u8, nhold: u8, kind: u8, out: &mut Vec<(Option<Key>, i32, u8, [u8; 4], u8, u8, u8)>| {
        let pk = K[(p - 1) as usize];
        let tl: Vec<([u8; 4], u8)> = if pk == b'T' && !spin_old { fastgen::gen2_t(&rows, h) } else { placements(ctx.gen, &rows, pk, h).iter().map(|c| (*c, 0u8)).collect() };
        for (cells, fsp) in tl.iter() {
            let nh = apply(&rows, cells, h, &mut ctx.tmp);
            let lines = h - nh; let empty = ctx.tmp.is_empty();
            if empty && nh > 0 { continue; }
            if !empty && !(if walls { walls_ok(&ctx.tmp, nh) } else { cols_ok(&ctx.tmp, nh) }) { continue; }
            let spin = if lines > 0 && pk == b'T' { if spin_old { ctx.sc.spin_of(&rows, cells) } else { *fsp } } else { 0 };
            let (la, nb, nc) = tab.get(b1, c1, lines as usize, spin, empty);
            let ck = if empty { None } else { Some(pack(&ctx.tmp) | (nh as u128) << 80 | (nhold as u128) << 84 | ((nb + 1).min(31) as u128) << 88 | ((nc + 1).min(31) as u128) << 93) };
            out.push((ck, la, p, *cells, kind, lines as u8, spin));
        }
    };
    go(ctx, pd, hold, 0, &mut out);
    if f == 0 {
        if hold == NONE { out.push((Some((k & !((7u128 << 84) | (1u128 << 87))) | (pd as u128) << 84 | 1u128 << 87), 0, pd, [0; 4], 2, 0, 0)); }
        else { go(ctx, hold, pd, 1, &mut out); }
    }
    out
}
/// S2PATH: walk back from the best Perfect Clear through the stored layers and print the line as JSON on stderr.
fn x_path(ctx: &mut Ctx, load: fn(&std::path::Path) -> Vec<u128>, layers: &[Vec<std::path::PathBuf>], pcd: &[i32], pc: i32, seq: &[u8; 14], walls: bool, spin_old: bool) {
    let tab = AtkTab::new();
    let Some(dstar) = pcd.iter().position(|&x| x == pc) else { eprintln!("PATH none"); return; };
    let mut steps: Vec<String> = Vec::new();
    let mut target: Option<(Key, i32)> = None; // None = the PC child
    for d in (0..=dstar).rev() {
        // bucket files are scanned in parallel; the match in the lowest file (and first in it) wins, as in a serial scan
        let nt: usize = std::env::var("S2XT").ok().and_then(|s| s.parse().ok()).unwrap_or(1).max(1);
        let files = &layers[d]; let gen = ctx.gen; let sd = seq[d];
        let (next, best) = (AtomicUsize::new(0), AtomicUsize::new(usize::MAX));
        let (nextr, bestr, tabr) = (&next, &best, &tab);
        let hits: Vec<(usize, _)> = std::thread::scope(|sc| {
            let hs: Vec<_> = (0..nt).map(|_| sc.spawn(move || {
                let mut c = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen };
                let mut mine = None;
                'files: loop {
                    let fi = nextr.fetch_add(1, Ordering::SeqCst);
                    if fi >= files.len() || fi > bestr.load(Ordering::SeqCst) { break; }
                    for (n, x) in load(&files[fi]).into_iter().enumerate() {
                        if n & 4095 == 0 && bestr.load(Ordering::SeqCst) < fi { break 'files; }
                        let (k, a) = (x >> 8, (x & 255) as i32);
                        for (ck, la, p, cells, kind, l, s) in x_kids(&mut c, tabr, walls, k, sd, spin_old) {
                            let ok = match target { None => ck.is_none() && a + la == pc, Some((tk, ta)) => ck == Some(tk) && a + la == ta };
                            if ok { bestr.fetch_min(fi, Ordering::SeqCst); mine = Some((fi, (k, a, la, p, cells, kind, l, s))); break 'files; }
                        }
                    }
                }
                mine
            })).collect();
            hs.into_iter().filter_map(|h| h.join().unwrap()).collect()
        });
        let found = hits.into_iter().min_by_key(|h| h.0).map(|h| h.1);
        if envc("S2LAYER") { eprintln!("path d={} t={:.0}s", d, now() - LT.with(|c| c.get())); }
        let (k, a, la, p, cells, kind, l, s) = found.expect("PATH backtrack failed");
        let rows: Vec<String> = (0..8).map(|y| format!("{}", k >> (10 * y) & 0x3ff)).collect();
        steps.push(format!("{{\"d\":{},\"dealt\":\"{}\",\"piece\":\"{}\",\"kind\":\"{}\",\"cells\":{:?},\"lines\":{},\"spin\":{},\"atk\":{},\"before\":{},\"rows\":[{}],\"h\":{},\"hold\":{},\"f\":{},\"b2b\":{},\"combo\":{}}}",
            d, K[(seq[d] - 1) as usize] as char, K[(p - 1) as usize] as char, ["place", "swap", "hold"][kind as usize], cells, l, s, la, a, rows.join(","),
            k >> 80 & 15, k >> 84 & 7, k >> 87 & 1, (k >> 88 & 31) as i32 - 1, (k >> 93 & 31) as i32 - 1));
        target = Some((k, a));
    }
    steps.reverse();
    let sq: String = seq.iter().map(|&p| K[(p - 1) as usize] as char).collect();
    eprintln!("PATH {{\"pc\":{},\"seq\":\"{}\",\"steps\":[{}]}}", pc, sq, steps.join(","));
}
fn xun(v: &[u128]) -> Vec<(Key, i32)> { v.iter().map(|&x| (x >> 8, (x & 255) as i32)).collect() }
/// S2PATH keeps every layer on disk (16 bytes a state) instead of in memory; S2PATHDIR sets the directory.
fn xsave(v: &[u128], d: usize) -> std::path::PathBuf {
    let dir = std::env::var("S2PATHDIR").map(std::path::PathBuf::from).unwrap_or_else(|_| std::env::temp_dir());
    static N: AtomicUsize = AtomicUsize::new(0);
    let f = dir.join(format!("s2x-{}-{}-{}.bin", std::process::id(), N.fetch_add(1, Ordering::Relaxed), d));
    let mut b: Vec<u8> = Vec::with_capacity(v.len() * 16); for x in v { b.extend_from_slice(&x.to_le_bytes()); }
    std::fs::write(&f, &b).expect("S2PATH layer write"); f
}
/// Spill codec: chunks of strictly ascending u128, each [u32 count][u32 bytes][LEB128 deltas].
fn xenc(v: &[u128]) -> Vec<u8> {
    let mut b: Vec<u8> = Vec::with_capacity(8 + v.len() * 9); b.extend_from_slice(&(v.len() as u32).to_le_bytes()); b.extend_from_slice(&[0; 4]);
    let mut p = 0u128;
    for (i, &x) in v.iter().enumerate() { assert!(i == 0 || x > p, "xenc order"); let mut d = x - p; p = x; while d >= 128 { b.push(d as u8 | 128); d >>= 7; } b.push(d as u8); }
    let n = (b.len() - 8) as u32; b[4..8].copy_from_slice(&n.to_le_bytes()); b
}
fn xdload(f: &std::path::Path) -> Vec<u128> {
    let b = std::fs::read(f).expect("s2xd read"); let mut v = Vec::new(); let mut i = 0;
    while i < b.len() {
        let c = u32::from_le_bytes(b[i..i + 4].try_into().unwrap()) as usize; let e = i + 8 + u32::from_le_bytes(b[i + 4..i + 8].try_into().unwrap()) as usize; i += 8;
        v.reserve(c); let mut p = 0u128;
        for _ in 0..c { let (mut d, mut sh) = (0u128, 0); loop { let y = b[i]; i += 1; d |= ((y & 127) as u128) << sh; if y < 128 { break; } sh += 7; } p += d; v.push(p); }
        assert_eq!(i, e, "s2xd chunk");
    }
    v
}
fn xload(f: &std::path::Path) -> Vec<u128> { let b = std::fs::read(f).expect("S2PATH layer read"); b.chunks_exact(16).map(|c| u128::from_le_bytes(c.try_into().unwrap())).collect() }
/// Exact layered DP over the 14 pieces: every state (board, h, hold, f, b2b, combo) keeps its best attack so far.
/// S2XT=n splits each layer's groups over n threads; each thread writes child states into n hash shards, and shard s
/// of every thread is merged by thread s, so the result does not depend on n.
fn s2x(ctx: &mut Ctx, start: Key, seq: &[u8; 14], lb0: i32) -> i32 {
    let tab = AtkTab::new();
    let walls = env_flag(&COLS, "WALLS");
    let nt: usize = std::env::var("S2XT").ok().and_then(|s| s.parse().ok()).unwrap_or(1).max(1);
    let spin_old = std::env::var("SPINOLD").is_ok(); let spin_check = std::env::var("SPINCHECK").is_ok();
    let mut cur: Vec<u128> = vec![xpk(start, 0)];
    let mut pc = -1i32;
    let want_path = envc("S2PATH"); let mut layers: Vec<Vec<std::path::PathBuf>> = Vec::new(); let mut pcd: Vec<i32> = Vec::new();
    const BM: u128 = (1u128 << 84) - 1;
    for d in 0..14 {
        cur.sort_unstable_by_key(|x| (x >> 8) & BM);
        let mut bounds: Vec<usize> = Vec::new();
        let mut i = 0; while i < cur.len() { bounds.push(i); let g = (cur[i] >> 8) & BM; while i < cur.len() && (cur[i] >> 8) & BM == g { i += 1; } } bounds.push(cur.len());
        let ng = bounds.len() - 1;
        if want_path || envc("S2ALIVE") { layers.push(vec![xsave(&cur, d)]); }
        let mut tot = XStat { pc: -1, ..Default::default() };
        let lb = if envc("S2XUB") { lb0.max(pc) } else { -1 };
        let mut shards: Vec<Vec<XMap>>;
        if nt == 1 {
            let mut maps: Vec<XMap> = vec![Vec::new()];
            let mut ub = Ub { m: HashMap::default(), q: HashMap::default(), qs: [0; 14] };
            for gi in 0..ng { let (a, b) = (bounds[gi], bounds[gi + 1]); let par = xun(&cur[a..b]); s2x_group(ctx, &tab, walls, par[0].0 & BM, &par, seq[d], &mut maps, &mut tot, spin_old, spin_check, &mut ub, seq, d + 1, lb); }
            shards = vec![maps];
        } else {
            let next = AtomicUsize::new(0);
            let chunk = (ng / (nt * 64)).max(1);
            let (curr, boundsr, tabr, nextr) = (&cur, &bounds, &tab, &next);
            let res: Vec<(Vec<XMap>, XStat)> = std::thread::scope(|sc| {
                let hs: Vec<_> = (0..nt).map(|_| sc.spawn(move || {
                    let mut c = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
                    let mut maps: Vec<XMap> = (0..nt).map(|_| Vec::new()).collect();
                    let mut st = XStat { pc: -1, ..Default::default() };
                    let mut ub = Ub { m: HashMap::default(), q: HashMap::default(), qs: [0; 14] };
                    loop { let s = nextr.fetch_add(chunk, Ordering::Relaxed); if s >= ng { break; }
                        for gi in s..(s + chunk).min(ng) { let (a, b) = (boundsr[gi], boundsr[gi + 1]); let par = xun(&curr[a..b]); s2x_group(&mut c, tabr, walls, par[0].0 & BM, &par, seq[d], &mut maps, &mut st, spin_old, spin_check, &mut ub, seq, d + 1, lb); } }
                    (maps, st)
                })).collect();
                hs.into_iter().map(|h| h.join().unwrap()).collect()
            });
            shards = Vec::new();
            for (m, st) in res { tot.npr += st.npr; tot.ngr += st.ngr; tot.nfill += st.nfill; tot.nedge += st.nedge; tot.tpl += st.tpl; tot.tsp += st.tsp; tot.tfill += st.tfill; tot.nsp += st.nsp; tot.npl += st.npl; tot.nspc += st.nspc; tot.pc = tot.pc.max(st.pc); shards.push(m); }
        }
        drop(cur);
        if tot.pc > pc { pc = tot.pc; }
        pcd.push(tot.pc);
        // shard s of every thread -> one vector
        let nsh = shards[0].len();
        let mut cols: Vec<Vec<XMap>> = (0..nsh).map(|_| Vec::new()).collect();
        for m in shards.into_iter() { for (s, x) in m.into_iter().enumerate() { cols[s].push(x); } }
        let parts: Vec<Vec<u128>> = std::thread::scope(|sc| {
            let hs: Vec<_> = cols.into_iter().map(|mut col| sc.spawn(move || {
                col.sort_by_key(|m| std::cmp::Reverse(m.capacity()));
                let mut it = col.into_iter(); let mut base = it.next().unwrap_or_default();
                for m in it { base.extend_from_slice(&m); drop(m); }
                xcompact(&mut base); base.shrink_to_fit();
                base
            })).collect();
            hs.into_iter().map(|h| h.join().unwrap()).collect()
        });
        let nu: usize = parts.iter().map(|p| p.len()).sum();
        cur = Vec::with_capacity(nu);
        for p in parts { cur.extend(p); }
        if envc("S2LAYER") { eprintln!("x layer d={} parents={} groups={} fills={} edges={} unique={} pruned={} lb={} pc={} t={:.2}s fill={:.2}s gen={:.2}s ({} pl) spin={:.2}s ({}) spinchk={}", d + 1, bounds[ng], tot.ngr, tot.nfill, tot.nedge, nu, tot.npr, lb, pc, now() - LT.with(|c| c.get()), tot.tfill, tot.tpl, tot.npl, tot.tsp, tot.nsp, tot.nspc); }
        let covd: usize = std::env::var("S2COVD").ok().and_then(|v| v.parse().ok()).unwrap_or(0);
        if envc("S2COVF") && !cur.is_empty() && d + 1 < 14 && d + 1 >= covd {
            // S2COVF: drop a state whose empty cells (in its h-row frame) cannot be tiled by the remaining pieces
            // (hold + the next empties/4 dealt), each piece a tetromino with rows possibly pulled apart by clears.
            // Necessary for any PC, so every state it drops is dead; checked against S2ALIVE (ALIVE FAILING 0).
            let t0 = now(); let before = cur.len();
            // cover depends only on (board, h, hold): check each distinct one once
            const AMK: u128 = (1u128 << 88) - 1;
            let mut uk: Vec<u128> = cur.iter().map(|&x| (x >> 8) & AMK).collect();
            uk.sort_unstable(); uk.dedup();
            let ch = (uk.len() / (nt * 16)).max(1);
            let ok: Vec<bool> = std::thread::scope(|sc| {
                let hs: Vec<_> = uk.chunks(ch).map(|c| sc.spawn(move || c.iter().map(|&k| cover_ok(k, seq, d + 1)).collect::<Vec<bool>>())).collect();
                hs.into_iter().flat_map(|h| h.join().unwrap()).collect()
            });
            if envc("S2LAYER") { eprintln!("  cov distinct {}", uk.len()); }
            cur.retain(|&x| ok[uk.binary_search(&((x >> 8) & AMK)).unwrap()]);
            if envc("S2LAYER") { eprintln!("  cov {} -> {} ({:.2}s)", before, cur.len(), now() - t0); }
        }
        if envc("S2DOM") && !cur.is_empty() {
            // sound Pareto filter (lock_attack monotone in b2b and combo, checked by CHECKMONO):
            // within equal (board, h, hold, f), drop a state another state matches or beats on b2b, combo and atk
            const MM: u128 = !(((1u128 << 10) - 1) << 88);
            cur.sort_unstable_by(|x, y| ((x >> 8) & MM).cmp(&((y >> 8) & MM)).then((y & 255).cmp(&(x & 255))));
            let mut out: Vec<u128> = Vec::with_capacity(cur.len());
            let mut i = 0;
            while i < cur.len() {
                let g = (cur[i] >> 8) & MM; let st = out.len();
                let mut j = i;
                while j < cur.len() && (cur[j] >> 8) & MM == g {
                    let k = cur[j] >> 8; let (b, c) = (k >> 88 & 31, k >> 93 & 31);
                    if !out[st..].iter().any(|&v2| { let k2 = v2 >> 8; (k2 >> 88 & 31) >= b && (k2 >> 93 & 31) >= c }) { out.push(cur[j]); }
                    j += 1;
                }
                i = j;
            }
            if envc("S2LAYER") { eprintln!("  dom {} -> {}", cur.len(), out.len()); }
            cur = out;
        }
        if cur.is_empty() { break; }
    }
    if want_path && pc >= 0 { x_path(ctx, xload, &layers, &pcd, pc, seq, walls, spin_old); }
    if envc("S2ALIVE") { x_alive(&layers, seq, walls, spin_old, nt); }
    for f in layers.iter().flatten() { let _ = std::fs::remove_file(f); }
    pc
}
/// S2ALIVE (diagnostic, changes nothing): walk the stored layers backward and count, per layer, the distinct
/// (board, h, hold, f) keys from which some continuation still ends in a Perfect Clear. b2b, combo and attack do
/// not change which placements exist, so reachability of a PC depends on those 88 bits alone.
fn x_alive(layers: &[Vec<std::path::PathBuf>], seq: &[u8; 14], walls: bool, spin_old: bool, nt: usize) {
    const AM: u128 = (1u128 << 88) - 1;
    let tab = AtkTab::new();
    let mut next: Vec<u128> = Vec::new(); // sorted alive keys of layer d+1
    for d in (0..layers.len()).rev() {
        let mut keys: Vec<u128> = layers[d].iter().flat_map(|f| xload(f)).map(|x| (x >> 8) & AM).collect();
        keys.sort_unstable(); keys.dedup();
        let nx = AtomicUsize::new(0); let chunk = 4096;
        let (kr, nr, tr, xr) = (&keys, &next, &tab, &nx);
        let (afc, dkc) = (AtomicUsize::new(0), AtomicUsize::new(0)); let (af, dk) = (&afc, &dkc);
        let parts: Vec<Vec<u128>> = std::thread::scope(|sc| {
            let hs: Vec<_> = (0..nt).map(|_| sc.spawn(move || {
                let mut c = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
                let mut out = Vec::new();
                loop { let s = xr.fetch_add(chunk, Ordering::Relaxed); if s >= kr.len() { break; }
                    for &k in &kr[s..(s + chunk).min(kr.len())] {
                        // b2b = combo = -1 (stored +1 = 0); only the children's boards matter
                        let ok = x_kids(&mut c, tr, walls, k, seq[d], spin_old).iter().any(|(ck, ..)| match ck { None => true, Some(ck) => nr.binary_search(&(ck & AM)).is_ok() });
                        if std::env::var("S2COV").is_ok() { let cv = cover_ok(k, seq, d); if !cv { if ok { af.fetch_add(1, Ordering::Relaxed); } else { dk.fetch_add(1, Ordering::Relaxed); } } }
                        if ok { out.push(k); } } }
                out
            })).collect();
            hs.into_iter().map(|h| h.join().unwrap()).collect()
        });
        let mut alive: Vec<u128> = parts.into_iter().flatten().collect(); alive.sort_unstable();
        eprintln!("alive d={} keys={} alive={} ({:.2}%) cover: dead killed {} of {} ({:.2}%), ALIVE FAILING {}", d, keys.len(), alive.len(), 100.0 * alive.len() as f64 / keys.len().max(1) as f64,
            dkc.load(Ordering::Relaxed), keys.len() - alive.len(), 100.0 * dkc.load(Ordering::Relaxed) as f64 / (keys.len() - alive.len()).max(1) as f64, afc.load(Ordering::Relaxed));
        next = alive;
    }
}
/// sound relaxation (S2COV): a PC fills every empty cell of the h-row frame with the pieces still to come. Clears only
/// delete rows, so each piece's cells, read back in frame rows, keep its x offsets and its row ORDER but may skip rows
/// (rows cleared before it locked). Ignoring move order and reachability, the empties must therefore be an exact
/// cover by such stretched tetrominoes drawn from hold + the next n+1 dealt pieces (n = empties/4; at most one of the
/// n+1 goes unused). No cover => no PC from this state, so `false` proves the state dead.
fn cover_ok(k: Key, seq: &[u8; 14], d: usize) -> bool {
    let h = (k >> 80 & 15) as usize;
    let hold = (k >> 84 & 7) as u8;
    let mut e = [0u16; 8];
    let mut ne = 0u32;
    for y in 0..h { e[y] = !(k >> (10 * y) & 0x3ff) as u16 & 0x3ff; ne += e[y].count_ones(); }
    if ne % 4 != 0 { return false; }
    let n = (ne / 4) as usize;
    if n == 0 { return true; }
    let mut cnt = [0u8; 8];
    if hold != 0 { cnt[hold as usize] += 1; }
    for &p in &seq[d..(d + n + 1).min(14)] { cnt[p as usize] += 1; }
    let avail: usize = cnt.iter().map(|&c| c as usize).sum();
    if avail < n { return false; }
    COVSTEPS.with(|c| c.set(0));
    cov_dfs(&mut e, h, &mut cnt, n)
}
thread_local! { static COVSTEPS: std::cell::Cell<u64> = const { std::cell::Cell::new(0) }; }
/// S2COVB step budget per state (default 20000): past it the search answers `true` (keep the state), which is
/// always safe, so the budget changes only speed, never the answer.
fn cov_budget() -> u64 { static B: std::sync::OnceLock<u64> = std::sync::OnceLock::new(); *B.get_or_init(|| std::env::var("S2COVB").ok().and_then(|s| s.parse().ok()).unwrap_or(20000)) }
/// rotations of each piece as row slices: Vec of (rows: Vec<mask at x=0 shift>, lowest slice's min x offset)
fn cov_shapes() -> &'static Vec<Vec<Vec<(i32, u16)>>> {
    static S: std::sync::OnceLock<Vec<Vec<Vec<(i32, u16)>>>> = std::sync::OnceLock::new();
    S.get_or_init(|| {
        let base: [[(i32, i32); 4]; 7] = [
            [(0,0),(1,0),(2,0),(3,0)], [(0,0),(1,0),(0,1),(1,1)], [(0,0),(1,0),(2,0),(1,1)],
            [(0,0),(1,0),(1,1),(2,1)], [(1,0),(2,0),(0,1),(1,1)], [(0,0),(1,0),(2,0),(0,1)], [(0,0),(1,0),(2,0),(2,1)]];
        let flip = std::env::var("S2COVFLIP").is_ok();
        let mut out = vec![Vec::new()];
        for b in base.iter() {
            let mut rots: Vec<Vec<(i32, u16)>> = Vec::new();
            let mut c: Vec<(i32, i32)> = b.iter().map(|&(x, y)| (x, if flip { -y } else { y })).collect();
            for _ in 0..4 {
                let mx = c.iter().map(|p| p.0).min().unwrap(); let my = c.iter().map(|p| p.1).min().unwrap();
                let n: Vec<(i32, i32)> = c.iter().map(|&(x, y)| (x - mx, y - my)).collect();
                // slices bottom-up; offset of lowest slice's leftmost cell
                let ymax = n.iter().map(|p| p.1).max().unwrap();
                let x0 = n.iter().filter(|p| p.1 == 0).map(|p| p.0).min().unwrap();
                let mut sl = Vec::new();
                for y in 0..=ymax { let mut m = 0u16; for p in &n { if p.1 == y { m |= 1 << p.0; } } sl.push((x0, m)); }
                if !rots.contains(&sl) { rots.push(sl); }
                c = c.iter().map(|&(x, y)| (y, -x)).collect();
            }
            out.push(rots);
        }
        out
    })
}
fn cov_dfs(e: &mut [u16; 8], h: usize, cnt: &mut [u8; 8], left: usize) -> bool {
    if COVSTEPS.with(|c| { let v = c.get() + 1; c.set(v); v > cov_budget() }) { return true; }
    if left == 0 { return e.iter().all(|&r| r == 0); }
    let mut y0 = 0; while y0 < h && e[y0] == 0 { y0 += 1; }
    if y0 == h { return false; }
    let x = e[y0].trailing_zeros() as i32;
    let sh = cov_shapes();
    for p in 1..8 {
        if cnt[p] == 0 { continue; }
        for rot in &sh[p] {
            let sx = x - rot[0].0; if sx < 0 { continue; }
            let m0 = (rot[0].1 as u32) << sx; if m0 > 0x3ff || (e[y0] as u32 & m0) != m0 as u32 { continue; }
            e[y0] &= !(m0 as u16);
            cnt[p] -= 1;
            if cov_rest(e, h, cnt, left, rot, 1, y0, sx) { e[y0] |= m0 as u16; cnt[p] += 1; return true; }
            cnt[p] += 1; e[y0] |= m0 as u16;
        }
    }
    false
}
fn cov_rest(e: &mut [u16; 8], h: usize, cnt: &mut [u8; 8], left: usize, rot: &[(i32, u16)], i: usize, yp: usize, sx: i32) -> bool {
    if i == rot.len() { return cov_dfs(e, h, cnt, left - 1); }
    let m = (rot[i].1 as u32) << sx; if m > 0x3ff { return false; }
    let m = m as u16;
    for y in yp + 1..h {
        if e[y] & m == m {
            e[y] &= !m;
            let r = cov_rest(e, h, cnt, left, rot, i + 1, y, sx);
            e[y] |= m;
            if r { return true; }
        }
    }
    false
}
/// S2XDISK=nb: the same exact layered DP with each layer kept on disk in nb buckets by (board, h), so a bucket holds
/// whole groups and memory is one bucket and its children. Children of every input bucket are compacted per output
/// bucket and appended to that bucket's file; duplicates across appends are removed when the bucket is loaded
/// (xcompact keeps the max atk per key). S2PATH reads the raw bucket files back. S2DOM and S2XUB are not supported.
fn s2x_disk(ctx: &mut Ctx, start: Key, seq: &[u8; 14]) -> i32 {
    assert!(!envc("S2DOM") && !envc("S2XUB"), "S2XDISK excludes S2DOM and S2XUB");
    use std::io::Write;
    let tab = AtkTab::new();
    let walls = env_flag(&COLS, "WALLS");
    let nt: usize = std::env::var("S2XT").ok().and_then(|s| s.parse().ok()).unwrap_or(1).max(1);
    let nb: usize = std::env::var("S2XDISK").ok().and_then(|s| s.parse().ok()).unwrap_or(64).max(1);
    let spin_old = std::env::var("SPINOLD").is_ok(); let spin_check = std::env::var("SPINCHECK").is_ok();
    let dir = std::env::var("S2PATHDIR").map(std::path::PathBuf::from).unwrap_or_else(|_| std::env::temp_dir());
    static RUN: AtomicUsize = AtomicUsize::new(0);
    let run = RUN.fetch_add(1, Ordering::Relaxed);
    let fname = |d: usize, b: usize| dir.join(format!("s2xd-{}-{}-{}-{}.bin", std::process::id(), run, d, b));
    const BM: u128 = (1u128 << 84) - 1;
    let want_path = envc("S2PATH");
    let mut pc = -1i32; let mut pcd: Vec<i32> = Vec::new();
    // layer 0: one state in its bucket
    for b in 0..nb { std::fs::File::create(fname(0, b)).expect("s2xd create"); }
    { let k = xpk(start, 0); let mut f = std::fs::OpenOptions::new().append(true).open(fname(0, xshard(start & BM, nb))).unwrap(); f.write_all(&xenc(&[k])).unwrap(); }
    let mut last = 0usize;
    for d in 0..14 {
        for b in 0..nb { std::fs::File::create(fname(d + 1, b)).expect("s2xd create"); }
        let mut tot = XStat { pc: -1, ..Default::default() };
        let (mut npar, mut nraw) = (0u64, 0u64); let rawn = std::sync::atomic::AtomicU64::new(0);
        for ib in 0..nb {
            let mut cur = xdload(&fname(d, ib));
            nraw += cur.len() as u64;
            xcompact(&mut cur);
            if !want_path { let _ = std::fs::remove_file(fname(d, ib)); }
            else { // keep the bucket for the backtrack, compacted (a full key always lands in one bucket, so this is its max)
                let by = xenc(&cur);
                std::fs::write(fname(d, ib), &by).expect("s2xd rewrite"); }
            if cur.is_empty() { continue; }
            npar += cur.len() as u64;
            cur.sort_unstable_by_key(|x| (x >> 8) & BM);
            let mut bounds: Vec<usize> = Vec::new();
            let mut i = 0; while i < cur.len() { bounds.push(i); let g = (cur[i] >> 8) & BM; while i < cur.len() && (cur[i] >> 8) & BM == g { i += 1; } } bounds.push(cur.len());
            let ng = bounds.len() - 1;
            let next = AtomicUsize::new(0);
            let chunk = (ng / (nt * 64)).max(1);
            let (curr, boundsr, tabr, nextr) = (&cur, &bounds, &tab, &next);
            let res: Vec<(Vec<XMap>, XStat)> = std::thread::scope(|sc| {
                let hs: Vec<_> = (0..nt).map(|_| sc.spawn(move || {
                    let mut c = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
                    let mut maps: Vec<XMap> = (0..nb).map(|_| Vec::new()).collect();
                    let mut st = XStat { pc: -1, ..Default::default() };
                    let mut ub = Ub { m: HashMap::default(), q: HashMap::default(), qs: [0; 14] };
                    loop { let s = nextr.fetch_add(chunk, Ordering::Relaxed); if s >= ng { break; }
                        for gi in s..(s + chunk).min(ng) { let (a, b) = (boundsr[gi], boundsr[gi + 1]); let par = xun(&curr[a..b]); s2x_group(&mut c, tabr, walls, par[0].0 & BM, &par, seq[d], &mut maps, &mut st, spin_old, spin_check, &mut ub, seq, d + 1, -1); } }
                    (maps, st)
                })).collect();
                hs.into_iter().map(|h| h.join().unwrap()).collect()
            });
            drop(cur);
            let mut cols: Vec<Vec<XMap>> = (0..nb).map(|_| Vec::new()).collect();
            for (m, st) in res { tot.ngr += st.ngr; tot.nfill += st.nfill; tot.nedge += st.nedge; tot.tpl += st.tpl; tot.tsp += st.tsp; tot.tfill += st.tfill; tot.nsp += st.nsp; tot.npl += st.npl; tot.pc = tot.pc.max(st.pc); for (s, x) in m.into_iter().enumerate() { cols[s].push(x); } }
            // compact each output bucket (nt buckets at a time) and append it to its file
            let nxt = AtomicUsize::new(0); let nxtr = &nxt;
            let cells: Vec<std::sync::Mutex<Vec<XMap>>> = cols.into_iter().map(std::sync::Mutex::new).collect(); let cellsr = &cells;
            let fr = &fname; let rawr = &rawn;
            std::thread::scope(|sc| { for _ in 0..nt { sc.spawn(move || { loop { let s = nxtr.fetch_add(1, Ordering::Relaxed); if s >= nb { break; }
                let col = std::mem::take(&mut *cellsr[s].lock().unwrap());
                let mut base: Vec<u128> = Vec::with_capacity(col.iter().map(|m| m.len()).sum());
                for m in col { base.extend_from_slice(&m); }
                if base.is_empty() { continue; }
                xcompact(&mut base);
                let by = xenc(&base); rawr.fetch_add(base.len() as u64, Ordering::Relaxed);
                let mut f = std::fs::OpenOptions::new().append(true).open(fr(d + 1, s)).expect("s2xd append"); f.write_all(&by).expect("s2xd write");
            } }); } });
        }
        if tot.pc > pc { pc = tot.pc; }
        pcd.push(tot.pc);
        let nout: u64 = rawn.load(Ordering::Relaxed);
        if envc("S2LAYER") { eprintln!("xd layer d={} parents={} (raw {}) groups={} fills={} edges={} out_raw={} pc={} t={:.2}s fill={:.2}s gen={:.2}s ({} pl) spin={:.2}s ({})", d + 1, npar, nraw, tot.ngr, tot.nfill, tot.nedge, nout, pc, now() - LT.with(|c| c.get()), tot.tfill, tot.tpl, tot.npl, tot.tsp, tot.nsp); }
        last = d + 1;
        if nout == 0 { break; }
    }
    if want_path && pc >= 0 {
        // every depth's buckets were rewritten compacted when read; x_path scans them one at a time
        let layers: Vec<Vec<std::path::PathBuf>> = (0..pcd.len()).map(|d| (0..nb).map(|b| fname(d, b)).collect()).collect();
        x_path(ctx, xdload, &layers, &pcd, pc, seq, walls, spin_old);
    }
    for d in 0..=last { for b in 0..nb { let _ = std::fs::remove_file(fname(d, b)); } }
    pc
}
fn check_mono() {
    let mut bad = 0;
    for b in -1..31 { for c in -1..31 { for l in 0..9 { for s in 0..3u8 { for e in [false, true] {
        let x = lock_attack(b, c, l, s, e);
        for (b2, c2) in [(b + 1, c), (b, c + 1)] { if b2 > 30 || c2 > 30 { continue; }
            let y = lock_attack(b2, c2, l, s, e);
            if y.0 < x.0 || y.1 < x.1 || y.2 < x.2 { bad += 1; if bad < 10 { eprintln!("mono fail b{} c{} l{} s{} e{} {:?} -> {:?}", b, c, l, s, e, x, y); } }
        } } } } } }
    eprintln!("CHECKMONO violations={}", bad);
}
/// returns (pc total or -1, best non-pc attack)
thread_local! { static LT: std::cell::Cell<f64> = std::cell::Cell::new(0.0); }
fn s2_one(ctx: &mut Ctx, memo: &mut Flat, occ: u128, held: u8, seq: &[u8; 14], bw: usize, finh: i32, finn: usize) -> (i32, i32) {
    let rows: Vec<u16> = (0..8).map(|y| (occ >> (10 * y) & 0x3ff) as u16).collect();
    let mut cur: Vec<(Key, i32)> = vec![(key(&rows, 8, held, 0, -1, -1), 0)];
    let (mut pc, mut np) = (-1i32, 0i32);
    memo.clear(); LT.with(|c| c.set(now()));
    let start0 = cur[0].0;
    if envc("S2XDISK") { return (s2x_disk(ctx, start0, seq), 0); }
    if envc("S2X") && !envc("S2XUB") { return (s2x(ctx, start0, seq, -1), 0); }
    if std::env::var("S2EXACT").is_ok() { let r = seq_solve(ctx, memo, cur[0].0, seq, 0, false) as i32; return (if r >= 0 { r } else { -1 }, 0); }
    for d in 0..14 {
        let mut nx: HashMap<Key, i32, FxBuild> = HashMap::default();
        for &(k, a) in &cur { for (ck, la) in ctx.kids(k, seq[d]) {
            let t = a + la;
            if ck == SUCC { pc = pc.max(t); continue; }
            let e = nx.entry(ck).or_insert(i32::MIN); if t > *e { *e = t; } } }
        if envc("S2LAYER") { eprintln!("layer d={} parents={} unique={} pc={} t={:.2}s", d + 1, cur.len(), nx.len(), pc, now() - LT.with(|c| c.get())); }
        let mut v: Vec<(i64, Key, i32)> = if bw >= nx.len() { nx.into_iter().map(|(k, a)| (0, k, a)).collect() } else {
            let mut v: Vec<(i64, Key, i32)> = nx.into_iter().map(|(k, a)| (20 * a as i64 + spin_score(k, 0), k, a)).collect();
            v.sort_unstable_by(|a, b| b.0.cmp(&a.0)); v.truncate(bw); v };
        for x in &v { np = np.max(x.2); }
        if finn > 0 && d + 1 >= 6 && d + 1 < 14 {
            let mut n = 0;
            let mut fv: Vec<&(i64, Key, i32)> = v.iter().collect();
            if finsel() { fv.sort_by_key(|x| (-(20 * x.2 as i64 - fin_pen(x.1)), x.1)); }
            for x in fv { if (x.1 >> 80 & 15) as i32 <= finh { let r = seq_solve(ctx, memo, x.1, seq, d + 1, false) as i32; if r >= 0 { pc = pc.max(x.2 + r); } n += 1; if n >= finn { break; } } }
        }
        cur = v.into_iter().map(|x| (x.1, x.2)).collect();
        if cur.is_empty() { break; }
    }
    // S2XUB: the beam's PC is a witness (lower bound); the exact DP then keeps only states that can still reach it.
    if envc("S2X") { return (s2x(ctx, start0, seq, pc), 0); }
    if envc("S2BB") { pc = s2_bb(ctx, key(&rows, 8, held, 0, -1, -1), seq, pc); }
    (pc, np)
}
// S2BB: exact max PC attack of one deal (Neon/solution-finder style branch and bound): the beam's PC is a witness
// (lower bound), then dfs_need2 (transposition table keyed by state + remaining pieces, sound attack bound, parity and
// vertical-I prunes) proves there is nothing at lb+1, raising lb on every witness it finds. ORDER_SECS caps one deal;
// a deal past it keeps the proven lower bound and is counted in S2UNK (never reported as exact).
thread_local! { static S2UB: std::cell::RefCell<Option<(Ub, HashMap<(Key, u64), i16, FxBuild>)>> = std::cell::RefCell::new(None); }
thread_local! { pub static S2UNK: std::cell::Cell<u32> = std::cell::Cell::new(0); }
fn s2_bb(ctx: &mut Ctx, start: Key, seq: &[u8; 14], lb: i32) -> i32 {
    S2UB.with(|c| {
        let mut g = c.borrow_mut();
        let (ub, memo) = g.get_or_insert_with(|| (Ub { m: HashMap::default(), q: HashMap::default(), qs: [0; 14] }, HashMap::default()));
        let mut lo = lb; let mut need = if lb >= 0 { lb + 1 } else { 0 }; let mut nodes = 0u64;
        arm_deadline();
        loop {
            match dfs_need2(ctx, ub, memo, start, seq, 0, need, &mut nodes) {
                None => return lo,
                Some(-1000) => { S2UNK.with(|u| u.set(u.get() + 1)); return lo; }
                Some(w) => { lo = w; need = w + 1; }
            }
        }
    })
}
/// FREE (Neon r42 fix): free-play beam, 8-row frame kept, no PC-tiling prune, a PC empties the board and play goes on.
fn free_kids(ctx: &mut Ctx, k: Key, c: u8) -> Vec<(Key, i32)> {
    let mut out: Set = HashMap::default();
    let (rows, _h, hold, f, b2b, combo) = unkey(k);
    let mut go = |ctx: &mut Ctx, p: u8, nhold: u8, out: &mut Set| {
        let pk = K[(p - 1) as usize];
        let list = placements(ctx.gen, &rows, pk, 8);
        for cells in list.iter() {
            let nh = apply(&rows, cells, 8, &mut ctx.tmp);
            let lines = 8 - nh;
            let empty = ctx.tmp.is_empty();
            let spin = if lines > 0 && pk == b'T' { ctx.sc.spin_of(&rows, cells) } else { 0 };
            let (a, nb, nc) = lock_attack(b2b, combo, lines, spin, empty);
            let ck = key(&ctx.tmp, 8, nhold, 0, nb, nc);
            let e = out.entry(ck).or_insert(i32::MIN); if a > *e { *e = a; }
        }
    };
    go(ctx, c, hold, &mut out);
    if f == 0 {
        if hold == NONE { out.entry(key(&rows, 8, c, 1, b2b, combo)).or_insert(0); }
        else { go(ctx, hold, c, &mut out); }
    }
    out.into_iter().collect()
}
fn s2_free(ctx: &mut Ctx, occ: u128, held: u8, seq: &[u8; 14], bw: usize) -> i32 {
    let rows: Vec<u16> = (0..8).map(|y| (occ >> (10 * y) & 0x3ff) as u16).collect();
    let mut cur: Vec<(Key, i32)> = vec![(key(&rows, 8, held, 0, -1, -1), 0)];
    let mut best = 0i32;
    for d in 0..14 {
        let mut nx: HashMap<Key, i32, FxBuild> = HashMap::default();
        for &(k, a) in &cur { for (ck, la) in free_kids(ctx, k, seq[d]) {
            let t = a + la; let e = nx.entry(ck).or_insert(i32::MIN); if t > *e { *e = t; } } }
        let mut v: Vec<(i64, Key, i32)> = nx.into_iter().map(|(k, a)| (20 * a as i64 + spin_score(k, 0), k, a)).collect();
        v.sort_unstable_by(|a, b| b.0.cmp(&a.0).then(a.1.cmp(&b.1))); v.truncate(bw);
        for x in &v { best = best.max(x.2); }
        cur = v.into_iter().map(|x| (x.1, x.2)).collect();
        if cur.is_empty() { break; }
    }
    best
}
fn s2score() {
    let env = |k: &str, d: usize| std::env::var(k).ok().and_then(|s| s.parse::<usize>().ok()).unwrap_or(d);
    let (limit, nth, kd, bw, finh, finn) = (env("LIMIT", usize::MAX), env("THREADS", 4), env("K2", 6), env("B2", 24), env("FINH", 4) as i32, env("FINN", 8));
    let seed = env("MC_SEED", 20261210) as u64;
    // SEQS=<14 letters>,... replaces the random deals with fixed ones (diagnostics).
    let deals = Arc::new(match std::env::var("SEQS") { Ok(v) => v.split(',').map(|q| { let mut s = [0u8; 14]; for (i, c) in q.bytes().take(14).enumerate() { s[i] = K.iter().position(|&k| k == c).expect("piece") as u8 + 1; } s }).collect(), Err(_) => s2_deals(kd, seed) });
    let t = now();
    // A board token is `hex` or `hex:P` (P in IOTSZJL = the piece already in hold, e.g. a 6-piece bag-1 board).
    let mut boards: Vec<(u128, u8)> = std::io::BufReader::new(std::fs::File::open(std::env::var("S2IN").unwrap()).unwrap()).lines().take(limit)
        .map(|l| { let l = l.unwrap(); let t = l.split_whitespace().last().unwrap().to_string();
            let (h, held) = match t.split_once(':') { Some((h, p)) => (h.to_string(), K.iter().position(|&c| c == p.as_bytes()[0]).expect("held piece") as u8 + 1), None => (t, NONE) };
            (u128::from_str_radix(&h, 16).unwrap(), held) }).collect();
    let probes: Vec<u128> = std::env::var("CHECK").map(|cs| cs.split(',').map(|h| u128::from_str_radix(h, 16).unwrap()).collect()).unwrap_or_default();
    for p in &probes { let c = (*p).min(mirror_occ(*p)); if !boards.iter().any(|&(b, h)| h == NONE && b.min(mirror_occ(b)) == c) { boards.push((*p, NONE)); } }
    eprintln!("read {} boards, K={} B={} FINH={} FINN={} ({:.0}s)", boards.len(), kd, bw, finh, finn, now() - t);
    let boards = Arc::new(boards); let next = Arc::new(AtomicUsize::new(0));
    let out = Arc::new(Mutex::new(Vec::<(i64, u128, i32, i32, String, u8)>::new()));
    let per = std::env::var("S2PER").is_ok();
    let fbw = env("FREE", 0);
    let hs: Vec<_> = (0..nth).map(|_| { let (b, n, o, dl) = (boards.clone(), next.clone(), out.clone(), deals.clone()); std::thread::spawn(move || {
        let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
        let mut memo = Flat::logged();
        let mut v = Vec::new();
        loop { let i = n.fetch_add(16, Ordering::Relaxed); if i >= b.len() { break; }
            for &(occ, held) in &b[i..(i + 16).min(b.len())] {
                let mheld = mirror_piece(held);
                let (mut sum, mut pcs, mut pcsum) = (0i64, 0i32, 0i32); let mut pd: Vec<String> = Vec::new();
                for s in dl.iter() {
                    let u0 = S2UNK.with(|u| u.get());
                    let (p1, n1) = s2_one(&mut ctx, &mut memo, occ, held, s, bw, finh, finn);
                    let (p2, n2) = s2_one(&mut ctx, &mut memo, mirror_occ(occ), mheld, s, bw, finh, finn);
                    let unk = S2UNK.with(|u| u.get()) > u0;
                    let p = p1.max(p2); let mut np = n1.max(n2);
                    if fbw > 0 && p < 0 { np = np.max(s2_free(&mut ctx, occ, held, s, fbw)).max(s2_free(&mut ctx, mirror_occ(occ), mheld, s, fbw)); }
                    let a = if p >= 0 { pcs += 1; pcsum += p; if fbw > 0 { p.max(np) } else { p } } else { np }; sum += a as i64;
                    if per { pd.push(format!("{}{}{}", a, if p >= 0 { "p" } else { "" }, if unk { "u" } else { "" })); } }
                v.push((sum, occ, pcs, pcsum, pd.join(","), held)); }
            if i % 4096 == 0 { eprintln!("  {} / {} ({:.0}s)", i, b.len(), now() - t); } }
        o.lock().unwrap().extend(v); }) }).collect();
    for h in hs { h.join().unwrap(); }
    let mut v = out.lock().unwrap().clone();
    v.sort_by(|a, b| (b.0, b.1).cmp(&(a.0, a.1)));
    eprintln!("scored {} ({:.0}s); top {:?}", v.len(), now() - t, v.iter().take(5).map(|x| (x.0, format!("{:x}", x.1), x.2)).collect::<Vec<_>>());
    for pr in &probes { let c = (*pr).min(mirror_occ(*pr));
        if let Some(e) = v.iter().find(|x| x.1.min(mirror_occ(x.1)) == c) { let better = v.iter().filter(|x| x.0 > e.0).count();
            eprintln!("probe {:x} s2={} mean={:.2} pc={}/{} pcmean={:.2} rank={}", pr, e.0, e.0 as f64 / kd as f64, e.2, kd, if e.2 > 0 { e.3 as f64 / e.2 as f64 } else { 0.0 }, better + 1); } }
    if let Ok(p) = std::env::var("S2OUT") { let mut f = std::io::BufWriter::new(std::fs::File::create(p).unwrap()); for x in &v { let hx = if x.5 == NONE { format!("{:x}", x.1) } else { format!("{:x}:{}", x.1, K[(x.5 - 1) as usize] as char) };
            if per { writeln!(f, "{} {} {} {} {}", x.0, hx, x.2, x.3, x.4).unwrap(); } else { writeln!(f, "{} {} {} {}", x.0, hx, x.2, x.3).unwrap(); } } }
}
