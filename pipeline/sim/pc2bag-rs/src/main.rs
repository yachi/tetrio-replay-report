//! pc2bag: every bag-1 opening (hold allowed) from which bag 2 can make a 4-line Perfect Clear.
//!
//! CONSTRUCTED, not corpus data. One-off enumerator run on CI; writes one JSON to stdout.
//!
//! - The PC frame is 4 rows. Placements are the engine's movegen without 180 (`Gen::EngineNo180`),
//!   which includes tucks and spins, so there is no soft-drop limit.
//! - No region pruning: the PC solver's `regions_ok` rule (every empty region a multiple of 4
//!   cells) is unsound across line clears, so G is built unpruned.
//! - Sharded: `pc2bag shard <s> <n>` keeps level-1 node i of G only when i % n == s and prints one
//!   line per completable opener (key, B1 bits, a sample order, its build). Every build order
//!   starts at exactly one level-1 node, so B1 is the OR over shards. `pc2bag merge <files>`
//!   unions the shards and writes the JSON.
//! - A bag-1 game that held a piece and placed all seven (the held one when bag 2's first piece
//!   arrives) ends with that bag-2 piece in hold, which reaches the same bag-2 sequences as an
//!   empty hold; R1 files it under the empty-hold key too.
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

fn tables(ps: &[[u8; 7]]) -> (HashMap<u32, Bits>, Vec<Bits>) {
    // R1: bag-1 placed order + final hold -> o1 set.
    let mut r1: HashMap<u32, Bits> = HashMap::new();
    let mut out = Vec::new();
    for (o, seq) in ps.iter().enumerate() {
        out.clear(); sim(seq, 0, NONE, 0, 0, None, &mut out);
        for &(code, hold) in &out {
            set(r1.entry(code * 8 + tag(hold)).or_insert([0; W]), o);
            // Held piece placed when bag 2 arrives: seven placed, an empty-hold equivalent.
            if hold != NONE { set(r1.entry((code * 8 + hold as u32 + 1) * 8).or_insert([0; W]), o); }
        }
    }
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
    (r1, r2)
}

fn opener_hold(k: u64) -> u8 {
    let mask = ((k >> 44) & 127) as u8;
    if mask == 127 { NONE } else { (0..7u8).find(|c| mask >> c & 1 == 0).unwrap() }
}
/// Bag-2 orders that complete the opener, and the completing kind sequences.
fn c2_of(k: u64, r2: &[Bits], memo: &mut Memo) -> (Bits, Rc<Vec<u16>>) {
    let (rows, h, _) = decode(k);
    let t = tag(opener_hold(k));
    let seqs = complete(&rows, h, memo);
    let mut b: Bits = [0; W];
    for &s in seqs.iter() { or(&mut b, &r2[(t * 4096 + s as u32) as usize]); }
    (b, seqs)
}

fn shard(s: usize, n: usize, table: Option<&str>) {
    let t0 = std::time::Instant::now();
    let log = |m: String| eprintln!("[{:7.1}s] shard {}/{} {}", t0.elapsed().as_secs_f64(), s, n, m);
    let ps = perms();
    let (r1, r2) = tables(&ps);
    log("tables done".into());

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
        if k == 0 {
            // Keep this shard's level-1 nodes only.
            let total = nl.keys.len();
            let mut remap = vec![u32::MAX; total];
            let mut kl = Level { keys: vec![], parent: vec![], children: vec![] };
            for j in 0..total {
                if j % n != s { continue; }
                remap[j] = kl.keys.len() as u32; kl.keys.push(nl.keys[j]); kl.parent.push(nl.parent[j]);
            }
            for ch in ch_all.iter_mut() {
                ch.retain(|&(_, j)| remap[j as usize] != u32::MAX);
                for e in ch.iter_mut() { e.1 = remap[e.1 as usize]; }
            }
            log(format!("level 1 nodes {} of {}", kl.keys.len(), total));
            nl = kl;
        } else {
            log(format!("level {} nodes {}", k + 1, nl.keys.len()));
        }
        levels[k].children = ch_all;
        levels.push(nl);
    }
    levels[7].children = vec![vec![]; levels[7].keys.len()];

    let mut memo: Memo = HashMap::new();
    let tab = table.map(load_table);
    let mut good: [Vec<bool>; 8] = Default::default();
    let mut bcache: HashMap<u64, [u64; 7], pc_solver_rs::solver::FxBuild> = HashMap::default();
    for lv in [7usize, 6] {
        good[lv] = levels[lv].keys.iter().map(|&kk| {
            if lv == 6 { let need = { let (r, h, _) = decode(kk); (10 * h - filled(&r)) / 4 }; assert_eq!(need, 4); }
            match &tab {
                None => pop(&c2_of(kk, &r2, &mut memo).0) > 0,
                Some(t) if lv == 7 => flags(t, kk & ((1 << 44) - 1)) >> 56 & 1 != 0,
                Some(t) => {
                    // The child flags depend on the board alone, not on which pieces made it,
                    // so their union per placed piece is cached by board key.
                    let (rows, h, _) = decode(kk);
                    let th = tag(opener_hold(kk));
                    let u = bcache.entry(bkey(&rows, h)).or_insert_with(|| {
                        let mut u = [0u64; 7];
                        for c in 0..7u8 {
                            for cells in placements(GEN, &rows, PIECES[c as usize], h).iter() {
                                let nh = apply(&rows, cells, h, &mut buf);
                                u[c as usize] |= flags(t, bkey(&buf, nh));
                            }
                        }
                        u
                    });
                    (0..7u32).any(|c| u[c as usize] >> (th * 7 + c) & 1 != 0)
                }
            }
        }).collect();
        log(format!("level {} completable {} (memo {}, boards {})", lv, good[lv].iter().filter(|&&g| g).count(), memo.len(), bcache.len()));
    }
    let mut useful: Vec<Vec<bool>> = levels.iter().map(|l| vec![false; l.keys.len()]).collect();
    for k in (0..8).rev() {
        for i in 0..levels[k].keys.len() {
            let mut u = (k == 7 || k == 6) && good[k][i];
            if !u { u = levels[k].children[i].iter().any(|&(_, j)| useful[k + 1][j as usize]); }
            useful[k][i] = u;
        }
    }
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
    }
    let mut out = String::new();
    let mut cnt = 0;
    for lv in [7usize, 6] {
        for i in 0..levels[lv].keys.len() {
            if !good[lv][i] { continue; }
            let kk = levels[lv].keys[i];
            let t = tag(opener_hold(kk));
            let pl = &pm[lv][i];
            assert!(!pl.is_empty());
            let mut b: Bits = [0; W];
            for &p in pl { or(&mut b, r1.get(&(p * 8 + t)).expect("R1 key missing")); }
            let mut chain = Vec::new();
            let (mut l, mut j) = (lv, i as u32);
            while l > 0 { let (p, c, cells) = levels[l].parent[j as usize]; chain.push((c, cells)); j = p; l -= 1; }
            chain.reverse();
            write!(out, "{:x} ", kk).unwrap();
            for w in b.iter() { write!(out, "{:016x}", w).unwrap(); }
            write!(out, " {} ", pl[0]).unwrap();
            for (q, (c, cells)) in chain.iter().enumerate() {
                if q > 0 { out.push('/'); }
                write!(out, "{}:{},{},{},{}", c, cells[0], cells[1], cells[2], cells[3]).unwrap();
            }
            out.push('\n'); cnt += 1;
        }
    }
    print!("{}", out);
    log(format!("openers {}", cnt));
}

struct Opener { key: u64, hold: u8, b1: Box<Bits>, c2: Box<Bits>, nb1: u64, nc2: u64, sample: u32, chain: Vec<(u8, [u8; 4])>, seqs: Rc<Vec<u16>> }

fn merge(files: &[String]) {
    let t0 = std::time::Instant::now();
    let log = |m: String| eprintln!("[{:7.1}s] merge {}", t0.elapsed().as_secs_f64(), m);
    let ps = perms();
    let (_r1, r2) = tables(&ps);
    let mut files = files.to_vec(); files.sort();
    let mut by: HashMap<u64, (Bits, u32, Vec<(u8, [u8; 4])>)> = HashMap::new();
    let mut lines = 0u64;
    for f in &files {
        let txt = std::fs::read_to_string(f).expect("read shard");
        for line in txt.lines() {
            let mut it = line.split(' ');
            let kk = u64::from_str_radix(it.next().unwrap(), 16).unwrap();
            let hx = it.next().unwrap(); assert_eq!(hx.len(), 16 * W);
            let mut b: Bits = [0; W];
            for w in 0..W { b[w] = u64::from_str_radix(&hx[16 * w..16 * w + 16], 16).unwrap(); }
            let sample: u32 = it.next().unwrap().parse().unwrap();
            let chain: Vec<(u8, [u8; 4])> = it.next().unwrap().split('/').map(|st| {
                let (c, r) = st.split_once(':').unwrap();
                let v: Vec<u8> = r.split(',').map(|x| x.parse().unwrap()).collect();
                (c.parse().unwrap(), [v[0], v[1], v[2], v[3]])
            }).collect();
            lines += 1;
            match by.get_mut(&kk) {
                Some(e) => { or(&mut e.0, &b); e.1 = e.1.min(sample); }
                None => { by.insert(kk, (b, sample, chain)); }
            }
        }
    }
    log(format!("shards {} lines {} openers {}", files.len(), lines, by.len()));
    let mut keys: Vec<u64> = by.keys().copied().collect(); keys.sort();
    let mut memo: Memo = HashMap::new();
    let mut ops: Vec<Opener> = Vec::new();
    for kk in keys {
        let (b, sample, chain) = by.remove(&kk).unwrap();
        let (c2, seqs) = c2_of(kk, &r2, &mut memo);
        let (nb1, nc2) = (pop(&b), pop(&c2));
        assert!(nb1 > 0 && nc2 > 0);
        ops.push(Opener { key: kk, hold: opener_hold(kk), b1: Box::new(b), c2: Box::new(c2), nb1, nc2, sample, chain, seqs });
    }

    // Mirrors.
    let okey = |rows: &[u16], h: i32, hold: u8| bkey(rows, h) | (tag(hold) as u64) << 44;
    let mut omap: HashMap<u64, usize> = HashMap::new();
    for (n, o) in ops.iter().enumerate() { let (rows, h, _) = decode(o.key); omap.insert(okey(&rows, h, o.hold), n); }
    let mirror: Vec<Option<usize>> = ops.iter().map(|o| {
        let (rows, h, _) = decode(o.key);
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

    let mut best = vec![0u64; NP];
    let mut uni: Vec<Bits> = vec![[0; W]; NP];
    for o in &ops {
        for o1 in 0..NP { if get(&o.b1, o1) { best[o1] = best[o1].max(o.nc2); or(&mut uni[o1], &o.c2); } }
    }
    let best_num: u64 = best.iter().sum();
    let full_num: u64 = uni.iter().map(pop).sum();
    let o1_any = best.iter().filter(|&&b| b > 0).count();
    log(format!("best {} full {} o1_any {}", best_num, full_num, o1_any));

    let mut order: Vec<usize> = (0..ops.len()).collect();
    order.sort_by_key(|&n| (std::cmp::Reverse(ops[n].nb1 * ops[n].nc2), ops[n].key));
    let mut pairs: Vec<(u64, usize, Option<usize>)> = Vec::new();
    for n in 0..ops.len() {
        match mirror[n] { Some(m) if m < n => continue, m => pairs.push((pair_num(n, m), n, m)) }
    }
    pairs.sort_by_key(|&(p, n, _)| (std::cmp::Reverse(p), n));

    let describe = |n: usize| -> String {
        let o = &ops[n];
        let mut g: Grid = vec![]; let (mut rows, mut h) = (Vec::<u16>::new(), 4);
        let mut b = Vec::new();
        for (c, cells) in &o.chain { let nh = apply(&rows, cells, h, &mut b); g = gapply(&g, cells, h, PIECES[*c as usize]); rows = b.clone(); h = nh; gcheck(&g, &rows); }
        let (kr, kh, _) = decode(o.key);
        assert_eq!((kr, kh), (rows.clone(), h));
        let t = tag(o.hold);
        let (bs, bc) = o.seqs.iter().map(|&s| (s, pop(&r2[(t * 4096 + s as u32) as usize]))).max_by_key(|&(s, c)| (c, std::cmp::Reverse(s))).unwrap();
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
        let mut build = String::new();
        for (k, (c, cells)) in o.chain.iter().enumerate() { if k > 0 { build.push(','); } write!(build, "{{\"piece\":\"{}\",\"cells\":{:?}}}", PIECES[*c as usize] as char, cells).unwrap(); }
        format!("{{\"id\":{},\"grid\":{},\"rows\":{:?},\"h\":{},\"hold\":{},\"b1\":{},\"c2\":{},\"single_num\":{},\"mirror\":{},\"symmetric\":{},\"mirror_b1\":{},\"mirror_c2\":{},\"pair_num\":{},\"sample_order\":\"{}\",\"build\":[{}],\"pc_seq\":\"{}\",\"pc_seq_o2\":{},\"n_pc_seqs\":{},\"pc_steps\":[{}]}}",
            n, gjson(&g), rows, h, hold, o.nb1, o.nc2, o.nb1 * o.nc2, m.map_or("null".into(), |m| m.to_string()), m == Some(n), mb1, mc2, pair_num(n, m),
            letters(o.sample), build, letters(bs as u32), bc, o.seqs.len(), st)
    };

    let mut js = String::new();
    let n7 = ops.iter().filter(|o| o.hold == NONE).count();
    write!(js, "{{\"schema\":\"pc2bag/1\",\"constructed\":true,\"report_eligible\":false,\"gen\":\"engine_no180\",\"frame_rows\":4,\"den\":{},\"shards\":{},", NP * NP, files.len()).unwrap();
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

// ── Backward search ──
// Same graph, walked from the far end: an edge child <- pred by kind c exists iff placing c on
// pred (frame ph) gives child. A predecessor re-inserts the rows the placement cleared (full rows
// at any positions P among ph = h + |P| rows, every P row holding a cell of the piece), removes
// the piece's cells, and is then VERIFIED against the same no-180 movegen and `apply`, so every
// recorded edge is a forward edge. h stays in every key.

type Shapes = Vec<Vec<Vec<(u8, u8)>>>;
fn shapes() -> Shapes {
    (0..7u8).map(|c| {
        let mut v: Vec<Vec<(u8, u8)>> = placements(GEN, &[], PIECES[c as usize], 4).iter().map(|cells| {
            let xs: Vec<u8> = cells.iter().map(|&q| q % 10).collect();
            let ys: Vec<u8> = cells.iter().map(|&q| q / 10).collect();
            let (mx, my) = (*xs.iter().min().unwrap(), *ys.iter().min().unwrap());
            let mut o: Vec<(u8, u8)> = cells.iter().map(|&q| (q % 10 - mx, q / 10 - my)).collect();
            o.sort_unstable(); o
        }).collect();
        v.sort_unstable(); v.dedup(); v
    }).collect()
}

/// Every pred board (rows, frame) and cells with apply(pred, cells, frame) == (rows, h).
fn preds(rows: &[u16], h: i32, c: u8, sh: &Shapes) -> Vec<(Vec<u16>, i32, [u8; 4])> {
    let mut out = Vec::new();
    let mut buf = Vec::new();
    for ph in h..=4 {
        let j = (ph - h) as u32;
        for pm in 0u32..(1 << ph) {
            if pm.count_ones() != j { continue; }
            let mut e: Vec<u16> = Vec::with_capacity(ph as usize);
            let mut ci = 0usize;
            for y in 0..ph { if pm >> y & 1 != 0 { e.push(1023); } else { e.push(rows.get(ci).copied().unwrap_or(0)); ci += 1; } }
            for s in &sh[c as usize] {
                let w = s.iter().map(|p| p.0).max().unwrap() + 1;
                let hh = s.iter().map(|p| p.1).max().unwrap() + 1;
                if hh as i32 > ph { continue; }
                for oy in 0..=(ph as u8 - hh) {
                    for ox in 0..=(10 - w) {
                        if !s.iter().all(|&(dx, dy)| e[(oy + dy) as usize] >> (ox + dx) & 1 != 0) { continue; }
                        if !(0..ph).all(|y| pm >> y & 1 == 0 || s.iter().any(|&(_, dy)| (oy + dy) as i32 == y)) { continue; }
                        let mut pr = e.clone();
                        let mut cells = [0u8; 4];
                        for (q, &(dx, dy)) in s.iter().enumerate() { pr[(oy + dy) as usize] &= !(1 << (ox + dx)); cells[q] = (oy + dy) * 10 + ox + dx; }
                        cells.sort_unstable();
                        while pr.last() == Some(&0) { pr.pop(); }
                        let ok = placements(GEN, &pr, PIECES[c as usize], ph).iter().any(|p| { let mut q = *p; q.sort_unstable(); q == cells });
                        if !ok { continue; }
                        let nh = apply(&pr, &cells, ph, &mut buf);
                        assert!(nh == h && buf.as_slice() == rows, "pred does not apply back");
                        out.push((pr, ph, cells));
                    }
                }
            }
        }
    }
    out
}

/// One backward step over every board of `prev` on all cores: each pred board gets the OR of
/// `lift(c, seqs)` over its edges.
fn back_step<S: Sync, N: Send + Copy>(prev: &[(u64, S)], sh: &Shapes, zero: N, lift: impl Fn(u8, &S) -> N + Sync, orf: impl Fn(&mut N, &N) + Sync) -> Vec<(u64, N)> {
    let th = std::thread::available_parallelism().map_or(4, |n| n.get());
    let chunk = ((prev.len() + th - 1) / th).max(1);
    let (lift, orf) = (&lift, &orf);
    let maps: Vec<HashMap<u64, N>> = std::thread::scope(|sc| {
        let hs: Vec<_> = prev.chunks(chunk).map(|part| sc.spawn(move || {
            let mut m: HashMap<u64, N> = HashMap::new();
            for (k, s) in part {
                let (rows, h, _) = decode(*k);
                for c in 0..7u8 {
                    let v = lift(c, s);
                    for (pr, ph, _) in preds(&rows, h, c, sh) { orf(m.entry(bkey(&pr, ph)).or_insert(zero), &v); }
                }
            }
            m
        })).collect();
        hs.into_iter().map(|h| h.join().unwrap()).collect()
    });
    let mut all: HashMap<u64, N> = HashMap::new();
    for m in maps { for (k, v) in m { orf(all.entry(k).or_insert(zero), &v); } }
    let mut out: Vec<(u64, N)> = all.into_iter().collect();
    out.sort_unstable_by_key(|e| e.0);
    out
}

/// The bag-2 end table, built backward from the empty board: every board with a 3-piece
/// completion (key bkey) and flags. Bit 56: some completing sequence s has r2[s] (hold empty,
/// 3 pieces) nonempty. Bit t*7+c (t = hold tag 1..7, c = kind): some completing sequence s3 has
/// r2[t*4096 + (c+1)*512 + s3] nonempty, i.e. placing c onto a level-6 board whose child is this
/// board starts a 4-piece completion some bag-2 order allows. Exact because
/// complete(B) = U_c U_(placements of c) {(c+1)*512 + s3 : s3 in complete(child)}.
fn cands(out: &str) {
    let t0 = std::time::Instant::now();
    let log = |m: String| eprintln!("[{:7.1}s] cands {}", t0.elapsed().as_secs_f64(), m);
    let ps = perms();
    let (_r1, r2) = tables(&ps);
    let sh = shapes();
    let s0: Vec<(u64, u8)> = vec![(bkey(&[], 0), 1)];
    let s1 = back_step(&s0, &sh, 0u8, |c, s| s << (c + 1), |a, b| *a |= *b);
    log(format!("depth 1 boards {}", s1.len()));
    let s2 = back_step(&s1, &sh, 0u64, |c, s| (*s as u64) << (8 * (c as u32 + 1)), |a, b| *a |= *b);
    log(format!("depth 2 boards {}", s2.len()));
    let s3 = back_step(&s2, &sh, [0u64; 8], |c, s| { let mut v = [0u64; 8]; v[c as usize + 1] = *s; v }, |a, b| for i in 0..8 { a[i] |= b[i]; });
    log(format!("depth 3 boards {}", s3.len()));
    let mut masks = [[0u64; 8]; 57];
    for s in 0..512usize { if pop(&r2[s]) > 0 { masks[56][s >> 6] |= 1 << (s & 63); } }
    for t in 1..8usize { for c in 0..7usize { for s in 0..512usize {
        if pop(&r2[t * 4096 + (c + 1) * 512 + s]) > 0 { masks[t * 7 + c][s >> 6] |= 1 << (s & 63); }
    } } }
    let mut bytes = Vec::with_capacity(s3.len() * 16);
    let mut n = 0u64;
    for (k, v) in &s3 {
        let mut f = 0u64;
        for (bit, m) in masks.iter().enumerate() { if (0..8).any(|i| v[i] & m[i] != 0) { f |= 1 << bit; } }
        if f == 0 { continue; }
        bytes.extend_from_slice(&k.to_le_bytes()); bytes.extend_from_slice(&f.to_le_bytes()); n += 1;
    }
    std::fs::write(out, &bytes).expect("write table");
    log(format!("table entries {}", n));
}

type Table = HashMap<u64, u64, pc_solver_rs::solver::FxBuild>;
fn load_table(path: &str) -> Table {
    let b = std::fs::read(path).expect("read table");
    assert_eq!(b.len() % 16, 0);
    let t: Vec<(u64, u64)> = b.chunks(16).map(|c| (u64::from_le_bytes(c[..8].try_into().unwrap()), u64::from_le_bytes(c[8..].try_into().unwrap()))).collect();
    assert!(t.windows(2).all(|w| w[0].0 < w[1].0), "table not sorted");
    t.into_iter().collect()
}
fn flags(t: &Table, k: u64) -> u64 { t.get(&k).copied().unwrap_or(0) }

/// Union shard lines by key (OR the bits, min the sample).
fn load(files: &[String]) -> HashMap<u64, (Bits, u32)> {
    let mut by: HashMap<u64, (Bits, u32)> = HashMap::new();
    for f in files {
        for line in std::fs::read_to_string(f).expect("read").lines() {
            let mut it = line.split(' ');
            let kk = u64::from_str_radix(it.next().unwrap(), 16).unwrap();
            let hx = it.next().unwrap(); assert_eq!(hx.len(), 16 * W);
            let mut b: Bits = [0; W];
            for w in 0..W { b[w] = u64::from_str_radix(&hx[16 * w..16 * w + 16], 16).unwrap(); }
            let sample: u32 = it.next().unwrap().parse().unwrap();
            match by.get_mut(&kk) { Some(e) => { or(&mut e.0, &b); e.1 = e.1.min(sample); } None => { by.insert(kk, (b, sample)); } }
        }
    }
    by
}

/// Exact comparison of two shard sets: same opener keys, same B1 bits, same sample.
fn cmp(args: &[String]) {
    let sep = args.iter().position(|a| a == "--").expect("cmp <old...> -- <new...>");
    assert!(sep > 0 && sep + 1 < args.len(), "cmp needs files on both sides of --");
    let (a, b) = (load(&args[..sep]), load(&args[sep + 1..]));
    assert!(!a.is_empty() && !b.is_empty(), "cmp: an empty side compares nothing");
    let mut bad = 0u64;
    let mut only_a: Vec<u64> = a.keys().filter(|k| !b.contains_key(k)).copied().collect();
    let mut only_b: Vec<u64> = b.keys().filter(|k| !a.contains_key(k)).copied().collect();
    only_a.sort(); only_b.sort();
    let (mut dbits, mut dsample, mut nb1) = (0u64, 0u64, 0u64);
    for (k, (ba, sa)) in &a {
        if let Some((bb, sb)) = b.get(k) {
            nb1 += pop(ba);
            if ba != bb { dbits += 1; if bad < 10 { eprintln!("bits differ {:x}: {} vs {}", k, pop(ba), pop(bb)); bad += 1; } }
            if sa != sb { dsample += 1; if bad < 10 { eprintln!("sample differ {:x}: {} vs {}", k, sa, sb); bad += 1; } }
        }
    }
    for k in only_a.iter().take(5) { eprintln!("only old {:x}", k); }
    for k in only_b.iter().take(5) { eprintln!("only new {:x}", k); }
    println!("old {} new {} only_old {} only_new {} bits_differ {} sample_differ {} sum_b1 {}", a.len(), b.len(), only_a.len(), only_b.len(), dbits, dsample, nb1);
    if !only_a.is_empty() || !only_b.is_empty() || dbits > 0 || dsample > 0 { println!("MISMATCH"); std::process::exit(1); }
    println!("IDENTICAL");
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    match a.get(1).map(|s| s.as_str()) {
        Some("shard") => shard(a[2].parse().unwrap(), a[3].parse().unwrap(), a.get(4).map(|s| s.as_str())),
        Some("cands") => cands(&a[2]),
        Some("merge") => merge(&a[2..]),
        Some("cmp") => cmp(&a[2..]),
        _ => { eprintln!("usage: pc2bag cands <table> | pc2bag shard <s> <n> [table] | pc2bag merge <files...> | pc2bag cmp <old...> -- <new...>"); std::process::exit(2); }
    }
}
