//! EXACT Perfect Clear count for one short route board over EVERY dealt stream (CONSTRUCTED, quarantined).
//!
//! Asked for the stick spin video (pipeline/openers/stickspin-video.json, yachi 2026-12-23: 「機會率，同埋類似嘅所有
//! 可能性，同所有 animation replay」): after the パフェ派生 bag-1 TSS the board (bag1.pc.after) holds 18 cells, and the
//! video clears it with eight more pieces in a 5-row frame (6 lines with the TSS): a second full TSS and a Tetris.
//! Eight placements use at most nine dealt pieces with hold, so a stream is bag 2 (5040 orders) then the first two
//! pieces of bag 3 (42 ordered pairs): 211680 streams, each decided exactly, none sampled. The hold starts empty (the
//! page's bag 1 asserts no hold).
//!
//! Per stream one memoised DFS (the shape of route-pc-rs `groups::single`, with a TSS where it has a TSD) lists every
//! (TSS label, Tetris column) some play ending in an empty board reaches, where the TSS label is the first full T-spin
//! Single's T cells in the frame it was placed in plus the rows cleared before it (0 = none) and the Tetris column is
//! the first four-row clear's column + 1 (0 = none). From that list:
//!   pc     any Perfect Clear of the frame
//!   tss    a Perfect Clear whose play holds a full TSS
//!   route  a Perfect Clear holding a full TSS and a Tetris (the video's kind)
//!   groups every (TSS label, Tetris column) pair: how many streams reach it, and one worked plan, replayed here
//!   tss_groups every TSS label (any PC holding that first full TSS, Tetris or not): its streams and one worked plan
//! "Full TSS": a T lock clearing exactly one row whose cells oracle_rs::reach reaches with spin code 2 on the board at
//! that moment (route-pc-rs's test for its TSD, with one row in place of two).
//! Input on stdin: one line `rows` (bit x of row y, bottom first). Env: H (frame rows, default 5), NO180=1.
//! Output: one JSON line.
use std::collections::HashMap;
use std::io::{BufRead, Write};
use std::rc::Rc;

use oracle_rs::reach;
use pc_solver_rs::solver::{apply, cols_ok, filled, placements, FxBuild, Gen, W};
use pc_solver_rs::srs::PIECES;

const T: u8 = b'T';
const T_SYM: usize = 5;

fn no180() -> bool { std::env::var("NO180").map(|v| v == "1").unwrap_or(false) }
fn gen() -> Gen { if no180() { Gen::EngineNo180 } else { Gen::Engine } }
fn pidx(p: u8) -> usize { PIECES.iter().position(|&q| q == p).unwrap() }

/// route-pc-rs `ReachCache`: the T cells a full-spin arrival (spin code 2) can lock at, per board.
#[derive(Default)]
struct ReachCache { m: HashMap<u128, Vec<[u16; 4]>, FxBuild>, no180: bool }
impl ReachCache {
    fn is_full_spin(&mut self, rows: &[u16], cells: &[u8; 4]) -> bool {
        let mut occ = 0u128;
        for (y, &r) in rows.iter().enumerate() { occ |= ((r & 0x3ff) as u128) << (10 * y); }
        let no180 = self.no180;
        let v = self.m.entry(occ).or_insert_with(|| {
            let mut b = [[false; 10]; 40];
            for i in 0..120 { if occ >> i & 1 == 1 { b[i / 10][i % 10] = true; } }
            let mut v: Vec<[u16; 4]> = reach::search(&b, T_SYM, (3.0, 22.04, 0), no180).into_iter()
                .filter(|f| f.spin == 2).map(|f| { let mut c = f.cells; c.sort(); c }).collect();
            v.sort(); v.dedup(); v
        });
        let mut c = [cells[0] as u16, cells[1] as u16, cells[2] as u16, cells[3] as u16]; c.sort();
        v.binary_search(&c).is_ok()
    }
}

fn bk(rows: &[u16], h: i32) -> u128 {
    let mut k = h as u128 | (rows.len() as u128) << 4;
    for (i, &m) in rows.iter().enumerate() { k |= (m as u128 & 0x3ff) << (8 + 10 * i); }
    k
}
fn tss_label(cells: &[u8; 4]) -> u32 { let mut c = *cells; c.sort(); 1 + (c[0] as u32 | (c[1] as u32) << 7 | (c[2] as u32) << 14 | (c[3] as u32) << 21) }
fn shift(t: u32, by: u32) -> u32 { if t == 0 { 0 } else { t + (by << 28) } }

/// Memo key: board, hold, and the remaining dealt pieces (3 bits each), so one memo serves every stream.
type K = (u128, u8, u32);
struct S { rc: ReachCache, memo: HashMap<K, Rc<Vec<(u32, u8)>>, FxBuild> }

fn suf(seq: &[u8]) -> u32 { seq.iter().fold(seq.len() as u32, |s, &p| s << 3 | pidx(p) as u32) }

/// Every (TSS label, Tetris column) a play from here to an empty board reaches; hold 0 = empty, else 1 + piece index.
fn rec(s: &mut S, seq: &[u8], rows: &[u16], h: i32, hold: u8) -> Rc<Vec<(u32, u8)>> {
    let key = (bk(rows, h), hold, suf(seq));
    if let Some(v) = s.memo.get(&key) { return v.clone(); }
    let mut out: Vec<(u32, u8)> = vec![];
    let avail = seq.len() as i32 + if hold != 0 { 1 } else { 0 };
    if !seq.is_empty() && cols_ok(rows, h) && avail * 4 >= h * W - filled(rows) {
        let p = seq[0]; let pc = pidx(p) as u8 + 1;
        let mut opts: Vec<(u8, u8, usize)> = vec![(p, hold, 1)];
        if hold == 0 { if seq.len() > 1 { opts.push((seq[1], pc, 2)); } }
        else if hold != pc { opts.push((PIECES[hold as usize - 1], pc, 1)); }
        let mut a = Vec::new();
        for (pp, nh, ni) in opts {
            for cells in placements(gen(), rows, pp, h).iter() {
                let ah = apply(rows, cells, h, &mut a);
                let lines = (h - ah) as u32;
                let t = if pp == T && lines == 1 && s.rc.is_full_spin(rows, cells) { tss_label(cells) } else { 0 };
                let q = if lines == 4 { 1 + cells[0] % W as u8 } else { 0 };
                if ah == 0 && a.is_empty() { out.push((t, q)); continue; }
                let na = a.clone();
                let sub = rec(s, &seq[ni..], &na, ah, nh);
                for &(t2, q2) in sub.iter() { out.push((if t != 0 { t } else { shift(t2, lines) }, if q != 0 { q } else { q2 })); }
            }
        }
        out.sort_unstable(); out.dedup();
    }
    let r = Rc::new(out);
    s.memo.insert(key, r.clone());
    r
}

/// One play reaching `want` (TSS label, Tetris column) from here, as steps (piece, cells, held). Depth first over the
/// same moves as rec, pruned by rec's own answer (a branch whose reachable set lacks the remaining want is skipped).
fn plan(s: &mut S, seq: &[u8], rows: &[u16], h: i32, hold: u8, want: (u32, u8)) -> Option<Vec<(u8, [u8; 4], bool)>> {
    if !rec(s, seq, rows, h, hold).contains(&want) { return None; }
    let p = seq[0]; let pc = pidx(p) as u8 + 1;
    let mut opts: Vec<(u8, u8, usize, bool)> = vec![(p, hold, 1, false)];
    if hold == 0 { if seq.len() > 1 { opts.push((seq[1], pc, 2, true)); } }
    else if hold != pc { opts.push((PIECES[hold as usize - 1], pc, 1, true)); }
    let mut a = Vec::new();
    for (pp, nh, ni, held) in opts {
        for cells in placements(gen(), rows, pp, h).iter() {
            let ah = apply(rows, cells, h, &mut a);
            let lines = (h - ah) as u32;
            let t = if pp == T && lines == 1 && s.rc.is_full_spin(rows, cells) { tss_label(cells) } else { 0 };
            let q = if lines == 4 { 1 + cells[0] % W as u8 } else { 0 };
            // what the rest must still supply
            if t != 0 && t != want.0 { continue; }
            if q != 0 && q != want.1 { continue; }
            let rest_t = if t != 0 { 0 } else if want.0 == 0 { 0 } else if (want.0 >> 28) >= lines { want.0 - (lines << 28) } else { continue };
            let rest_q = if q != 0 { 0 } else { want.1 };
            if ah == 0 && a.is_empty() {
                if rest_t == 0 && rest_q == 0 { return Some(vec![(pp, *cells, held)]); }
                continue;
            }
            let na = a.clone();
            // the remaining play must reach exactly (rest_t, rest_q) in the sense rec reports (first TSS / first Tetris)
            let sub_want = (rest_t, rest_q);
            if t != 0 || q != 0 {
                // a found TSS or Tetris fixes that half; the other half must still be met (or be absent if want says 0)
                if let Some(mut r) = plan_any(s, &seq[ni..], &na, ah, nh, sub_want, t != 0, q != 0) { r.insert(0, (pp, *cells, held)); return Some(r); }
            } else if let Some(mut r) = plan(s, &seq[ni..], &na, ah, nh, sub_want) { r.insert(0, (pp, *cells, held)); return Some(r); }
        }
    }
    None
}

/// plan with halves already met: a met half accepts any later value (only the FIRST TSS / Tetris labels a play).
fn plan_any(s: &mut S, seq: &[u8], rows: &[u16], h: i32, hold: u8, want: (u32, u8), t_met: bool, q_met: bool) -> Option<Vec<(u8, [u8; 4], bool)>> {
    let reach = rec(s, seq, rows, h, hold);
    let ok = |&(t, q): &(u32, u8)| (t_met || t == want.0) && (q_met || q == want.1);
    let targets: Vec<(u32, u8)> = reach.iter().copied().filter(ok).collect();
    for tg in targets { if let Some(r) = plan(s, seq, rows, h, hold, tg) { return Some(r); } }
    None
}

fn perms(set: &[u8], k: usize) -> Vec<Vec<u8>> {
    let mut out = vec![];
    fn r(p: &mut Vec<u8>, rest: &mut Vec<u8>, k: usize, out: &mut Vec<Vec<u8>>) {
        if p.len() == k { out.push(p.clone()); return; }
        for i in 0..rest.len() { let c = rest.remove(i); p.push(c); r(p, rest, k, out); p.pop(); rest.insert(i, c); }
    }
    r(&mut vec![], &mut set.to_vec(), k, &mut out); out
}

/// Replay a plan by the hold rule and the frame: every cell empty and inside, the board empty at the end, and the
/// labels it claims. Returns the steps with (lines cleared, full TSS) added.
fn replay(rc: &mut ReachCache, rows0: &[u16], h0: i32, seq: &[u8], pl: &[(u8, [u8; 4], bool)], want: (u32, Option<u8>)) -> Option<Vec<(u8, [u8; 4], bool, i32, bool)>> {
    let (mut i, mut hold, mut rows, mut h) = (0usize, 0u8, rows0.to_vec(), h0);
    let (mut t, mut q) = (0u32, 0u8);
    let mut cleared = 0u32;
    let mut out = vec![];
    let mut tmp = Vec::new();
    for &(p, cells, held) in pl {
        let cur = *seq.get(i)?;
        if held {
            if hold == 0 { if seq.get(i + 1) != Some(&p) { return None; } hold = pidx(cur) as u8 + 1; i += 2; }
            else { if PIECES[hold as usize - 1] != p { return None; } hold = pidx(cur) as u8 + 1; i += 1; }
        } else { if cur != p { return None; } i += 1; }
        let mut pad = rows.clone(); while (pad.len() as i32) < h { pad.push(0); }
        let mut cs = cells; cs.sort();
        if cs[0] == cs[1] || cs[1] == cs[2] || cs[2] == cs[3] { return None; }
        for &c in &cells { if c as i32 / W >= h || pad[(c as i32 / W) as usize] >> (c as i32 % W) & 1 != 0 { return None; } }
        let spin = p == T && rc.is_full_spin(&rows, &cells);
        let ah = apply(&rows, &cells, h, &mut tmp);
        let n = h - ah;
        if spin && n == 1 && t == 0 { t = shift(tss_label(&cells), cleared); }
        if n == 4 && q == 0 { q = 1 + cells[0] % W as u8; }
        cleared += n as u32;
        out.push((p, cells, held, n, spin && n == 1));
        rows = tmp.clone(); h = ah;
    }
    if h == 0 && rows.is_empty() && t == want.0 && want.1.map_or(true, |w| w == q) { Some(out) } else { None }
}

fn main() {
    let line = std::io::stdin().lock().lines().next().unwrap().unwrap();
    let rows: Vec<u16> = line.trim().split(',').map(|s| s.parse().unwrap()).collect();
    let h: i32 = std::env::var("H").ok().and_then(|s| s.parse().ok()).unwrap_or(5);
    assert!(rows.len() as i32 <= h && (h * W - filled(&rows)) % 4 == 0);
    let mut b2 = perms(b"IJLOSTZ", 7);
    // LIMIT (a timing probe only): the first LIMIT bag-2 orders; the committed run takes all 5040
    if let Some(l) = std::env::var("LIMIT").ok().and_then(|s| s.parse::<usize>().ok()) { b2.truncate(l); }
    let b3 = perms(b"IJLOSTZ", 2);
    let jobs: usize = std::env::var("JOBS").ok().and_then(|s| s.parse().ok()).unwrap_or(4);
    let t0 = std::time::Instant::now();
    // per bag-2 order (in perms order): counts, TSS labels with their stream counts, groups with counts + first stream
    type One = ([u64; 4], Vec<(u32, u64, usize)>, Vec<((u32, u8), u64, usize)>);
    let next = std::sync::atomic::AtomicUsize::new(0);
    let res = std::sync::Mutex::new(vec![None::<One>; b2.len()]);
    std::thread::scope(|sc| { for _ in 0..jobs { sc.spawn(|| {
        let mut s = S { rc: ReachCache { no180: no180(), ..Default::default() }, memo: HashMap::default() };
        loop {
            let ai = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if ai >= b2.len() { break; }
            let mut c = [0u64; 4];
            let mut tg: HashMap<u32, (u64, usize), FxBuild> = HashMap::default();
            let mut gg: HashMap<(u32, u8), (u64, usize), FxBuild> = HashMap::default();
            for (bi, b) in b3.iter().enumerate() {
                let mut seq = b2[ai].clone(); seq.extend_from_slice(b);
                let r = rec(&mut s, &seq, &rows, h, 0);
                c[0] += 1;
                if !r.is_empty() { c[1] += 1; }
                if r.iter().any(|g| g.0 != 0) { c[2] += 1; }
                if r.iter().any(|g| g.0 != 0 && g.1 != 0) { c[3] += 1; }
                let mut ts: Vec<u32> = r.iter().filter(|g| g.0 != 0).map(|g| g.0).collect(); ts.dedup();
                for t in ts { tg.entry(t).or_insert((0, ai * b3.len() + bi)).0 += 1; }
                for &g in r.iter().filter(|g| g.0 != 0 && g.1 != 0) { let e = gg.entry(g).or_insert((0, ai * b3.len() + bi)); e.0 += 1; }
            }
            if s.memo.len() > 4_000_000 { s.memo.clear(); }
            if ai % 250 == 0 { eprintln!("{} / {} {:.0}s", ai, b2.len(), t0.elapsed().as_secs_f64()); }
            res.lock().unwrap()[ai] = Some((c, tg.into_iter().map(|(t, (n, f))| (t, n, f)).collect(), gg.into_iter().map(|(k, (n, f))| (k, n, f)).collect()));
        }
    }); } });
    let (mut n, mut pc, mut tss, mut route) = (0u64, 0u64, 0u64, 0u64);
    let mut groups: HashMap<(u32, u8), (u64, usize), FxBuild> = HashMap::default();
    let mut tss_groups: HashMap<u32, (u64, usize), FxBuild> = HashMap::default();
    for o in res.into_inner().unwrap() {
        let (c, tg, gg) = o.unwrap();
        n += c[0]; pc += c[1]; tss += c[2]; route += c[3];
        for (t, k, f) in tg { let e = tss_groups.entry(t).or_insert((0, f)); e.0 += k; e.1 = e.1.min(f); }
        for (g, k, f) in gg { let e = groups.entry(g).or_insert((0, f)); e.0 += k; e.1 = e.1.min(f); }
    }
    let groups: HashMap<(u32, u8), (u64, String), FxBuild> = groups.into_iter().map(|(g, (k, f))| {
        let mut seq = b2[f / b3.len()].clone(); seq.extend_from_slice(&b3[f % b3.len()]);
        (g, (k, String::from_utf8(seq).unwrap()))
    }).collect();
    let mut s = S { rc: ReachCache { no180: no180(), ..Default::default() }, memo: HashMap::default() };
    eprintln!("{} streams {:.1}s", n, t0.elapsed().as_secs_f64());
    let mut gl: Vec<_> = groups.into_iter().collect();
    gl.sort_by(|x, y| y.1 .0.cmp(&x.1 .0).then(x.0.cmp(&y.0)));
    let mut bad = 0u64;
    let gs: Vec<String> = gl.iter().map(|&((t, q), (k, ref ex))| {
        let seq: Vec<u8> = ex.bytes().collect();
        let p = plan(&mut s, &seq, &rows, h, 0, (t, q)).expect("a counted group has a plan");
        let steps = match replay(&mut s.rc, &rows, h, &seq, &p, (t, Some(q))) { Some(v) => v, None => { bad += 1; vec![] } };
        let x = t - 1;
        format!("{{\"tss\":[{},{},{},{}],\"tss_after\":{},\"tetris_col\":{},\"streams\":{},\"deal\":\"{}\",\"plan\":[{}]}}",
            x & 127, x >> 7 & 127, x >> 14 & 127, x >> 21 & 127, x >> 28, q - 1, k, ex,
            steps.iter().map(|(p, c, hd, l, sp)| format!("[\"{}\",[{},{},{},{}],{},{},{}]", *p as char, c[0], c[1], c[2], c[3], hd, l, sp)).collect::<Vec<_>>().join(","))
    }).collect();
    let mut tl: Vec<_> = tss_groups.into_iter().collect(); tl.sort_by(|x, y| y.1 .0.cmp(&x.1 .0).then(x.0.cmp(&y.0)));
    let ts: Vec<String> = tl.iter().map(|&(t, (k, f))| {
        let mut seq = b2[f / b3.len()].clone(); seq.extend_from_slice(&b3[f % b3.len()]);
        let p = plan_any(&mut s, &seq, &rows, h, 0, (t, 0), false, true).expect("a counted TSS label has a plan");
        let steps = match replay(&mut s.rc, &rows, h, &seq, &p, (t, None)) { Some(v) => v, None => { bad += 1; vec![] } };
        let x = t - 1;
        format!("{{\"tss\":[{},{},{},{}],\"tss_after\":{},\"streams\":{},\"deal\":\"{}\",\"plan\":[{}]}}",
            x & 127, x >> 7 & 127, x >> 14 & 127, x >> 21 & 127, x >> 28, k, String::from_utf8(seq.clone()).unwrap(),
            steps.iter().map(|(p, c, hd, l, sp)| format!("[\"{}\",[{},{},{},{}],{},{},{}]", *p as char, c[0], c[1], c[2], c[3], hd, l, sp)).collect::<Vec<_>>().join(","))
    }).collect();
    let so = std::io::stdout(); let mut so = so.lock();
    writeln!(so, "{{\"rows\":\"{}\",\"h\":{},\"no180\":{},\"streams\":{},\"pc\":{},\"tss\":{},\"route\":{},\"bad_plans\":{},\"groups\":[{}],\"tss_groups\":[{}]}}",
        line.trim(), h, no180(), n, pc, tss, route, bad, gs.join(","), ts.join(",")).unwrap();
}
