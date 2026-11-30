//! The worked PC with the fewest soft drops, then the fewest keys (`MINSD=1`).
//!
//! The same search as `pc-solver-rs`'s `solve` (the same hold rule, the same option and placement order, the
//! same `apply`, region and sequence-length prunes, the engine's movegen), but instead of stopping at the
//! first Perfect Clear it keeps, at every node, the plan whose cost (Σ soft drops, Σ keys) is smallest
//! lexicographically; on a tie the first plan found in the solver's order stays. Costs are `keys.rs`'s,
//! on the board as it stands at that step. A node budget bounds it: past it the answer is not exact, and the
//! caller falls back to the solver's own plan with its costs.
//! Under `NO180=1` the placements are the engine's less those only a 180 reaches (keys.rs's search without
//! the 180 edge), and there is no fallback: the caller panics past the budget.
use crate::keys::{key_costs, soft_drop};
use pc_solver_rs::solver::*;
use std::collections::HashMap;

fn sorted(c: &[u8; 4]) -> [u16; 4] { let mut k = [c[0] as u16, c[1] as u16, c[2] as u16, c[3] as u16]; k.sort_unstable(); k }

pub type Step = (Pl, u32, u32);
type Best = Option<((u32, u32), Vec<Step>)>;

pub struct Over;

fn regions_ok(rows: &[u16], h: i32) -> bool {
    let n = (h * W) as usize;
    let mut empty = [0u8; 160];
    for y in 0..h as usize {
        let m = rows.get(y).copied().unwrap_or(0);
        for x in 0..W as usize { empty[y * 10 + x] = if m >> x & 1 != 0 { 0 } else { 1 }; }
    }
    let mut st: Vec<usize> = Vec::with_capacity(64);
    for s in 0..n {
        if empty[s] == 0 { continue; }
        let mut cnt = 0;
        empty[s] = 0;
        st.push(s);
        while let Some(c) = st.pop() {
            cnt += 1;
            let (x, y) = (c % 10, c / 10);
            if x > 0 && empty[c - 1] != 0 { empty[c - 1] = 0; st.push(c - 1); }
            if x < 9 && empty[c + 1] != 0 { empty[c + 1] = 0; st.push(c + 1); }
            if y > 0 && empty[c - 10] != 0 { empty[c - 10] = 0; st.push(c - 10); }
            if (y as i32) < h - 1 && empty[c + 10] != 0 { empty[c + 10] = 0; st.push(c + 10); }
        }
        if cnt % 4 != 0 { return false; }
    }
    true
}

pub struct Search<'a> {
    seq: &'a [u8],
    memo: HashMap<(Vec<u16>, i32, u8, u8, i64), Best>,
    keys: HashMap<(Vec<u16>, u8), HashMap<[u16; 4], u32>>,
    nodes: i64,
    no180: bool,
}

impl<'a> Search<'a> {
    pub fn new(seq: &'a [u8], nodes: i64, no180: bool) -> Self { Search { seq, memo: HashMap::new(), keys: HashMap::new(), nodes, no180 } }
    fn at(&self, i: i64) -> u8 { if i >= 0 && (i as usize) < self.seq.len() { self.seq[i as usize] } else { NONE } }
    fn key_cost(&mut self, rows: &[u16], piece: u8, cells: &[u8; 4]) -> u32 {
        let no180 = self.no180;
        let m = self.keys.entry((rows.to_vec(), piece)).or_insert_with(|| key_costs(rows, piece, no180));
        *m.get(&sorted(cells)).expect("keys: a solver placement the key search does not reach")
    }
    /// The engine's placements, in its order; under `no180` only those reachable without a 180.
    fn moves(&mut self, rows: &[u16], piece: u8, h: i32) -> Vec<[u8; 4]> {
        let list = placements(Gen::Engine, rows, piece, h);
        if !self.no180 { return list.to_vec(); }
        let m = self.keys.entry((rows.to_vec(), piece)).or_insert_with(|| key_costs(rows, piece, true));
        list.iter().filter(|c| m.contains_key(&sorted(c))).copied().collect()
    }

    pub fn rec(&mut self, rows: &[u16], h: i32, cur: u8, hold: u8, ptr: i64) -> Result<Best, Over> {
        if h == 0 && rows.is_empty() { return Ok(Some(((0, 0), vec![]))); }
        if !regions_ok(rows, h) { return Ok(None); }
        let need4 = (h * W - filled(rows)) as i64;
        let avail = self.seq.len() as i64 - ptr + 1 + if hold != NONE { 1 } else { 0 };
        if avail * 4 < need4 { return Ok(None); }
        let key = (rows.to_vec(), h, cur, hold, ptr);
        if let Some(b) = self.memo.get(&key) { return Ok(b.clone()); }
        self.nodes -= 1;
        if self.nodes < 0 { return Err(Over); }
        let mut opts: Vec<(u8, u8, u8, i64, bool)> = vec![(cur, hold, self.at(ptr), ptr + 1, false)];
        if hold == NONE {
            if self.at(ptr) != NONE { opts.push((self.at(ptr), cur, self.at(ptr + 1), ptr + 2, true)); }
        } else if hold != cur {
            opts.push((hold, cur, self.at(ptr), ptr + 1, true));
        }
        let mut best: Best = None;
        let mut a = Vec::new();
        for (pc, nh, nc, np, held) in opts {
            if pc == NONE { continue; }
            let list = self.moves(rows, pc, h);
            for cells in list.iter() {
                let ah = apply(rows, cells, h, &mut a);
                let sd = soft_drop(rows, cells);
                let kc = self.key_cost(rows, pc, cells);
                let me: Step = (Pl { piece: pc, cells: *cells, held }, sd, kc);
                let sub: Best = if ah == 0 && a.is_empty() { Some(((0, 0), vec![])) }
                    else if nc == NONE { None }
                    else { let a2 = a.clone(); self.rec(&a2, ah, nc, nh, np)? };
                if let Some((c, mut p)) = sub {
                    let tot = (c.0 + sd, c.1 + kc);
                    if best.as_ref().map_or(true, |b| tot < b.0) {
                        p.insert(0, me);
                        best = Some((tot, p));
                    }
                }
            }
        }
        self.memo.insert(key, best.clone());
        Ok(best)
    }
}

/// The cheapest plan over every frame up to `max_h` (the first frame wins a tie), or Err when the budget ran out.
pub fn min_plan(rows: &[u16], cur: u8, hold: u8, seq: &[u8], max_h: i32, nodes: i64, no180: bool) -> Result<Option<(i32, (u32, u32), Vec<Step>)>, Over> {
    let mut s = Search::new(seq, nodes, no180);
    let mut best: Option<(i32, (u32, u32), Vec<Step>)> = None;
    for h in frames(rows, max_h) {
        if let Some((c, p)) = s.rec(rows, h, cur, hold, 0)? {
            if best.as_ref().map_or(true, |b| c < b.1) { best = Some((h, c, p)); }
        }
    }
    Ok(best)
}

/// The costs of a plan the solver returned, step by step on the board as it stands.
pub fn cost_plan(rows: &[u16], h: i32, plan: &[Pl]) -> ((u32, u32), Vec<Step>) {
    let (mut cur, mut hh) = (rows.to_vec(), h);
    let (mut sd, mut kc) = (0, 0);
    let mut out = vec![];
    let mut a = Vec::new();
    for p in plan {
        let s = soft_drop(&cur, &p.cells);
        let c = *key_costs(&cur, p.piece, false).get(&sorted(&p.cells)).expect("keys: solver plan step not reachable");
        sd += s; kc += c;
        out.push((*p, s, c));
        hh = apply(&cur, &p.cells, hh, &mut a);
        cur = a.clone();
    }
    ((sd, kc), out)
}
