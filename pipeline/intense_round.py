"""最癲一局 — the session's most intense round, in detail.

The round is whichever one `generators.most_intense_round` selects: the highest
combined VS among rounds of `QUALIFYING_MS` or more. That qualifier is not
decoration — VS is a per-minute rate, so a sum of two of them carries both
denominators and a 20-second round would win this contest on arithmetic alone.

Why the section exists. Every other per-round number in the report lives in
逐局全數據, where all rounds get the same row and none gets an explanation. This
takes one round and says *how it was won*, which is a different question from
*what the numbers were* — and the answer is often not the one the attacking
columns suggest. In three of the seven sessions the winner of this round was behind
on APM, on attack, or on both.

Every figure is read out of the claims' own specs — the operands of what the
verifier proved — never re-derived from facts.json. A session whose claims are
missing gets no section rather than a re-derived one. Same rule as pc_section,
for the same reason: a section that recomputes can print a number no lemma covers.

What this section must never become. It is ONE round. It can show that a mechanism
operated; it cannot show a tendency, and the closing note says so in those words.
The session-level version of the same question is 數據對決's job.

The lede states ONE corpus result, and stating it strengthens the n=1 caveat rather
than weakening it. The old rule here was that the corpus is never restated in this
section; that rule was protecting against the section claiming a tendency FROM its one
round, and a corpus figure labelled with its own n, its adjustment and its controls is
the opposite of that — it is what lets the closing note say "the corpus says the
mechanism is real, this round is the illustration, and neither is the other". What is
still banned is a corpus figure the round appears to license, or the round's numbers
generalised without one.

The result: over 2361 decided rounds in thirty-two sessions, downstacking is the only printed
measure that becomes MORE decisive as rounds intensify — paired AUC across terciles of
combined VS runs 65.6 → 69.8 → 74.0 for the per-piece rate (Spearman rho +0.138 against
intensity; raw 清走 +0.140). It survives both controls the closing note quotes: it is not
round LENGTH (the same test against duration is rho +0.018, while APM's and 攻擊's apparent
decay IS a length effect at rho -0.168 / -0.170 — which is why the attacking lede this
section used to carry was not supported as stated), and it is not the loser dying with
garbage still on the board (normalising by how much garbage ARRIVED strengthens it to
rho +0.252, and 食 — which carries that same death bias but no skill — does not trend,
rho +0.109).

**The ninth session moved every one of those figures and moved none of the conclusions;
the tenth through twenty-eighth did it again.** The tercile progression flattened at both ends
over 09-03 (62.6 → 67.0 → 80.9 became 62.2 → 68.7 → 77.1), 09-10 moved the middle to
62.1 → 67.5 → 77.1, 09-11 lifted both ends to 62.3 → 67.5 → 77.5, 09-17 lifted all three to
63.1 → 68.6 → 77.8, 09-19 raised the bottom two while lowering the top to
64.8 → 69.2 → 76.8 — the first movement that COMPRESSES the progression from both ends at once —
09-18 compressed it AGAIN, to 65.1 → 70.3 → 75.5, the second such movement running and the
one that makes the first not a one-off, and 10-03 — 146 rounds, the second largest — undid
both, to 64.5 → 69.0 → 76.9, the first movement that WIDENS the progression at both ends, and
10-09 — 102 rounds — lowered both ends and raised the middle, to 64.1 → 69.4 → 76.8, and
10-12 — 55 rounds — did the same again, harder, to 63.9 → 70.3 → 75.7, and
10-20 — 30 rounds, the smallest — compressed it from both ends, to 64.5 → 70.3 → 75.6, and
10-22 — 63 rounds — raised the bottom two, to 64.7 → 70.4 → 75.6, and
10-29 — 68 rounds — compressed it from both ends again, to 65.2 → 69.9 → 75.3, and
11-01 — 130 rounds, the fourth largest — compressed it from both ends a third time running,
to 66.0 → 70.4 → 74.6, and
11-05 — 67 rounds — lowered the bottom two, to 65.8 → 70.3 → 74.6, and
11-17 — 24 rounds, the smallest — lowered the bottom two and raised the top, to 65.7 → 70.1 → 74.7, and
11-19 — 44 rounds — raised the middle and lowered the top, to 65.7 → 70.4 → 74.3, and
11-23 — 82 rounds — lowered the bottom and the top and raised the middle, to 65.3 → 70.7 → 74.2, and
11-24 — 72 rounds — raised the bottom two and lowered the top, to 65.6 → 70.8 → 73.8, and
11-25 — 62 rounds — raised the bottom and the top and lowered the middle, to 66.1 → 70.7 → 73.9, and
11-26 — 75 rounds — lowered all three, to 66.0 → 70.2 → 73.7, and
11-27 — 61 rounds — moved none of the three, and
12-11 — 55 rounds — lowered the bottom two, to 65.8 → 70.0 → 73.7, and
12-12 — 117 rounds — lowered the bottom and the top and raised the middle, to 65.3 → 70.5 → 73.4, and
12-13 — 97 rounds — raised the bottom, lowered the middle and raised the top, to 65.6 → 69.8 → 74.0;
the headline rho went
+0.203 → +0.177 → +0.183 → +0.182 → +0.178 → +0.157 → +0.151 → +0.163 → +0.170 → +0.163 → +0.160 → +0.156 → +0.152 → +0.139 → +0.139 → +0.143 → +0.141 → +0.144 → +0.138 → +0.139 → +0.136 → +0.133 → +0.136 → +0.136 → +0.138, i.e. down, back up,
barely at all, down
again, then the largest single fall the series has had (0.021, against a previous largest of
0.026 at 09-03 and nothing else above 0.006), then a sixth of that fall, and then back up by
twice that sixth, then up again by a little more than that sixth, and then back down by
exactly that step (0.007) on a session half the size of the one that took it up, and then
up by 0.004 on the smallest session the corpus holds (24 rounds), and then back down by 0.002 on a session of 44, and then up by 0.003 on a session of 82.
The ordering, the two controls and their directions are unchanged throughout.
Read the drift as what it is: these are corpus statistics over a growing corpus, so their
DIGITS are expected to move every session and only a change of sign or of ordering is news.
Nine sessions of movement — down, up, barely, down, down hard, down gently, up, up, down — is the
clearest available
demonstration that the digits are not the finding: a reader who could predict the next one from
the last two would have been wrong every time, and the fourth movement is the one that makes
「not moving at the third decimal」 read as the coincidence it was rather than as convergence.
**The two compressions are the one thing worth a second look**: both came from two of the
corpus's three largest sessions, and the third of them, 10-03, then widened the progression at
both ends — so 「a large session compresses it」 was two instances and not a rule. Where a
tercile split moves depends on which buckets the new rounds land in, a fact about where the
mass landed, not about downstacking.
The fifth adds the other half of that lesson. 09-19 is 150 rounds against the 46-84 every
earlier session brought, so it carries about a sixth of the pooled weight on its own, and it
moved rho four times further than any session since the ninth. **A corpus statistic does not
drift at a rate; it drifts at whatever rate the next session's SIZE dictates**, which is the
reason to read sign and ordering rather than digits — both are unchanged here, for the
sixteenth session running. (10-12 is the caution on reading 「SIZE dictates」 as a law: 55
rounds moved rho exactly as far as 10-09's 102 did. Size bounds a step; it does not set it.)

Every figure in that paragraph is a string CORPUS holds, and `check_intense_corpus` compares
them; do not edit one without re-rendering the block. That death bias is real all the same, and the note keeps it.

**The monotone progression and its controls are the finding; p is supporting evidence.**
The 2361 rounds are nested in matches, in sessions and in two players, so every p here
assumes an independence the data does not have and is anti-conservative. They are printed
raw AND Bonferroni-adjusted with the family size beside them, never Holm-adjusted: Holm's
value for one test is a function of the ENTIRE vector of the family's raw p, so a re-source
in an unrelated column moves it with no change in your data — which is exactly what
happened here. `m * p` is a pure function of two numbers this section prints.

**Every figure in this docstring and in the rendered lede is derived by
`analysis/corpus_stats.py` and gated by `pipeline/check_intense_corpus.py`.** They were
string literals that no script computed until 2026-08-18, and in that state five of the seven
went stale in 72 minutes: the lede landed at 0cc719c (2026-08-16 01:42) and 0804a7e
re-sourced apm/pps/vs from the live tick to `results.aggregatestats` at 02:54, moving every
figure whose inputs contain APM or VS (rho +0.210 → +0.212, +0.200 → +0.201, −0.187 → −0.178,
+0.096 → +0.097, +0.236 → +0.238) and leaving the two built only from attack / cleared /
pieces / duration (+0.058 and −0.184) exactly where they were. Those five arrows are the
SIX-session values and are kept as the record of that failure, not as current figures: the
seventh session moved all seven, the two invariant ones included. Invariance to a re-source
is not invariance to data, which is why the guard here re-derives rather than counting
sessions. The published Holm triple was
worse than stale — its implied multipliers rise with rank where Holm's must fall, so those
three numbers were never the output of one computation for any family size. `CORPUS` below is
the single site the prose reads them from, and `analysis/corpus_stats.py`'s docstring carries
the measurement behind both sentences.

**The family is m = 26 and it used to be published as 20.** 26 is thirteen columns against two
x-variables, written out as a cross-product in that module and counted there; 20 matched no
list in this repo, so the multiplicity correction's own denominator was unrecorded. That is a
change a reader must be able to see, because `m` multiplies every adjusted p this section
prints — which is why the rendered Cantonese states the family size beside the correction
rather than only the result of applying it.
"""
import html

from pipeline import claim_cards, fmt
from pipeline.claims.build_claims import SIMPLIFIED
from pipeline.claims.generators import (INTENSE_AXES, INTENSE_DIRECTION,
                                        INTENSE_EXTRA_COLS, axis_verdict)

# Printed in this order. The labels match the claim Cantonese so a reader moving
# between the table and the claims island sees the same words.
#
# 入力 and 手順失誤 are gone — see the note above `INTENSE_AXES` in generators.py for the
# measurements. They were the only two rows the section had to talk the reader OUT of, and
# the disclaimer paragraph that did so went with them; keeping one of the two would have
# left that paragraph paying rent for a single row. They are also the only rows here that
# 逐局全數據 does not already print, so a reader who wants them still has nowhere fewer
# places to look than before: they were never anywhere else either, and a column whose
# direction reverses with exposure is not made trustworthy by being proved.
FIELDS = [
    ("apm_x1000", "APM", "r1"),
    ("pps_x1000", "PPS", "r2"),
    ("vs_x1000", "VS", "r1"),
    ("pieces", "粒數", None),
    ("garbage_attack", "攻擊", None),
    # 送出, not 射埋 — see the note on `_INTENSE_FIELDS` in generators.py. This column is
    # what the player SENT; 射埋 is the queue aimed AT him, which this table never had.
    # The closing note below explained the one that was not here.
    ("garbagesent", "送出", None),
    ("garbagereceived", "食", None),
    ("garbage_cleared", "清走", None),
    ("lines", "行數", None),
    ("maxspike", "最大單波", None),
    ("topbtb", "最高 B2B", None),
]

# Every printed column must be classified by generators.INTENSE_DIRECTION, so the table
# and the finding cannot disagree about which columns are capable of running against the
# winner. They did: FIELDS printed 11 while the sentence was scoped to the 6 in
# INTENSE_AXES. Import-time, like the guard in generators.py, and for the same reason.
_missing = [f for f, _l, _h in FIELDS if f not in INTENSE_DIRECTION]
if _missing:
    raise SystemExit("intense_round: " + ", ".join(_missing) + " printed with no entry "
                     "in generators.INTENSE_DIRECTION")

# The corpus figures the lede and the closing note quote, in ONE place.
#
# These are the only numbers in this section that are not read out of a proved claim, because
# they are not about this session at all — they are about all seven. They are literals here and
# derived nowhere at render time on purpose: a per-session generator that read every other
# session's facts.json would re-render all seven reports whenever an eighth landed, and this
# repo's byte-identity gates are what make an unrelated change reviewable.
#
# The cost of literals is staleness, so it is paid for by a gate rather than by care:
# `pipeline/check_intense_corpus.py` re-derives every value below from `sessions/*/report/
# facts.json` through `analysis/corpus_stats.py` and fails on any drift, and separately
# requires each rendered report to still contain the strings these produce. Keys are that
# module's test ids (`<column>/<x-variable>`); `m` is its `len(FAMILY)`.
#
# Every string here is what THAT module's formatters produce — `fmt_rho` rounds half-up
# (rho is a two-sided point estimate), `fmt_auc` likewise, and `fmt_p` CEILS, because a
# p-value is an upper bound on a false-positive rate and the safe direction is up.
CORPUS = {
    "n": 2361,
    "sessions": 32,
    "m": 26,
    "tercile_test": "cleared_pp/intensity",
    "terciles": ["65.6", "69.8", "74.0"],
    "tests": {
        "cleared_pp/intensity": {"rho": "+0.138", "raw": "0.0001", "adj": "0.0001"},
        "cleared/intensity": {"rho": "+0.140", "raw": "0.0001", "adj": "0.0001"},
        "cleared_pp/duration": {"rho": "+0.018", "raw": "0.3807", "adj": "1.0000"},
        "apm/duration": {"rho": "-0.168", "raw": "0.0001", "adj": "0.0001"},
        "attack/duration": {"rho": "-0.170", "raw": "0.0001", "adj": "0.0001"},
        "cleared_per_received/intensity": {"rho": "+0.252", "raw": "0.0001", "adj": "0.0001"},
        "received/intensity": {"rho": "+0.109", "raw": "0.0001", "adj": "0.0001"},
    },
}


def cjk(s):
    """`+1.234` -> `＋1.234`. The prose renders the typographic signs; the gate searches for
    exactly what was rendered, so the translation happens once, here.

    The example is a made-up number on purpose. It used to be `+0.212`, which is a LIVE figure
    — `cleared_pp/intensity`'s rho — and `check_intense_corpus` normalises ＋ to + before
    searching, so this docstring counted as the module's prose quoting that figure. Two costs:
    moving the rho would have failed the gate here, in an example that is not a finding; and it
    masked the mutant that proves the docstring check works at all, which is how it was found.

    Public, and named in this module rather than beside the formatters that produce the ASCII:
    `pipeline/check_intense_corpus.py` imports it to build its needles, so the string it looks
    for and the string this file emits are the same expression evaluated twice. A copy in the
    gate would agree the day it was written — the rule check_loo.py:288 states.
    """
    return s.replace("+", "＋").replace("-", "−")


def _rho(test):
    return cjk(CORPUS["tests"][test]["rho"])


# There was a field -> label map here for the finding sentence. The sentence names AXES
# now, and `INTENSE_AXES` carries those names, so a second map would be a copy of the
# generator's grouping that nothing keeps in step with it — which is the drift this
# section imports `INTENSE_AXES` to avoid in the first place.

CSS = """
<style>
/* ---------- 最癲一局 (generated) ---------- */
/* Scoped under #intense-round and every class carries the ir- prefix. A generated
   section's <style> is injected into the body, so at equal specificity it beats the
   report's own stylesheet — 全場之最 once defined .rec-grid and silently collapsed
   the coaching columns that had used that name for months. */
#intense-round .ir-scroll { overflow-x: auto; margin: 1.3rem 0 0; }
#intense-round .ir-table { width: 100%; border-collapse: collapse; font-size: .86rem;
  min-width: 30rem; }
#intense-round .ir-table th, #intense-round .ir-table td { padding: .5rem .7rem;
  border-bottom: 1px solid var(--border); text-align: right; }
#intense-round .ir-table th:first-child, #intense-round .ir-table td:first-child {
  text-align: left; }
#intense-round .ir-table thead th { font-family: var(--font-mono); font-size: .64rem;
  letter-spacing: .07em; text-transform: uppercase; color: var(--muted); font-weight: 600; }
#intense-round .ir-table td.ir-num { font-variant-numeric: tabular-nums; }
/* The losing side of a comparison the winner lost — the section's whole point, so it
   is marked rather than left for the reader to diff two columns by eye. */
#intense-round .ir-table td.ir-behind { font-weight: 700; }
#intense-round .ir-who { display: flex; align-items: center; gap: .45rem; white-space: nowrap; }
#intense-round .ir-dot { width: .5rem; height: .5rem; border-radius: 50%; flex: none; }
/* Positional classes, legacy tokens: the four earliest reports' :root predates the
   positional --p1/--p2 slots and defines only --yachi/--pinglamb. Same rule
   build_round_table follows. --accent is NOT used anywhere here: it is defined only
   on .match-card[data-winner=...] and resolves empty elsewhere, which silently
   invalidates any color-mix() that references it. */
#intense-round .ir-dot.is-p1 { background: var(--yachi); }
#intense-round .ir-dot.is-p2 { background: var(--pinglamb); }
#intense-round .ir-cid { font-family: var(--font-mono); font-size: .6rem; color: var(--muted); }
#intense-round .ir-find { margin: 1.2rem 0 0; font-size: .95rem; line-height: 1.9; }
#intense-round .ir-split { margin: 1.1rem 0 0; font-size: .88rem; line-height: 1.85; }
#intense-round .ir-method > summary { cursor: pointer; margin-top: 1rem; font-size: .85rem; color: var(--muted); }
#intense-round .ir-note { margin: .9rem 0 0; font-size: .8rem; line-height: 1.8;
  color: var(--muted); }
@media print {
  #intense-round .ir-scroll { overflow-x: visible; }
}
</style>
"""


# The third copy of `fmt`'s rule, delegating since 2026-08-24 — see `fmt.quant`.
def _r1(x):
    return fmt.quant(x, 1, "floor", site="intense_round._r1")


def _r2(x):
    return fmt.quant(x, 2, "floor", site="intense_round._r2")


def _r3(x):
    return fmt.quant(x, 3, "floor", site="intense_round._r3")


def _fmt(value, how):
    return {"r1": _r1, "r2": _r2}[how](value) if how else f"{value:,}"


def _conjuncts(spec):
    spec = spec or {}
    return spec.get("xs", []) if spec.get("p") == "and" else [spec]


def _profile(claim):
    """{player, match, round, fields:{f: v}} from an `intense_round_profile` claim."""
    out, where = {}, None
    for x in _conjuncts(claim.get("spec")):
        if x.get("p") == "eq" and (x.get("a") or {}).get("e") == "round" \
                and (x.get("b") or {}).get("e") == "lit":
            a = x["a"]
            out[a["f"]] = x["b"]["v"]
            where = (a["mi"], a["ri"], a["pl"])
    if not where:
        return None
    return {"player": where[2], "match": where[0] + 1, "round": where[1] + 1,
            "fields": out, "id": claim["id"], "verified": claim["verified"]}


def _edges(claim):
    """{winner, behind:[field], ahead:[field], level:[field]} from `intense_round_edges`."""
    winner, behind, ahead, level = None, [], [], []
    for x in _conjuncts(claim.get("spec")):
        if x.get("p") == "round_winner":
            winner = x["pl"]
            continue
        a, b = x.get("a") or {}, x.get("b") or {}
        if a.get("e") != "round" or b.get("e") != "round" or a.get("f") != b.get("f"):
            continue
        # `.get(x.get("p"), [])` typed as `str | None` into a `str` key — a spec with no `p`
        # would look up None, miss, and append to the throwaway list, i.e. silently drop an edge
        # rather than fail. Read the operator once and skip when it is absent.
        op = x.get("p")
        if op in ("lt", "gt", "eq"):
            {"lt": behind, "gt": ahead, "eq": level}[op].append(a["f"])
    if winner is None:
        return None
    return {"winner": winner, "behind": behind, "ahead": ahead, "level": level,
            "id": claim["id"], "verified": claim["verified"]}


def _dir(edges, f):
    """"behind" / "ahead" / "level" for one column, out of the proved edge claim.

    Raises rather than defaulting. A column named in `INTENSE_AXES` but absent from the
    claim means the ledger and the axis map disagree about what was compared, and the
    plausible default ("level") would silently drop it from the axis count — the same
    shape as the `?? 0` that published 「一個 Perfect Clear 都冇出過」 for five sessions.
    """
    for key in ("behind", "ahead", "level"):
        if f in edges[key]:
            return key
    raise SystemExit(f"intense_round: {edges['id']} proves no direction for {f!r}, but "
                     "generators.INTENSE_AXES counts it — regenerate the ledger")


def _pinned_rate(between):
    """The value a `between(mul(lit(k), round(...)), v*den, (v+1)*den)` pins.

    Recovered rather than recomputed: `den = hi - lo` and `v = lo // den`, so the
    figure printed is arithmetically the one inside the proved bound. Returns
    (player, field, v) or None when the conjunct is some other shape.
    """
    x = between.get("x") or {}
    if x.get("e") != "mul":
        return None
    inner = x.get("b") or {}
    if inner.get("e") != "round":
        return None
    den = between["hi"] - between["lo"]
    if den <= 0:
        return None
    return inner["pl"], inner["f"], between["lo"] // den


def _rates(claim):
    """{field, values:{player: x1000}} from an `intense_round_*_rate` claim."""
    vals, field = {}, None
    for x in _conjuncts(claim.get("spec")):
        if x.get("p") != "between":
            continue
        got = _pinned_rate(x)
        if got:
            pl, field, v = got
            vals[pl] = v
    if not vals:
        return None
    return {"field": field, "values": vals, "id": claim["id"],
            "verified": claim["verified"]}


def _vs_split(claim):
    """{player, attack, downstack, residual_x1000} from `intense_round_vs_split`."""
    terms, resid, player = {}, None, None
    for x in _conjuncts(claim.get("spec")):
        if x.get("p") != "between":
            continue
        got = _pinned_rate(x)
        if got:
            player, f, v = got
            terms[f] = v
            continue
        # the residual bound: between(sub(...), -resid, resid + 1) — its own x is a
        # `sub`, not a `mul`, which is what distinguishes it from the two term pins.
        if (x.get("x") or {}).get("e") == "sub":
            resid = x["hi"] - 1
    if player is None or "garbage_attack" not in terms or "garbage_cleared" not in terms:
        return None
    return {"player": player, "attack": terms["garbage_attack"],
            "downstack": terms["garbage_cleared"], "residual": resid,
            "id": claim["id"], "verified": claim["verified"]}


# 食 is left out of the bars: more of it is worse, so a longer bar would read as a lead.
_BAR_SKIP = {"garbagereceived"}


def _bars(players, cols, edges, win, rates):
    """The table above drawn as paired bars (`report_charts.intense_bars`), with every value
    and printed string taken from the same proved claims the table reads. 每粒棋攻擊 is added
    from the pinned rate when the session carries it."""
    from pipeline import report_charts
    by = {c["player"]: c["fields"] for c in cols}
    rows = []
    for f, label, how in FIELDS:
        if f in _BAR_SKIP or any(by[p].get(f) is None for p in by):
            continue
        rows.append((label, {p: by[p][f] for p in by}, {p: _fmt(by[p][f], how) for p in by},
                     f in edges["behind"]))
        r = rates.get("garbage_attack") if f == "garbage_attack" else None
        if r and all(p in r["values"] for p in by):
            rows.append(("每粒攻擊", dict(r["values"]),
                         {p: _r3(r["values"][p]) for p in by},
                         r["values"][win] < max(r["values"].values())))
    if len(by) != 2 or not rows:
        return []
    return ['<style>' + report_charts.css("intense-round") + '</style>',
            report_charts.intense_bars(players, rows, win),
            '    <p class="rc-note">粗字嗰幾行係贏嗰個輸蝕嘅；每行實色嗰邊係數大啲嗰個。'
            '「食」唔畫，因為食得多係壞事，條長啲會睇錯做領先。</p>']


def collect(report_dir):
    """Everything the section prints, read out of the proved claims."""
    claims = claim_cards.load(report_dir)
    by_family = {}
    for c in claims:
        by_family.setdefault(c["family"], []).append(c)

    profiles = [p for p in (_profile(c) for c in by_family.get("intense_round_profile", [])) if p]
    if not profiles:
        return None
    edges = next((e for e in (_edges(c) for c in by_family.get("intense_round_edges", [])) if e), None)
    rates = {}
    for fam in ("intense_round_attack_rate", "intense_round_downstack_rate"):
        got = next((r for r in (_rates(c) for c in by_family.get(fam, [])) if r), None)
        if got:
            rates[got["field"]] = got
    splits = [s for s in (_vs_split(c) for c in by_family.get("intense_round_vs_split", [])) if s]
    return {"profiles": profiles, "edges": edges, "rates": rates, "splits": splits}


def build(facts, report_dir):
    data = collect(report_dir)
    if not data or not data["edges"]:
        return None
    profiles, edges, rates, splits = (data["profiles"], data["edges"],
                                      data["rates"], data["splits"])
    p1 = facts["players"][0]
    win = edges["winner"]
    ref = profiles[0]
    # Winner's column first: the section's sentences are all about what the winner
    # did or did not lead on, and a reader should not have to hunt for that column.
    cols = sorted(profiles, key=lambda p: p["player"] != win)
    ids = sorted({p["id"] for p in profiles} | {edges["id"]}
                 | {r["id"] for r in rates.values()} | {s["id"] for s in splits})
    pending = [p for p in profiles if not p["verified"]] + \
              ([edges] if not edges["verified"] else []) + \
              [r for r in rates.values() if not r["verified"]] + \
              [s for s in splits if not s["verified"]]

    out = [CSS, '<section id="intense-round">', '  <div class="wrap">',
           '    <div class="eyebrow">最癲一局 · THE ROUND BOTH SWUNG HARDEST</div>',
           f'    <h2 class="section-title">全晚打得最癲嘅一局：第 {ref["match"]} 場第 '
           f'{ref["round"]} 局</h2>',
           '    <p class="section-lede">呢一局係成晚<strong>兩邊 VS 加埋最高</strong>嗰局'
           '（淨係計打足一分鐘以上嘅局）。'
           f'{CORPUS["sessions"]} 個 session 以來都係咁：'
           '<strong>局打得越癲，越係清走（清垃圾）快嗰個贏，攻擊多唔多反而冇咁準</strong>。'
           f'將 {CORPUS["n"]} 局按「兩邊 VS 加埋」由低到高分三份，'
           f'睇每粒棋清走邊個多就估邊個贏，準確度由 {CORPUS["terciles"][0]}% 升到 '
           f'{CORPUS["terciles"][1]}% 再升到 {CORPUS["terciles"][2]}%，攻擊同 APM 冇呢個升勢。'
           '下面呢一局係個例子，唔係證據；點計摺埋喺最尾。</p>',
           *_bars(facts["players"], cols, edges, win, rates),
           '    <div class="ir-scroll">',
           '      <table class="ir-table">',
           '        <thead><tr><th>數據</th>'
           + "".join('<th><span class="ir-who"><span class="ir-dot '
                     + ("is-p1" if c["player"] == p1 else "is-p2") + '"></span>'
                     + html.escape(c["player"])
                     + ("（贏）" if c["player"] == win else "") + '</span></th>'
                     for c in cols)
           + '</tr></thead>',
           '        <tbody>']
    for f, label, how in FIELDS:
        cells = []
        for c in cols:
            v = c["fields"].get(f)
            behind = (c["player"] == win and f in edges["behind"])
            cls = "ir-num ir-behind" if behind else "ir-num"
            cells.append(f'<td class="{cls}">'
                         + ("—" if v is None else _fmt(v, how)) + '</td>')
        out.append(f'          <tr><td>{label}</td>' + "".join(cells) + '</tr>')
    out += ['        </tbody>', '      </table>', '    </div>']

    # The finding. Two shapes, because the selected round genuinely comes both ways:
    # in three of seven sessions the winner trailed on real attacking columns, and in
    # the others he simply led. The flat case is printed as the result it is — a
    # generator that only had the dramatic sentence would be writing for the sessions
    # it liked.
    lose = [c["player"] for c in cols if c["player"] != win]
    lose = lose[0] if lose else ""
    # Count AXES, not columns. APM is 攻擊 over the player's own clock and PPS is 粒數 over
    # the same, so a flat count says "he lost two things" where the data says one. The
    # bold cells stay per-column — every column's direction is proved, so every one that
    # ran against the winner is still marked — and the sentence explains why there are
    # more bold cells than axes. Grouping comes from the generator's own map, so the
    # number quoted here and the number inside the claim cannot drift apart.
    behind_ax = [a for a, _c in INTENSE_AXES
                 if axis_verdict([_dir(edges, f) for f, _l in _c]) == "behind"]
    ahead_ax = [a for a, _c in INTENSE_AXES
                if axis_verdict([_dir(edges, f) for f, _l in _c]) == "ahead"]
    paired = [a for a, c in INTENSE_AXES if len(c) > 1]
    # The directional columns no axis counts, and which of them ran against the winner.
    # Their direction comes out of the same proved claim as the axes' — `_dir` raises if
    # the ledger does not carry one — so these cells are marked and named on the same
    # footing, not worked out here from two pinned literals.
    extra_behind = [l for f, l in INTENSE_EXTRA_COLS if _dir(edges, f) == "behind"]
    extra = (f'另外，唔計呢四條軸，表入面仲有 <strong>{len(extra_behind)}</strong> 格'
             f'佢係輸蝕嘅：<strong>{"、".join(extra_behind)}</strong>——'
             f'呢啲每格都係一樣嘢自己一個，冇速率同佢配對，所以只計格、唔計軸。'
             if extra_behind else "")
    if behind_ax:
        names = "、".join(behind_ax)
        # The bold cells are per-column, so there are more of them than axes exactly when a
        # trailing axis is one of the two paired ones. Saying so unconditionally was wrong
        # for any session whose only trailing axis is a singleton — 2026-07-28 was the one
        # that caught it, with 行數 alone: one cell, one axis. Derived per render, never
        # keyed to a session, because which round is selected moves with the facts. The
        # counts are printed rather than described for the same reason: a reader can check
        # them against the table, which a claim about their relative size is not.
        # AXIS cells only. `edges["behind"]` reaches the non-axis columns now, and the
        # clause after this one names those separately — counting them here too made
        # 2026-08-14 render 「7 格、3 條軸」 and then name 2 of the same 7 again. Found by
        # reading the rendered page, which is the only thing that catches this class.
        axis_cols = {f for _a, c in INTENSE_AXES for f, _l in c}
        n_cells = len([f for f in edges["behind"] if f in axis_cols])
        gap = (f'：<strong>{n_cells} 格、{len(behind_ax)} 條軸</strong>——'
               f'因為 APM 就係攻擊除返自己嘅時間、PPS 就係粒數除返自己嘅時間，'
               f'同一件事數兩次會將個發現吹大，所以數「輸幾多樣」係數軸，唔係數格。'
               if n_cells > len(behind_ax) else '。')
        out.append(f'    <p class="ir-find">贏嘅係 <strong>{html.escape(win)}</strong>，'
                   f'但佢喺 <strong>{names}</strong> 呢 {len(behind_ax)} 條軸'
                   f'{"都" if len(behind_ax) > 1 else ""}<strong>輸蝕</strong>'
                   f'畀 {html.escape(lose)}——'
                   f'即係話呢局<strong>唔係攻得多嗰個贏</strong>。'
                   f'表入面粗體嗰啲就係佢落後嗰幾格{gap}{extra}</p>')
    else:
        rest_ax = [a for a, _c in INTENSE_AXES if a not in behind_ax and a not in ahead_ax]
        # Mirrors the claim's three branches — a level axis is named as level, never
        # swept under 「每一條軸都領先」 while the list quietly omits it.
        lead = (f'而佢喺 <strong>{"、".join(ahead_ax)}</strong> 每一條軸都'
                f'<strong>領先</strong>' if not rest_ax else
                f'佢喺 <strong>{"、".join(ahead_ax)}</strong> 領先，'
                f'喺 <strong>{"、".join(rest_ax)}</strong> 打成平手，一條軸都冇輸')
        # 唔使靠守 is about DOWNSTACKING, and 清走 is not an axis — printed off the axis
        # verdict it asserted something no lemma compared, and it was false on 2026-08-09,
        # whose winner trailed 清走 48 against 50 in the table right above it. Conditioned
        # on the proved 清走 comparison it stays on 2026-08-01, where the winner led it
        # 35 against 31. Two sessions, one branch, two different sentences — which is the
        # point: 08-01's defect was an unnamed 最高 B2B, 08-09's was a false claim.
        defended = _dir(edges, "garbage_cleared") == "behind"
        close = ('呢局攻擊上冇得拗，但唔可以話佢唔使守。'
                 if defended else '呢局冇得拗，唔使靠守就贏咗。')
        out.append(f'    <p class="ir-find">贏嘅係 <strong>{html.escape(win)}</strong>，'
                   f'{lead}——'
                   f'{close}'
                   f'{extra}'
                   f'呢個結果本身值得記低：最癲嘅一局唔係次次都有反轉。'
                   f'（{"、".join(paired)}每條軸都係一個總數加返佢自己嘅速率，'
                   f'兩格當一條軸計。）</p>')

    # The two per-piece rates, which is where these rounds are usually decided.
    if rates:
        bits = []
        for f, label in (("garbage_attack", "每粒棋攻擊"), ("garbage_cleared", "每粒棋清走")):
            r = rates.get(f)
            if not r:
                continue
            # 約, so the rule is the flooring one — routed through `fmt.quant` rather than
            # spelled `/1000:.3f` inline. At three places on an x1000 integer every rule agrees,
            # which is precisely why it had to be declared: an inline spelling here is a rule the
            # corpus can never contradict, and `check_rounding` now says so by name.
            pairs = "、".join(f'{html.escape(p)} 約 {_r3(r["values"][p])}'
                             for p in [c["player"] for c in cols] if p in r["values"])
            bits.append(f'<strong>{label}</strong>：{pairs}')
        out.append('    <p class="ir-split">' + "；".join(bits) + '。</p>')

    # The VS split. This is the one place the section explains an inversion instead of
    # merely pointing at it, so it carries its own caveat: the identity is OBSERVED in
    # this data, not a published formula, and the claim is a bound, never an equality.
    if splits:
        bits = []
        for s in sorted(splits, key=lambda s: s["player"] != win):
            bits.append(f'{html.escape(s["player"])} 嘅 VS ＝ 攻 約 {_r1(s["attack"])} '
                        f'＋ 清垃圾 約 {_r1(s["downstack"])}')
        out.append('    <p class="ir-split">' + "；".join(bits) + '。'
                   'VS 唔淨係攻擊——<strong>清走幾多垃圾都計埋落去</strong>，'
                   '所以一個攻少啲但清得快好多嘅人，VS 可以高過對面。'
                   '呢個拆法係<strong>喺呢批數據度睇返出嚟</strong>嘅，'
                   '唔係邊度公佈過嘅公式，所以 claim 證嘅係'
                   '「兩邊加埋同實際 VS 相差唔超過幾多」，'
                   '<strong>唔係「等於」</strong>。</p>')

    out.append('    <details class="ir-method"><summary>點計（撳開）</summary>')
    out.append('    <p class="ir-note">'
               f'個升勢嘅 Spearman rho {_rho("cleared_pp/intensity")}。'
               '個發現係「一路升」同埋佢自己個控制唔跟住升，唔係個 p 值：'
               '啲局係喺同一場、同一晚、同兩個人身上打出嚟，唔係獨立嘅，所以呢度每個 p 都偏細。'
               f'（旁證：raw p {CORPUS["tests"]["cleared_pp/intensity"]["raw"]}，'
               f'成個 family {CORPUS["m"]} 個測試，Bonferroni 校正後 '
               f'{CORPUS["tests"]["cleared_pp/intensity"]["adj"]}；Bonferroni 係 m × p，兩個數都印咗，驗得返。）'
               '表入面每個數都係由 claim 本身證嗰條式度攞返嚟，唔係喺呢度重新計一次；'
               '每粒嘅兩個率係用「乘返上去」嘅方式證嘅——claim 裏面冇除數，所以比較係 '
               '<code>甲×乙嘅粒數</code> 對 <code>乙×甲嘅粒數</code>，印出嚟嗰三個位就係個界證住嘅數。</p>')
    out.append('    <p class="ir-note">'
               '讀呢節要記住：<strong>呢度得一局</strong>。'
               '一局可以話畀你聽「有件事發生咗」，'
               '<strong>話唔到你聽「呢個人一向係咁」</strong>。'
               '開頭嗰個清走升勢係成個 corpus 嘅結果，<strong>唔係呢一局證出嚟</strong>；'
               '呢一局淨係做個例子，話畀你睇件事點樣發生。'
               '兩者邊個都唔證明到對方——'
               '成晚嘅走勢喺「數據對決」嗰節，逐局嘅原始數字喺「逐局全數據」。'
               '另外，表入面呢兩欄係<strong>一出一入</strong>，唔好溝埋：'
               '<strong>送出</strong>係佢掟出去嗰啲，'
               '<strong>食</strong>係抵銷完之後真係跌落佢塊板嗰啲。'
               '「逐局全數據」嗰邊仲有個<strong>射埋</strong>，'
               '嗰個係對面掟過嚟、排緊隊未 cancel 嗰啲——'
               '呢張表冇呢一欄。</p>')
    # The corpus figure in the lede is the one number here that is not a claim, so the
    # two things that could manufacture it are stated where the reader meets it. Both
    # were measured before the lede was written, not after — the death bias in
    # particular is an objection this section already documented against itself.
    t = CORPUS["tests"]
    out.append('    <p class="ir-note">'
               '個升勢查咗兩樣嘢先敢寫：'
               '一，<strong>唔係局長效應</strong>——同一個測試改成對住局嘅長度，'
               f'rho 得 {_rho("cleared_pp/duration")}'
               f'（raw p {t["cleared_pp/duration"]["raw"]}，校正後 '
               f'{t["cleared_pp/duration"]["adj"]}），即係乜都冇；'
               '反而 APM 同攻擊嗰種「越癲越唔準」嘅樣，先至係局長效應'
               f'（rho {_rho("apm/duration")} 同 {_rho("attack/duration")}，'
               f'校正後 {t["apm/duration"]["adj"]} 同 {t["attack/duration"]["adj"]}）——'
               '所以呢節以前用攻擊做主打嗰句，其實撐唔住。'
               '二，<strong>唔係「垃圾掟多咗、輸嗰個死咗冇得清」</strong>——'
               f'除返收到幾多垃圾之後個升勢仲強'
               f'（rho {_rho("cleared_per_received/intensity")}），'
               '而「食」呢個帶住同一個死亡偏差、但唔帶技術嘅數，冇升勢'
               f'（rho {_rho("received/intensity")}，raw p {t["received/intensity"]["raw"]}，'
               f'校正後 {t["received/intensity"]["adj"]}）。'
               '不過個偏差本身係真嘅，唔好當佢唔存在：'
               '<strong>清走同食對輸嗰個嚟講係有偏差嘅</strong>，'
               '因為佢死嗰陣塊板上面嗰啲垃圾，按定義就係冇清到。'
               '呢啲數全部由 <code>analysis/corpus_stats.py</code> 度返嚟、'
               '<code>pipeline/check_intense_corpus.py</code> 睇住，'
               '唔係打上去嘅。</p>')
    out.append('    </details>')
    out.append('    <p class="ir-note">Claim：'
               + html.escape(" · ".join(ids))
               + (" ⏳" if pending else " ✓") + '</p>')
    out += ['  </div>', '</section>']

    markup = "\n".join(out)
    # This section's Cantonese is authored here, not in prose/*.json, so no loader's
    # glyph check reaches it — the same hole pc_section and opener_section close the
    # same way. 净/实/约 have all been caught in review in this repo before.
    bad = sorted(set(markup) & SIMPLIFIED)
    if bad:
        raise SystemExit(f"intense_round: simplified glyph(s) {bad} — this report is "
                         "traditional-character Cantonese")
    return markup
