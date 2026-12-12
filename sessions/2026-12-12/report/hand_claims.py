"""Hand-written claims for 2026-12-12 — what a generator cannot say about this night.

**Ten matches and 117 rounds, pinglamb 6-4 in matches and 65-52 in rounds** [C001][C010]. The
thirty-first session in date order and in arrival, the day after 2026-12-11. **Every match was
played to SEVEN**, and four of the ten went to the thirteenth round.

**C010 cuts the night in three: m1-m2 12-13, m3-m6 14-28 (pinglamb won all four), m7-m10 26-24
(yachi won three of the four).** So the whole round margin and the match margin are the middle
stretch.

**C002**: pinglamb's attack per piece is the higher in both regimes, +2.06% in the rounds each
won and +6.39% in the rounds each lost. **C003**: yachi +19.79%, pinglamb +14.92%.

**C004 / C005 / C009 are the volume route, and it fell 0.25 points short.** pinglamb's attack per
piece is 7.08% above yachi's; yachi threw 772 more pieces, 6.83% more, and finished 17 lines of
attack behind, 0.23% of pinglamb's total.

**C021: the APP leader per match is pinglamb in every match but m2 and m8.** **C022: the attack
TOTAL decided all ten**, so yachi won m7 and m10 on volume against a higher pinglamb APP.
**C023: yachi cleared 41 MORE lines.**

**NO C007 IS MINTED.** pinglamb's per-match APP gap is −2.54%, −2.17%, +2.57% and +8.25% in
yachi's four wins and +7.28% to +18.66% in his own six; m10 (+8.25) sits above m1 (+7.28) and m9
(+7.29), so the ordering interleaves.
"""
from pipeline.claims.spec import (add, c_str, c_winner, conj, count_rounds, eq, ge_, gt,
                                  lit, lt, match_winner, mul, round_seq, score, sub,
                                  sum_round, sum_round_range, sum_round_where)

Y, P = "yachi", "pinglamb"

MATCHES = 10
# The windows C010 pins, as [lo, hi) match positions.
OPEN, MID, LAST = (0, 2), (2, 6), (6, 10)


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
    "YPPYYPYPPYPP",    # m1   5-7
    "PYPYYYPPYYPPY",   # m2   7-6  <- 6-4 up, caught at 6-6, won the thirteenth
    "YPPPPPYPP",       # m3   2-7  <- pinglamb won five in a row from 1-0 down
    "PYPYPPPYPP",      # m4   3-7
    "PPYYYPPPPP",      # m5   3-7  <- 3-2 up, lost the last five
    "PPYYPYYPPPYYP",   # m6   6-7  <- 4-6 down, levelled 6-6, lost the thirteenth
    "YYPYYYPPYPPPY",   # m7   7-6  <- 5-1 up, caught at 6-6, won the thirteenth
    "PPYYYPYPYYPPY",   # m8   7-6  <- 6-4 up, caught at 6-6, won the thirteenth
    "PYYPPPYYPPYP",    # m9   5-7
    "PYYPPYYPPYYY",    # m10  7-5  <- 4-5 down, won the last three rounds
]

SCORES = [(5, 7), (7, 6), (2, 7), (3, 7), (3, 7), (6, 7), (7, 6), (7, 6), (5, 7), (7, 5)]
WINNERS = [P, Y, P, P, P, P, Y, Y, P, Y]
APP_LEADER = [P, Y, P, P, P, P, P, Y, P, P]
ATK_LEADER = WINNERS

MATCH_CANTO = [
    ("第一場打到 5 比 5，pinglamb 贏最後兩局，5 比 7",
     "match 1: level at 5-5, pinglamb won the last two rounds, 5-7"),
    ("第二場 yachi 6 比 4 領先，俾 pinglamb 追和 6 比 6，第十三局贏，7 比 6",
     "match 2: yachi led 6-4, was caught at 6-6 and won the thirteenth round, 7-6"),
    ("第三場 yachi 贏第一局之後，pinglamb 連贏五局，2 比 7",
     "match 3: after yachi won the first round pinglamb won five in a row, 2-7"),
    ("第四場打到 2 比 2，pinglamb 連贏三局，3 比 7",
     "match 4: level at 2-2, pinglamb won three in a row, 3-7"),
    ("第五場 yachi 3 比 2 領先，pinglamb 最後五局全贏，3 比 7",
     "match 5: yachi led 3-2 and pinglamb won the last five rounds, 3-7"),
    ("第六場 yachi 4 比 6 落後，連贏兩局追和 6 比 6，第十三局輸，6 比 7",
     "match 6: yachi trailed 4-6, won two in a row to 6-6 and lost the thirteenth round, 6-7"),
    ("第七場 yachi 5 比 1 領先，俾 pinglamb 追和 6 比 6，第十三局贏，7 比 6",
     "match 7: yachi led 5-1, was caught at 6-6 and won the thirteenth round, 7-6"),
    ("第八場 yachi 6 比 4 領先，俾 pinglamb 追和 6 比 6，第十三局贏，7 比 6",
     "match 8: yachi led 6-4, was caught at 6-6 and won the thirteenth round, 7-6"),
    ("第九場打到 4 比 4，pinglamb 贏兩局，5 比 7",
     "match 9: level at 4-4, pinglamb won two rounds, 5-7"),
    ("第十場 yachi 4 比 5 落後，最後三局連贏，7 比 5",
     "match 10: yachi trailed 4-5 and won the last three rounds, 7-5"),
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
        "canto": "十場 match 全部打到先贏七局：yachi 贏第二、七、八、十場，其餘六場 pinglamb 贏；"
                 "比數係 5:7、7:6、2:7、3:7、3:7、6:7、7:6、7:6、5:7、7:5",
        "english_gloss": "all ten matches were first to seven; yachi won matches 2, 7, 8 and 10 and "
                         "pinglamb the other six; the scores were 5-7, 7-6, 2-7, 3-7, 3-7, 6-7, 7-6, "
                         "7-6, 5-7 and 7-5",
        "spec": conj(*[conj(match_winner(mi, WINNERS[mi]),
                            eq(score(mi, Y), lit(SCORES[mi][0])),
                            eq(score(mi, P), lit(SCORES[mi][1])))
                       for mi in range(MATCHES)]),
    },
    {
        "id": "C002",
        "category": "style",
        "canto": "拆開贏同輸嘅局嚟睇，兩邊都係 pinglamb 每粒方塊嘅攻擊高：贏嗰啲局高 2.06%，"
                 "輸嗰啲局高 6.39%",
        "english_gloss": "pinglamb's attack per piece is the higher in both regimes: 2.06 percent "
                         "above yachi's in the rounds each won and 6.39 percent in the rounds each lost",
        "spec": conj(
            gap_x100(won(P, "garbage_attack"), won(P, "pieces"),
                     won(Y, "garbage_attack"), won(Y, "pieces"), 206),
            gap_x100(lost(P, "garbage_attack"), lost(P, "pieces"),
                     lost(Y, "garbage_attack"), lost(Y, "pieces"), 639),
        ),
    },
    {
        "id": "C003",
        "category": "style",
        "canto": "喺一個人自己身上講：兩個人贏嗰啲局每粒方塊嘅攻擊都高過自己輸嗰啲局——"
                 "yachi 高 19.79%，pinglamb 高 14.92%",
        "english_gloss": "each player's attack per piece is higher in the rounds he won than in "
                         "the rounds he lost — yachi by 19.79 percent and pinglamb by 14.92 percent",
        "spec": conj(
            gap_x100(won(Y, "garbage_attack"), won(Y, "pieces"),
                     lost(Y, "garbage_attack"), lost(Y, "pieces"), 1979),
            gap_x100(won(P, "garbage_attack"), won(P, "pieces"),
                     lost(P, "garbage_attack"), lost(P, "pieces"), 1492),
        ),
    },
    {
        "id": "C004",
        "category": "style",
        "canto": "成晚夾埋計，pinglamb 每粒方塊嘅攻擊高過 yachi 7.08%",
        "english_gloss": "over the whole session pinglamb's attack per piece is 7.08 percent "
                         "above yachi's",
        "spec": gap_x100(atk(P), pieces(P), atk(Y), pieces(Y), 708),
    },
    {
        "id": "C005",
        "category": "style",
        "canto": "yachi 全晚多疊咗 772 粒方塊，總攻擊仲少過 pinglamb 17 條，"
                 "即係 pinglamb 總攻擊嘅 0.23%",
        "english_gloss": "yachi placed 772 more pieces than pinglamb and landed 17 fewer lines of "
                         "attack, 0.23 percent of pinglamb's total",
        "spec": conj(
            eq(sub(pieces(Y), pieces(P)), lit(772)),
            eq(sub(atk(P), atk(Y)), lit(17)),
            ge_(mul(lit(10000), sub(atk(P), atk(Y))), mul(lit(23), atk(P))),
            lt(mul(lit(10000), sub(atk(P), atk(Y))), mul(lit(24), atk(P))),
        ),
    },
    {
        "id": "C006",
        "category": "style",
        "canto": "全晚有 18 局頂到上天花板收場：yachi 10 局，pinglamb 8 局",
        "english_gloss": "eighteen rounds ended in a topout: ten yachi's, eight pinglamb's",
        "spec": conj(
            eq(count_rounds(c_str(Y, "gameoverreason", "topout")), lit(10)),
            eq(count_rounds(c_str(P, "gameoverreason", "topout")), lit(8)),
        ),
    },
    {
        "id": "C008",
        "category": "style",
        "canto": "每粒方塊要按幾多下（KPP）兩個人差唔多：yachi 3.589 下，pinglamb 3.600 下",
        "english_gloss": "keypresses per piece are close: yachi 3.589 and pinglamb 3.600",
        "spec": conj(
            rate_x1000(sum_round(Y, "inputs"), pieces(Y), 3589),
            rate_x1000(sum_round(P, "inputs"), pieces(P), 3600),
        ),
    },
    {
        "id": "C009",
        "category": "style",
        "canto": "yachi 嗰 772 粒方塊盈餘，即係多過 pinglamb 6.83%——換返做每粒方塊嘅攻擊，"
                 "呢條路最多填返 6.83 個百分點，細過 C004 個 7.08% 窿",
        "english_gloss": "yachi's piece count is 6.83 percent above pinglamb's, below the 7.08 "
                         "percent attack-per-piece gap C004 pins",
        "spec": conj(
            ge_(mul(lit(10000), pieces(Y)), mul(lit(10683), pieces(P))),
            lt(mul(lit(10000), pieces(Y)), mul(lit(10684), pieces(P))),
            lt(sub(mul(lit(10000), pieces(Y)), mul(lit(10000), pieces(P))),
               mul(lit(708), pieces(P))),
        ),
    },
    {
        "id": "C010",
        "category": "score",
        "canto": "逐局計 pinglamb 65 比 52。頭兩場 match 局數 yachi 12 比 13；第三至第六場 "
                 "pinglamb 28 比 14；最後四場 yachi 26 比 24",
        "english_gloss": "pinglamb won the rounds 65 to 52; matches 1-2 went 12-13, matches 3-6 "
                         "went 28-14 to pinglamb and matches 7-10 went 26-24 to yachi",
        "spec": conj(
            rounds_won_in(Y, 0, MATCHES, 52),
            rounds_won_in(P, 0, MATCHES, 65),
            rounds_won_in(Y, *OPEN, 12), rounds_won_in(P, *OPEN, 13),
            rounds_won_in(Y, *MID, 14), rounds_won_in(P, *MID, 28),
            rounds_won_in(Y, *LAST, 26), rounds_won_in(P, *LAST, 24),
        ),
    },
] + _seq_claims() + [
    {
        "id": "C021",
        "category": "style",
        "canto": "逐場計每粒方塊嘅攻擊，除咗第二同第八場 yachi 高，其餘八場都係 pinglamb 高——"
                 "即係 yachi 贏嘅第七同第十場每粒攻擊都低過對手",
        "english_gloss": "per match, pinglamb's attack per piece is the higher in every match but "
                         "matches 2 and 8, so yachi won matches 7 and 10 with the lower attack per piece",
        "spec": conj(*[app_leads(mi, APP_LEADER[mi]) for mi in range(MATCHES)]),
    },
    {
        "id": "C022",
        "category": "style",
        "canto": "逐場計總攻擊，十場全部係打得多嗰個贏",
        "english_gloss": "the player with more attack won all ten matches",
        "spec": conj(*[conj(match_winner(mi, WINNERS[mi]), attack_leads(mi, ATK_LEADER[mi]))
                       for mi in range(MATCHES)]),
    },
    {
        "id": "C023",
        "category": "style",
        "canto": "yachi 全晚清咗 6523 行，多過 pinglamb 嘅 6482 行 41 行",
        "english_gloss": "yachi cleared 41 more lines than pinglamb, 6523 to 6482",
        "spec": conj(eq(sum_round(Y, "lines"), lit(6523)), eq(sum_round(P, "lines"), lit(6482))),
    },
]
