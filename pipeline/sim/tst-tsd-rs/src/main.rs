//! PC-after-a-T-spin-Double counter for the TST opener ranking (pilot; CONSTRUCTED, quarantined like the rest).
//!
//! pc-solver-rs's DFS (`Ctx::rec`, copied) with one more state bit `tsd`: the plan must contain a T placement that
//! clears exactly two rows and that the engine's own movegen (oracle_rs::reach, the search tst2bag-tp uses for the
//! TST) credits as a FULL T-spin (spin code 2) on the board at that moment. A Perfect Clear without such a lock does
//! not count. A TSD that is itself the PC-completing lock counts (the rule is "contains", not "is followed by").
//!
//! Input lines on stdin: `rows|left`, rows = comma-joined residue rows (bit x of row y, bottom first), left = the leftover
//! class (empty string for none). Per line, over all 5040 bag-3 orders (start state = tst2bag-tp's `pc_rate`):
//!   p5   plain PC count, the number the artefact's classes carry (skip: NOBASE=1): the same DFS started with the
//!        `tsd` bit already set, so it is pc-solver's search (frames up to 5, 2M nodes per frame)
//!   pt3  TSD+PC count, frames up to 5, 2M nodes per frame
//! The 5040 orders run as 7 tasks per line (one per last piece). Inside a task one memo is shared by every order:
//! its key holds the remaining dealt suffix instead of the position in the order, so orders with the same suffix share
//! subproblems, and a `None` that came from running out of pieces is remembered as Short. `MODE=old` reproduces the
//! previous computation (pc-solver `check` for p5, a fresh memo per order); both modes gave identical output on the
//! sampled lines (2026-12-07, scratch check), and the new one used about 2.7x less CPU on the heaviest line.
//!   (a bag-4 count, pt4, is deliberately not computed: the pilot's sampled version is dropped)
//! Every plan found is replayed (hold rule, placements, clears, empty at the end, a TSD lock via a fresh reach query);
//! `bad_plans` must be 0. Env: JOBS (threads, 4). Output has no timings (they go to stderr), so a run is deterministic up to line order.
use std::collections::HashMap;
use std::io::{BufRead, Write};
use std::sync::{atomic::{AtomicUsize, Ordering}, Arc};

use oracle_rs::reach;
use pc_solver_rs::solver::{apply, check, filled, frames, placements, Budget, Gen, Memo, Pl, Verdict, FxBuild, MAX_ROWS, NONE, W};
use pc_solver_rs::srs::PIECES;

const T_SYM: usize = 5; // "ijlostz"
const T: u8 = b'T';

/// (occupancy of the board rows, full-T-spin cell sets of a T on it), cached.
#[derive(Default)]
struct ReachCache { m: HashMap<u128, Vec<[u16; 4]>, FxBuild> }
impl ReachCache {
    /// Cells (sorted, y*10+x) of every T placement the engine reaches on `rows` with spin code 2.
    fn full_spins(&mut self, rows: &[u16]) -> &Vec<[u16; 4]> {
        assert!(rows.len() <= 12);
        let mut occ = 0u128;
        for (y, &r) in rows.iter().enumerate() { occ |= ((r & 0x3ff) as u128) << (10 * y); }
        if self.m.len() > 200_000 { self.m.clear(); }
        self.m.entry(occ).or_insert_with(|| {
            let mut b = [[false; 10]; 40];
            for i in 0..120 { if occ >> i & 1 == 1 { b[i / 10][i % 10] = true; } }
            let mut v: Vec<[u16; 4]> = reach::search(&b, T_SYM, (3.0, 22.04, 0), no180()).into_iter()
                .filter(|f| f.spin == 2).map(|f| { let mut c = f.cells; c.sort(); c }).collect();
            v.sort(); v.dedup(); v
        })
    }
    fn is_full_spin(&mut self, rows: &[u16], cells: &[u8; 4]) -> bool {
        let mut c = [cells[0] as u16, cells[1] as u16, cells[2] as u16, cells[3] as u16]; c.sort();
        self.full_spins(rows).binary_search(&c).is_ok()
    }
}

fn rows_key(rows: &[u16]) -> u128 {
    assert!(rows.len() <= MAX_ROWS, "board too tall for the key");
    let mut k: u128 = rows.len() as u128;
    for (i, &m) in rows.iter().enumerate() { k |= (m as u128 & 0x3ff) << (4 + 10 * i); }
    k
}
#[inline]
fn pcode(p: u8) -> u128 { PIECES.iter().position(|&q| q == p).map(|i| i as u128 + 1).unwrap_or(0) }

/// Memo shared across every order of one task: the key carries the remaining dealt suffix (not `ptr`), so two orders
/// with the same suffix share a subproblem. `shorts` remembers keys whose `None` came from running out of pieces.
#[derive(Default)]
struct SMemo { m: Memo, shorts: std::collections::HashSet<u128, FxBuild> }
impl SMemo {
    /// Drop the memo between orders once it passes MEMO_CAP entries (default 14M per thread, just under a 2^24-bucket table, about 0.6 GB): a shared memo over 720
    /// orders grows without bound (it OOM-killed 16 GB runners). A memo hit costs no node, so a cleared memo can only spend
    /// more of the node budget: a count is the uncapped one while no order comes back undecided (p5u = pt3u = 0, which
    /// emit-tst-openers-tp.py --tsd refuses otherwise).
    fn cap(&mut self) {
        static CAP: std::sync::OnceLock<usize> = std::sync::OnceLock::new();
        let cap = *CAP.get_or_init(|| std::env::var("MEMO_CAP").ok().and_then(|s| s.parse().ok()).unwrap_or(14_000_000));
        if self.m.m.len() > cap { if std::env::var("MEMO_LOG").is_ok() { eprintln!("memo clear at {}", self.m.m.len()); } *self = SMemo::default(); }
    }
}
struct Ctx<'a> { seq: &'a [u8], memo: &'a mut SMemo, nodes: i64, short: bool, buf: Vec<Vec<u16>>, rc: &'a mut ReachCache }

impl Ctx<'_> {
    #[inline]
    fn at(&self, i: i64) -> u8 { if i >= 0 && (i as usize) < self.seq.len() { self.seq[i as usize] } else { NONE } }
    fn t_left(&self, cur: u8, hold: u8, ptr: i64) -> bool {
        cur == T || hold == T || self.seq.get(ptr.max(0) as usize..).map_or(false, |s| s.contains(&T))
    }

    /// pc-solver-rs `Ctx::rec` with `tsd`; the memo key carries it in bit 126.
    fn rec(&mut self, rows: &[u16], h: i32, cur: u8, hold: u8, ptr: i64, tsd: bool, depth: usize) -> Result<Option<Vec<Pl>>, Budget> {
        if h == 0 && rows.is_empty() { return Ok(if tsd { Some(Vec::new()) } else { None }); }
        if !pc_solver_rs::solver::cols_ok(rows, h) { return Ok(None); }
        let need4 = (h * W - filled(rows)) as i64;
        let avail = self.seq.len() as i64 - ptr + 1 + if hold != NONE { 1 } else { 0 };
        if avail * 4 < need4 { self.short = true; return Ok(None); }
        // no T left to spin with: a plain failure (sound: the T is the only piece that can fire the spin)
        if !tsd && !self.t_left(cur, hold, ptr) { return Ok(None); }
        assert!(rows.len() <= MAX_ROWS && h <= 15);
        let mut suf: u128 = 0;
        for &q in self.seq.get(ptr.max(0) as usize..).unwrap_or(&[]) { suf = suf << 3 | pcode(q); }
        assert!(suf < 1 << 32, "suffix too long for the key");
        let key = rows_key(rows) | (h as u128) << 84 | pcode(cur) << 88 | pcode(hold) << 91 | suf << 94
            | (tsd as u128) << 126;
        if let Some(m) = self.memo.m.m.get(&key) {
            if m.is_none() && self.memo.shorts.contains(&key) { self.short = true; }
            return Ok(m.as_ref().map(|p| p.to_vec()));
        }
        let prev_short = self.short; self.short = false;
        let r = self.rec_body(rows, h, cur, hold, ptr, tsd, depth, key);
        let sub_short = self.short; self.short = prev_short || sub_short;
        if let Ok(None) = r { if sub_short { self.memo.shorts.insert(key); } }
        r
    }
    fn rec_body(&mut self, rows: &[u16], h: i32, cur: u8, hold: u8, ptr: i64, tsd: bool, depth: usize, key: u128) -> Result<Option<Vec<Pl>>, Budget> {
        self.nodes -= 1;
        if self.nodes < 0 { return Err(Budget); }
        let mut opts: [(u8, u8, u8, i64, bool); 2] = [(NONE, NONE, NONE, 0, false); 2];
        let mut no = 0;
        opts[no] = (cur, hold, self.at(ptr), ptr + 1, false); no += 1;
        if hold == NONE {
            if self.at(ptr) != NONE { opts[no] = (self.at(ptr), cur, self.at(ptr + 1), ptr + 2, true); no += 1; }
        } else if hold != cur {
            opts[no] = (hold, cur, self.at(ptr), ptr + 1, true); no += 1;
        }
        if self.buf.len() <= depth { self.buf.push(Vec::with_capacity(16)); }
        for &(pc, nh, nc, np, held) in &opts[..no] {
            if pc == NONE { self.short = true; continue; }
            let list = placements(if no180() { Gen::EngineNo180 } else { Gen::Engine }, rows, pc, h);
            for cells in list.iter() {
                let mut a = std::mem::take(&mut self.buf[depth]);
                let ah = apply(rows, cells, h, &mut a);
                let mut ntsd = tsd;
                if !tsd && pc == T && h - ah == 2 && self.rc.is_full_spin(rows, cells) { ntsd = true; }
                let me = Pl { piece: pc, cells: *cells, held };
                if ah == 0 && a.is_empty() {
                    self.buf[depth] = a;
                    if !ntsd { continue; }
                    let r = vec![me];
                    self.memo.m.m.insert(key, Some(r.clone().into_boxed_slice()));
                    return Ok(Some(r));
                }
                if nc == NONE { self.short = true; self.buf[depth] = a; continue; }
                let sub = self.rec(&a, ah, nc, nh, np, ntsd, depth + 1);
                self.buf[depth] = a;
                if let Some(sub) = sub? {
                    let mut r = Vec::with_capacity(sub.len() + 1);
                    r.push(me); r.extend_from_slice(&sub);
                    self.memo.m.m.insert(key, Some(r.clone().into_boxed_slice()));
                    return Ok(Some(r));
                }
            }
        }
        self.memo.m.m.insert(key, None);
        Ok(None)
    }
}

fn solve(rows: &[u16], h: i32, cur: u8, hold: u8, seq: &[u8], memo: &mut SMemo, nodes: i64, rc: &mut ReachCache, tsd0: bool) -> Result<Verdict, Budget> {
    let mut cx = Ctx { seq, memo, nodes, short: false, buf: Vec::new(), rc };
    let r = cx.rec(rows, h, cur, hold, 0, tsd0, 0)?;
    Ok(match r { Some(plan) => Verdict::Ok { h, plan }, None => if cx.short { Verdict::Short } else { Verdict::False } })
}
/// pc-miss.ts `check` with the TSD requirement.
fn check_tsd(rows: &[u16], cur: u8, hold: u8, seq: &[u8], memo: &mut SMemo, max_h: i32, nodes: i64, rc: &mut ReachCache, tsd0: bool) -> Verdict {
    let mut unknown = false;
    for h in frames(rows, max_h) {
        match solve(rows, h, cur, hold, seq, memo, nodes, rc, tsd0) {
            Err(Budget) => unknown = true,
            Ok(Verdict::Ok { h, plan }) => return Verdict::Ok { h, plan },
            Ok(Verdict::Short) => unknown = true,
            Ok(Verdict::False) => {}
        }
    }
    if unknown { Verdict::Short } else { Verdict::False }
}

/// Replay a plan from the start state: hold rule, placement legality (disjoint cells), clears, empty board at the end,
/// and a T lock that clears exactly 2 rows with a full engine spin on the board at that moment.
fn replay(rows0: &[u16], h: i32, cur0: u8, hold0: u8, seq: &[u8], plan: &[Pl], rc: &mut ReachCache) -> bool {
    let at = |i: usize| seq.get(i).copied().unwrap_or(NONE);
    let (mut cur, mut hold, mut ptr) = (cur0, hold0, 0usize);
    let (mut rows, mut hh) = (rows0.to_vec(), h);
    let mut tsd = false;
    let mut tmp = Vec::new();
    for (i, p) in plan.iter().enumerate() {
        if p.held {
            if hold == NONE { if p.piece != at(ptr) { return false; } hold = cur; cur = at(ptr + 1); ptr += 2; }
            else { if p.piece != hold { return false; } hold = cur; cur = at(ptr); ptr += 1; }
        } else { if p.piece != cur { return false; } cur = at(ptr); ptr += 1; }
        let mut padded = rows.clone();
        while (padded.len() as i32) < hh { padded.push(0); }
        for &c in &p.cells { if c as i32 / W >= hh || padded[(c as i32 / W) as usize] >> (c as i32 % W) & 1 != 0 { return false; } }
        let mut cs = p.cells; cs.sort(); if cs[0] == cs[1] || cs[1] == cs[2] || cs[2] == cs[3] { return false; }
        let ah = apply(&rows, &p.cells, hh, &mut tmp);
        if p.piece == T && hh - ah == 2 && rc.is_full_spin(&rows, &p.cells) { tsd = true; }
        rows = tmp.clone(); hh = ah;
        if i + 1 == plan.len() { return hh == 0 && rows.is_empty() && tsd; }
    }
    false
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

/// One task: the orders of `ps` (one last-piece group) of line `l`. Returns (p5, p5u, pt3, pt3u, bad).
/// MODE=old reproduces the shipped computation (pc-solver check for p5, a fresh memo per order).
fn task(l: &str, ps: &[Vec<u8>], base: bool, rc: &mut ReachCache) -> [u32; 5] {
    let mut it = l.split('|');
    let rows: Vec<u16> = it.next().unwrap().split(',').filter(|s| !s.is_empty()).map(|s| s.parse().unwrap()).collect();
    let left: Vec<u8> = it.next().unwrap_or("").bytes().collect();
    assert_eq!(filled(&rows), 26 - 4 * left.len() as i32, "residue parity for {l}");
    let old = std::env::var("MODE").map(|v| v == "old").unwrap_or(false);
    let mut o = [0u32; 5];
    if base {
        let mut sm = SMemo::default();
        for b in ps {
            let (c, h, s) = start(&left, b);
            let v = if old { check(&rows, c, h, &s, 0, &mut Memo::default(), 5, 2_000_000, if no180() { Gen::EngineNo180 } else { Gen::Engine }) }
                    else { check_tsd(&rows, c, h, &s, &mut sm, 5, 2_000_000, rc, true) };
            match v { Verdict::Ok { .. } => o[0] += 1, Verdict::Short => o[1] += 1, Verdict::False => {} }
            sm.cap();
        }
    }
    let mut sm = SMemo::default();
    for b in ps {
        let (c, h, s) = start(&left, b);
        if old { sm = SMemo::default(); }
        match check_tsd(&rows, c, h, &s, &mut sm, 5, 2_000_000, rc, false) {
            Verdict::Ok { h: hh, plan } => { o[2] += 1; if !replay(&rows, hh, c, h, &s, &plan, rc) { o[4] += 1; } }
            Verdict::Short => o[3] += 1,
            Verdict::False => {}
        }
        sm.cap();
    }
    o
}

fn main() {
    let nt: usize = std::env::var("JOBS").ok().and_then(|s| s.parse().ok()).unwrap_or(4);
    let base = std::env::var("NOBASE").is_err();
    let lines: Arc<Vec<String>> = Arc::new(std::io::stdin().lock().lines().map(|l| l.unwrap()).filter(|l| !l.is_empty()).collect());
    // 7 tasks per line, one per LAST piece of the bag-3 order: two orders sharing a suffix share their last piece,
    // so no memo sharing is lost by the split.
    let all = perms();
    let groups: Arc<Vec<Vec<Vec<u8>>>> = Arc::new(b"IOTSZJL".iter().map(|&p| all.iter().filter(|o| o[6] == p).cloned().collect()).collect());
    let next = Arc::new(AtomicUsize::new(0));
    let ntask = lines.len() * 7;
    let (tx, rx) = std::sync::mpsc::channel();
    for _ in 0..nt {
        let (groups, lines, next, tx) = (groups.clone(), lines.clone(), next.clone(), tx.clone());
        std::thread::spawn(move || {
            let mut rc = ReachCache::default();
            loop {
                let i = next.fetch_add(1, Ordering::SeqCst); if i >= ntask { break; }
                let t0 = std::time::Instant::now();
                let o = task(&lines[i / 7], &groups[i % 7], base, &mut rc);
                tx.send((i / 7, o, t0.elapsed().as_secs_f64())).unwrap();
            }
        });
    }
    drop(tx);
    let mut acc: Vec<([u32; 5], usize, f64)> = vec![([0; 5], 0, 0.0); lines.len()];
    let so = std::io::stdout(); let mut so = so.lock();
    for (li, o, secs) in rx {
        let a = &mut acc[li];
        for k in 0..5 { a.0[k] += o[k]; } a.1 += 1; a.2 += secs;
        if a.1 == 7 {
            let l = &lines[li]; let o = a.0;
            eprintln!("{l}: {:.2}s", a.2);
            writeln!(so, "{{\"line\":{:?},\"p5\":{},\"p5u\":{},\"pt3\":{},\"pt3u\":{},\"bad_plans\":{}}}", l, o[0], o[1], o[2], o[3], o[4]).unwrap();
            so.flush().unwrap();
        }
    }
}

/// `NO180=1`: no 180 rotation anywhere (bag-1/bag-2 builds and the PC check).
fn no180() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("NO180").map(|v| v == "1").unwrap_or(false)) }
