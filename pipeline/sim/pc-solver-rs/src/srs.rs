//! The SRS+ movegen of pc-solver.ts `placements`, ported exactly from the vendored
//! `vendor/core/srs.ts` (tryMove / tryRotate / getPieceCells) with `setKickset('SRS+')`.
//!
//! Board convention matches the TS: a 40-row board, row 0 at the TOP, `+dy` = down. Mask row `y`
//! (y-up, bit x = column x) sits at board row `39 - y`. Output cells are `y*10 + x`, sorted, in the
//! order each distinct cell set was FIRST found by the BFS (the DFS returns the first plan it finds,
//! so this order is part of the answer).

pub const W: i32 = 10;
pub const BROWS: i32 = 40;

/// Piece index: I T O S Z L J (vendor/core/types.ts ALL_PIECE_TYPES order). 0xFF = none.
pub const PIECES: &[u8; 7] = b"ITOSZLJ";

pub fn piece_index(c: u8) -> Option<usize> {
    PIECES.iter().position(|&p| p == c)
}

/// vendor/core/pieces.ts PIECE_DEFINITIONS, [col, row] offsets, (0,0) top-left of the box.
const CELLS: [[[(i8, i8); 4]; 4]; 7] = [
    // I
    [[(0, 1), (1, 1), (2, 1), (3, 1)], [(2, 0), (2, 1), (2, 2), (2, 3)], [(0, 2), (1, 2), (2, 2), (3, 2)], [(1, 0), (1, 1), (1, 2), (1, 3)]],
    // T
    [[(1, 0), (0, 1), (1, 1), (2, 1)], [(1, 0), (1, 1), (2, 1), (1, 2)], [(0, 1), (1, 1), (2, 1), (1, 2)], [(1, 0), (0, 1), (1, 1), (1, 2)]],
    // O
    [[(1, 0), (2, 0), (1, 1), (2, 1)], [(1, 0), (2, 0), (1, 1), (2, 1)], [(1, 0), (2, 0), (1, 1), (2, 1)], [(1, 0), (2, 0), (1, 1), (2, 1)]],
    // S
    [[(1, 0), (2, 0), (0, 1), (1, 1)], [(1, 0), (1, 1), (2, 1), (2, 2)], [(1, 1), (2, 1), (0, 2), (1, 2)], [(0, 0), (0, 1), (1, 1), (1, 2)]],
    // Z
    [[(0, 0), (1, 0), (1, 1), (2, 1)], [(2, 0), (1, 1), (2, 1), (1, 2)], [(0, 1), (1, 1), (1, 2), (2, 2)], [(1, 0), (0, 1), (1, 1), (0, 2)]],
    // L
    [[(2, 0), (0, 1), (1, 1), (2, 1)], [(1, 0), (1, 1), (1, 2), (2, 2)], [(0, 1), (1, 1), (2, 1), (0, 2)], [(0, 0), (1, 0), (1, 1), (1, 2)]],
    // J
    [[(0, 0), (0, 1), (1, 1), (2, 1)], [(1, 0), (2, 0), (1, 1), (1, 2)], [(0, 1), (1, 1), (2, 1), (2, 2)], [(1, 0), (1, 1), (0, 2), (1, 2)]],
];

type Kicks = [[(i8, i8); 5]; 8];
// Index of a kick key: from*2 + (dir==+1 ? 0 : 1); i.e. 0->1, 0->3, 1->2, 1->0, 2->3, 2->1, 3->0, 3->2.
const fn ki(from: usize, cw: bool) -> usize { from * 2 + if cw { 0 } else { 1 } }

// JLSZT_KICKS
const JLSZT: Kicks = {
    let mut k = [[(0i8, 0i8); 5]; 8];
    k[ki(0, true)] = [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)];   // 0->1
    k[ki(1, false)] = [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)];    // 1->0
    k[ki(1, true)] = [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)];     // 1->2
    k[ki(2, false)] = [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)];  // 2->1
    k[ki(2, true)] = [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)];      // 2->3
    k[ki(3, false)] = [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)]; // 3->2
    k[ki(3, true)] = [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)];  // 3->0
    k[ki(0, false)] = [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)];     // 0->3
    k
};

// I_KICKS_PLUS (TETR.IO SRS+)
const IPLUS: Kicks = {
    let mut k = [[(0i8, 0i8); 5]; 8];
    k[ki(0, true)] = [(0, 0), (1, 0), (-2, 0), (-2, 1), (1, -2)];    // 0->1
    k[ki(1, false)] = [(0, 0), (-1, 0), (2, 0), (-1, 2), (2, -1)];   // 1->0
    k[ki(1, true)] = [(0, 0), (-1, 0), (2, 0), (-1, -2), (2, 1)];    // 1->2
    k[ki(2, false)] = [(0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)];   // 2->1
    k[ki(2, true)] = [(0, 0), (2, 0), (-1, 0), (2, -1), (-1, 2)];    // 2->3
    k[ki(3, false)] = [(0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)];   // 3->2
    k[ki(3, true)] = [(0, 0), (1, 0), (-2, 0), (1, 2), (-2, -1)];    // 3->0
    k[ki(0, false)] = [(0, 0), (-1, 0), (2, 0), (2, 1), (-1, -2)];   // 0->3
    k
};

/// Board: row r (0 = top) as a 10-bit mask; rows outside [0, 40) handled by `valid`.
struct Board { b: [u16; BROWS as usize] }

impl Board {
    #[inline]
    fn valid(&self, t: usize, rot: usize, col: i32, row: i32) -> bool {
        for &(dc, dr) in &CELLS[t][rot] {
            let c = col + dc as i32;
            let r = row + dr as i32;
            if c < 0 || c >= W { return false; }
            if r >= BROWS { return false; }
            if r < 0 { continue; }
            if self.b[r as usize] >> c & 1 != 0 { return false; }
        }
        true
    }
}

#[derive(Clone, Copy)]
struct P { rot: u8, col: i8, row: i8 }

// seen index: rot (4) x col+4 (16) x row+8 (56)
const SC: usize = 16;
const SR: usize = 56;
#[inline]
fn sidx(p: P) -> usize { (p.rot as usize * SC + (p.col as i32 + 4) as usize) * SR + (p.row as i32 + 8) as usize }

/// The reference BFS, kept to hold `srs_placements` equal to it (tests).
pub fn srs_placements_ref(rows: &[u16], piece: usize, h: i32) -> Vec<[u8; 4]> {
    let mut board = Board { b: [0; BROWS as usize] };
    for (y, &m) in rows.iter().enumerate() {
        if (y as i32) < BROWS { board.b[(BROWS - 1 - y as i32) as usize] = m & 0x3ff; }
    }
    let start = P { rot: 0, col: 3, row: (BROWS - 1 - (h + 4) - 3) as i8 };
    let mut seen = vec![false; 4 * SC * SR];
    let mut q: Vec<P> = Vec::with_capacity(256);
    let mut out: Vec<[u8; 4]> = Vec::new();
    let mut outk: Vec<u32> = Vec::new();
    seen[sidx(start)] = true;
    q.push(start);
    let kicks: &Kicks = if piece == 0 { &IPLUS } else { &JLSZT };
    let mut i = 0;
    while i < q.len() {
        let p = q[i];
        i += 1;
        let (rot, col, row) = (p.rot as usize, p.col as i32, p.row as i32);
        let down = board.valid(piece, rot, col, row + 1);
        if !down {
            let mut cells = [0u8; 4];
            let mut all = true;
            for (j, &(dc, dr)) in CELLS[piece][rot].iter().enumerate() {
                let y = BROWS - 1 - (row + dr as i32);
                let v = y * W + col + dc as i32;
                // Math.floor(c / W) < H; c may be negative only when y < 0, impossible (row < 40).
                if y >= h { all = false; }
                cells[j] = v as u8;
            }
            if all {
                cells.sort_unstable();
                let k = (cells[0] as u32) | (cells[1] as u32) << 8 | (cells[2] as u32) << 16 | (cells[3] as u32) << 24;
                if !outk.contains(&k) { outk.push(k); out.push(cells); }
            }
        }
        // neighbours in TS order: left, right, down, CW, CCW
        let mut nb: [Option<P>; 5] = [None; 5];
        if board.valid(piece, rot, col - 1, row) { nb[0] = Some(P { rot: p.rot, col: (col - 1) as i8, row: p.row }); }
        if board.valid(piece, rot, col + 1, row) { nb[1] = Some(P { rot: p.rot, col: (col + 1) as i8, row: p.row }); }
        if down { nb[2] = Some(P { rot: p.rot, col: p.col, row: (row + 1) as i8 }); }
        for (slot, cw) in [(3usize, true), (4usize, false)] {
            let nr = if cw { (rot + 1) % 4 } else { (rot + 3) % 4 };
            let ks = if piece == 2 { &[(0i8, 0i8)][..] } else { &kicks[ki(rot, cw)][..] };
            for &(dx, dy) in ks {
                let (c2, r2) = (col + dx as i32, row + dy as i32);
                if board.valid(piece, nr, c2, r2) {
                    nb[slot] = Some(P { rot: nr as u8, col: c2 as i8, row: r2 as i8 });
                    break;
                }
            }
        }
        for n in nb.into_iter().flatten() {
            if BROWS - 1 - n.row as i32 > h + 8 { continue; }
            let s = sidx(n);
            if seen[s] { continue; }
            seen[s] = true;
            q.push(n);
        }
    }
    out
}

/// Per-call collision table: `m[rot][row]` holds bit `col + 4` set iff the piece fits at
/// (rot, col, row). Built from each cell's blocked columns (`ext >> dc`), so `fits` answers
/// exactly what `Board::valid` answers, for rows 0..=41 (the BFS never leaves them).
struct Fit { m: [[u32; 42]; 4] }
const WALLS: u32 = !(0x3ffu32 << 4);
impl Fit {
    fn new(board: &Board, piece: usize) -> Fit {
        let mut m = [[0u32; 42]; 4];
        for rot in 0..4 {
            for row in 0..42i32 {
                let mut blocked = 0u32;
                for &(dc, dr) in &CELLS[piece][rot] {
                    let r = row + dr as i32;
                    let ext = if r >= BROWS { u32::MAX } else { WALLS | (board.b[r as usize] as u32) << 4 };
                    blocked |= ext >> dc;
                }
                m[rot][row as usize] = !blocked;
            }
        }
        Fit { m }
    }
    #[inline]
    fn fits(&self, board: &Board, piece: usize, rot: usize, col: i32, row: i32) -> bool {
        let c = col + 4;
        if (0..42).contains(&row) && (0..28).contains(&c) { return self.m[rot][row as usize] >> c & 1 != 0; }
        board.valid(piece, rot, col, row)
    }
}

/// pc-solver.ts `placements` (the SRS branch), cells as `y*10+x` sorted ascending. The same BFS
/// as `srs_placements_ref`, state for state and in the same order, with the collision test read
/// from a table and the seen set as bits; `srs_fast_equals_ref` holds the two equal.
pub fn srs_placements(rows: &[u16], piece: usize, h: i32) -> Vec<[u8; 4]> {
    let mut board = Board { b: [0; BROWS as usize] };
    for (y, &m) in rows.iter().enumerate() {
        if (y as i32) < BROWS { board.b[(BROWS - 1 - y as i32) as usize] = m & 0x3ff; }
    }
    let fit = Fit::new(&board, piece);
    let v = |rot: usize, col: i32, row: i32| fit.fits(&board, piece, rot, col, row);
    let start = P { rot: 0, col: 3, row: (BROWS - 1 - (h + 4) - 3) as i8 };
    let mut seen = [0u64; (4 * SC * SR + 63) / 64];
    let mut q: Vec<P> = Vec::with_capacity(256);
    let mut out: Vec<[u8; 4]> = Vec::new();
    let mut outk: Vec<u32> = Vec::new();
    let s0 = sidx(start); seen[s0 >> 6] |= 1 << (s0 & 63);
    q.push(start);
    let kicks: &Kicks = if piece == 0 { &IPLUS } else { &JLSZT };
    let mut i = 0;
    while i < q.len() {
        let p = q[i];
        i += 1;
        let (rot, col, row) = (p.rot as usize, p.col as i32, p.row as i32);
        let down = v(rot, col, row + 1);
        if !down {
            let mut cells = [0u8; 4];
            let mut all = true;
            for (j, &(dc, dr)) in CELLS[piece][rot].iter().enumerate() {
                let y = BROWS - 1 - (row + dr as i32);
                let vv = y * W + col + dc as i32;
                if y >= h { all = false; }
                cells[j] = vv as u8;
            }
            if all {
                cells.sort_unstable();
                let k = (cells[0] as u32) | (cells[1] as u32) << 8 | (cells[2] as u32) << 16 | (cells[3] as u32) << 24;
                if !outk.contains(&k) { outk.push(k); out.push(cells); }
            }
        }
        let mut nb: [Option<P>; 5] = [None; 5];
        if v(rot, col - 1, row) { nb[0] = Some(P { rot: p.rot, col: (col - 1) as i8, row: p.row }); }
        if v(rot, col + 1, row) { nb[1] = Some(P { rot: p.rot, col: (col + 1) as i8, row: p.row }); }
        if down { nb[2] = Some(P { rot: p.rot, col: p.col, row: (row + 1) as i8 }); }
        for (slot, cw) in [(3usize, true), (4usize, false)] {
            let nr = if cw { (rot + 1) % 4 } else { (rot + 3) % 4 };
            let ks = if piece == 2 { &[(0i8, 0i8)][..] } else { &kicks[ki(rot, cw)][..] };
            for &(dx, dy) in ks {
                let (c2, r2) = (col + dx as i32, row + dy as i32);
                if v(nr, c2, r2) {
                    nb[slot] = Some(P { rot: nr as u8, col: c2 as i8, row: r2 as i8 });
                    break;
                }
            }
        }
        for n in nb.into_iter().flatten() {
            if BROWS - 1 - n.row as i32 > h + 8 { continue; }
            let s = sidx(n);
            if seen[s >> 6] >> (s & 63) & 1 != 0 { continue; }
            seen[s >> 6] |= 1 << (s & 63);
            q.push(n);
        }
    }
    out
}

#[cfg(test)]
mod fast_eq {
    use super::*;
    #[test]
    fn srs_fast_equals_ref() {
        let mut x: u64 = 0x9E37_79B9_7F4A_7C15;
        let mut rnd = || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
        let mut n = 0;
        for _ in 0..40000 {
            let h = 1 + (rnd() % 8) as i32;
            let dens = rnd() % 10;
            let mut rows: Vec<u16> = (0..h).map(|_| { let mut m = 0u16; for c in 0..10 { if rnd() % 10 < dens { m |= 1 << c; } } if m == 0x3ff { m &= !(1 << (rnd() % 10)); } m }).collect();
            while rows.last() == Some(&0) { rows.pop(); }
            for piece in 0..7 {
                assert_eq!(srs_placements(&rows, piece, h), srs_placements_ref(&rows, piece, h), "rows {rows:?} h {h} piece {piece}");
                n += 1;
            }
        }
        eprintln!("srs fast == ref on {n} (board, piece) pairs");
    }
}

/// Bit-parallel SRS movegen: the same reachable set as `srs_placements_ref` (moves, kicks tried in
/// order with the first that fits taken, the `h + 8` height cap), one u64 of box rows per
/// (rotation, column), closed by a worklist. Output sorted ascending.
/// On a board with no overhang (every column's filled cells are a run from the floor) every
/// resting position is the hard drop of its rotation and column, and every rotation and column is
/// reachable in the open sky, so the placements are the hard drops. Same set as the SRS search
/// (`hard_drop_equals_ref`), sorted and deduped the same way.
fn hard_drops(rows: &[u16], piece: usize, h: i32) -> Vec<[u8; 4]> {
    let mut ht = [0i32; W as usize];
    for (y, &m) in rows.iter().enumerate() { let mut mm = m & 0x3ff; while mm != 0 { ht[mm.trailing_zeros() as usize] = y as i32 + 1; mm &= mm - 1; } }
    let mut out: Vec<[u8; 4]> = Vec::with_capacity(40);
    let nrot = if piece == 2 { 1 } else { 4 };
    for rot in 0..nrot {
        let cs = &CELLS[piece][rot];
        let maxdr = cs.iter().map(|&(_, dr)| dr as i32).max().unwrap();
        let (mindc, maxdc) = (cs.iter().map(|&(dc, _)| dc as i32).min().unwrap(), cs.iter().map(|&(dc, _)| dc as i32).max().unwrap());
        for col in -mindc..W - maxdc {
            let mut base = 0;
            for &(dc, dr) in cs { base = base.max(ht[(col + dc as i32) as usize] - (maxdr - dr as i32)); }
            if base + maxdr - cs.iter().map(|&(_, dr)| dr as i32).min().unwrap() >= h { continue; }
            let mut cells = [0u8; 4];
            for (j, &(dc, dr)) in cs.iter().enumerate() { cells[j] = ((base + maxdr - dr as i32) * W + col + dc as i32) as u8; }
            cells.sort_unstable();
            out.push(cells);
        }
    }
    out.sort_unstable();
    out.dedup();
    out
}

pub fn srs_placements_bits(rows: &[u16], piece: usize, h: i32) -> Vec<[u8; 4]> {
    if rows.windows(2).all(|w| w[1] & !w[0] & 0x3ff == 0) { return hard_drops(rows, piece, h); }
    const NC: usize = 16; // col + 4, cols -4..=11
    // blocked[x + 4]: bit r = board row r occupied at column x; rows >= 40 and columns off the board blocked
    let mut colm = [u64::MAX; NC + 4];
    let below = !((1u64 << BROWS) - 1);
    for x in 0..W as usize { colm[x + 4] = below; }
    for (y, &m) in rows.iter().enumerate() {
        if (y as i32) >= BROWS { continue; }
        let r = (BROWS - 1 - y as i32) as u32;
        let mut mm = m & 0x3ff;
        while mm != 0 { let x = mm.trailing_zeros() as usize; mm &= mm - 1; colm[x + 4] |= 1 << r; }
    }
    let cap: u64 = !0u64 << (31 - h).max(0); // rows >= 31 - h
    let mut f = [[0u64; NC]; 4];
    let mut a = [[0u64; NC]; 4];
    for rot in 0..4 {
        for c in 0..NC {
            let mut b = 0u64;
            for &(dc, dr) in &CELLS[piece][rot] { b |= colm[c + dc as usize] >> dr; }
            f[rot][c] = !b;
            a[rot][c] = !b & cap;
        }
    }
    let mut r = [[0u64; NC]; 4];
    let start_row = BROWS - 1 - (h + 4) - 3;
    r[0][7] = 1 << start_row;
    let mut dirty: u64 = 1 << 7;
    let kicks: &Kicks = if piece == 0 { &IPLUS } else { &JLSZT };
    while dirty != 0 {
        let i = dirty.trailing_zeros() as usize; dirty &= dirty - 1;
        let (rot, c) = (i / NC, i % NC);
        let av = a[rot][c];
        let mut s = r[rot][c];
        s = (av & (av.wrapping_add(s & av) ^ av)) | s;
        r[rot][c] = s;
        for nc in [c.wrapping_sub(1), c + 1] {
            if nc >= NC { continue; }
            let n = s & a[rot][nc];
            if n & !r[rot][nc] != 0 { r[rot][nc] |= n; dirty |= 1 << (rot * NC + nc); }
        }
        for cw in [true, false] {
            let nr = if cw { (rot + 1) % 4 } else { (rot + 3) % 4 };
            let ks: &[(i8, i8)] = if piece == 2 { &[(0, 0)] } else { &kicks[ki(rot, cw)] };
            let mut rem = s;
            for &(dx, dy) in ks {
                if rem == 0 { break; }
                let tc = c as i32 + dx as i32;
                if !(0..NC as i32).contains(&tc) { continue; }
                let tc = tc as usize;
                let ft = f[nr][tc];
                let fsh = if dy >= 0 { ft >> dy } else { ft << -dy };
                let hits = rem & fsh;
                rem &= !hits;
                let t = (if dy >= 0 { hits << dy } else { hits >> -dy }) & cap;
                if t & !r[nr][tc] != 0 { r[nr][tc] |= t; dirty |= 1 << (nr * NC + tc); }
            }
        }
    }
    let mut out: Vec<[u8; 4]> = Vec::new();
    for rot in 0..4 {
        let mindr = CELLS[piece][rot].iter().map(|&(_, dr)| dr as i32).min().unwrap();
        let lo = 39 - h - mindr + 1; // r > 39 - h - mindr
        let okrows = if lo <= 0 { u64::MAX } else if lo >= 64 { 0 } else { !0u64 << lo };
        for c in 0..NC {
            let mut rest = r[rot][c] & !(f[rot][c] >> 1) & okrows;
            while rest != 0 {
                let row = rest.trailing_zeros() as i32; rest &= rest - 1;
                let col = c as i32 - 4;
                let mut cells = [0u8; 4];
                for (j, &(dc, dr)) in CELLS[piece][rot].iter().enumerate() {
                    cells[j] = ((BROWS - 1 - (row + dr as i32)) * W + col + dc as i32) as u8;
                }
                cells.sort_unstable();
                out.push(cells);
            }
        }
    }
    out.sort_unstable();
    out.dedup();
    out
}

#[cfg(test)]
mod hard_drop_eq {
    use super::*;
    #[test]
    fn hard_drop_equals_ref() {
        let mut x: u64 = 0x0DDB_A11C_0FFE_E123;
        let mut rnd = || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
        let mut n = 0;
        for _ in 0..40000 {
            let h = 1 + (rnd() % 12) as i32;
            let mut ht = [0u32; 10];
            for c in 0..10 { ht[c] = (rnd() % (h as u64 + 1)) as u32; }
            let top = *ht.iter().max().unwrap();
            let mut rows: Vec<u16> = (0..top).map(|y| { let mut m = 0u16; for c in 0..10 { if ht[c] > y { m |= 1 << c; } } m }).collect();
            // a full row is legal input for neither; drop one cell's column back to y
            for y in 0..rows.len() { if rows[y] == 0x3ff { let c = (rnd() % 10) as usize; for yy in y..rows.len() { rows[yy] &= !(1 << c); } } }
            while rows.last() == Some(&0) { rows.pop(); }
            assert!(rows.windows(2).all(|w| w[1] & !w[0] == 0));
            for piece in 0..7 {
                let mut a = srs_placements_ref(&rows, piece, h);
                a.sort_unstable();
                assert_eq!(hard_drops(&rows, piece, h), a, "rows {rows:?} h {h} piece {piece}");
                n += 1;
            }
        }
        eprintln!("hard drops == sorted ref on {n} overhang-free (board, piece) pairs");
    }
}

#[cfg(test)]
mod bits_eq {
    use super::*;
    #[test]
    fn srs_bits_equals_ref_as_set() {
        let mut x: u64 = 0x1234_5678_9ABC_DEF1;
        let mut rnd = || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
        let mut n = 0;
        for _ in 0..60000 {
            let h = 1 + (rnd() % 15) as i32;
            let dens = rnd() % 10;
            let hh = (rnd() % (h as u64 + 1)) as i32;
            let mut rows: Vec<u16> = (0..hh).map(|_| { let mut m = 0u16; for c in 0..10 { if rnd() % 10 < dens { m |= 1 << c; } } if m == 0x3ff { m &= !(1 << (rnd() % 10)); } m }).collect();
            while rows.last() == Some(&0) { rows.pop(); }
            for piece in 0..7 {
                let mut a = srs_placements_ref(&rows, piece, h);
                a.sort_unstable();
                assert_eq!(srs_placements_bits(&rows, piece, h), a, "rows {rows:?} h {h} piece {piece}");
                n += 1;
            }
        }
        eprintln!("srs bits == sorted ref on {n} (board, piece) pairs");
    }
}

/// Normalised 4x4 shape masks of every rotation of `piece` (bit (y*4 + x), y up from the lowest
/// cell, x right from the leftmost). Used by the solver's last-piece shortcut: with exactly four
/// empty cells left, a piece whose masks do not include theirs cannot place at all.
pub fn shape_mask(cells: &[(i32, i32); 4]) -> u16 {
    let mx = cells.iter().map(|c| c.0).min().unwrap();
    let my = cells.iter().map(|c| c.1).min().unwrap();
    let mut m = 0u16;
    for &(x, y) in cells {
        let (dx, dy) = (x - mx, y - my);
        if dx > 3 || dy > 3 { return 0xFFFF; }
        m |= 1 << (dy * 4 + dx);
    }
    m
}

pub fn piece_shape_masks(piece: usize) -> [u16; 4] {
    let mut out = [0u16; 4];
    for r in 0..4 {
        let c = CELLS[piece][r];
        let cs = [(c[0].0 as i32, -(c[0].1 as i32)), (c[1].0 as i32, -(c[1].1 as i32)), (c[2].0 as i32, -(c[2].1 as i32)), (c[3].0 as i32, -(c[3].1 as i32))];
        out[r] = shape_mask(&cs);
    }
    out
}

#[cfg(test)]
mod shape_mask_tests {
    use super::*;
    /// Every placement the movegen finds on an empty 4-row frame has a shape among its piece's masks,
    /// so the solver's four-empty-cells shortcut never skips a piece that has a placement.
    #[test]
    fn placement_shapes_are_piece_masks() {
        for p in 0..7 {
            let masks = piece_shape_masks(p);
            for h in 2..=4 {
                let rows = vec![0u16; h as usize];
                let list = srs_placements_bits(&rows, p, h);
                assert!(!list.is_empty());
                for cells in list {
                    let cs: Vec<(i32, i32)> = cells.iter().map(|&c| ((c as i32) % 10, (c as i32) / 10)).collect();
                    let m = shape_mask(&[cs[0], cs[1], cs[2], cs[3]]);
                    assert!(masks.contains(&m), "piece {} cells {:?}", PIECES[p] as char, cells);
                }
            }
        }
    }
}
