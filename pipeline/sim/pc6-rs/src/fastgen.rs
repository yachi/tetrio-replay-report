//! Bitboard copy of pc-solver-rs `engine_gen::engine_placements_with(.., no180 = true)`: the same BFS over
//! (rotation, x, floor y) from the same spawn with the same moves and SRS+ kicks, and the same output list in the same
//! order (shape, then ay, then ax). Rows are tested as masks, the seen set is one u64 per (rotation, x), and the resting
//! states are written straight into a (shape, ay, ax) bitmap instead of a hash set. `FASTGEN_CHECK=1` compares every
//! call with the original.
use std::sync::OnceLock;

const W: i32 = 10;
const ROWS: i32 = 40;
const XO: i32 = 4;
const NX: usize = 18;
const YO: i32 = 4;

struct Rot { rm: [u16; 4], minbx: i32, maxbx: i32, maxby: i32, shape: usize, ndy: usize }
struct Piece { rots: [Rot; 4], nshapes: usize, sw: [usize; 4], sh: [usize; 4], kicks: [[&'static [(i8, i8)]; 4]; 4], sx: i32 }

fn states(p: u8) -> [[(i8, i8); 4]; 4] {
    match p {
        b'I' => [[(0, 1), (1, 1), (2, 1), (3, 1)], [(2, 0), (2, 1), (2, 2), (2, 3)], [(3, 2), (2, 2), (1, 2), (0, 2)], [(1, 3), (1, 2), (1, 1), (1, 0)]],
        b'O' => [[(0, 0), (1, 0), (0, 1), (1, 1)], [(1, 0), (1, 1), (0, 0), (0, 1)], [(1, 1), (0, 1), (1, 0), (0, 0)], [(0, 1), (0, 0), (1, 1), (1, 0)]],
        b'J' => [[(0, 0), (0, 1), (1, 1), (2, 1)], [(2, 0), (1, 0), (1, 1), (1, 2)], [(2, 2), (2, 1), (1, 1), (0, 1)], [(0, 2), (1, 2), (1, 1), (1, 0)]],
        b'L' => [[(2, 0), (0, 1), (1, 1), (2, 1)], [(2, 2), (1, 0), (1, 1), (1, 2)], [(0, 2), (2, 1), (1, 1), (0, 1)], [(0, 0), (1, 2), (1, 1), (1, 0)]],
        b'S' => [[(1, 0), (2, 0), (0, 1), (1, 1)], [(2, 1), (2, 2), (1, 0), (1, 1)], [(1, 2), (0, 2), (2, 1), (1, 1)], [(0, 1), (0, 0), (1, 2), (1, 1)]],
        b'Z' => [[(0, 0), (1, 0), (1, 1), (2, 1)], [(2, 0), (2, 1), (1, 1), (1, 2)], [(2, 2), (1, 2), (1, 1), (0, 1)], [(0, 2), (0, 1), (1, 1), (1, 0)]],
        b'T' => [[(1, 0), (0, 1), (1, 1), (2, 1)], [(2, 1), (1, 0), (1, 1), (1, 2)], [(1, 2), (2, 1), (1, 1), (0, 1)], [(0, 1), (1, 2), (1, 1), (1, 0)]],
        _ => panic!("fastgen: bad piece"),
    }
}
fn shapes(p: u8) -> &'static [[(u8, u8); 4]] {
    match p {
        b'I' => &[[(0, 0), (1, 0), (2, 0), (3, 0)], [(0, 0), (0, 1), (0, 2), (0, 3)]],
        b'O' => &[[(0, 0), (1, 0), (0, 1), (1, 1)]],
        b'T' => &[[(0, 0), (1, 0), (2, 0), (1, 1)], [(0, 0), (0, 1), (1, 1), (0, 2)], [(1, 0), (0, 1), (1, 1), (2, 1)], [(1, 0), (0, 1), (1, 1), (1, 2)]],
        b'S' => &[[(0, 0), (1, 0), (1, 1), (2, 1)], [(1, 0), (0, 1), (1, 1), (0, 2)]],
        b'Z' => &[[(1, 0), (2, 0), (0, 1), (1, 1)], [(0, 0), (0, 1), (1, 1), (1, 2)]],
        b'J' => &[[(0, 0), (1, 0), (2, 0), (0, 1)], [(0, 0), (0, 1), (0, 2), (1, 2)], [(2, 0), (0, 1), (1, 1), (2, 1)], [(0, 0), (1, 0), (1, 1), (1, 2)]],
        b'L' => &[[(0, 0), (1, 0), (2, 0), (2, 1)], [(0, 0), (1, 0), (0, 1), (0, 2)], [(0, 0), (0, 1), (1, 1), (2, 1)], [(1, 0), (1, 1), (0, 2), (1, 2)]],
        _ => panic!("fastgen: bad piece"),
    }
}
fn kicks(p: u8, from: usize, to: usize) -> &'static [(i8, i8)] {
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
    if p == b'I' { KI[from][to] } else { K[from][to] }
}

fn build(p: u8) -> Piece {
    let st = states(p);
    let shs = shapes(p);
    let mut sw = [0; 4];
    let mut sh = [0; 4];
    for (i, s) in shs.iter().enumerate() {
        sw[i] = s.iter().map(|c| c.0).max().unwrap() as usize + 1;
        sh[i] = s.iter().map(|c| c.1).max().unwrap() as usize + 1;
    }
    let rots: Vec<Rot> = (0..4).map(|r| {
        let s = &st[r];
        let minbx = s.iter().map(|c| c.0 as i32).min().unwrap();
        let maxbx = s.iter().map(|c| c.0 as i32).max().unwrap();
        let maxby = s.iter().map(|c| c.1 as i32).max().unwrap();
        let mut rm = [0u16; 4];
        for &(bx, by) in s { rm[by as usize] |= 1 << bx; }
        // normalised cells (board y up): x = bx - minbx, y = maxby - by
        let mut norm: Vec<(u8, u8)> = s.iter().map(|&(bx, by)| ((bx as i32 - minbx) as u8, (maxby - by as i32) as u8)).collect();
        norm.sort_by_key(|&(x, y)| (y, x));
        let shape = shs.iter().position(|t| { let mut t = t.to_vec(); t.sort_by_key(|&(x, y)| (y, x)); t == norm }).expect("rotation shape");
        let ndy = maxby as usize + 1;
        Rot { rm, minbx, maxbx, maxby, shape, ndy }
    }).collect();
    let mut kk: [[&'static [(i8, i8)]; 4]; 4] = [[&[]; 4]; 4];
    for f in 0..4 { for t in 0..4 { kk[f][t] = kicks(p, f, t); } }
    let rots: [Rot; 4] = rots.try_into().ok().unwrap();
    Piece { rots, nshapes: shs.len(), sw, sh, kicks: kk, sx: if p == b'I' { 3 } else if p == b'O' { 4 } else { 3 } }
}

fn piece(p: u8) -> &'static Piece {
    static T: OnceLock<Vec<Piece>> = OnceLock::new();
    let t = T.get_or_init(|| b"IOTSZJL".iter().map(|&c| build(c)).collect());
    let i = b"IOTSZJL".iter().position(|&c| c == p).expect("piece");
    &t[i]
}

#[inline]
fn legal(b: &[u16; 48], ro: &Rot, x: i32, fy: i32) -> bool {
    if x + ro.minbx < 0 || x + ro.maxbx >= W { return false; }
    if fy - ro.maxby < 0 || fy >= ROWS { return false; }
    let sh = x as u32; // x >= -minbx >= 0 here? minbx may be > 0, x may be negative
    let _ = sh;
    for by in 0..ro.ndy {
        let m = ro.rm[by];
        let mm = if x >= 0 { (m as u32) << x } else { (m as u32) >> (-x) };
        if b[(fy - by as i32) as usize] as u32 & mm != 0 { return false; }
    }
    true
}

/// the placements, as `engine_placements_with(rows, p, h, true)` returns them.
pub fn gen(rows: &[u16], p: u8, h: i32) -> Vec<[u8; 4]> {
    let pc = piece(p);
    let mut b = [0u16; 48];
    for (y, r) in rows.iter().take(ROWS as usize).enumerate() { b[y] = r & 0x3ff; }
    // seen[r][x+XO]: bit (fy+YO)
    let mut seen = [[0u64; NX]; 4];
    let mut q: [(u8, i8, i8); 4 * NX * 52] = [(0, 0, 0); 4 * NX * 52];
    let (mut qh, mut qt) = (0usize, 0usize);
    // Sky seeding: every state whose lowest cell is at or above the stack top `top` lies in empty space, and in an
    // empty 10-wide field every such state is reachable from the spawn. So all of them are marked seen, and only those
    // that can step out of the sky in one move (a rotation drops the lowest cell by at most 3 rows, a kick by at most
    // 2 more, a fall by 1) are queued. FASTGEN_CHECK compares the result with the original BFS.
    let top = (h.max(rows.len() as i32)).max(0);
    for r in 0..4 {
        let ro = &pc.rots[r];
        for x in -ro.minbx..(W - ro.maxbx) {
            let mut fy = top + ro.maxby;
            while fy < ROWS {
                seen[r][(x + XO) as usize] |= 1 << (fy + YO);
                if fy - ro.maxby < top + 6 { q[qt] = (r as u8, x as i8, fy as i8); qt += 1; }
                fy += 1;
            }
        }
    }
    let _ = pc.sx;
    // rest[shape][ay]: bit ax (only ay < 16 kept; frames are short)
    let mut rest = [[0u16; 48]; 4];
    while qh < qt {
        let (r, x, fy) = q[qh]; qh += 1;
        let (r, x, fy) = (r as usize, x as i32, fy as i32);
        let ro = &pc.rots[r];
        let can_fall = legal(&b, ro, x, fy - 1);
        if !can_fall {
            let ax = x + ro.minbx;
            let ay = fy - ro.maxby;
            rest[ro.shape][ay as usize] |= 1 << ax;
        }
        macro_rules! push { ($r:expr, $x:expr, $y:expr) => {{
            let (nr, nx, ny) = ($r, $x, $y);
            let s = &mut seen[nr][(nx + XO) as usize];
            let bit = 1u64 << (ny + YO);
            if *s & bit == 0 { *s |= bit; q[qt] = (nr as u8, nx as i8, ny as i8); qt += 1; }
        }}}
        if legal(&b, ro, x - 1, fy) { push!(r, x - 1, fy); }
        if legal(&b, ro, x + 1, fy) { push!(r, x + 1, fy); }
        if can_fall { push!(r, x, fy - 1); }
        for amt in [1usize, 3] {
            let to = (r + amt) % 4;
            let ts = &pc.rots[to];
            if legal(&b, ts, x, fy) { push!(to, x, fy); }
            else {
                for &(dx, dy) in pc.kicks[r][to] {
                    let (nx, ny) = (x + dx as i32, fy - dy as i32);
                    if legal(&b, ts, nx, ny) { push!(to, nx, ny); break; }
                }
            }
        }
    }
    let shs = shapes(p);
    let mut out = Vec::new();
    for si in 0..pc.nshapes {
        let (w, sh) = (pc.sw[si], pc.sh[si]);
        let mut ay = 0usize;
        while ay + sh <= h as usize {
            let m = rest[si][ay];
            if m != 0 {
                for ax in 0..=(W as usize - w) {
                    if m >> ax & 1 == 0 { continue; }
                    let mut key = [0u8; 4];
                    for (i, &(dx, dy)) in shs[si].iter().enumerate() { key[i] = ((ay + dy as usize) * 10 + ax + dx as usize) as u8; }
                    key.sort_unstable();
                    out.push(key);
                }
            }
            ay += 1;
        }
    }
    out
}

/// The same reachable set as `gen`, computed as a fixed point of bit-parallel moves: per rotation and floor row, one
/// mask of x. Shifts do left/right, a row sweep does the falls, and a rotation tries the unrotated spot then each kick
/// in order, a source leaving the kick list at the first legal target (as the BFS's `break`). The closure of the same
/// deterministic moves from the same seeds is the same set, so the output is `gen`'s list.
pub fn gen2(rows: &[u16], p: u8, h: i32) -> Vec<[u8; 4]> {
    const NR: usize = 48;
    const XM: u32 = (1 << NX) - 1;
    let pc = piece(p);
    // wb[y]: occupied columns at bit (col + XO), walls set; rows below 0 are full
    let mut wb = [0u32; NR + 8];
    let wall: u32 = !(0x3ffu32 << XO);
    for y in 0..NR + 8 {
        let yy = y as i32 - 4; // wb index = y + 4
        wb[y] = if yy < 0 { u32::MAX } else if (yy as usize) < rows.len() && yy < ROWS { wall | ((rows[yy as usize] as u32 & 0x3ff) << XO) } else { wall };
    }
    let top = (h.max(rows.len() as i32)).max(0);
    let hi = (top + 6 + 3).min(ROWS); // rows fy < hi are processed; above them every legal state is seeded
    let lim = (hi + 3).min(ROWS); // a kick reaches at most 2 rows up, so free/seeds past this are never read
    // free[r][fy]: legal x (bit x + XO)
    let mut free = [[0u32; NR]; 4];
    for r in 0..4 {
        let ro = &pc.rots[r];
        let mut efree = u32::MAX; // free value of a row whose piece rows are all above the stack
        for fy in 0..lim {
            if fy - ro.maxby < 0 { continue; }
            if fy - ro.maxby >= rows.len() as i32 && efree != u32::MAX { free[r][fy as usize] = efree; continue; }
            let mut blk = 0u32;
            for by in 0..ro.ndy {
                let row = wb[(fy - by as i32 + 4) as usize];
                let mut m = ro.rm[by]; let mut bx = 0;
                while m != 0 { if m & 1 != 0 { blk |= row >> bx; } m >>= 1; bx += 1; }
            }
            free[r][fy as usize] = !blk & XM;
            if fy - ro.maxby >= rows.len() as i32 { efree = !blk & XM; }
        }
    }
    let mut rs = [[0u32; NR]; 4];
    for r in 0..4 {
        let ro = &pc.rots[r];
        for fy in (top + ro.maxby).max(0)..lim { rs[r][fy as usize] = free[r][fy as usize]; }
    }
    let sh = |v: u32, dx: i32| -> u32 { if dx >= 0 { (v << dx) & XM } else { v >> (-dx) } };
    // shortcut: straight drops from the seeded rows; if every resting candidate inside the h rows is
    // reached that way, the fixpoint can add no resting state there (resting states are candidates).
    let mut need = false;
    for r in 0..4 {
        let ro = &pc.rots[r];
        let mut d = 0u32;
        for fy in (0..lim).rev() { let f = free[r][fy as usize]; d = rs[r][fy as usize] | (f & d); if fy < hi { rs[r][fy as usize] = d; } }
        for fy in ro.maxby.max(0)..h.min(hi) {
            let below = if fy >= 1 { free[r][(fy - 1) as usize] } else { 0 };
            if free[r][fy as usize] & !below & !rs[r][fy as usize] != 0 { need = true; break; }
        }
        if need { break; }
    }
    if need { loop {
        let mut changed = false;
        for r in 0..4 {
            // left/right closure, then falls (top-down), repeated until the rotation is closed
            loop {
                let mut c2 = false;
                for fy in 0..hi as usize {
                    let f = free[r][fy]; let mut v = rs[r][fy];
                    if v == 0 { continue; }
                    loop { let n = v | (((v << 1) | (v >> 1)) & f); if n == v { break; } v = n; }
                    if v != rs[r][fy] { rs[r][fy] = v; c2 = true; }
                }
                for fy in (1..(hi as usize + 1).min(ROWS as usize)).rev() {
                    let d = rs[r][fy] & free[r][fy - 1];
                    if d & !rs[r][fy - 1] != 0 { rs[r][fy - 1] |= d; c2 = true; }
                }
                if !c2 { break; }
                changed = true;
            }
        }
        for r in 0..4 {
            for amt in [1usize, 3] {
                let to = (r + amt) % 4;
                for fy in 0..hi {
                    let s = rs[r][fy as usize];
                    if s == 0 { continue; }
                    let direct = s & free[to][fy as usize];
                    if direct & !rs[to][fy as usize] != 0 { rs[to][fy as usize] |= direct; changed = true; }
                    let mut rem = s & !free[to][fy as usize];
                    for &(dx, dy) in pc.kicks[r][to] {
                        if rem == 0 { break; }
                        let ny = fy - dy as i32;
                        if ny < 0 || ny >= lim { continue; }
                        let fr = free[to][ny as usize];
                        let ok = rem & sh(fr, -(dx as i32));
                        if ok != 0 {
                            let t = sh(ok, dx as i32);
                            if t & !rs[to][ny as usize] != 0 { rs[to][ny as usize] |= t; changed = true; }
                            rem &= !ok;
                        }
                    }
                }
            }
        }
        if !changed { break; }
    } }
    let mut rest = [[0u16; 48]; 4];
    for r in 0..4 {
        let ro = &pc.rots[r];
        for fy in 0..hi.max(0) {
            let below = if fy >= 1 { free[r][(fy - 1) as usize] } else { 0 };
            let st = rs[r][fy as usize] & !below;
            if st == 0 { continue; }
            let ay = fy - ro.maxby;
            if ay < 0 { continue; }
            let sft = XO - ro.minbx; // ax = j - XO + minbx
            let m = if sft >= 0 { st >> sft } else { st << (-sft) };
            rest[ro.shape][ay as usize] |= m as u16;
        }
    }
    let shs = shapes(p);
    let mut out = Vec::new();
    for si in 0..pc.nshapes {
        let (w, shh) = (pc.sw[si], pc.sh[si]);
        let mut ay = 0usize;
        while ay + shh <= h as usize {
            let m = rest[si][ay];
            if m != 0 {
                for ax in 0..=(W as usize - w) {
                    if m >> ax & 1 == 0 { continue; }
                    let mut key = [0u8; 4];
                    for (i, &(dx, dy)) in shs[si].iter().enumerate() { key[i] = ((ay + dy as usize) * 10 + ax + dx as usize) as u8; }
                    key.sort_unstable();
                    out.push(key);
                }
            }
            ay += 1;
        }
    }
    out
}
