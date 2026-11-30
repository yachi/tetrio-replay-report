//! Soft drops and finesse keys per placement, for the minimum-cost worked PC (`MINSD=1`).
//!
//! * soft drop: the SDB rule of `tst2bag-tp-rs` (`edges_sd`): a placement costs 1 when a filled cell of the
//!   board as it stands lies above one of its cells in that column, else 0 (it hard-drops).
//! * keys: the fewest inputs from spawn to the resting placement over the engine's moves, finesse-table
//!   costs: tap left/right 1, DAS to the wall (slide until blocked) 1, CW/CCW 1, 180 2 (left out under `NO180=1`); falling costs 0
//!   (soft drop is the count above) and the final hard drop and any hold are not counted.
//!
//! The movement (spawn, states, SRS+ kicks, floor-y semantics) is `pc-solver-rs/src/engine_gen.rs`'s,
//! copied because that module's tables are private and editing it would stale the pc-miss artefacts; every
//! search asserts that its resting set equals `engine_gen::reachable` on the same board, so the copy cannot
//! drift unnoticed.
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};

const W: i32 = 10;
const ROWS: i32 = 40;

fn states(piece: u8) -> &'static [[(i8, i8); 4]; 4] {
    const I: [[(i8, i8); 4]; 4] = [
        [(0, 1), (1, 1), (2, 1), (3, 1)], [(2, 0), (2, 1), (2, 2), (2, 3)],
        [(3, 2), (2, 2), (1, 2), (0, 2)], [(1, 3), (1, 2), (1, 1), (1, 0)]];
    const O: [[(i8, i8); 4]; 4] = [
        [(0, 0), (1, 0), (0, 1), (1, 1)], [(1, 0), (1, 1), (0, 0), (0, 1)],
        [(1, 1), (0, 1), (1, 0), (0, 0)], [(0, 1), (0, 0), (1, 1), (1, 0)]];
    const J: [[(i8, i8); 4]; 4] = [
        [(0, 0), (0, 1), (1, 1), (2, 1)], [(2, 0), (1, 0), (1, 1), (1, 2)],
        [(2, 2), (2, 1), (1, 1), (0, 1)], [(0, 2), (1, 2), (1, 1), (1, 0)]];
    const L: [[(i8, i8); 4]; 4] = [
        [(2, 0), (0, 1), (1, 1), (2, 1)], [(2, 2), (1, 0), (1, 1), (1, 2)],
        [(0, 2), (2, 1), (1, 1), (0, 1)], [(0, 0), (1, 2), (1, 1), (1, 0)]];
    const S: [[(i8, i8); 4]; 4] = [
        [(1, 0), (2, 0), (0, 1), (1, 1)], [(2, 1), (2, 2), (1, 0), (1, 1)],
        [(1, 2), (0, 2), (2, 1), (1, 1)], [(0, 1), (0, 0), (1, 2), (1, 1)]];
    const Z: [[(i8, i8); 4]; 4] = [
        [(0, 0), (1, 0), (1, 1), (2, 1)], [(2, 0), (2, 1), (1, 1), (1, 2)],
        [(2, 2), (1, 2), (1, 1), (0, 1)], [(0, 2), (0, 1), (1, 1), (1, 0)]];
    const T: [[(i8, i8); 4]; 4] = [
        [(1, 0), (0, 1), (1, 1), (2, 1)], [(2, 1), (1, 0), (1, 1), (1, 2)],
        [(1, 2), (2, 1), (1, 1), (0, 1)], [(0, 1), (1, 2), (1, 1), (1, 0)]];
    match piece {
        b'I' => &I, b'O' => &O, b'J' => &J, b'L' => &L, b'S' => &S, b'Z' => &Z, b'T' => &T,
        _ => panic!("keys: bad piece {}", piece as char),
    }
}

fn kicks(piece: u8, from: usize, to: usize) -> &'static [(i8, i8)] {
    const K: [[&[(i8, i8)]; 4]; 4] = [
        [&[], &[(-1, 0), (-1, -1), (0, 2), (-1, 2)], &[(0, -1), (1, -1), (-1, -1), (1, 0), (-1, 0)], &[(1, 0), (1, -1), (0, 2), (1, 2)]],
        [&[(1, 0), (1, 1), (0, -2), (1, -2)], &[], &[(1, 0), (1, 1), (0, -2), (1, -2)], &[(1, 0), (1, -2), (1, -1), (0, -2), (0, -1)]],
        [&[(0, 1), (-1, 1), (1, 1), (-1, 0), (1, 0)], &[(-1, 0), (-1, -1), (0, 2), (-1, 2)], &[], &[(1, 0), (1, -1), (0, 2), (1, 2)]],
        [&[(-1, 0), (-1, 1), (0, -2), (-1, -2)], &[(-1, 0), (-1, -2), (-1, -1), (0, -2), (0, -1)], &[(-1, 0), (-1, 1), (0, -2), (-1, -2)], &[]],
    ];
    const KI: [[&[(i8, i8)]; 4]; 4] = [
        [&[], &[(1, 0), (-2, 0), (-2, 1), (1, -2)], &[(0, -1)], &[(-1, 0), (2, 0), (2, 1), (-1, -2)]],
        [&[(-1, 0), (2, 0), (-1, 2), (2, -1)], &[], &[(-1, 0), (2, 0), (-1, -2), (2, 1)], &[(1, 0)]],
        [&[(0, 1)], &[(-2, 0), (1, 0), (-2, -1), (1, 2)], &[], &[(2, 0), (-1, 0), (2, -1), (-1, 2)]],
        [&[(1, 0), (-2, 0), (1, 2), (-2, -1)], &[(-1, 0)], &[(1, 0), (-2, 0), (1, -2), (-2, 1)], &[]],
    ];
    if piece == b'I' { KI[from][to] } else { K[from][to] }
}

fn legal(b: &[u16; ROWS as usize], st: &[(i8, i8); 4], x: i32, fy: i32) -> bool {
    st.iter().all(|&(bx, by)| {
        let (cx, cy) = (x + bx as i32, fy - by as i32);
        (0..W).contains(&cx) && (0..ROWS).contains(&cy) && b[cy as usize] >> cx & 1 == 0
    })
}

/// Fewest keys to every resting placement (cells sorted) of `piece` on `rows`.
/// With `no180` the 180 edge is left out, and the resting set is then a subset of the engine's.
pub fn key_costs(rows: &[u16], piece: u8, no180: bool) -> HashMap<[u16; 4], u32> {
    let mut b = [0u16; ROWS as usize];
    for (y, r) in rows.iter().take(ROWS as usize).enumerate() { b[y] = r & 0x3ff; }
    let sts = states(piece);
    const XO: i32 = 4; const NX: i32 = 18; const YO: i32 = 4; const NY: i32 = 52;
    let idx = |r: usize, x: i32, fy: i32| (r as i32 * NX * NY + (x + XO) * NY + (fy + YO)) as usize;
    let mut dist = vec![u32::MAX; (4 * NX * NY) as usize];
    let sx = if piece == b'O' { 4 } else { 3 };
    let mut pq = BinaryHeap::new();
    dist[idx(0, sx, 22)] = 0;
    pq.push(Reverse((0u32, 0usize, sx, 22i32)));
    let mut out: HashMap<[u16; 4], u32> = HashMap::new();
    while let Some(Reverse((d, r, x, fy))) = pq.pop() {
        if d > dist[idx(r, x, fy)] { continue; }
        let st = &sts[r];
        let can_fall = legal(&b, st, x, fy - 1);
        if !can_fall {
            let mut cells = [0u16; 4];
            for (i, &(bx, by)) in st.iter().enumerate() { cells[i] = ((fy - by as i32) * W + x + bx as i32) as u16; }
            cells.sort_unstable();
            let e = out.entry(cells).or_insert(d);
            if d < *e { *e = d; }
        }
        let mut nb: Vec<((usize, i32, i32), u32)> = Vec::with_capacity(9);
        if can_fall { nb.push(((r, x, fy - 1), 0)); }
        for dx in [-1i32, 1] {
            if legal(&b, st, x + dx, fy) {
                nb.push(((r, x + dx, fy), 1));
                let mut nx = x + dx;
                while legal(&b, st, nx + dx, fy) { nx += dx; }
                if nx != x + dx { nb.push(((r, nx, fy), 1)); }
            }
        }
        for (amt, cost) in [(1usize, 1u32), (3, 1), (2, 2)] {
            if no180 && amt == 2 { continue; }
            let to = (r + amt) % 4;
            let ts = &sts[to];
            let n = if legal(&b, ts, x, fy) { Some((to, x, fy)) } else {
                kicks(piece, r, to).iter().map(|&(dx, dy)| (to, x + dx as i32, fy - dy as i32)).find(|&(_, nx, ny)| legal(&b, ts, nx, ny))
            };
            if let Some(n) = n { nb.push((n, cost)); }
        }
        for ((nr, nx, ny), c) in nb {
            let k = idx(nr, nx, ny);
            if d + c < dist[k] { dist[k] = d + c; pq.push(Reverse((d + c, nr, nx, ny))); }
        }
    }
    let reach = pc_solver_rs::engine_gen::reachable(rows, piece);
    if no180 {
        assert!(out.keys().all(|c| reach.contains(c)), "keys: a no-180 resting placement engine_gen::reachable does not have");
    } else {
        assert!(reach.len() == out.len() && reach.iter().all(|c| out.contains_key(c)), "keys: resting set differs from engine_gen::reachable");
    }
    out
}

/// The SDB rule: 1 when a filled cell of `rows` lies above one of `cells` in its column.
pub fn soft_drop(rows: &[u16], cells: &[u8; 4]) -> u32 {
    for &c in cells {
        let (x, y0) = (c as usize % 10, c as usize / 10);
        for y in y0 + 1..rows.len() {
            let k = (y * 10 + x) as u8;
            if rows[y] >> x & 1 == 1 && !cells.contains(&k) { return 1; }
        }
    }
    0
}
