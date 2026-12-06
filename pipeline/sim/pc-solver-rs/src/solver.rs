//! pc-solver.ts `apply`, `regionsOk`, `solve`, `frames`, and pc-miss.ts `check`, ported so that
//! every answer (verdict, H, plan, placement order) equals the TS one.
//!
//! Semantics kept on purpose, each of which changes an answer if "fixed":
//! - the `need` (sequence too short) test runs BEFORE the memo lookup, sets `short` and stores nothing;
//! - a memo hit returns the stored plan-or-false WITHOUT touching `short`, so a false stored because a
//!   deeper node ran short reads as a plain false on a later hit;
//! - the budget is decremented only on a memo miss, and running out is an error that leaves every memo
//!   entry already written in place (the TS `throw`), caught per frame by `check`;
//! - `apply` trims trailing empty rows, which is part of the memo key.
use std::collections::HashMap;
use std::hash::{BuildHasherDefault, Hasher};

use crate::srs::{piece_index, piece_shape_masks, shape_mask, srs_placements_bits, PIECES};

pub const W: i32 = 10;
const FULL: u16 = (1 << W) - 1;
pub const NONE: u8 = 0xFF;
/// Rows a memo key can hold (10 bits each in a u128 beside H, cur, hold, ptr).
pub const MAX_ROWS: usize = 8;

/// FxHash (rustc's hasher), written inline.
#[derive(Default, Clone, Copy)]
pub struct Fx(u64);
impl Hasher for Fx {
    #[inline]
    fn write(&mut self, bytes: &[u8]) { for &b in bytes { self.write_u64(b as u64); } }
    #[inline]
    fn write_u64(&mut self, i: u64) { self.0 = (self.0.rotate_left(5) ^ i).wrapping_mul(0x51_7c_c1_b7_27_22_0a_95); }
    #[inline]
    fn write_u128(&mut self, i: u128) { self.write_u64(i as u64); self.write_u64((i >> 64) as u64); }
    #[inline]
    fn finish(&self) -> u64 {
        // A murmur3 fmix64 finaliser: Fx alone leaves u128 keys' high bits poorly mixed into the
        // low bits hashbrown indexes by, which perf measured as the memo's insert cost.
        let mut z = self.0;
        z ^= z >> 33; z = z.wrapping_mul(0xff51_afd7_ed55_8ccd);
        z ^= z >> 33; z = z.wrapping_mul(0xc4ce_b9fe_1a85_ec53);
        z ^ (z >> 33)
    }
}
pub type FxBuild = BuildHasherDefault<Fx>;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Pl { pub piece: u8, pub cells: [u8; 4], pub held: bool }

/// The per-round-player memo (TS `Map<string, Placement[] | false>`). `None` = false.
#[derive(Default)]
pub struct Memo { pub m: HashMap<u128, Option<Box<[Pl]>>, FxBuild> }

#[derive(Clone, Copy, PartialEq, Eq)]
/// `EngineNo180`: the engine's movegen without the 180 rotation.
pub enum Gen { Srs, Engine, EngineNo180 }

#[derive(Debug, PartialEq, Eq)]
pub enum Verdict { Ok { h: i32, plan: Vec<Pl> }, False, Short }

pub struct Budget;

// ── movegen caches (a cache never changes an answer) ──
type GenCache = HashMap<(u128, u8, i32), std::rc::Rc<[[u8; 4]]>, FxBuild>;
thread_local! {
    static ENG_CACHE: std::cell::RefCell<GenCache> = Default::default();
    static ENG180_CACHE: std::cell::RefCell<GenCache> = Default::default();
}

fn rows_key(rows: &[u16]) -> u128 {
    assert!(rows.len() <= MAX_ROWS, "board too tall for the key");
    let mut k: u128 = rows.len() as u128;
    for (i, &m) in rows.iter().enumerate() { k |= (m as u128 & 0x3ff) << (4 + 10 * i); }
    k
}

fn engine_gen(rows: &[u16], piece: u8, h: i32, no180: bool) -> Vec<[u8; 4]> {
    crate::engine_gen::engine_placements_with(rows, piece, h as usize, no180)
        .into_iter()
        .map(|c| { assert!(c.len() == 4); [c[0] as u8, c[1] as u8, c[2] as u8, c[3] as u8] })
        .collect()
}

pub fn placements(gen: Gen, rows: &[u16], piece: u8, h: i32) -> std::rc::Rc<[[u8; 4]]> {
    // The bit-parallel SRS movegen costs less than a cache lookup (the cache missed 98% of the
    // time), so it is not cached.
    if gen == Gen::Srs { return srs_placements_bits(rows, piece_index(piece).expect("bad piece"), h).into(); }
    let key = (rows_key(rows), piece, h);
    let cache = match gen { Gen::Srs => unreachable!(), Gen::Engine => &ENG_CACHE, Gen::EngineNo180 => &ENG180_CACHE };
    if let Some(v) = cache.with(|c| c.borrow().get(&key).cloned()) { return v; }
    let v: std::rc::Rc<[[u8; 4]]> = match gen {
        Gen::Srs => unreachable!(),
        Gen::Engine => engine_gen(rows, piece, h, false).into(),
        Gen::EngineNo180 => engine_gen(rows, piece, h, true).into(),
    };
    cache.with(|c| {
        let mut c = c.borrow_mut();
        if c.len() > 200_000 { c.clear(); }
        c.insert(key, v.clone());
    });
    v
}

/// pc-solver.ts `apply`: place, clear full rows (rows padded to H), trim trailing empty rows.
pub fn apply(rows: &[u16], cells: &[u8; 4], h: i32, out: &mut Vec<u16>) -> i32 {
    out.clear();
    out.extend_from_slice(rows);
    while (out.len() as i32) < h { out.push(0); }
    for &c in cells { out[(c as i32 / W) as usize] |= 1 << (c as i32 % W); }
    let before = out.len();
    out.retain(|&m| m != FULL);
    let cleared = (before - out.len()) as i32;
    while out.last() == Some(&0) { out.pop(); }
    h - cleared
}

/// Sound: components of empties linked horizontally within a row and vertically within a column
/// (any distance) are contiguous column intervals; each must hold a multiple of 4 empties.
pub fn cols_ok(rows: &[u16], h: i32) -> bool {
    let mut link: u16 = 0;
    let mut cnt = [0i32; 10];
    for y in 0..h as usize {
        let e = !rows.get(y).copied().unwrap_or(0) & FULL;
        link |= e & (e >> 1);
        let mut m = e; while m != 0 { cnt[m.trailing_zeros() as usize] += 1; m &= m - 1; }
    }
    let mut s = 0;
    for c in 0..10 { s += cnt[c]; if c == 9 || link >> c & 1 == 0 { if s % 4 != 0 { return false; } s = 0; } }
    true
}

#[cfg(test)]
/// The old prune: every 4-connected empty region a multiple of 4. UNSOUND (a line clear joins
/// regions), kept only so the soundness test can count what it wrongly rejected.
fn regions_ok_old(rows: &[u16], h: i32) -> bool {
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
            let x = c % 10;
            let y = c / 10;
            if x > 0 && empty[c - 1] != 0 { empty[c - 1] = 0; st.push(c - 1); }
            if x < 9 && empty[c + 1] != 0 { empty[c + 1] = 0; st.push(c + 1); }
            if y > 0 && empty[c - 10] != 0 { empty[c - 10] = 0; st.push(c - 10); }
            if (y as i32) < h - 1 && empty[c + 10] != 0 { empty[c + 10] = 0; st.push(c + 10); }
        }
        if cnt % 4 != 0 { return false; }
    }
    true
}

pub fn filled(rows: &[u16]) -> i32 { rows.iter().map(|m| (m & 0x3ff).count_ones() as i32).sum() }
pub fn height(rows: &[u16]) -> i32 { let mut h = rows.len(); while h > 0 && rows[h - 1] == 0 { h -= 1; } h as i32 }

pub fn frames(rows: &[u16], max_h: i32) -> Vec<i32> {
    let (h, n) = (height(rows), filled(rows));
    (h.max(1)..=max_h).filter(|&hh| (hh * W - n) % 4 == 0 && hh * W - n > 0).collect()
}

#[inline]
fn pcode(p: u8) -> u128 { PIECES.iter().position(|&q| q == p).map(|i| i as u128 + 1).unwrap_or(0) }

struct Ctx<'a> { seq: &'a [u8], memo: &'a mut Memo, nodes: i64, short: bool, gen: Gen, buf: Vec<Vec<u16>> }

impl Ctx<'_> {
    #[inline]
    fn at(&self, i: i64) -> u8 { if i >= 0 && (i as usize) < self.seq.len() { self.seq[i as usize] } else { NONE } }

    /// Returns Ok(None) for false, Ok(Some(plan)) for a plan (pushed onto `plan` in REVERSE order:
    /// the caller reverses), Err on budget.
    fn rec(&mut self, rows: &[u16], h: i32, cur: u8, hold: u8, ptr: i64, depth: usize) -> Result<Option<Vec<Pl>>, Budget> {
        if h == 0 && rows.is_empty() { return Ok(Some(Vec::new())); }
        assert!(rows.len() <= MAX_ROWS && h <= 15);
        // A sound prune, checked before the memo: an unsolvable state needs no entry.
        if !cols_ok(rows, h) { return Ok(None); }
        let key = rows_key(rows) | (h as u128) << 84 | pcode(cur) << 88 | pcode(hold) << 91 | ((ptr as u64 as u128) & 0xFFFF_FFFF) << 94;
        if let Some(m) = self.memo.m.get(&key) {
            return Ok(m.as_ref().map(|p| p.to_vec()));
        }
        let need4 = (h * W - filled(rows)) as i64; // need = need4 / 4
        // Exactly four empty cells: a placement must fill all of them, so a piece whose shape is
        // not theirs has no placement and its movegen is skipped (exact, not a prune).
        let last = if need4 == 4 {
            let mut cs = [(0i32, 0i32); 4];
            let mut n = 0;
            for y in 0..h {
                let mut e = !rows.get(y as usize).copied().unwrap_or(0) & FULL;
                while e != 0 { let x = e.trailing_zeros() as i32; e &= e - 1; if n < 4 { cs[n] = (x, y); } n += 1; }
            }
            debug_assert_eq!(n, 4);
            Some(shape_mask(&cs))
        } else { None };
        let avail = self.seq.len() as i64 - ptr + 1 + if hold != NONE { 1 } else { 0 };
        if avail * 4 < need4 { self.short = true; return Ok(None); }
        self.nodes -= 1;
        if self.nodes < 0 { return Err(Budget); }
        // [placed, newHold, nextCur, nextPtr, held]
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
            if let Some(m) = last {
                if !piece_index(pc).map_or(false, |i| piece_shape_masks(i).contains(&m)) { continue; }
            }
            let list = placements(self.gen, rows, pc, h);
            for cells in list.iter() {
                let mut a = std::mem::take(&mut self.buf[depth]);
                let ah = apply(rows, cells, h, &mut a);
                let me = Pl { piece: pc, cells: *cells, held };
                if ah == 0 && a.is_empty() {
                    self.buf[depth] = a;
                    let r = vec![me];
                    self.memo.m.insert(key, Some(r.clone().into_boxed_slice()));
                    return Ok(Some(r));
                }
                if nc == NONE { self.short = true; self.buf[depth] = a; continue; }
                let sub = self.rec(&a, ah, nc, nh, np, depth + 1);
                self.buf[depth] = a;
                if let Some(sub) = sub? {
                    let mut r = Vec::with_capacity(sub.len() + 1);
                    r.push(me);
                    r.extend_from_slice(&sub);
                    self.memo.m.insert(key, Some(r.clone().into_boxed_slice()));
                    return Ok(Some(r));
                }
            }
        }
        self.memo.m.insert(key, None);
        Ok(None)
    }
}

/// pc-solver.ts `solve`. Err(Budget) = the TS `throw new Error('budget')`.
pub fn solve(rows: &[u16], h: i32, cur: u8, hold: u8, seq: &[u8], ptr: i64, memo: &mut Memo, nodes: i64, gen: Gen) -> Result<Verdict, Budget> {
    let mut cx = Ctx { seq, memo, nodes, short: false, gen, buf: Vec::new() };
    let r = cx.rec(rows, h, cur, hold, ptr, 0)?;
    Ok(match r {
        Some(plan) => Verdict::Ok { h, plan },
        None => if cx.short { Verdict::Short } else { Verdict::False },
    })
}

/// pc-miss.ts `check`: every frame up to `max_h`, a fresh budget per frame, a budget error marks the
/// answer unknown and moves on to the next frame.
pub fn check(rows: &[u16], cur: u8, hold: u8, seq: &[u8], ptr: i64, memo: &mut Memo, max_h: i32, nodes: i64, gen: Gen) -> Verdict {
    let mut unknown = false;
    for h in frames(rows, max_h) {
        match solve(rows, h, cur, hold, seq, ptr, memo, nodes, gen) {
            Err(Budget) => { unknown = true; }
            Ok(Verdict::Ok { h, plan }) => return Verdict::Ok { h, plan },
            Ok(Verdict::Short) => unknown = true,
            Ok(Verdict::False) => {}
        }
    }
    if unknown { Verdict::Short } else { Verdict::False }
}

#[cfg(test)]
mod prune_soundness {
    //! Soundness of `cols_ok` against an abstract solver: any tetromino on empty cells inside the
    //! frame (no gravity, no reachability, unlimited pieces), full rows clear. A board this abstract
    //! solver can perfect-clear is a superset of what the real one can, so `cols_ok` must pass it.
    use super::*;
    use std::collections::HashMap;
    const SHAPES: [[(i32, i32); 4]; 19] = [
        [(0,0),(1,0),(2,0),(3,0)], [(0,0),(0,1),(0,2),(0,3)], [(0,0),(1,0),(0,1),(1,1)],
        [(0,0),(1,0),(2,0),(1,1)], [(1,0),(0,1),(1,1),(2,1)], [(0,0),(0,1),(0,2),(1,1)], [(1,0),(1,1),(1,2),(0,1)],
        [(0,0),(1,0),(1,1),(2,1)], [(1,0),(2,0),(0,1),(1,1)], [(1,0),(0,1),(1,1),(0,2)], [(0,0),(0,1),(1,1),(1,2)],
        [(0,0),(1,0),(2,0),(0,1)], [(0,0),(1,0),(2,0),(2,1)], [(0,1),(1,1),(2,1),(0,0)], [(0,1),(1,1),(2,1),(2,0)],
        [(0,0),(0,1),(0,2),(1,0)], [(0,0),(0,1),(0,2),(1,2)], [(1,0),(1,1),(1,2),(0,0)], [(1,0),(1,1),(1,2),(0,2)],
    ];
    fn pc_able(rows: &[u16], h: i32, memo: &mut HashMap<u64, bool>) -> bool {
        if h == 0 { return true; }
        let mut r = [0u16; 4];
        for (i, &m) in rows.iter().enumerate().take(h as usize) { r[i] = m; }
        let key = r.iter().take(h as usize).enumerate().fold(h as u64, |k, (i, &m)| k | (m as u64) << (4 + 10 * i));
        if let Some(&v) = memo.get(&key) { return v; }
        // a piece fills 4 empty cells and a clear removes none, so the empty count must be a multiple of 4
        if r.iter().take(h as usize).map(|&m| 10 - m.count_ones()).sum::<u32>() % 4 != 0 { return false; }
        // every placement (no ordering trick: clears move rows), full rows clear
        let mut ok = false;
        'o: for s in SHAPES.iter() {
            for oy in 0..h { for ox in 0..10 {
                let mut t = r; let mut good = true;
                for &(dx, dy) in s.iter() {
                    let (x, y) = (ox + dx, oy + dy);
                    if x >= 10 || y >= h || t[y as usize] >> x & 1 != 0 { good = false; break; }
                    t[y as usize] |= 1 << x;
                }
                if !good { continue; }
                let mut out = [0u16; 4]; let mut n = 0;
                for y in 0..h as usize { if t[y] != FULL { out[n] = t[y]; n += 1; } }
                if pc_able(&out[..n], n as i32, memo) { ok = true; break 'o; }
            }}
        }
        memo.insert(key, ok);
        ok
    }
    #[test]
    fn cols_ok_never_rejects_an_abstractly_solvable_board() {
        let mut seed: u64 = 0x9e3779b97f4a7c15;
        let mut rnd = |n: u64| { seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; seed % n };
        let mut memo = HashMap::new();
        let (mut solvable, mut old_wrong, mut col_rej) = (0, 0, 0);
        for _ in 0..1200 {
            let h = 2 + rnd(3) as i32; // 2..4
            let mut rows = vec![0u16; h as usize];
            // drop k random tetrominoes into the frame, no clears: a board of whole pieces
            let k = 1 + rnd((h as u64 * 10 / 4) - 1);
            for _ in 0..k * 6 {
                let s = SHAPES[rnd(19) as usize];
                let (ox, oy) = (rnd(10) as i32, rnd(h as u64) as i32);
                if s.iter().all(|&(dx, dy)| ox + dx < 10 && oy + dy < h && rows[(oy + dy) as usize] >> (ox + dx) & 1 == 0) {
                    let full_after = |rows: &Vec<u16>| rows.iter().any(|&m| m == FULL);
                    let mut t = rows.clone();
                    for &(dx, dy) in s.iter() { t[(oy + dy) as usize] |= 1 << (ox + dx); }
                    if !full_after(&t) { rows = t; }
                }
            }
            if !pc_able(&rows, h, &mut memo) { continue; }
            solvable += 1;
            if !regions_ok_old(&rows, h) { old_wrong += 1; }
            if !cols_ok(&rows, h) { col_rej += 1; eprintln!("cols_ok rejects a solvable board h={h} {:?}", rows); }
        }
        eprintln!("solvable {solvable}, old prune rejects {old_wrong} of them, cols_ok rejects {col_rej}");
        assert!(solvable > 150);
        assert_eq!(col_rej, 0);
    }
}
