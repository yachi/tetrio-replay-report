//! Perfect Clear rate of one route board over a deterministic SAMPLE of bag-3 + bag-4 orders (CONSTRUCTED, quarantined).
//!
//! Asked for one video (pipeline/openers/mountainous2-video.json): after 通常形1's TST the board holds 26 cells, and
//! the video clears it with eleven more pieces in a 7-row Perfect Clear (a full T-spin Double and a Tetris on the way).
//! One dealt stream takes seconds to minutes to decide exactly, so the 5040 x 2520 streams are SAMPLED (uniform, with
//! replacement, from a splitmix64 SEED); each sampled stream is decided exactly.
//!
//! The DFS is pc-solver-rs `Ctx::rec` (copied, as tst-tsd-rs copies it) with two state bits: a full T-spin Double seen
//! (a T lock clearing exactly two rows that oracle_rs::reach credits as spin code 2 on the board at that moment, the
//! test tst-tsd-rs uses) and a Tetris seen (a lock clearing four rows). Per dealt stream it answers four questions:
//!   pc5    a 5-row Perfect Clear (six pieces, bag 3 only)
//!   pc7    a 7-row Perfect Clear (eleven pieces)
//!   tsd7   a 7-row Perfect Clear whose plan holds a full TSD
//!   route7 a 7-row Perfect Clear whose plan holds a full TSD and a Tetris (the video's kind)
//! Eleven placements use at most twelve dealt pieces, so a stream is bag 3 then the first five pieces of bag 4; every
//! such prefix stands for exactly two whole bag-4 orders, so sampling the 5040 x 2520 prefixes uniformly is exact.
//! There is NO node budget: every search runs to the end, so no sampled stream is undecided.
//! Every plan found is replayed (hold rule, cells, clears, empty at the end, the flags it claims). `bad` must be 0.
//! Input on stdin: one line `rows`, comma-joined residue rows (bit x of row y, bottom first).
//! Env: SAMPLE (streams), SEED, JOBS (threads), NO180=1. Output: one JSON line, counts and every stream's answers;
//! per-stream timing goes to stderr. Run by .github/workflows/route-pc.yml.
mod exact;
mod groups;

use std::collections::HashMap;
use std::io::{BufRead, Write};

use oracle_rs::reach;
use pc_solver_rs::solver::{apply, cols_ok, filled, placements, Gen, Pl, FxBuild, NONE, W};
use pc_solver_rs::srs::PIECES;

const T_SYM: usize = 5;
const T: u8 = b'T';
const I: u8 = b'I';
const TSD: u8 = 1;
const QUAD: u8 = 2;

fn no180() -> bool { static V: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *V.get_or_init(|| std::env::var("NO180").map(|v| v == "1").unwrap_or(false)) }
fn gen() -> Gen { if no180() { Gen::EngineNo180 } else { Gen::Engine } }

#[derive(Default)]
struct ReachCache { m: HashMap<u128, Vec<[u16; 4]>, FxBuild> }
impl ReachCache {
    fn is_full_spin(&mut self, rows: &[u16], cells: &[u8; 4]) -> bool {
        let mut occ = 0u128;
        for (y, &r) in rows.iter().enumerate() { occ |= ((r & 0x3ff) as u128) << (10 * y); }
        if self.m.len() > 200_000 { self.m.clear(); }
        let v = self.m.entry(occ).or_insert_with(|| {
            let mut b = [[false; 10]; 40];
            for i in 0..120 { if occ >> i & 1 == 1 { b[i / 10][i % 10] = true; } }
            let mut v: Vec<[u16; 4]> = reach::search(&b, T_SYM, (3.0, 22.04, 0), no180()).into_iter()
                .filter(|f| f.spin == 2).map(|f| { let mut c = f.cells; c.sort(); c }).collect();
            v.sort(); v.dedup(); v
        });
        let mut c = [cells[0] as u16, cells[1] as u16, cells[2] as u16, cells[3] as u16]; c.sort();
        v.binary_search(&c).is_ok()
    }
}

#[inline]
fn pcode(p: u8) -> u128 { PIECES.iter().position(|&q| q == p).map(|i| i as u128 + 1).unwrap_or(0) }

/// rows (at most 7: 4 + 70 bits) | h << 74 | cur << 78 | hold << 81 | flags << 84 | suffix << 86 (3 bits a piece, at most 14).
fn key(rows: &[u16], h: i32, cur: u8, hold: u8, flags: u8, suf: &[u8]) -> u128 {
    assert!(rows.len() <= 7 && h <= 7 && suf.len() <= 14);
    let mut k: u128 = rows.len() as u128;
    for (i, &m) in rows.iter().enumerate() { k |= (m as u128 & 0x3ff) << (4 + 10 * i); }
    let mut s: u128 = 0;
    for &q in suf { s = s << 3 | pcode(q); }
    k | (h as u128) << 74 | pcode(cur) << 78 | pcode(hold) << 81 | (flags as u128) << 84 | s << 86
}

struct Ctx<'a> { seq: &'a [u8], req: u8, memo: &'a mut HashMap<u128, Option<Box<[Pl]>>, FxBuild>, buf: Vec<Vec<u16>>, rc: &'a mut ReachCache }

impl Ctx<'_> {
    fn at(&self, i: usize) -> u8 { self.seq.get(i).copied().unwrap_or(NONE) }
    fn left(&self, p: u8, cur: u8, hold: u8, ptr: usize) -> bool { cur == p || hold == p || self.seq.get(ptr..).map_or(false, |s| s.contains(&p)) }
    fn rec(&mut self, rows: &[u16], h: i32, cur: u8, hold: u8, ptr: usize, flags: u8, depth: usize) -> Option<Vec<Pl>> {
        if !cols_ok(rows, h) { return None; }
        let need4 = h * W - filled(rows);
        let avail = (self.seq.len() as i32 - ptr as i32) + 1 + if hold != NONE { 1 } else { 0 };
        if avail * 4 < need4 { return None; }
        // a requirement with its only piece gone cannot be met (T for the TSD, I for the Tetris)
        if self.req & TSD != 0 && flags & TSD == 0 && !self.left(T, cur, hold, ptr) { return None; }
        if self.req & QUAD != 0 && flags & QUAD == 0 && !self.left(I, cur, hold, ptr) { return None; }
        let k = key(rows, h, cur, hold, flags, self.seq.get(ptr..).unwrap_or(&[]));
        if let Some(m) = self.memo.get(&k) { return m.as_ref().map(|p| p.to_vec()); }
        let mut opts: [(u8, u8, u8, usize, bool); 2] = [(NONE, NONE, NONE, 0, false); 2];
        let mut no = 0;
        opts[no] = (cur, hold, self.at(ptr), ptr + 1, false); no += 1;
        if hold == NONE {
            if self.at(ptr) != NONE { opts[no] = (self.at(ptr), cur, self.at(ptr + 1), ptr + 2, true); no += 1; }
        } else if hold != cur {
            opts[no] = (hold, cur, self.at(ptr), ptr + 1, true); no += 1;
        }
        if self.buf.len() <= depth { self.buf.push(Vec::with_capacity(16)); }
        for &(pc, nh, nc, np, held) in &opts[..no] {
            if pc == NONE { continue; }
            let list = placements(gen(), rows, pc, h);
            for cells in list.iter() {
                let mut a = std::mem::take(&mut self.buf[depth]);
                let ah = apply(rows, cells, h, &mut a);
                let mut nf = flags;
                if h - ah == 4 { nf |= QUAD; }
                if self.req & TSD != 0 && nf & TSD == 0 && pc == T && h - ah == 2 && self.rc.is_full_spin(rows, cells) { nf |= TSD; }
                let me = Pl { piece: pc, cells: *cells, held };
                if ah == 0 && a.is_empty() {
                    self.buf[depth] = a;
                    if nf & self.req != self.req { continue; }
                    let r = vec![me];
                    self.memo.insert(k, Some(r.clone().into_boxed_slice()));
                    return Some(r);
                }
                if nc == NONE { self.buf[depth] = a; continue; }
                let sub = self.rec(&a, ah, nc, nh, np, nf, depth + 1);
                self.buf[depth] = a;
                if let Some(sub) = sub {
                    let mut r = Vec::with_capacity(sub.len() + 1);
                    r.push(me); r.extend_from_slice(&sub);
                    self.memo.insert(k, Some(r.clone().into_boxed_slice()));
                    return Some(r);
                }
            }
        }
        self.memo.insert(k, None);
        None
    }
}

/// Replay a plan: hold rule, cells inside the frame and empty, clears, empty board at the end, and the flags `req` asks.
fn replay(rows0: &[u16], h: i32, cur0: u8, seq: &[u8], plan: &[Pl], req: u8, rc: &mut ReachCache) -> bool {
    let at = |i: usize| seq.get(i).copied().unwrap_or(NONE);
    let (mut cur, mut hold, mut ptr) = (cur0, NONE, 0usize);
    let (mut rows, mut hh, mut flags) = (rows0.to_vec(), h, 0u8);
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
        if hh - ah == 4 { flags |= QUAD; }
        if p.piece == T && hh - ah == 2 && rc.is_full_spin(&rows, &p.cells) { flags |= TSD; }
        rows = tmp.clone(); hh = ah;
        if i + 1 == plan.len() { return hh == 0 && rows.is_empty() && flags & req == req; }
    }
    false
}

fn perms(set: &[u8]) -> Vec<Vec<u8>> {
    let mut out = vec![];
    fn r(p: &mut Vec<u8>, rest: &mut Vec<u8>, k: usize, out: &mut Vec<Vec<u8>>) {
        if p.len() == k { out.push(p.clone()); return; }
        for i in 0..rest.len() { let c = rest.remove(i); p.push(c); r(p, rest, k, out); p.pop(); rest.insert(i, c); }
    }
    let mut s = set.to_vec(); r(&mut vec![], &mut s, set.len().min(7), &mut out); out
}
fn prefixes5() -> Vec<Vec<u8>> {
    let mut out = vec![];
    fn r(p: &mut Vec<u8>, rest: &mut Vec<u8>, out: &mut Vec<Vec<u8>>) {
        if p.len() == 5 { out.push(p.clone()); return; }
        for i in 0..rest.len() { let c = rest.remove(i); p.push(c); r(p, rest, out); p.pop(); rest.insert(i, c); }
    }
    r(&mut vec![], &mut b"IOTSZJL".to_vec(), &mut out); out
}

fn main() {
    let mut lines = std::io::stdin().lock().lines();
    let line = lines.next().unwrap().unwrap();
    let rows: Vec<u16> = line.trim().split(',').map(|s| s.parse().unwrap()).collect();
    assert!(filled(&rows) % 2 == 0 && rows.len() <= 5);
    match std::env::var("MODE").as_deref() {
        Ok("exact") => return main_exact(&line, &rows),
        Ok("check") => return main_check(&rows, lines.map(|l| l.unwrap()).collect()),
        Ok("gsample") => return main_gsample(&line, &rows),
        Ok("gplan") => {
            // stdin lines: `B3 B4P c0,c1,c2,c3 cleared col` -> one route plan reaching that group, or null
            let mut g = groups::G::new();
            for l in lines.map(|l| l.unwrap()) {
                let f: Vec<&str> = l.split_whitespace().collect();
                if f.len() < 5 { continue; }
                let mut seq: Vec<u8> = f[0].bytes().collect(); seq.extend(f[1].bytes());
                let c: Vec<u8> = f[2].split(',').map(|x| x.parse().unwrap()).collect();
                let pl = groups::plan_for(&mut g, &rows, &seq, [c[0], c[1], c[2], c[3]], f[3].parse().unwrap(), f[4].parse().unwrap());
                match pl {
                    None => println!("{{\"b3\":\"{}\",\"b4p\":\"{}\",\"plan\":null}}", f[0], f[1]),
                    Some(pl) => println!("{{\"b3\":\"{}\",\"b4p\":\"{}\",\"plan\":[{}]}}", f[0], f[1], pl.iter().map(|(p, c, h, n, s)|
                        format!("[\"{}\",[{}],{},{},{}]", *p as char, c.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","), h, n, s)).collect::<Vec<_>>().join(",")),
                }
            }
            return;
        }
        Ok("plan") => return main_plan(&rows, lines.map(|l| l.unwrap()).collect()),
        _ => {}
    }
    let n: usize = std::env::var("SAMPLE").ok().and_then(|s| s.parse().ok()).unwrap_or(100);
    let seed: u64 = std::env::var("SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(1);
    let jobs: usize = std::env::var("JOBS").ok().and_then(|s| s.parse().ok()).unwrap_or(4);
    let b3s = perms(b"IJLOSTZ"); let p4 = prefixes5();
    // deterministic sample: splitmix64 from SEED, stream i = (bag-3 order, bag-4 prefix), uniform with replacement
    let picks: Vec<(usize, usize)> = (0..n as u64).map(|i| {
        let mut z = seed.wrapping_mul(0x9e3779b97f4a7c15).wrapping_add(i.wrapping_mul(0xbf58476d1ce4e5b9));
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9); z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb); z ^= z >> 31;
        ((z % 5040) as usize, ((z >> 32) % 2520) as usize)
    }).collect();
    let next = std::sync::atomic::AtomicUsize::new(0);
    let out = std::sync::Mutex::new(vec![None::<[bool; 5]>; n]);
    let bad = std::sync::atomic::AtomicU64::new(0);
    std::thread::scope(|sc| { for _ in 0..jobs { sc.spawn(|| {
        let mut rc = ReachCache::default();
        loop {
            let i = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if i >= n { break; }
            let (a, b) = picks[i]; let b3 = &b3s[a]; let b4 = &p4[b];
            let mut seq: Vec<u8> = b3[1..].to_vec(); seq.extend_from_slice(b4);
            let t = std::time::Instant::now();
            let mut solve = |h: i32, req: u8| -> bool {
                let mut memo = HashMap::default();
                let mut cx = Ctx { seq: &seq, req, memo: &mut memo, buf: Vec::new(), rc: &mut rc };
                match cx.rec(&rows, h, b3[0], NONE, 0, 0, 0) {
                    Some(plan) => { if !replay(&rows, h, b3[0], &seq, &plan, req, &mut rc) { bad.fetch_add(1, std::sync::atomic::Ordering::Relaxed); } true }
                    None => false,
                }
            };
            let mut d = [false; 5];
            d[0] = solve(5, 0);
            // implied answers short-circuit: route7 => tsd7 => pc7
            d[3] = solve(7, TSD | QUAD);
            d[2] = d[3] || solve(7, TSD);
            d[1] = d[2] || solve(7, 0);
            d[4] = d[0] || d[1];
            eprintln!("{} {} {} {:.2}s {:?}", i, String::from_utf8_lossy(b3), String::from_utf8_lossy(b4), t.elapsed().as_secs_f64(), d);
            out.lock().unwrap()[i] = Some(d);
        }
    }); } });
    let out = out.into_inner().unwrap();
    let mut cnt = [0u64; 5];
    for d in out.iter() { let d = d.unwrap(); for k in 0..5 { if d[k] { cnt[k] += 1; } } }
    let streams: Vec<String> = picks.iter().zip(out.iter()).map(|(&(a, b), d)| { let d = d.unwrap();
        format!("[\"{}\",\"{}\",{}]", String::from_utf8_lossy(&b3s[a]), String::from_utf8_lossy(&p4[b]), d.iter().take(4).map(|&x| if x { "1" } else { "0" }).collect::<Vec<_>>().join(","))
    }).collect();
    let so = std::io::stdout(); let mut so = so.lock();
    writeln!(so, "{{\"rows\":\"{}\",\"no180\":{},\"seed\":{},\"sample\":{},\"pc5\":{},\"pc7\":{},\"tsd7\":{},\"route7\":{},\"either\":{},\"bad_plans\":{},\"streams\":[{}]}}",
        line.trim(), no180(), seed, n, cnt[0], cnt[1], cnt[2], cnt[3], cnt[4], bad.into_inner(), streams.join(",")).unwrap();
}

/// MODE=plan: stdin after the rows line holds `B3 B4P` lines; for each, one JSON line with the first route7 plan the DFS
/// finds (TSD and Tetris, 7-row PC), replayed, each step `[piece, cells, held, lines cleared, full TSD]`, or `null`.
/// A worked example for a page; the counts come from MODE=exact, never from here.
fn main_plan(rows: &[u16], lines: Vec<String>) {
    let mut rc = ReachCache::default();
    for l in lines {
        let f: Vec<&str> = l.split_whitespace().collect();
        if f.len() < 2 { continue; }
        let b3: Vec<u8> = f[0].bytes().collect();
        let mut seq: Vec<u8> = b3[1..].to_vec(); seq.extend(f[1].bytes());
        let mut memo = HashMap::default();
        let plan = { let mut cx = Ctx { seq: &seq, req: TSD | QUAD, memo: &mut memo, buf: Vec::new(), rc: &mut rc }; cx.rec(rows, 7, b3[0], NONE, 0, 0, 0) };
        let Some(plan) = plan else { println!("{{\"b3\":\"{}\",\"b4p\":\"{}\",\"plan\":null}}", f[0], f[1]); continue; };
        assert!(replay(rows, 7, b3[0], &seq, &plan, TSD | QUAD, &mut rc), "plan does not replay");
        let (mut cur, mut hh, mut tmp) = (rows.to_vec(), 7i32, Vec::new());
        let steps: Vec<String> = plan.iter().map(|p| {
            let spin = p.piece == T && rc.is_full_spin(&cur, &p.cells);
            let ah = apply(&cur, &p.cells, hh, &mut tmp);
            let n = hh - ah; cur = tmp.clone(); hh = ah;
            format!("[\"{}\",[{}],{},{},{}]", p.piece as char, p.cells.iter().map(|c| c.to_string()).collect::<Vec<_>>().join(","), p.held, n, spin && n == 2)
        }).collect();
        println!("{{\"b3\":\"{}\",\"b4p\":\"{}\",\"plan\":[{}]}}", f[0], f[1], steps.join(","));
    }
}

/// MODE=check: stdin after the rows line holds `B3 B4P pc5 pc7 tsd7 route7` lines (the DFS's answers, 0/1); the forward
/// walk must give the same four answers for every one. Prints a JSON line with the number of disagreements.
fn main_check(rows: &[u16], lines: Vec<String>) {
    let mut g = exact::Graph::new();
    let mut wm = exact::WMemo::new();
    let wmode = std::env::var("W").map(|v| v == "1").unwrap_or(false);
    let (mut n, mut bad) = (0u64, 0u64);
    for l in lines {
        let f: Vec<&str> = l.split_whitespace().collect();
        if f.len() < 6 { continue; }
        let mut st: Vec<u8> = f[0].bytes().collect(); st.extend(f[1].bytes());
        let a = if wmode { exact::single_w(&mut g, &mut wm, rows, &st) } else { exact::single(&mut g, rows, &st) };
        let got = [a & exact::PC5 != 0, a & exact::PC7 != 0, a & exact::TSD7 != 0, a & exact::ROUTE7 != 0];
        let want: Vec<bool> = f[2..6].iter().map(|x| *x == "1").collect();
        n += 1;
        if got.to_vec() != want { bad += 1; eprintln!("DISAGREE {} {} dfs {:?} walk {:?}", f[0], f[1], want, got); }
    }
    println!("{{\"checked\":{},\"disagree\":{},\"boards\":{}}}", n, bad, g.boards());
}

/// MODE=exact: every stream under the 3-piece bag-3 prefixes FROM..TO (of the 210, in perms order), JOBS threads, each
/// with its own board graph. Prints one JSON line: per-prefix counts and their sum (streams per prefix: 24 x 2520).
fn main_exact(line: &str, rows: &[u16]) {
    let from: usize = std::env::var("FROM").ok().and_then(|s| s.parse().ok()).unwrap_or(0);
    let to: usize = std::env::var("TO").ok().and_then(|s| s.parse().ok()).unwrap_or(210);
    let jobs: usize = std::env::var("JOBS").ok().and_then(|s| s.parse().ok()).unwrap_or(4);
    let mut pre: Vec<Vec<u8>> = vec![];
    for a in b"IJLOSTZ" { for b in b"IJLOSTZ" { for c in b"IJLOSTZ" {
        if a != b && a != c && b != c { pre.push(vec![*a, *b, *c]); } } } }
    assert_eq!(pre.len(), 210);
    let mut pre: Vec<Vec<u8>> = pre[from..to.min(210)].to_vec();
    // SUB=k (0..4): extend each prefix by the k-th piece not in it (IJLOSTZ order). Splits a prefix into four
    // disjoint, exhaustive subtrees whose counts sum to the prefix's (walk_w counts a 4-piece prefix's own
    // categories over leaves(4), and 4 x leaves(4) = leaves(3)).
    if let Some(k) = std::env::var("SUB").ok().and_then(|s| s.parse::<usize>().ok()) {
        assert!(k < 4, "SUB must be 0..4");
        for q in pre.iter_mut() { let r: Vec<u8> = b"IJLOSTZ".iter().copied().filter(|p| !q.contains(p)).collect(); q.push(r[k]); }
    }
    let pre = &pre[..];
    let next = std::sync::atomic::AtomicUsize::new(0);
    let out = std::sync::Mutex::new(vec![None::<([u64; 5], u64, usize, f64)>; pre.len()]);
    std::thread::scope(|sc| { for _ in 0..jobs { sc.spawn(|| {
        let mut g = exact::Graph::new();
        let mut wm = exact::WMemo::new();
        let wmode = std::env::var("W").map(|v| v == "1").unwrap_or(false);
        loop {
            let i = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if i >= pre.len() { break; }
            let gcap: usize = std::env::var("GRAPH_CAP").ok().and_then(|s| s.parse().ok()).unwrap_or(usize::MAX);
            if g.boards() > gcap { g = exact::Graph::new(); wm = exact::WMemo::new(); }
            let t = std::time::Instant::now();
            let (mut c, mut nodes) = ([0u64; 5], 0u64);
            if wmode { exact::walk_w(&mut g, &mut wm, rows, &pre[i], &mut c, &mut nodes); }
            else { exact::walk(&mut g, rows, &pre[i], &mut c, &mut nodes); }
            let secs = t.elapsed().as_secs_f64();
            eprintln!("{} {:?} nodes {} boards {} {:.1}s", String::from_utf8_lossy(&pre[i]), c, nodes, g.boards(), secs);
            out.lock().unwrap()[i] = Some((c, nodes, g.boards(), secs));
        }
    }); } });
    let out = out.into_inner().unwrap();
    let mut tot = [0u64; 5];
    let per: Vec<String> = pre.iter().zip(out.iter()).map(|(p, o)| { let (c, _, _, s) = o.unwrap();
        for k in 0..5 { tot[k] += c[k]; }
        format!("[\"{}\",{},{},{},{},{},{:.1}]", String::from_utf8_lossy(p), c[0], c[1], c[2], c[3], c[4], s) }).collect();
    println!("{{\"rows\":\"{}\",\"no180\":{},\"from\":{},\"to\":{},\"streams\":{},\"pc5\":{},\"pc7\":{},\"tsd7\":{},\"route7\":{},\"either\":{},\"prefixes\":[{}]}}",
        line.trim(), no180(), from, to.min(210), pre.len() as u64 * if pre.first().map_or(3, |q| q.len()) == 4 { 6 } else { 24 } * 2520, tot[0], tot[1], tot[2], tot[3], tot[4], per.join(","));
}

/// MODE=gsample: SAMPLE streams from SEED (the same splitmix64 draw as the default mode, so stream i is the default
/// mode's stream i), JOBS threads, each stream decided by groups::single. One JSON line: per stream its groups, each
/// [T cells of the first full TSD (frame it was placed in), rows cleared before it, column of the first Tetris].
fn main_gsample(line: &str, rows: &[u16]) {
    let n: usize = std::env::var("SAMPLE").ok().and_then(|s| s.parse().ok()).unwrap_or(100);
    let seed: u64 = std::env::var("SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(1);
    let jobs: usize = std::env::var("JOBS").ok().and_then(|s| s.parse().ok()).unwrap_or(4);
    let b3s = perms(b"IJLOSTZ"); let p4 = prefixes5();
    let picks: Vec<(usize, usize)> = (0..n as u64).map(|i| {
        let mut z = seed.wrapping_mul(0x9e3779b97f4a7c15).wrapping_add(i.wrapping_mul(0xbf58476d1ce4e5b9));
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9); z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb); z ^= z >> 31;
        ((z % 5040) as usize, ((z >> 32) % 2520) as usize)
    }).collect();
    let next = std::sync::atomic::AtomicUsize::new(0);
    let out = std::sync::Mutex::new(vec![None::<Vec<(u32, u8)>>; n]);
    let t = std::time::Instant::now();
    std::thread::scope(|sc| { for _ in 0..jobs { sc.spawn(|| {
        let mut g = groups::G::new();
        loop {
            let i = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if i >= n { break; }
            let (a, b) = picks[i];
            let mut seq = b3s[a].clone(); seq.extend_from_slice(&p4[b]);
            let gs = groups::single(&mut g, rows, &seq);
            eprintln!("{} {} {} groups {:.1}s", i, String::from_utf8_lossy(&seq), gs.len(), t.elapsed().as_secs_f64());
            out.lock().unwrap()[i] = Some(gs);
        }
    }); } });
    let out = out.into_inner().unwrap();
    let lines: Vec<String> = picks.iter().zip(out.iter()).map(|(&(a, b), gs)| {
        let gs = gs.as_ref().unwrap();
        format!("[\"{}\",\"{}\",[{}]]", String::from_utf8_lossy(&b3s[a]), String::from_utf8_lossy(&p4[b]),
            gs.iter().map(|&(tl, q)| { let x = tl - 1; format!("[[{},{},{},{}],{},{}]", x & 127, x >> 7 & 127, x >> 14 & 127, x >> 21 & 127, x >> 28, q - 1) }).collect::<Vec<_>>().join(","))
    }).collect();
    println!("{{\"rows\":\"{}\",\"no180\":{},\"seed\":{},\"sample\":{},\"streams\":[{}]}}", line.trim(), no180(), seed, n, lines.join(","));
}
