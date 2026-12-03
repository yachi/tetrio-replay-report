//! pc2bag: every bag-1 opening (hold allowed) from which bag 2 can make a 4-line Perfect Clear.
//!
//! CONSTRUCTED, not corpus data. One-off enumerator run on CI; writes one JSON to stdout.
//!
//! - The PC frame is 4 rows. Placements are the engine's movegen without 180 (`Gen::EngineNo180`),
//!   which includes tucks and spins, so there is no soft-drop limit.
//! - `regions_ok` prunes a board whose empty regions are not all multiples of 4 cells: the PC
//!   solver's own rule. It is not strictly sound across line clears.
//! - G: level k = boards after k distinct bag-1 pieces placed. An OPENER is a level-7 board (hold
//!   empty, 3 more pieces needed) or a level-6 board with its missing kind K in hold (4 more).
//! - B1(A): the 5040 bag-1 orders (o1) from which some hold policy places exactly A's pieces in
//!   one of the kind orders that build A (and ends with A's hold).
//! - c2(A): the 5040 bag-2 orders (o2) from which some hold policy places a kind sequence that
//!   completes A to an empty board.
//! - Single joint = |B1|·|c2| / 5040². Pair joint = Σ_o1 max over {A, mirror A} / 5040².
//!   Both assume the whole bag order is known when choosing (an upper bound on a player who sees
//!   five previews).
use pc_solver_rs::solver::{apply, placements, Gen};
use pc_solver_rs::srs::PIECES;
use std::collections::HashMap;
use std::fmt::Write as _;
use std::rc::Rc;

const W: usize = 79;
type Bits = [u64; W];
const NP: usize = 5040;
const NONE: u8 = 0xFF;
const MIRK: [u8; 7] = [0, 1, 2, 4, 3, 6, 5];
const GEN: Gen = Gen::EngineNo180;

fn set(b: &mut Bits, i: usize) { b[i >> 6] |= 1 << (i & 63); }
fn get(b: &Bits, i: usize) -> bool { b[i >> 6] >> (i & 63) & 1 != 0 }
fn pop(b: &Bits) -> u64 { b.iter().map(|w| w.count_ones() as u64).sum() }
fn or(a: &mut Bits, b: &Bits) { for i in 0..W { a[i] |= b[i]; } }

fn regions_ok(rows: &[u16], h: i32) -> bool {
    let n = (h * 10) as usize;
    let mut empty = [0u8; 160];
    for y in 0..h as usize { let m = rows.get(y).copied().unwrap_or(0); for x in 0..10 { empty[y * 10 + x] = if m >> x & 1 != 0 { 0 } else { 1 }; } }
    let mut st = Vec::with_capacity(64);
    for s in 0..n {
        if empty[s] == 0 { continue; }
        let mut cnt = 0; empty[s] = 0; st.push(s);
        while let Some(c) = st.pop() {
            cnt += 1; let (x, y) = (c % 10, c / 10);
            if x > 0 && empty[c - 1] != 0 { empty[c - 1] = 0; st.push(c - 1); }
            if x < 9 && empty[c + 1] != 0 { empty[c + 1] = 0; st.push(c + 1); }
            if y > 0 && empty[c - 10] != 0 { empty[c - 10] = 0; st.push(c - 10); }
            if (y as i32) < h - 1 && empty[c + 10] != 0 { empty[c + 10] = 0; st.push(c + 10); }
        }
        if cnt % 4 != 0 { return false; }
    }
    true
}
fn bkey(rows: &[u16], h: i32) -> u64 {
    let mut k = 0u64; for (i, &m) in rows.iter().enumerate() { k |= (m as u64) << (10 * i); }
    k | (h as u64) << 40
}
fn key(rows: &[u16], h: i32, mask: u8) -> u64 { bkey(rows, h) | (mask as u64) << 44 }
fn decode(k: u64) -> (Vec<u16>, i32, u8) {
    let mut rows: Vec<u16> = (0..4).map(|i| ((k >> (10 * i)) & 1023) as u16).collect();
    while rows.last() == Some(&0) { rows.pop(); }
    (rows, ((k >> 40) & 15) as i32, ((k >> 44) & 127) as u8)
}
fn filled(rows: &[u16]) -> i32 { rows.iter().map(|m| m.count_ones() as i32).sum() }
fn mirror_rows(rows: &[u16]) -> Vec<u16> { rows.iter().map(|&m| (m.reverse_bits() >> 6) & 1023).collect() }

fn perms() -> Vec<[u8; 7]> {
    fn rec(cur: &mut Vec<u8>, used: u8, out: &mut Vec<[u8; 7]>) {
        if cur.len() == 7 { out.push(cur.as_slice().try_into().unwrap()); return; }
        for k in 0..7u8 { if used >> k & 1 == 0 { cur.push(k); rec(cur, used | 1 << k, out); cur.pop(); } }
    }
    let mut out = Vec::with_capacity(NP); rec(&mut Vec::new(), 0, &mut out); out
}

/// Hold simulation over one bag. `limit` = None: bag 1, terminal when the bag is dealt.
/// Some(l): bag 2, terminal when l pieces are placed. Pushes (placed-kind code, final hold).
fn sim(seq: &[u8; 7], i: usize, hold: u8, code: u32, placed: usize, limit: Option<usize>, out: &mut Vec<(u32, u8)>) {
    if let Some(l) = limit { if placed == l { out.push((code, hold)); return; } }
    if i == 7 { if limit.is_none() { out.push((code, hold)); } return; }
    let cur = seq[i];
    sim(seq, i + 1, hold, code * 8 + cur as u32 + 1, placed + 1, limit, out);
    if hold != NONE {
        if hold != cur { sim(seq, i + 1, cur, code * 8 + hold as u32 + 1, placed + 1, limit, out); }
    } else if i + 1 < 7 {
        sim(seq, i + 2, cur, code * 8 + seq[i + 1] as u32 + 1, placed + 1, limit, out);
    } else if limit.is_none() {
        out.push((code, cur));
    }
}
fn tag(hold: u8) -> u32 { if hold == NONE { 0 } else { hold as u32 + 1 } }

struct Level { keys: Vec<u64>, parent: Vec<(u32, u8, [u8; 4])>, children: Vec<Vec<(u8, u32)>> }

type Memo = HashMap<u64, Rc<Vec<u16>>>;
/// Every kind sequence (first placed = most significant base-8 digit, digit = kind+1) that
/// completes the board to empty.
fn complete(rows: &[u16], h: i32, memo: &mut Memo) -> Rc<Vec<u16>> {
    if h == 0 { return Rc::new(vec![0]); }
    let k = bkey(rows, h);
    if let Some(v) = memo.get(&k) { return v.clone(); }
    let l = (10 * h - filled(rows)) / 4;
    let mut out = Vec::new();
    let mut buf = Vec::new();
    for c in 0..7u8 {
        let list = placements(GEN, rows, PIECES[c as usize], h);
        for cells in list.iter() {
            let nh = apply(rows, cells, h, &mut buf);
            if nh != 0 && !regions_ok(&buf, nh) { continue; }
            let child = buf.clone();
            let sub = complete(&child, nh, memo);
            let base = (c as u16 + 1) * 8u16.pow((l - 1) as u32);
            for &s in sub.iter() { out.push(base + s); }
        }
    }
    out.sort_unstable(); out.dedup();
    let v = Rc::new(out); memo.insert(k, v.clone()); v
}

type Grid = Vec<[u8; 10]>;
fn gapply(g: &Grid, cells: &[u8; 4], h: i32, letter: u8) -> Grid {
    let mut g = g.clone();
    while (g.len() as i32) < h { g.push([b'.'; 10]); }
    for &c in cells { g[(c / 10) as usize][(c % 10) as usize] = letter; }
    g.retain(|r| r.iter().any(|&x| x == b'.'));
    while g.last().map_or(false, |r| r.iter().all(|&x| x == b'.')) { g.pop(); }
    g
}
fn gcheck(g: &Grid, rows: &[u16]) {
    assert_eq!(g.len(), rows.len());
    for (r, &m) in g.iter().zip(rows) { for x in 0..10 { assert_eq!(r[x] != b'.', m >> x & 1 != 0); } }
}
fn gjson(g: &Grid) -> String {
    let v: Vec<String> = g.iter().map(|r| format!("\"{}\"", String::from_utf8_lossy(r))).collect();
    format!("[{}]", v.join(","))
}
fn letters(code: u32) -> String {
    let mut d = Vec::new(); let mut c = code;
    while c > 0 { d.push(PIECES[(c % 8 - 1) as usize]); c /= 8; }
    d.reverse(); String::from_utf8(d).unwrap()
}

/// Cells for a known kind sequence completing the board.
fn pc_steps(rows: &[u16], h: i32, g: &Grid, kinds: &[u8]) -> Option<Vec<(u8, [u8; 4], Grid)>> {
    if kinds.is_empty() { return if h == 0 { Some(vec![]) } else { None }; }
    let c = kinds[0];
    let mut buf = Vec::new();
    for cells in placements(GEN, rows, PIECES[c as usize], h).iter() {
        let nh = apply(rows, cells, h, &mut buf);
        if nh != 0 && !regions_ok(&buf, nh) { continue; }
        let child = buf.clone();
        let ng = gapply(g, cells, h, PIECES[c as usize]);
        gcheck(&ng, &child);
        if let Some(mut rest) = pc_steps(&child, nh, &ng, &kinds[1..]) {
            rest.insert(0, (c, *cells, g.clone()));
            return Some(rest);
        }
    }
    None
}

struct Opener { level: usize, idx: u32, hold: u8, b1: Box<Bits>, c2: Box<Bits>, nb1: u64, nc2: u64, nperm: usize, sample: u32 }

fn main() {
    let t0 = std::time::Instant::now();
    let ps = perms();
    let log = |s: String| eprintln!("[{:7.1}s] {}", t0.elapsed().as_secs_f64(), s);

    // R1: bag-1 placed order + final hold -> o1 set.
    let mut r1: HashMap<u32, Bits> = HashMap::new();
    let mut out = Vec::new();
    for (o, seq) in ps.iter().enumerate() {
        out.clear(); sim(seq, 0, NONE, 0, 0, None, &mut out);
        for &(code, hold) in &out { set(r1.entry(code * 8 + tag(hold)).or_insert([0; W]), o); }
    }
    log(format!("R1 keys {}", r1.len()));
    // R2: start hold tag * 4096 + placed code -> o2 set.
    let mut r2: Vec<Bits> = vec![[0; W]; 8 * 4096];
    for t in 0..8u32 {
        let hold = if t == 0 { NONE } else { (t - 1) as u8 };
        let l = if t == 0 { 3 } else { 4 };
        for (o, seq) in ps.iter().enumerate() {
            out.clear(); sim(seq, 0, hold, 0, 0, Some(l), &mut out);
            for &(code, _) in &out { assert!(code < 4096); set(&mut r2[(t * 4096 + code) as usize], o); }
        }
    }
    log("R2 done".into());

    // G.
    let mut levels: Vec<Level> = vec![Level { keys: vec![key(&[], 4, 0)], parent: vec![(0, NONE, [0; 4])], children: vec![] }];
    let mut buf = Vec::new();
    for k in 0..7 {
        let mut map: HashMap<u64, u32> = HashMap::new();
        let mut nl = Level { keys: vec![], parent: vec![], children: vec![] };
        let mut ch_all = Vec::with_capacity(levels[k].keys.len());
        for (i, &kk) in levels[k].keys.iter().enumerate() {
            let (rows, h, mask) = decode(kk);
            let mut ch = Vec::new();
            for c in 0..7u8 {
                if mask >> c & 1 != 0 { continue; }
                for cells in placements(GEN, &rows, PIECES[c as usize], h).iter() {
                    let nh = apply(&rows, cells, h, &mut buf);
                    if !regions_ok(&buf, nh) { continue; }
                    let nk = key(&buf, nh, mask | 1 << c);
                    let j = *map.entry(nk).or_insert_with(|| {
                        nl.keys.push(nk); nl.parent.push((i as u32, c, *cells)); (nl.keys.len() - 1) as u32
                    });
                    ch.push((c, j));
                }
            }
            ch.sort_unstable(); ch.dedup();
            ch_all.push(ch);
        }
        levels[k].children = ch_all;
        log(format!("level {} nodes {}", k + 1, nl.keys.len()));
        levels.push(nl);
    }
    levels[7].children = vec![vec![]; levels[7].keys.len()];

    // c2 for every opener.
    let mut memo: Memo = HashMap::new();
    let mut c2s: [HashMap<u32, (Box<Bits>, Rc<Vec<u16>>)>; 8] = Default::default();
    for lv in [7usize, 6] {
        for (i, &kk) in levels[lv].keys.iter().enumerate() {
            let (rows, h, mask) = decode(kk);
            let hold = if lv == 7 { NONE } else { (0..7u8).find(|c| mask >> c & 1 == 0).unwrap() };
            let t = tag(hold);
            let need = (10 * h - filled(&rows)) / 4;
            assert_eq!(need, if lv == 7 { 3 } else { 4 });
            let seqs = complete(&rows, h, &mut memo);
            let mut b: Bits = [0; W];
            for &s in seqs.iter() { or(&mut b, &r2[(t * 4096 + s as u32) as usize]); }
            if pop(&b) > 0 { c2s[lv].insert(i as u32, (Box::new(b), seqs)); }
        }
        log(format!("level {} completable {} (memo {})", lv, c2s[lv].len(), memo.len()));
    }

    // Useful nodes (ancestors of completable openers).
    let mut useful: Vec<Vec<bool>> = levels.iter().map(|l| vec![false; l.keys.len()]).collect();
    for k in (0..8).rev() {
        for i in 0..levels[k].keys.len() {
            let mut u = (k == 7 || k == 6) && c2s[k].contains_key(&(i as u32));
            if !u { u = levels[k].children[i].iter().any(|&(_, j)| useful[k + 1][j as usize]); }
            useful[k][i] = u;
        }
        log(format!("level {} useful {}", k, useful[k].iter().filter(|&&u| u).count()));
    }
    // Forward placed-kind orders.
    let mut pm: Vec<Vec<Vec<u32>>> = levels.iter().map(|l| vec![vec![]; l.keys.len()]).collect();
    pm[0][0] = vec![0];
    for k in 0..7 {
        for i in 0..levels[k].keys.len() {
            if !useful[k][i] { continue; }
            let src = std::mem::take(&mut pm[k][i]);
            for &(c, j) in &levels[k].children[i] {
                if !useful[k + 1][j as usize] { continue; }
                let d = &mut pm[k + 1][j as usize];
                for &p in &src { d.push(p * 8 + c as u32 + 1); }
            }
            if k == 6 { pm[k][i] = src; }
        }
        for v in pm[k + 1].iter_mut() { v.sort_unstable(); v.dedup(); }
        log(format!("perms level {} done", k + 1));
    }

    // Openers with B1.
    let mut ops: Vec<Opener> = Vec::new();
    for lv in [7usize, 6] {
        let mut ids: Vec<&u32> = c2s[lv].keys().collect(); ids.sort();
        for &i in ids {
            let (rows, h, mask) = decode(levels[lv].keys[i as usize]);
            let _ = (rows, h);
            let hold = if lv == 7 { NONE } else { (0..7u8).find(|c| mask >> c & 1 == 0).unwrap() };
            let t = tag(hold);
            let mut b: Bits = [0; W];
            let pl = &pm[lv][i as usize];
            assert!(!pl.is_empty());
            for &p in pl { or(&mut b, r1.get(&(p * 8 + t)).expect("R1 key missing")); }
            let c2 = c2s[lv][&i].0.clone();
            let (nb1, nc2) = (pop(&b), pop(&c2));
            ops.push(Opener { level: lv, idx: i, hold, b1: Box::new(b), c2, nb1, nc2, nperm: pl.len(), sample: pl[0] });
        }
    }
    log(format!("openers {}", ops.len()));

    // Mirrors.
    let okey = |rows: &[u16], h: i32, hold: u8| bkey(rows, h) | (tag(hold) as u64) << 44;
    let mut omap: HashMap<u64, usize> = HashMap::new();
    for (n, o) in ops.iter().enumerate() {
        let (rows, h, _) = decode(levels[o.level].keys[o.idx as usize]);
        omap.insert(okey(&rows, h, o.hold), n);
    }
    let mirror: Vec<Option<usize>> = ops.iter().map(|o| {
        let (rows, h, _) = decode(levels[o.level].keys[o.idx as usize]);
        let mh = if o.hold == NONE { NONE } else { MIRK[o.hold as usize] };
        omap.get(&okey(&mirror_rows(&rows), h, mh)).copied()
    }).collect();
    let pair_num = |a: usize, b: Option<usize>| -> u64 {
        let mut s = 0u64;
        for o1 in 0..NP {
            let x = if get(&ops[a].b1, o1) { ops[a].nc2 } else { 0 };
            let y = match b { Some(b) if get(&ops[b].b1, o1) => ops[b].nc2, _ => 0 };
            s += x.max(y);
        }
        s
    };

    // Whole-population figures.
    let mut best = vec![0u64; NP];
    let mut uni: Vec<Bits> = vec![[0; W]; NP];
    for o in &ops {
        for o1 in 0..NP { if get(&o.b1, o1) { best[o1] = best[o1].max(o.nc2); or(&mut uni[o1], &o.c2); } }
    }
    let best_num: u64 = best.iter().sum();
    let full_num: u64 = uni.iter().map(pop).sum();
    let o1_any = best.iter().filter(|&&b| b > 0).count();
    log(format!("best {} full {} o1_any {}", best_num, full_num, o1_any));

    // Rankings.
    let mut order: Vec<usize> = (0..ops.len()).collect();
    order.sort_by_key(|&n| (std::cmp::Reverse(ops[n].nb1 * ops[n].nc2), levels[ops[n].level].keys[ops[n].idx as usize], ops[n].level));
    let mut pairs: Vec<(u64, usize, Option<usize>)> = Vec::new();
    for n in 0..ops.len() {
        match mirror[n] { Some(m) if m < n => continue, m => pairs.push((pair_num(n, m), n, m)) }
    }
    pairs.sort_by_key(|&(p, n, _)| (std::cmp::Reverse(p), n));

    // Colour + example PC for an opener.
    let describe = |n: usize| -> String {
        let o = &ops[n];
        let mut chain = Vec::new();
        let (mut lv, mut i) = (o.level, o.idx);
        while lv > 0 { let (p, c, cells) = levels[lv].parent[i as usize]; chain.push((c, cells)); i = p; lv -= 1; }
        chain.reverse();
        let mut g: Grid = vec![]; let (mut rows, mut h) = (Vec::<u16>::new(), 4);
        let mut b = Vec::new();
        for (c, cells) in &chain { let nh = apply(&rows, cells, h, &mut b); g = gapply(&g, cells, h, PIECES[*c as usize]); rows = b.clone(); h = nh; gcheck(&g, &rows); }
        let (r2rows, r2h, _) = decode(levels[o.level].keys[o.idx as usize]);
        assert_eq!((r2rows.clone(), r2h), (rows.clone(), h));
        let seqs = &c2s[o.level][&o.idx].1;
        let t = tag(o.hold);
        let (bs, bc) = seqs.iter().map(|&s| (s, pop(&r2[(t * 4096 + s as u32) as usize]))).max_by_key(|&(s, c)| (c, std::cmp::Reverse(s))).unwrap();
        let kinds: Vec<u8> = letters(bs as u32).bytes().map(|ch| PIECES.iter().position(|&p| p == ch).unwrap() as u8).collect();
        let steps = pc_steps(&rows, h, &g, &kinds).expect("example PC not found");
        let mut st = String::new();
        for (k, (c, cells, gb)) in steps.iter().enumerate() {
            if k > 0 { st.push(','); }
            write!(st, "{{\"piece\":\"{}\",\"cells\":{:?},\"grid_before\":{}}}", PIECES[*c as usize] as char, cells, gjson(gb)).unwrap();
        }
        let hold = if o.hold == NONE { "null".to_string() } else { format!("\"{}\"", PIECES[o.hold as usize] as char) };
        let m = mirror[n];
        let (mb1, mc2) = m.map_or((0, 0), |m| (ops[m].nb1, ops[m].nc2));
        let sym = m == Some(n);
        let mut build = String::new();
        for (k, (c, cells)) in chain.iter().enumerate() { if k > 0 { build.push(','); } write!(build, "{{\"piece\":\"{}\",\"cells\":{:?}}}", PIECES[*c as usize] as char, cells).unwrap(); }
        format!("{{\"id\":{},\"grid\":{},\"rows\":{:?},\"h\":{},\"hold\":{},\"b1\":{},\"c2\":{},\"single_num\":{},\"mirror\":{},\"symmetric\":{},\"mirror_b1\":{},\"mirror_c2\":{},\"pair_num\":{},\"n_orders\":{},\"sample_order\":\"{}\",\"build\":[{}],\"pc_seq\":\"{}\",\"pc_seq_o2\":{},\"n_pc_seqs\":{},\"pc_steps\":[{}]}}",
            n, gjson(&g), rows, h, hold, o.nb1, o.nc2, o.nb1 * o.nc2, m.map_or("null".into(), |m| m.to_string()), sym, mb1, mc2, pair_num(n, m),
            o.nperm, letters(o.sample), build, letters(bs as u32), bc, seqs.len(), st)
    };

    let mut js = String::new();
    let n7 = ops.iter().filter(|o| o.level == 7).count();
    write!(js, "{{\"schema\":\"pc2bag/1\",\"constructed\":true,\"report_eligible\":false,\"gen\":\"engine_no180\",\"frame_rows\":4,\"den\":{},", NP * NP).unwrap();
    write!(js, "\"levels\":{:?},", levels.iter().map(|l| l.keys.len()).collect::<Vec<_>>()).unwrap();
    write!(js, "\"openers\":{{\"total\":{},\"hold_none\":{},\"hold_kind\":{}}},", ops.len(), n7, ops.len() - n7).unwrap();
    write!(js, "\"global_best_num\":{},\"full_knowledge_num\":{},\"o1_with_any\":{},", best_num, full_num, o1_any).unwrap();
    js.push_str("\"top_single\":[");
    for (k, &n) in order.iter().take(200).enumerate() { if k > 0 { js.push(','); } js.push_str(&describe(n)); }
    js.push_str("],\"top_pairs\":[");
    for (k, &(p, n, m)) in pairs.iter().take(100).enumerate() {
        if k > 0 { js.push(','); }
        write!(js, "{{\"pair_num\":{},\"a\":{},\"b\":{}}}", p, describe(n), m.filter(|&m| m != n).map_or("null".into(), describe)).unwrap();
    }
    js.push_str("]}");
    println!("{}", js);
    log("done".into());
}
