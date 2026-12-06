//! Six-line Perfect Clear openers: per bag-1 board, which bag-1 orders build it and how often a 6-line PC follows, with its attack.
//! CONSTRUCTED and quarantined like the TST-opener counts. No 180 rotation anywhere.
//!
//! Input lines `name#K:c,c,c,c/...` (6 or 7 pieces, cell = y*10+x, y up from the floor, every cell below row 6).
//! Output one JSON object per line:
//!   b1    5040 chars, one per bag-1 order (`perms()`), the least soft-drop cost of a build ending with f = 0, a digit, or
//!         '.' when no build ends with f = 0 (for a six-piece board the 7th kind is in hold; `b1f` is the same for f = 1).
//!   pc    {"f0": [count, attack_sum, hist], "f1": ...}: over the 5040*42 continuations (bag 2 in order, then two bag-3 pieces),
//!         how many reach a Perfect Clear of all six rows using 15 pieces in all, with no earlier PC, and the attack of the best
//!         (highest-attack) such play; hist[a] counts continuations whose best PC attack is a.
//! Moves: each dealt piece is placed, or (hold empty, not just held) held, or (hold full, not just held) swapped and the held
//! piece placed. Placements = pc_solver_rs engine movegen without 180 inside the frame (rows still to clear).
//! Attack per lock = oracle-rs garbage_calc with the corpus rules (b2b chaining, combo table multiplier, T-spins only, PC +10),
//! a T that clears credited with the best spin the engine's reach search gives that placement.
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

fn env_flag(v: &'static std::sync::OnceLock<bool>, name: &str) -> bool { *v.get_or_init(|| std::env::var(name).is_ok()) }
/// engine movegen without 180 (the only one this crate uses): fastgen's bit-parallel copy (gen2) behind a per-thread
/// cache. FASTGEN_CHECK compares every list with pc-solver-rs's movegen, GEN2_CHECK with fastgen's cell-by-cell gen.
fn placements(gen: Gen, rows: &[u16], pk: u8, h: i32) -> std::rc::Rc<[[u8; 4]]> {
    assert!(gen == Gen::EngineNo180);
    type C = HashMap<(u64, u8, i32), std::rc::Rc<[[u8; 4]]>, FxBuild>;
    thread_local! { static CACHE: std::cell::RefCell<C> = Default::default(); }
    static CHECK: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    static CHECK2: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    assert!(rows.len() <= 6);
    let mut rk: u64 = rows.len() as u64;
    for (i, &m) in rows.iter().enumerate() { rk |= (m as u64 & 0x3ff) << (4 + 10 * i); }
    let key = (rk, pk, h);
    if let Some(v) = CACHE.with(|c| c.borrow().get(&key).cloned()) { return v; }
    let v: std::rc::Rc<[[u8; 4]]> = fastgen::gen2(rows, pk, h).into();
    if env_flag(&CHECK2, "GEN2_CHECK") { assert!(&*fastgen::gen(rows, pk, h) == &*v, "gen2 differs rows={:?} p={} h={}", rows, pk, h); }
    if env_flag(&CHECK, "FASTGEN_CHECK") { assert!(&*pc_solver_rs::solver::placements(gen, rows, pk, h) == &*v, "fastgen differs"); }
    CACHE.with(|c| { let mut c = c.borrow_mut(); if c.len() > 2_000_000 { c.clear(); } c.insert(key, v.clone()); });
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
struct SpinCache { m: HashMap<u64, Vec<([u16; 4], u8)>, FxBuild> }
fn pack(rows: &[u16]) -> u64 { rows.iter().enumerate().fold(0u64, |a, (y, &r)| a | ((r & 0x3ff) as u64) << (10 * y)) }
impl SpinCache {
    fn spin_of(&mut self, rows: &[u16], cells: &[u8; 4]) -> u8 {
        let key = pack(rows);
        if self.m.len() > 200_000 { self.m.clear(); }
        let f = self.m.entry(key).or_insert_with(|| {
            let mut b = [[false; 10]; 40];
            for k in 0..60 { if key >> k & 1 == 1 { b[k / 10][k % 10] = true; } }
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
// state key: rows 60 bits | h 3 bits <<60 | hold 3 bits <<64 | f <<67 | (b2b+1) 5 bits <<68 | (combo+1) 5 bits <<73
type Key = u128;
const SUCC: Key = u128::MAX;
fn key(rows: &[u16], h: i32, hold: u8, f: u8, b2b: i32, combo: i32) -> Key {
    pack(rows) as u128 | (h as u128) << 60 | (hold as u128) << 64 | (f as u128) << 67 | ((b2b + 1).min(31) as u128) << 68 | ((combo + 1).min(31) as u128) << 73
}
fn unkey(k: Key) -> (Vec<u16>, i32, u8, u8, i32, i32) {
    let p = k as u64 & ((1u64 << 60) - 1);
    let h = (k >> 60 & 7) as i32;
    let mut rows: Vec<u16> = (0..6).map(|y| (p >> (10 * y) & 0x3ff) as u16).collect();
    while rows.last() == Some(&0) { rows.pop(); }
    (rows, h, (k >> 64 & 7) as u8, (k >> 67 & 1) as u8, (k >> 68 & 31) as i32 - 1, (k >> 73 & 31) as i32 - 1)
}
type Set = HashMap<Key, i32, FxBuild>;

struct Ctx { sc: SpinCache, tmp: Vec<u16>, gen: Gen }
impl Ctx {
    /// place piece `p` (kind index 1..=7) from state; push results into `out` with new hold/f.
    fn place(&mut self, rows: &[u16], h: i32, p: u8, b2b: i32, combo: i32, atk: i32, nhold: u8, nf: u8, out: &mut Set) {
        let pk = K[(p - 1) as usize];
        let list = placements(self.gen, rows, pk, h);
        for cells in list.iter() {
            let nh = apply(rows, cells, h, &mut self.tmp);
            let lines = h - nh;
            let empty = self.tmp.is_empty();
            if empty && nh > 0 { continue; } // an earlier PC does not count
            if !empty && !walls_ok(&self.tmp, nh) { continue; }
            // NOATK (SETUPS only): every figure is whether a PC exists, so the spin and attack are never computed.
            let (tot, k) = if noatk() {
                (atk, if empty { SUCC } else { key(&self.tmp, nh, nhold, nf, -1, -1) })
            } else {
                let spin = if lines > 0 && pk == b'T' { self.sc.spin_of(rows, cells) } else { 0 };
                let (a, nb, nc) = lock_attack(b2b, combo, lines, spin, empty);
                (atk + a, if empty { SUCC } else { key(&self.tmp, nh, nhold, nf, nb, nc) })
            };
            let e = out.entry(k).or_insert(i32::MIN);
            if tot > *e { *e = tot; }
        }
    }
    fn step(&mut self, cur: &Set, c: u8) -> Set {
        let mut nx: Set = HashMap::default();
        for (&k, &atk) in cur {
            if k == SUCC { let e = nx.entry(SUCC).or_insert(i32::MIN); if atk > *e { *e = atk; } continue; }
            let (rows, h, hold, f, b2b, combo) = unkey(k);
            self.place(&rows, h, c, b2b, combo, atk, hold, 0, &mut nx);
            if f == 1 { continue; }
            if hold == NONE {
                let k2 = key(&rows, h, c, 1, b2b, combo);
                let e = nx.entry(k2).or_insert(i32::MIN); if atk > *e { *e = atk; }
            } else {
                self.place(&rows, h, hold, b2b, combo, atk, c, 0, &mut nx);
            }
        }
        nx
    }
}

/// suffix count below `depth`: bag-2 orders of the pieces left, then the two bag-3 pieces.
fn suff(depth: usize) -> usize { match depth { d if d < 7 => (1..=(7 - d)).product::<usize>() * 42, 7 => 42, 8 => 6, _ => 1 } }
type Vec8 = std::rc::Rc<Vec<i8>>;
struct Memo { m: HashMap<(Key, u8, u8), Vec8, FxBuild>, bytes: usize, nodes: u64 }
impl Ctx {
    /// children of one state under piece `c`: child key -> best lock attack on the way
    fn kids(&mut self, k: Key, c: u8) -> Vec<(Key, i32)> {
        let mut nx: Set = HashMap::default();
        let (rows, h, hold, f, b2b, combo) = unkey(k);
        self.place(&rows, h, c, b2b, combo, 0, hold, 0, &mut nx);
        if f == 0 {
            if hold == NONE { nx.entry(key(&rows, h, c, 1, b2b, combo)).or_insert(0); }
            else { self.place(&rows, h, hold, b2b, combo, 0, c, 0, &mut nx); }
        }
        nx.into_iter().collect()
    }
}
/// best future attack for every suffix (-1 = no 6-line PC), indexed in suff order (next piece by kind rank).
fn solve(ctx: &mut Ctx, memo: &mut Memo, k: Key, depth: usize, used: u8, b3: u8) -> Vec8 {
    let n = suff(depth);
    if k == SUCC { return std::rc::Rc::new(vec![0; n]); }
    if depth == 9 { return std::rc::Rc::new(vec![-1]); }
    if let Some(v) = memo.m.get(&(k, used, b3)) { return v.clone(); }
    memo.nodes += 1;
    if memo.nodes % 500_000 == 0 { eprintln!("t {:?} nodes {} memo {} MB {} depth {}", std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_secs(), memo.nodes, memo.m.len(), memo.bytes >> 20, depth); }
    let mut res = vec![-1i8; n];
    let blk = suff(depth + 1);
    let mut j = 0usize;
    for c in 1..=7u8 {
        let bit = 1u8 << (c - 1);
        if depth < 7 { if used & bit != 0 { continue; } } else if b3 & bit != 0 { continue; }
        let (nu, nb) = if depth < 7 { (used | bit, 0) } else { (used, b3 | bit) };
        for (ck, a) in ctx.kids(k, c) {
            let sub = solve(ctx, memo, ck, depth + 1, nu, nb);
            let out = &mut res[j * blk..(j + 1) * blk];
            for i in 0..blk { if sub[i] >= 0 { let v = (sub[i] as i32 + a).min(127) as i8; if v > out[i] { out[i] = v; } } }
        }
        j += 1;
    }
    let v = std::rc::Rc::new(res);
    memo.bytes += n + 48;
    if memo.bytes > memo_cap() { memo.m.clear(); memo.bytes = 0; }
    memo.m.insert((k, used, b3), v.clone());
    v
}
/// sound prune: a column filled in every row still to clear is a wall no piece can cross (clears keep it full), so the
/// empty cells between two walls must be a whole number of pieces.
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
// read once: these sit on the hottest paths (every placement, every memo insert)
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
        assert!(v.len() == 4 && v[3] < 60, "piece cells");
        (k.as_bytes()[0], [v[0], v[1], v[2], v[3]])
    }).collect()
}

fn run(l: &str, pm: &[Vec<u8>], rc: &mut Reach) -> String {
    let (name, rest) = l.split_once('#').expect("name#pieces");
    let rest = rest.split('\t').next().unwrap();
    let ps = pieces(rest);
    assert!(ps.len() == 6 || ps.len() == 7);
    // PCONLY=1: skip the bag-1 vectors and solve the f values named in the line's second tab field ("0", "1" or "01").
    // B1ONLY=1: the bag-1 vectors only. The PC solve depends on occupancy and hold alone, so a run solves each such board once.
    let pconly = std::env::var("PCONLY").is_ok();
    let fs: String = l.split('\t').nth(1).unwrap_or("01").to_string();
    let (v0, v1) = if pconly { (String::new(), String::new()) } else { b1vec(&ps, rc, pm) };
    let mut rows = vec![0u16; 6];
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
        let mut memo = Memo { m: HashMap::default(), bytes: 0, nodes: 0 };
        let v = solve(&mut ctx, &mut memo, key(&rows, 6, hold, f, -1, -1), 0, 0, 0);
        if let Ok(xs) = std::env::var("XCHECK") { xcheck(&rows, hold, f, &v, xs.parse().unwrap()); }
        let (mut n, mut sum, mut hist) = (0u64, 0i64, vec![0u64; 0]);
        for &a in v.iter() { if a >= 0 { n += 1; sum += a as i64; let a = a as usize; if hist.len() <= a { hist.resize(a + 1, 0); } hist[a] += 1; } }
        res += &format!(",\"f{}\":{{\"n\":{},\"sum\":{},\"hist\":{:?},\"nodes\":{},\"memo\":{}}}", f, n, sum, hist, memo.nodes, memo.m.len());
    }
    format!("{{\"name\":{:?},\"b1\":\"{}\",\"b1f\":\"{}\"{},\"secs\":{:.1}}}", name, v0, v1, res, t0.elapsed().as_secs_f64())
}

fn main() {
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
                let r = if std::env::var("SETUPS").is_ok() { setups(&lines[i], &mut rc) } else if std::env::var("EXAMPLE").is_ok() { example(&lines[i], &mut rc) } else { run(&lines[i], &pm, &mut rc) };
                eprintln!("{}", &r[..r.len().min(0)]);
                out.lock().unwrap()[i] = Some(r);
                if rc.cache.len() > 200_000 { rc.cache.clear(); }
            }
        }).unwrap());
    }
    for h in hs { h.join().unwrap(); }
    let so = std::io::stdout(); let mut so = so.lock();
    for r in out.lock().unwrap().iter() { writeln!(so, "{}", r.as_ref().unwrap()).unwrap(); }
}

/// sampled cross-check against pc_solver_rs::solver::solve (frame 6, same movegen): decode suffix i, ask the solver.
fn xcheck(rows: &[u16], hold: u8, f: u8, v: &[i8], n: usize) {
    let (mut agree, mut only6, mut onlys) = (0, 0, 0);
    let mut x: u64 = 0x9e3779b97f4a7c15;
    for _ in 0..n {
        x ^= x << 13; x ^= x >> 7; x ^= x << 17;
        let mut i = (x % v.len() as u64) as usize;
        let idx = i;
        let (mut used, mut b3, mut seq) = (0u8, 0u8, vec![]);
        for d in 0..9 {
            let blk = suff(d + 1);
            let j = i / blk; i %= blk;
            let free: Vec<u8> = (1..=7u8).filter(|c| if d < 7 { used >> (c - 1) & 1 == 0 } else { b3 >> (c - 1) & 1 == 0 }).collect();
            let c = free[j];
            if d < 7 { used |= 1 << (c - 1); } else { b3 |= 1 << (c - 1); }
            seq.push(K[(c - 1) as usize]);
        }
        let hk = if hold == NONE { b'.' } else { K[(hold - 1) as usize] };
        let mut memo = pc_solver_rs::solver::Memo { m: HashMap::default() };
        // f = 1: the first dealt piece went to hold already (hold was empty)
        let (cur, h0, ptr) = (seq[0], hk, 1); // f = 1 forbids holding the first piece; the solver allows it, so it is a superset there
        let r = pc_solver_rs::solver::solve(rows, 6, cur, if h0 == b'.' { pc_solver_rs::solver::NONE } else { h0 }, &seq, ptr, &mut memo, 50_000_000, Gen::EngineNo180);
        let ok = matches!(r, Ok(pc_solver_rs::solver::Verdict::Ok { .. }));
        let mine = v[idx] >= 0;
        if ok == mine { agree += 1 } else if mine { only6 += 1; eprintln!("only pc6: {} {:?}", String::from_utf8_lossy(&seq), match &r { Ok(pc_solver_rs::solver::Verdict::False) => "false", Ok(pc_solver_rs::solver::Verdict::Short) => "short", Ok(_) => "ok", Err(_) => "budget" }); } else { onlys += 1; eprintln!("only solver: {}", String::from_utf8_lossy(&seq)); }
    }
    eprintln!("xcheck f{}: agree {} only_pc6 {} only_solver {}", f, agree, only6, onlys);
}

// ───────── worked examples ─────────
/// One move of a worked example: the dealt piece, what was done with it, the piece placed (if any) and its cells in the
/// frame as it stood before the lock (cell = y*10+x over the rows still to clear), the lines it cleared, its spin and attack.
#[derive(Clone, Debug)]
struct Step { deal: u8, act: u8, kind: u8, cells: [u8; 4], lines: i32, spin: u8, atk: i32 }
impl Ctx {
    fn moves(&mut self, k: Key, c: u8) -> Vec<(Key, Step)> {
        let (rows, h, hold, f, b2b, combo) = unkey(k);
        let mut out = vec![];
        let mut put = |ctx: &mut Ctx, p: u8, nhold: u8, act: u8, out: &mut Vec<(Key, Step)>| {
            let pk = K[(p - 1) as usize];
            let list = placements(ctx.gen, &rows, pk, h);
            for cells in list.iter() {
                let nh = apply(&rows, cells, h, &mut ctx.tmp);
                let lines = h - nh;
                let empty = ctx.tmp.is_empty();
                if empty && nh > 0 { continue; }
                if !empty && !walls_ok(&ctx.tmp, nh) { continue; }
                let spin = if lines > 0 && pk == b'T' { ctx.sc.spin_of(&rows, cells) } else { 0 };
                let (a, nb, nc) = lock_attack(b2b, combo, lines, spin, empty);
                let ck = if empty { SUCC } else { key(&ctx.tmp, nh, nhold, 0, nb, nc) };
                out.push((ck, Step { deal: K[(c - 1) as usize], act, kind: pk, cells: *cells, lines, spin, atk: a }));
            }
        };
        put(self, c, hold, b'p', &mut out);
        if f == 0 {
            if hold == NONE { out.push((key(&rows, h, c, 1, b2b, combo), Step { deal: K[(c - 1) as usize], act: b'h', kind: 0, cells: [0; 4], lines: 0, spin: 0, atk: 0 })); }
            else { put(self, hold, c, b's', &mut out); }
        }
        out
    }
}
/// best attack of a 6-line PC for one fixed 9-piece deal, and the plan (moves in deal order) that reaches it.
fn plan(ctx: &mut Ctx, start: Key, seq: &[u8]) -> Option<(i32, Vec<Step>)> {
    fn best(ctx: &mut Ctx, m: &mut HashMap<(Key, usize), i32, FxBuild>, k: Key, d: usize, seq: &[u8]) -> i32 {
        if k == SUCC { return 0; }
        if d == seq.len() { return i32::MIN; }
        if let Some(&v) = m.get(&(k, d)) { return v; }
        let mut b = i32::MIN;
        for (ck, s) in ctx.moves(k, seq[d]) {
            let sub = best(ctx, m, ck, d + 1, seq);
            if sub != i32::MIN && sub + s.atk > b { b = sub + s.atk; }
        }
        m.insert((k, d), b);
        b
    }
    let mut m: HashMap<(Key, usize), i32, FxBuild> = HashMap::default();
    let v = best(ctx, &mut m, start, 0, seq);
    if v == i32::MIN { return None; }
    let (mut k, mut d, mut left, mut steps) = (start, 0usize, v, vec![]);
    while k != SUCC {
        let mv = ctx.moves(k, seq[d]);
        // first move in movegen order that keeps the best value: deterministic
        let (ck, s) = mv.into_iter().find(|(ck, s)| { let sub = best(ctx, &mut m, *ck, d + 1, seq); sub != i32::MIN && sub + s.atk == left }).expect("plan step");
        left -= s.atk; steps.push(s); k = ck; d += 1;
    }
    assert!(left == 0);
    Some((v, steps))
}
/// decode suffix index i (suff order) into the 9 dealt kinds (1..=7)
fn decode(mut i: usize) -> Vec<u8> {
    let (mut used, mut b3, mut seq) = (0u8, 0u8, vec![]);
    for d in 0..9 {
        let blk = suff(d + 1);
        let j = i / blk; i %= blk;
        let free: Vec<u8> = (1..=7u8).filter(|c| if d < 7 { used >> (c - 1) & 1 == 0 } else { b3 >> (c - 1) & 1 == 0 }).collect();
        let c = free[j];
        if d < 7 { used |= 1 << (c - 1); } else { b3 |= 1 << (c - 1); }
        seq.push(c);
    }
    seq
}
fn step_json(s: &Step) -> String {
    let kind = if s.kind == 0 { String::from("null") } else { format!("\"{}\"", s.kind as char) };
    format!("{{\"deal\":\"{}\",\"act\":\"{}\",\"kind\":{},\"cells\":{:?},\"lines\":{},\"spin\":{},\"atk\":{}}}",
        s.deal as char, s.act as char, kind, if s.kind == 0 { vec![] } else { s.cells.to_vec() }, s.lines, s.spin, s.atk)
}
/// one placement order of bag 1 from empty: min total soft drops over the subset DAG, ties to the lower piece index.
fn b1order(ps: &[(u8, [u16; 4])], rc: &mut Reach) -> Option<(u8, Vec<usize>)> {
    let n = ps.len();
    let e = edges(ps, rc);
    let full = (1usize << n) - 1;
    let mut best = vec![INF; 1 << n];
    best[full] = 0;
    for m in (0..full).rev() {
        for i in 0..n { if let Some(c) = e[m][i] { let t = best[m | 1 << i]; if t != INF { let v = t + c; if v < best[m] { best[m] = v; } } } }
    }
    if best[0] == INF { return None; }
    let (mut m, mut out) = (0usize, vec![]);
    while m != full {
        let i = (0..n).find(|&i| e[m][i].map_or(false, |c| best[m | 1 << i] != INF && best[m | 1 << i] + c == best[m])).unwrap();
        out.push(i); m |= 1 << i;
    }
    Some((best[0], out))
}
/// EXAMPLE=1: worked examples for one board, found by probing fixed deals with plan() (no full solve).
/// Line: `name#tiling|tiling...\tf0_mode\tf0_hi\tf1_mode` (-1 = no target). The first tiling with a bag-1 build (least soft
/// drops) is drawn. For each target attack a, deals idx_k = k*131071 mod 211680 (k < PROBES, default 500) are planned; among
/// the first 8 whose best PC attack is exactly a, the one with fewest hold/swap moves (then lowest k) is kept. A missed target
/// is reported as missed, never filled in.
fn example(l: &str, rc: &mut Reach) -> String {
    let (name, rest) = l.split_once('#').expect("name#tilings");
    let mut fields = rest.split('\t');
    let tls: Vec<Vec<(u8, [u16; 4])>> = fields.next().unwrap().split('|').map(pieces).collect();
    let tg: Vec<i32> = fields.map(|s| s.parse().unwrap()).collect();
    assert!(tg.len() == 3, "three targets");
    let mut chosen = None;
    for ps in &tls { if let Some((sd, ord)) = b1order(ps, rc) { if chosen.as_ref().map_or(true, |c: &(u8, Vec<usize>, &Vec<(u8, [u16; 4])>)| sd < c.0) { chosen = Some((sd, ord, ps)); } } }
    let Some((sd, ord, ps)) = chosen else { return format!("{{\"name\":{:?},\"unbuildable\":true}}", name); };
    let mut rows = vec![0u16; 6];
    for p in ps.iter() { for &c in &p.1 { rows[(c / 10) as usize] |= 1 << (c % 10); } }
    while rows.last() == Some(&0) { rows.pop(); }
    let hold = if ps.len() == 6 { (K.iter().position(|&k| !ps.iter().any(|p| p.0 == k)).unwrap() + 1) as u8 } else { NONE };
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let probes: usize = std::env::var("PROBES").ok().and_then(|s| s.parse().ok()).unwrap_or(500);
    let targets = [("mode", 0u8, tg[0]), ("hi", 0, tg[1]), ("f1mode", 1, tg[2])];
    let mut ex = vec![];
    let mut cache: HashMap<(u8, usize), Option<(i32, Vec<Step>)>> = HashMap::new();
    for (pick, f, a) in targets {
        if a < 0 { continue; }
        let start = key(&rows, 6, hold, f, -1, -1);
        let mut best: Option<(usize, usize, usize, i32, Vec<Step>)> = None;
        let mut hits = 0;
        for k in 0..probes {
            let idx = (k * 131071) % 211680;
            let r = cache.entry((f, idx)).or_insert_with(|| plan(&mut ctx, start, &decode(idx))).clone();
            let Some((atk, steps)) = r else { continue };
            if atk != a { continue; }
            let moves = steps.iter().filter(|s| s.act != b'p').count();
            if best.as_ref().map_or(true, |b| moves < b.0) { best = Some((moves, k, idx, atk, steps)); }
            hits += 1;
            if hits >= 8 { break; }
        }
        match best {
            None => ex.push(format!("{{\"pick\":\"{}\",\"f\":{},\"target\":{},\"missed\":true}}", pick, f, a)),
            Some((_, k, idx, atk, steps)) => {
                let s: String = decode(idx).iter().map(|&c| K[(c - 1) as usize] as char).collect();
                ex.push(format!("{{\"pick\":\"{}\",\"f\":{},\"target\":{},\"probe\":{},\"idx\":{},\"seq\":\"{}\",\"atk\":{},\"steps\":[{}]}}", pick, f, a, k, idx, s, atk,
                    steps.iter().map(step_json).collect::<Vec<_>>().join(",")));
            }
        }
    }
    let b1: Vec<String> = ord.iter().map(|&i| format!("{{\"kind\":\"{}\",\"cells\":{:?}}}", ps[i].0 as char, ps[i].1)).collect();
    format!("{{\"name\":{:?},\"hold\":{},\"b1sd\":{},\"b1\":[{}],\"ex\":[{}]}}", name,
        if hold == NONE { "null".to_string() } else { format!("\"{}\"", K[(hold - 1) as usize] as char) }, sd, b1.join(","), ex.join(","))
}

// ───────── bag-2 end shapes ─────────
/// SETUPS=1 (with NOATK=1): for one board (f = 0), every board reachable after bag 2 is a SHAPE (rows still to clear, h,
/// hold). A shape covers the (bag-2 order, bag-3 pair) deals on which some play reaches that shape and then a 6-line PC. The
/// union over shapes is exactly the board's f0 count. Greedy cover: the shape adding the most uncovered deals, ties to the
/// smaller key, up to TOP (default 5) shapes, stopping once a pick adds under 1% of the PC deals. Each pick carries its own
/// coverage, its gain, and one worked deal (the lowest new deal of the order with the most new deals): bag 2 played to the
/// shape, then the best-attack bag-3 PC. Line: `name#tiling|tiling...`.
/// rows | h | hold, with f = 0 and no b2b/combo (the key layout above)
fn shape_of(k: Key) -> Key { k & ((1u128 << 67) - 1) }
/// NOATK children of one state: the same set as `kids` (keys only), on packed rows. KIDS_CHECK compares them.
fn kids_check() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); env_flag(&V, "KIDS_CHECK") }
/// the children of one board for one piece, line clears and wall check applied: packed rows | nh << 60, or u64::MAX for a PC. Cached per thread.
fn children(rows: &[u16], pc: u8, h: i32) -> std::rc::Rc<[u64]> {
    type C = HashMap<(u64, u8, i32), std::rc::Rc<[u64]>, FxBuild>;
    thread_local! { static CC: std::cell::RefCell<C> = Default::default(); }
    let mut rk: u64 = rows.len() as u64;
    for (i, &m) in rows.iter().enumerate() { rk |= (m as u64 & 0x3ff) << (4 + 10 * i); }
    let key = (rk, pc, h);
    if let Some(v) = CC.with(|c| c.borrow().get(&key).cloned()) { return v; }
    let pk = K[(pc - 1) as usize];
    // through `placements`, so FASTGEN_CHECK and GEN2_CHECK cover this path too (same list, one more cache lookup on a miss)
    let list = placements(Gen::EngineNo180, rows, pk, h);
    let mut out: Vec<u64> = Vec::with_capacity(list.len());
    let mut base = [0u16; 6]; base[..rows.len()].copy_from_slice(rows);
    for cells in list.iter() {
        let mut r = base;
        for &cc in cells { r[(cc / 10) as usize] |= 1 << (cc % 10); }
        let mut q = [0u16; 6]; let mut m = 0usize;
        for y in 0..h as usize { if r[y] != 0x3ff { q[m] = r[y]; m += 1; } }
        let nh = m as i32;
        let mut packed = 0u64;
        for y in 0..m { packed |= (q[y] as u64) << (10 * y); }
        if packed == 0 { if nh > 0 { continue; } out.push(u64::MAX); continue; }
        let mut full = 0x3ffu16;
        for y in 0..m { full &= q[y]; }
        if full != 0 {
            let mut cnt = 0u32; let mut ok = true;
            for x in 0..=10 {
                if x == 10 || full >> x & 1 == 1 { if cnt % 4 != 0 { ok = false; break; } cnt = 0; }
                else { for y in 0..m { if q[y] >> x & 1 == 0 { cnt += 1; } } }
            }
            if !ok { continue; }
        }
        out.push(packed | (nh as u64) << 60);
    }
    out.sort_unstable(); out.dedup();
    let v: std::rc::Rc<[u64]> = out.into();
    CC.with(|c| { let mut c = c.borrow_mut(); if c.len() > 2_000_000 { c.clear(); } c.insert(key, v.clone()); });
    v
}
fn kids_fast(k: Key, c: u8, out: &mut Vec<Key>) {
    out.clear();
    let p = k as u64 & ((1u64 << 60) - 1);
    let h = (k >> 60 & 7) as i32;
    let hold = (k >> 64 & 7) as u8;
    let f = (k >> 67 & 1) as u8;
    let hi = k >> 68 << 68; // b2b/combo bits, carried as key() would
    let mut rows = [0u16; 6];
    let mut n = 0usize;
    for y in 0..6 { rows[y] = (p >> (10 * y) & 0x3ff) as u16; if rows[y] != 0 { n = y + 1; } }
    let lo = |rows: &[u16; 6], n: usize, h: i32, pc: u8, nhold: u8, nf: u8, out: &mut Vec<Key>| {
        let ch = children(&rows[..n], pc, h);
        for &c in ch.iter() {
            if c == u64::MAX { out.push(SUCC); } else { out.push(c as u128 | (nhold as u128) << 64 | (nf as u128) << 67); }
        }
    };
    let _ = hi;
    lo(&rows, n, h, c, hold, 0, out);
    if f == 0 {
        if hold == NONE { out.push(p as u128 | (h as u128) << 60 | (c as u128) << 64 | 1u128 << 67 | hi); }
        else { lo(&rows, n, h, hold, c, 0, out); }
    }
    out.sort_unstable(); out.dedup();
}
struct Fwd { by: HashMap<Key, Vec<(u16, u64)>, FxBuild>, union: Vec<u64>, memo: Memo }
const OW: usize = 79;

/// The bag-2 walk, layer by layer: depth d holds each distinct state once, with a bitset of the order prefixes (length d,
/// lex order, index tables `child`) that reach it, so a state shared by many prefixes is expanded once per piece. The
/// depth-6 -> 7 edges go straight into (shape, bag-3 PC mask) groups, each with the set of full orders; `by` and `union`
/// come out exactly as the recursive walk (SETUPS_REF) builds them, orders in increasing lex index.
fn fwd_bits2(ctx: &mut Ctx, fw: &mut Fwd, start: Key, pre: &[u8]) {
    // prefix tables: prefixes of length d in lex order; child[d][p*8+c] = index of p+c at length d+1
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
    let mut cur_keys: Vec<Key> = vec![start];
    let mut cur_bits: Vec<u64> = vec![1u64];
    let mut v: Vec<Key> = Vec::new();
    let mut m7s: HashMap<Key, u64, FxBuild> = HashMap::default();
    let mut groups: HashMap<(Key, u64), usize, FxBuild> = HashMap::default();
    let mut gbits: Vec<[u64; OW]> = Vec::new(); let mut gkey: Vec<(Key, u64)> = Vec::new();
    let mut m = vec![0u64; OW];
    for d in 0..7 {
        let (w0, w1) = (wd(d), wd(d + 1));
        let chd = &child[d];
        let mut ids: HashMap<Key, u32, FxBuild> = HashMap::default();
        let mut nkeys: Vec<Key> = Vec::new();
        let mut nbits: Vec<u64> = Vec::new();
        for i in 0..cur_keys.len() {
            let k = cur_keys[i];
            let b = &cur_bits[i * w0..(i + 1) * w0];
            for c in 1..=7u8 {
                if d < pre.len() && pre[d] != c { continue; }
                for w in 0..w1 { m[w] = 0; }
                let mut any = 0u64;
                for w in 0..w0 { let mut x = b[w]; while x != 0 { let t = x.trailing_zeros() as usize; x &= x - 1;
                    let q = chd[(w * 64 + t) * 8 + c as usize]; if q != u16::MAX { m[q as usize >> 6] |= 1 << (q & 63); any = 1; } } }
                if any == 0 { continue; }
                if noatk() && k >> 68 == 0 { kids_fast(k, c, &mut v);
                    if kids_check() { let mut o: Vec<Key> = ctx.kids(k, c).into_iter().map(|x| x.0).collect(); o.sort_unstable(); assert!(o == v, "kids_fast differs"); }
                } else { v = ctx.kids(k, c).into_iter().map(|x| x.0).collect(); v.sort_unstable(); v.dedup(); }
                if d < 6 {
                    for &ck in v.iter() {
                        let q = *ids.entry(ck).or_insert_with(|| { nkeys.push(ck); nbits.resize(nbits.len() + w1, 0); nkeys.len() as u32 - 1 });
                        let nb = &mut nbits[q as usize * w1..(q as usize + 1) * w1];
                        for w in 0..w1 { nb[w] |= m[w]; }
                    }
                } else {
                    for &ck in v.iter() {
                        let mm = match m7s.get(&ck) { Some(&x) => x, None => {
                            assert!(ck != SUCC, "a PC inside bag 2");
                            let r = solve(ctx, &mut fw.memo, ck, 7, 0x7f, 0);
                            let mut x = 0u64;
                            for j in 0..42 { if r[j] >= 0 { x |= 1 << j; } }
                            m7s.insert(ck, x); x } };
                        if mm == 0 { continue; }
                        let gk = (shape_of(ck), mm);
                        let g = *groups.entry(gk).or_insert_with(|| { gbits.push([0u64; OW]); gkey.push(gk); gbits.len() - 1 });
                        let gb = &mut gbits[g];
                        for w in 0..OW { gb[w] |= m[w]; }
                    }
                }
            }
        }
        cur_keys = nkeys; cur_bits = nbits;
    }
    let mut trip: Vec<(Key, u16, u64)> = Vec::new();
    for g in 0..gbits.len() {
        let (sh, m) = gkey[g];
        for w in 0..OW { let mut x = gbits[g][w]; while x != 0 { let t = x.trailing_zeros() as usize; x &= x - 1; trip.push((sh, (w * 64 + t) as u16, m)); } }
    }
    trip.sort_unstable_by_key(|t| (t.0, t.1));
    let mut i = 0;
    while i < trip.len() {
        let (sh, o, mut m) = trip[i]; i += 1;
        while i < trip.len() && trip[i].0 == sh && trip[i].1 == o { m |= trip[i].2; i += 1; }
        fw.by.entry(sh).or_default().push((o, m)); fw.union[o as usize] |= m;
    }
}
/// SETUPS_REF: the plain recursive walk the fast path replaced (one HashSet of states per order prefix). Slow; kept to
/// cross-check fwd_bits2, whose `by` and `union` it must reproduce exactly.
struct FwdRef { m7: HashMap<Key, u64, FxBuild>, kc: HashMap<(Key, u8), Vec<Key>, FxBuild>, by: HashMap<Key, Vec<(u16, u64)>, FxBuild>, union: Vec<u64>, memo: Memo }
fn fwd(ctx: &mut Ctx, fw: &mut FwdRef, states: &[Key], depth: usize, used: u8, o: usize, pre: &[u8]) {
    if depth == 7 {
        let mut seen: HashMap<Key, u64, FxBuild> = HashMap::default();
        for &s in states {
            assert!(s != SUCC, "a PC inside bag 2");
            // the bag-3 PC mask of a depth-7 state depends on the state alone; one state recurs across many orders
            let m = match fw.m7.get(&s) { Some(&m) => m, None => {
                let v = solve(ctx, &mut fw.memo, s, 7, 0x7f, 0);
                let mut m = 0u64;
                for j in 0..42 { if v[j] >= 0 { m |= 1 << j; } }
                fw.m7.insert(s, m); m
            } };
            if m == 0 { continue; }
            *seen.entry(shape_of(s)).or_insert(0) |= m;
        }
        for (sh, m) in seen { fw.by.entry(sh).or_default().push((o as u16, m)); fw.union[o] |= m; }
        return;
    }
    let fact: usize = (1..=(6 - depth)).product();
    let mut j = 0usize;
    for c in 1..=7u8 {
        let bit = 1u8 << (c - 1);
        if used & bit != 0 { continue; }
        if depth < pre.len() && pre[depth] != c { j += 1; continue; }
        let mut nx: Vec<Key> = Vec::new();
        let mut seen: std::collections::HashSet<Key, FxBuild> = Default::default();
        for &s in states {
            if !fw.kc.contains_key(&(s, c)) {
                if fw.kc.len() > 2_000_000 { fw.kc.clear(); }
                let v: Vec<Key> = ctx.kids(s, c).into_iter().map(|x| x.0).collect();
                fw.kc.insert((s, c), v);
            }
            for &ck in &fw.kc[&(s, c)] { if seen.insert(ck) { nx.push(ck); } }
        }
        if !nx.is_empty() { fwd(ctx, fw, &nx, depth + 1, used | bit, o + j * fact, pre); }
        j += 1;
    }
}
/// bag 2 played from `k` along seq[d..7] to a state of shape `target` from which seq[7..9] reaches a PC; steps in order.
fn reach_shape(ctx: &mut Ctx, fail: &mut std::collections::HashSet<(Key, usize), FxBuild>, k: Key, d: usize, seq: &[u8], target: Key) -> Option<Vec<Step>> {
    if d == 7 {
        if shape_of(k) != target { return None; }
        return plan(ctx, k, &seq[7..9]).map(|(_, st)| st);
    }
    if fail.contains(&(k, d)) { return None; }
    for (ck, s) in ctx.moves(k, seq[d]) {
        if ck == SUCC { continue; }
        if let Some(mut rest) = reach_shape(ctx, fail, ck, d + 1, seq, target) { rest.insert(0, s); return Some(rest); }
    }
    fail.insert((k, d));
    None
}
fn setups(l: &str, rc: &mut Reach) -> String {
    let (name, rest) = l.split_once('#').expect("name#tilings");
    let tls: Vec<Vec<(u8, [u16; 4])>> = rest.split('\t').next().unwrap().split('|').map(pieces).collect();
    let mut chosen = None;
    for ps in &tls { if let Some((sd, ord)) = b1order(ps, rc) { if chosen.as_ref().map_or(true, |c: &(u8, Vec<usize>, &Vec<(u8, [u16; 4])>)| sd < c.0) { chosen = Some((sd, ord, ps)); } } }
    let Some((sd, ord, ps)) = chosen else { return format!("{{\"name\":{:?},\"unbuildable\":true}}", name); };
    let mut rows = vec![0u16; 6];
    for p in ps.iter() { for &c in &p.1 { rows[(c / 10) as usize] |= 1 << (c % 10); } }
    while rows.last() == Some(&0) { rows.pop(); }
    let hold = if ps.len() == 6 { (K.iter().position(|&k| !ps.iter().any(|p| p.0 == k)).unwrap() + 1) as u8 } else { NONE };
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let t0 = std::time::Instant::now();
    let start = key(&rows, 6, hold, 0, -1, -1);
    let mut fw = Fwd { by: HashMap::default(), union: vec![0; 5040], memo: Memo { m: HashMap::default(), bytes: 0, nodes: 0 } };
    // SETUPS_PART=<letters>: only the bag-2 orders starting with these pieces; dump the per-order shape masks for a
    // later SETUPS_MERGE run, which unions the parts (they cover disjoint orders) and does the cover and witnesses.
    let part: Option<Vec<u8>> = std::env::var("SETUPS_PART").ok().map(|p| p.bytes().map(|b| (K.iter().position(|&k| k == b).expect("piece letter") + 1) as u8).collect());
    if let Ok(dir) = std::env::var("SETUPS_MERGE") {
        let mut parts = 0;
        for e in std::fs::read_dir(&dir).expect("SETUPS_MERGE dir") {
            let path = e.unwrap().path();
            let f = path.file_name().unwrap().to_string_lossy().to_string();
            if !(f.starts_with(&format!("{}.", name)) && f.ends_with(".part")) { continue; }
            parts += 1;
            for line in std::fs::read_to_string(&path).unwrap().lines().skip(1) {
                if line.is_empty() { continue; }
                let mut it = line.split(' ');
                let sh = Key::from_str_radix(it.next().unwrap(), 16).unwrap();
                let o: u16 = it.next().unwrap().parse().unwrap();
                let m = u64::from_str_radix(it.next().unwrap(), 16).unwrap();
                fw.by.entry(sh).or_default().push((o, m)); fw.union[o as usize] |= m;
            }
        }
        assert!(parts > 0, "no parts for {}", name);
        // fwd pushes a shape's orders in increasing o, and the greedy's witness choice reads that order
        for v in fw.by.values_mut() { v.sort(); for w in v.windows(2) { assert!(w[0].0 != w[1].0, "order twice"); } }
    } else {
        let pre = part.as_deref().unwrap_or(&[]);
        if std::env::var("SETUPS_REF").is_ok() {
            let mut fr = FwdRef { m7: HashMap::default(), kc: HashMap::default(), by: HashMap::default(), union: vec![0; 5040], memo: Memo { m: HashMap::default(), bytes: 0, nodes: 0 } };
            fwd(&mut ctx, &mut fr, &[start], 0, 0, 0, pre);
            fw.by = fr.by; fw.union = fr.union;
        } else { fwd_bits2(&mut ctx, &mut fw, start, pre); }
    }
    if let Some(p) = &part {
        let mut ks: Vec<&Key> = fw.by.keys().collect(); ks.sort();
        let mut d = format!("{} {} {:.1}\n", name, p.iter().map(|&c| K[(c - 1) as usize] as char).collect::<String>(), t0.elapsed().as_secs_f64());
        for k in ks { for &(o, m) in &fw.by[k] { d.push_str(&format!("{:x} {} {:x}\n", k, o, m)); } }
        return d;
    }
    let total: u64 = fw.union.iter().map(|m| m.count_ones() as u64).sum();
    let nshapes = fw.by.len();
    let top: usize = std::env::var("TOP").ok().and_then(|s| s.parse().ok()).unwrap_or(5);
    let mut covered = vec![0u64; 5040];
    let mut keys: Vec<Key> = fw.by.keys().copied().collect();
    keys.sort();
    let mut out = vec![];
    let start_atk = key(&rows, 6, hold, 0, -1, -1);
    while out.len() < top {
        let mut best: Option<(u64, Key)> = None;
        for &sh in &keys {
            let g: u64 = fw.by[&sh].iter().map(|&(o, m)| (m & !covered[o as usize]).count_ones() as u64).sum();
            if g > 0 && best.map_or(true, |b| g > b.0) { best = Some((g, sh)); }
        }
        let Some((gain, sh)) = best else { break };
        if !out.is_empty() && gain * 100 < total { break; }
        let ent = &fw.by[&sh];
        let cov: u64 = ent.iter().map(|&(_, m)| m.count_ones() as u64).sum();
        let &(wo, wm) = ent.iter().max_by_key(|&&(o, m)| ((m & !covered[o as usize]).count_ones(), std::cmp::Reverse(o))).unwrap();
        let newb = wm & !covered[wo as usize];
        let j = newb.trailing_zeros() as usize;
        for &(o, m) in ent { covered[o as usize] |= m; }
        let seq = decode(wo as usize * 42 + j);
        let mut fail: std::collections::HashSet<(Key, usize), FxBuild> = Default::default();
        let steps = reach_shape(&mut ctx, &mut fail, start_atk, 0, &seq, sh).expect("witness");
        let atk: i32 = steps.iter().map(|s| s.atk).sum();
        let (srows, sh_h, shold, _, _, _) = unkey(sh);
        let s: String = seq.iter().map(|&c| K[(c - 1) as usize] as char).collect();
        out.push(format!("{{\"rows\":{:?},\"h\":{},\"hold\":{},\"cov\":{},\"gain\":{},\"order\":{},\"j\":{},\"seq\":\"{}\",\"atk\":{},\"steps\":[{}]}}",
            srows, sh_h, if shold == NONE { "null".to_string() } else { format!("\"{}\"", K[(shold - 1) as usize] as char) }, cov, gain, wo, j, s, atk,
            steps.iter().map(step_json).collect::<Vec<_>>().join(",")));
    }
    let b1: Vec<String> = ord.iter().map(|&i| format!("{{\"kind\":\"{}\",\"cells\":{:?}}}", ps[i].0 as char, ps[i].1)).collect();
    format!("{{\"name\":{:?},\"hold\":{},\"b1sd\":{},\"b1\":[{}],\"total\":{},\"shapes\":{},\"setups\":[{}],\"secs\":{:.1}}}", name,
        if hold == NONE { "null".to_string() } else { format!("\"{}\"", K[(hold - 1) as usize] as char) }, sd, b1.join(","), total, nshapes, out.join(","), t0.elapsed().as_secs_f64())
}
