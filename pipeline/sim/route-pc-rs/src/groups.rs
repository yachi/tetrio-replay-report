//! MODE=gsample's search: the route (a 7-row PC holding a full TSD and a Tetris) split by WHERE the TSD and the
//! Tetris go. For one dealt stream (bag-3 order + bag-4 five-piece prefix) it lists every group some play reaches.
use std::collections::HashMap;
use std::rc::Rc;

use pc_solver_rs::solver::{cols_ok, filled, placements, FxBuild, W};
use pc_solver_rs::srs::PIECES;

use crate::{gen, ReachCache, T};

fn pidx(p: u8) -> usize { PIECES.iter().position(|&q| q == p).unwrap() }

pub struct G { pub rc: ReachCache }
impl G { pub fn new() -> Self { G { rc: ReachCache::default() } } }

/// One stream (12 pieces), every group some play reaches. A group is (the first full TSD's T cells in the frame it
/// was placed in, with the rows cleared before it; the first Tetris's column). One DFS over the whole stream, memoised
/// on (board in the current frame, hold, next index): each entry is the set of (TSD label, Tetris column) made from
/// there on, with the TSD's cleared-before count relative to that board, so the memo does not depend on the path.
pub fn single(g: &mut G, rows: &[u16], seq: &[u8]) -> Vec<(u32, u8)> {
    type K = (u128, u8, u8);
    fn bk(rows: &[u16], h: i32) -> u128 { let mut k = h as u128 | (rows.len() as u128) << 4; for (i, &m) in rows.iter().enumerate() { k |= (m as u128 & 0x3ff) << (8 + 10 * i); } k }
    // label: 0 none, else 1 + cells (7 bits each) | cleared-before << 28
    fn shift(t: u32, by: u32) -> u32 { if t == 0 { 0 } else { t + (by << 28) } }
    fn rec(g: &mut G, memo: &mut HashMap<K, Rc<Vec<(u32, u8)>>, FxBuild>, seq: &[u8], rows: &[u16], h: i32, hold: u8, i: usize) -> Rc<Vec<(u32, u8)>> {
        let key = (bk(rows, h), hold, i as u8);
        if let Some(v) = memo.get(&key) { return v.clone(); }
        let mut out: Vec<(u32, u8)> = vec![];
        let avail = (seq.len() as i32 - i as i32) + if hold != 0 { 1 } else { 0 };
        if i < seq.len() && cols_ok(rows, h) && avail * 4 >= h * W - filled(rows) {
            let p = seq[i]; let pc = pidx(p) as u8 + 1;
            let mut opts: Vec<(u8, u8, usize)> = vec![(p, hold, i + 1)];
            if hold == 0 { if i + 1 < seq.len() { opts.push((seq[i + 1], pc, i + 2)); } }
            else if hold != pc { opts.push((PIECES[hold as usize - 1], pc, i + 1)); }
            let mut a = Vec::new();
            for (pp, nh, ni) in opts {
                for cells in placements(gen(), rows, pp, h).iter() {
                    let ah = pc_solver_rs::solver::apply(rows, cells, h, &mut a);
                    let lines = (h - ah) as u32;
                    let mut t = 0u32;
                    if pp == T && lines == 2 && g.rc.is_full_spin(rows, cells) {
                        let mut c = *cells; c.sort(); t = 1 + (c[0] as u32 | (c[1] as u32) << 7 | (c[2] as u32) << 14 | (c[3] as u32) << 21);
                    }
                    let q = if lines == 4 { 1 + cells[0] % W as u8 } else { 0 };
                    if ah == 0 && a.is_empty() { out.push((t, q)); continue; }
                    let na = a.clone();
                    let sub = rec(g, memo, seq, &na, ah, nh, ni);
                    for &(t2, q2) in sub.iter() { out.push((if t != 0 { t } else { shift(t2, lines) }, if q != 0 { q } else { q2 })); }
                }
            }
            out.sort_unstable(); out.dedup();
        }
        let r = Rc::new(out); memo.insert(key, r.clone()); r
    }
    let mut memo = HashMap::default();
    let mut v: Vec<(u32, u8)> = rec(g, &mut memo, seq, rows, 7, 0, 0).iter().copied().filter(|&(t, q)| t != 0 && q != 0).collect();
    v.sort(); v
}

/// One play of `seq` that reaches group (T cells, cleared before, Tetris column), as route-pc's plan steps
/// (piece, cells in the frame it is placed in, held, lines cleared, full TSD), or None. DFS with early exit.
pub fn plan_for(g: &mut G, rows: &[u16], seq: &[u8], tc: [u8; 4], tcl: u32, col: u8) -> Option<Vec<(u8, [u8; 4], bool, u32, bool)>> {
    let mut want = tc; want.sort();
    #[allow(clippy::too_many_arguments)]
    fn rec(g: &mut G, fail: &mut std::collections::HashSet<(Vec<u16>, i32, u8, u8, bool, bool, u32), FxBuild>, seq: &[u8], want: [u8; 4], tcl: u32, col: u8,
           rows: &[u16], h: i32, hold: u8, i: usize, t: bool, q: bool, cl: u32) -> Option<Vec<(u8, [u8; 4], bool, u32, bool)>> {
        let key = (rows.to_vec(), h, hold, i as u8, t, q, if t { 0 } else { cl });
        if i >= seq.len() || fail.contains(&key) { return None; }
        let avail = (seq.len() - i) as i32 + if hold != 0 { 1 } else { 0 };
        if !cols_ok(rows, h) || avail * 4 < h * W - filled(rows) { fail.insert(key); return None; }
        let p = seq[i]; let pc = pidx(p) as u8 + 1;
        let mut opts: Vec<(u8, u8, usize, bool)> = vec![(p, hold, i + 1, false)];
        if hold == 0 { if i + 1 < seq.len() { opts.push((seq[i + 1], pc, i + 2, true)); } }
        else if hold != pc { opts.push((PIECES[hold as usize - 1], pc, i + 1, true)); }
        let mut a = Vec::new();
        for (pp, nh, ni, held) in opts {
            for cells in placements(gen(), rows, pp, h).iter() {
                let ah = pc_solver_rs::solver::apply(rows, cells, h, &mut a);
                let lines = (h - ah) as u32;
                let spin = pp == T && lines == 2 && g.rc.is_full_spin(rows, cells);
                let mut nt = t; let mut nq = q;
                if !t && spin { let mut c = *cells; c.sort(); if c != want || cl != tcl { continue; } nt = true; }
                if !q && lines == 4 { if cells[0] % W as u8 != col { continue; } nq = true; }
                let me = (pp, *cells, held, lines, spin);
                if ah == 0 && a.is_empty() { if nt && nq { return Some(vec![me]); } continue; }
                let na = a.clone();
                if let Some(mut r) = rec(g, fail, seq, want, tcl, col, &na, ah, nh, ni, nt, nq, cl + lines) { r.insert(0, me); return Some(r); }
            }
        }
        fail.insert(key);
        None
    }
    let mut fail = std::collections::HashSet::default();
    rec(g, &mut fail, seq, want, tcl, col, rows, 7, 0, 0, false, false, 0)
}
