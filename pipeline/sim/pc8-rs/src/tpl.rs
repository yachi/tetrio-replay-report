//! Bag-2 templates for a human rule (yachi 2026-12-18: 「整人用規則，全計 5040 種」).
//!
//! A template is a RECIPE: seven bag-2 placements (piece kind, cells in the 8-row diagram frame of the start board,
//! i.e. rows numbered before any line clear) plus the piece left in hold. Line clears inside bag 2 are allowed: the
//! board after any subset S of the recipe is the diagram occupancy of start ∪ S with its full rows removed, so it does
//! not depend on the order the subset was placed in.
//!
//! TPLH=N  harvest: N sampled bag-2 orders (seeded, MC_SEED), TPL_R bag-3 orders each; for each (bag-2, bag-3) order
//!         pair with an 8-line PC, walk the solver's solution through bag 2 and print the recipe it built.
//! TPLS=<file> score every recipe line of <file>: P = bag-3 orders (of 5040) with an 8-line PC from the template
//!         (bag 3 fully known at that point: current + 5 preview + 7-bag deduction), W = the bag-2 orders (of 5040,
//!         perms() order) a one-hold player starting with the start board's held piece can build the recipe from,
//!         by an exact subset DAG (edges = the engine's no-180 placement list) and the hold rule.
use super::*;

pub type Recipe = (Vec<(u8, [u8; 4])>, u8);

fn start_occ() -> (u128, u8) {
    let (start, _) = online_start();
    let (rows, h, hold, ..) = unkey(start);
    assert!(h == 8, "TPL: start board must have 8 rows to go");
    (pack(&rows), hold)
}

/// the board after a set of diagram cells: (rows compressed, h, alive diagram rows bottom-up)
fn board(occ: u128) -> (Vec<u16>, i32, Vec<u8>) { board_h(occ, 8) }
fn board_h(occ: u128, h0: i32) -> (Vec<u16>, i32, Vec<u8>) {
    let mut rows = Vec::new();
    let mut alive = Vec::new();
    for y in 0..h0 as u8 {
        let r = ((occ >> (10 * y as u32)) & 0x3ff) as u16;
        if r == 0x3ff { continue; }
        rows.push(r);
        alive.push(y);
    }
    let h = alive.len() as i32;
    while rows.last() == Some(&0) { rows.pop(); }
    (rows, h, alive)
}

fn cells_bits(c: &[u8; 4]) -> u128 { c.iter().fold(0u128, |a, &x| a | 1u128 << x) }

fn to_cur(c: &[u8; 4], alive: &[u8]) -> Option<[u8; 4]> {
    let mut o = [0u8; 4];
    for i in 0..4 {
        let (y, x) = (c[i] / 10, c[i] % 10);
        let cy = alive.iter().position(|&a| a == y)?;
        o[i] = cy as u8 * 10 + x;
    }
    o.sort();
    Some(o)
}

fn fmt_recipe(r: &Recipe) -> String {
    let mut s = String::new();
    for (k, c) in &r.0 { s.push_str(&format!("{}{},{},{},{} ", K[(*k - 1) as usize] as char, c[0], c[1], c[2], c[3])); }
    s.push_str(&format!("hold {}", if r.1 == NONE { '-' } else { K[(r.1 - 1) as usize] as char }));
    s
}

fn parse_recipe(s: &str) -> Recipe {
    let t: Vec<&str> = s.split_whitespace().collect();
    let hi = t.iter().position(|&w| w == "hold").expect("recipe: hold");
    let pcs = t[..hi].iter().map(|w| {
        let k = K.iter().position(|&c| c == w.as_bytes()[0]).unwrap() as u8 + 1;
        let v: Vec<u8> = w[1..].split(',').map(|x| x.parse().unwrap()).collect();
        (k, [v[0], v[1], v[2], v[3]])
    }).collect();
    let hc = t[hi + 1].as_bytes()[0];
    (pcs, if hc == b'-' { NONE } else { K.iter().position(|&c| c == hc).unwrap() as u8 + 1 })
}

fn code(p: &[u8]) -> Vec<u8> { p.iter().map(|&c| K.iter().position(|&k| k == c).unwrap() as u8 + 1).collect() }

pub fn harvest(n: usize) {
    let pm = perms();
    let r3: usize = std::env::var("TPL_R").ok().and_then(|s| s.parse().ok()).unwrap_or(6);
    let seed0: u64 = std::env::var("MC_SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(12345);
    let skip: usize = std::env::var("MC_SKIP").ok().and_then(|s| s.parse().ok()).unwrap_or(0);
    let mut x = seed0;
    let mut rnd = move || { x ^= x << 13; x ^= x >> 7; x ^= x << 17; x };
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let mut memo = Flat::logged();
    let (start, _) = online_start();
    let (occ0, _) = start_occ();
    let t0 = now();
    for di in 0..n {
        let a2 = (rnd() % 5040) as usize;
        let b3s: Vec<usize> = (0..r3).map(|_| (rnd() % 5040) as usize).collect();
        if di < skip { continue; }
        let b2 = code(&pm[a2]);
        for &a3 in &b3s {
            let mut seq = [0u8; 14];
            seq[..7].copy_from_slice(&b2);
            seq[7..].copy_from_slice(&code(&pm[a3]));
            memo.clear();
            arm_deadline();
            let r = seq_solve(&mut ctx, &mut memo, start, &seq, 0, true);
            if r < 0 { println!("NOPC a2 {} a3 {} r {}", a2, a3, r); continue; }
            // walk the solution through bag 2, recovering each placement in diagram cells
            let (mut k, mut occ) = (start, occ0);
            let mut pcs: Vec<(u8, [u8; 4])> = Vec::new();
            let mut ok = true;
            for d in 0..7 {
                let nk = ctx.kids(k, seq[d]).into_iter().map(|c| c.0).find(|&ck| ck == SUCC || memo.get(&(ck, d as u8 + 1)).map_or(false, |v| v >= 0));
                let Some(ck) = nk else { ok = false; break };
                if ck == SUCC { ok = false; break; } // a PC inside bag 2: not a bag-2 template
                let (rows, h, hold, ..) = unkey(k);
                if hold == NONE && ck & ((1u128 << 98) - 1) == key(&rows, h, seq[d], 1, -1, -1) { k = ck; continue; }
                let (_, _, alive) = board(occ);
                let mut opts = vec![(seq[d], hold)];
                if hold != NONE { opts.push((hold, seq[d])); }
                let mut found = None;
                'o: for &(pk, nhold) in &opts {
                    for cells in placements(Gen::EngineNo180, &rows, K[(pk - 1) as usize], h).iter() {
                        let nh = apply(&rows, cells, h, &mut ctx.tmp);
                        if ctx.tmp.is_empty() { continue; }
                        if key(&ctx.tmp, nh, nhold, 0, -1, -1) == ck & ((1u128 << 98) - 1) {
                            let mut dc = [0u8; 4];
                            for i in 0..4 { let (y, xx) = (cells[i] / 10, cells[i] % 10); dc[i] = alive[y as usize] * 10 + xx; }
                            dc.sort();
                            found = Some((pk, dc));
                            break 'o;
                        }
                    }
                }
                let Some((pk, dc)) = found else { ok = false; break };
                occ |= cells_bits(&dc);
                pcs.push((pk, dc));
                k = ck;
            }
            if !ok { println!("SKIP a2 {} a3 {}", a2, a3); continue; }
            let hold = unkey(k).2;
            println!("CAND a2 {} a3 {} RECIPE {}", a2, a3, fmt_recipe(&(pcs, hold)));
        }
        eprintln!("harvest {} / {} t={:.1}", di + 1, n, now() - t0);
    }
}

/// the 5040 bag-2 orders (perms() order) from which the recipe can be built, as a bitset
pub fn orders(ctx: &mut Ctx, occ0: u128, hold0: u8, r: &Recipe) -> Vec<u64> { orders_h(ctx, occ0, 8, hold0, r) }
pub fn orders_h(ctx: &mut Ctx, occ0: u128, h0: i32, hold0: u8, r: &Recipe) -> Vec<u64> {
    let pm = perms();
    let n = r.0.len();
    assert!(n == 7 || (hold0 == NONE && n == 6), "recipe size");
    let mut edge = vec![0u8; 1 << n];
    for m in 0..(1usize << n) {
        let occ = (0..n).filter(|i| m >> i & 1 == 1).fold(occ0, |a, i| a | cells_bits(&r.0[i].1));
        let (rows, h, alive) = board_h(occ, h0);
        for i in 0..n {
            if m >> i & 1 == 1 { continue; }
            let Some(cur) = to_cur(&r.0[i].1, &alive) else { continue };
            let list = placements(ctx.gen, &rows, K[(r.0[i].0 - 1) as usize], h);
            if list.iter().any(|c| { let mut s = *c; s.sort(); s == cur }) { edge[m] |= 1 << i; }
        }
    }
    let mut out = vec![0u64; (5040 + 63) / 64];
    for (a, p) in pm.iter().enumerate() {
        let q = code(p);
        // state (mask, locked): after t dealt pieces; leftover = hold0 + q[..t] - kinds(mask) is the held piece (at most one);
        // locked = the hold was just filled from empty, so this piece cannot swap
        let mut cur: Vec<(usize, bool)> = vec![(0, false)];
        for t in 0..7 {
            let mut nx: Vec<(usize, bool)> = Vec::new();
            for &(m, locked) in &cur {
                let mut cnt = [0i32; 8];
                if hold0 != NONE { cnt[hold0 as usize] += 1; }
                for &c in &q[..t] { cnt[c as usize] += 1; }
                for i in 0..n { if m >> i & 1 == 1 { cnt[r.0[i].0 as usize] -= 1; } }
                let held: Vec<u8> = (1..8u8).filter(|&k| cnt[k as usize] > 0).collect();
                assert!(held.len() <= 1 && cnt.iter().all(|&c| c >= 0));
                let mut push = |e: (usize, bool)| if !nx.contains(&e) { nx.push(e) };
                for i in 0..n {
                    if edge[m] >> i & 1 == 0 { continue; }
                    let k = r.0[i].0;
                    if k == q[t] || (!locked && held.first() == Some(&k)) { push((m | 1 << i, false)); }
                }
                if held.is_empty() { push((m, true)); }
            }
            cur = nx;
            if cur.is_empty() { break; }
        }
        if cur.iter().any(|&(m, _)| m == (1 << n) - 1) { out[a / 64] |= 1 << (a % 64); }
    }
    out
}

pub fn score(path: &str) {
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let mut memo = Memo { m: HashMap::default(), bytes: 0, nodes: 0 };
    let (occ0, hold0) = start_occ();
    let f = std::io::BufReader::new(std::fs::File::open(path).expect("TPLS file"));
    let t0 = now();
    for (li, l) in f.lines().enumerate() {
        let l = l.unwrap();
        let Some(rs) = l.split_once("RECIPE ").map(|x| x.1) else { continue };
        let r = parse_recipe(rs);
        let occ = r.0.iter().fold(occ0, |a, p| a | cells_bits(&p.1));
        let (rows, h, _) = board(occ);
        let xk = key(&rows, h, r.1, 0, -1, -1);
        let v = solve(&mut ctx, &mut memo, xk, 7, 0);
        let p = v.iter().filter(|&&a| a >= 0).count();
        let w = orders(&mut ctx, occ0, hold0, &r);
        let wc: u32 = w.iter().map(|x| x.count_ones()).sum();
        let wh: String = w.iter().map(|x| format!("{:016x}", x)).collect();
        println!("TPL {} P {} W {} lines {} {} | {}", li, p, wc, 8 - h, fmt_recipe(&r), wh);
        eprintln!("score {} P {} W {} t={:.1}", li, p, wc, now() - t0);
    }
}

/// TPLW=<file>: lines "RECIPE ... | a3 a3 ..." -> for each bag-3 order (perms() index), the solver's bag-3 placements
/// from the template: "STEP piece cells(current frame) lines" per lock, or NOPC.
pub fn witness(path: &str) {
    let pm = perms();
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let mut memo = Flat::logged();
    let (occ0, _) = start_occ();
    let f = std::io::BufReader::new(std::fs::File::open(path).expect("TPLW file"));
    for l in f.lines() {
        let l = l.unwrap();
        let Some(rs) = l.split_once("RECIPE ").map(|x| x.1) else { continue };
        let (rs, qs) = rs.split_once(" | ").expect("| a3 list");
        let r = parse_recipe(rs);
        let occ = r.0.iter().fold(occ0, |a, p| a | cells_bits(&p.1));
        let (rows, h, _) = board(occ);
        let xk = key(&rows, h, r.1, 0, -1, -1);
        for a3 in qs.split_whitespace().map(|x| x.parse::<usize>().unwrap()) {
            let mut seq = [0u8; 14];
            seq[7..].copy_from_slice(&code(&pm[a3]));
            memo.clear();
            let v = seq_solve(&mut ctx, &mut memo, xk, &seq, 7, true);
            let mut line = format!("W a3 {} {}", a3, pm[a3].iter().map(|&c| c as char).collect::<String>());
            if v < 0 { println!("{} NOPC", line); continue; }
            let mut k = xk;
            for d in 7..14 {
                let nk = ctx.kids(k, seq[d]).into_iter().map(|c| c.0).find(|&ck| ck == SUCC || memo.get(&(ck, d as u8 + 1)).map_or(false, |v| v >= 0)).expect("lost");
                let (rows, h, hold, ..) = unkey(k);
                if hold == NONE && nk != SUCC && nk & ((1u128 << 98) - 1) == key(&rows, h, seq[d], 1, -1, -1) { line.push_str(&format!(" H{}", K[(seq[d] - 1) as usize] as char)); k = nk; continue; }
                let mut opts = vec![(seq[d], hold)];
                if hold != NONE { opts.push((hold, seq[d])); }
                let mut found = None;
                'o: for &(pk, nhold) in &opts {
                    for cells in placements(Gen::EngineNo180, &rows, K[(pk - 1) as usize], h).iter() {
                        let nh = apply(&rows, cells, h, &mut ctx.tmp);
                        let ck = if ctx.tmp.is_empty() { if nh == 0 { SUCC } else { continue } } else { key(&ctx.tmp, nh, nhold, 0, -1, -1) };
                        if ck == (if nk == SUCC { SUCC } else { nk & ((1u128 << 98) - 1) }) { found = Some((pk, *cells, h - nh)); break 'o; }
                    }
                }
                let (pk, c, ln) = found.expect("no placement");
                line.push_str(&format!(" {}{},{},{},{}/{}", K[(pk - 1) as usize] as char, c[0], c[1], c[2], c[3], ln));
                if nk == SUCC { break; }
                k = nk;
            }
            println!("{}", line);
        }
    }
}

/// TPLP=<file>: for each template line "RECIPE ...", the bag-3 PC patterns: the solver's first solution for every one of
/// the 5040 bag-3 orders (as 7 placements in the template's own frame + the piece left in hold), deduplicated, and
/// for each pattern the bag-3 orders it can be built from (same DAG + hold rule). Prints "PAT n W recipe | hex".
pub fn patterns(path: &str) {
    let pm = perms();
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let mut memo = Flat::logged();
    let (occ0, _) = start_occ();
    let f = std::io::BufReader::new(std::fs::File::open(path).expect("TPLP file"));
    for l in f.lines() {
        let l = l.unwrap();
        let Some(rs) = l.split_once("RECIPE ").map(|x| x.1) else { continue };
        let r = parse_recipe(rs.split(" | ").next().unwrap());
        let occ = r.0.iter().fold(occ0, |a, p| a | cells_bits(&p.1));
        let (rows, h, _) = board(occ);
        let xk = key(&rows, h, r.1, 0, -1, -1);
        let occt = pack(&rows);
        println!("TEMPLATE h {} hold {} {}", h, K[(r.1 - 1) as usize] as char, fmt_recipe(&r));
        let mut pats: Vec<(Recipe, usize, usize)> = Vec::new();
        let mut nopc = 0usize;
        for a3 in 0..5040 {
            let mut seq = [0u8; 14];
            seq[7..].copy_from_slice(&code(&pm[a3]));
            memo.clear();
            if seq_solve(&mut ctx, &mut memo, xk, &seq, 7, true) < 0 { nopc += 1; continue; }
            let (mut k, mut o) = (xk, occt);
            let mut pcs = Vec::new();
            for d in 7..14 {
                let nk = ctx.kids(k, seq[d]).into_iter().map(|c| c.0).find(|&ck| ck == SUCC || memo.get(&(ck, d as u8 + 1)).map_or(false, |v| v >= 0)).expect("lost");
                let (rows, hh, hold, ..) = unkey(k);
                if hold == NONE && nk != SUCC && nk & ((1u128 << 98) - 1) == key(&rows, hh, seq[d], 1, -1, -1) { k = nk; continue; }
                let (_, _, alive) = board_h(o, h);
                let mut opts = vec![(seq[d], hold)];
                if hold != NONE { opts.push((hold, seq[d])); }
                let target = if nk == SUCC { SUCC } else { nk & ((1u128 << 98) - 1) };
                let mut found = None;
                'o: for &(pk, nhold) in &opts {
                    for cells in placements(Gen::EngineNo180, &rows, K[(pk - 1) as usize], hh).iter() {
                        let nh = apply(&rows, cells, hh, &mut ctx.tmp);
                        let ck = if ctx.tmp.is_empty() { if nh == 0 { SUCC } else { continue } } else { key(&ctx.tmp, nh, nhold, 0, -1, -1) };
                        if ck == target {
                            let mut dc = [0u8; 4];
                            for i in 0..4 { let (y, xx) = (cells[i] / 10, cells[i] % 10); dc[i] = alive[y as usize] * 10 + xx; }
                            dc.sort(); found = Some((pk, dc, nhold)); break 'o;
                        }
                    }
                }
                let (pk, dc, nhold) = found.expect("no placement");
                o |= cells_bits(&dc); pcs.push((pk, dc));
                if nk == SUCC { pcs.sort(); let rec = (pcs.clone(), nhold); match pats.iter_mut().find(|p| p.0 == rec) { Some(p) => p.1 += 1, None => pats.push((rec, 1, a3)) } break; }
                k = nk;
            }
        }
        eprintln!("template: {} patterns, nopc {}", pats.len(), nopc);
        for (rec, n, a3) in &pats {
            let w = orders_h(&mut ctx, occt, h, r.1, rec);
            let wc: u32 = w.iter().map(|x| x.count_ones()).sum();
            let wh: String = w.iter().map(|x| format!("{:016x}", x)).collect();
            println!("PAT {} W {} a3 {} {} | {}", n, wc, a3, fmt_recipe(rec), wh);
        }
    }
}

/// TPLB=<recipe>: the orders (of 5040) that build a recipe from an empty board with an empty hold (bag 1)
pub fn bag1(rs: &str) {
    let mut ctx = Ctx { sc: SpinCache::default(), tmp: Vec::new(), gen: Gen::EngineNo180 };
    let r = parse_recipe(rs);
    let w = orders_h(&mut ctx, 0, 8, NONE, &r);
    let wc: u32 = w.iter().map(|x| x.count_ones()).sum();
    let wh: String = w.iter().map(|x| format!("{:016x}", x)).collect();
    println!("B1 W {} {} | {}", wc, fmt_recipe(&r), wh);
}
