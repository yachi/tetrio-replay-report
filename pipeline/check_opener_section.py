"""Gate: the opener section's rendered numbers must match sim/opener-facts.json.

    python3 -m pipeline.check_opener_section sessions/2026-08-09/report
    python3 -m pipeline.check_opener_section sessions/2026-08-09/report --selftest

The sibling of `check_forecast_section.py`, and it exists for the same reason: the rest of the
report is protected by Dafny lemmas over facts.json, this section is deliberately outside that
chain, so without its own guard its numbers could drift from their source with nothing to catch
it. The argument for re-rendering rather than sampling is spelled out there and is not repeated.

Ten things are checked:
  1. the committed region is EXACTLY what rendering this session's JSON produces;
  2. every per-player ordering figure appears in the rendered HTML;
  3. the section still declares itself unproved and carries no claim badge — promoting simulator
     output into the trust chain is precisely what this section exists to avoid;
  4. the section never states a C-Spin COUNT. This one is specific to this section and is the
     reason it needs its own gate rather than a copy of the forecast one. The slot-geometry
     share is ~9-in-10 for Triples and ~1-in-10 for Doubles, which makes it a Triple-shape
     detector; the control paragraph saying so is load-bearing, and a future edit that keeps the
     share while dropping the control would publish "89% of these were C-Spins" — a claim the
     data cannot support and the exact misreading the cross-tab was built to prevent.
  5. the ORDERING table keeps its class control. `cspin_order` counts a Triple before a Double,
     and harddrop files 38 openers under that signature, so the count names a class. Drop the
     paragraph and the table beside it becomes the C-Spin count checks 4 exists to prevent.
 5b. the ORDERING table also keeps its WINDOW control, and that one says what the unanimity is
     ABOUT. Every ordering count is scored on spins at lock <= window_pieces, so "354 of 354 rounds
     ran Triple-first" is a claim about OPENINGS that reads exactly like a claim about how these two
     throw T-spins at any point in a round. Measured after the window they come apart — 9 rounds
     corpus-wide, 7 with a Triple first and 5 with a Double first, which overlap because one round
     can hold both — so the section prints the two trios side by side and refuses to divide the
     second: a rate over three rounds reads far more confident than the data is. Both sentences are
     demanded whenever the artifact carries the split, INCLUDING for a session with no post-window
     round, because "we looked and this session had none" is the reading, and dropping it as an
     empty row leaves the table looking unqualified again.
  6. the NAMED-OPENER table keeps its three: the baseline column (the `<=N` band discriminates
     nothing, only an exact match does), the alias warning (two openers sharing a first-bag
     field are the same rounds twice), and the PCO ceiling (PCO is defined by an outcome, and
     the only trustworthy source for that outcome is facts.json, never this simulator).
  7. the PERFECT CLEAR TIMING keeps the two sentences that license it: the per-round agreement
     between the simulator's Perfect Clear count and the replay's own, and harddrop's ten-piece
     deadline. Those piece numbers are the only simulator figures in this section that a verified
     source could have contradicted; printing them without saying it did not is the same overclaim
     as a badge, and without the deadline "landed on piece 20" has nothing to be late for.
  8. the DONATION table keeps its well-provenance paragraph. Every donation in this corpus sits on
     a garbage-derived well, and the board source keeps the engine's seeded-RNG hole columns, which
     the replay does not record — so the count is a statement about a
     SHAPE the board offered and never about which column a player donated into. Drop the paragraph
     and a shape count becomes "this player donated into that well" 21 times, which is the strongest
     claim in this section and the one the data supports least. It also keeps the paragraph behind
     its window split: harddrop files the technique under `Mid-game T-Spin setups`, and these two
     columns are the check on that filing rather than a repetition of it — a check this corpus does
     not always pass (2026-07-28 donates more inside the opener than after it), which is exactly why
     the sentence may not be dropped back to the citation.
  9. the STMB CAVE table keeps BOTH cross-tabs. By depth: nearly every >=3-wide hit is one row
     deep, i.e. a dimple. By lines: the same gap fires MORE often under T-spin Triples, where it is
     ordinary TST residue. Either one alone leaves the count readable as a cave count, so both are
     demanded, together with the class note saying harddrop's own page calls the shape a Sky Prop
     variant that Shachiku Train shares — the same rule as the ordering table's class control. Its
     window split is demanded on the same footing and is the section's one POSITIVE result: not one
     wide gap in the corpus falls inside the opener window, so `Mid-game T-Spin setups` is measured
     here instead of quoted, and losing the sentence costs the reader the finding.

Every one of these controls has a mutant in `--selftest` that deletes its sentence and expects
a rejection. A control with no mutant proving it fires is a comment, not a gate.
"""
import difflib
import json
import os
import re
import sys

from pipeline import opener_section, region

BADGE = re.compile(r"data-claim|claim-badge|已驗證")

# The control the slot-geometry table may not be published without: the Doubles share, which is
# what makes the Triples share readable as a shape test. Matched on the sentence's own words
# rather than on a number, so it survives the numbers changing between sessions.
CONTROL_MARKERS = ("但消兩行嘅只有", "唔可以當成")

# The control the ORDERING table may not be published without, and the most load-bearing of the
# four. `cspin_order` counts a Triple before a Double, and harddrop files 38 openers under
# `Triple Double openers` — C-Spin, Honey Cup, Stray Cannon and Mountainous Stacking among them —
# so the number names a CLASS. Delete this paragraph and the table beside it reads as a C-Spin
# count, which is exactly the claim this section spent three tables refusing to make.
CLASS_MARKERS = ("分唔出呢一類入面邊個定式",)

# The control the NAMED-OPENER table may not be published without. Its `≤N 格` column is ~90% for
# every opener AND for the control set, so it discriminates nothing; only an exact match does.
# Losing the sentence that says so turns a similarity score into a repertoire claim.
NAMED_MARKERS = ("睇「一模一樣」嗰欄",)

# Two named openers with an identical first-bag field are the same rounds counted twice. The rows
# stay (the reader asked for MS1, MS2 and MS3 by name); the sentence forbidding their addition is
# what keeps the table honest.
ALIAS_MARKER = "唔可以加埋一齊"

# PCO is defined by an OUTCOME, and the outcome has a trustworthy source that is not this
# simulator. The sentence naming that source is the ceiling on the whole row.
PCO_MARKER = "clears.allclear"

# The timing figures ("this session's perfect clears landed on pieces 15 and 20") are the only
# numbers in this section that a VERIFIED source could have contradicted, and the only reason they
# may be printed is that it did not: the simulator's per-round count was compared with the replay's
# own counter for every round. Two sentences carry that, and each is a separate way of publishing
# the timing dishonestly if it goes:
#   - the agreement figure — without it the timing is an unchecked simulator number wearing the
#     same typeface as the checked ones;
#   - harddrop's own ten-piece deadline — without it "landed on piece 20" has nothing to be late
#     FOR, and the row reads as a PCO count rather than as the refutation of one.
TIMING_MARKERS = ("個回合啱", "harddrop 畫 PCO 嘅死線")

# The control the DONATION table may not be published without, and the one this section's board
# source forces. Two sentences, each closing a different way of over-reading the count:
#   - where the well came from — every donation here sits on a garbage-derived well, so the count
#     is about a board the opponent built, not a Tetris well the player kept;
#   - the garbage hole columns are the engine's seeded ones and the replay records none, which is
#     what turns "donated into that column" into an unsupportable claim while leaving "this shape
#     occurred" standing.
DONATION_MARKERS = ("條井邊度嚟", "垃圾窿嗰條欄")

# The STMB Cave table's two cross-tabs, kept as separate constants because they are demanded under
# DIFFERENT conditions: the depth sentence exists only when there is a wide gap to be shallow, while
# the Triple comparison is printed whenever there is anything to cross-tab — including the session
# where the Doubles count is zero and the Triples count is not, which is the control working.
CAVE_DEPTH_MARKER = "淨係深一行"
CAVE_TRIPLE_MARKERS = ("嘅 T-spin 底下出現咗", "TST 本身嘅殘形")

# And its class note, the same rule as CLASS_MARKERS one table up: harddrop's own page says the cave
# "is just Sky Prop but with 3 columns wide hole" and that a variation shares Shachiku Train's shape,
# so the geometry names a family. Without this the table reads as a count of one named technique.
CAVE_CLASS_MARKERS = ("唔係邊一個定式",)

# The ORDERING table's second control, and the one that says what its unanimity is ABOUT. Every
# ordering count is taken over spins at lock <= window_pieces, so 「兩種都有嘅回合全部先 Triple 後
# Double」 is a statement about OPENINGS that reads identically to a statement about how these two
# throw T-spins at any point in a round — and measured after the window, the two come apart. Two
# sentences carry it, each closing a different way of publishing the table dishonestly:
#   - the scope sentence, without which the table has no window in it at all and the reader has no
#     reason to look at the last three columns;
#   - the counts-not-a-rate sentence, because the post-window denominator is a handful of rounds per
#     session and the first thing anyone does with two counts is divide them. Same rule 全消 follows.
MIDGAME_MARKERS = ("淨係開局窗入面嘅嘢", "淨係報個數，唔會報比率")

# The DONATION table's window split. harddrop files the technique under `Mid-game T-Spin setups`;
# without this paragraph the two new columns are two more numbers, and with it they are the check on
# the page they came from — one this corpus does not always pass (2026-07-28 donates more in the
# opener than after it), which is exactly why it may not be dropped and replaced by the citation.
DONATION_WINDOW_MARKER = "捐窿係開局招定係中盤招"

# The STMB CAVE's window split, the section's one positive result: 0 of every wide gap in the corpus
# falls inside the opener window. Drop the sentence and the two columns are a breakdown; keep it and
# harddrop's `Mid-game T-Spin setups` filing is a thing this pipeline measured.
CAVE_WINDOW_MARKER = "唔係一句引述"

# THE DENOMINATOR ANCHOR, and it is the one gate here guarding against publishing something as MORE
# verified than it is rather than as less. Both tables now print a 「全局（replay 自己數）」 column
# sourced from the twice-extracted counters, and the temptation the moment a quarantined section
# gains a trust-chain number is to let that number's credibility spread over the whole table.
#
# Two sentences, and the pair is the point:
#   - the anchor sentence, without which the new columns are two more simulator numbers and the
#     reader has no way to know one of them is not;
#   - the NUMERATOR sentence, without which the anchor reads as "this table has been verified". It
#     has not: which clear was a donation, and how wide the gap under it was, still come from one
#     simulator with no second implementation.
# Deleting the second while keeping the first is precisely the edit that turns a denominator anchor
# into a false claim of verification, so both are demanded together, at both tables.
ANCHOR_MARKERS = ("個分母而家有第二個來源，分子冇", "但係分子照舊隔離")
CAVE_ANCHOR_MARKERS = ("呢個表個分母同樣錨咗", "分子一樣照舊隔離")

# THE SECOND ENGINE, and the marker is the WARNING rather than the result — because the result is
# the part nobody would delete and the warning is the part that carries it.
#
# Both verdicts are rare (39 caves and 103 donations in 4035 scored clears), so the overall
# agreement rate between the two engines is negatives agreeing with negatives: 96.5% for the
# donation, of which 1650 of 1659 are both engines saying "no". Split by the oracle's own verdict
# and the two tables come apart — cave 16/16 positives, donation 9/43. Publishing the overall rate
# without the sentence saying what is in its denominator is the single most misleading edit
# available in this section, and it is misleading in the direction of looking verified.
DUAL_ENGINE_MARKER = "咁樣量緊嘅係塊板嘅底"
# …and the coverage clause, without which "16 of 16, both engines" reads as the whole corpus when
# the comparison reaches 1719 of 4035 scored clears — the hand-port verifies a far shorter prefix.
DUAL_COVERAGE_MARKER = "hand-port 自己可核嗰段短好多"
# …and the board split, which is what makes the figure above readable at all. At 727 of the 1719
# comparison points the two engines are judging DIFFERENT boards, and splitting the positives by
# board equality resolves the donation's 9/43 completely: 6 of 6 on identical boards, 3 of 37 on
# boards that differ. Delete this and the section states a disagreement about donations while the
# measurement says the disagreement is about the board. Demanded once — the sentence is shared by
# both tables and each renders its own continuation.
DUAL_SPLIT_MARKER = "兩個引擎有冇睇緊同一塊板"
# The cave's continuation is its own marker because it is a DIFFERENT claim, and the failure mode is
# copying the donation's wording onto it. Its verdict survives boards that differ (13 of 13), which
# is robustness, not thirteen independent confirmations — that caveat is the whole reason the cave's
# split may be printed beside the donation's.
CAVE_SPLIT_MARKER = "咁係穩陣，唔等於啱"

# THE PER-MATCH TABLE's two controls, and they guard different things.
#
# SCOPE. This table counts T-spins at lock <= window_pieces; the round table three sections up
# prints whole-round TSD and TST from facts.json. Over the corpus the window holds 96.0% of every
# Triple and 20.4% of every Double, so the Double column is FIVE TIMES its own in-window figure. A
# reader with both in view will scope all of them to the opening, and the sentence is the only
# thing standing between them and that reading. Printing windowed TSD instead is not the repair:
# facts.json has no lock indices, so that column would be simulator-derived and the anchor — the
# whole reason a quarantined table may sit beside trust-chain numbers — is what would be lost.
PER_MATCH_SCOPE_MARKER = "唔同範圍，唔好夾埋計"
# THE RATIO REFUSAL, and it became necessary the day the two T-spin columns moved INTO this table
# (2026-08-24). Before that the scope warning was about two tables a reader had to hold in mind at
# once; now the C-Spin count and the T-spin counts sit in one row, which is what was asked for and
# also what makes the division look inviting. It is not available: the order is counted over SCORED
# rounds inside the opener window, the counters over EVERY round of the match, so a quotient has a
# numerator and a denominator drawn from different populations. The only relation that survives is
# the bound, which `emit-opener-facts.ts` asserts at build time.
PER_MATCH_RATIO_MARKER = "兩個分母根本唔同"
# NULL vs ZERO, and the rule behind it is ASYMMETRIC — which is why the sentence has to say so
# rather than just flag the column. Truncation of the verified prefix can only ever LOSE an order,
# never invent one, so an observed 1 stands and only an unobservable 0 is unknown. The symmetric
# rule (null every truncated round) was measured and moves the published corpus figure 527 -> 469,
# i.e. a rendering rule silently restating a measurement. `?? 0` here is the shape that published
# 「一個 Perfect Clear 都冇出過」 for five sessions holding 65.
PER_MATCH_NULL_MARKER = "截斷淨係會令個次序"
# …and its counterpart for a session where every round reached the window. Its own marker because
# it is a DIFFERENT claim — "we looked and none were unknown", not "unknown means unknown" — and
# because a session with no nulls is exactly where the column looks droppable.
PER_MATCH_NULL_ZERO_MARKER = "冇一格係估"

# THE CLASS CAVEAT'S SECOND DIRECTION. `_class_note` has always said the ordering over-counts (the
# whole `Triple Double openers` category fires it). It also UNDER-counts: harddrop's C-Spin page
# (oldid 42266) says the Triple is 「usually」 followed by a Double, and its 「T-Spin Triple and
# Imperial Cross」 continuation says to replace the Double outright — so a C-Spin down that road
# never produces the Double this column counts. ONE continuation, not six: an earlier revision of
# this comment said six, counting the section headings instead of reading them. LST Stacking and
# T-Spin Triple Tower both describe what follows a T-Spin Double, and Trinity / STSD branches on
# whether the TSD was already done, so all three still fire the column.
# Stating one direction and not the other is a sentence stronger than its evidence, which is the
# defect this repo keeps re-shipping under new names.
CLASS_BOTH_MARKER = "兩邊都唔準"


def problems(data, doc):
    """Every reason `doc`'s opener region disagrees with `data`; empty means it agrees."""
    start, end = region.markers("openers", "pipeline/build_report.py")
    i, j = doc.find(start), doc.find(end)

    if data is None:
        # A session with no simulator output must have no opener section. Asserted rather than
        # skipped: a stray region here would be one session's numbers in another's report, which
        # is the bug the forecast section actually shipped before it became session-scoped.
        if i >= 0 or j >= 0:
            return [f"has an opener region but no {opener_section.FACTS_REL}"]
        return []

    if i < 0 or j < 0:
        return ["opener region missing from report.html"]
    body = doc[i:j]
    bad = []

    # 1. exact re-render. Everything below is a containment test and cannot see a figure that
    #    came from nowhere; this can.
    committed = doc[i + len(start):j]
    # `section` returns None only for data None, which returned above; asserting it keeps the
    # type readable rather than leaving a `str | None` to be concatenated.
    rendered = opener_section.section(data)
    assert rendered is not None
    expected = "\n" + rendered + "\n"
    if committed != expected:
        diff = list(difflib.unified_diff(
            expected.splitlines(), committed.splitlines(),
            fromfile="rendered from opener-facts.json", tofile="committed report.html",
            lineterm="", n=1))
        bad.append("the committed opener region is not what this session's data renders to:\n"
                   + "\n".join("      " + d for d in diff[:40]))

    # 2. the ordering figures, which are the section's spine — inside the opener window and, since
    #    the window stopped being an unstated scope, outside it. The post-window ORDER figures are
    #    demanded only when there was a round to order: a session with none renders 「—」 for them,
    #    and asking for a literal "0" that any other number in the region would satisfy is a check
    #    that passes for the wrong reason.
    for p in data["ordering"]["players"]:
        want = [str(p["rounds_scored"]), str(p["rounds_with_both"]),
                str(p["cspin_order"]), str(p["dt_order"])]
        mg = p.get("mid_game")
        if isinstance(mg, dict):
            want.append(str(mg["rounds_with_both"]))
            if mg["rounds_with_both"]:
                want += [str(mg["cspin_order"]), str(mg["dt_order"])]
        for w in want:
            if w not in body:
                bad.append(f"{p['user']}: rendered HTML is missing ordering figure {w!r}")

    # 3. the quarantine invariants
    if data.get("report_eligible") is not False:
        bad.append("opener-facts.json no longer declares report_eligible:false")
    if "未經證明" not in body:
        bad.append("the section no longer declares itself unproved (未經證明)")
    if BADGE.search(body):
        bad.append("the section carries a claim badge — simulator output must not be badged")

    # 4. the slot-geometry control must accompany the slot-geometry share
    if data["slot_geometry"]["rows"] and any(r["n"] for r in data["slot_geometry"]["rows"]):
        for marker in CONTROL_MARKERS:
            if marker not in body:
                bad.append(f"the slot-geometry control is gone ({marker!r} missing) — the share "
                           "may not be published without the Doubles comparison beside it")

    # 5. the ordering table may not be published without the class control
    if data.get("ordering_class") and any(p["rounds_with_both"]
                                          for p in data["ordering"]["players"]):
        for marker in CLASS_MARKERS:
            if marker not in body:
                bad.append(
                    f"the ordering class control is gone ({marker!r} missing) — "
                    f"{data['ordering_class']['openers']} catalogued openers share the "
                    "Triple-before-Double signature, so the count may not stand alone as a "
                    "C-Spin figure")

    # 5b. and it may not be published without the WINDOW control either. `cspin_order` is scored on
    #     spins at lock <= window_pieces, so the unanimity is a statement about OPENINGS; the same
    #     ordering measured after the window goes both ways. Conditioned only on the artifact
    #     carrying the split — NOT on there being post-window rounds, because the session that has
    #     none renders "we looked and this session had none", which is the reading most likely to be
    #     dropped as an empty row and the one that leaves the table looking unqualified.
    if all(isinstance(p.get("mid_game"), dict) for p in data["ordering"]["players"]):
        for marker in MIDGAME_MARKERS:
            if marker not in body:
                bad.append(
                    f"the ordering window control is gone ({marker!r} missing) — every ordering "
                    "count is taken inside the opener window, so the table may not be published "
                    "without the post-window comparison beside it and without the sentence "
                    "refusing to turn its handful of rounds into a rate")

    # 5b. the per-match table's controls, demanded only when the artifact carries the block.
    per_match = data["ordering"].get("per_match")
    if per_match:
        if PER_MATCH_SCOPE_MARKER not in body:
            bad.append(
                f"the per-match scope control is gone ({PER_MATCH_SCOPE_MARKER!r} missing) — the "
                "ordering columns are counted inside the opener window over scored rounds while "
                "the TSD/TST columns beside them are whole-round over every round, and the window "
                "holds ~96% of Triples against ~20% of Doubles, so the row may not be published "
                "without the sentence saying so")
        if any(r.get("tspin_doubles") is not None for r in per_match) \
                and PER_MATCH_RATIO_MARKER not in body:
            bad.append(
                f"the per-match ratio refusal is gone ({PER_MATCH_RATIO_MARKER!r} missing) — the "
                "C-Spin count and the T-spin counters now sit in ONE row, which is exactly the "
                "layout that invites dividing them; they are drawn from different populations "
                "(scored rounds in-window against every round) and only the bound survives")
        if CLASS_BOTH_MARKER not in body:
            bad.append(
                f"the class caveat states only one direction ({CLASS_BOTH_MARKER!r} missing) — "
                "the ordering over-counts (the whole Triple Double category fires it) AND "
                "under-counts (harddrop's C-Spin page says 「usually」, and its 「T-Spin Triple "
                "and Imperial Cross」 continuation replaces the Double outright); "
                "publishing half of that is a sentence stronger than its evidence")
        unknown = sum(1 for r in data["ordering"]["per_round"] if r["cspin_order"] is None)
        marker = PER_MATCH_NULL_MARKER if unknown else PER_MATCH_NULL_ZERO_MARKER
        if marker not in body:
            bad.append(
                f"the per-match null control is gone ({marker!r} missing) — {unknown} round(s) "
                "could not be answered, and a table printing 「—」 without the sentence "
                "distinguishing UNKNOWN from zero reads as a measured absence")
        # the null count is a FIGURE, so it must also be present rather than merely described
        if unknown and str(unknown) not in body:
            bad.append(f"the per-match null count ({unknown}) is not printed anywhere in the "
                       "region — the reader cannot check the 「答唔到」 column sums to anything")

    # 6. the named-opener table's own controls
    no = data.get("named_openers")
    if no and any(p["boards_scored"] for o in no["openers"] for p in o["players"]):
        for marker in NAMED_MARKERS:
            if marker not in body:
                bad.append(f"the named-opener baseline control is gone ({marker!r} missing) — "
                           "the exact-match column may not be published without the control "
                           "column that says the ≤N band discriminates nothing")
        if any(o["occupancy_aliases"] for o in no["openers"]) and ALIAS_MARKER not in body:
            bad.append(f"the occupancy-alias warning is gone ({ALIAS_MARKER!r} missing) — two "
                       "openers share a first-bag field, so their rows are the same rounds and a "
                       "reader must be told not to add them")
    if data.get("session_perfect_clears") and PCO_MARKER not in body:
        bad.append(f"the PCO ceiling is gone ({PCO_MARKER!r} missing) — PCO is defined by an "
                   "outcome, and the row may not be published without the verified source that "
                   "bounds it")

    # 7. Perfect Clear TIMING is the one simulator figure here with a verified counterpart, so it
    #    is published only together with the comparison against it. Checked when the artifact says
    #    the comparison passed AND the session has a perfect clear to place — a session with none
    #    renders no timing sentence and must not be asked for one.
    timing = data.get("perfect_clear_timing")
    spc = data.get("session_perfect_clears")
    # The same condition `_pco_note` renders the timing sentence under, written once here rather
    # than approximated: a gate that demands a control the section had no reason to print fails
    # the honest report and teaches everyone to delete the gate.
    if timing and timing["check"]["agrees"] and spc and sum(spc["per_player"].values()):
        for marker in TIMING_MARKERS:
            if marker not in body:
                bad.append(f"the Perfect Clear timing control is gone ({marker!r} missing) — "
                           "the piece numbers come from the simulator and may only be published "
                           "beside the per-round count check that licenses them and beside "
                           "harddrop's own deadline that gives them a meaning")

    # 8. the donation count may not be published without the paragraph saying whose well it was and
    #    what the board source cannot establish about it. Conditioned on there BEING a donation,
    #    which is the same condition `_donation_note` renders under: an artifact predating the
    #    metric, or a session that donated nothing, has no such paragraph and must not be asked for
    #    one.
    # 8b. the denominator anchor. Demanded whenever the artifact carries a check that HELD — that is
    #     the same condition `_anchor_note` / `_cave_anchor_note` render under, and the same one that
    #     puts the 「全局」 columns in the two tables. An artifact predating the anchor, or one whose
    #     per-round check failed, prints neither the columns nor the paragraphs.
    dn = data.get("donation")
    if (dn or {}).get("counter_anchor", {}).get("agrees"):
        for marker in (*ANCHOR_MARKERS, *CAVE_ANCHOR_MARKERS):
            if marker not in body:
                bad.append(f"the denominator anchor is gone ({marker!r} missing) — the 「全局」 "
                           "columns come from the replay's own twice-extracted T-spin counters, "
                           "and they may not be published without BOTH the sentence saying so and "
                           "the sentence saying the numerators are still simulator-only. Keeping "
                           "the first without the second publishes a quarantined table as verified")

    # 8c. the second engine. Demanded whenever either metric has a positive in comparison range —
    #     the same condition `_dual_engine_note` renders under. A check with no positive to agree
    #     about is decorative and prints nothing, so asking for the paragraph then would fail a
    #     session that is behaving correctly.
    if any((data.get(m) or {}).get("dual_engine", {}).get(k, {}).get("agreement_on_positives")
           for m, k in (("donation", "donation"), ("stmb_cave", "cave"))):
        for marker in (DUAL_ENGINE_MARKER, DUAL_COVERAGE_MARKER):
            if marker not in body:
                bad.append(f"the second-engine reading is gone ({marker!r} missing) — both verdicts "
                           "are rare, so the two engines' OVERALL agreement is negatives agreeing "
                           "with negatives (1292 of the donation's 1301), and neither the rate nor "
                           "the cave's 13-of-13 may be published without the sentence saying what "
                           "is in the denominator and how far the comparison reaches")
        # …and the board split, PER METRIC. Each sentence is demanded only when its OWN metric has
        # a positive in the split, which is the condition `_board_split_note` renders under — it
        # returns "" for a metric whose `positives_same_board + positives_diff_board` is 0, because
        # there is no row to caveat.
        #
        # This used to demand BOTH sentences whenever EITHER metric carried a `board_split`, and
        # 2026-09-17 is the first session where that is wrong: the comparison reaches 2 donation
        # positives and NO cave positive, so the generator correctly prints the donation's split and
        # no cave caveat, and the gate failed a report that was behaving exactly as designed. The
        # repair is not a relaxation — a metric WITH positives still owes its sentence, so the only
        # reports that newly pass are the ones with nothing to say. The lesson is the one CLAUDE.md
        # states for `OPENER_LOCKS`: a gate whose condition is coarser than its generator's reads as
        # "this caveat is missing" when the truth is "this table is empty".
        def _split_positives(metric, key):
            sp = ((data.get(metric) or {}).get("dual_engine", {}).get("board_split") or {}).get(key)
            return (sp["positives_same_board"] + sp["positives_diff_board"]) if sp else 0

        if _split_positives("donation", "don"):
            if DUAL_SPLIT_MARKER not in body:
                bad.append(f"the board split is gone ({DUAL_SPLIT_MARKER!r} missing) — at 727 of "
                           "the 1719 comparison points the two engines judge DIFFERENT boards, and "
                           "that is what resolves the donation's 9/43 into 6-of-6 on identical "
                           "boards and 3-of-37 on boards that differ. Without it the section "
                           "reports a disagreement about donations that the measurement says is a "
                           "disagreement about the board")
        if _split_positives("stmb_cave", "cave"):
            if CAVE_SPLIT_MARKER not in body:
                bad.append(f"the cave's split caveat is gone ({CAVE_SPLIT_MARKER!r} missing) — the "
                           "cave agrees 13 of 13 on boards that DIFFER, which is the verdict being "
                           "robust to the drift, not thirteen independent confirmations. Printing it "
                           "beside the donation's split without that sentence copies the donation's "
                           "reading onto a claim of a different kind")

    if dn and sum(p["donations"] for p in dn["players"]):
        for marker in DONATION_MARKERS:
            if marker not in body:
                bad.append(f"the donation well-provenance control is gone ({marker!r} missing) — "
                           "every donation here sits on a garbage-derived well and the board "
                           "source's hole columns are the engine's seeded ones, which the replay "
                           "does not record, so the count may not be published as which well was "
                           "donated into")
        # and the split by the opener window, which is the measurement behind harddrop's own filing
        # of the technique. Demanded under the same condition the paragraph renders under: an
        # artifact predating the split, or a session that donated nothing, has no such sentence.
        if dn.get("opener_window_pieces") is not None and DONATION_WINDOW_MARKER not in body:
            bad.append(f"the donation window split is gone ({DONATION_WINDOW_MARKER!r} missing) — "
                       "harddrop files the technique under `Mid-game T-Spin setups`, and the two "
                       "window columns may not be published without the paragraph saying this "
                       "corpus was measured against that filing rather than quoting it")

    # 9. the cave count may not be published without either cross-tab. Same split as the section
    #    renders them under: the depth sentence needs a wide gap to exist, the Triple comparison
    #    and the class note need only a scored T-spin to compare against.
    sc = data.get("stmb_cave")
    if sc:
        scored = sum(p["tspin_doubles_scored"] for p in sc["players"])
        scored += sc["triple_control"]["tspin_triples_scored"]
        if sum(p["width_ge_3"] for p in sc["players"]) and CAVE_DEPTH_MARKER not in body:
            bad.append(f"the cave depth control is gone ({CAVE_DEPTH_MARKER!r} missing) — a "
                       "3-wide gap one row deep is a dimple, and the width count may not be "
                       "published without the depth cross-tab that says how many were")
        # The window split, demanded under the same condition it renders under: a wide gap to place,
        # and an artifact that knows where the window ends. This is the section's one POSITIVE
        # result — 0 of every wide gap in the corpus falls inside the opener — so losing the
        # sentence costs the reader the finding, not just a caveat.
        if (sc.get("opener_window_pieces") is not None
                and sum(p["width_ge_3"] for p in sc["players"])
                and CAVE_WINDOW_MARKER not in body):
            bad.append(f"the cave window split is gone ({CAVE_WINDOW_MARKER!r} missing) — the "
                       "two window columns may not be published without the sentence that turns "
                       "harddrop's `Mid-game T-Spin setups` filing from a citation into this "
                       "corpus's own measurement")
        if scored:
            for marker in (*CAVE_TRIPLE_MARKERS, *CAVE_CLASS_MARKERS):
                if marker not in body:
                    bad.append(
                        f"the cave Triple/class control is gone ({marker!r} missing) — the same "
                        "shape fires under T-spin Triples as ordinary TST residue, and harddrop "
                        "files the geometry as a Sky Prop variant, so the count names a family "
                        "and may not stand alone as an STMB Cave figure")

    return bad


def _selftest(report_dir):
    """Controls: the gate must PASS the committed pair and FAIL every corruption of it."""
    data = opener_section.load(report_dir)
    if data is None:
        print(f"FAIL selftest needs a session WITH opener data; {report_dir} has none",
              file=sys.stderr)
        return 1
    with open(os.path.join(report_dir, "report.html"), encoding="utf-8") as fh:
        doc = fh.read()

    start, end = region.markers("openers", "pipeline/build_report.py")
    i, j = doc.find(start), doc.find(end)
    if i < 0 or j < 0:
        print("FAIL selftest: no opener region to corrupt", file=sys.stderr)
        return 1
    head, body, tail = doc[:i + len(start)], doc[i + len(start):j], doc[j:]

    cases = [("control: the committed pair agrees", data, doc, False)]

    # Plant a foreign value over every distinct number the section renders, one at a time.
    # Derived from the region rather than listed as constants, so the control is a completeness
    # statement about the section's figures instead of the handful someone remembered.
    # The corruption is applied INSIDE the region: replacing across the whole document hits an
    # earlier legitimate occurrence first, which the gate then rightly ignores.
    seen = set()
    for m in re.finditer(r"\d+(?:\.\d+)?", body):
        tok = m.group(0)
        if tok in seen:
            continue
        seen.add(tok)
        alt = tok[:-1] + str((int(tok[-1]) + 1) % 10)      # same shape, same width
        cases.append((f"planted figure {tok} -> {alt}", data,
                      head + body[:m.start()] + alt + body[m.end():] + tail, True))

    # A figure changed in the JSON without rebuilding the report is the same drift from the
    # other side. WHICH field moves the render is decided by re-rendering rather than written
    # down, so this case cannot quietly stop corrupting anything the way the forecast gate's
    # hardcoded field did when the round AUC dropped out of its prose.
    rendered = opener_section.section(data)
    moved = None
    for path in (("ordering", "players", 0, "cspin_order"),
                 ("ordering", "players", 0, "rounds_with_both"),
                 ("first_bag", "clean"),
                 ("slot_geometry", "rows", 0, "n"),
                 ("catalogue", "pages")):
        stale = json.loads(json.dumps(data))
        node = stale
        try:
            for k in path[:-1]:
                node = node[k]
            if not isinstance(node[path[-1]], int):
                continue
            node[path[-1]] += 7
        except (KeyError, IndexError, TypeError):
            continue
        if opener_section.section(stale) != rendered:
            moved = (".".join(str(k) for k in path), stale)
            break
    if moved is None:
        # Not a skip: if no field of the JSON changes what the section renders, this gate is
        # comparing the report against nothing and the whole file is decorative.
        print("FAIL selftest: no JSON field moves the render — the gate cannot see its data",
              file=sys.stderr)
        return 1
    cases.append((f"data moved but the report was not rebuilt ({moved[0]})", moved[1], doc, True))

    anchor = "C-Spin 同 DT 砲（未經證明）"
    if anchor in body:
        cases.append(("a claim badge appears on simulator output", data,
                      head + body.replace(anchor, anchor + '<span class="claim-badge">✓</span>', 1)
                      + tail, True))
        cases.append(("the section stops declaring itself unproved", data,
                      head + body.replace(anchor, "C-Spin 同 DT 砲", 1) + tail, True))

    # The control paragraph is the reason the slot-geometry share may be printed at all, so
    # deleting it while keeping the table must be a failure and not a cosmetic edit.
    # Every control paragraph is the reason its table may be printed at all, so deleting one while
    # keeping its table must be a failure and not a cosmetic edit. Listed together because they
    # are the same rule applied four times, and because a control with no mutant proving it fires
    # is a comment, not a gate.
    # The list is enumerated by name and is NOT derived, so a control added to `problems` without a
    # line here has no mutant and is a comment. Every marker constant in this module belongs in it.
    for marker in (*CONTROL_MARKERS, *CLASS_MARKERS, *NAMED_MARKERS, ALIAS_MARKER,
                   PCO_MARKER, *TIMING_MARKERS, *DONATION_MARKERS, CAVE_DEPTH_MARKER,
                   *CAVE_TRIPLE_MARKERS, *CAVE_CLASS_MARKERS, *MIDGAME_MARKERS,
                   DONATION_WINDOW_MARKER, CAVE_WINDOW_MARKER,
                   *ANCHOR_MARKERS, *CAVE_ANCHOR_MARKERS,
                   DUAL_ENGINE_MARKER, DUAL_COVERAGE_MARKER,
                   DUAL_SPLIT_MARKER, CAVE_SPLIT_MARKER,
                   PER_MATCH_SCOPE_MARKER, PER_MATCH_RATIO_MARKER,
                   PER_MATCH_NULL_MARKER, PER_MATCH_NULL_ZERO_MARKER,
                   CLASS_BOTH_MARKER):
        if marker in body:
            cases.append((f"a control sentence is deleted ({marker})", data,
                          head + body.replace(marker, "", 1) + tail, True))

    # THE `?? 0` MUTANT, named rather than left to the exact-re-render check to catch by accident.
    # Turning every unanswerable round into a zero is the edit that makes a corpus of plausible
    # zeros agree with itself, and it must be a build failure rather than a quieter table.
    if any(r["cspin_order"] is None for r in data["ordering"].get("per_round", [])):
        zeroed = json.loads(json.dumps(data))
        for r in zeroed["ordering"]["per_round"]:
            if r["cspin_order"] is None:
                r["cspin_order"] = 0
            if r["dt_order"] is None:
                r["dt_order"] = 0
        for m in zeroed["ordering"]["per_match"]:
            m["rounds_scored"] += m["rounds_unscored"]
            m["rounds_unscored"] = 0
        cases.append(("an unanswerable round is published as 0 (the `?? 0` shape)",
                      zeroed, doc, True))

    eligible = json.loads(json.dumps(data))
    eligible["report_eligible"] = True
    cases.append(("the artifact declares itself report-eligible", eligible, doc, True))

    ok = True
    for name, d, dc, must_fail in cases:
        failed = bool(problems(d, dc))
        good = failed == must_fail
        ok &= good
        print(f"  {'ok ' if good else 'BAD'} {name}: "
              f"{'rejected' if failed else 'accepted'}"
              f"{'' if good else '  <- expected ' + ('rejection' if must_fail else 'acceptance')}")
    print(f"{'ok ' if ok else 'FAIL'} selftest {sum(1 for c in cases if c[3])} corruptions, "
          f"{'all caught' if ok else 'SOME MISSED'}")
    return 0 if ok else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv:
        print("usage: check_opener_section <report dir> [--selftest]", file=sys.stderr)
        return 2
    report_dir = argv[0]
    if "--selftest" in argv:
        return _selftest(report_dir)

    data = opener_section.load(report_dir)
    with open(os.path.join(report_dir, "report.html"), encoding="utf-8") as fh:
        doc = fh.read()

    bad = problems(data, doc)
    for b in bad:
        print(f"FAIL {report_dir}: {b}", file=sys.stderr)
    if bad:
        return 1
    if data is None:
        print(f"ok  {report_dir} has no opener data and no opener section")
        return 0
    print(f"ok  opener section matches {opener_section.FACTS_REL} "
          f"({len(data['ordering']['players'])} players) and stays outside the claims chain")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
