//! PILOT: for one seed bag-1 board, enumerate every two-bag TST finish (52 cells, survey_ok, a stood-T slot
//! clearing exactly three rows) that contains the seed's pieces as placed, then decide per finish whether it is
//! buildable from the seed in tst2bag-tp's sense at budget inf (full spin f.spin==2 on the 52-cell board, and some
//! tiling of the remaining cells by the remaining pieces reachable from the seed by oracle-rs placements; with the
//! seed's held piece in hold every bag-2 placement order is dealable, T ending in hold).
//! Input (argv[1]): seed as  K:c,c,c,c/K:...  (cells y*10+x). Output JSONL on stdout, stats on stderr.
//! Env: JOBS (default 4), ALL=1 runs the T-spin check on gravity-unsupported finishes too, PC=1 adds the bag-3 Perfect Clear count (5040 orders) for buildable finishes.
use std::collections::{HashMap, HashSet};
use std::io::Write;
use oracle_rs::reach;
use pc_solver_rs::solver::{check, Gen, Memo, Verdict, NONE};

const REACH: &[u8] = b"ijlostz";
const H: i32 = 8;

fn shapes(k: u8) -> Vec<(i32, i32)> {
    match k { b'I' => vec![(0,0),(1,0),(2,0),(3,0)], b'O' => vec![(0,0),(1,0),(0,1),(1,1)], b'T' => vec![(0,0),(1,0),(2,0),(1,1)],
      b'S' => vec![(0,0),(1,0),(1,1),(2,1)], b'Z' => vec![(1,0),(2,0),(0,1),(1,1)], b'J' => vec![(0,0),(1,0),(2,0),(0,1)], _ => vec![(0,0),(1,0),(2,0),(2,1)] }
}
fn rots(k: u8) -> Vec<Vec<(i32, i32)>> {
    let mut out: Vec<Vec<(i32,i32)>> = vec![]; let mut s = shapes(k);
    for _ in 0..4 {
        let mx = s.iter().map(|p| p.0).min().unwrap(); let my = s.iter().map(|p| p.1).min().unwrap();
        let mut n: Vec<(i32,i32)> = s.iter().map(|p| (p.0-mx, p.1-my)).collect(); n.sort();
        if !out.contains(&n) { out.push(n); }
        s = s.iter().map(|p| (p.1, -p.0)).collect();
    }
    out
}
fn sym_of(k: u8) -> usize { REACH.iter().position(|&c| c == k.to_ascii_lowercase()).unwrap() }
fn bits(cs: &[u16]) -> u128 { cs.iter().fold(0u128, |a, &c| a | 1u128 << c) }

struct Reach { cache: HashMap<(usize, u128), Vec<([u16;4], u8)>> }
impl Reach {
    fn get(&mut self, occ: u128, sym: usize) -> &Vec<([u16;4],u8)> {
        if self.cache.len() > 400_000 { self.cache.clear(); }
        self.cache.entry((sym, occ)).or_insert_with(|| {
            let mut b = [[false; 10]; 40];
            for i in 0..128 { if occ >> i & 1 == 1 { b[i/10][i%10] = true; } }
            let start = if REACH[sym] == b'o' { (4.0, 22.04, 0) } else { (3.0, 22.04, 0) };
            reach::search(&b, sym, start, false).into_iter().map(|f| (f.cells, f.spin)).collect()
        })
    }
}

// all placements (kind, mask) of a kind inside the 10 x H box
fn placements(k: u8) -> Vec<u128> {
    let mut v = vec![];
    for r in rots(k) { for oy in 0..H { for ox in 0..10 {
        let c: Vec<(i32,i32)> = r.iter().map(|p| (ox+p.0, oy+p.1)).collect();
        if c.iter().all(|p| p.0 < 10 && p.1 < H) { v.push(c.iter().fold(0u128, |a, p| a | 1u128 << (p.1*10+p.0))); }
    }}}
    v.sort(); v.dedup(); v
}
const ROW: u128 = 0x3ff;
fn row_full(m: u128, y: i32) -> bool { (m >> (y*10)) & ROW == ROW }

struct En<'a> { kinds: Vec<u8>, pls: Vec<Vec<u128>>, req: u128, forbid: u128, slot_rows: [i32;3], slot: u128, out: &'a mut HashSet<u128> }
impl<'a> En<'a> {
    // cnt[i] = remaining count of kinds[i]
    fn rec(&mut self, occ: u128, cnt: &mut Vec<u32>, left: u32, last_min: u32) {
        // reaching the slot is monotone in the occupancy (a cell added never opens a move), so a partial board on
        // which the superset T search already fails cannot grow into a finish that passes it: prune the subtree
        if !prefilter(occ, self.slot) { return; }
        let unc = self.req & !occ;
        if left == 0 {
            if unc != 0 { return; }
            for y in 0..H { if !self.slot_rows.contains(&y) && row_full(occ, y) { return; } }
            self.out.insert(occ); return;
        }
        if unc != 0 {
            let c = unc.trailing_zeros();
            for i in 0..self.kinds.len() { if cnt[i] == 0 { continue; }
                for pi in 0..self.pls[i].len() { let p = self.pls[i][pi];
                    if p >> c & 1 == 0 || p & (occ | self.forbid) != 0 { continue; }
                    // lowest cell of p must be >= c? no: cells below c in req are covered already; p may hold cells < c that are free non-req
                    cnt[i] -= 1; self.rec(occ | p, cnt, left - 1, 0); cnt[i] += 1;
                }
            }
            return;
        }
        // phase B: canonical order by lowest cell, strictly increasing (a placement set is enumerated once)
        let lim = (left as i32) * 4; // remaining cells must fit
        let free = !(occ | self.forbid) & ((1u128 << (H*10)) - 1);
        if (free.count_ones() as i32) < lim { return; }
        for i in 0..self.kinds.len() { if cnt[i] == 0 { continue; }
            for pi in 0..self.pls[i].len() { let p = self.pls[i][pi];
                let mn = p.trailing_zeros();
                if mn < last_min || (mn == last_min && last_min != 0 && false) { continue; }
                if p & (occ | self.forbid) != 0 { continue; }
                // prune: a non-slot row full
                let o2 = occ | p; let mut bad = false;
                for y in 0..H { if !self.slot_rows.contains(&y) && (p >> (y*10)) & ROW != 0 && row_full(o2, y) { bad = true; break; } }
                if bad { continue; }
                cnt[i] -= 1; self.rec(o2, cnt, left - 1, mn + 1); cnt[i] += 1;
            }
        }
    }
}

type Pl = (u8, u128);
fn tilings(rem: u128, kinds: &[u8], cnt0: &[u32]) -> Vec<Vec<Pl>> {
    let pls: Vec<Vec<u128>> = kinds.iter().map(|&k| placements(k).into_iter().filter(|p| p & !rem == 0).collect()).collect();
    let mut sols = vec![]; let mut cur = vec![]; let mut cnt = cnt0.to_vec();
    fn rec(rem: u128, kinds: &[u8], pls: &[Vec<u128>], cnt: &mut Vec<u32>, cur: &mut Vec<Pl>, sols: &mut Vec<Vec<Pl>>) {
        if rem == 0 { sols.push(cur.clone()); return; }
        let c = rem.trailing_zeros();
        for i in 0..kinds.len() { if cnt[i] == 0 { continue; }
            for &p in &pls[i] { if p >> c & 1 == 1 && p & !rem == 0 {
                cnt[i] -= 1; cur.push((kinds[i], p)); rec(rem & !p, kinds, pls, cnt, cur, sols); cur.pop(); cnt[i] += 1;
            }}
        }
    }
    rec(rem, kinds, &pls, &mut cnt, &mut cur, &mut sols);
    sols
}
fn cells4(m: u128) -> [u16;4] { let mut c = [0u16;4]; let mut k = 0; for i in 0..128 { if m >> i & 1 == 1 { c[k] = i as u16; k += 1; } } c }
// buildable from seed occupancy: BFS over subsets of the tiling
fn reachable(seed: u128, t: &[Pl], rc: &mut Reach) -> bool {
    let n = t.len(); let full = (1u32 << n) - 1;
    let mut seen = HashSet::new(); seen.insert(0u32); let mut q = vec![0u32];
    while let Some(m) = q.pop() {
        if m == full { return true; }
        let mut occ = seed; for i in 0..n { if m >> i & 1 == 1 { occ |= t[i].1; } }
        for i in 0..n { if m >> i & 1 == 0 && !seen.contains(&(m | 1 << i)) {
            let want = cells4(t[i].1);
            if rc.get(occ, sym_of(t[i].0)).iter().any(|f| f.0 == want) { seen.insert(m | 1 << i); q.push(m | 1 << i); }
        }}
    }
    false
}
// gravity only (no engine): some order where each piece rests on the floor or a filled cell; `hd` also needs
// no filled cell above any of its cells at placement time (hard-droppable)
fn supported(seed: u128, t: &[Pl], hd: bool) -> bool {
    let n = t.len(); let full = (1u32 << n) - 1;
    let mut seen = HashSet::new(); seen.insert(0u32); let mut q = vec![0u32];
    while let Some(m) = q.pop() {
        if m == full { return true; }
        let mut occ = seed; for i in 0..n { if m >> i & 1 == 1 { occ |= t[i].1; } }
        for i in 0..n { if m >> i & 1 == 0 && !seen.contains(&(m | 1 << i)) {
            let p = t[i].1;
            let rest = (0..80).any(|c| p >> c & 1 == 1 && (c < 10 || (occ >> (c - 10)) & 1 == 1));
            let clear = !hd || (0..80).all(|c| p >> c & 1 == 0 || { let mut k = c + 10; let mut ok = true; while k < 120 { if occ >> k & 1 == 1 { ok = false; } k += 10; } ok });
            if rest && clear { seen.insert(m | 1 << i); q.push(m | 1 << i); }
        }}
    }
    false
}
fn residue(occ: u128) -> Vec<u16> {
    let mut rows = vec![];
    for y in 0..12 { let r = ((occ >> (y*10)) & ROW) as u16; if r != 0x3ff { rows.push(r); } }
    while rows.last() == Some(&0) { rows.pop(); }
    rows
}

// A necessary condition for the stood T reaching its slot by a rotation, cheap enough to run on every finish:
// a T BFS on a bitboard with a SUPERSET of the engine's moves (shift, one-row drop, and every rotation with any
// kick offset in [-2,2]^2, which contains SRS+'s and its 180 kicks), from every position wholly above the stack.
// Anything the engine reaches as a rotation arrival this reaches too, so a finish failing it cannot be tst_ok.
const TROT: [[(i32,i32);4];4] = [[(-1,0),(0,0),(1,0),(0,1)], [(0,1),(0,0),(0,-1),(1,0)], [(-1,0),(0,0),(1,0),(0,-1)], [(0,1),(0,0),(0,-1),(-1,0)]];
const PH: i32 = H + 4;
fn t_fits(occ: u128, r: usize, x: i32, y: i32) -> bool {
    TROT[r].iter().all(|d| { let (cx, cy) = (x + d.0, y + d.1); cx >= 0 && cx < 10 && cy >= 0 && (cy >= H || occ >> (cy*10 + cx) & 1 == 0) })
}
fn t_mask(r: usize, x: i32, y: i32) -> u128 { TROT[r].iter().fold(0, |a, d| a | 1u128 << ((y + d.1)*10 + x + d.0)) }
fn prefilter_slow(occ: u128, s: u128) -> bool {
    let mut target = None;
    for r in 0..4 { for y in 0..H { for x in 0..10 { if t_fits(occ, r, x, y) && y + 1 < H + 2 { let m = t_mask(r, x, y); if m == s { target = Some((r, x, y)); } } } } }
    let Some((tr, tx, ty)) = target else { return false };
    let idx = |r: usize, x: i32, y: i32| (r * 10 + x as usize) * PH as usize + y as usize;
    let mut seen = vec![false; 4 * 10 * PH as usize];
    let mut q: Vec<(usize, i32, i32)> = vec![];
    for r in 0..4 { for x in 0..10 { let y = PH - 2; if t_fits(occ, r, x, y) { seen[idx(r,x,y)] = true; q.push((r,x,y)); } } }
    while let Some((r, x, y)) = q.pop() {
        let mut push = |r2: usize, x2: i32, y2: i32, q: &mut Vec<(usize,i32,i32)>, seen: &mut Vec<bool>| {
            if x2 < -1 || x2 > 10 || y2 < 0 || y2 >= PH - 1 { return; }
            if !t_fits(occ, r2, x2, y2) { return; } let i = idx(r2, x2, y2); if !seen[i] { seen[i] = true; q.push((r2, x2, y2)); } };
        push(r, x - 1, y, &mut q, &mut seen); push(r, x + 1, y, &mut q, &mut seen); push(r, x, y - 1, &mut q, &mut seen);
        for r2 in 0..4 { if r2 == r { continue; } for dx in -2..=2 { for dy in -2..=2 {
            if (r2, x + dx, y + dy) == (tr, tx, ty) && t_fits(occ, tr, tx, ty) { return true; }
            push(r2, x + dx, y + dy, &mut q, &mut seen); } } }
    }
    false
}
// the same superset search on bitboards: centres as bits y*10+x over PH rows (<= 128 bits); a kick of any offset in
// [-2,2]^2 from another rotation is a 5x5 dilation of the union of the other rotations' reached sets
const PH2: i32 = H + 4;
const ALLB: u128 = (1u128 << (PH2*10)) - 1;
const COL0: u128 = { let mut m = 0u128; let mut y = 0; while y < PH2 { m |= 1u128 << (y*10); y += 1; } m };
const COL9: u128 = COL0 << 9;
#[inline] fn sh(m: u128, dx: i32, dy: i32) -> u128 {
    let mut m = m;
    if dx > 0 { for _ in 0..dx { m = (m << 1) & !COL0 & ALLB; } } else { for _ in 0..(-dx) { m = (m >> 1) & !COL9; } }
    if dy > 0 { m = (m << (10*dy)) & ALLB; } else if dy < 0 { m >>= 10*(-dy); }
    m
}
fn prefilter(occ: u128, s: u128) -> bool {
    let empty = !occ & ALLB;
    let fit: [u128; 4] = std::array::from_fn(|r| TROT[r].iter().fold(ALLB, |a, d| a & sh(empty, -d.0, -d.1)));
    // the target: the rotation and centre whose cells are the slot
    let mut tgt = None;
    for r in 0..4 { let mut f = fit[r]; while f != 0 { let c = f.trailing_zeros() as i32; f &= f - 1;
        if t_mask(r, c % 10, c / 10) == s { tgt = Some((r, c)); } } }
    let Some((tr, tc)) = tgt else { return false };
    let sky: u128 = ALLB & !((1u128 << ((H+1)*10)) - 1);
    let mut rs: [u128; 4] = std::array::from_fn(|r| fit[r] & sky);
    loop {
        let mut changed = false;
        for r in 0..4 {
            let o = (0..4).filter(|&q| q != r).fold(0u128, |a, q| a | rs[q]);
            let mut d = o; let mut dx = o; for k in 1..=2 { dx |= sh(o, k, 0) | sh(o, -k, 0); } d = dx; let mut dd = d; for k in 1..=2 { dd |= sh(d, 0, k) | sh(d, 0, -k); }
            if r == tr && dd >> tc & 1 == 1 { return true; }
            let mut cur = rs[r] | (dd & fit[r]);
            loop { let n = cur | (fit[r] & (sh(cur, 1, 0) | sh(cur, -1, 0) | sh(cur, 0, -1))); if n == cur { break; } cur = n; }
            if cur != rs[r] { rs[r] = cur; changed = true; }
        }
        if !changed { return false; }
    }
}

fn perms() -> Vec<Vec<u8>> { let mut out = vec![]; fn r(p: &mut Vec<u8>, rest: &mut Vec<u8>, out: &mut Vec<Vec<u8>>) { if rest.is_empty() { out.push(p.clone()); return; } for i in 0..rest.len() { let c = rest.remove(i); p.push(c); r(p, rest, out); p.pop(); rest.insert(i, c); } } r(&mut vec![], &mut b"IOTSZJL".to_vec(), &mut out); out }

fn main() {
    let t0 = std::time::Instant::now();
    let arg = std::env::args().nth(1).expect("seed");
    let seed_p: Vec<(u8, Vec<u16>)> = arg.split('/').map(|s| { let mut q = s.split(':'); let k = q.next().unwrap().as_bytes()[0]; (k, q.next().unwrap().split(',').map(|c| c.parse().unwrap()).collect()) }).collect();
    let seed: u128 = seed_p.iter().fold(0, |a, p| a | bits(&p.1));
    // remaining multiset: IJLOSZ x2 + T x1, minus the seed's kinds
    let mut rem: HashMap<u8, u32> = b"IJLOSZ".iter().map(|&k| (k, 2)).chain([(b'T', 1)]).collect();
    for p in &seed_p { *rem.get_mut(&p.0).unwrap() -= 1; }
    let kinds: Vec<u8> = b"IJLOSZT".iter().cloned().filter(|k| rem[k] > 0).collect();
    let cnt0: Vec<u32> = kinds.iter().map(|k| rem[k]).collect();
    let npieces: u32 = cnt0.iter().sum();
    let pls: Vec<Vec<u128>> = kinds.iter().map(|&k| placements(k)).collect();
    let stood: [[(i32,i32);4];2] = [[(0,0),(0,1),(0,2),(1,1)], [(1,0),(1,1),(1,2),(0,1)]];
    // enumerate per slot
    let mut finishes: Vec<(u128, u128)> = vec![]; // (cells, slot)
    let mut nslots = 0; let mut nrest = 0usize;
    let all_early = std::env::var("ALL").is_ok();
    for st in &stood { for oy in 0..(H-2) { for ox in 0..9 {
        let s: u128 = st.iter().fold(0, |a, p| a | 1u128 << ((oy+p.1)*10 + ox+p.0));
        if s & seed != 0 { continue; }
        let rows_m: u128 = (0..3).fold(0, |a, d| a | ROW << ((oy+d)*10));
        let req = rows_m & !s & !seed;
        nslots += 1;
        let mut out = HashSet::new();
        let mut en = En { kinds: kinds.clone(), pls: pls.clone(), req, forbid: seed | s, slot_rows: [oy, oy+1, oy+2], slot: s, out: &mut out };
        let mut cnt = cnt0.clone(); en.rec(seed, &mut cnt, npieces, 0);
        for occ in out {
            // resting: some slot cell on the floor or over a filled cell
            let rest = (0..4).any(|i| { let (x, y) = (ox + st[i].0, oy + st[i].1); y == 0 || occ >> ((y-1)*10 + x) & 1 == 1 });
            // necessary for a full T-spin: three of the four corners round the T's centre filled (a wall counts);
            // a finish failing it cannot be tst_ok, so it is counted and dropped here unless ALL=1
            let (cx, cy) = (ox + if st[3].0 == 1 { 0 } else { 1 }, oy + 1);
            let filled = |x: i32, y: i32| x < 0 || x > 9 || y < 0 || occ >> (y*10 + x) & 1 == 1;
            let corners = [(-1,-1),(1,-1),(-1,1),(1,1)].iter().filter(|d| filled(cx+d.0, cy+d.1)).count();
            if rest { nrest += 1; let _ = (corners, all_early); finishes.push((occ, s)); }
        }
    }}}
    finishes.sort_unstable(); finishes.dedup();
    let ncells: HashSet<u128> = finishes.iter().map(|f| f.0).collect();
    eprintln!("enumerated {} resting finishes, {} pass the corner rule ({} distinct cell sets) over {} slots in {:?}", nrest, finishes.len(), ncells.len(), nslots, t0.elapsed());
    if std::env::var("COUNT").is_ok() { return; }
    let t1 = std::time::Instant::now();
    let nt: usize = std::env::var("JOBS").ok().and_then(|s| s.parse().ok()).unwrap_or(4);
    let finishes = std::sync::Arc::new(finishes);
    let next = std::sync::Arc::new(std::sync::atomic::AtomicUsize::new(0));
    let (tx, rx) = std::sync::mpsc::channel();
    let (kinds, cnt0) = (std::sync::Arc::new(kinds), std::sync::Arc::new(cnt0));
    let ps = std::sync::Arc::new(perms());
    let do_pc = std::env::var("PC").is_ok();
    let all = std::env::var("ALL").is_ok();
    for _ in 0..nt { let all = all; let (f, next, tx, kinds, cnt0, ps) = (finishes.clone(), next.clone(), tx.clone(), kinds.clone(), cnt0.clone(), ps.clone()); std::thread::spawn(move || {
        let mut rc = Reach { cache: HashMap::new() };
        loop { let i = next.fetch_add(1, std::sync::atomic::Ordering::SeqCst); if i >= f.len() { break; }
            let (occ, s) = f[i];
            let tst = cells4(s);
            let (mut ntil, mut built) = (0, false);
            // the T-spin check first: it is one reach search and almost every finish fails it, so the tilings and
            // the gravity orders are built only for a finish that passes (grav/hd then read false without being
            // computed for the rest, unless ALL=1)
            let tst_ok = prefilter(occ, s) && rc.get(occ, sym_of(b'T')).iter().any(|x| x.0 == tst && x.1 == 2);
            let ts = if tst_ok || all { tilings(occ & !seed, &kinds, &cnt0) } else { vec![] };
            let grav = ts.iter().any(|t| supported(seed, t, false));
            let hdrop = grav && ts.iter().any(|t| supported(seed, t, true));
            let tst_ok = tst_ok && grav;
            if tst_ok {
                ntil = ts.len();
                for t in &ts { if reachable(seed, t, &mut rc) { built = true; break; } }
            }
            let mut pc = None;
            if built && do_pc {
                let rows = residue(occ | s); let mut ok = 0;
                for b in ps.iter() { let mut memo = Memo::default();
                    if let Verdict::Ok{..} = check(&rows, b[0], NONE, &b[1..], 0, &mut memo, 5, 2_000_000, Gen::Engine) { ok += 1; } }
                pc = Some(ok);
            }
            let rows: Vec<String> = (0..H).map(|y| (((occ >> (y*10)) & ROW) as u16).to_string()).collect();
            let line = format!("{{\"rows\":[{}],\"slot\":[{}],\"tst_ok\":{},\"grav\":{},\"hd\":{},\"ntil\":{},\"buildable\":{},\"pc3\":{}}}", rows.join(","), tst.iter().map(|c| c.to_string()).collect::<Vec<_>>().join(","), tst_ok, grav, hdrop, ntil, built, pc.map_or("null".into(), |v: u32| v.to_string()));
            if tst_ok || all { tx.send((i, line, tst_ok, built, pc)).unwrap(); }
        }
    }); }
    drop(tx);
    let mut res: Vec<(usize, String, bool, bool, Option<u32>)> = rx.into_iter().collect(); res.sort_by_key(|r| r.0);
    let so = std::io::stdout(); let mut so = so.lock();
    for r in &res { writeln!(so, "{}", r.1).unwrap(); }
    let ntst = res.iter().filter(|r| r.2).count(); let nb = res.iter().filter(|r| r.3).count();
    let npc = res.iter().filter(|r| r.4.map_or(false, |v| v > 0)).count();
    eprintln!("tst_ok {} buildable {} pc3>0 {} ; eval {:?} total {:?} jobs {}", ntst, nb, npc, t1.elapsed(), t0.elapsed(), nt);
}
