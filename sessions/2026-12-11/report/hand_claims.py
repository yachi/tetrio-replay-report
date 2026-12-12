"""Hand-written claims for 2026-12-11 — what a generator cannot say about this night.

**Five matches and 55 rounds, pinglamb 3-2 in matches and 29-26 in rounds** [C001][C010]. The
thirtieth session in date order and in arrival. **Every match was played to SEVEN.**

**C010: yachi led the rounds 20-15 over m1-m3 and pinglamb took m4-m5 14-6**, so the whole round
margin, and the match margin, is the last two matches. m1 yachi lost 6-7 in the thirteenth round
from 5-2 up [C011]; m4 he lost 5-7 after winning three in a row from 2-6 down [C014]; m5 pinglamb
won the first six rounds [C015].

**C002 is the regime split: pinglamb's attack per piece is the higher in both** — +3.33% in the
rounds each won, +9.94% in the rounds each lost. **C003**: yachi +25.91%, pinglamb +18.34%.

**C004 / C005 / C009 are the volume route, and it MORE than covered the gap.** pinglamb's attack
per piece is 6.45% above yachi's; yachi threw 548 more pieces, 10.40% more, and finished 125 lines
of attack AHEAD, 3.70% of pinglamb's total — and lost the series 2:3.

**C016: the APP leader per match is pinglamb in every match but m2.** **C017: the attack TOTAL
decided four of the five**, the exception m4, which yachi lost with more attack. **C018: yachi
cleared 70 MORE lines.**

**NO C007 IS MINTED.** pinglamb's per-match APP gap is −11.69% and +5.63% in yachi's two wins (m2,
m3) and +8.87%, +9.51% and +33.18% in his own three, so the ordering separates — but two wins among
five fall that way by chance 1 in C(5,2) = 1 in 10, closer to 09-11's degenerate 1 in 7 than to
09-17's 1 in 21, and the claim is not minted.
"""
from pipeline.claims.spec import (add, c_str, c_winner, conj, count_rounds, eq, ge_, gt,
                                  lit, lt, match_winner, mul, round_seq, score, sub,
                                  sum_round, sum_round_range, sum_round_where)

Y, P = "yachi", "pinglamb"

MATCHES = 5
# The windows C010 pins, as [lo, hi) match positions: m1-m3 yachi's, m4-m5 pinglamb's.
FIRST, LAST = (0, 3), (3, 5)


def atk(pl):
    return sum_round(pl, "garbage_attack")


def pieces(pl):
    return sum_round(pl, "pieces")


def gap_x100(na, da, nb, db, v):
    """(na/da) / (nb/db) is exactly (100 + v/100)% to the hundredth, FLOORED — i.e.
    `(10000+v)·nb·da <= 10000·na·db < (10001+v)·nb·da`."""
    lhs = mul(lit(10000), mul(na, db))
    rhs = mul(nb, da)
    return conj(ge_(lhs, mul(lit(10000 + v), rhs)), lt(lhs, mul(lit(10001 + v), rhs)))


def rate_x1000(num, den, v):
    """v == floor(1000 * num / den), as `v*den <= 1000*num < (v+1)*den`."""
    scaled = mul(lit(1000), num)
    return conj(ge_(scaled, mul(lit(v), den)), lt(scaled, mul(lit(v + 1), den)))


def won(pl, f):
    return sum_round_where(pl, f, c_winner(pl))


def lost(pl, f):
    """The rounds this player did not win — the opponent's `winner` cond, same rounds."""
    other = P if pl == Y else Y
    return sum_round_where(pl, f, c_winner(other))


def window(pl, f, lo, hi):
    return sum_round_range(pl, f, lo, hi)


def rounds_won_in(pl, lo_m, hi_m, n):
    """How many of matches [lo_m, hi_m)'s rounds `pl` won, as a window sum over `alive`
    (the survivor of a first-to-death round is its winner)."""
    return eq(window(pl, "alive", lo_m, hi_m), lit(n))


def window_rate_lt(a, b):
    """yachi's round-win RATE over window `a` is below his rate over window `b`, the
    denominators read out of the data as both players' `alive` sums."""
    ya = window(Y, "alive", *a)
    yb = window(Y, "alive", *b)
    ta = add(ya, window(P, "alive", *a))
    tb = add(yb, window(P, "alive", *b))
    return lt(mul(ya, tb), mul(yb, ta))


def app_leads(mi, leader):
    """`leader`'s attack per piece is strictly higher than the other's over match `mi`."""
    other = P if leader == Y else Y
    return gt(mul(window(leader, "garbage_attack", mi, mi + 1), window(other, "pieces", mi, mi + 1)),
              mul(window(other, "garbage_attack", mi, mi + 1), window(leader, "pieces", mi, mi + 1)))


def attack_leads(mi, leader):
    """`leader` landed strictly more attack than the other over match `mi`."""
    other = P if leader == Y else Y
    return gt(window(leader, "garbage_attack", mi, mi + 1),
              window(other, "garbage_attack", mi, mi + 1))


def match_seq(mi, winners):
    """Pin a whole match's round order — the only way to state a lead later given back."""
    return round_seq([(mi, ri) for ri in range(len(winners))], winners)


# Round winners in order, one string per match, 0-based match index. `Y` is yachi.
RUNS = [
    "PYYYPYYPPPPYP",   # m1   6-7  <- 5-2 up, lost four in a row, level 6-6, lost the thirteenth
    "YYYPYYPYPY",      # m2   7-3  <- 3-0 up, never trailed
    "YYPPYPPYPYYY",    # m3   7-5  <- 3-4 and 4-5 down, won the last three rounds
    "PPYPPPYPYYYP",    # m4   5-7  <- 2-6 down, won three in a row to 5-6, lost
    "PPPPPPYP",        # m5   1-7  <- pinglamb won the first six rounds
]

SCORES = [(6, 7), (7, 3), (7, 5), (5, 7), (1, 7)]   # (yachi, pinglamb)
WINNERS = [P, Y, Y, P, P]
APP_LEADER = [P, Y, P, P, P]
ATK_LEADER = [P, Y, Y, Y, P]

MATCH_CANTO = [
    ("第一場 yachi 5 比 2 領先，連輸四局變 5 比 6，追和 6 比 6，第十三局輸，6 比 7",
     "match 1: yachi led 5-2, lost four in a row to trail 5-6, levelled at 6-6 and lost the "
     "thirteenth round, 6-7"),
    ("第二場 yachi 頭三局全贏，冇落後過，7 比 3",
     "match 2: yachi won the first three rounds and never trailed, 7-3"),
    ("第三場 yachi 3 比 4、4 比 5 落後，最後三局連贏，7 比 5",
     "match 3: yachi trailed 3-4 and 4-5 and won the last three rounds, 7-5"),
    ("第四場 yachi 2 比 6 落後，連贏三局追到 5 比 6，最後一局輸，5 比 7",
     "match 4: yachi trailed 2-6, won three in a row to 5-6 and lost the last round, 5-7"),
    ("第五場 pinglamb 頭六局全贏，7 比 1",
     "match 5: pinglamb won the first six rounds, 7-1"),
]


def _seq_claims():
    out = []
    for mi, (run, (canto, gloss)) in enumerate(zip(RUNS, MATCH_CANTO)):
        out.append({
            "id": f"C{11 + mi:03d}",
            "category": "moment",
            "canto": canto,
            "english_gloss": gloss,
            "spec": match_seq(mi, [Y if ch == "Y" else P for ch in run]),
        })
    return out


CLAIMS = [
    {
        "id": "C001",
        "category": "score",
        "canto": "五場 match 全部打到先贏七局：pinglamb 贏第一、四、五場，yachi 贏第二、三場；"
                 "比數係 6:7、7:3、7:5、5:7、1:7",
        "english_gloss": "all five matches were first to seven; pinglamb won matches 1, 4 and 5 "
                         "and yachi matches 2 and 3; the scores were 6-7, 7-3, 7-5, 5-7 and 1-7",
        "spec": conj(*[conj(match_winner(mi, WINNERS[mi]),
                            eq(score(mi, Y), lit(SCORES[mi][0])),
                            eq(score(mi, P), lit(SCORES[mi][1])))
                       for mi in range(MATCHES)]),
    },
    {
        "id": "C002",
        "category": "style",
        "canto": "拆開贏同輸嘅局嚟睇，兩邊都係 pinglamb 每粒方塊嘅攻擊高：贏嗰啲局高 3.33%，"
                 "輸嗰啲局高 9.94%",
        "english_gloss": "pinglamb's attack per piece is the higher in both regimes: 3.33 percent "
                         "above yachi's in the rounds each won and 9.94 percent in the rounds each lost",
        "spec": conj(
            gap_x100(won(P, "garbage_attack"), won(P, "pieces"),
                     won(Y, "garbage_attack"), won(Y, "pieces"), 333),
            gap_x100(lost(P, "garbage_attack"), lost(P, "pieces"),
                     lost(Y, "garbage_attack"), lost(Y, "pieces"), 994),
        ),
    },
    {
        "id": "C003",
        "category": "style",
        "canto": "喺一個人自己身上講：兩個人贏嗰啲局每粒方塊嘅攻擊都高過自己輸嗰啲局——"
                 "yachi 高 25.91%，pinglamb 高 18.34%",
        "english_gloss": "each player's attack per piece is higher in the rounds he won than in "
                         "the rounds he lost — yachi by 25.91 percent and pinglamb by 18.34 percent",
        "spec": conj(
            gap_x100(won(Y, "garbage_attack"), won(Y, "pieces"),
                     lost(Y, "garbage_attack"), lost(Y, "pieces"), 2591),
            gap_x100(won(P, "garbage_attack"), won(P, "pieces"),
                     lost(P, "garbage_attack"), lost(P, "pieces"), 1834),
        ),
    },
    {
        "id": "C004",
        "category": "style",
        "canto": "成晚夾埋計，pinglamb 每粒方塊嘅攻擊高過 yachi 6.45%",
        "english_gloss": "over the whole session pinglamb's attack per piece is 6.45 percent "
                         "above yachi's",
        "spec": gap_x100(atk(P), pieces(P), atk(Y), pieces(Y), 645),
    },
    {
        "id": "C005",
        "category": "style",
        "canto": "yachi 全晚多疊咗 548 粒方塊，總攻擊多過 pinglamb 125 條，"
                 "即係 pinglamb 總攻擊嘅 3.70%",
        "english_gloss": "yachi placed 548 more pieces than pinglamb and landed 125 more lines of "
                         "attack, 3.70 percent of pinglamb's total",
        "spec": conj(
            eq(sub(pieces(Y), pieces(P)), lit(548)),
            eq(sub(atk(Y), atk(P)), lit(125)),
            ge_(mul(lit(10000), sub(atk(Y), atk(P))), mul(lit(370), atk(P))),
            lt(mul(lit(10000), sub(atk(Y), atk(P))), mul(lit(371), atk(P))),
        ),
    },
    {
        "id": "C006",
        "category": "style",
        "canto": "全晚有 11 局頂到上天花板收場：yachi 7 局，pinglamb 4 局",
        "english_gloss": "eleven rounds ended in a topout: seven yachi's, four pinglamb's",
        "spec": conj(
            eq(count_rounds(c_str(Y, "gameoverreason", "topout")), lit(7)),
            eq(count_rounds(c_str(P, "gameoverreason", "topout")), lit(4)),
        ),
    },
    {
        "id": "C008",
        "category": "style",
        "canto": "每粒方塊要按幾多下（KPP）兩個人差唔多：yachi 3.563 下，pinglamb 3.572 下",
        "english_gloss": "keypresses per piece are close: yachi 3.563 and pinglamb 3.572",
        "spec": conj(
            rate_x1000(sum_round(Y, "inputs"), pieces(Y), 3563),
            rate_x1000(sum_round(P, "inputs"), pieces(P), 3572),
        ),
    },
    {
        "id": "C009",
        "category": "style",
        "canto": "yachi 嗰 548 粒方塊盈餘，即係多過 pinglamb 10.40%——換返做每粒方塊嘅攻擊，"
                 "呢條路最多填返 10.40 個百分點，大過 C004 個 6.45% 窿超過 3.9 個百分點",
        "english_gloss": "yachi's piece count is 10.40 percent above pinglamb's, more than 3.9 "
                         "points above the 6.45 percent attack-per-piece gap C004 pins",
        "spec": conj(
            ge_(mul(lit(10000), pieces(Y)), mul(lit(11040), pieces(P))),
            lt(mul(lit(10000), pieces(Y)), mul(lit(11041), pieces(P))),
            gt(sub(mul(lit(10000), pieces(Y)), mul(lit(10000), pieces(P))),
               mul(lit(1035), pieces(P))),
        ),
    },
    {
        "id": "C010",
        "category": "score",
        "canto": "逐局計 pinglamb 29 比 26。頭三場 match 局數 yachi 20 比 15 領先，"
                 "最後兩場 pinglamb 14 比 6",
        "english_gloss": "pinglamb won the rounds 29 to 26; matches 1-3 went 20-15 to yachi and "
                         "matches 4-5 went 14-6 to pinglamb",
        "spec": conj(
            rounds_won_in(Y, 0, MATCHES, 26),
            rounds_won_in(P, 0, MATCHES, 29),
            rounds_won_in(Y, *FIRST, 20), rounds_won_in(P, *FIRST, 15),
            rounds_won_in(Y, *LAST, 6), rounds_won_in(P, *LAST, 14),
        ),
    },
] + _seq_claims() + [
    {
        "id": "C016",
        "category": "style",
        "canto": "逐場計每粒方塊嘅攻擊，除咗第二場 yachi 高，其餘四場都係 pinglamb 高——"
                 "即係 yachi 贏嘅第三場每粒攻擊都低過對手",
        "english_gloss": "per match, pinglamb's attack per piece is the higher in every match but "
                         "match 2, so yachi won match 3 with the lower attack per piece",
        "spec": conj(*[app_leads(mi, APP_LEADER[mi]) for mi in range(MATCHES)]),
    },
    {
        "id": "C017",
        "category": "style",
        "canto": "逐場計總攻擊，五場有四場係打得多嗰個贏，例外係第四場：yachi 打多咗都輸",
        "english_gloss": "the player with more attack won four of the five matches; the exception "
                         "is match 4, which yachi lost with more attack",
        "spec": conj(*[conj(match_winner(mi, WINNERS[mi]), attack_leads(mi, ATK_LEADER[mi]))
                       for mi in range(MATCHES)]),
    },
    {
        "id": "C018",
        "category": "style",
        "canto": "yachi 全晚清咗 3102 行，多過 pinglamb 嘅 3032 行 70 行",
        "english_gloss": "yachi cleared 70 more lines than pinglamb, 3102 to 3032",
        "spec": conj(eq(sum_round(Y, "lines"), lit(3102)), eq(sum_round(P, "lines"), lit(3032))),
    },
]
