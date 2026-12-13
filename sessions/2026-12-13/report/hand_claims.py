"""Hand-written claims for 2026-12-13 — what a generator cannot say about this night.

**Nine matches and 97 rounds, yachi 5-4 in matches and 49-48 in rounds** [C001][C010]. The
thirty-second session in date order and in arrival, the day after 2026-12-12. **Every match was
played to SEVEN**, and three of the nine went to the thirteenth round (m1, m7, m9); yachi won m1
and m9 and lost m7 from 6-3 up.

**C010 cuts the night in three: m1-m2 14-10 (yachi won both), m3-m5 8-21 (pinglamb won all
three), m6-m9 27-17 (yachi won three of the four).**

**C002**: pinglamb's attack per piece is the higher in both regimes, but only just: +0.62% in the
rounds each won and +0.03% in the rounds each lost. **C003**: yachi +16.86%, pinglamb +17.55%.

**C004 / C005 / C009 are the volume route, and it MORE than covered the gap.** pinglamb's attack
per piece is 2.06% above yachi's; yachi threw 559 more pieces, 5.46% more, and finished 220 lines
of attack AHEAD, 3.33% of pinglamb's total.

**C021: the APP leader per match is pinglamb in every match but m2, m6 and m8**, so yachi won m1
and m9 with the lower attack per piece. **C022: the attack TOTAL decided eight of the nine**; the
exception is m7, which yachi lost with more attack. **C023: yachi cleared 39 MORE lines.**

**C007 IS MINTED.** pinglamb's per-match APP gap is +1.38, −0.25, −7.44, −7.39 and +2.49 in
yachi's five wins and +6.12, +3.15, +11.51 and +4.38 in his own four: yachi's wins are the five
smallest, the cut falls between +2.49 and +3.15, and five wins among nine fall that way by chance
with probability 1/C(9,5) = 1 in 126 (08-25's power).
"""
from pipeline.claims.spec import (add, c_str, c_winner, conj, count_rounds, eq, ge_, gt,
                                  lit, lt, match_winner, mul, round_seq, score, sub,
                                  sum_round, sum_round_range, sum_round_where)

Y, P = "yachi", "pinglamb"

MATCHES = 9
# The windows C010 pins, as [lo, hi) match positions.
OPEN, MID, LAST = (0, 2), (2, 5), (5, 9)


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


def match_gap_under(mi, pct):
    """pinglamb's attack-per-piece advantage over match `mi` is under `pct - 100` percent."""
    return lt(mul(lit(100), mul(window(P, "garbage_attack", mi, mi + 1),
                                window(Y, "pieces", mi, mi + 1))),
              mul(lit(pct), mul(window(Y, "garbage_attack", mi, mi + 1),
                                window(P, "pieces", mi, mi + 1))))


def match_gap_over(mi, pct):
    """pinglamb's attack-per-piece advantage over match `mi` is over `pct - 100` percent."""
    return gt(mul(lit(100), mul(window(P, "garbage_attack", mi, mi + 1),
                                window(Y, "pieces", mi, mi + 1))),
              mul(lit(pct), mul(window(Y, "garbage_attack", mi, mi + 1),
                                window(P, "pieces", mi, mi + 1))))


def match_seq(mi, winners):
    """Pin a whole match's round order — the only way to state a lead later given back."""
    return round_seq([(mi, ri) for ri in range(len(winners))], winners)


# Round winners in order, one string per match, 0-based match index. `Y` is yachi.
RUNS = [
    "YYYPPPPYPYYPY",   # m1   7-6  <- 3-0 up, 3-4 down, won the thirteenth
    "YPPPYYYYPYY",     # m2   7-4  <- 1-3 down, won four in a row
    "YPPPPPYPYP",      # m3   3-7  <- pinglamb won five in a row from 1-0 down
    "YPPYPYPPPP",      # m4   3-7  <- level 3-3, pinglamb won the last four
    "PPYPPPPYP",       # m5   2-7
    "YPYYYYYY",        # m6   7-1  <- yachi won the last six
    "YYPPYPYYYPPPP",   # m7   6-7  <- 6-3 up, lost the last four
    "PPYYPYYYYY",      # m8   7-3  <- 2-3 down, won the last five
    "PYPPPYYYYYPPY",   # m9   7-6  <- 1-4 down, won five in a row, caught at 6-6, won the thirteenth
]

SCORES = [(7, 6), (7, 4), (3, 7), (3, 7), (2, 7), (7, 1), (6, 7), (7, 3), (7, 6)]
WINNERS = [Y, Y, P, P, P, Y, P, Y, Y]
APP_LEADER = [P, Y, P, P, P, Y, P, Y, P]
ATK_LEADER = [Y, Y, P, P, P, Y, Y, Y, Y]
YACHI_MATCHES = {mi for mi in range(MATCHES) if WINNERS[mi] == Y}

MATCH_CANTO = [
    ("第一場 yachi 3 比 0 領先，俾 pinglamb 連贏四局反超 3 比 4，之後打到 6 比 6，第十三局贏，7 比 6",
     "match 1: yachi led 3-0, pinglamb won four in a row to lead 3-4, it went to 6-6 and yachi won the thirteenth round, 7-6"),
    ("第二場 yachi 1 比 3 落後，連贏四局，7 比 4",
     "match 2: yachi trailed 1-3, won four in a row and took it 7-4"),
    ("第三場 yachi 贏第一局之後，pinglamb 連贏五局，3 比 7",
     "match 3: after yachi won the first round pinglamb won five in a row, 3-7"),
    ("第四場打到 3 比 3，pinglamb 最後四局全贏，3 比 7",
     "match 4: level at 3-3, pinglamb won the last four rounds, 3-7"),
    ("第五場 pinglamb 2 比 1 領先之後連贏四局，2 比 7",
     "match 5: pinglamb led 2-1 and then won four in a row, 2-7"),
    ("第六場打到 1 比 1，yachi 最後六局全贏，7 比 1",
     "match 6: level at 1-1, yachi won the last six rounds, 7-1"),
    ("第七場 yachi 6 比 3 領先，pinglamb 最後四局全贏，6 比 7",
     "match 7: yachi led 6-3 and pinglamb won the last four rounds, 6-7"),
    ("第八場 yachi 2 比 3 落後，最後五局全贏，7 比 3",
     "match 8: yachi trailed 2-3 and won the last five rounds, 7-3"),
    ("第九場 yachi 1 比 4 落後，連贏五局 6 比 4 領先，俾 pinglamb 追和 6 比 6，第十三局贏，7 比 6",
     "match 9: yachi trailed 1-4, won five in a row to lead 6-4, was caught at 6-6 and won the thirteenth round, 7-6"),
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
        "canto": "九場 match 全部打到先贏七局：yachi 贏第一、二、六、八、九場，其餘四場 pinglamb 贏；"
                 "比數係 7:6、7:4、3:7、3:7、2:7、7:1、6:7、7:3、7:6",
        "english_gloss": "all nine matches were first to seven; yachi won matches 1, 2, 6, 8 and 9 and "
                         "pinglamb the other four; the scores were 7-6, 7-4, 3-7, 3-7, 2-7, 7-1, 6-7, "
                         "7-3 and 7-6",
        "spec": conj(*[conj(match_winner(mi, WINNERS[mi]),
                            eq(score(mi, Y), lit(SCORES[mi][0])),
                            eq(score(mi, P), lit(SCORES[mi][1])))
                       for mi in range(MATCHES)]),
    },
    {
        "id": "C002",
        "category": "style",
        "canto": "拆開贏同輸嘅局嚟睇，兩邊都係 pinglamb 每粒方塊嘅攻擊高，但都高得好少：贏嗰啲局高 0.62%，"
                 "輸嗰啲局高 0.03%",
        "english_gloss": "pinglamb's attack per piece is the higher in both regimes, but only just: 0.62 "
                         "percent above yachi's in the rounds each won and 0.03 percent in the rounds each lost",
        "spec": conj(
            gap_x100(won(P, "garbage_attack"), won(P, "pieces"),
                     won(Y, "garbage_attack"), won(Y, "pieces"), 62),
            gap_x100(lost(P, "garbage_attack"), lost(P, "pieces"),
                     lost(Y, "garbage_attack"), lost(Y, "pieces"), 3),
        ),
    },
    {
        "id": "C003",
        "category": "style",
        "canto": "喺一個人自己身上講：兩個人贏嗰啲局每粒方塊嘅攻擊都高過自己輸嗰啲局——"
                 "yachi 高 16.86%，pinglamb 高 17.55%",
        "english_gloss": "each player's attack per piece is higher in the rounds he won than in "
                         "the rounds he lost — yachi by 16.86 percent and pinglamb by 17.55 percent",
        "spec": conj(
            gap_x100(won(Y, "garbage_attack"), won(Y, "pieces"),
                     lost(Y, "garbage_attack"), lost(Y, "pieces"), 1686),
            gap_x100(won(P, "garbage_attack"), won(P, "pieces"),
                     lost(P, "garbage_attack"), lost(P, "pieces"), 1755),
        ),
    },
    {
        "id": "C004",
        "category": "style",
        "canto": "成晚夾埋計，pinglamb 每粒方塊嘅攻擊高過 yachi 2.06%",
        "english_gloss": "over the whole session pinglamb's attack per piece is 2.06 percent "
                         "above yachi's",
        "spec": gap_x100(atk(P), pieces(P), atk(Y), pieces(Y), 206),
    },
    {
        "id": "C005",
        "category": "style",
        "canto": "yachi 全晚多疊咗 559 粒方塊，總攻擊多過 pinglamb 220 條，"
                 "即係 pinglamb 總攻擊嘅 3.33%",
        "english_gloss": "yachi placed 559 more pieces than pinglamb and landed 220 more lines of "
                         "attack, 3.33 percent of pinglamb's total",
        "spec": conj(
            eq(sub(pieces(Y), pieces(P)), lit(559)),
            eq(sub(atk(Y), atk(P)), lit(220)),
            ge_(mul(lit(10000), sub(atk(Y), atk(P))), mul(lit(333), atk(P))),
            lt(mul(lit(10000), sub(atk(Y), atk(P))), mul(lit(334), atk(P))),
        ),
    },
    {
        "id": "C006",
        "category": "style",
        "canto": "全晚有 19 局頂到上天花板收場：yachi 12 局，pinglamb 7 局",
        "english_gloss": "nineteen rounds ended in a topout: twelve yachi's, seven pinglamb's",
        "spec": conj(
            eq(count_rounds(c_str(Y, "gameoverreason", "topout")), lit(12)),
            eq(count_rounds(c_str(P, "gameoverreason", "topout")), lit(7)),
        ),
    },
    {
        "id": "C007",
        "category": "style",
        "canto": "九場 match 排開，個效率差距同邊個贏場波分得開：yachi 贏嗰五場，"
                 "pinglamb 每粒方塊嘅攻擊高唔夠 3%（有三場仲係 yachi 高）；pinglamb 贏嗰四場，"
                 "佢每場都高過 3%",
        "english_gloss": "in each of the five matches yachi won, pinglamb's attack per piece is "
                         "less than 3 percent above yachi's; in each of the four matches "
                         "pinglamb won it is more than 3 percent above",
        "spec": conj(*[(match_gap_under(mi, 103) if mi in YACHI_MATCHES
                        else match_gap_over(mi, 103))
                       for mi in range(MATCHES)]),
    },
    {
        "id": "C008",
        "category": "style",
        "canto": "每粒方塊要按幾多下（KPP）兩個人差唔多：yachi 3.570 下，pinglamb 3.564 下",
        "english_gloss": "keypresses per piece are close: yachi 3.570 and pinglamb 3.564",
        "spec": conj(
            rate_x1000(sum_round(Y, "inputs"), pieces(Y), 3570),
            rate_x1000(sum_round(P, "inputs"), pieces(P), 3564),
        ),
    },
    {
        "id": "C009",
        "category": "style",
        "canto": "yachi 嗰 559 粒方塊盈餘，即係多過 pinglamb 5.46%——換返做每粒方塊嘅攻擊，"
                 "呢條路最多填返 5.46 個百分點，大過 C004 個 2.06% 窿，填晒仲有找",
        "english_gloss": "yachi's piece count is 5.46 percent above pinglamb's, more than the 2.06 "
                         "percent attack-per-piece gap C004 pins",
        "spec": conj(
            ge_(mul(lit(10000), pieces(Y)), mul(lit(10546), pieces(P))),
            lt(mul(lit(10000), pieces(Y)), mul(lit(10547), pieces(P))),
            gt(sub(mul(lit(10000), pieces(Y)), mul(lit(10000), pieces(P))),
               mul(lit(206), pieces(P))),
        ),
    },
    {
        "id": "C010",
        "category": "score",
        "canto": "逐局計 yachi 49 比 48。頭兩場 match 局數 yachi 14 比 10；第三至第五場 "
                 "pinglamb 21 比 8；最後四場 yachi 27 比 17",
        "english_gloss": "yachi won the rounds 49 to 48; matches 1-2 went 14-10 to yachi, matches 3-5 "
                         "went 21-8 to pinglamb and matches 6-9 went 27-17 to yachi",
        "spec": conj(
            rounds_won_in(Y, 0, MATCHES, 49),
            rounds_won_in(P, 0, MATCHES, 48),
            rounds_won_in(Y, *OPEN, 14), rounds_won_in(P, *OPEN, 10),
            rounds_won_in(Y, *MID, 8), rounds_won_in(P, *MID, 21),
            rounds_won_in(Y, *LAST, 27), rounds_won_in(P, *LAST, 17),
        ),
    },
] + _seq_claims() + [
    {
        "id": "C021",
        "category": "style",
        "canto": "逐場計每粒方塊嘅攻擊，第二、六、八場 yachi 高，其餘六場都係 pinglamb 高——"
                 "即係 yachi 贏嘅第一同第九場每粒攻擊都低過對手",
        "english_gloss": "per match, yachi's attack per piece is the higher in matches 2, 6 and 8 and "
                         "pinglamb's in the other six, so yachi won matches 1 and 9 with the lower "
                         "attack per piece",
        "spec": conj(*[app_leads(mi, APP_LEADER[mi]) for mi in range(MATCHES)]),
    },
    {
        "id": "C022",
        "category": "style",
        "canto": "逐場計總攻擊，九場入面有八場係打得多嗰個贏；唯一例外係第七場，"
                 "yachi 攻擊多過 pinglamb 都輸咗",
        "english_gloss": "the player with more attack won eight of the nine matches; the exception "
                         "is match 7, which yachi lost with more attack",
        "spec": conj(*[conj(match_winner(mi, WINNERS[mi]), attack_leads(mi, ATK_LEADER[mi]))
                       for mi in range(MATCHES)]),
    },
    {
        "id": "C023",
        "category": "style",
        "canto": "yachi 全晚清咗 5995 行，多過 pinglamb 嘅 5956 行 39 行",
        "english_gloss": "yachi cleared 39 more lines than pinglamb, 5995 to 5956",
        "spec": conj(eq(sum_round(Y, "lines"), lit(5995)), eq(sum_round(P, "lines"), lit(5956))),
    },
]
