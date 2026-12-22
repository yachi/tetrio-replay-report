"""Gate: a published pooled figure that one round carries must say so.

    python3 -m pipeline.check_loo --write      # regenerate each session's loo.json
    python3 -m pipeline.check_loo --check      # re-measure, byte-compare, then gate the prose
    python3 -m pipeline.check_loo --check-prose  # prose only, against the COMMITTED artefacts
    python3 -m pipeline.check_loo --render     # print the annotations to paste
    python3 -m pipeline.check_loo --selftest   # plant corruptions, require catches

**The case.** 2026-08-14's published lost-regime APP gap is +1.7795 pp. Drop one round of 84 —
m11r2 — and it becomes +4.6537, a shift of 2.8742 pp, rank 1 of 84 and 1.72x the next largest.
「The floors have met」 is substantially a statement about that one round, and the paragraph
saying it does not mention it. ROADMAP item 5 asked for a gate that generalises past this case.

**What is measured.** For every figure this repo publishes as a *round-pooled* finding, the
leave-one-round-out shift vector: the figure recomputed with each round deleted in turn. The
statistic is `rel` = the largest single-round shift divided by the figure's own absolute value
— scale-free, so a percentage-point gap and a count of attack lines are comparable, and a
figure whose value is near zero is correctly the most fragile kind.

**The threshold is DERIVED, not picked.** Over the 17 published figures, sorted by `rel`:

    20.931  08-01  in-game score difference    base   -576   m6r5 -> +11480 (the sign flips)
     2.267  07-28  attack difference           base    -15   m8r8 ->     -49 (the sign flips)
     1.615  08-14  APP gap, lost rounds        base +1.780  m11r2 ->  +4.654   <- the case above
     1.306  08-09  APP gap, won rounds         base +1.848   m2r5 ->  +4.262
     0.969  08-01  attack difference           base    -32   m1r4 ->      -1
    ------------------------------------------------ 2.386x, the widest gap below the case
     0.406  and below: the twelve ordinary regime-gap entries, correctly silent

All five above the gap are the same rhetorical move — 「these two totals have converged」 — and
the twelve below it are ordinary series entries. Every cut in (0.406, 0.969) gives the identical
partition; 2.386x is the widest gap among the cuts that still catch the motivating case (the
9.2x gap at the very top catches only one figure and would have missed it). `THRESHOLD = 0.5`
is that interval's round number. **0 false positives on the published population.**

Three alternatives were measured and rejected: the ratio of the top shift to the second (fires
on 23 of 285 catalogue figures — at these n the ratio is noise), the absolute shift (m11r2's
2.87 pp is only 1.17x the largest absolute shift anywhere, so it does not separate at all), and
a scale-free concentration score (fires on 145 of 285).

**The remedy is the caveat, not silence.** A figure at `rel >= THRESHOLD` is satisfied by its
sentence carrying the leave-one-out annotation this file renders — the reader is told which
round the sentence rests on, and the sentence stays. `ANNOTATED` is the named exception list
of the cases already investigated, one entry per (session, figure) with its reason, following
`DT_ORDER_IN_OPENER` in pipeline/openers/openers.test.ts: **relax to a named list so a sixth case
has to be investigated rather than absorbed, never to a loosened threshold.** A figure that is
named and no longer crosses fails too — an unearned caveat is as stale as a missing one.

**Round granularity only.** Leave-one-MATCH-out is a different question and this threshold is
not calibrated for it: at match granularity 11 of the 17 figures cross 0.5 and the neighbours
either side of the cut sit 1.24x apart, against 5 and 2.386x at round granularity. It is not
even an upper bound in either direction — 08-14 reads 1.310 by match against 1.615 by round
(m11r2 and m11r5 are both in match 11 and pull opposite ways), while 07-22's lost gap reads
0.507 by match against 0.149 by round. Both are derivable from the same stored terms, so the
artefact carries both granularities' standing and `--check` prints both distributions; only
`round` gates. That is stated in the artefact (`granularities`) rather than in prose, because
prose is not a gate.

**What this gate cannot see.** Figures that are not round-pooled sums, and figures nobody has
added to `PUBLISHED`. The first is a real limit with a good reason: the AUC block is a mean of
per-round scores in {0, 0.5, 1}, so one round moves it by at most 1/(n-1) — `rel` lands near
0.012 for every column in every session and the gate would have no reach there even if it
looked. The second is the manual-list class this repo has been bitten by, so it is closed from
the other side: every measurable session must appear in `PUBLISHED` at least once, and every
entry's sentence must still be findable in its document. A reworded or deleted sentence FAILS.

**The artefact stores the per-round TERMS, never `rel`.** Two reasons, both load-bearing. The
terms are integers, so the JSON is byte-stable and `--check` can compare bytes — the house rule
at tools/triangle-oracle/cross-extract.mjs:11-12. And storing `rel` alone would hide which round
moved the figure, which is the only thing a reader can act on; it is also what makes the match
granularity derivable from the same file instead of a second measurement.
"""
import argparse
import decimal
import json
import os
import re
import sys

from .docs_gate import load_docs, paragraph, reword, row_membership, session_dirs

ARTEFACT = "loo.json"
SCHEMA = "loo/1"
REWORD = reword("pipeline/check_loo.py")

THRESHOLD = 0.5

WHAT = (
    "Leave-one-round-out sensitivity of the round-pooled figures this repo publishes as "
    "findings: each figure recomputed with every round deleted in turn. `rel` is the largest "
    "single-round shift over the figure's own absolute value, derived at read time from the "
    "per-round terms stored here — never stored, because a stored ratio hides WHICH round "
    "moved the figure, and because integers are what make this file byte-stable. A figure at "
    "rel >= 0.5 is one round's statement as much as the session's, and its sentence has to say "
    "so. This measures fragility, not error: a fragile figure is not a wrong figure."
)

# The two granularities the stored terms support, and where the threshold is calibrated.
# Stated in the artefact because a reader downstream has no other way to know that the same
# file answers a question the gate deliberately does not ask.
GRANULARITIES = {
    "round": {"gated": True, "reason": None},
    "match": {"gated": False, "reason": (
        "dropping a whole match drops rounds that can pull opposite ways, so this is a "
        "different question and THRESHOLD is not calibrated for it — over the published "
        "population 11 of 17 figures cross 0.5 by match against 5 by round, and the "
        "neighbours either side of the cut sit 1.24x apart against 2.386x. Neither "
        "granularity bounds the other: 2026-08-14 reads 1.310 by match and 1.615 by round, "
        "2026-07-22's lost gap 0.507 by match and 0.149 by round.")},
}


# --------------------------------------------------------------------------- the figures

# id -> (what it is, kind, the kind's argument, the unit its shift is quoted in)
#
# `rate_gap` is 100 * (p2's attack per piece) / (p1's attack per piece) - 100 restricted to a
# regime, which is how every APP figure in CLAUDE.md is built. `diff` is p1's pooled field
# minus p2's. Players are POSITIONAL (facts["players"][0], [1]); nothing in this pipeline is
# bound to the two names any more and this gate does not reintroduce that.
FIGURES = {
    "app_gap_won": ("the APP gap over each side's own won rounds", "rate_gap", "won", "pp"),
    "app_gap_lost": ("the APP gap over each side's own lost rounds", "rate_gap", "lost", "pp"),
    "app_gap_session": ("the session-level APP gap", "rate_gap", "all", "pp"),
    "attack_diff": ("player 1's pooled attack minus player 2's", "diff", "garbage_attack", "行"),
    "score_diff": ("player 1's pooled in-game score minus player 2's", "diff", "score", "分"),
}

# How many integers each kind stores per round. A row of the wrong width is a build error, not
# a figure that silently folds a missing column in as zero.
TERM_WIDTH = {"rate_gap": 4, "diff": 2}


def round_terms(kind, arg, recs, winner, p1, p2):
    """One round's contribution to a figure, as integers.

    A round outside the figure's regime contributes zeros rather than being dropped, so every
    figure's `terms` is indexed by the same round list and one round's label means the same
    thing across all of them.
    """
    if kind == "rate_gap":
        keep = {pl: arg == "all" or ((winner == pl) == (arg == "won")) for pl in (p1, p2)}
        return [recs[p1]["garbage_attack"] if keep[p1] else 0,
                recs[p1]["pieces"] if keep[p1] else 0,
                recs[p2]["garbage_attack"] if keep[p2] else 0,
                recs[p2]["pieces"] if keep[p2] else 0]
    if kind == "diff":
        return [recs[p1][arg], recs[p2][arg]]
    raise ValueError(kind)


def value(kind, terms):
    """The pooled figure over a subset of rounds, or None where it is undefined."""
    if kind == "rate_gap":
        n1 = sum(t[0] for t in terms)
        d1 = sum(t[1] for t in terms)
        n2 = sum(t[2] for t in terms)
        d2 = sum(t[3] for t in terms)
        if not d1 or not d2 or not n1:
            return None
        return 100.0 * (n2 / d2) / (n1 / d1) - 100.0
    if kind == "diff":
        return float(sum(t[0] - t[1] for t in terms))
    raise ValueError(kind)


# --------------------------------------------------------------------------- the measurement


def label(match_index, round_index):
    """`m11r2` — the match's position in the session and the round's 1-based position in it.

    facts.json numbers rounds from 0 and matches from 1; the prose and the ROADMAP both say
    m11r2 for the second round of the eleventh match, so the label converts and the parser
    below reads the match number back out of it rather than storing it twice.
    """
    return f"m{match_index}r{round_index + 1}"


_LABEL = re.compile(r"^m(\d+)r(\d+)$")


def match_of(lbl):
    m = _LABEL.match(lbl)
    if not m:
        raise ValueError(f"{lbl!r} is not a round label")
    return int(m.group(1))


def build(session, report_dir):
    """Measure every figure `PUBLISHED` names for this session and shape the artefact."""
    with open(os.path.join(report_dir, "facts.json"), encoding="utf-8") as fh:
        facts = json.load(fh)
    p1, p2 = facts["players"]
    rounds = [(label(m["index"], r["index"]), r["players"], r["winner"])
              for m in facts["matches"] for r in m["rounds"]]

    wanted = sorted({f for s, f, _ in PUBLISHED if s == session})
    if not wanted:
        # Every measurable session must be published somewhere; `problems` says so too, but a
        # --write that quietly produced an empty artefact would make that failure look like a
        # session whose figures happen to be safe.
        raise SystemExit(f"{session}: no entry in PUBLISHED. A session on disk with no "
                         f"published figure is the manual-list failure this gate is here to "
                         f"close — add its figures, or say in PUBLISHED why it has none.")
    figures = {}
    for fid in wanted:
        _, kind, arg, _unit = FIGURES[fid]
        figures[fid] = {"kind": kind,
                        "terms": [round_terms(kind, arg, recs, w, p1, p2)
                                  for _lbl, recs, w in rounds]}
    return {"schema": SCHEMA,
            "what": WHAT,
            "session": session,
            "granularities": GRANULARITIES,
            "rounds": [lbl for lbl, _, _ in rounds],
            "figures": figures}


def dumps(artefact):
    return json.dumps(artefact, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def artefact_path(report_dir):
    return os.path.join(report_dir, ARTEFACT)


# --------------------------------------------------------------------------- derived at read


def shifts(art, fid, granularity="round"):
    """[(shift, key, value_without)] sorted by shift descending, over the dropped keys.

    `key` is a round label at round granularity and `m<n>` at match granularity. A key whose
    removal leaves the figure undefined is skipped — that is a key the figure cannot be
    measured without, not a zero shift.
    """
    fig = art["figures"][fid]
    kind, terms, labels = fig["kind"], fig["terms"], art["rounds"]
    base = value(kind, terms)
    if base is None:
        return None
    keys = [lbl if granularity == "round" else f"m{match_of(lbl)}" for lbl in labels]
    out = []
    for key in dict.fromkeys(keys):
        kept = [t for t, k in zip(terms, keys) if k != key]
        v = value(kind, kept)
        if v is None:
            continue
        out.append((abs(v - base), key, v))
    out.sort(reverse=True)
    return out


def measured(art, fid, granularity="round"):
    """(base, rel, top shift, top key, value without it, ratio to the next), or None.

    `rel` is inf where the figure's own value is 0 — a figure sitting exactly on zero is
    carried entirely by whichever round is dropped, which is the fragile end of the scale and
    not a division to be guarded away.
    """
    got = shifts(art, fid, granularity)
    if not got or len(got) < 2:
        return None
    base = value(art["figures"][fid]["kind"], art["figures"][fid]["terms"])
    top, second = got[0], got[1]
    rel = top[0] / abs(base) if base else float("inf")
    ratio = top[0] / second[0] if second[0] else float("inf")
    return base, rel, top[0], top[1], top[2], ratio


# --------------------------------------------------------------------------- the formatter


def _down(x, places):
    """|x| truncated toward zero at `places`, sign preserved, as a Decimal.

    Toward zero, not floor: these are quoted magnitudes, and flooring -0.9999 to -1.00 would
    state a bigger movement than was measured. pipeline/fmt.py floors because 約 has to mean
    "at least this much"; nothing here is 約, and the safe direction for a signed value quoted
    without 約 is the one that never overstates it.
    """
    q = decimal.Decimal(1).scaleb(-places)
    d = decimal.Decimal(repr(x)).quantize(q, rounding=decimal.ROUND_DOWN)
    return d


def fmt_value(x, unit):
    """THE formatter for a value this gate publishes. Renderer and parser share it."""
    if unit == "pp":
        return f"{_down(x, 2):+.2f}%"
    return f"{int(_down(x, 0)):+d} {unit}"


def fmt_shift(x, unit):
    """THE formatter for a shift magnitude. Always non-negative, so truncation is a floor."""
    if unit == "pp":
        return f"{_down(x, 2):.2f} pp"
    return f"{int(_down(x, 0))} {unit}"


# A CJK glyph or a CJK/full-width punctuation mark. Chinese text wraps between ANY two of
# these, so a newline the author inserted there is not a space the annotation ever had.
_CJK = "　-〿一-鿿＀-￯"


def _norm(s):
    """Collapse whitespace runs to one space, then drop any space touching a CJK glyph.

    The documents are hard-wrapped at ~100 columns, so an annotation pasted into a paragraph
    is going to have a newline somewhere inside it. Comparing raw would make the gate fail on
    line wrapping, which teaches a reader to reflow the paragraph rather than read the gate.

    Collapsing alone is not enough and the reason is worth keeping: Chinese wraps between two
    adjacent glyphs, where the annotation has no space at all, so `行，\\n即係` would collapse
    to `行， 即係` and miss. Dropping spaces adjacent to CJK models exactly that wrap and
    nothing else — a space between two ASCII tokens survives, so `m1 1r2` still fails to match
    `m11r2`, which a blanket whitespace strip would have waved through.
    """
    s = " ".join(s.split())
    s = re.sub(f"(?<=[{_CJK}]) ", "", s)
    return re.sub(f" (?=[{_CJK}])", "", s)


def annotation(art, fid):
    """The exact string the figure's sentence must contain, or None if it is not measurable.

    One sentence, rendered here and searched for verbatim (modulo line wrapping, see `_norm`),
    so `--render` prints what to paste and a reworded annotation is a failure rather than a
    near-miss nobody notices.
    """
    if not readable(art, fid):
        return None
    got = measured(art, fid)
    if got is None:
        return None
    _base, _rel, shift, key, without, _ratio = got
    unit = FIGURES[fid][3]
    return (f"（留一局：抽走 {key}，數字變 {fmt_value(without, unit)}，"
            f"即係郁 {fmt_shift(shift, unit)}）")


# --------------------------------------------------------------------------- the population

# key -> (document, the regex that finds the sentence, what the sentence says)
#
# A regex and not a line number: CLAUDE.md is edited constantly and a line number would rot
# into a gate that checks the wrong paragraph while still passing. The whole PARAGRAPH is
# read (docs_gate.paragraph), because an annotation reads as well before the figure as after.
SENTENCES = {
    "regimes_0809": ("handbook/corpus.md", re.compile(r"the two regimes come\s+apart"),
                     "2026-08-09's won/lost regime decomposition"),
    "series": ("handbook/corpus.md", re.compile(r"won-gap runs"),
               "the per-session won-gap / lost-gap series"),
    "regimes_0814": ("handbook/corpus.md", re.compile(r"Same decomposition, opposite answer"),
                     "2026-08-14's won/lost regime decomposition"),
    "session_gap": ("handbook/corpus.md", re.compile(r"the \*session-level\* APP gap"),
                    "the session-level APP gap for 08-09 and 08-14"),
    "totals_0728": ("handbook/corpus.md", re.compile(r"Both totals are nearly equal"),
                    "2026-07-28's near-equal attack totals"),
    "totals_0801": ("handbook/corpus.md", re.compile(r"totals land on top of each other"),
                    "2026-08-01's near-equal attack and score totals"),
    "totals_0910": ("handbook/corpus.md", re.compile(r"the route covered nearly all of it"),
                    "2026-09-10's 47-line attack shortfall"),
    # A SESSION's own file, as the first 2026-10-03 build's `totals_1003` was: 2026-10-09's
    # narrative-beats.md publishes yachi's 58-line attack LEAD, and no CLAUDE.md sentence
    # does. Anchored on a phrase that file owns.
    "totals_1009": ("sessions/2026-10-09/report/narrative-beats.md",
                    re.compile(r"攻擊總數反超"),
                    "2026-10-09's 58-line attack lead"),
}

# (session, figure id, the sentence that publishes it). Every measurable session must appear.
PUBLISHED = (
    ("2026-07-22", "app_gap_won", "series"),
    ("2026-07-22", "app_gap_lost", "series"),
    ("2026-07-24", "app_gap_won", "series"),
    ("2026-07-24", "app_gap_lost", "series"),
    ("2026-07-28", "app_gap_won", "series"),
    ("2026-07-28", "app_gap_lost", "series"),
    ("2026-07-28", "attack_diff", "totals_0728"),
    ("2026-08-01", "app_gap_won", "series"),
    ("2026-08-01", "app_gap_lost", "series"),
    ("2026-08-01", "attack_diff", "totals_0801"),
    ("2026-08-01", "score_diff", "totals_0801"),
    ("2026-08-09", "app_gap_won", "regimes_0809"),
    ("2026-08-09", "app_gap_lost", "regimes_0809"),
    ("2026-08-09", "app_gap_session", "session_gap"),
    ("2026-08-14", "app_gap_won", "regimes_0814"),
    ("2026-08-14", "app_gap_lost", "regimes_0814"),
    ("2026-08-14", "app_gap_session", "session_gap"),
    # 2026-08-19 lands in the series sentence like 07-22 through 08-01 do, and it takes NO
    # `ANNOTATED` entry. That absence is a measured result, not an entry someone forgot:
    #
    #     app_gap_won      +6.2225 pp   m1r5   -> +7.9732   rel 0.281   1.42x the next of 70
    #     app_gap_lost    +11.0548 pp   m10r7  -> +9.1004   rel 0.177   1.31x
    #     app_gap_session +12.3975 pp   m4r8   -> +13.1183  rel 0.058   1.02x
    #     attack_diff         -236 行   m8r2   -> -204      rel 0.136   1.28x
    #     score_diff       -61639 分    m8r2   -> -52260    rel 0.152   1.14x
    #
    # Nothing crosses THRESHOLD and nothing flips sign; the highest is 0.281, well inside the
    # (0.406, 0.969) interval the threshold was derived in. Do NOT "fix" the missing caveats —
    # `problems` fails an ANNOTATED entry that no longer crosses for the same reason it fails a
    # missing one, so adding a 「得一局撐住」 here would break the build, not harden it.
    #
    # The last two figures are listed above but deliberately NOT published: no sentence quotes
    # 08-19's attack or score shortfall yet. They are recorded because they make the statement
    # stronger than 07-22's and 07-24's, which are also annotation-free — those two are quiet
    # only across the figures PUBLISHED names (07-22's unpublished attack_diff is rel 1.179 and
    # DOES flip sign), whereas every figure this session can measure sits below the threshold.
    # If a later prose pass publishes either one, add its row here and a SENTENCES key with it.
    ("2026-08-19", "app_gap_won", "series"),
    ("2026-08-19", "app_gap_lost", "series"),
    # 2026-08-25 lands in the series sentence too, and it takes NO `ANNOTATED` entry either.
    # Measured over all five figures the session can carry, exactly as 08-19's are above:
    #
    #     app_gap_won      +4.9454 pp   m8r1   -> +6.2874   rel 0.271   1.48x the next of 73
    #     app_gap_lost    +17.4771 pp   m8r8   -> +15.7720  rel 0.098   1.29x
    #     app_gap_session +11.9087 pp   m6r7   -> +11.1063  rel 0.067   1.26x
    #     attack_diff         -176 行   m9r6   -> -140      rel 0.205   1.03x
    #     score_diff       -85057 分    m6r7   -> -73066    rel 0.141   1.15x
    #
    # Nothing crosses THRESHOLD and nothing flips sign; the highest is 0.271, within a
    # hundredth of 08-19's 0.281 and likewise inside the (0.406, 0.969) interval the threshold
    # was derived in. So two sessions running need no caveat, which is worth stating because
    # 07-28 through 08-14 each carry one and four in a row reads as though it were universal.
    #
    # `attack_diff` is measured and NOT published, following 08-19: the shortfall table in
    # CLAUDE.md quotes this session's -176 exactly as it quotes 08-19's -236, and that table
    # has never been a `SENTENCES` target. The decision is recorded rather than left implicit —
    # if a later pass makes the shortfall table a gated sentence, both rows go in together.
    ("2026-08-25", "app_gap_won", "series"),
    ("2026-08-25", "app_gap_lost", "series"),
    ("2026-09-03", "app_gap_won", "series"),
    ("2026-09-03", "app_gap_lost", "series"),
    # 2026-09-10 ends the two-session quiet run and takes TWO `ANNOTATED` entries, which no
    # session but 2026-08-01 has done. Measured over all five:
    #
    #     app_gap_won     +11.9851 pp   m8r3   -> +13.9798  rel 0.166   1.12x the next of 65
    #     app_gap_lost     +1.2535 pp   m8r4   ->  +3.8619  rel 2.081   1.61x   <- annotated
    #     app_gap_session  +6.6492 pp   m8r3   ->  +7.6256  rel 0.147   1.09x
    #     attack_diff          -47 行   m2r9   ->      -11  rel 0.766   1.33x   <- annotated
    #     score_diff        -35607 分   m2r9   ->   -21310  rel 0.402   1.89x
    #
    # Neither annotated figure flips sign, and both are the 「these two totals converged」 move
    # this threshold was derived to catch. `score_diff` at 0.402 sits just under the cut and is
    # correctly silent — it is inside the (0.406, 0.969) interval's lower neighbourhood, which is
    # the closest any figure has come to the boundary without crossing it; recorded so that a
    # later session nudging it over is a decision rather than a surprise.
    #
    # `attack_diff` IS published here, unlike 08-19's and 08-25's, because this session's prose
    # quotes the −47 in its own sentences rather than only in CLAUDE.md's shortfall table.
    ("2026-09-10", "app_gap_won", "series"),
    ("2026-09-10", "app_gap_lost", "series"),
    ("2026-09-10", "attack_diff", "totals_0910"),
    # 2026-09-11 takes NO `ANNOTATED` entry, and the reason is worth recording because the
    # session's headline figures are the largest in the corpus. Measured over all five:
    #
    #     app_gap_won      +9.8152 pp   m6r6   ->  +7.6456  rel 0.221   1.40x the next of 51
    #     app_gap_lost     +4.6468 pp   m2r5   ->  +6.7258  rel 0.447   1.51x
    #     app_gap_session +12.4103 pp   m1r1   -> +14.0967  rel 0.136   1.94x
    #     attack_diff         -309 行   m4r4   ->     -276  rel 0.107   1.03x
    #     score_diff       -100950 分   m4r4   ->   -88913  rel 0.119   1.33x
    #
    # Nothing crosses THRESHOLD and nothing flips sign. But `app_gap_lost` at 0.447 is now the
    # CLOSEST any figure has come to the cut without crossing it, taking that place from
    # 2026-09-10's score_diff at 0.402 — and it sits inside the (0.406, 0.969) interval the
    # threshold was derived in, i.e. in the region where the derivation could not separate the
    # fragile from the robust. It is correctly silent under the rule as written and it is one
    # round from not being. Recorded for the same reason 09-10's 0.402 was: a later session
    # nudging this class over is then a decision rather than a surprise.
    #
    # Note what is NOT fragile here. The −309 attack difference is the largest in the corpus and
    # its rel is 0.107, the second-lowest ever measured on that figure — a big difference pooled
    # over 51 rounds is exactly the case leave-one-out cannot dent, which is the mirror image of
    # 09-10's −47 at rel 0.766. The two sessions are adjacent and opposite on the same figure.
    #
    # `attack_diff` and `score_diff` are measured and NOT published, following 08-19 and 08-25:
    # CLAUDE.md's shortfall table quotes the −309 but that table has never been a `SENTENCES`
    # target. If a later pass makes it one, both rows go in together.
    ("2026-09-11", "app_gap_won", "series"),
    ("2026-09-11", "app_gap_lost", "series"),
    # 2026-09-17 takes NO `ANNOTATED` entry, and for this session that absence carries more than
    # usual — it is the first session where BOTH regime gaps are large (won-gap rank 2 of twelve,
    # lost-gap rank 3), so 「both gaps large together」 is a claim about two pooled ratios and the
    # obvious question is whether either is one round's. Measured over both figures the session
    # can carry:
    #
    #     app_gap_won     +14.5734 pp   m5r1  -> +13.0205  rel 0.107  1.02x the next of 49
    #     app_gap_lost    +15.6310 pp   m3r8  -> +12.1009  rel 0.226  1.77x
    #
    # Neither crosses THRESHOLD, neither flips sign, and the larger of the two (0.226) is under
    # half the cut. The won-gap's 1.02x is the flattest x2nd column in the corpus: no single round
    # stands out at all, which is the opposite of 09-03's 2.57x. So the headline survives
    # leave-one-out on both figures, which is what entitles the prose to state it without a
    # caveat — and the measurement is recorded here precisely because 「no caveat」 must never be
    # an omission.
    #
    # `attack_diff` and `score_diff` are not built for this session (no near-equal-totals
    # sentence quotes them), following 08-19 and 08-25.
    ("2026-09-17", "app_gap_won", "series"),
    ("2026-09-17", "app_gap_lost", "series"),
    # 2026-09-19 takes NO `ANNOTATED` entry and sets the corpus minimum on this measurement —
    # every one of its five figures is quieter than any earlier session's version of it bar one.
    # Measured over all five:
    #
    #     app_gap_won      +5.8413 pp   m13r3 ->  +4.9635  rel 0.150  1.10x the next of 150
    #     app_gap_lost     +6.3927 pp    m5r4 ->  +7.1379  rel 0.117  1.10x
    #     app_gap_session +11.1598 pp    m1r5 -> +11.7174  rel 0.050  1.50x
    #     attack_diff         -476 行    m7r3 ->     -444  rel 0.067  1.03x
    #     score_diff       -117513 分    m7r3 ->  -105625  rel 0.101  1.08x
    #
    # Nothing crosses THRESHOLD, nothing flips sign, and the maximum (0.150) is the lowest any
    # session has recorded — the previous lowest was 09-17's 0.226. Four of the five are the
    # lowest `rel` ever measured on their own figure (08-14's app_gap_won at 0.080 is the one
    # exception).
    #
    # **Do not read that as 「150 rounds makes a pooled figure robust」.** It is the inference
    # this row invites and it is measured and false: over the thirteen sessions the rank
    # correlation between round count and maximum `rel` is −0.06. 08-01 at 53 rounds reads
    # 20.931 and 09-10 at 65 reads 2.081, while 07-22 at 79 reads 1.179. What makes this
    # session's figures quiet is that none of them sits near zero — the fragile kind this
    # file's header names — and its longest session happening also to be its quietest is a
    # coincidence of those two facts, not a relationship between them. Recorded here because
    # the next long session will invite the same inference.
    #
    # `attack_diff` and `score_diff` are measured and NOT published, following 08-19, 08-25 and
    # 09-11: CLAUDE.md's shortfall table quotes the −476, but that table has never been a
    # `SENTENCES` target. If a later pass makes it one, both rows go in together.
    # 2026-09-18 takes ONE `ANNOTATED` entry, and it is the first case on this measurement
    # whose fragility runs the OTHER WAY. Measured over all five:
    #
    #     app_gap_won      +8.3307 pp   m11r6 ->  +7.2659  rel 0.128  1.26x the next of 127
    #     app_gap_lost     +1.5434 pp    m1r7 ->  +0.5900  rel 0.618  1.16x   <- annotated
    #     app_gap_session  +8.9296 pp   m13r1 ->  +8.3933  rel 0.060  1.31x
    #     attack_diff          -352 行   m9r5 ->     -317  rel 0.099  1.06x
    #     score_diff       -139437 分   m13r1 ->  -127984  rel 0.082  1.19x
    #
    # **`rel` is direction-blind, and this is the session that shows what that costs.** In
    # 2026-08-14 and 2026-09-10 — the only other near-zero lost-gaps — the influential round was
    # holding the gap DOWN, so dropping it widened the gap and the 「floors have met」 reading
    # was what failed. Here dropping m1r7 takes the gap from +1.5434 to +0.5900, i.e. FURTHER
    # toward zero: the qualitative reading survives the drop and is strengthened by it, and only
    # the figure +1.54 is the one round's. The gate fires either way and correctly so — the
    # SIZE is one round's in all three — but a reader who takes 「fragile」 to mean 「the claim
    # might not hold」 would be wrong about this one, so the annotation says which way it moves.
    #
    # `attack_diff` and `score_diff` are measured and NOT published, following 08-19 through
    # 09-19: CLAUDE.md's shortfall table quotes the -352, and that table has never been a
    # `SENTENCES` target.
    ("2026-09-18", "app_gap_won", "series"),
    ("2026-09-18", "app_gap_lost", "series"),
    ("2026-09-19", "app_gap_won", "series"),
    ("2026-09-19", "app_gap_lost", "series"),
    # 2026-10-03 takes NO `ANNOTATED` entry. It was first published from five of the night's
    # twenty replays, and that version took three (a won-gap and two sign-flipping totals);
    # rebuilt from the full night, none of the three survives and nothing replaces them.
    # Measured over all five figures, 146 rounds:
    #
    #     app_gap_won      +4.7004 pp    m8r3 ->  +3.9563  rel 0.158  1.06x the next of 146
    #     app_gap_lost     +5.8315 pp    m1r4 ->  +6.5776  rel 0.128  1.00x
    #     app_gap_session  +7.2462 pp   m16r5 ->  +7.6113  rel 0.050  1.04x
    #     attack_diff          -395 行   m11r3 ->     -366  rel 0.073  1.07x
    #     score_diff      -101470 分   m11r3 ->   -91734  rel 0.096  1.07x
    #
    # Nothing crosses THRESHOLD and nothing flips sign; the maximum (0.158) is the second-lowest
    # any session has recorded, behind 09-19's 0.150. The subset's two sign flips were the
    # "near-zero total" kind this file's header names: five matches happened to land the attack
    # and score totals on top of each other, and the full night does not.
    #
    # `attack_diff` and `score_diff` are measured and NOT published, following 08-19 through
    # 09-19: the shortfall table in CLAUDE.md quotes the -395, and that table has never been a
    # `SENTENCES` target. The subset's `totals_1003` key, which gated a sentence about the two
    # totals converging, is gone with the sentence.
    ("2026-10-03", "app_gap_won", "series"),
    ("2026-10-03", "app_gap_lost", "series"),
    # 2026-10-09 takes ONE `ANNOTATED` entry, and it is the attack total, not a regime gap.
    # Measured over all five figures, 102 rounds:
    #
    #     app_gap_won     +12.2312 pp    m3r8 -> +13.8728  rel 0.134  1.46x the next of 102
    #     app_gap_lost     +7.4308 pp    m3r8 ->  +6.0600  rel 0.184  1.12x
    #     app_gap_session +11.5206 pp    m4r3 -> +10.8610  rel 0.057  1.13x
    #     attack_diff          +58 行    m7r8 ->      +23  rel 0.603  1.17x  <- annotated
    #     score_diff        +85519 分    m7r8 ->   +71165  rel 0.168  1.40x
    #
    # attack_diff is the near-zero total this file's header names as the fragile kind, and it
    # is published because it is the session's headline: the first night since 07-22 on which
    # yachi's attack total is the higher one. score_diff is measured and NOT published here —
    # the report quotes it only through G074, and at 0.168 it needs no caveat anyway.
    ("2026-10-09", "app_gap_won", "series"),
    ("2026-10-09", "app_gap_lost", "series"),
    ("2026-10-09", "attack_diff", "totals_1009"),
    # 2026-10-12 takes NO `ANNOTATED` entry. Measured over the two regime figures, 55 rounds:
    #
    #     app_gap_won      +7.1467 pp    m5r7 ->  +4.8757  rel 0.318  1.63x the next of 55
    #     app_gap_lost    +15.4449 pp    m8r5 -> +13.0401  rel 0.156  1.53x
    #
    # Both under THRESHOLD, the won-gap's 0.318 the nearer; neither sign moves. Its attack and
    # score totals are not published by any sentence this gate anchors on, so they are not
    # named here — add them, with a SENTENCES anchor, the day one is.
    ("2026-10-12", "app_gap_won", "series"),
    ("2026-10-12", "app_gap_lost", "series"),
    # 2026-10-20 takes TWO `ANNOTATED` entries, both regime gaps — the first session since 09-10
    # where both published regime figures cross. Measured over 30 rounds, the corpus's smallest:
    #
    #     app_gap_won      +7.2348 pp    m4r8 -> +11.7423  rel 0.623  1.60x the next of 30
    #     app_gap_lost     +1.2734 pp    m2r1 ->  -1.8777  rel 2.474  1.23x  <- SIGN FLIPS
    #
    # The lost gap is the near-zero kind this file's header names as the most fragile, and with
    # 30 rounds a single round is a large share of either pool. Its attack total (+80 to yachi)
    # is quoted only in the shortfall table, which is not a SENTENCES target.
    ("2026-10-20", "app_gap_won", "series"),
    ("2026-10-20", "app_gap_lost", "series"),
    # 2026-10-22 takes NO `ANNOTATED` entry. Measured over the two regime figures, 63 rounds:
    #
    #     app_gap_won     +15.1683 pp    m3r1 -> +13.0560  rel 0.139  1.28x the next of 63
    #     app_gap_lost    +20.1255 pp    m1r7 -> +18.0422  rel 0.104  1.39x
    #
    # Both far under THRESHOLD and neither sign moves: on the night with the corpus's largest
    # session APP gap, both regime gaps are large and spread over many rounds, which is 09-17's
    # reading. Its attack total is quoted only in the shortfall table, not a SENTENCES target.
    ("2026-10-22", "app_gap_won", "series"),
    ("2026-10-22", "app_gap_lost", "series"),
    # 2026-10-29 takes ONE `ANNOTATED` entry, the lost-regime gap. Measured over 68 rounds:
    #
    #     app_gap_won     +15.7232 pp    under THRESHOLD; its largest move is a whole match (m7, rel 0.115)
    #     app_gap_lost     +3.8604 pp    m2r3   ->  +1.4473  rel 0.625  1.08x
    #
    # The lost gap moves TOWARD zero, as 09-18's did; its attack total is quoted only in the
    # shortfall table, which is not a SENTENCES target.
    ("2026-10-29", "app_gap_won", "series"),
    ("2026-10-29", "app_gap_lost", "series"),
    # 2026-11-01 takes NO `ANNOTATED` entry. Measured over the two regime figures, 130 rounds:
    #
    #     app_gap_won     +10.2062 pp    m7r1 -> +11.6787  rel 0.144  1.15x the next of 130
    #     app_gap_lost    +14.6407 pp   m14r1 -> +13.5380  rel 0.075  1.21x
    #
    # Both far under THRESHOLD and neither sign moves. Its attack total (-138 to yachi) is
    # quoted only in the shortfall table, which is not a SENTENCES target.
    ("2026-11-01", "app_gap_won", "series"),
    ("2026-11-01", "app_gap_lost", "series"),
    # 2026-11-05 takes ONE `ANNOTATED` entry, the lost-regime gap. Measured over 67 rounds:
    #
    #     app_gap_won     +12.7389 pp    m6r1  ->  +14.4827  rel 0.137  1.01x
    #     app_gap_lost     -1.8838 pp    m7r6  ->   -0.7660  rel 0.593  1.03x
    #
    # The lost gap is the corpus's first negative one and moves TOWARD zero without its round.
    ("2026-11-05", "app_gap_won", "series"),
    ("2026-11-05", "app_gap_lost", "series"),
    # 2026-11-17 takes TWO `ANNOTATED` entries, both regime gaps, on 24 rounds (the corpus's
    # smallest): app_gap_won +6.9454 (m2r5 -> +1.3420, rel 0.807, 1.22x the next) and
    # app_gap_lost +3.7585 (m2r6 -> +6.6333, rel 0.765, 1.09x); neither sign moves.
    ("2026-11-17", "app_gap_won", "series"),
    ("2026-11-17", "app_gap_lost", "series"),
    # 2026-11-19 takes NO `ANNOTATED` entry. Over 44 rounds:
    #     app_gap_won     +6.8024 pp   m4r6 -> +3.6981  rel 0.456  1.20x the next of 44
    #     app_gap_lost    +9.1563 pp   m4r6 -> +7.0095  rel 0.234  1.07x
    ("2026-11-19", "app_gap_won", "series"),
    ("2026-11-19", "app_gap_lost", "series"),
    # 2026-11-23 takes NO `ANNOTATED` entry. Over 82 rounds:
    #     app_gap_won     +6.8887 pp   m6r3 -> +5.2189  rel 0.242  1.02x the next of 82
    #     app_gap_lost    +5.0536 pp   m4r2 -> +6.3218  rel 0.251  1.09x
    ("2026-11-23", "app_gap_won", "series"),
    ("2026-11-23", "app_gap_lost", "series"),
    # 2026-11-24 takes ONE `ANNOTATED` entry, the lost-regime gap. Over 72 rounds:
    #     app_gap_won     +6.1143 pp   m4r9 -> +7.3221  rel 0.197  1.00x the next of 72
    #     app_gap_lost    +1.8026 pp   m1r7 -> +3.4311  rel 0.903  1.01x
    ("2026-11-24", "app_gap_won", "series"),
    ("2026-11-24", "app_gap_lost", "series"),
    # 2026-11-25 takes ONE `ANNOTATED` entry, the won-regime gap. Over 62 rounds:
    #     app_gap_won     +2.7400 pp   m3r2 -> +0.5659  rel 0.793  1.23x the next of 62
    #     app_gap_lost    +8.6071 pp  m1r13 -> +6.0113  rel 0.302  1.46x
    ("2026-11-25", "app_gap_won", "series"),
    ("2026-11-25", "app_gap_lost", "series"),
    # 2026-11-26 takes NO `ANNOTATED` entry. Over 75 rounds:
    #     app_gap_won     +8.3420 pp   m7r10 -> +6.1669  rel 0.261  1.49x the next of 75
    #     app_gap_lost    +6.3620 pp   m5r9  -> +4.7238  rel 0.257  1.24x
    ("2026-11-26", "app_gap_won", "series"),
    ("2026-11-26", "app_gap_lost", "series"),
    # 2026-11-27: both regime gaps carry a round-level ANNOTATED entry.
    ("2026-11-27", "app_gap_won", "series"),
    ("2026-11-27", "app_gap_lost", "series"),
    # 2026-12-11 takes ONE `ANNOTATED` entry, the won-regime gap. Over 55 rounds:
    #     app_gap_won     +3.3336 pp   m2r7  -> +5.0024  rel 0.501  1.08x the next of 55
    #     app_gap_lost    +9.9430 pp   m3r11 -> +12.8016 rel 0.287  1.19x
    ("2026-12-11", "app_gap_won", "series"),
    ("2026-12-11", "app_gap_lost", "series"),
# 2026-12-12 takes ONE `ANNOTATED` entry, the won-regime gap. Over 117 rounds:
#     app_gap_won     +2.0700 pp   m1r7  -> +3.1311  rel 0.513  1.04x the next of 117
#     app_gap_lost    +6.3934 pp   m6r7  -> +4.8202  rel 0.246  1.61x
("2026-12-12", "app_gap_won", "series"),
("2026-12-12", "app_gap_lost", "series"),
# 2026-12-13: both regime gaps carry a round-level ANNOTATED entry. Over 97 rounds:
#     app_gap_won     +0.6261 pp   m3r10 -> +1.4733  rel 1.353  1.11x the next of 97
#     app_gap_lost    +0.0353 pp   m6r4  -> -1.5913  rel 46.07  1.16x
("2026-12-13", "app_gap_won", "series"),
("2026-12-13", "app_gap_lost", "series"),
)

# The named exception list: every (session, figure) already investigated, with the reason it
# crosses. Named, not a raised threshold — a sixth case must be looked at, and a case that
# stops crossing must be taken off the list and out of the prose.
ANNOTATED = {
    ("2026-12-13", "app_gap_won"): (
        "the won-regime gap is +0.6261 pp and m3r10 alone takes it to +1.4733 — WIDER, by "
        "0.8472, the sign surviving. m3r10 is the night's longest round (about 262 s), a round "
        "pinglamb won at .6074 attack per piece over 377 pieces, 6.6% of his 5745-piece "
        "winning-round pool; without that low-efficiency long win his winning rounds sit "
        "further above yachi's. `rel` 1.353, the next round 1.11x below it."),
    ("2026-12-13", "app_gap_lost"): (
        "the lost-regime gap is +0.0353 pp and m6r4 alone takes it to -1.5913 — the SIGN "
        "flips, 10-20's case. m6r4 is a round pinglamb lost at .8405 attack per piece over 163 "
        "pieces, 3.6% of his 4490-piece losing-round pool; without that high-efficiency loss "
        "his losing rounds sit below yachi's. The figure is near zero, so `rel` 46.07 is the "
        "kind check_loo's header calls correctly the most fragile; the next round 1.16x below it."),
    ("2026-12-12", "app_gap_won"): (
        "the won-regime gap is +2.0700 pp and m1r7 alone takes it to +3.1311 — WIDER, by "
        "1.0611, the sign surviving. m1r7 is a round yachi won at .9014 attack per piece over "
        "142 pieces, 2.8% of his 5048-piece winning-round pool, the highest rate of any win "
        "of his over 100 pieces that night; without that high-efficiency win his winning rounds sit "
        "further below pinglamb's. `rel` 0.513, the next round 1.04x below it."),
    ("2026-12-11", "app_gap_won"): (
        "the won-regime gap is +3.3336 pp and m2r7 alone takes it to +5.0024 — WIDER, by "
        "1.6688, the sign surviving. m2r7 is a round pinglamb won at .5628 attack per piece "
        "over 215 pieces, 8.0% of his 2702-piece winning-round pool, with less attack per piece "
        "than yachi in the same round; without that low-efficiency win his winning rounds sit "
        "further above yachi's. `rel` 0.501, the next round 1.08x below it."),
    ("2026-11-25", "app_gap_won"): (
        "the won-regime gap is +2.7400 pp and m3r2 alone takes it to +0.5659 — NARROWER, by "
        "2.1741, the sign surviving. m3r2 is the night's longest round (about 226 s, 208 lines), "
        "a round yachi won at .5433 attack per piece over 335 pieces, 10.5% of his 3193-piece "
        "winning-round pool; without that low-efficiency long win his winning rounds sit almost "
        "level with pinglamb's. `rel` 0.793, the next round 1.23x below it."),
    ("2026-11-27", "app_gap_won"): (
        "the won-regime gap is +3.8670 pp and m3r10 alone takes it to +1.6685 — NARROWER, by "
        "2.1985, the sign surviving. m3r10 is the night's third-longest round (about 195 s), a "
        "round yachi won at .5000 attack per piece over 288 pieces, 8.4% of his 3434-piece "
        "winning-round pool; without that low-efficiency long win his winning rounds sit closer "
        "to pinglamb's. `rel` 0.569, the next round 1.17x below it."),
    ("2026-11-27", "app_gap_lost"): (
        "the lost-regime gap is +2.9212 pp and m4r10 alone takes it to +0.8363 — NARROWER, by "
        "2.0849, the sign surviving. m4r10 is a round pinglamb lost at .7393 attack per piece "
        "over 211 pieces, 6.5% of his 3252-piece losing-round pool; without that high-efficiency "
        "loss his losing rounds sit almost level with yachi's. `rel` 0.714, the next round 1.16x "
        "below it."),
    ("2026-11-24", "app_gap_lost"): (
        "the lost-regime gap is +1.8026 pp and m1r7 alone takes it to +3.4311 — WIDER, by "
        "1.6285, the 08-14 / 09-10 direction. m1r7 is a round yachi lost at .6700 attack per "
        "piece over 297 pieces, 7.2% of his 4150-piece losing-round pool; without that "
        "high-efficiency loss his losing rounds sit further below pinglamb's. The sign "
        "survives; the size is that round's, and not that round's alone: m6r13 moves it "
        "almost as far. `rel` 0.903, the next round 1.01x below it."),
    ("2026-11-17", "app_gap_won"): (
        "the won-regime gap is +6.9454 pp and m2r5 alone takes it to +1.3420 — down by 5.6034, "
        "the sign surviving. m2r5 is a round yachi won at .5325 attack per piece over 231 "
        "pieces, 28% of his 817-piece winning-round pool on the corpus's smallest night (24 "
        "rounds), a low-efficiency long win that holds his won rate below pinglamb's. "
        "`rel` 0.807, the next round 1.22x below it."),
    ("2026-11-17", "app_gap_lost"): (
        "the lost-regime gap is +3.7585 pp and m2r6 alone takes it to +6.6333 — WIDER, by "
        "2.8748, the 08-14 / 09-10 direction. m2r6 is a round yachi lost at .6304 attack per "
        "piece over 230 pieces, 15% of his 1556-piece losing-round pool; without that "
        "high-efficiency loss his losing rounds sit further below pinglamb's. The sign "
        "survives; the size is that round's. `rel` 0.765, the next round 1.09x below it."),
    ("2026-11-05", "app_gap_lost"): (
        "the lost-regime gap is -1.8838 pp — the first NEGATIVE published lost-gap in the corpus: "
        "in the rounds each man lost, yachi's attack per piece is the higher — and m7r6 alone "
        "takes it to -0.7660, i.e. CLOSER to zero, the sign surviving. m7r6 is a round pinglamb "
        "lost at .4094 attack per piece over 149 pieces, one of his lowest losing-round rates. "
        "So the sign stands and what one round carries is the size -1.88. `rel` 0.593, the next "
        "round 1.03x below it."),
    ("2026-10-29", "app_gap_lost"): (
        "the lost-regime gap is +3.8604 pp and m2r3 alone takes it to +1.4473, i.e. CLOSER to "
        "zero — 09-18's direction, not 08-14's or 09-10's. m2r3 is a round pinglamb lost at "
        ".7236 attack per piece over 199 pieces: second by rate and third by size of the 30 "
        "rounds he lost, 7.4% of his losing-round piece pool. So the sign survives and 「the "
        "floors are close」 is sharpened by the drop; what one round carries is the figure +3.86. "
        "`rel` 0.625, the next round 1.08x below it."),
    ("2026-10-20", "app_gap_lost"): (
        "the lost-regime gap is +1.2734 pp — the corpus's second-narrowest after 09-10's "
        "+1.2535 — and m2r1 alone takes it to -1.8777, i.e. the SIGN flips: without that round "
        "yachi's losing-round attack per piece is the higher. m2r1 is a round pinglamb lost at "
        ".7361 attack per piece over 144 pieces, his third-highest rate among the 15 rounds he "
        "lost and his second-largest by pieces. So 「地板撞埋」 is that round's statement: "
        "the direction does not survive, only the reading that the two floors are close. `rel` "
        "2.474 is the second-largest ever measured here, on the corpus's smallest session."),
    ("2026-10-20", "app_gap_won"): (
        "the won-regime gap is +7.2348 pp and m4r8 alone takes it to +11.7423. m4r8 is the "
        "night's longest round (~233 s) and pinglamb's largest won round by far (336 pieces, "
        "20% of his winning-round pool), won at .5923 attack per piece — his second-lowest "
        "winning rate. One long, low-efficiency win holds his whole winning pool down; the "
        "sign survives, the size is that round's. `rel` 0.623, the next round 1.60x below."),
    ("2026-10-09", "attack_diff"): (
        "the attack totals are 5815 vs 5757, difference +58 — yachi AHEAD, which only 07-22 "
        "(+28) had done before — and m7r8 alone is 35 of it: without that round yachi leads by "
        "23. m7r8 is the night's longest round (~217 s), yachi's survival in which he cleared "
        "201 lines, the session high, and out-attacked pinglamb 207 to 172 — so it is the one "
        "round where the volume route ran longest. The sign survives the drop; 「多 58 條」 is a "
        "figure one round carries a little over half of. `rel` 0.603, with the next round at "
        "1.17x below it, so this is one long round rather than a concentrated outlier."),
    ("2026-09-18", "app_gap_lost"): (
        "the lost-regime gap is +1.5434 pp — the second-narrowest in the corpus, behind "
        "2026-09-10's +1.2535 — and m1r7 alone is 0.9535 of it. **It moves it the other way.** "
        "Dropping the round takes the gap to +0.5900, i.e. closer to zero, where 08-14's and "
        "09-10's influential rounds each took theirs further from it. So this is the first "
        "near-zero gap on this measurement whose 「地板撞埋」 reading SURVIVES its own leave-one-out "
        "and is sharpened by it; what does not survive is the figure +1.54. m1r7 is pinglamb's: "
        "he threw .7086 attack per piece over 151 pieces and LOST the round — 8th by rate among "
        "his 58 losing rounds and 5th by size, which is the combination rather than either "
        "extreme, and it is 3.2% of his whole losing-round piece pool. `rel` 0.618 ranks 9th of "
        "the 34 published figures, a hair under 09-03's 0.622."),
    ("2026-09-10", "app_gap_lost"): (
        "the lost-regime gap is +1.2535 pp — the narrowest in the corpus — and m8r4 alone is "
        "2.6084 of it, taking it to +3.8619. `rel` 2.081 is the third-largest ever measured "
        "here, behind 2026-08-01's score_diff and 2026-07-28's attack_diff, and it is the same "
        "rhetorical move as both: 「these two totals have converged」. m8r4 is the round where "
        "yachi threw .7207 attack per piece, his second-highest of the night, and LOST it — one "
        "high-efficiency losing round lifting his whole losing-round pool. The direction "
        "survives (the gap stays positive and stays the corpus's narrowest either way); the "
        "SIZE does not, and 「地板貼到實」 is that round's statement as much as the night's."),
    ("2026-09-10", "attack_diff"): (
        "the attack totals are 3280 vs 3327, so the difference is -47, and m2r9 alone is 36 of "
        "it — without that round it is -11. m2r9 is the round where yachi cleared 150 lines, "
        "the session's most, and pinglamb survived anyway. 「兩邊嘅總攻擊撞埋一齊」 survives; "
        "「爭 47 行」 is a figure one round owns. Same shape as 2026-08-01's -32 and "
        "2026-07-28's -15, except that this one does not flip sign."),
    ("2026-09-03", "app_gap_won"): (
        "the won-regime gap is 7.6621 pp and m3r6 alone is 4.7659 of it. `rel` 0.622 is only the "
        "sixth-largest in the corpus — but 2.57x the next round's shift IS the corpus maximum on "
        "the x2nd column (runner-up 1.72), so this is the most CONCENTRATED dependence rather "
        "than the most fragile figure; the five above it are mostly near-zero values, which this "
        "file's header already names as the fragile kind. m3r6 is "
        "the session's longest round (~210 s) and its highest line count (198), so it carries "
        "far more pooled pieces than any other; a pooled ratio over 46 rounds is exposed to "
        "exactly that. Without it the won gap is +2.90% against a lost gap of +3.88%, i.e. the "
        "「ceilings apart, floors close」 reading is that one round's and the session is level "
        "in both regimes. 「兩邊都爭得唔多」 survives; 「天花板爭得多過地板」 does not. Note "
        "the lost gap is fragile too at rel 0.485 — under THRESHOLD, so unannotated, but the "
        "level reading is the robust one from both sides."),
    ("2026-08-01", "score_diff"): (
        "the two in-game score totals are 0.05% apart, so their difference is -576 against "
        "totals near 1.09 million; m6r5 alone is +12056 and flips the sign. The convergence "
        "is real at session scale and the DIFFERENCE is not a stable quantity."),
    ("2026-07-28", "attack_diff"): (
        "the attack totals are 3264 vs 3249, so the difference is -15 and m8r8's 34 flips "
        "the sign. 「Both totals are nearly equal」 survives; 「yachi is 15 behind」 does not."),
    ("2026-08-14", "app_gap_lost"): (
        "ROADMAP item 5's motivating case. m11r2 moves the lost-regime gap 1.7795 -> 4.6537, "
        "rank 1 of 84 and 1.72x the next; 「the floors have met」 rests on that round. See "
        "the memory note m11r2-carries-the-floors-met-headline."),
    ("2026-08-09", "app_gap_won"): (
        "the mirror of the case above, one session earlier: m2r5 moves the won-regime gap "
        "1.8480 -> 4.2616. 「+1.8, the smallest in the corpus」 is the same shape of "
        "statement and rests on one round the same way."),
    ("2026-08-01", "attack_diff"): (
        "the attack totals are 3394 vs 3426, difference -32, and m1r4's 31 takes it to -1. "
        "「within 32 lines」 is a figure one round owns; 「the totals land on top of each "
        "other」 is not."),
}


# --------------------------------------------------------------------------- the gate


def load_artefacts(root):
    """{session: artefact or None}. A session on disk with no artefact maps to None."""
    arts = {}
    for session, d in session_dirs(root, require=("facts.json",))[0]:
        path = artefact_path(d)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                arts[session] = json.load(fh)
        else:
            arts[session] = None
    return arts


def _artefact_problems(session, art, published):
    out = []
    if art.get("schema") != SCHEMA:
        out.append(f"{session}: {ARTEFACT} declares schema {art.get('schema')!r}, want {SCHEMA!r}")
    if art.get("session") != session:
        out.append(f"{session}: {ARTEFACT} names session {art.get('session')!r}")
    if not art.get("what"):
        out.append(f"{session}: {ARTEFACT} carries no `what` — it would travel without the "
                   f"sentence saying this measures fragility and not error")
    if art.get("granularities") != GRANULARITIES:
        out.append(f"{session}: {ARTEFACT}'s `granularities` block does not match this "
                   f"file's. The match granularity's standing is stated in the artefact, not "
                   f"in prose; an artefact carrying a different one publishes a limit the "
                   f"gate does not honour")
    out += rounds_problems(session, art)
    figs = art.get("figures") or {}
    for fid in sorted({f for s, f, _ in published if s == session}):
        if fid not in figs:
            out.append(f"{session}: {ARTEFACT} carries no `{fid}`, which PUBLISHED says the "
                       f"documents quote. Absence is a failure here, not a skip")
            continue
        out += figure_problems(session, art, fid)
    for fid in sorted(set(figs) - {f for s, f, _ in published if s == session}):
        out.append(f"{session}: {ARTEFACT} carries `{fid}`, which PUBLISHED does not name. "
                   f"A measured figure nothing publishes is measured against nothing")
    return out


def rounds_problems(session, art):
    """The round list's own shape. Split out because `readable` below needs the predicate."""
    labels = art.get("rounds")
    if not isinstance(labels, list) or not labels:
        return [f"{session}: {ARTEFACT} carries no round list"]
    out = []
    bad = [x for x in labels if not (isinstance(x, str) and _LABEL.match(x))]
    if bad:
        out.append(f"{session}: {ARTEFACT} carries round label(s) {bad[:3]} that are not m<n>r<n>")
    if len(set(labels)) != len(labels):
        out.append(f"{session}: {ARTEFACT} repeats a round label, so a shift cannot be "
                   f"attributed to one round")
    return out


def figure_problems(session, art, fid):
    """One figure's own shape, as strings. Empty means `measured()` can read it."""
    fig = (art.get("figures") or {}).get(fid)
    if fig is None:
        return [f"{session}: {ARTEFACT} carries no `{fid}`"]
    want_kind = FIGURES[fid][1]
    if fig.get("kind") != want_kind:
        return [f"{session}: {fid} declares kind {fig.get('kind')!r}, want {want_kind!r}"]
    terms, labels = fig.get("terms"), art.get("rounds") or []
    if not isinstance(terms, list) or len(terms) != len(labels):
        return [f"{session}: {fid} carries {len(terms or [])} term rows against "
                f"{len(labels)} rounds — a figure indexed by a different round list "
                f"cannot name the round that moved it"]
    width = TERM_WIDTH[want_kind]
    if any(not isinstance(t, list) or len(t) != width
           or any(not isinstance(v, int) or isinstance(v, bool) for v in t)
           for t in terms):
        return [f"{session}: {fid}'s terms are not rows of {width} integers — a "
                f"non-integer term makes this file's bytes unstable, and a short row "
                f"folds a missing column in as zero"]
    return []


def readable(art, fid):
    """Can `measured()` read this figure at all?

    ONE predicate, used by the reporter above and by every consumer below. Deriving a number
    from an artefact whose shape has not been checked is how a gate ends up dying with an
    IndexError instead of printing the problem it was about to print — which is exactly what
    the planted short-row mutant did before this split existed. A traceback is not a verdict.
    """
    session = art.get("session", "?")
    return not (rounds_problems(session, art) or figure_problems(session, art, fid))


def distribution(arts, published, granularity="round"):
    """[(rel, session, fid, base, shift, key, without, ratio)] sorted by rel descending.

    Figures whose shape `readable` rejects are left out; `problems` reports them instead.
    """
    out = []
    for session, fid, _sentence in published:
        art = arts.get(session)
        if art is None or fid not in (art.get("figures") or {}) or not readable(art, fid):
            continue
        got = measured(art, fid, granularity)
        if got is None:
            continue
        base, rel, shift, key, without, ratio = got
        out.append((rel, session, fid, base, shift, key, without, ratio))
    out.sort(key=lambda r: -r[0])
    return out


def problems(arts, docs, published=PUBLISHED, annotated=ANNOTATED, sentences=SENTENCES):
    """Every problem in (artefacts, documents), as strings. Pure — no filesystem, no measuring."""
    out = []
    if not arts:
        out.append("no measurable sessions found at all — the glob found nothing to check")

    # Membership, through the same helper the coverage gate uses, and it carries the whole of
    # the absence rule: a session on disk that PUBLISHED does not name is a figure nobody
    # gated (the manual-list failure), and one it does name with no artefact on disk is the
    # missing-artefact failure. A second loop for the latter was written here and deleted —
    # no mutant could kill it, because this call reports every case first.
    out += row_membership("PUBLISHED", sorted({s for s, _, _ in published}), arts, ARTEFACT,
                          noun="leave-one-out sensitivity")

    for session in sorted(s for s, a in arts.items() if a):
        out += _artefact_problems(session, arts[session], published)

    # Every sentence PUBLISHED points at must still be findable, and its document must exist.
    paras = {}
    for key, (doc, anchor, says) in sorted(sentences.items()):
        if not any(k == key for _s, _f, k in published):
            out.append(f"{key}: names {says}, which PUBLISHED does not point any figure at. "
                       f"A sentence spec nothing uses is a spec nobody maintains")
            continue
        text = docs.get(doc)
        if text is None:
            out.append(f"{doc}: not found, so {says} cannot be checked. {REWORD}")
            continue
        para = paragraph(text, anchor)
        if para is None:
            out.append(f"{doc}: could not find {says}. {REWORD}")
            continue
        paras[key] = para

    for rel, session, fid, _base, _shift, _key, _without, _ratio in distribution(arts, published):
        art, named = arts[session], (session, fid) in annotated
        want = annotation(art, fid)
        sentence = next(k for s, f, k in published if (s, f) == (session, fid))
        says = sentences[sentence][2]
        if rel >= THRESHOLD and not named:
            out.append(
                f"{session} {fid}: one round moves this figure by {rel:.3f} of its own value "
                f"(threshold {THRESHOLD}), and it is not in ANNOTATED. This is a case past the "
                f"five the threshold was derived over — investigate it and add it BY NAME with "
                f"its reason, never by raising the threshold. Paste into {says}: {want}")
        elif rel < THRESHOLD and named:
            out.append(
                f"{session} {fid}: ANNOTATED names this figure, but one round now moves it by "
                f"only {rel:.3f} of its own value. The caveat in {says} is unearned — take it "
                f"out of both, or say in ANNOTATED why it stays")
        if not named:
            continue
        para = paras.get(sentence)
        if para is None:
            continue                       # already reported above
        if _norm(want) not in _norm(para):
            out.append(
                f"{session} {fid}: {says} carries no leave-one-out annotation, or a stale one. "
                f"The gate's remedy is the caveat, not silence — the sentence stays and gains: "
                f"{want}")
    return out


# --------------------------------------------------------------------------- rendering


def render(arts, published=PUBLISHED, annotated=ANNOTATED, sentences=SENTENCES):
    """The annotations to paste, and the distribution the threshold rests on."""
    lines = []
    for (session, fid), why in sorted(annotated.items()):
        art = arts.get(session)
        if art is None or fid not in (art.get("figures") or {}):
            lines.append(f"{session} {fid}: no artefact to render from")
            continue
        sentence = next((k for s, f, k in published if (s, f) == (session, fid)), None)
        says = sentences[sentence][2] if sentence else "(no sentence in PUBLISHED)"
        lines.append(f"{session} {fid} -> {says}\n    {annotation(art, fid)}\n    why: {why}")
    return "\n".join(lines) + "\n"


def print_distribution(arts, published=PUBLISHED, annotated=ANNOTATED, granularity="round"):
    """The sorted `rel` distribution, every run.

    The threshold rests on a 2.386x gap in a 17-figure population over six sessions. A seventh
    session that fills the gap in must be VISIBLE rather than silently absorbed, and the only
    thing that makes it visible is printing the distribution whether or not anything failed.
    """
    rows = distribution(arts, published, granularity)
    gate = " (gated)" if GRANULARITIES[granularity]["gated"] else " (NOT gated)"
    print(f"\n  leave-one-{granularity}-out, sorted by rel = |largest shift| / |value|"
          f"{gate}")
    print(f"      {'rel':>8s}  {'session':11s} {'figure':17s} {'value':>11s} "
          f"{'drop':>7s} {'shift':>10s} {'becomes':>11s} {'x2nd':>5s}")
    prev, crossed = None, 0
    for rel, session, fid, base, shift, key, without, ratio in rows:
        if prev is not None and prev >= THRESHOLD > rel:
            print(f"      {'-' * 8}  threshold {THRESHOLD} — the gap here is "
                  f"{prev:.3f} -> {rel:.3f} = {prev / rel:.3f}x "
                  f"(2.386x when it was derived)")
        prev = rel
        crossed += rel >= THRESHOLD
        mark = "  " if (session, fid) not in annotated else "* "
        print(f"  {mark}  {rel:8.3f}  {session:11s} {fid:17s} {base:11.4f} {key:>7s} "
              f"{shift:10.4f} {without:11.4f} {ratio:5.2f}")
    if prev is not None and prev >= THRESHOLD:
        print(f"      {'-' * 8}  threshold {THRESHOLD} — nothing below it in this population")
    print(f"      {crossed} of {len(rows)} figures at or above {THRESHOLD}; "
          f"`*` marks the ones ANNOTATED names")
    return rows


# --------------------------------------------------------------------------- selftest


def _synthetic():
    """Two sessions of hand-built terms: one fragile figure, one ordinary, one immune."""
    def rounds(n, match_size=4):
        return [label(i // match_size + 1, i % match_size) for i in range(n)]

    labels = rounds(12)
    # A `diff` whose per-round terms cancel to a near-zero total, with one round carrying it:
    # 11 rounds of (10, 10) and one of (10, 4) -> base +6, drop it and the base is 0. rel = 1.0.
    fragile = [[10, 10]] * 11 + [[10, 4]]
    # An ordinary `diff`: a base of +60 no single round can move by more than 6. rel = 0.1.
    ordinary = [[16, 10]] * 12
    # A rate gap that sits far from zero: every round identical, so every shift is 0.
    flat = [[60, 100, 66, 100]] * 12

    def art(session, figs):
        return {"schema": SCHEMA, "what": WHAT, "session": session,
                "granularities": json.loads(json.dumps(GRANULARITIES)),
                "rounds": labels,
                "figures": {fid: {"kind": FIGURES[fid][1], "terms": t}
                            for fid, t in figs.items()}}

    return {"2026-01-01": art("2026-01-01", {"attack_diff": fragile, "score_diff": ordinary}),
            "2026-01-02": art("2026-01-02", {"app_gap_won": flat})}


_SYN_SENTENCES = {
    "fragile": ("handbook/corpus.md", re.compile(r"the two totals converged"), "the fragile sentence"),
    "ordinary": ("handbook/corpus.md", re.compile(r"the ordinary series"), "the ordinary sentence"),
    "flat": ("handbook/corpus.md", re.compile(r"the flat gap"), "the flat sentence"),
}

_SYN_PUBLISHED = (
    ("2026-01-01", "attack_diff", "fragile"),
    ("2026-01-01", "score_diff", "ordinary"),
    ("2026-01-02", "app_gap_won", "flat"),
)

_SYN_ANNOTATED = {("2026-01-01", "attack_diff"): "the planted fragile case"}


def _syn_doc(arts, annotated=None):
    """A CLAUDE.md holding all three sentences, each annotated where ANNOTATED says so."""
    annotated = _SYN_ANNOTATED if annotated is None else annotated
    out = []
    for session, fid, key in _SYN_PUBLISHED:
        body = {"fragile": "the two totals converged", "ordinary": "the ordinary series",
                "flat": "the flat gap"}[key]
        note = ""
        if (session, fid) in annotated:
            note = " " + (annotation(arts[session], fid) or "")
        out.append(f"prelude — {body} this session.{note}")
    return {"handbook/corpus.md": "\n\n".join(out) + "\n"}


def _selftest(root):
    arts = _synthetic()
    docs = _syn_doc(arts)

    def run(a, d, published=_SYN_PUBLISHED, annotated=None):
        return problems(a, d, published,
                        _SYN_ANNOTATED if annotated is None else annotated, _SYN_SENTENCES)

    cases: list[tuple[str, object, object, dict, bool]] = [
        ("control: the fragile figure is annotated, the ordinary one is silent",
         arts, docs, _SYN_ANNOTATED, False)]

    # The synthetic fragile figure is built to be measurable, so this is a statement about the
    # fixture rather than a guard — but `annotation` returns None for an unreadable figure and
    # every mutant below rewrites this string, so a fixture that stopped producing one would
    # otherwise plant `None` into a dozen cases and fail them for the wrong reason.
    ann = annotation(arts["2026-01-01"], "attack_diff")
    assert ann is not None, "the synthetic fragile figure must render an annotation"

    # 1. the annotation is deleted from the prose
    stripped = {"handbook/corpus.md": docs["handbook/corpus.md"].replace(ann, "")}
    cases.append(("the annotation is deleted from the sentence", arts, stripped,
                  _SYN_ANNOTATED, True))

    # 2. the annotation quotes the wrong shift
    cases.append(("the annotation quotes the wrong shift", arts,
                  {"handbook/corpus.md": docs["handbook/corpus.md"].replace(ann, ann.replace("郁 6", "郁 3"))},
                  _SYN_ANNOTATED, True))

    # 3. the annotation names the wrong round
    cases.append(("the annotation names the wrong round", arts,
                  {"handbook/corpus.md": docs["handbook/corpus.md"].replace(ann, ann.replace("m3r4", "m1r1"))},
                  _SYN_ANNOTATED, True))

    # 4. a SIXTH case appears and nobody named it — the mutant the exception list exists for
    crossed = json.loads(json.dumps(arts))
    crossed["2026-01-01"]["figures"]["score_diff"]["terms"][0] = [16, 70]
    cases.append(("a second figure crosses the threshold and is not in ANNOTATED",
                  crossed, _syn_doc(crossed), _SYN_ANNOTATED, True))

    # 5. ...and the control that says what that rule is NOT: the same figure crossing IS
    #    accepted once it is named AND its sentence carries the annotation. Without this the
    #    rule could be "never let two figures cross", which is a threshold in disguise.
    both = dict(_SYN_ANNOTATED)
    both[("2026-01-01", "score_diff")] = "named in the control"
    cases.append(("control: the same second crossing, named and annotated",
                  crossed, _syn_doc(crossed, both), both, False))

    # 6. a named figure stops crossing — an unearned caveat is as stale as a missing one
    calmed = json.loads(json.dumps(arts))
    calmed["2026-01-01"]["figures"]["attack_diff"]["terms"] = [[16, 10]] * 12
    cases.append(("a named figure no longer crosses the threshold", calmed,
                  _syn_doc(calmed), _SYN_ANNOTATED, True))

    # 7. the sentence is reworded past the parser
    cases.append(("the sentence is reworded past the parser", arts,
                  {"handbook/corpus.md": docs["handbook/corpus.md"].replace("the two totals converged",
                                                          "they ended up close")},
                  _SYN_ANNOTATED, True))

    # 8. a session PUBLISHED names whose artefact is absent. Named, not unnamed: an unnamed
    #    one trips the not-on-disk rule instead (case 9 is that one), and the absence rule
    #    would then have no mutant of its own.
    cases.append(("a session PUBLISHED names has no artefact",
                  {**arts, "2026-01-01": None}, docs, _SYN_ANNOTATED, True))

    # 9. a session on disk that PUBLISHED does not name at all. Its artefact carries NO figure,
    #    on purpose: an artefact with a figure would also trip the orphan-figure rule below, and
    #    a mutant two guards catch proves neither of them.
    extra = json.loads(json.dumps(arts))
    extra["2026-01-09"] = json.loads(json.dumps(arts["2026-01-02"]))
    extra["2026-01-09"]["session"] = "2026-01-09"
    extra["2026-01-09"]["figures"] = {}
    cases.append(("a session on disk is in no PUBLISHED entry", extra, docs,
                  _SYN_ANNOTATED, True))

    # 10. the terms and the round list disagree in length. On the UNANNOTATED figure, because
    #     shortening the annotated one also changes its rendered annotation and the prose check
    #     would catch it — leaving the length guard itself unproved. (It was: the deletion sweep
    #     said so.) Truncated terms zip silently against the round list, so with no length guard
    #     this measures a figure over 11 of 12 rounds and reports nothing at all.
    short = json.loads(json.dumps(arts))
    short["2026-01-01"]["figures"]["score_diff"]["terms"].pop()
    cases.append(("a figure's terms are shorter than the round list", short, docs,
                  _SYN_ANNOTATED, True))

    # 11. a term is a float — byte-stability, and the reason `rel` is not stored
    floaty = json.loads(json.dumps(arts))
    floaty["2026-01-01"]["figures"]["attack_diff"]["terms"][0] = [10.0, 10]
    cases.append(("a term is a float rather than an integer", floaty, docs,
                  _SYN_ANNOTATED, True))

    # 11b. a term ROW is short. Distinct from 11 above and from 10: a two-integer row where
    # four are expected folds the missing columns in as zero, which is a figure measured over
    # a regime nobody asked for rather than a figure that fails to parse.
    narrow = json.loads(json.dumps(arts))
    narrow["2026-01-02"]["figures"]["app_gap_won"]["terms"][0] = [60, 100]
    cases.append(("a figure's term row is narrower than its kind", narrow, docs,
                  _SYN_ANNOTATED, True))

    # 11c. a round label that is not m<n>r<n>. The match granularity is derived by reading the
    # match number back out of the label, so an unparseable one is a file that cannot answer
    # the question the `granularities` block says it can.
    mislabelled = json.loads(json.dumps(arts))
    mislabelled["2026-01-01"]["rounds"][0] = "round one"
    cases.append(("a round label is not m<n>r<n>", mislabelled, docs, _SYN_ANNOTATED, True))

    # 11d. two rounds carrying the same label — a shift could then be attributed to either.
    doubled = json.loads(json.dumps(arts))
    doubled["2026-01-01"]["rounds"][1] = doubled["2026-01-01"]["rounds"][0]
    cases.append(("two rounds carry the same label", doubled, docs, _SYN_ANNOTATED, True))

    # 12. the granularity block is edited so the artefact publishes a limit the gate ignores
    regran = json.loads(json.dumps(arts))
    regran["2026-01-02"]["granularities"]["match"]["gated"] = True
    cases.append(("the artefact claims the match granularity is gated", regran, docs,
                  _SYN_ANNOTATED, True))

    # 13. an artefact carries a figure PUBLISHED does not name
    orphan = json.loads(json.dumps(arts))
    orphan["2026-01-02"]["figures"]["app_gap_lost"] = {
        "kind": "rate_gap", "terms": [[60, 100, 66, 100]] * 12}
    cases.append(("an artefact measures a figure nothing publishes", orphan, docs,
                  _SYN_ANNOTATED, True))

    # 13b. the annotation sits BEFORE the anchor phrase, in the same paragraph. A control, and
    # the only thing that pins docs_gate.paragraph to reading the whole paragraph rather than
    # forwards from the anchor: an author who leads with the caveat is writing the same
    # sentence, and a gate that only reads forwards would call it missing.
    ahead = {"handbook/corpus.md": docs["handbook/corpus.md"].replace(
        f"prelude — the two totals converged this session. {ann}",
        f"{ann} — 所以 the two totals converged this session.")}
    cases.append(("control: the annotation leads the sentence instead of trailing it",
                  arts, ahead, _SYN_ANNOTATED, False))

    # 14-16. the whitespace tolerance, stated in both directions. The two controls say the
    # gate survives a markdown reflow (Chinese wraps between two glyphs, where the annotation
    # has no space); the mutant says the tolerance is not a blanket whitespace strip, because
    # a space inside the round label names a different round.
    for what, was, now, must_fail in (
            ("control: the annotation survives a line wrap at a space",
             "抽走 m3r4", "抽走\nm3r4", False),
            ("control: the annotation survives a line wrap between two CJK glyphs",
             "行，即係", "行，\n即係", False),
            ("a space is planted inside the round label", "m3r4", "m3 r4", True)):
        text = docs["handbook/corpus.md"].replace(was, now)
        assert text != docs["handbook/corpus.md"], was     # a no-op mutant proves nothing
        cases.append((what, arts, {"handbook/corpus.md": text}, _SYN_ANNOTATED, must_fail))

    ok = True
    for name, a, d, annotated, must_fail in cases:
        failed = bool(run(a, d, annotated=annotated))
        good = failed == must_fail
        ok &= good
        print(f"  {'ok ' if good else 'BAD'} {name}: {'rejected' if failed else 'accepted'}"
              f"{'' if good else '  <- expected ' + ('rejection' if must_fail else 'acceptance')}")

    # The match granularity must NOT gate. Same planted crossing, read at match granularity:
    # its rel crosses there too, and the gate must still be reading `round`. Without this the
    # "round granularity only" sentence in the docstring is documentation, not behaviour.
    mrows = distribution(arts, _SYN_PUBLISHED, "match")
    rrows = distribution(arts, _SYN_PUBLISHED, "round")
    mrel = {(s, f): rel for rel, s, f, *_ in mrows}
    rrel = {(s, f): rel for rel, s, f, *_ in rrows}
    good = mrel != rrel and not run(arts, docs)
    ok &= good
    print(f"  {'ok ' if good else 'BAD'} control: the two granularities disagree "
          f"({rrel.get(('2026-01-01', 'score_diff'), 0):.3f} by round vs "
          f"{mrel.get(('2026-01-01', 'score_diff'), 0):.3f} by match) and only `round` gates")

    # The formatter is the renderer AND the parser, so a rendered annotation must be found in
    # the text it was rendered into. A format only this file agrees with would pass every case
    # above while gating nothing publishable.
    good = ann in docs["handbook/corpus.md"]
    ok &= good
    print(f"  {'ok ' if good else 'BAD'} control: a rendered annotation is found by the parser")

    # ...and it is still found once markdown wraps it, which is the only tolerance `_norm`
    # buys. A control rather than a mutant: without it the whitespace collapse could be
    # tightened back to an exact match and every case above would still pass, leaving a gate
    # that fails on a reflowed paragraph and teaches people to delete the annotation.
    # ...and pinned to the REAL document: every sentence PUBLISHED points at must still be
    # locatable in the committed CLAUDE.md. The figures there are allowed to be stale (the
    # annotations are not written yet); the sentences must still be FOUND.
    live = load_docs(root, sorted({d for d, _, _ in SENTENCES.values()}))
    for key, (doc, anchor, says) in sorted(SENTENCES.items()):
        text = live.get(doc)
        good = text is not None and paragraph(text, anchor) is not None
        ok &= good
        print(f"  {'ok ' if good else 'BAD'} control: the committed {doc} still carries "
              f"{says}: {'located' if good else 'NOT FOUND — the gate anchors nothing'}")

    planted = sum(1 for c in cases if c[4])
    print(f"{'ok ' if ok else 'FAIL'} selftest {planted} corruptions, "
          f"{'all caught' if ok else 'SOME MISSED'}")
    return 0 if ok else 1


# --------------------------------------------------------------------------- main


def _report(out, note):
    # The distribution above went to stdout and these go to stderr; in a CI log the two are
    # interleaved by buffering, and a failure printed before the table it refers to reads as a
    # failure about nothing.
    sys.stdout.flush()
    for line in out:
        print(f"FAIL {line}", file=sys.stderr)
    if out:
        print(f"\n{len(out)} problem(s). {note}", file=sys.stderr)
        return 1
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=os.path.join(os.path.dirname(__file__), ".."),
                    help="repository root (default: this file's)")
    ap.add_argument("--write", action="store_true", help="re-measure and write the artefacts")
    ap.add_argument("--check", action="store_true",
                    help="re-measure, byte-compare the artefacts, then gate the prose")
    ap.add_argument("--check-prose", action="store_true", dest="check_prose",
                    help="gate the prose against the COMMITTED artefacts, without re-measuring")
    ap.add_argument("--render", action="store_true",
                    help="print the annotations to paste into the documents")
    ap.add_argument("--selftest", action="store_true",
                    help="plant corruptions and require the gate to catch them, then exit")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)

    if args.selftest:
        return _selftest(root)

    measurable, excluded = session_dirs(root, require=("facts.json",))
    for d, why in excluded:
        # Named, never silently skipped — pipeline/codegen.py:76-78.
        print(f"  --  {os.path.relpath(d, root)}: not measured ({why})")
    if not measurable:
        print(f"FAIL no measurable session found under {root}/sessions", file=sys.stderr)
        return 1

    if args.render:
        print(render(load_artefacts(root)), end="")
        return 0

    if args.check_prose and not (args.write or args.check):
        arts = load_artefacts(root)
        docs = load_docs(root, sorted({d for d, _, _ in SENTENCES.values()}))
        for gran in GRANULARITIES:
            print_distribution(arts, granularity=gran)
        rc = _report(problems(arts, docs),
                     "--check-prose does NOT re-measure: it gates the documents against the "
                     "COMMITTED artefacts. Run --check for the byte-identity half. Paste the "
                     "annotations with --render.")
        if rc == 0:
            print(f"\n  ok  {len(arts)} sessions' artefacts and every sentence publishing "
                  f"them agree (no re-measurement — that is --check)")
        return rc

    if not (args.write or args.check):
        ap.error("one of --write, --check, --check-prose, --render, --selftest is required")

    fresh, stale = {}, []
    for session, d in measurable:
        art = build(session, d)
        path = artefact_path(d)
        if args.write:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(dumps(art))
            print(f"wrote {os.path.relpath(path, root)}")
            continue
        raw = ""
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                raw = fh.read()
        if not raw.strip().startswith("{"):
            stale.append(f"{os.path.relpath(path, root)} does not exist, or is not JSON")
            fresh[session] = None                # absence is a failure, not a skip
            continue
        if raw != dumps(art):
            stale.append(f"{os.path.relpath(path, root)} differs from a fresh run")
        fresh[session] = art

    if args.write:
        print("\nartefacts written. --write never checks the prose; run --check-prose next.")
        return 0

    for gran in GRANULARITIES:
        print_distribution(fresh, granularity=gran)
    docs = load_docs(root, sorted({d for d, _, _ in SENTENCES.values()}))
    rc = _report(stale + problems(fresh, docs),
                 "Regenerate the artefacts with --write, and print the annotations to paste "
                 "with --render.")
    if rc == 0:
        print(f"\n  ok  {len(fresh)} sessions reproduce byte-for-byte, and every published "
              f"figure one round carries says so")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
