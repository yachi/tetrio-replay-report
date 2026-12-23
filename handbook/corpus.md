# Corpus findings and the gated figures

Every marked fragment the check_* gates byte-compare lives here (stat:, rate:, don:, dual:, app:, equiv:, round:), and the leave-one-out anchors check_loo reads. Paste with bin/paste-fragments, never type. Moved out of CLAUDE.md on 2026-12-22 under the same headings.

> **Frozen record (since 2026-12-23).** Every figure in this file typed by hand — tables, series,
> ranks, 「N of twenty-three」 — is the record of the FIRST TWENTY-THREE SESSIONS (to 2026-11-17) and is
> not updated as nights land; cite it as that, never as the corpus. Only the marked fragments
> (`<!--ns:name-->` … rendered by the check_* gates and pasted by `bin/paste-fragments`) are current
> over every session on disk. See the freeze paragraph in `handbook/sessions.md`.

## Data semantics that cost real debugging

- `lifetime` is **milliseconds**, not frames (verify via `pieces / pps`; 60 fps is ~15× off).
- `ige` `interaction_confirm` events are **queued incoming attack**, before cancellation —
  consistently ~10–20% above `garbagereceived`, which is what materialised. The reports say
  射埋 vs 食 and must never conflate them.
- The raw `tspins` counter includes spins that cleared nothing, so it exceeds the sum of the
  T-spin clear types. Always say which measure is meant.
- Kills equal round wins by construction in first-to-death 1v1 — never presented as a second
  independent signal.
- Player order in `users` / `leaderboard` is **not stable across files**; key by username.
- A match's `index` is its **position in the session**, not the export number in the
  filename — the filename stays in `file`. The two agreed by accident until 2026-08-01,
  whose exports are numbered 2-8: claims have always said `m{position}` while the report
  card printed `第 {index} 場`, so a badge proving something about m1 would have sat on a
  card labelled 第 2 場. Both extractors renumber after sorting; every earlier session's
  `facts.json` is byte-identical under the change, which is what makes it safe.
- **A round carries THREE stat objects and both extractors mix two of them.** `player.stats` is a
  live in-game tick; `player.replay.results.stats` is the final snapshot; `player.replay.results.`
  `aggregatestats` = `{apm, pps, vsscore}` is the final *rate* triple and nothing in the repo reads
  it. `apm_x1000`/`pps_x1000`/`vs_x1000` come from the live tick while `garbage_attack` /
  `garbage_cleared` / `finaltime_ms` come from the final snapshot, so a rate and its own counters
  can be one tick apart — the whole of the VS-identity residual. **Every count in the rest of this
  bullet and the next is re-derived by `analysis/stat_sources.py` over all
  <!--stat:corpus-->4722 player-rounds<!--/stat:corpus--> and gated by `pipeline/check_stat_sources.py`, so
  none of them is typed.** (They were, until 2026-08-23: six-session numbers in a
  seven-session document, each honestly captioned 「not re-run at 900」 — which is why none of
  them ever went red. A caveat is not a measurement.) The live tick is
  stale in <!--stat:tick-stale-->1083 of 4722<!--/stat:tick-stale--> player-rounds and
  **<!--stat:tick-stale-survivor-->1072<!--/stat:tick-stale-survivor--> of those are the round's SURVIVOR**: the survivor keeps playing frames after
  the opponent tops out and `player.stats` freezes before those frames fold in, so a per-player skew
  in the residual is a fact about whose round ran longer, never about how someone plays.
  `aggregatestats` reproduces every rate to ≤<!--stat:resid-worst-->4.2e-16<!--/stat:resid-worst--> over
  <!--stat:corpus-agg-->4722 player-rounds<!--/stat:corpus-agg--> as
  `100·(attack+cleared)/T`, `60·attack/T`, `pieces/T` — where **T is the integer FRAME count, and
  `finaltime_ms` does not yield it.** `⌊finaltime_ms·60/1000⌋/60` gives the wrong frame count on
  **<!--stat:floor-wrong-->1629 of the 4722<!--/stat:floor-wrong-->** and leaves up to <!--stat:floor-worst-->1.8e-3<!--/stat:floor-worst-->, because `finaltime_ms` is `results.stats.finaltime`
  rounded to the millisecond (`extract.py`'s `x1`) while the clock ticks every 1/60 s — the rounding
  destroys the frame the flooring is trying to recover. Recover it from `pps` instead:
  `round(60·pieces/pps)` is an integer to <!--stat:frames-integer-->1.9e-12<!--/stat:frames-integer--> on all
  <!--stat:corpus-frames-->4722<!--/stat:corpus-frames-->, and under **T = round(60·pieces/pps)/60**
  the residual is <!--stat:resid-pair-->2.9e-16 for APM and 4.2e-16 for VS<!--/stat:resid-pair-->, which is where the ≤ above came from. PPS is
  exact by construction on that route, so the **checkable** statement is the T-free identity
  `vs·60·attack == apm·100·(attack+cleared)`: worst relative residual
  **<!--stat:identity-->6.2e-16<!--/stat:identity-->** over the <!--stat:identity-rounds-->4684<!--/stat:identity-rounds--> rounds
  with a nonzero APM and VS. A probe that uses `finaltime_ms/1000` reports a discrepancy the data
  does not have — up to <!--stat:secs-worst-->1.7e-3<!--/stat:secs-worst-->, and above 1e-4 on
  <!--stat:secs-over-->1403 of the 4722<!--/stat:secs-over-->. (That last count is over all THREE rates: VS and
  APM alone give two fewer. `aggregatestats` is a triple, so a route claiming to reconstruct
  it has to reconstruct the triple.)
- **`kills` runs the OTHER way, so do not "finish the job" by moving the rest of `player.stats`.**
  The 2026-08-16 re-source moved `apm`/`pps`/`vs` off the live tick because the tick predates the end
  of the round. `kills` has the opposite problem: `results.stats.kills` disagrees with
  `player.stats.kills` in **<!--stat:kills-->1294 of 4722<!--/stat:kills-->** player-rounds, and every one is the live tick reading 1
  against the results snapshot reading 0 for a player who SURVIVED — because the results snapshot is
  taken when that player's own game ends, while the kill is credited later, when the opponent tops
  out. For `kills` the live tick is the correct source and the final snapshot is the stale one.
  `aggregatestats` carries only `apm`/`pps`/`vsscore`, so the re-source is complete as scoped rather
  than truncated; and the match-level rollup stays on the live tick because
  **<!--stat:leaderboard-agg-->0 of 566<!--/stat:leaderboard-agg--> leaderboard entries carry
  `aggregatestats` at all** — so round figures will not reconcile against the leaderboard's, and
  there is no better source for it. `garbagesent`/`garbagereceived` differ from their
  `results.stats` counterparts in
  <!--stat:garbage-differ-->35 and 29 of 4722<!--/stat:garbage-differ--> and are a different measure anyway (both sides are already extracted, as
  `garbage_sent_raw` / `garbage_received_raw`). Moving any of these for consistency would introduce
  the bug the rate change removed.
- **The finesse counters are on two different units, so any finesse rate must name its denominator.**
  `perfectpieces` counts **pieces**; `faults` counts **fault events**, and one piece can register
  several — pooled, <!--stat:finesse-pool-->73 377 faults over 44 188 non-perfect pieces<!--/stat:finesse-pool--> =
  **<!--stat:finesse-per-piece-->1.661<!--/stat:finesse-per-piece--> per faulty piece**. Four
  defensible rates, four different numbers, and only one is what TETR.IO displays:
  `faults/pieces` = **<!--stat:finesse-fault-rate-->16.15%<!--/stat:finesse-fault-rate-->** is fault events per piece; the share of pieces that were faulty is
  `1 − perfect/pieces` = **<!--stat:finesse-share-->9.72%<!--/stat:finesse-share-->**; TETR.IO's own figure is
  `perfect/pieces` = **<!--stat:finesse-tetrio-->90.28%<!--/stat:finesse-tetrio-->**; and
  `faults/(faults+perfect)` = **<!--stat:finesse-meaningless-->15.17%<!--/stat:finesse-meaningless-->** is on no meaningful denominator and must not be used. A
  bare「失誤率」 reads as the share and is usually the event rate. osk publishes no definition for any
  of the three fields, so the per-excess-input granularity is inferred, not specified. The four
  rates are definitions and keep their meaning at any n; the four *numbers* are re-derived over
  the whole corpus by `analysis/stat_sources.py`.

  **All six reports then in the corpus shipped the bare label, and
  `pipeline/check_finesse_denominator.py` is now the
  gate.** The tape chart plotted `faults/pieces` as 「finesse 失誤率」 formatted `(v*100).toFixed(1)+"%"`
  — the event rate under a label that reads as the share. The row is 「每粒 finesse 失誤」 rendered `toFixed(3)`
  now, matching 每粒攻擊 beside it, because **a percentage rendering asserts a share** and a label
  alone does not undo one: an event rate reads as a share however the row is titled. `hold 使用率` keeps its
  percentage — a hold IS at most one per piece, which is what the gate's `SHARE` kind records. The
  data refutes the share reading outright: in **<!--stat:finesse-exceed-->4041 of 4577<!--/stat:finesse-exceed-->** player-rounds the faults outnumber the
  non-perfect pieces, and **<!--stat:finesse-worst-->11-01 m11r1 puts 37 faults on 3 non-perfect pieces<!--/stat:finesse-worst-->**.

  Two things this cost that are worth keeping. **The defect lived where no gate looked** — the chart's
  renderer is in each session's committed shell, outside every marker region, so `build_report --check`
  never saw it and fixing `skeleton.py` alone would have shipped to no existing report; all six
  `report.html` had to be patched directly. So this gate reads the WHOLE document, generated regions
  included, unlike `check_prose_figures`. And **every accessor the chart plots must be classified**
  COUNT/SHARE/EVENT_RATE — an unclassified key fails, so a new row forces the decision instead of
  leaving it to whoever writes the label.

## What the data actually says (measured, not asserted)

Paired AUC over 129 rounds — how often the round's winner held the higher value. **This block is
07-22 and 07-24 pooled**, and its buckets are therefore two-session buckets; the numbers were
always labelled with their n, but the bucket NAMES read as corpus verdicts and two of them are
false at 450 rounds. See the pooled correction below the per-session paragraphs.

- **Strong**: VS 100% · APM 93.8 · 攻 93.8 · APP 91.5 · 送 88.0 · 射埋 12.0 (88 inverted) ·
  食 14.3 · 分 85.3
- **Filed here as "no signal" on two sessions**: COMBO 45.0 · PC 50.8 (89% zeros) · TST 55.8 ·
  TSD 60.9 · KPP 39.9 — COMBO and TST do not survive to 450 rounds as no-signal; PC does
- Near-constant (CV 0.05): KPP, FIN% — their flatness is the finding, not a column of numbers

2026-07-28 (64 rounds) reproduces all of it independently: VS 100% · APP 96.9 · APM 95.3 ·
攻 93.8 · DS 75.0 · 食 12.5 · 射埋 14.1 — and **KPP 42.2**, below chance for a third time.

2026-08-01 (53 rounds) is the fourth independent reproduction: VS 100% · 攻 90.6 · APM 90.6 ·
APP 83.0 · 食 15.1 · 射埋 19.8 — **DS 84.0, the highest of any session** (66.5 · 60.0 · 75.0 · 84.0
across the four) — and **KPP 53.8**, i.e. chance, for a fourth time.

2026-08-09 (50 rounds) is the fifth: VS 100% · 攻 94.0 · APM 94.0 · APP 88.0 · 分 86.0 ·
食 20.0 · 射埋 23.0 · DS 66.0 — and **KPP 58.0**, i.e. chance from the other side, for a fifth
time. DS is the per-*piece* variant throughout (raw `garbage_cleared` gives 68.4 · 62.0 · 81.2 ·
83.0 · 64.0 and is a different series); the 129-round headline block above is 07-22 and 07-24
pooled, not one session.

2026-08-14 (84 rounds) is the sixth, and the largest: VS 100% · 攻 91.1 · APM 90.5 · 送 82.7 ·
**APP 81.0, still the lowest of eleven** · 分 79.8 · DS 70.2 · 食 17.9 · 射埋 18.5 — and **KPP 40.5**, below
chance for a sixth time.

2026-08-19 (70 rounds) is the seventh: VS 100.0 · 攻 93.6 · APM 92.9 · **分 91.4, the highest of
seven by 5.4 points** · APP 87.1 · 送 87.1 · DS 73.6 (raw 75.7) · 食 15.0 · 射埋 12.9 — and
**KPP 41.4**, the seventh measurement and the fifth of the seven below chance. Three columns take
their corpus high here (分 91.4 · COMBO 67.9 · FIN% 67.1) and **PC 48.6 is the first below 50 in
seven**, which is the least surprising thing on the list: see 全消 below for why PC has no
denominator worth a rate.

2026-08-25 (73 rounds) is the eighth: VS 100.0 · 攻 90.4 · APM 90.4 · APP 84.9 · 送 82.9 ·
分 79.5 · DS 66.4 (raw 67.8) · 食 18.5 · 射埋 19.2 — and **KPP 45.2**, the eighth measurement and
the sixth of the eight below chance. Nothing takes a corpus high or low here; it is the flattest
session on the board, which is the point of recording it.

2026-09-03 (46 rounds) is the ninth, and the smallest: VS 100.0 · APM 95.7 · 攻 94.6 · 分 91.3 ·
送 90.2 · APP 89.1 · DS 59.8 (raw 62.0) · 食 9.8 · 射埋 9.8 — and **KPP 52.2**, the ninth
measurement and the third of the nine ABOVE chance, after 08-01 and 08-09. Six columns take a
corpus extreme here, which is what 46 rounds buys: highs in APM, 攻, TSD (79.3), TST (65.2),
FIN% (71.7) and PC (54.3), lows in 食 (9.8) and DS (59.8). Read every one of them as a
small-n reading first — this session has the fewest rounds of the twelve, so it is the most likely
to hold an extreme for no reason, and PC's 54.3 sits on six decided pairs. **PC's high did not
survive one session**: 09-10 reads 57.7.

2026-09-10 (65 rounds) is the tenth: VS 100.0 · APM 95.4 · 攻 94.6 · 分 89.2 · APP 87.7 ·
送 84.6 · DS 65.4 (raw 70.0) · 食 16.9 · 射埋 15.4 — and **KPP 43.1**, the tenth measurement and
the seventh of the ten below chance. Two columns take a corpus extreme and both are the kind to
read carefully. **PC 57.7 is the corpus high** on 14 decided pairs of 65 rounds (51 ties), and it
moves the pooled raw p more than its size suggests — see the table below. **COMBO 48.5 is the
first sub-50 reading since 07-22's 41.1** and the second-lowest of the twelve. Nothing else is
notable, which is the point of recording it: the session that finished level on every scoreboard
measure is unremarkable on this board.

2026-09-11 (51 rounds) is the eleventh: VS 100.0 · APM 94.1 · 攻 94.1 · APP 88.2 · 分 84.3 ·
送 83.3 · DS 71.6 (raw 70.6) · 食 16.7 · 射埋 16.7 — and **KPP 37.3, the corpus LOW**, under
07-22's 38.6, the eleventh measurement and the eighth of the eleven below chance. The other
extreme is **PC 59.8, a third consecutive corpus high** (54.3 · 57.7 · 59.8), and it is the one
to be most careful with: PC's decided count is tiny everywhere, so three rises in a row is three
small denominators pointing the same way and not a trend — the pooled row below still corrects
to no signal. Nothing else takes a corpus extreme. Note what the most one-sided session on the
scoreboard did NOT do to this board: 攻 94.1 and APP 88.2 are both mid-range, so a lopsided night
is not a night where the columns separate harder.

2026-09-17 (49 rounds) is the twelfth: VS 100.0 · APM 95.9 · 攻 95.9 · 送 88.8 · APP 87.8 ·
分 85.7 · **DS 79.6 (raw 78.6)** · 食 11.2 · 射埋 11.2 — and **KPP 49.0**, the twelfth measurement
and the ninth of the twelve below chance, though only just. Two columns come second in the corpus
and both matter downstream. **DS 79.6 is the second-highest of the twelve** behind 08-01's 84.0,
which is the column this session's coaching note rests on. **COMBO 67.3 is the second-highest**
behind 08-19's 67.9 — and it arrives after two sub-52 readings, so it reverses the drift the pooled
row below had been recording for two sessions running. The one run this session ENDS is PC's:
**49.0 is the first sub-50 reading since 08-19's 48.6**, immediately after three consecutive corpus
highs (54.3 · 57.7 · 59.8), which is exactly what a column with 7 decided pairs of 49 rounds does
and is the reason those three highs were never written up as a trend. Nothing takes a corpus high
or low.

2026-09-18 (127 rounds) is the thirteenth in date order and the fourteenth to arrive: VS
100.0 · **攻 96.1, the corpus HIGH** · APM 95.3 · APP 92.1 · 送 85.8 · 分 83.5 · DS 70.9
(raw 72.4) · 食 15.0 · 射埋 14.6 — and **KPP 47.2**, the thirteenth measurement and the tenth
of the fourteen below chance. Three columns take a corpus extreme and one of them is the
flattest reading on the board. 攻 96.1 passes 09-17's 95.9 by two-tenths, which at 125 decided
pairs is not a distance worth a sentence of its own. **TST 50.0 is the corpus LOW and it is
exactly chance, on 68 decided pairs that split 34-34.** That is a real measurement landing on
the line rather than an empty cell — the distinction matters because this column's other
readings sit on 30-90 decided pairs too, so 50.00 here is as well-evidenced as 65.2 was at
09-03 and means the opposite. It is also the reason the pooled TST row barely moves below.
**APP 92.1 is second of the fourteen** behind 07-28's 96.9, and **FIN% 52.0 is second-lowest**
behind 08-09's 50.0. **PC 54.3 over 25 decided pairs** was the second-largest decided count any
session had contributed to that column, behind only 09-19's 26 (10-03's 29 now tops both) — and the two of them arrive on
consecutive nights, which is what the pooled PC row below now has to be read against.

2026-09-19 (150 rounds) is the fourteenth in date order, and it is worth three of the others put together: VS
100.0 · APM 92.0 · 攻 92.7 · APP 90.7 · 分 86.0 · 送 82.3 · DS 72.3 (raw 74.0) · 食 16.0 ·
射埋 17.7 — and **KPP 36.7, the corpus LOW**, under 09-11's 37.3, the fourteenth measurement and
the eleventh of the fourteen below chance. **Nothing else takes a corpus extreme, and at 150 rounds
that is the most informative thing on the row**: every earlier session's extremes sit on 46-84
rounds, so a night three times the size landing mid-column everywhere is evidence that those
extremes were sample size. Two columns are worth naming for what they do downstream rather than
for their rank. APM 92.0 and 攻 92.7 are both **fourth-lowest of the fourteen** — a first draft of
this sentence called them the lowest and second-lowest, which is wrong by three places on each:
08-25 (90.4/90.4), 08-14 (90.5/91.1) and 08-01 (90.6/90.6) are all below. So this session is not
near a boundary anywhere, which strengthens rather than weakens the paragraph above.
**PC 54.0 over 26 decided pairs** was the largest decided count any session had
contributed to that column until 10-03's 29 — the most any session had contributed before these last two was 16,
shared by 07-22, 08-14 and 09-11 — and it is what moved the pooled row below across its
correction threshold for the first time. 09-18's 25 has since arrived beside it, so that row is
no longer one session's; see the table.

2026-10-03 (146 rounds) is the fifteenth: VS 100.0 · APM 95.9 · 攻 95.2 · APP 92.5 · 送 88.4 ·
分 85.6 · DS 69.2 (raw 71.6) · 食 11.0 · 射埋 12.0 — and **KPP 37.0**, the fifteenth measurement
and the twelfth of the fifteen below chance. **Nothing takes a corpus extreme outright, and five
columns come second**: APM 95.9 (140 of 146, behind 09-17's 47 of 49 at the second decimal), APP
92.5 behind 07-28's 96.9, TSD 71.9 behind 09-03's 79.3, and from the low end KPP 37.0 behind
09-19's 36.7 and COMBO 44.9 behind 07-22's 41.1. That is 09-19's reading again — a session of
nearly 150 rounds landing near the edges and not on them. **PC 50.3 sits on 29 decided pairs
(15-14)**, the largest decided count any session has contributed to that column, and it is
exactly what pulls the pooled PC row below back toward the line.

2026-10-09 (102 rounds) is the sixteenth: VS 100.0 · APM 95.1 · 攻 94.6 · APP 91.2 · 送 88.7 ·
分 85.3 · DS 69.1 (raw 69.6) · 食 10.8 · 射埋 11.3 — and **KPP 48.0**, the sixteenth measurement
and the thirteenth of the sixteen below chance, though only just. **Nothing takes a corpus
extreme, and one column comes second**: TSD 72.5, behind 09-03's 79.3 and past 10-03's 71.9.
Everything else lands mid-column — DS is tenth of sixteen, COMBO 52.5 tenth. **PC 52.5 sits on 21
decided pairs (13-8)**, the fourth-largest decided count any session has contributed to that
column after 10-03's 29, 09-19's 26 and 09-18's 25, and it leans the same way as the pooled row;
see the table for what that does to the leave-one-out. KPP's near-chance reading on 102 rounds is
what moves that row's corrected p the other way this revision.

2026-10-12 (55 rounds) is the seventeenth: VS 100.0 · **APM 100.0** · **攻 99.1** · APP 92.7 ·
送 90.0 · 分 89.1 · DS 67.3 (raw 68.2) · **食 7.3** · 射埋 10.0 — and **KPP 52.7**, the seventeenth
measurement and the fourth of the seventeen ABOVE chance, after 08-01, 08-09 and 09-03. **Three
columns take a corpus extreme and all three are the attacking exchange**: APM 100.0 is the first
time any column but VS has decided every round of a session (55 of 55, no ties), 攻 99.1 is 54 of
55 with one tie, and 食 7.3 (4-51) is the corpus LOW. Several more come second or third — APP 92.7
behind 07-28's 96.9, QUAD 80.0 behind 07-22's 80.4, the raw T-spin count 74.5 behind 09-03's 81.5,
送 90.0 third, 射埋 10.0 third-lowest — and COMBO 46.4 is third-lowest of the seventeen, after
07-22's 41.1 and 10-03's 44.9. Read every one of those as 09-03's were read: this is the
seventh-smallest session (55 rounds), and a session this size is the one most likely to hold an
extreme for no reason. DS 67.3 is eleventh of seventeen. **PC 50.9 sits on 7 decided pairs (4-3)**,
which is what a column with 48 ties in 55 rounds contributes, and it barely moves the pooled row.

2026-10-20 (30 rounds) is the eighteenth, and the smallest by a margin: VS 100.0 · **APM 90.0** ·
**攻 90.0** · APP 90.0 · 送 85.0 · 分 83.3 · DS 76.7 (raw 81.7) · 食 13.3 · 射埋 15.0 — and **KPP 46.7**,
the eighteenth measurement and the fourteenth of the eighteen below chance. **APM and 攻 both take
the corpus LOW** (27 of 30 each, under 08-25's 90.4), one session after 10-12 took both columns'
HIGHS — which is what a 30-round night does to a column that sits in the low nineties: three
rounds are ten points. DS 76.7 is third of eighteen, behind 08-01's 84.0 and 09-17's 79.6. COMBO
58.3 (14 of 23 decided), TST 46.7 (5 of 12) and **PC 51.7 on 5 decided pairs (3-2)** are all
small-denominator readings and move the pooled rows by little. Read every figure on this row as
the n = 30 reading it is; nothing here is evidence of anything a 46-round session could not also
have produced by chance.

2026-10-22 (63 rounds) is the nineteenth: VS 100.0 · APM 92.1 · 攻 92.1 · 分 87.3 · APP 84.1 ·
送 81.0 · DS 72.2 (raw 69.8) · 食 19.8 (射埋 not re-measured this revision) — and **KPP 35.7, the corpus LOW**, under 09-19's 36.7,
the nineteenth measurement and the fifteenth of the nineteen below chance. **APP 84.1 and 送 81.0
are third-lowest of the nineteen** in their columns, on the night with the corpus's largest session
APP gap — which is not a contradiction: the gap is a rate pooled over pieces, the AUC a count of
rounds in which the winner held the higher APP, and a large pooled gap is compatible with many
yachi wins at a lower APP (10 of his 25, by this AUC). TSD
73.0 is second of nineteen behind 09-03's 79.3, and 食 19.8 third-highest. **PC 55.6 sits on 23
decided pairs (15-8)**, the fifth-largest decided count any session has contributed and third in
the column by value, and it is what moves the pooled PC row this revision; COMBO 58.7 (27 of 43)
leans with the effect too. Every rank on this row was computed over the nineteen per-session
values by the same probe that reproduces 10-20's published row; none of it is gated.

2026-10-29 (68 rounds) is the twentieth: VS 100.0 · **APM 89.7, the corpus LOW** (61-7, under
10-20's 90.0) · 攻 90.4 · 分 82.4 · APP 83.8 · 送 80.1 · DS 68.4 (raw 68.4) · 食 16.2 · 射埋 19.9 —
and **KPP 48.5**, the twentieth measurement and the sixteenth of the twenty below chance. 攻 and APP
are third-lowest of the twenty, 分 fourth-lowest and **送 80.1 second-lowest** behind 08-09's 77.0,
while 射埋 19.9 is second-highest behind 08-09's 23.0 — the attacking exchange reads as weakly as it
ever has on a night whose session APP gap is mid-table, which is the 10-22 note again: a pooled gap
and a count of rounds measure different things. FIN% 68.4 is third-highest. **PC 51.5 sits on 14
decided pairs (8-6)** and TST 52.9 (21-17) is fourth-lowest; COMBO 52.9 (26 of 48) is twelfth. 射埋
here is the sum of `garbage_events[].amt`, the definition that reproduces 10-20's 15.0 and 07-28's
14.1 (`garbage_received_raw` reproduces 食 instead). Every rank on this row was computed over the
twenty per-session values by a probe that reproduces the 10-20 and 10-22 rows exactly; none of it
is gated.

2026-11-01 (130 rounds) is the twenty-first, and the third-largest: VS 100.0 · **APM 88.5, the
corpus LOW** (115-15, under 10-29's 89.7) · **攻 89.6, the corpus LOW** (under 10-20's 90.0) · 分
80.8 · APP 81.5 · 送 82.7 · DS 72.3 (raw 75.0) · 食 16.2 · 射埋 17.3 — and **KPP 45.4**, the
twenty-first measurement and the seventeenth of the twenty-one below chance. APP 81.5 is
second-lowest of the twenty-one (behind 08-14's 81.0), 分 fourth-lowest, 送 sixth-lowest, TSD 58.8
third-lowest and the raw T-spin count 61.5 second-lowest — the attacking exchange reads as weakly
as it ever has on a 130-round night whose rounds finished level, which is the 10-22 / 10-29 note a
third time: a pooled gap and a count of rounds measure different things, and a level night is one
where the round winner is closest to a coin flip on every column. DS is seventh, COMBO 58.1 (61-40,
101 decided pairs) ninth, FIN% 61.9 twelfth, TST 53.1 (39-31) and QUAD 74.2 mid-column. **PC 48.8
sits on 33 decided pairs (15-18)**, second-lowest by value behind 08-19's 48.6, on the largest decided count
any session has contributed to the column (past 10-03's 29) — and it leans
AGAINST the effect, which is what moves the pooled PC row this revision. Every rank on this row was
computed over the twenty-one per-session values by a probe that reproduces the 10-29 row exactly;
none of it is gated.

2026-11-05 (67 rounds, the eight replayed matches only — the video-read ninth is in no column) is
the twenty-second: VS 100.0 · APM 95.5 (64-3) · 攻 95.5 · APP 89.6 · 送 88.1 · 分 83.6 · DS 67.9
(raw 71.6) · 食 9.0 · 射埋 11.9 — and **KPP 50.7** (34-33), the twenty-second measurement and the
fifth of the twenty-two ABOVE chance, after 08-01, 08-09, 09-03 and 10-12, though only just.
**QUAD 82.8 is the corpus HIGH**, past 07-22's 80.4, and it is the only column to take an extreme.
食 9.0 is second-lowest of the twenty-two behind 10-12's 7.3, 射埋 11.9 sixth-lowest, APM fifth-highest,
攻 fourth-highest, FIN% 67.2 fourth-highest; APP is tenth, 分 eighth-lowest, TSD 67.9 tenth and the raw
T-spin count 64.9 seventh-lowest. **TST 50.0 (14-14) ties 09-18 for second-lowest**, behind 10-20's
46.7, and is exactly chance again. COMBO 53.7 (28-23) is twelfth. **PC 49.3 sits on 15 decided pairs
(7-8)**, fourth-lowest by value, and leans AGAINST the effect a second session running. Every rank on
this row was computed over the twenty-two per-session values by a probe that reproduces the 11-01
row exactly; none of it is gated.

2026-11-17 (24 rounds) is the twenty-third, and the smallest by a margin again: VS 100.0 · APM 91.7
(22-2) · 攻 91.7 · APP 91.7 · 送 87.5 · 分 83.3 · DS 66.7 (raw 70.8) · 食 12.5 · 射埋 12.5 — and **KPP
66.7 (16-8), the corpus HIGH**, past 08-09's 58.0, the first reading above 60 in twenty-three, the
twenty-third measurement and the sixth of the twenty-three ABOVE chance, after 08-01, 08-09, 09-03,
10-12 and 11-05. It is the only column to take an extreme, and it is the 10-20 note at a smaller
size: on 24 rounds two rounds are eight points, so a corpus high here is the column's widest swing
landing on the night with the least evidence, not a reversal of anything. APP is sixth-highest, FIN%
66.7 sixth-highest, 送 eighth-highest; APM and 攻 are seventh-lowest, DS seventh-lowest, 分 ties 10-20
for sixth-lowest, 食 ties 07-28 for eighth-lowest and 射埋 is eighth-lowest. **QUAD 66.7 is
third-lowest**, one session after 11-05 took the column's high. COMBO 47.9 (10-11 on 21 decided
pairs) is fourth-lowest, after 07-22's 41.1, 10-03's 44.9 and 10-12's 46.4; TST 56.2 (9-6), TSD 66.7
and the raw T-spin count 68.8 are mid-column. **PC 56.2 sits on 5 decided pairs (4-1)**, third-highest
by value and leaning WITH the effect after two sessions against it. Every rank on this row was
computed over the twenty-three per-session values by a probe that reproduces the 11-05 and 11-01
rows exactly; none of it is gated.

**Two of the 129-round block's "no signal" entries are false at 1696 rounds, and the fault is
provenance, not arithmetic.** COMBO 45.0 and TST 55.8 were measured on the FIRST TWO SESSIONS
ONLY; the label was then carried forward as if it ranged over the corpus. Pooled over all 1696
rounds, Bonferroni-corrected across the 17 columns. **The test is the two-sided exact binomial
sign test over decided pairs** — named here because the previous revision of this table published
p's that nothing in the repo could re-derive, and a figure whose test is unstated is a figure that
cannot be checked:

| | pooled AUC | decided | raw p | ×17 | verdict |
|---|---|---|---|---|---|
| COMBO | 54.69 | 698/1237 | 6.9e-06 | 1.2e-04 | **survives correction, any single drop** (worst: without 09-18, 0.0033) **and every one of the 253 pairs**, a third revision running (worst: 08-19 + 09-18, 0.039) |
| TST | 54.92 | 514/861 | 1.4e-08 | 2.4e-07 | **survives correction** |
| KPP | 44.37 | 751/1693 | 3.8e-06 | **6.5e-05** | below chance and distinguishable from it — survives any single drop AND every one of the 253 pairs (worst: 09-19 + 10-03, 0.047); see the leave-one-out |
| PC | 52.03 | 205/341 | 2.3e-04 | **3.8e-03** | crosses for an eleventh revision and **survives any single drop (worst: without 09-19, 0.027), but fails 11 of the 253 pairs** (worst: 09-18 + 09-19, 0.138) — 11-17's 4-1 leans with the effect after two sessions against it |

**KPP HAS NOW CROSSED, UNCROSSED AND RE-CROSSED, and the three events together say more than any
one of them.** The corrected p ran 0.048 at eleven sessions, 0.059 at twelve, **0.0010** at
thirteen, **0.0012** at fourteen, **2.3e-05** at fifteen, **3.5e-05** at sixteen, **8.7e-05** at
seventeen, **8.6e-05** at eighteen, **1.3e-05** at nineteen, **1.8e-05** at twenty, **1.1e-05** at twenty-one, **2.1e-05** at twenty-two and **6.5e-05** at twenty-three. Each revision of this section stated the margin beside the
verdict, and that is the only reason the record reads as a continuous measurement rather than as
three contradictions:

* **State the margin or do not state the result.** 0.048 and 0.059 are the same measurement
  either side of an arbitrary line; 0.0010 is not, and the difference is visible only because the
  earlier numbers were published. Had any revision written 「KPP survives correction」 with no
  figure beside it, the next session would have made the document wrong rather than out of date.
* **A threshold is not a discovery, in either direction.** Nothing about the data changed at 0.05
  on the way up, on the way down, or on the way back. The AUC has moved 44.23 → 44.55 → 43.21 →
  43.72 → 42.87 → 43.29 → 43.68, i.e. within a 1.7-point range across six sessions.
* **What moved it is SIZE, not a new effect, and a fourteenth session has now tested that.**
  09-19 is 150 rounds at KPP 36.7 — the corpus low — so it both pulls the pooled AUC down and
  roughly doubles the evidence behind it. **Drop 09-19 and the row reads 44.95 / 0.056, i.e. back
  over the line**; drop 09-18 instead and it reads 43.21 / 0.0010, essentially unmoved. So the
  re-crossing is still that ONE session's, and 09-18 — 127 rounds at a mild KPP 47.2 — did not
  confirm it and did not undo it. Saying which session carries a verdict is the same discipline
  as stating the margin. **At fifteen that no longer holds**: 10-03 is 146 rounds
  at KPP 37.0, the second-lowest reading, so drop 09-19 and the row reads 43.79 / 0.0015, and drop
  09-18 and 09-19 together and it reads 43.30 / 0.0013 — but **drop 09-19 and 10-03 together and it
  reads 44.95 / 0.056, back over the line**, the worst of every pair. So the crossing survives any
  single drop and rests on the two largest sessions jointly. That is a second large session
  pointing the same way as 09-19, not a new effect — the size of the effect has barely moved.
  **Sixteen leaves that shape intact and slightly weaker**: 10-09 is 102 rounds at KPP 48.0, close
  to chance, so it adds denominator without adding effect — drop 09-19 and the row reads
  44.18 / 0.0020, and drop 09-19 and 10-03 together and it reads 45.28 / 0.062, still the worst
  pair and still over the line. **Seventeen is the same again, from the other side of chance**:
  10-12 reads KPP 52.7 on 55 rounds, so it adds evidence AGAINST the effect — drop 09-19 and the
  row reads 44.59 / 0.0042, and drop 09-19 and 10-03 together it reads 45.68 / 0.11, still the
  only one of the 136 pairs over the line. **Eighteen does not move it**: 10-20 is 30 rounds at
  KPP 46.7 — drop 09-19 and the row reads 44.64 / 0.0039, and drop 09-19 and 10-03 together it
  reads 45.71 / 0.10, still the only one of the 153 pairs over the line. **Nineteen ends that
  dependence**: 10-22 is 63 rounds at KPP 35.7, the corpus low, so it adds effect as well as
  denominator — no single drop and none of the 171 pairs takes the row over the line (worst single
  drops 09-19, 7.1e-04, and 10-03, 5.7e-04). That is a third large-effect session, not a new
  effect; the AUC has moved 43.68 → 43.39. **Twenty leaves it there**: 10-29 is 68 rounds at
  KPP 48.5, near chance, so it adds denominator without effect — still no single drop and none of
  the 190 pairs takes the row over (worst pair 09-19 + 10-03, 0.025; worst single drop 09-19,
  8.9e-04), and the AUC moves 43.39 → 43.63. **Twenty-one strengthens it a little**: 11-01 is 130
  rounds at KPP 45.4, below chance, so it adds a little effect with its denominator — no single
  drop and none of the 210 pairs takes the row over (worst pair 09-19 + 10-03, 0.014; worst single
  drops 09-19, 5.1e-04, and 10-03, 4.1e-04), and the AUC moves 43.63 → 43.77. **Twenty-two weakens
  it a little**: 11-05 is 67 rounds at KPP 50.7, just above chance, so it adds denominator against
  the effect — still no single drop and none of the 231 pairs takes the row over (worst pair
  09-19 + 10-03, 0.020; worst single drops 09-19, 8.5e-04, and 10-03, 7.0e-04), and the AUC moves
  43.77 → 44.05. **Twenty-three weakens it again, by more than its size**: 11-17 is 24 rounds at KPP
  66.7, the corpus HIGH, so it adds evidence against the effect on the smallest denominator any
  session has brought — no single drop and none of the 253 pairs takes the row over, but the worst
  pair, 09-19 + 10-03, now reads 0.047, three thousandths under the line (worst single drops 09-19,
  0.0023, and 10-03, 0.0019), and the AUC moves 44.05 → 44.37. That is the 0.048 / 0.059 margin
  again on the pair test, and it is to be read as one.
* **The standing conclusion never depended on any of it.** The pooled AUC in the table above means
  the round winner had the *lower* KPP in a little over half of decided rounds — real, small, consistent with every per-session
  reading since 07-22, and **still not 「inverted」**, which would be over 6 points of AUC away. The
  coaching conclusion below (「KPP is flat — reported as a negative result」) has now survived this
  row crossing, uncrossing and crossing again, which is a better test of it than any single state.

TST's corrected p goes 2.0e-05 → 7.4e-07 → 6.0e-06 → 5.5e-06 → 5.3e-07 → 1.5e-07 → 3.2e-07 → 2.2e-07 → 2.2e-07 → 1.9e-07 → 3.3e-07 → **2.4e-07** across the last twelve revisions,
and COMBO's 0.0028 → 4.3e-05 → 0.0018 → 0.0017 → 0.0041 → 0.0026 → 8.7e-04 → 7.6e-04 → 1.1e-04 → 8.5e-05 → **1.2e-04** — COMBO worse at fifteen because 10-03 read 44.9,
second-lowest in its column, and added evidence against the effect at the same time as it added
denominator, which is what 09-18's TST 50.0 did two revisions earlier. **At fifteen COMBO fell
back over the line without 09-18 (0.056); at sixteen the same drop reads 0.049**, so its crossing
is robust to dropping one session again on the letter and by a thousandth in fact — 10-09's 52.5
on 73 decided pairs is what moved it, and it is not a reason to call the row settled.
**At seventeen that thousandth is gone, and the row is weaker than it has been since it crossed**:
10-12's COMBO 46.4 (19-23 on 42 decided pairs) is evidence against the effect again, and now TWO
single drops take the row back over — without 09-18 it reads 53.45 / 0.095 and without 08-19
53.58 / 0.057 — and 30 of the 136 two-session drops do (worst: 08-19 + 09-18, 0.83). The crossing
survives on the full corpus and on nothing narrower; that is the 0.048 / 0.059 state KPP was in
at eleven and twelve, and it is to be read as a margin, not as a verdict about combos.
**At eighteen one of those two single drops goes back under**: 10-20's COMBO 58.3 (14 of 23) leans
with the effect, so without 08-19 the row reads 53.69 / 0.037 and without 09-18 53.57 / 0.063 — one
single drop over the line rather than two, and 25 of the 153 two-session drops (worst: 08-19 +
09-18, 0.58). Thirty rounds moved it; read that as the size of the margin, not as a recovery.
**At nineteen neither single drop takes it over**: 10-22's COMBO 58.7 (27 of 43) leans with the
effect again, so without 09-18 the row reads 0.024 and without 08-19 0.014, and 9 of the 171
two-session drops take it over (worst: 08-19 + 09-18, 0.25). Two sessions leaning with it in a row
is the same kind of margin as two against; it is still the row whose margin to watch.
**At twenty it is a little stronger again**: 10-29's COMBO 52.9 (26 of 48) leans with the effect by
two pairs, so without 09-18 the row reads 0.020 and without 08-19 0.012, and 8 of the 190
two-session drops take it over (worst: 08-19 + 09-18, 0.21).
**At twenty-one no pair takes it over, for the first time since it crossed**: 11-01's COMBO 58.1
(61-40, on 101 decided pairs, the largest any session has contributed to the column) leans with
the effect, so without 09-18 the row reads 0.0033 and without 08-19 0.0019, and 0 of the 210
two-session drops take it over (worst: 08-19 + 09-18, 0.041; next 09-18 + 11-01, 0.020). A worst
pair at 0.041 is a margin of nine thousandths; read it as that, not as the row being settled.
**At twenty-two it is a little stronger again**: 11-05's COMBO 53.7 (28-23) leans with the effect by
five pairs, so without 09-18 the row reads 0.0026 and without 08-19 0.0015, and 0 of the 231
two-session drops take it over (worst: 08-19 + 09-18, 0.031; next 09-18 + 11-01, 0.015).
**At twenty-three it is a little weaker**: 11-17's COMBO 47.9 (10-11, on 21 decided pairs) leans
against the effect by one pair, so without 09-18 the row reads 0.0033 and without 08-19 0.0020, and
0 of the 253 two-session drops take it over (worst: 08-19 + 09-18, 0.039; next 09-18 + 11-01, 0.020).
TST remains a survivor by a wide margin either way; COMBO is the row whose margin to watch. The margins still travel with the claims —
which is the whole reason a row that got worse and a row that got better can sit side by side here
without either being news.

**PC STAYS ACROSS THE CORRECTION THRESHOLD, and at sixteen through twenty-three no single session can
take it back over — which is exactly the state it was in at fourteen and lost at fifteen.** The AUC
series is 50.97 → 51.66 → 52.26 → 52.04 → 52.38 → 52.62 → 52.33 → 52.34 → 52.28 → 52.27 and the raw p has
gone 0.32 → 0.062 → 0.0085 → 0.013 → 0.0013 → 0.00014 → 3.1e-04 → 1.6e-04 → 1.6e-04 → **1.5e-04**
(0.000164, 0.000158, then 10-20's 3-2 on top), at nineteen 52.42 / 4.8e-05 on 10-22's 15-8, and at
twenty 52.37 / 4.5e-05 on 10-29's 8-6, and at twenty-one **52.09 / 2.2e-04** on 11-01's 15-18 —
the first session since 10-03 to lean AGAINST the effect on a large decided count, and at
twenty-two **51.97 / 3.8e-04** on 11-05's 7-8, the second in a row, and at twenty-three **52.03 /
2.3e-04** on 11-17's 4-1; corrected, 3.8e-03 is under 0.05 by a factor of about 13 (7.8 at
twenty-two, 13 at twenty-one, 65 at twenty). Four things have to be read with it:

* **The denominator is still tiny.** 341 decided of 1696 rounds — 80% of the corpus ties at zero;
  10-09 added 21, split 13-8, 10-12 7, split 4-3, 10-20 5, split 3-2, 10-22 23, split 15-8,
  10-29 14, split 8-6, 11-01 33, split 15-18, 11-05 15, split 7-8, and 11-17 adds 5, split 4-1.
* **At twenty-three it survives any single drop and fails 11 of the 253 pairs**, under half the
  twenty-two-session twenty-five. The worst single drops are 09-19 (0.027), 09-18 and 09-10 (0.023
  each) and 09-11 (0.022); the eleven pairs over the line are 09-18 + 09-19 (0.138), 09-10 + 09-19
  (0.134), 09-11 + 09-19 (0.131), 09-10 + 09-18 (0.115), 09-11 + 09-18 (0.112), 09-10 + 09-11
  (0.109), 09-19 + 10-22 (0.069), 09-18 + 10-22 (0.058), 09-10 + 10-22 (0.057), 09-11 + 10-22
  (0.056) and 09-03 + 09-19 (0.052) — the first eleven of the twenty-two-session list, in the same
  order. Five decided pairs split 4-1 moved fourteen pairs back under the line, which is the size of
  this margin stated as plainly as it can be. The twenty-two-session record follows, kept as
  measured.
* **At twenty-two it survives any single drop and fails 25 of the 231 pairs**, twice the
  twenty-one-session twelve. The worst single drops are 09-19 (0.044), 09-18 and 09-10 (0.037 each)
  and 09-11 (0.036); the twenty-five pairs over the line are 09-18 + 09-19 (0.216), 09-10 + 09-19
  (0.209), 09-11 + 09-19 (0.204), 09-10 + 09-18 (0.179), 09-11 + 09-18 (0.175), 09-10 + 09-11
  (0.170), 09-19 + 10-22 (0.111), 09-18 + 10-22 (0.094), 09-10 + 10-22 (0.092), 09-11 + 10-22
  (0.089), 09-03 + 09-19 (0.083), 09-19 + 10-09 (0.079), 08-14 + 09-19 (0.071), 09-03 + 09-18
  (0.070), 09-03 + 09-10 (0.069), 09-18 + 10-09 (0.067), 09-03 + 09-11 (0.067), 09-10 + 10-09
  (0.066), 09-11 + 10-09 (0.064), 08-14 + 09-18 (0.060), 08-14 + 09-10 (0.059), 08-14 + 09-11
  (0.057), 07-24 + 09-19 (0.054), 07-28 + 09-19 (0.052) and 09-19 + 10-29 (0.050). The twelve
  are all still there, larger, and the thirteen new ones are pairs of the sessions with lopsided
  PC counts — fifteen decided pairs split 7-8 moved the margin, not one session. The
  twenty-one-session record follows, kept as measured.
* **At twenty-one it survives any single drop and fails 12 of the 210 pairs** — the twenty-session
  「every pair」 lasted one session. The worst single drops are 09-19 (0.028), 09-10 (0.024), 09-18
  and 09-11 (0.023 each); the twelve pairs over the line are 09-18 + 09-19 (0.149), 09-10 + 09-19
  (0.146), 09-11 + 09-19 (0.142), 09-10 + 09-18 (0.124), 09-11 + 09-18 (0.120), 09-10 + 09-11
  (0.118), 09-19 + 10-22 (0.073), 09-18 + 10-22 (0.062), 09-10 + 10-22 (0.061), 09-11 + 10-22
  (0.059), 09-03 + 09-19 (0.055) and 09-19 + 10-09 (0.052). That is the eighteen-session six back
  at about their eighteen-session sizes, plus six more, four of them with 10-22's 15-8 in them —
  one session leaning against the effect on 33 pairs moved the row further than any single
  session since it crossed. The twenty-session record follows, kept as measured.
* **At twenty it survives any single drop AND every one of the 190 pairs**, for the first time
  since it crossed — the three nineteen-session failures all go back under the line, each by a few
  thousandths: 09-10 + 09-19 and 09-18 + 09-19 (0.047 each) and 09-11 + 09-19 (0.046). The worst
  single drops are 09-19 (0.0070), 09-10 (0.0060) and 09-18 (0.0057). A margin of three
  thousandths is the 0.048 / 0.059 situation again, from the safe side; the nineteen-session record
  follows, kept as measured.
* **At nineteen it survives any single drop and fails three of the 171 pairs**, all three with
  09-19 in them and all three just over the line: 09-10 + 09-19 (0.054), 09-18 + 09-19 (0.053) and
  09-11 + 09-19 (0.052). The worst single drops are 09-19 (0.0078), 09-10 (0.0066) and 09-11
  (0.0063). The eighteen-session record follows, kept as measured.
* **At eighteen it survives any single drop and fails six of the 153 pairs.** The worst single
  drops are 09-19 (137/225, corrected 0.023), 09-10 (0.019) and 09-18 (0.018), and the
  six pairs over the line are 09-10 + 09-19 (125/211, 0.149), 09-18 + 09-19 (119/200, 0.148),
  09-11 + 09-19 (0.143), 09-10 + 09-18 (0.123), 09-10 + 09-11 and 09-11 + 09-18 (0.119 each) — the
  seventeen-session seven less 09-03 + 09-19, which 10-20's 3-2 pulls back under (0.049).
* **It survives any single drop and fails seven of the 136 pairs** (at seventeen; the sixteen-session
  record that follows is kept as measured). At seventeen the worst single drops are 09-19
  (134/220, corrected 0.026), 09-10 (0.022) and 09-18 (0.021), and the seven pairs over the line
  are 09-10 + 09-19 (122/206, 0.166) and 09-18 + 09-19 (116/195, 0.165), 09-11 + 09-19 (0.160),
  09-10 + 09-18 (0.137), 09-10 + 09-11 and 09-11 + 09-18 (0.132 each) and 09-03 + 09-19 (0.054) —
  the sixteen-session eight less 09-19 + 10-09, which 10-12's 4-3 pulls back under (0.048). At
  sixteen: **Drop 09-19 and the row is
  130/213, corrected 0.027 (the worst single drop); drop 09-18 and it is 131/214, corrected
  0.021.** Over all 120 two-session drops, EIGHT take it back over the line, the worst being
  09-10 + 09-19 (118/199, 0.179) and 09-18 + 09-19 (112/188, 0.178), then 09-11 + 09-19 (0.172),
  09-10 + 09-18 (0.148), 09-10 + 09-11 (0.143) — which holds neither large night — 09-11 + 09-18
  (0.143), 09-03 + 09-19 (0.058) and 09-19 + 10-09 (0.051). So the row is fragile to most
  pairings of its sessions with lopsided PC counts (09-10's 12-2 and 09-11's 13-3 among them),
  not to one pair; a revision of this bullet singled out 09-18 + 09-19 as the pair it 「rests on」,
  which an exhaustive re-derivation on 2026-10-09's pass showed to be one of eight and not the
  worst.
  At fourteen sessions neither single drop undid it (0.028 and 0.022); at fifteen 10-03's
  near-even 29 pairs took that away (without 09-19: 117/192, 0.051); at sixteen 10-09's 13-8
  gives it back, and at seventeen 10-12's 4-3 leaves it there. This is the 0.048 / 0.059 situation KPP was in at eleven and twelve sessions,
  and it is to be read the same way: a margin, not a verdict.
* **Two of those nights are CONSECUTIVE, and that is the caveat the arithmetic cannot supply** —
  scoped to the 09-18 / 09-19 pair, one example of the eight above.
  09-18 and 09-19 are two of the four largest sessions in the corpus (two of the three until
  11-01 landed) and they are one day apart. Two
  measurements from adjacent nights are not two independent replications of anything — whatever
  was true of how these two were playing that week is common to both — so 「it reproduced」 is
  exactly the word to avoid. The narrow statement 「the row no longer falls over when any single
  session is removed」 was true at fourteen, false at fifteen and true again at sixteen and
  seventeen — a sentence that flips with each session is a margin being read as a property.
* **This document named PC as the row whose crossing would mean least, and that judgement is
  unchanged.** It is not evidence that perfect clears decide rounds. The 全消 section's own
  conclusion — the section refuses to print a rate because the per-player denominators are 2-18
  rounds — is unchanged and is the one to cite.

Read the column as what it is: a denominator so small that a handful of sessions swing its
uncorrected p by a factor of nearly forty in one direction, straight back, and then across a line
— and which at twenty-three survives losing any one session (worst: without 09-19, 0.027) and
fails 11 of the 253 two-session drops, the worst (09-18 + 09-19) at 0.138, one session after failing
25 of 231 and three after surviving every one of the 190.

**This table is one of the 冇第二份 class and says so**: no committed artefact re-derives it, so it
is hand-measured and must be re-measured when a session lands. Do not carry a cell forward.

**The p's in this table moved on 2026-09-03 for TWO reasons and only one of them is the new
session.** The AUCs are computed with ties counted as half over ALL rounds (the Mann-Whitney
convention); that reproduces every per-session figure published above, exactly, for all nine.
The p's are then `binom.test(wins, decided, 0.5)` — verified against R's own `binom.test` and an
independent exact implementation, which agree to every digit shown. The p's this table carried at
eight sessions did NOT match that test on the eight-session data (0.000316 against 0.00037,
0.000208 against 0.00025, 0.0097 against 0.011, 0.473 against 0.54), so they came from some other
computation. No verdict changes and no AUC moved, but the row that says which test produced a
number has to be true of the number beside it — which is the whole reason that sentence was added
in the first place. Re-derive both columns together whenever a session lands — at twenty-three that
convention reproduces every per-session figure published above, exactly, and it also reproduces
every cell of the pooled table at TWENTY-TWO sessions (AUC, decided count, raw p and corrected p
alike, and every single-drop and pair figure in the twenty-two-session bullets), which is the check
worth running before trusting a twenty-third-session cell:
a probe that reproduces the previous revision's whole table is measuring the same thing it did.

COMBO's per-session series drifts upward, back, and up again — 41.1 · 51.0 · 62.5 · 55.7 · 57.0 ·
58.9 · **67.9** · 58.9 · 52.2 · 48.5 · 51.0 · **67.3** · 62.6 · 53.0 · 44.9 · 52.5 · 46.4 · 58.3 · 58.7 · 52.9 · 58.1 · 53.7 · 47.9 — so 45.0 was not *wrong* when
written. It was a
two-session figure that the document kept presenting as a corpus verdict, which is the same defect
as the 「70-89%」 donation figure below wearing a different disguise: **a bucket label is a claim
about the corpus even when the number under it is honest about its n.** The series fell for three
sessions from that 67.9 peak, spent two near 50, went back to 67.3 and has come down three times since, the third to 44.9 (10-03, second-lowest after 07-22's 41.1), 10-09 is back at 52.5 and 10-12 down
again at 46.4, third-lowest, 10-20 back up at 58.3 on 23 decided pairs, 10-22 at 58.7, 10-29 at 52.9, 11-01 at 58.1, 11-05 at 53.7 and 11-17 down at 47.9, fourth-lowest, on 21 — so the 「drifting toward the line」 reading the pooled row carried for two revisions was itself a
two-session reading, and the series is the reason it should not have been extrapolated. KPP's
series is 38.6 · 42.0 · 42.2 ·
53.8 · 58.0 · 40.5 · 41.4 · 45.2 · 52.2 · 43.1 · **37.3** · 49.0 · 47.2 · **36.7** · 37.0 · 48.0 · 52.7 · 46.7 · **35.7** · 48.5 · 45.4 · 50.7 · **66.7** — below
chance in 17 of the 23, its high on the smallest night, and
pooled below 50, and **distinguishable from chance after correction**, which is the state the
table above records and which this sentence contradicted for one revision while saying the
opposite three inches higher.
It crossed on 09-11 by two thousandths, uncrossed on 09-17 and re-crossed on 09-19; through all
three it is the same small
effect, and **it must still not be upgraded to "inverted"**, because that is over 6 points of AUC.
See the table above for the margin, which has to travel with the claim in every state.

(**Both series in that paragraph stood at twelve values for a revision after the thirteenth
session landed, and the KPP sentence beside them asserted the opposite of the table three inches
above it.** This is 冇第二份's eighth class in its purest form — a count over a list, where the
list is in the same document and the refutation is in the same section — and it is recorded here
rather than silently corrected because the previous revision's own prose says a session landing is
when to re-derive them. Neither series is gated; nothing but a reader re-counting the entries
against the session count will catch the next one.)

Coaching conclusions, cross-validated over twenty-three sessions: **APP is the lever** — higher in
rounds
won than rounds lost in 46 of 46 player-sessions (the count was published as 「14 of 14」 for four

sessions after it stopped being true; it is two per session, so re-derive it as 2× the session
count rather than carrying it), though the *size* of that separation is not stable and does not
settle. **Its series has ONE home in this document and it is not here** — the (yachi, pinglamb)
pair series further down is the live copy, and a second copy of yachi's half used to sit in this
sentence, went stale at seven values for five sessions, was refreshed to twelve, and then stood at
twelve while the pair series below it held thirteen. Two copies of one quantity is a defect on
sight even while both are correct, which is the rule that removed this one; read 08-14's +7.2% as
the outlier of that series at its own site. **DS matters** in 9 of 10
player-sessions through 08-09 — deliberately left scoped to the session it was measured at rather
than restated at eighteen; **KPP is flat** (0–3%) — reported as a negative result, a conclusion that
has now survived the pooled row crossing, uncrossing and re-crossing the correction threshold. When adding
a column or a claim, run `pipeline/claims/equiv.py` or the AUC probe rather than assuming a stat is
informative.

**08-09 splits APP the other way, and that is the finding of the fifth session.** Every earlier
session had one player ahead in *both* regimes by a similar margin — a style difference. Pool
attack over pieces after splitting the 50 rounds by who won them and the two regimes come
apart: won .6738 vs .6862 (+1.8%), lost .5124 vs .6425 (+25.4%) [C002]。個 won-gap 得一局撐住
（留一局：抽走 m2r5，數字變 +4.26%，即係郁 2.41 pp），50 局入面排第一，係第二大嗰局嘅
1.38 倍——所以「+1.8，成個 corpus 最細」講得，「兩邊贏嘅局打成平手」講唔得。yachi's won-round rate
is above pinglamb's *lost*-round rate [C003]. The rank test says this is not a variance
artefact — **both p's two-sided**: over losing rounds P(yachi > pinglamb) = 0.138, permutation
p = 1e-5; over winning rounds 0.464, p = 0.68 — and it survives dropping the three near-zero
rounds. (The winning-rounds figure was published as `p = 0.34` for months, which is the *one*-sided
value beside a two-sided one; the two-sided is exactly 2× it. Nothing here compares p's across the
two regimes, so the conclusion never moved — but a mixed convention in one sentence is how a
comparison across them would go wrong silently.) The per-session won-gap runs +5.8 · +10.8 · +5.9 ·
+7.9 · **+1.8**, the lost-gap +12.8 · +7.3 · +6.0 · +6.1 · **+25.4**。十個 session 嘅全套系列喺
下面；其中 09-03 個 won-gap 一樣得一局撐住
（留一局：抽走 m3r6，數字變 +2.89%，即係郁 4.76 pp），
佢 rel 0.622 喺 corpus 排第六，但**最大嗰局係第二大嗰局嘅 2.57 倍,呢個係全 corpus 最集中
嘅一次**（下一個係 08-14 嘅 1.72）—— 脆喺得一局孭住，唔係脆喺個數細。而 09-10 個 lost-gap
都係得一局撐住（留一局：抽走 m8r4，數字變 +3.86%，即係郁 2.60 pp），
佢 rel 2.081 喺 corpus 排第三——同 08-14 嗰個 +1.78 一樣，「地板撞埋」呢句嘅**尺寸**係一局話事，
**方向**唔係。09-18 個 lost-gap 都一樣得一局撐住
（留一局：抽走 m1r7，數字變 +0.58%，即係郁 0.95 pp），
rel 0.618 排第九——但佢同上面兩個唔同：抽走嗰局個差距係**更窄**，唔係更闊，
所以「地板撞埋」企得更穩，散嘅淨係 +1.54 呢個數字。10-20 係第一晚兩個數都要 annotation：
won-gap（留一局：抽走 m4r8，數字變 +11.74%，即係郁 4.50 pp），
lost-gap（留一局：抽走 m2r1，數字變 -1.87%，即係郁 3.15 pp）——後者連正負號都反轉，
所以嗰晚嘅「地板撞埋」連方向都係一局話事。10-29 個 lost-gap 都要 annotation
（留一局：抽走 m2r3，數字變 +1.44%，即係郁 2.41 pp），
但同 09-18 一樣係抽走之後更窄，方向企得穩。11-05 個 lost-gap 係第一個負數，都要 annotation
（留一局：抽走 m7r6，數字變 -0.76%，即係郁 1.11 pp），
抽走之後更近零，但正負號唔變。11-17 兩個數都要 annotation：
won-gap（留一局：抽走 m2r5，數字變 +1.34%，即係郁 5.60 pp），
lost-gap（留一局：抽走 m2r6，數字變 +6.63%，即係郁 2.87 pp）——兩個抽走嘅方向相反，
won-gap 收窄、lost-gap 擴闊，24 局嘅一晚兩個尺寸都係一局話事。11-24 個 lost-gap 都要 annotation
（留一局：抽走 m1r7，數字變 +3.43%，即係郁 1.62 pp），
抽走之後更闊，正負號唔變，而第二大嗰局 m6r13 郁得差唔多一樣遠。11-25 個 won-gap 都要 annotation
（留一局：抽走 m3r2，數字變 +0.56%，即係郁 2.17 pp），
抽走之後更窄，正負號唔變：m3r2 係嗰晚最長嗰局，yachi 用 335 粒、.5433 每粒贏落嚟。11-27 兩個數都要 annotation：
won-gap（留一局：抽走 m3r10，數字變 +1.66%，即係郁 2.19 pp），
lost-gap（留一局：抽走 m4r10，數字變 +0.83%，即係郁 2.08 pp）——兩個抽走之後都更窄，正負號唔變：m3r10 係 yachi 用 288 粒、.5000 每粒贏落嚟嘅長局，m4r10 係 pinglamb 用 211 粒、.7393 每粒輸嗰局。12-11 個 won-gap 都要 annotation
（留一局：抽走 m2r7，數字變 +5.00%，即係郁 1.66 pp），
抽走之後更闊，正負號唔變：m2r7 係 pinglamb 用 215 粒、.5628 每粒贏落嚟，每粒仲低過 yachi 同一局。12-12 個 won-gap 都要 annotation
（留一局：抽走 m1r7，數字變 +3.13%，即係郁 1.06 pp），
抽走之後更闊，正負號唔變：m1r7 係 yachi 用 142 粒、.9014 每粒贏落嚟，係佢嗰晚一百粒以上嘅贏局入面每粒最高。12-13 兩個數都要 annotation：
won-gap（留一局：抽走 m3r10，數字變 +1.47%，即係郁 0.84 pp），
lost-gap（留一局：抽走 m6r4，數字變 -1.59%，即係郁 1.62 pp）——後者連正負號都反轉，同 10-20 一樣：lost-gap 本身得 +0.03，貼住零，m6r4 係 pinglamb 用 163 粒、.8405 每粒輸嗰局；m3r10 係嗰晚最長嗰局，pinglamb 用 377 粒、.6074 每粒贏落嚟。Two consequences worth
knowing before writing another report:

- **The volume route is not a law.** 08-01's headline was that 326 extra pieces bought back a
  7% efficiency gap to within 32 lines. 08-09 ran the same route into 382 extra pieces and
  **271 fewer** lines of attack, 8%+ of pinglamb's total [C004] — because buying it back
  requires the per-piece value not to collapse, and here it collapsed on one side only.
  (Seven sessions later this has a mechanism and a number; see 「個 shortfall 先係話事嗰個」 below.
  08-09 had the worst shortfall in the corpus when this was written, which is why it was the worst
  outcome; 09-17's and 09-11's are larger now, and the table there is the live ranking.)
- **Advice taken can leave the score wider.** 08-01 flagged that 6 of 8 topouts were yachi's.
  08-09 has 4 topouts, all pinglamb's, yachi none [C006] — and the match score went 4:3 to 0:6.
  A metric moving the right way is not the same as the metric that decides. **08-19 is the second
  instance and it runs the other way** — 08-14's 11-of-13 did not persist, the split came back to
  4:3, and the series still went 4:7 → 3:7. Two independent instances from opposite directions, so
  this is a pattern in the corpus and not one night's anecdote.

**08-14 is 08-09's mirror, and that pair is why the split must be re-derived every session.**
Same decomposition, opposite answer: won .6032 vs .7174 (+18.9%), lost .5629 vs .5729 (+1.8%)
[C002]. The floors have met; the ceilings have not. 但個 lost-gap 得一局撐住
（留一局：抽走 m11r2，數字變 +4.65%，即係郁 2.87 pp），84 局入面排第一，係第二大嗰局嘅
1.72 倍——「地板撞埋」係成晚嘅講法,「差 1.8 pp」唔係。

**08-19 is the control on that pair, and it says the swing was an excursion.** Same decomposition
again: won .6803 vs .7226 (+4.23 pp, +6.22%), lost .5528 vs .6140 (+6.11 pp, +11.05%), session
gap +7.50 pp (112.4%) — which is 07-22's shape almost exactly (+5.8/+12.8 against +6.2/+11.1):
ceilings close,
floors apart. **08-25 then reproduces that shape a third time** — won .6417 vs .6734 (+3.17 pp,
+4.95%), lost .5211 vs .6122 (+9.11 pp, +17.48%), session gap +6.87 pp (111.9%) — with the widest
floor gap in the corpus bar 08-09's. **09-03 then lands level in both regimes** — won .6329 vs
.6814 (+4.85 pp, +7.66%), lost .5303 vs .5509 (+2.06 pp, +3.88%), session gap +5.48 pp (109.5%).
個 won-gap 得一局撐住（留一局：抽走 m3r6，數字變 +2.89%，即係郁 4.76 pp），46 局入面排第一，
係第二大嗰局嘅 2.57 倍，而 2.57 呢個比例係全 corpus 最高。m3r6 係嗰晚最長（約 210 秒）同清行最多
（198 行）嗰局，所以佢一局嘅 pooled 粒數重過任何一局。抽走佢之後 won-gap 剩返 +2.89% 對 lost-gap
+3.88%，即係「天花板爭得多過地板」係嗰一局講嘅,「兩邊都爭得唔多」先係成晚企得住嘅講法。
（lost-gap 自己都唔算硬淨，rel 0.485，喺 THRESHOLD 之下所以冇 annotation，但兩邊都指向同一個
「打成平手」嘅讀法。）**09-10 then lands in 08-14's shape rather than beside 09-03** — won .6271
vs .7022 (+7.52 pp, +11.99%), lost .5317 vs .5384 (+0.67 pp, +1.25%), session gap +3.86 pp
(106.6%) [C002][C004]。個 lost-gap 得一局撐住
（留一局：抽走 m8r4，數字變 +3.86%，即係郁 2.60 pp），
`rel` 2.081 喺 corpus 排第三，而且 +1.25% 本身係全 corpus 最窄嘅地板差距——所以
「地板貼到實」呢個講法企唔企得穩，同「差 1.25 pp」呢個數字企唔企得穩，係兩件事：方向企得穩，
個尺寸企唔穩。**09-11 is the third session to lean mirror-wards, by far the mildest of them, and
the only one of the three that needs no caveat** — won .6371 vs .6996 (+6.25 pp, +9.82%), lost .5479 vs .5734 (+2.55 pp, +4.65%), session
gap +7.21 pp (112.4%) [C002][C004]。冇一個數要 annotation：最脆嗰個係 lost-gap 嘅 `rel` 0.447，
喺 THRESHOLD 之下，不過亦係全 corpus 最貼門檻而又過到嘅一個。**09-17 is the session the
previous eleven said does not happen: BOTH gaps large** — won .6093 vs .6981 (+8.88 pp, +14.57%),
lost .5120 vs .5920 (+8.00 pp, +15.63%), session gap +11.04 pp (120.1%) [C002][C004]。兩個數都冇要
annotation，而呢一次「冇加註」本身就係主張嘅一部分：won-gap `rel` 0.107（而且係全 corpus 最平嘅
x2nd，1.02 倍，即係冇一局突出得過其他），lost-gap `rel` 0.226，兩個都唔夠 THRESHOLD 一半，
正負號都唔變。**09-19 puts both back in the middle, and it is the answer to whether 09-17 was a
class** — won .6478 vs .6856 (+3.78 pp, +5.84%), lost .5418 vs .5765 (+3.46 pp, +6.39%), session
gap +6.49 pp (111.2%) [C002][C004]。兩個數喺自己嗰欄分別排第十一同第七，
won/lost 比率 0.91，即係「兩邊都爭得唔多」嗰一類，同 07-24、07-28、08-01 一齊。
冇一個數要 annotation，而呢一場係全 corpus 最靜嗰場：五個數最高嘅 `rel` 得 0.150，
比 09-17 嗰 0.226 仲低（點解唔可以讀成「局數多就穩陣」，見下面）。**09-18 係第三次出現
「鏡像」嗰個樣，而佢帶嚟嘅係一個之前十三晚都未出現過嘅嘢** — won .6431 vs .6967 (+5.36 pp,
+8.33%), lost .5447 vs .5531 (+0.84 pp, +1.54%), session gap +5.23 pp (108.9%) [C002][C004]。
won-gap 喺自己嗰欄排第六，lost-gap 排第十三，即係全 corpus 第二窄，僅次於 09-10 嗰 +1.25%；
won/lost 比率 5.40，坐喺「真鏡像」（08-14 嘅 10.6、09-10 嘅 9.6）同「淡鏡像」（09-03 1.98、
09-11 2.11）中間。個 lost-gap 要 annotation（`rel` 0.618，過咗 THRESHOLD）
（留一局：抽走 m1r7，數字變 +0.58%，即係郁 0.95 pp），
**但佢郁嘅方向同 08-14、09-10 啱啱相反：抽走嗰局之後個差距係更窄，唔係更闊。**
08-14 抽走 m11r2 由 +1.78 變 +4.65，09-10 抽走 m8r4 由 +1.25 變 +3.86 ——兩次都係「地板撞埋」
呢個講法散咗；今次係「地板撞埋」企得更穩，散嘅淨係 +1.54 呢個數字。m1r7 係 pinglamb 輸嗰局，
佢喺嗰局用 151 粒方塊打出 .7086 每粒攻擊。即係話 `rel` 唔分方向，而呢一晚就係話俾你聽
唔分方向嘅代價喺邊：**一個「脆」嘅數字可以係脆到令個講法更啱，唔一定係脆到令個講法唔啱。**
**10-03 係「兩邊都爭得唔多」嗰一類嘅第五個** — won .6524 vs .6830 (+3.07 pp, +4.70%),
lost .5371 vs .5684 (+3.13 pp, +5.83%), session gap +7.24% [C002][C004]。十五個 session 嗰陣，won-gap 喺自己嗰欄
排第十四（當時中位數 +7.66，淨係 08-09 嘅 +1.85 細過佢），lost-gap 排第十（當時中位數 +6.05），
won/lost 比率 0.81，屬於同 07-24、07-28、08-01、09-19 一齊嘅「兩邊都爭得唔多」一類；兩個數都喺中位數之下，呢一點成類淨係 07-28 同佢一樣。冇一個數要
annotation：五個數最高嘅 `rel` 係 0.158（won-gap，抽走 m8r3），喺 09-19 嘅 0.150 之後係全 corpus
第二靜。**10-09 兩個數都喺中位數之上，但唔係 09-17 嗰種「兩邊都闊」** — won .6716 vs .7537
(+8.21 pp, +12.23%), lost .5599 vs .6015 (+4.16 pp, +7.43%), session gap +11.52% [C002][C004]。
十六個 session 排落去，won-gap 喺自己嗰欄排第三（淨係 08-14 嘅 +18.93 同 09-17 嘅 +14.57 大過佢），
lost-gap 排第六（當時兩欄嘅中位數係 +7.78 同 +6.22；十七個 session 係第三同第七）。won/lost 比率 1.65。09-17 係第二同第三，呢晚係第三同第六——lost-gap 只係高過中位數
1.2 點，所以佢最近嘅鄰居唔係 09-17，係 07-24（+10.79 / +7.26，比率 1.49，十六個 session 排第五
同第七，兩個都喺中位數之上）。冇一個 regime 數要 annotation：won-gap `rel` 0.134，lost-gap 0.184，
兩個都係抽走 m3r8；呢晚要 annotation 嘅係攻擊總差額，見 shortfall 嗰節。**10-12 係「天花板近、
地板遠」嗰一類嘅第四個** — won .6814 vs .7301 (+4.86 pp, +7.14%), lost .5402 vs .6237 (+8.34 pp,
+15.44%), session gap +13.50% [C002][C004]。十七個 session 排落去，won-gap 喺自己嗰欄排第十，
lost-gap 排第四（淨係 08-09 嘅 +25.38、08-25 嘅 +17.48 同 09-17 嘅 +15.63 大過佢）；**兩欄嘅中位數
而家係 +7.66 同 +6.39**（呢對數喺呢度得一個屋企，每加一個 session 都要重計；十七係單數，所以兩個
中位數都啱啱係某一晚自己嘅數——won 係 09-03，lost 係 09-19）。won/lost 比率 0.46，同 07-22 嘅 0.45
幾乎一樣，所以佢同 07-22、08-19、08-25 一齊。冇一個 regime 數要 annotation：won-gap `rel` 0.318
（抽走 m5r7），lost-gap `rel` 0.156（抽走 m8r5），兩個都唔夠 THRESHOLD。**10-20 係「鏡像」嗰個樣
嘅第四個，亦係兩個數都要 annotation 嘅第一晚** — won-gap +7.23%
（留一局：抽走 m4r8，數字變 +11.74%，即係郁 4.50 pp），
lost-gap +1.27%
（留一局：抽走 m2r1，數字變 -1.87%，即係郁 3.15 pp），
session gap +6.73% [C002][C004]。十八個 session 排落去，won-gap 喺自己嗰欄排第十，lost-gap 排第十七
（淨係 09-10 嘅 +1.25 窄過佢）；十八係雙數，**兩欄嘅中位數而家大約係 +7.45 同 +6.25**（中間兩個數
嘅平均，唔再係某一晚自己嘅數；上面 10-12 嗰行嘅 +7.66 / +6.39 係十七個 session 嘅紀錄）。won/lost
比率大約 5.7，同 09-18 嘅 5.40 最近。**但呢個「鏡像」嘅方向本身都企唔穩**：抽走 m2r1（pinglamb 輸嗰局，
用 144 粒打出 .7361 每粒攻擊），lost-gap 連正負號都反轉，即係「地板撞埋」呢句喺 30 局入面係一局話事
——同 08-14、09-10 一樣係闊咗嗰邊，不過今次闊到過咗零。won-gap 嘅 m4r8 係成晚最長嗰局（約 233 秒），
pinglamb 用 336 粒、.5923 每粒贏落嚟，佔佢贏局粒數兩成。30 局係 corpus 最細嘅一晚，一局佔嘅份量
係最大，所以呢兩個 annotation 係預期之內，唔係發現。**10-29 係「鏡像」嗰個樣嘅第五個** — won-gap +15.72%、
lost-gap +3.86%
（留一局：抽走 m2r3，數字變 +1.44%，即係郁 2.41 pp），
session gap +11.06% [C002][C004]。二十個 session 排落去，won-gap 喺自己嗰欄排第二（淨係 08-14 嘅 +18.93
大過佢），lost-gap 排第十六；**兩欄嘅中位數而家大約係 +7.78 同 +6.22**（二十係雙數，中間兩個數嘅平均）。
won/lost 比率大約 4.07，坐喺淡鏡像（1.98、2.11）同 09-18 嘅 5.40 中間。個 lost-gap 要 annotation，但同
09-18 一樣係抽走之後**更窄**：m2r3 係 pinglamb 輸嗰局，用 199 粒打出 .7236 每粒攻擊——佢 30 局輸局入面
每粒排第二、粒數排第三——所以「地板貼近」企得更穩，一局話事嘅淨係 +3.86 呢個數字。**11-01 兩個數都喺中位數之上，係 10-09 嘅鏡像** — won-gap +10.20%、
lost-gap +14.64%，session gap +10.73% [C002][C004]。二十一個 session 排落去，won-gap 喺自己嗰欄排第八，
lost-gap 排第六；**兩欄嘅中位數而家係 +7.90 同 +6.39**（二十一係單數，所以兩個中位數都啱啱係某一晚自己嘅數
——won 係 08-01，lost 係 09-19；上面 10-29 嗰行嘅 +7.78 / +6.22 係二十個 session 嘅紀錄）。won/lost 比率
大約 0.70：10-09 係 won-gap 闊過 lost-gap（1.65），呢晚係倒轉。佢唔係 09-17、10-22 嗰種「兩邊都闊」
（嗰兩晚喺兩欄都排第二至第四），亦唔係「天花板近、地板遠」嗰類（嗰類嘅比率全部喺 0.56 或以下，won-gap
喺中位數之下）。冇一個數要 annotation：won-gap `rel` 0.144，lost-gap 0.075。130 局嘅一晚兩個數都咁靜，
係 09-19、10-03 嗰個讀法再嚟一次。**11-05 係「鏡像」嗰個樣最極端嘅一次：地板唔止撞埋，係交叉咗** — won-gap +12.73%、
lost-gap −1.88%
（留一局：抽走 m7r6，數字變 -0.76%，即係郁 1.11 pp），
session gap +6.14% [C002][C004]。lost-gap 係成個 corpus 第一個負數：喺兩個人各自輸嗰啲局入面，yachi 嘅每粒攻擊
係高啲嗰個。二十二個 session 排落去，won-gap 喺自己嗰欄排第五，lost-gap 排尾（第二十二）；**兩欄嘅中位數而家
大約係 +8.11 同 +6.22**（二十二係雙數，中間兩個數嘅平均；上面 11-01 嗰行嘅 +7.90 / +6.39 係二十一個 session 嘅紀錄）。
won/lost 比率係負數，所以唔再係「比率幾大」嘅問題——佢喺鏡像嗰一類嘅盡頭以外。個 lost-gap 要 annotation，但同 09-18、
10-29 一樣係抽走之後**更近零**：m7r6 係 pinglamb 輸嗰局，用 149 粒打出 .4094 每粒攻擊，係佢輸局入面最低之一——
所以正負號企得穩，一局話事嘅淨係 −1.88 呢個尺寸。**11-17 兩個數都喺中位數之下，兩個都要 annotation，而且兩個抽走嘅方向相反** —
won-gap +6.94%
（留一局：抽走 m2r5，數字變 +1.34%，即係郁 5.60 pp），
lost-gap +3.75%
（留一局：抽走 m2r6，數字變 +6.63%，即係郁 2.87 pp），
session gap +10.46% [C002][C004]。二十三個 session 排落去，won-gap 喺自己嗰欄排第十六，lost-gap 排第十八；**兩欄嘅中位數而家係
+7.90 同 +6.05**（二十三係單數，兩個中位數都啱啱係 08-01 自己嘅數；上面 11-05 嗰行嘅 +8.11 / +6.22 係二十二個 session 嘅紀錄）。
won/lost 比率大約 1.85，坐喺 07-24 嘅 1.49 同淡鏡像嘅 1.98 中間。m2r5 係 yachi 贏嗰局，用 231 粒打出 .5325 每粒攻擊，佔佢 817 粒贏局粒數
差唔多三成；m2r6 係 yachi 輸嗰局，用 230 粒打出 .6304，佔佢 1556 粒輸局粒數 15%。抽走前者，won-gap 由 +6.94 跌到 +1.34，成晚就讀成
「兩邊都爭得唔多」；抽走後者，lost-gap 闊到 +6.63，大過 won-gap，就讀成「天花板近、地板遠」。即係 24 局嘅一晚，連屬於邊一類都係一局話事，
兩個正負號就企得穩——10-20 嗰晚已經講過，局數最細嗰晚一局嘅份量最大，呢兩個 annotation 係預期之內，唔係發現。
The twenty-three-session series now read

    won-gap    +5.8  +10.8  +5.9  +7.9   +1.8  +18.9   +6.2   +4.9   +7.7  +12.0   +9.8  +14.6   +8.3   +5.8   +4.7  +12.2   +7.1   +7.2  +15.2  +15.7  +10.2  +12.7   +6.9
    lost-gap  +12.8   +7.3  +6.0  +6.1  +25.4   +1.8  +11.1  +17.5   +3.9   +1.3   +4.6  +15.6   +1.5   +6.4   +5.8   +7.4  +15.4   +1.3  +20.1   +3.9  +14.6   −1.9   +3.8

(**Units, because this paragraph mixes two and one line used to get them wrong.** The two series
rows above and every 「+X% / +X pp」 pair above quote the RATIO gap — 100·(pinglamb's rate /
yachi's rate) − 100 — which is what the C002-family claims pin; the 「pp」 figure beside it is the
plain difference of the two rates. 08-19's line published its ratio figures labelled 「pp」 for
several sessions, so its +6.22 and +11.05 read as rates-difference when they are ratio gaps; it is
corrected above. The rows are ratio gaps throughout.)

so **the 17-point swing between 08-09 and 08-14 was a two-session excursion, not a trend in either
direction**, and the split returned to where the corpus started — three times by 08-25 and a
fourth on 10-12, which is what turns 「excursion」 from a reading into the default one. Read 09-03's column with its
leave-one-out caveat — one round takes it from +7.7 to +2.9.

**A first draft of this section said 09-11 falsified 「both gaps are never large together」. It
does not, and the check that caught it is the one worth keeping.** +9.8/+4.6 reads like two large
gaps until both are placed in their own columns: the won-gap ranks 4th of eleven and the lost-gap
ranks **8th of eleven**, i.e. below its column's median of +6.1. The ratio between them is 2.11,
which puts this session with 09-03 (1.98) and nowhere near 08-14 (10.6) or 09-10 (9.6). It is a
mild mirror, and the ten-session sentence survives its eleventh test.

**Kept because 09-17 then did falsify it (three paragraphs down), and the two cases are worth
reading side by side.** The
draft above was wrong about 09-11 and the sentence was right about 09-11; one session later the
same sentence is false, and the thing that settled both was the same ranking. A reader who
concluded from this paragraph that 「both gaps large」 simply never happens would have been reading
a record of eleven measurements as a law — which is precisely what the paragraph warns against two
sentences later. The check is what survives here, not the finding.

The general form, because this is the third time the two-row table has invited it: **a pair of
numbers cannot be read as 「both large」 without ranking each against ITS OWN column.** +4.6 looks
large beside +1.3 and +1.8, which are the two values a reader of the mirror paragraph has just
been looking at — and those are the two smallest in the corpus. Rank before you characterise.

**Read the two rows as rows, not as a pair of trends.** Four of the twenty-three sessions (07-22,
08-19, 08-25 and 10-12) sit in the ceilings-close/floors-apart shape, **six are its mirror (08-14, 09-10,
09-18, 10-20, 10-29 and 11-05 — 10-20's on a lost-gap whose SIGN one round carries, see its line above; 10-29's
at a won/lost ratio of 4.07, between the mild mirrors and 09-18; 11-05's past the end of the class, its
lost-gap NEGATIVE and its sign surviving the leave-one-out)**, one is an extreme version of the first (08-09), **five are roughly level (07-24,
07-28, 08-01, 09-19 and 10-03)**, **three are mild mirrors (09-03, 09-11 and 11-17)** at won/lost ratios of 1.98,
2.11 and 1.85
against the true mirrors' 10.6 and 9.6 (11-17's filing is its printed pair's and is one round's: without m2r5 it
reads level, without m2r6 ceilings-close/floors-apart, see its line above), **two share a shape of their own (09-17 and 10-22): both apart**, and
**two (10-09 and 11-01) fit no class cleanly**. 11-01's pair sits above both medians at ranks 8 and
6 of twenty-one (9 and 6 of twenty-two, 9 and 6 of twenty-three) with a won/lost ratio of 0.70 — near 10-22's 0.75 and 09-17's 0.93, but at ranks

far from theirs (2-4 in both columns), so it is filed beside 10-09 as its mirror image rather than
with the 「both apart」 pair. 10-09: both its gaps sit above their column medians (ranks 3 and
6 at sixteen, 3 and 7 at seventeen), at a won/lost ratio of 1.65 that falls between 07-24's 1.49
and the mild mirrors' 1.98. Its nearest neighbour is 07-24, which this list files as level — and
at sixteen and seventeen sessions 07-24's pair is above both medians too (ranks 5 and 7, then 5
and 8), so that filing is the one to hold most loosely. 10-12's won/lost ratio of 0.46 sits beside
07-22's 0.45, and its won-gap is below its median and its lost-gap fourth of its column, which is
the class's defining property; it is filed there without a caveat.
09-03 reads as level on the ROBUST reading rather than on its printed pair: its won-gap is the one
round m3r6 carries, and without that round it is +2.9/+3.9. 09-11 has no such caveat, so it is the
one unambiguous mild mirror the corpus holds. 09-19 (won/lost 0.91) and 10-03 (0.81) are the
level class's two largest members by a factor of two over the next.

**09-18 joins the mirror class and does not sit cleanly inside it, which is worth one sentence
and no more.** Its won/lost ratio is 5.40, against 10.6 and 9.6 for the other two mirrors and
1.98 and 2.11 for the mild pair — so on the measure that separates those two groups it falls
between them, roughly halfway on a log scale. Filed with the mirrors because its lost-gap is the
corpus's second-narrowest and that is the property the class is about; **a reader who needs the
groups to be crisp should note that this is the session which shows they are not.** The ratio is a
continuum and the four-way split is a reading aid, not a taxonomy the data supports.

**「Both gaps large together」 HAPPENED, on 2026-09-17, after eleven sessions in which it did not —
and the sentence it replaces was correct every time it was written.** The rule for reading the pair
is unchanged and is what establishes this: rank each figure against ITS OWN column. 09-17's won-gap
is **2nd** of its column and its lost-gap **3rd** — re-ranked at seventeen sessions, and unmoved
by the five since it landed; at nineteen 10-22 takes second in both columns (+15.17 and +20.13),
pushing 09-17 to 3rd and 4th, so 「both large」 now has two instances and 10-22 is the larger. **The column medians have ONE home, the 10-12 line of the
regime paragraph above**; the 10-03 and 10-09 lines' 「當時中位數」 pairs are labelled there as
fifteen- and sixteen-session values and are records, not the live median. They move every session, and the fourteen-session pair that
used to sit here had already gone stale beside it. Through fifteen sessions no earlier session had
both above the median by more than a hair — 07-24's +10.8/+7.3 was ranks 4 and 6 at fourteen
sessions, with its second figure about 1.0 over that session-count's median (+7.26 against
+6.22; this clause read 「a tenth of a point over」 until 2026-10-09's pass re-derived it, a stale
figure of the eighth class), which is why it was named the closest case rather than an instance. **At sixteen that sentence no longer holds as
written**: 10-09 has both above (ranks 3 and 6) and 07-24 does too (ranks 5 and 7, its lost-gap
1.0 over the median — and it was already 1.2 over the fifteen-session median of +6.05, which the
parenthesis that stood here at fifteen did not say). **Seventeen leaves both above**: 10-09 at
ranks 3 and 7, 07-24 at 5 and 8, its lost-gap 0.87 over the seventeen-session median of +6.39 —
and 10-12, the session that moved the medians, is not a candidate (rank 10 on its won-gap). Neither reaches
09-17's ranks, which is the distinction to keep: 「above both medians」 and 「both large」 are not the
same claim, and the first is a property a median-hugging pair can acquire when a session lands.

Four things this does and does not change:

* **It does not make 09-17 「the most balanced session」.** Its won/lost ratio is 0.93; 07-28's is
  0.98, closer to 1. The difference is the LEVEL, not the balance — 07-28 is +5.9/+6.0 with both
  figures BELOW their medians, which is the 「roughly level」 class. Balance at small values and
  balance at large values are opposite readings, and the ratio alone cannot tell them apart.
* **It does not weaken the standing rule; it is the rule's sharpest instance yet.** Even here,
  the *session-level* APP gap (110.0% on 08-14, 118.1% on 08-09, 112.4% on 08-19, 106.6% on 09-10,
  112.4% on 09-11, **120.1% on 09-17**) still tells you nothing about which regime carries it —
  08-19 and 09-11 share 112.4% to one decimal and split it +6.2/+11.1 against +9.8/+4.6, and
  09-17's record 120.1% splits almost evenly. Neither does the previous session's decomposition:
  09-11 is a mild mirror and 09-17 is not a mirror at all.
* **It retires an absence, not a mechanism.** Eleven sessions of 「this does not happen」 was a
  record of what had been measured, and one session ends it. Nothing here explains WHY the two
  regimes came apart together, and nothing should be written as though it did.
* **A twelfth session cannot make 09-17 a class.** It is one instance. The three-shape grouping
  above took three sessions to earn the word 「default」 for 「excursion」; this has one.

**The two sessions since are the test that sentence asked for, and 09-17 stays one instance.**
09-19's two gaps are +5.84 and +6.39, ranks 11 and 7 of fourteen, and 09-18's are +8.33 and +1.54,
ranks 6 and 13 (at fifteen: 11 and 7, and 6 and 14; at sixteen: 12 and 8, and 7 and 15; at
seventeen: 13 and 9, and 7 and 16, 09-19's lost-gap now BEING the median rather than above it) — so neither has both above its own median — the 「roughly level」 class and not a repeat. Three things follow and the third is the
one to keep. It does not make 09-17 wrong: that session measured what it measured. It does not
make 「both large」 rare in any quantified sense, because one non-repeat is not a rate. And **it is
the best-powered instance of the level class the corpus holds** — 150 rounds against 07-28's 64,
and 10-03 then added a second at 146 —
which matters because the level class has always been the one most easily produced by small n, and
this is the first time it has been produced by a session that cannot be dismissed that way.

**The mirror shape is the one with repeats, and it now has six** (10-20, 10-29 and 11-05 since this
paragraph was written about three; 11-05's lost-gap is the first below zero). 08-14's
lost-gap was +1.78 and rested on m11r2 (`rel` 1.615); 09-10's is +1.25 and rests on m8r4 (`rel`
2.081); **09-18's is +1.54 and rests on m1r7 (`rel` 0.618)**. Three sessions, the same shape, the
same fragility, the same rhetorical move
(「the floors have met」) — and in all three the SIZE is one round's and the DIRECTION is not.

**What the third instance ADDS is that the fragility does not always point the same way, and two
instances could not have shown it.** Dropping the influential round widens 08-14's gap (+1.78 →
+4.65) and 09-10's (+1.25 → +3.86), so in both the caveat undercuts the sentence beside it.
Dropping 09-18's NARROWS it (+1.54 → +0.59), so there the caveat supports the sentence. The
`rel` statistic is a magnitude over a magnitude and cannot tell those apart — which is correct
for what it is built to do, since either way the printed figure is one round's — but it means
**「this figure is fragile」 and 「this reading might not hold」 are different claims, and only the
first is what crossing THRESHOLD establishes.** Two instances pointing the same way made them
look like one claim for two sessions.

What all three DO reproduce is the *caveat*, which is worth more than a reproduction of the
number. **09-11 is the control the group needed**: it has the same figure (a lost-gap) at a
comfortable
+4.7 with `rel` 0.447, i.e. the fragility travels with the gap being NEAR ZERO and not with the
session or the shape. Four of the five most fragile figures the corpus has measured sit on values
near zero, which is what `check_loo`'s own header says is correctly the most fragile kind.

Said within a player, 08-14 has pinglamb separating his own won and lost rounds by +25.2% and yachi
by only +7.2% [C003]. **That was a one-night state, not a standing property of either player.** The
(yachi, pinglamb) separation series runs (24.9, 17.1) (17.4, 21.3) (23.2, 23.1) (15.9, 17.9)
(31.5, 6.8) **(7.2, 25.2)** (23.1, 17.7) (23.1, 10.0) (19.3, 23.7) **(17.9, 30.4)** (16.3, 22.0)
(19.0, 17.9) **(18.1, 26.0)** **(19.6, 18.9)** **(21.5, 20.2)** **(19.9, 25.3)** **(26.1, 17.1)** **(12.4, 19.0)** **(21.2, 16.2)** **(13.3, 26.3)** **(20.1, 15.4)** **(11.8, 28.4)** **(13.5, 17.0)** — so 08-14 is the only session where the
separation is effectively one player's alone, and yachi's +7.2 there is the outlier of his own
series, not a level he settled at; on 08-19 he is back to +23.05% against pinglamb's +17.70%, and
on 08-25 he sits at +23.14% against pinglamb's **+10.00%**, the second-narrowest of pinglamb's
eight after 08-09's 6.8. **09-03 ends that run at two**: yachi +19.3% against pinglamb's +23.7%,
so the wider of the two is pinglamb again; 09-10 (17.9 against 30.4) and 09-11 (16.3 against 22.0)
made it three consecutive sessions with pinglamb wider. **09-17 ends THAT run at three**: yachi
+19.0% against pinglamb's +17.9%. 09-18 goes back to pinglamb (18.1 against 26.0) and 09-19 to
yachi (19.6 against 18.9), so the count over
the fourteen was **seven each**; 10-03 goes to yachi (21.5 against 20.2, 1.3 points apart), so over the
fifteen it was **eight yachi, seven pinglamb**; 10-09 goes to pinglamb (19.9 against 25.3 [C003],
5.4 points apart, his third-widest of sixteen after 09-10's 30.4 and 09-18's 26.0 and a tenth past
08-14's 25.2), so over the sixteen it was **eight each**; 10-12 goes to yachi (26.1 against 17.1
[C003], 9.1 points apart, HIS second-widest of seventeen after 08-09's 31.5 and the third-widest of
the thirty-four player-sessions), so over the seventeen it was **nine yachi, eight pinglamb**;
10-20 goes to pinglamb (12.36 against 18.97 [C003], 6.6 points apart — and yachi's 12.36 is the
second-narrowest of his eighteen, after 08-14's 7.2, on a 30-round night), so over the eighteen it
was **nine each**; 10-22 goes to yachi (21.20 against 16.20 [C003], 5.0 points apart), so over the
nineteen it was **ten yachi, nine pinglamb**; 10-29 goes to pinglamb (13.33 against 26.27 [C003],
12.9 points apart — yachi's third-narrowest of twenty after 08-14's 7.2 and 10-20's 12.36, and
pinglamb's second-widest after 09-10's 30.4), so over the twenty it was **ten each**; 11-01 goes
to yachi (20.07 against 15.43 [C003], 4.6 points apart — pinglamb's third-narrowest of twenty-one
after 08-09's 6.8 and 08-25's 10.0), so over the twenty-one it was **eleven yachi, ten pinglamb**; 11-05 goes
to pinglamb (11.75 against 28.41 [C003], 16.7 points apart, the widest gap between the two players the
column holds after 08-09's 24.7 and 08-14's 18.0 — yachi's second-narrowest of twenty-two after 08-14's 7.2,
pinglamb's second-widest after 09-10's 30.4), so over the twenty-two it was **eleven each**; 11-17 goes to
pinglamb (13.50 against 16.99 [C003], 3.5 points apart — each player's fifth-narrowest of twenty-three, on the
corpus's smallest night, 24 rounds), so over the twenty-three it is **twelve pinglamb, eleven yachi** — re-derived
from the series above rather than carried.
The negative result reads exactly as it did at seven each.

**09-19's entry is the SECOND-closest pair the column has produced (0.62 points apart, behind
07-28's 0.11) and it is the one the corpus can least dismiss**, because it sits on 150 rounds
against 07-28's 64. A first draft of this sentence called it the closest and named 07-28's
(23.2, 23.1) as the previous closest in the same breath — 23.19 against 23.08 is 0.11 apart, so
the sentence contradicted its own example. That is 冇第二份's eighth class exactly: a superlative
standing next to the data that refutes it, in a paragraph whose series is printed three lines
above. Note what the corrected version does NOT license either: the column's two extremes are
24.7 points apart and belong to different players two sessions apart, so a near-tie at the
largest n is one more reading and not a convergence. Written as a count, never as a trend.

**Both counts in the sentence that stood here were wrong, and they are worth recording rather than
just fixing.** It read 「09-10 makes it three in a row … Three of ten with pinglamb wider」. At ten
sessions the run was TWO (08-25 has yachi wider, so 09-03 and 09-10 are the run) and the total was
FIVE of ten, not three — both readable straight off the series printed three lines above, which is
exactly why this is the 冇第二份 class rather than a typo: the series is right there, nothing
re-derives the counts from it, and a wrong count beside a right series reads like a summary of it.
The rule 「a marked fragment's neighbours move with it」 has a sibling here: **a count derived from
a list in the same paragraph must be re-derived from that list, not carried**.

Twelve of twenty-three with pinglamb wider (re-derived from the series above; this read 「Six of twelve」 for four sessions after it stopped being true) is not a pattern to act on either, and the run of three ENDING
immediately is the reason to say so out loud rather than the reason to act: the column's two
extremes belong to different players, and both runs the corpus has recorded (two, then three) were
written up as counts rather than trends and then ended on the next session.
**What IS a corpus record is pinglamb's 30.4 on 09-10**: his own high, past his
25.2 on 08-14, and the second-widest of the forty-six player-sessions behind yachi's 31.5 on
08-09 —
so the two extremes of this column belong to different players two sessions apart in the ordering,
which is the clearest statement available that it is a night's state and not a trait. Likewise his
won-round rate, which had sat in a .657–.674 band for five sessions and fell to .6032 on 08-14, is
.6803 on 08-19. Read the 08-14 figures in this block as that night's, not as a trajectory.
His ceiling on 08-14 sat nearer pinglamb's floor (+5.3%) than pinglamb's ceiling (−15.9%) [C004].

Three consequences:

- **The volume route failed a second time.** 415 more pieces, 206 less attack, over 4% of
  pinglamb's total [C005] — after 08-09's 382 for −271. ~~Two runs, two failures; 08-01's success
  is the outlier, not the rule.~~ **That reading is wrong and 08-19 is what falsifies it** — the
  route is not unreliable, it is *bounded*, and the bound is arithmetic. See below.
- **The topout column swung from one extreme to the other in one session.** 11 of 13 are yachi's
  [C006] — his worst — where 08-09 had all 4 on pinglamb and yachi none. A single night's death
  tally is not a trend, and 08-19 confirms it did not become one: **4:3, the most balanced split
  of any session**, at 10.0% of rounds — then 08-25 swings it back to **9:4 at 17.8%, the highest
  RATE of the eight** and yachi's second-worst tally. What made 08-14's worth acting on was that it
  moved *with*
  the piece surplus, i.e. there was a mechanism; what 08-19 showed is that acting on it moved the
  tally and **not the series**, which went 4:7 → 3:7. **08-25 is the third data point and it settles
  the column: this is a quantity that swings hard every session and predicts nothing.** The series
  below is rendered (this sentence read 「Twelve」, 「Eighteen」 and 「Twenty-three」 values as each
  hand count went stale); over the first twenty-three sessions it ran from 0:2 to 10:16 in raw
  tallies and 6.7% to 23.5% as a rate, a frozen record. Through
  twenty sessions the rate had no run of three consecutive moves in the same direction; **11-01
  makes the first** (10-20's 6.7 → 9.5 → 16.2 → 20.0, three rises), which is a claim about ORDER
  that the next session can extend or end and is recorded as a count, not a trend — **and 11-05 ends
  it at three** (20.0 → 11.9) — read a night's tally as
  that night's, and stop reading a trend into it. 09-03 sits one apart (3:4, [C006]) right after
  the highest rate — close, but NOT the flattest: 07-24's 4:4 is the corpus's only even split, and
  07-28 and 08-19 are one apart too. 09-10 is one apart as well (5:6, [C006]) and is the first
  session where **pinglamb** has the higher tally on a one-apart split. **10-12's 4:4 [C006] is the
  second even split**, after 07-24's, so 「the corpus's only even split」 above is a nine-session
  sentence, kept as written and true of the corpus it was written about.

  **ONE series, printed once** — this bullet carried two copies for a session, a stale ten-value
  one mid-paragraph and a live eleven-value one below it, which is the 冇第二份 class occurring
  inside a single bullet. It is RENDERED now (`pipeline/check_topout_series.py`, since 2026-12-23;
  it was typed by hand through 11-17 and then not updated for nine nights), over the
  <!--topout:sessions-->32<!--/topout:sessions--> sessions on disk in date order:
  y:p = <!--topout:tallies-->8:3 · 4:4 · 5:4 · 6:2 · 0:4 · 11:2 · 4:3 · 9:4 · 3:4 · 5:6 · 7:5 · 4:2 · 11:12 · 15:9 · 14:13 · 7:5 · 4:4 · 0:2 · 5:1 · 5:6 · 10:16 · 5:3 · 2:1 · 4:4 · 8:9 · 7:6 · 5:3 · 6:7 · 6:5 · 7:4 · 10:8 · 12:7<!--/topout:tallies-->, at
  <!--topout:rates-->13.9 · 16.0 · 14.1 · 15.1 · 8.0 · 15.5 · 10.0 · 17.8 · 15.2 · 16.9 · 23.5 · 12.2 · 18.1 · 16.0 · 18.5 · 11.8 · 14.5 · 6.7 · 9.5 · 16.2 · 20.0 · 11.9 · 12.5 · 18.2 · 20.7 · 18.1 · 12.9 · 17.3 · 18.0 · 20.0 · 15.4 · 19.6<!--/topout:rates-->% of
  rounds. **The ranks in the rest of this bullet are a frozen record of the first twenty-three
  sessions** (written as each landed; they are not re-ranked as nights land, which is the point of
  freezing them — read the rendered series above for the current values). **11-17's 2:1 at 12.5% (3 of 24 [C006]) is the eighth-lowest rate of the twenty-three**, after
  10-20's 6.7, 08-09's 8.0, 10-22's 9.5, 08-19's 10.0, 10-09's 11.8, 11-05's 11.9 and 09-17's 12.2; its 3 is the
  second-smallest session total after 10-20's 2, a session-length fact, and is no extreme as a rate. **11-05's 5:3 at 11.9% (8 of 67 [C006]) is the sixth-lowest rate of the twenty-two**, after
  10-20's 6.7, 08-09's 8.0, 10-22's 9.5, 08-19's 10.0 and 10-09's 11.8, and is no extreme of anything.
  **11-01's 10:16 at 20.0% (26 of 130 [C006]) is the second-highest rate of the twenty-one**,

  behind 09-11's 23.5, its 26 the second-largest session total after 10-03's 27, and **pinglamb's
  16 is the largest raw tally any player has recorded**, past yachi's 15 on 09-19 — the second raw
  record a long session has set in this column, and like 09-19's it is a session-length record
  first: 16 of 130 is 12.3% for pinglamb. **10-29's 5:6 at 16.2% (11 of 68 [C006]) is the third one-apart split with pinglamb on the
  higher side**, after 09-10's 5:6 and 09-18's 11:12, and sixth-highest of the twenty by rate (seventh of twenty-one). **10-22's 9.5% (6 of 63 [C006]) is the third-lowest rate of the nineteen**, after 10-20's
  6.7 and 08-09's 8.0; 5 of the 6 are yachi's.
  **10-20's 6.7% (2 of 30 [C006]) is the new LOWEST rate**, past 08-09's 8.0, and its 0:2 is the
  second night yachi topped out in no round, after 08-09's 0:4 — on 30 rounds, i.e. two topouts.
  Every rank below that names 「lowest」 moved by one place because of it.
  09-11's 23.5% is still the highest RATE of the eighteen, by 5.0 points over 10-03's 18.5,
  and **10-09's 11.8% (12 of 102 [C006]) was the THIRD-lowest at sixteen and seventeen** — after
  08-09's 8.0 and 08-19's 10.0 — which made **09-17's 12.2% the fourth-lowest** (fourth and fifth at
  eighteen, behind 10-20's 6.7); it was third through fifteen sessions, and
  the 「third」 that stood here is exactly the rank a new session moves without touching the session
  it names. 10-12's 14.5% (8 of 55) was seventh-lowest at seventeen and moved none of those ranks. (It read
  「second-LOWEST」 for two sessions before that and
  was wrong when written: the list refuting it was already in this bullet, which is 冇第二份's
  eighth class exactly — a rank taken over a list the reader is looking at.) Read the column
  exactly as this bullet has said
  for four sessions: the rate swings and the column predicts nothing, which is precisely why
  neither a corpus high nor a near-low in it is news.

  **09-18 is the second one-apart split with pinglamb on the higher side**, after 09-10's 5:6 —
  and at 18.1% it was the second-highest rate in the corpus (third since 10-03's 18.5), on a night
  the series was not close.
  Both facts are recorded and neither is read: a column that predicts nothing does not start
  predicting because its extremes land on interesting nights.

  **09-19 is the sharpest illustration this bullet has of why the RATE is what is printed.** Its
  15:9 is 24 topouts, and **15 is the largest raw tally any player has recorded**, past 08-14's
  eleven — but it is 15 of 150 rounds, i.e. 10.0% for yachi against 13.1% on 08-14, so the raw
  record and the rate disagree about which was the worse night for him. The session's own 16.0%
  ties 07-24 for mid-table and takes no extreme at all. A reader who took 「yachi's worst topout
  tally」 from the raw column would be reading a session-length record as a performance one, which
  is the same defect the shortfall table below turns out to have at corpus scale.

  **10-03's 14:13 is 27 topouts, the largest session total** (09-19 had 24, 11-01 has 26), and 13
  was pinglamb's largest tally until 11-01's 16 — both raw records of a 146-round night, and a one-apart split at a rate of 18.5%.
- **The night has three acts and the gap tracks them**: over 17% across matches 1-3, under 7%
  across 4-9, over 11% across 10-11 [C007] — and all four of yachi's match wins fall in the
  middle window [C001]. Per-match, m9 is the only one of eleven where his attack per piece beats
  pinglamb's [C019].

### 每粒攻擊點解爭 — where the APP gap comes from, and the two halves of it

**pinglamb's attack per piece is higher than yachi's in every session, and the gap is attack PER
LINE, not lines per piece.** Pooled: APP <!--app:app-->yachi 0.593 against pinglamb 0.648<!--/app:app-->, lines per piece <!--app:lpp-->yachi 0.546 against pinglamb 0.560<!--/app:lpp-->, attack
per line <!--app:apl-->yachi 1.084 against pinglamb 1.157<!--/app:apl-->. Every figure in this section is a marked fragment rendered by
`pipeline/check_app_decomposition.py` from `analysis/app_decomposition.py`, which rolls up each
session's `sim/attack-facts.json` (`pipeline/sim/emit-attack-facts.ts`) — paste from `--render`,
never type. Each session's report carries the same split for that night in 攻擊由邊度嚟, the
fourth quarantined section.

**What is anchored and what is not.** The engine re-runs every round and reads `res.rawGarbage`,
the attack BEFORE cancellation; it agrees with the replay's own counters in <!--app:anchor-->4722 of 4722 player-rounds for the attack total and 4722 of 4722 for the clear-type counts<!--/app:anchor-->
(the exception lists in `attack-facts.test.ts` are empty since 2026-10-31's clutch fix). So the clear-type COUNTS below are as good as
facts.json; attack per clear and the base/B2B/combo split are one engine's. **Do not use
`oracle-source.ts`'s `records[].attack` for this** — it is post-cancel; measured once on 2026-10-11 and not re-derived, it summed to about 80% of
the replay's total and made a T-spin Triple look worth 4.9 lines instead of 6.1.

**The same artefact counts T-spins into the garbage hole, and the round table prints them**
(since 2026-11-05, yachi: 「T spin 入插入垃圾加入 match/round metric」). A full T-spin (TSS, TSD,
TST; minis left out) whose lock cleared at least one garbage row filled that row's one hole, so
`per_round[].garbage_tspins` counts those per kind with the garbage rows they cleared, and
`per_match[].garbage_tspins` sums them. A third anchor, `anchor.garbage_cleared`, holds the engine's
per-round `res.garbageCleared` sum to the replay's own `garbage.cleared` (`GARBAGE_EXCEPTIONS` in
`attack-facts.test.ts`, empty when added). That licenses the round's TOTAL; which lock cleared a
garbage row is the engine's alone, so the 逐局全數據 column 「垃圾T」 and its per-match total in each
match head carry no badge and say 「模擬器數出嚟，未經證明」. `build_round_table` reads
`<report_dir>/../sim/attack-facts.json` and prints 「–」 without it (check_rounding's temp-dir copy).
Counts are the artefacts', never typed here.

The engine gap is <!--app:gap-->+5.55<!--/app:gap--> attack per 100 pieces, split two ways that each sum to it exactly:

* **by window** — <!--app:windows-->+2.46 from the first 21 locks and +3.10 after them<!--/app:windows-->.
* **by clear type (Kitagawa 1955)** — <!--app:kitagawa-->+3.52 of mix and +2.03 of value<!--/app:kitagawa-->: the MIX of clears (how many per piece of
  each type) and the VALUE of each clear (B2B, combo, Perfect Clear riding on it). The largest mix
  terms are <!--app:terms-->T-spin Doubles +3.29, T-spin Triples +2.71, quads -2.23, T-spin Singles -0.64<!--/app:terms-->.

**The two windows are two different mechanisms, and pooling hides one of them.** T-spin Triples
are an OPENER phenomenon: <!--app:tst-window-->2353 against 1483 inside the window and 100 against 90 after it<!--/app:tst-window-->. That is the repertoire split — pinglamb's Honey
Cup and Stray Cannon fire a Triple first, yachi's TKI-3 does not (see 六個具名定式). T-spin Doubles
run the OTHER way inside the window and the expected way after it: <!--app:tsd-window-->1728 against 2095 inside the window and 8470 against 7133 after it<!--/app:tsd-window-->. So
「pinglamb does more T-spin Doubles」 is a mid-game statement; in the opener yachi does more, and a
sentence that pools the two says the opposite of what happens in the first three bags.

It is a property of the pair rather than of a few nights: pinglamb's per-piece rate is the higher
in <!--app:signs-->T-spin Doubles in 29 of 32, T-spin Triples in 32 of 32, quads in 3 of 32<!--/app:signs-->, and the <!--app:jackknife-->283 single-match drops leave it between 5.50 and 5.61<!--/app:jackknife--> attack per 100 pieces. Two things it is not.
It is not who won — APP decides rounds and not nights (08-01, 10-09) — and it is not a mechanism
for WHY each player chose his openers; the data shows what they played, nothing more.

### 逐場排開就分得開 — the per-match APP gap separates the match winner, five times of twenty-three

**Order a session's matches by pinglamb's attack-per-piece advantage and, on five of the twenty-three
nights, the match winner falls out perfectly — though not on equal evidence; see the tiers below.** 08-19 was the first: yachi's three wins are the
three smallest gaps (−10.13, −0.98, +0.72), pinglamb's seven the seven largest (+11.53 … +40.67),
nothing between [C007]. 08-25 reproduces it: yachi's four wins are the four smallest (+3.47, +6.15,
+7.99, +8.21), pinglamb's five the five largest (+10.32 … +30.00), nothing between 8.21 and 10.32
[C007]. **No other session separates**, and that was checked over all ten rather than assumed —
07-22, 07-24, 07-28, 08-01, 08-14 all interleave, and 08-09 「separates」 only because yachi won no
match at all, which is not the same statement. **09-03 interleaves too**: yachi's single win (m3,
+6.61%) sits between pinglamb's m4 (+0.58%) and m2 (+7.98%), so the back-to-back run ended at two
and the count stays 2 of 9. **09-10 interleaves worse than any session in the corpus**: yachi won
m5 at +18.89% — the LARGEST per-match gap of its eight — and also m7 at −8.43%, the smallest, so
his wins are the two ends of the range with three of pinglamb's in between. The count stays 2 of
10. Neither session mints a C007 — a weakened claim that 「nearly」 separates would be fitting the
claim to the night.

**09-11 formally SEPARATES and still mints no C007, which is the sharpest case this rule has had.**
yachi won exactly one match (m5) and its gap, +0.21%, is the smallest of the seven; pinglamb's six
run +5.57% to +19.57% with nothing between. By the letter of 08-19's and 08-25's claim that is a
third separating session. It is not, because the EVIDENCE is a different order of magnitude, and
that is countable rather than a matter of taste: with k wins among m matches, a random assignment
puts all k at the bottom with probability 1/C(m,k) — **1/120 for 08-19's 3 of 10, 1/126 for
08-25's 4 of 9, and 1/7 here.** A pattern that arises by chance one night in seven is not a
reproduction of one that arises one night in 120. So 09-11 is filed with 08-09 as the degenerate
case — 08-09 「separated」 on zero wins, this one on one — and **the count stays 2 of 11.**

Two things this case adds to the rule. **The degenerate class is not just 「won no match」**: it is
「won too few matches for the ordering to be able to fail」, and the boundary is a probability, not
a win count. And **a session can satisfy the stated criterion while supplying almost no evidence
for it**, which is the general form of the trap — a criterion written when every instance happened
to be well-powered does not carry its power with it. The report for 09-11 states the 1-in-7 in its
own prose rather than leaving it here.

**09-17 separates, mints a C007, and lands BETWEEN the two classes the rule had — which is where
the probability boundary earns its keep.** yachi's two wins are the two smallest gaps (m2 +3.90%,
m3 +13.47%), pinglamb's five the five largest (+16.91% … +44.36%), nothing between 13.47 and 16.91.
Two wins among seven fall this way by chance with probability 1/C(7,2) = **1 in 21**. That is not
1 in 120, and it is not 09-11's 1 in 7 either: the ordering had twenty ways to fail and took none
of them, so it is not degenerate, and the claim is minted. **The count becomes 3 of 12 and the
three are NOT equally powered** — 1/120, 1/126 and 1/21, so this one is about six times weaker than
either of the others. Any sentence that says 「it separated again」 without the 1-in-21 beside it is
the provenance mistake this file's 冇第二份 section is about, and the report for 09-17 states the
figure in its own prose exactly as 09-11's states its 1-in-7.

What makes 09-17's separation substantive rather than merely ordinal is the spread it sits in: the
gaps run +3.90% to +44.36%, and the void the cut falls into is 3.4 points wide. **m7's +44.36% is
the largest per-match gap in the corpus**, past 08-19's +40.67%.

So the rule now has three tiers rather than two, and the tiers are probabilities: well-powered
(08-19, 08-25), intermediate (09-17), degenerate (08-09, 09-11). A fourth instance is filed by
computing 1/C(m,k) first and reading its size second — never by counting wins.

**09-19 is the strongest test the rule has had and it interleaves outright.** Twenty matches and
five yachi wins is 1/C(20,5) = 1 in 15 504 by chance — an order of magnitude more powered than
08-25's 1 in 126 — so this is the session where a separation would have meant most, and there is
nothing close to one. yachi's five wins sit at −6.19%, −5.24%, +8.07%, +10.96% and +14.89%;
pinglamb's fifteen run +2.43% to +24.36%. **Three of yachi's five are above six of pinglamb's**,
so no cut exists anywhere. No C007 is minted and the id is left empty, following 09-10 and 09-11.
The count stays **3 of 13**.

**09-18 is the second-strongest test and it also interleaves.** Eighteen matches and seven yachi
wins is 1/C(18,7) = **1 in 31 824**, i.e. more powered than every earlier session except 09-19
and twice as powered as 09-19 itself on this measure. yachi's seven wins run −18.26%, −11.41%,
−5.00%, −3.89%, −2.06%, +0.81% and +8.39%; pinglamb's eleven run −2.72% to +26.81%. The single
value that breaks it is **pinglamb's m17 at −2.72%, which sits inside yachi's band**, so no cut
exists — one match away from a separation worth 1 in 31 824, which was the closest the corpus had
come to a well-powered instance until 10-03. No C007 is minted. The count stays **3 of 14**.

**10-03 separates, mints a C007, and is the best-powered separation the corpus has.** yachi's
six wins are the six smallest gaps (m3 −9.36%, m8 −7.80%, m16 −7.59%, m4 −6.38%, m18 −4.08%,
m12 +3.25%), pinglamb's fourteen run +6.65% (m15) to +20.63% (m5), nothing between 3.25 and 6.65.
Six wins among twenty fall that way by chance with probability 1/C(20,6) = **1 in 38 760** — more
powered than 09-18's 1 in 31 824 and 09-19's 1 in 15 504, both of which interleaved, and about three
hundred times 08-19's 1 in 120. **The count becomes 4 of 15.** So the earlier reading — that the
best-powered sessions interleave, so the phenomenon does not turn up when there is enough data to
see it — held for two sessions and is now one-and-one against the best-powered three: 10-03
separates, 09-18 and 09-19 do not. Read 「four of fifteen」 as 08-19, 08-25, 09-17 and 10-03 at
1 in 120, 1 in 126, 1 in 21 and 1 in 38 760, i.e. four observations of very unequal weight.

**10-09 interleaves, and from both ends at once.** Five yachi wins among twelve is 1/C(12,5) =
**1 in 792** by chance, so a separation would have been the second-best-powered after 10-03's. The
gaps run +1.94% (m10) to +27.95% (m2), and the two ends of yachi's band are the failure: **m10, the
SMALLEST gap of the night, is a pinglamb win**, and **m4, the second-largest at +22.66%, is a yachi
win**. yachi's other four wins (m5 +2.41, m12 +2.85, m7 +6.66, m8 +9.59) do sit at the bottom, so
the ordering is two matches from a clean cut rather than nowhere near one — which is the
description to give, not 「nearly separates」. No C007 is minted and the id is left empty,
following 09-10, 09-11 and 09-19. **The count stays 4 of 16.**

**10-12 separates, mints a C007, and lands in the intermediate tier beside 09-17.** yachi's three
wins are the three smallest gaps (m3 −28.01%, m7 +3.13%, m2 +4.54%), pinglamb's five the five
largest (m5 +11.97% … m1 +30.99%), nothing between 4.54 and 11.97 [C007]. Three wins among eight
fall that way by chance with probability 1/C(8,3) = **1 in 56** — under half of 08-19's 1 in 120
and about two and a half times 09-17's 1 in 21, so it is filed with 09-17 and not with the
well-powered three. **The count becomes 5 of 17.** The void the cut falls into is 7.4 points wide,
the widest after 08-19's 10.8, and its bottom end holds a corpus extreme: **m3's −28.01% is the
largest per-match lead yachi has had**, past 09-18 m4's −18.26%, and the one match of the eight in
which he leads at all [C020]. So the tiers now read: well-powered (08-19, 08-25, 10-03),
intermediate (09-17, 10-12), degenerate (08-09, 09-11) — five separations at 1 in 120, 126, 21,
38 760 and 56, which is five observations of very unequal weight and not a rate.

**10-20 interleaves, and could not have said much if it had not.** Two yachi wins among four
matches is 1/C(4,2) = **1 in 6** by chance — below 09-11's 1 in 7, so a separation would have been
filed as degenerate before it was read. It does not separate anyway: yachi won m2 (−7.37%) and m1
(+10.52%), pinglamb m4 (+8.28%) and m3 (+11.20%), so pinglamb's m4 sits inside yachi's band. No
C007 is minted and the id is left empty, following 09-10, 09-11, 09-19 and 10-09. **The count stays
5 of 18.**

**10-22 interleaves by one match.** Three yachi wins among nine is 1/C(9,3) = **1 in 84** by chance.
His wins are m8 (+7.97%), m1 (+13.61%) and m6 (+18.03%); pinglamb's six run +17.28% (m7) to +31.50%
(m5), so m7 sits inside yachi's band, 0.75 points below m6. No C007 is minted. **The count stays 5
of 19.**

**10-29 interleaves too.** Three yachi wins among nine is again **1 in 84** by chance. His wins are
m4 (+1.05%), m8 (+2.83%) and m7 (+8.07%); pinglamb's six run +4.23% (m3) to +32.15% (m2), so m3 sits
inside yachi's band. No C007 is minted. **The count stays 5 of 20.**

**11-01 interleaves by one match, at 09-18's power.** Seven yachi wins among eighteen is
1/C(18,7) = **1 in 31 824** by chance, the same draw as 09-18's, so a separation would have tied
the second-best-powered instance. His wins run m3 (−8.89%), m18 (−4.20%), m17 (−2.58%), m4
(−1.48%), m2 (+2.90%), m5 (+4.09%) and m14 (+11.57%); pinglamb's m7 at +11.52% sits 0.05 points
inside yachi's band, under m14, and every other pinglamb win sits above it. That is the closest
miss the corpus has had — one match by five hundredths of a point — and it is still a miss: no
C007 is minted. **The count stays 5 of 21.**

**11-05 interleaves, and widely.** Two yachi wins among the eight replayed matches is 1/C(8,2) =
**1 in 28** by chance. His wins are m7 (−0.17%, the smallest gap of the night and the one match in
which his APP is the higher [C019]) and m4 (+7.66%); pinglamb's six run +3.31% (m5) to +13.40% (m8),
and five of them (m5, m1, m3, m2 and m6) sit inside yachi's band, so no cut exists. No C007 is
minted. **The count stays 5 of 22.** (The video-read ninth match is in no ordering; it has no
attack-per-piece figure to place.)

**11-17 is 08-09's degenerate case again: yachi won no match.** pinglamb's gaps run +2.27% (m3), +12.16% (m2) and
+25.73% (m1) [C014], all three his, so there is no win of yachi's for the ordering to place and it cannot fail; no
C007 is minted. **The count stays 5 of 23.**

Three things this must not be turned into, each of which is a sentence someone will write next:

- **It is not a sign test.** On 08-25 pinglamb's attack per piece is higher in *every one of the
  nine matches*, yachi's four wins included, so 「yachi won the matches where his attack per piece
  was higher」 is false nine times over. 08-19's version had one match on the wrong side of zero; at
  twelve sessions the safe wording is that what separates is the SIZE of the gap, never who leads —
  and 09-10 shows even 「who leads」 is not fixed.
  09-03 says the same thing from the failing side: pinglamb leads APP in all six matches there
  too, and the winner does *not* fall out. **09-10 removes even the premise**: yachi leads attack
  per piece outright in m1 (−1.49%) and m7 (−8.43%), so 「pinglamb leads every match」 is not a
  corpus regularity either — **measured, it holds in 11 of the 23** (07-22, 07-28, 08-14, 08-19,
  09-10, 09-18, 09-19, 10-03, 10-12, 10-20, 11-01 and 11-05 each have at least one match yachi leads; 10-09 is the
  eighth where it holds, 10-12 the ninth where it fails, 10-20 the tenth, 10-22 the ninth where it holds, 10-29 the tenth,
  11-01 the eleventh where it fails, 11-05 the twelfth and 11-17 the eleventh where it holds). This sentence published 「it held in
  eight of ten sessions and this is one of the two where it does not」 until 2026-09-12, and that
  was wrong at ten as well as at eleven: the true ten-session count was five of ten. Nobody had
  measured it — the 09-10 paragraph beside it names two matches, and 「the two where it does not」
  was read off that one session rather than off the corpus. Same sub-class as the separation
  series' miscounts (冇第二份's eighth instance), with the list one section away instead of three
  lines up. 09-11 and 09-17 are both among the seven where it holds: pinglamb leads all seven
  matches in each. 09-17 is therefore the same shape as 08-25 on this point — he leads every
  match and still loses two of them. **09-19 and 09-18 are both among the seven where it does
  not**: 09-19 has yachi leading in m3 (−6.19%) and m16 (−5.24%), two of the five matches he won,
  and 09-18 has him leading in six of eighteen (m4, m11, m14, m15, m16 and m17). Note that the
  count stayed at seven-of-N while N grew, so the SHARE moved 58% → 54% → 50% → **46%** without
  anyone writing a new number — re-derive it from the list in this bullet, never carry it. 10-03
  is the eighth where it fails: yachi leads in m3, m4, m8, m16 and m18, five of his six wins, and
  the APP leader won 19 of the 20 matches [C031] — the exception is m12, which yachi won 5-3 while
  pinglamb led by +3.25%. So on 10-03 the sign nearly decides and the size decides exactly.
  **10-09 is the eighth where it HOLDS** — pinglamb's APP is higher in all twelve matches [C023],
  m4 (a yachi win) by over 22% and m10 (a pinglamb win) by under 2% — so the share goes back up to
  **50%**, and 10-09 is 08-25's and 09-17's shape: he leads every match and loses five of them. What
  decides 10-09's matches is not the sign of the APP gap but the attack TOTAL: the player with more
  attack won 10 of the 12 [C024], the exceptions being m6 and m10, two pinglamb wins in which yachi
  out-attacked him on volume. **10-12 is the ninth where it FAILS** — yachi leads only m3, by the
  corpus's largest margin [C020] — so the share falls to **47%** (8 of 17). There the attack total
  decides every match [C019], as it does on 08-19, 09-03, 09-11 and 09-17: in m2 and m7 pinglamb
  had the higher APP and yachi still won both on volume — volume beating the APP sign twice, where
  10-09's two C024 exceptions were the APP sign beating volume twice. **10-20 is the tenth where it
  FAILS** — yachi leads m2 [C016] — so the share falls to **44%** (8 of 18), and the attack total
  decides all four matches again [C015], m1 included, which yachi won on volume against a pinglamb
  APP 10.52% higher. **10-22 is the ninth where it HOLDS** — pinglamb's APP is higher in all nine
  matches [C020] — so the share goes back up to **47%** (9 of 19), and the attack total decides 7 of
  the 9 [C021], the exceptions m1 and m6, two yachi wins against more pinglamb attack. **10-29 is
  the tenth where it HOLDS** — pinglamb's APP is higher in all nine matches [C020] — so the share is
  **50%** (10 of 20), and the attack total decides 7 of the 9 again [C021], the exceptions m3
  (pinglamb won with less attack) and m7 (yachi won with less). **11-01 is the eleventh where it
  FAILS** — yachi leads m3, m4, m17 and m18, all four his wins [C029] — so the share falls to
  **48%** (10 of 21), and the attack total decides 17 of the 18 [C030], the exception m5, which
  yachi won 5-3 with 469 lines against 474. So on 11-01 the sign of the APP gap picks four of
  yachi's seven wins, volume carries m2 and m14, and m5 is won on neither. **11-05 is the twelfth
  where it FAILS** — yachi leads m7, one of his two wins [C019] — so the share falls to **45%** (10 of
  22), and the attack total decides 7 of the 8 replayed matches [C020], the exception m2, which
  pinglamb won 5-4 with one line less; yachi's other win, m4, is volume against a higher pinglamb APP.
  **11-17 is the eleventh where it HOLDS** — pinglamb's APP is higher in all three matches [C014] — so the share
  goes back up to **48%** (11 of 23), and the attack total decides 2 of the 3 [C015], the exception m3, which
  pinglamb won 5-3 with 7 lines less.
- **The cut point is not a constant, and the third instance widens the spread rather than
  narrowing it.** 08-19's separation falls between +0.72% and +11.53%, 08-25's between +8.21% and
  +10.32%, **09-17's between +13.47% and +16.91%**. There is no corpus-wide threshold: 08-25's
  whole yachi-win band sits *above* 08-19's whole pinglamb-win floor, and 09-17's cut sits above
  both sessions' cuts entirely. A reader who takes 「under 9%」 from one C007 and applies it to
  another session is reading a within-night ordering as a rule. **10-03's cut falls between +3.25%
  and +6.65%**, inside 08-19's void and below 08-25's and 09-17's, so no single threshold separates
  all four. (10-09 has no cut to add: it interleaves.) **10-12's falls between +4.54% and +11.97%**,
  inside 08-19's void again and straddling 10-03's whole cut, so no single threshold separates all
  five either.
- **Five of twenty-three is not a law, and they are not one kind of evidence.** It is a reproduction,

  which is worth more than one instance and much less than a finding — and the third instance is
  six times weaker than the first two, so 「three of twelve」 read as three equal observations
  overstates it. It happened twice, back to back, on 08-19 and
  08-25, and an earlier revision of this bullet said a third session interleaving would refute
  nothing because the six earlier ones already did. 09-03 was that third session and 09-10 is the
  fourth — the statement stands as written both times, but note what it costs: the honest count is
  now 2 of 11 with the two adjacent in the MIDDLE of the corpus and three sessions since that do
  not reproduce it (09-03 and 09-10 interleave, 09-11 separates only degenerately), so 「the two
  most recent sessions」 is not available as a reason to expect the next one, and neither is
  「it separates more often than not」.

### 個 shortfall 先係話事嗰個 — the volume route is bounded, not unreliable

08-19 ran the route a third time: **+312 pieces, −236 lines of attack** (−6.13% of pinglamb's
total), −61 639 in-game score, +100 lines. 08-25 ran it a fourth: **+645 pieces, −176 lines**
(−3.42%), −85 057 in-game score, +382 lines. 09-03 ran it a fifth: **+207 pieces, −120 lines**
(−4.38%), −52 878 in-game score, +70 lines. 09-10 ran it a sixth: **+276 pieces, −47 lines**
(−1.41%), −35 607 in-game score, +123 lines. 09-11 ran it a seventh: **+110 pieces, −309 lines**
(−9.15%), −100 950 in-game score, +98 lines. 09-17 ran it an eighth: **+455 pieces, −250 lines**
(−8.38%), −67 450 in-game score, +247 lines. 09-18 ran it a ninth: **+426 pieces, −352 lines**
(−4.80%), −139 437 in-game score, +281 lines. 09-19 ran it a tenth: **+714 pieces, −476 lines**
(−5.36%), −117 513 in-game score, +142 lines. 10-03 ran it an eleventh: **+328 pieces, −395 lines**
(−4.53%), −101 470 in-game score, +103 lines [C005] — the second-smallest surplus in the corpus as
a rate (2.38%, after 09-11's 2.13%). Eleven consecutive failures on the letter, and 08-01's success
was 1 of 12 — which is exactly where this stops being a story about volume being unreliable.
**10-09 ran it a twelfth and the route MORE than covered the gap: +1064 pieces, +58 lines**
（留一局：抽走 m7r8，數字變 +23 行，即係郁 35 行）
**(+1.00%), +85 519 in-game score, +318 lines** [C005][G074] — the largest surplus the corpus holds
as a count (past 09-19's 714) and as a rate (12.64% [C009], past 09-17's 10.05%), the first session
since 07-22 where yachi's attack total is the higher, and the first of sixteen where his score
total is (10-20 is the second, of eighteen). The annotation is the session's own leave-one-out: the SIGN survives losing any one round
and the SIZE does not — m7r8, the night's longest round (about 217 s), carries 35 of the 58. So the
honest sentence is 「the route bought the gap back and a little more」, not 「yachi out-attacked him by
58」. It was 2 of 13 runs, and the series was still lost 5:7, because attack totals are not what
decides a match on this night either: see C024 under the per-match section. **10-12 ran it a
thirteenth and it failed again: +468 pieces, −102 lines** (−3.15% [C005]), −4 859 in-game score,
+208 lines — a 9.92% surplus [C009], the third-largest as a rate after 10-09's and 09-17's, against
a 13.50% gap [C004], the third-largest session gap after 09-17's and 08-09's. 2 of 14 runs now. And
the night the route lost on aggregate is a night it won two matches outright: the attack total
decided all eight [C019], m2 and m7 included, where yachi's volume beat a higher pinglamb APP.
**10-20 ran it a fourteenth and the route covered the gap with room to spare: +323 pieces, +80
lines** (+4.16% [C005]), +27 416 in-game score [G059], +33 lines — an 11.18% surplus [C009] against
a 6.73% gap [C004], the narrowest session gap since 09-10's. 3 of 15 runs now, and the series was
drawn: 2:2 in matches and 15:15 in rounds. The attack total decided all four matches
[C015]. **10-22 ran it a fifteenth and it failed by the largest shortfall the corpus holds: +573
pieces, −349 lines** (−8.79% [C005]), −113 511 in-game score [G068], +292 lines — a 9.99% surplus
[C009] against a 20.59% gap [C004], the largest session gap the corpus holds (past 09-17's
20.11%). 3 of 16 runs now; the attack total decided 7 of the 9 matches [C021]. **10-29 ran it a
sixteenth and it failed again: +417 pieces, −124 lines** (−3.39% [C005]) — a
7.29% surplus [C009] against an 11.06% gap [C004], a shortfall of 3.77 pp. 3 of 17 runs now; the attack
total decided 7 of the 9 matches [C021], the exceptions m3 (pinglamb won with less) and m7 (yachi
won with less). **11-01 ran it a seventeenth and it failed by a small shortfall: +1038 pieces, −138
lines** (−1.77% [C005]), −13 063 in-game score, +467 lines — an 8.76% surplus [C009], the
second-largest as a count after 10-09's 1064, against a 10.73% gap [C004], a shortfall of 1.97 pp.
3 of 18 runs now; the attack total decided 17 of the 18 matches [C030], the exception m5, which
yachi won with less. **11-05 ran it an eighteenth and it failed by the smallest positive shortfall
the corpus holds: +392 pieces, −18 lines** (−0.42% [C005]), +8 825 in-game score [G067], ±0 lines
cleared — a 5.69% surplus [C009] against a 6.14% gap [C004], a shortfall of 0.45 pp. 3 of 19 runs
now; yachi's score total is the higher for the third time (after 10-09 and 10-20) on a night the
route did not cover the gap, because score is not attack. The attack total decided 7 of the 8
replayed matches [C020], the exception m2, which pinglamb won with one line less.
**11-17 ran it a nineteenth and it failed: +71 pieces, −97 lines** (−6.68% [C005]), −16 881 in-game score,
−42 lines cleared — a 3.08% surplus [C009], the smallest the corpus holds as a count (past 09-11's 110),
against a 10.46% gap [C004], a shortfall of 7.38 pp. 3 of 20 runs now; it is also the first session in
which yachi's piece surplus came with FEWER lines cleared, so the route did not even buy lines. The
attack total decided 2 of the 3 matches [C015], the exception m3, which pinglamb won with 7 lines less.
09-10's is
the smallest failure in the corpus by a factor of two and 09-11's is the largest as a RATE; the two
are adjacent sessions and the reason is arithmetic, not effort: see below. (09-18's −139 437 is the
largest in-game score difference the corpus holds, past 09-11's −100 950 — worth one clause because
that column is a sum over the session and this is one of the three longest, which is the same
confound the y-axis below turned out to have.)

A piece surplus buys back an APP gap of **exactly** `100·(surplus_pieces/other_pieces − 1)`
percentage points. That is the whole of what volume can do, and it is arithmetic rather than a
tendency. Subtract it from the session's APP gap and the remainder — the **shortfall** —
rank-orders the attack difference across the twenty-three sessions:

| shortfall (pp) | **−4.45** | **−1.12** | −0.67 | **+0.45** | +0.50 | +1.00 | +1.51 | **+1.97** | +2.66 | **+3.58** | **+3.77** | +3.82 | +4.61 | +4.79 | **+4.86** | +5.22 | +5.96 | +6.89 | **+7.38** | *+10.03* | *+10.06* | *+10.28* | ***+10.60*** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| yachi's attack − pinglamb's, as % of pinglamb's total | **+4.16** | **+1.00** | +0.63 | **−0.42** | −0.46 | −0.93 | −1.41 | **−1.77** | −2.42 | **−3.15** | **−3.39** | −3.42 | −4.19 | −4.38 | **−4.53** | −4.80 | −5.36 | −6.13 | **−6.68** | *−8.50* | *−8.38* | *−9.15* | ***−8.79*** |
| the same, in raw lines | **+80** | **+58** | +28 | **−18** | −15 | −32 | −47 | **−138** | −72 | **−102** | **−124** | −176 | −206 | **−120** | **−395** | **−352** | **−476** | **−236** | **−97** | −271 | −250 | −309 | **−349** |
| session | **10-20** | **10-09** | 07-22 | **11-05** | 07-28 | 08-01 | 09-10 | **11-01** | 07-24 | **10-12** | **10-29** | 08-25 | 08-14 | 09-03 | **10-03** | **09-18** | **09-19** | 08-19 | **11-17** | *08-09* | *09-17* | *09-11* | ***10-22*** |

**THE Y-AXIS CHANGED ON 2026-09-19, AND THAT IS THIS SESSION'S FINDING.** Every earlier revision
of this table ranked the RAW LINE COUNT. The x-axis is a rate and the y-axis was a sum over the
session, so the y grew with session length at fixed per-piece shortfall — and twelve sessions of
46 to 84 rounds, all within a factor of 1.8 of each other, could not tell the two apart. 09-19 is
150 rounds: 1.79x the largest at the time, 3.26x the smallest. It breaks the raw version and lands
exactly in its slot on the rate version. Measured both ways over the same points:

| y-axis | ρ at 12 | ρ at 13 | ρ at 14 | ρ at 15 | ρ at 16 | ρ at 17 | ρ at 18 | ρ at 19 | ρ at 20 | ρ at 21 | ρ at 22 | ρ at 23 | discordant pairs at 9 / 10 / 11 / 12 / 13 / 14 / 15 / 16 / 17 / 18 / 19 / 20 / 21 / 22 / 23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| raw lines | 0.9720 | 0.9231 | 0.8769 | 0.8321 | 0.8618 | 0.8849 | 0.9030 | 0.8860 | 0.8978 | 0.8962 | 0.9086 | **0.8528** | 2 · 2 · 2 · 3 · 7 · 11 · 16 · 16 · 16 · 16 · 19 · 20 · 24 · 25 · **35** |
| % of pinglamb's attack | 0.9930 | 0.9945 | 0.9956 | 0.9964 | 0.9970 | 0.9975 | 0.9979 | 0.9964 | 0.9969 | 0.9974 | 0.9977 | **0.9980** | 0 · 0 · 0 · 1 · 1 · 1 · 1 · 1 · 1 · 1 · 2 · 2 · 2 · 2 · **2** |

(The sixteen-session ρ's are 0.99706 and 0.86176, the seventeen-session ones 0.99754 and 0.88480,
the eighteen-session ones 0.99793 and 0.90299, the nineteen-session ones 0.996491 and 0.885965,
the twenty-session ones 0.996992 and 0.897744, the twenty-one-session ones 0.997403 and 0.896104,
the twenty-two-session ones 0.997741 and 0.908526, the twenty-three-session ones 0.998024 and 0.852767;
in both columns the rate axis's is floored and the raw axis's
ceiled, because the argument needs the first large and the second small — the per-claim rounding
rule this file states for the R statistics, applied here. **The earlier columns were NOT rounded
that way and are left as published**: they are round-half-up, so the row mixes conventions. On the
rate row it makes no difference (every earlier cell floors to the digits shown), but on the raw row
three of the four earlier cells would move under ceil — the exact values are 0.972028, 0.923077,
0.876923 and 0.832143, i.e. 0.9721 / 0.9231 / 0.8770 / 0.8322 ceiled — and the prose below quotes
the round-half digits, so they are kept rather than silently re-rounded. A first version of this
note said every earlier column 「lands on the same four digits either way」, which was false for the
raw row.)

**2026-09-18 IS THE OUT-OF-SAMPLE TEST THAT CORRECTION COULD NOT OTHERWISE HAVE HAD, and it
confirms it a second time.** The axis was changed on the evidence of one long session; the obvious
objection is that one point cannot establish which of two axes is right, and the only answer is
another long session. 09-18 is 127 rounds — the second-longest at the time — and it moves the two axes in
OPPOSITE directions again: the rate axis improves (0.9945 → 0.9956, still one discordant pair)
while the raw axis degrades further (0.9231 → 0.8769, seven discordant pairs to eleven). A
correction that keeps being confirmed by each new large session, on data collected after it was
made, is in a different position from one argued from the session that motivated it.

**2026-10-03 is the third long session, and it confirms the correction a third time.** At 146
rounds its shortfall is 4.86 pp (a 328-piece surplus buying 2.38 pp against C004's 7.24 pp gap
[C005][C009]), between 09-03's 4.79 and 09-18's 5.22. On the rate axis it lands in its slot,
−4.53% between −4.38% and −4.80%, and ρ improves again (0.9956 → 0.9964, still one discordant
pair). On the raw axis its −395 lines outranks 09-18's −352 and four sessions with larger
shortfalls (08-09, 08-19, 09-11, 09-17), five new discordant pairs, and ρ falls to 0.8321.

**2026-10-09 is the first point added at an END of the ordering since 09-11, and it is the first
session since 09-19 to move the raw axis UP.** Its shortfall is **−1.12 pp** — a 1064-piece surplus
buying 12.64 pp against C004's 11.52 pp gap [C004][C005][C009] — the first negative shortfall since
07-22's −0.67 and the new low. The ordering therefore predicts the largest attack difference in
yachi's favour the corpus holds, past 07-22's +0.63%, and it measures **+1.00%**: in its slot on the
rate axis, and in its slot on the raw axis too, because +58 lines is also the largest raw figure in
yachi's favour. So neither axis gains a discordant pair (one and sixteen, unchanged), the rate ρ
creeps up (0.9964 → 0.9970) and the raw ρ improves after three successive falls
(0.8321 → 0.8618). **That is not evidence for the raw axis**: a point at the end of the ordering
that is extreme on both axes is concordant with everything under any monotone y, which is the
same weakness 09-11's end-point test was written up with. The raw axis's 16 discordant pairs are
untouched, and they are the measurement. And the +1.00% itself rests on one round's size — see
the annotation in the paragraph above the table.

**2026-10-12 is an INTERIOR point bracketed on both sides, and it lands on both axes.** Its
shortfall is **3.58 pp** — a 468-piece surplus buying 9.92 pp against C004's 13.50 pp gap
[C004][C005][C009] — between 07-24's 2.66 and 08-25's 3.82, so the ordering predicts an attack
difference between −2.42% and −3.42%, and it measures **−3.15%**. That is the stronger kind of
test, the kind 09-10's and 09-18's were. On the raw axis it predicts between −72 and −176 lines and
measures −102, in its slot too, so neither axis gains a discordant pair (one and sixteen,
unchanged), the rate ρ creeps up again (0.9970 → 0.9975) and the raw ρ rises a second time
(0.8618 → 0.8849). **The raw axis's rise is again not evidence for it**: 10-12 is 55 rounds, inside
the 46-84 band of the twelve sessions that could not tell the axes apart, so its raw deficit is
on the same scale as its neighbours' and it could not have broken the raw ordering the way the
long sessions did. Adding a point that cannot discriminate raises a rank correlation that is
dominated by its existing sixteen discordant pairs; the pairs are the measurement, and they are
the same sixteen.

**2026-10-20 is a point at the far END of the ordering again, and it is the weakest test the
table has had.** Its shortfall is **−4.45 pp** — a 323-piece surplus buying 11.18 pp against
C004's 6.73 pp gap [C004][C005][C009] — the new low by more than three points, past 10-09's −1.12.
The ordering therefore predicts the largest attack difference in yachi's favour the corpus holds,
and it measures **+4.16%** (+80 lines): extreme on both axes, so concordant with everything under
any monotone y, and neither axis gains a discordant pair (one and sixteen, unchanged). The rate ρ
creeps up (0.9975 → 0.9979) and the raw ρ rises a third time (0.8849 → 0.9030), which is exactly
the 10-09 weakness written above, at a larger size: an end point cannot discriminate, and 10-20 is
also the corpus's shortest night (30 rounds), so its raw figure could not have broken the raw
ordering either. Read +4.16% as a reading on 30 rounds, not as the route's best night.

**2026-10-22 is a point at the far OTHER end, and it is the first point since the axis changed to
add a discordant pair on the rate axis.** Its shortfall is **10.60 pp** — a 573-piece surplus
buying 9.99 pp against C004's 20.59 pp gap [C004][C005][C009] — the new high, past 09-11's 10.28.
The ordering therefore predicts the largest attack deficit the corpus holds, past 09-11's −9.15%,
and it measures **−8.79%**: between 08-09's −8.50% and 09-11's −9.15%, so it swaps with 09-11.
That is the rate axis's second discordant pair, and it is NOT the 08-09 / 09-17 kind: the two
sessions are 0.32 pp apart on the x-axis, about ten times that pair's 0.03. All four sessions
from 08-09 to 10-22 sit within 0.6 pp of each other at 10.03-10.60, the one stretch of the table
where neighbours are that close. On the raw axis −349 lines outranks 08-09's −271, 09-17's −250 and 09-11's
−309 but not 09-19's −476 or 10-03's −395, three new discordant pairs (sixteen to nineteen). So the
rate ρ falls for the first time since the change (0.9979 → 0.9964) and the raw ρ falls too
(0.9030 → 0.8860). Both are hand-measured by the same probe that reproduces the eighteen-session
row exactly; nothing committed re-derives either. Read the swap as a limit of resolution at the
top of the table, not as the ordering breaking: one pair at 0.32 pp is a weaker failure than
09-03's two places at 2.1 pp would have been, and that one was an axis error.

**2026-10-29 is an INTERIOR point bracketed on both sides, and it lands on the rate axis.** Its
shortfall is **3.77 pp** — a 417-piece surplus buying 7.29 pp against C004's 11.06 pp gap
[C004][C005][C009] — between 10-12's 3.58 and 08-25's 3.82, so the ordering predicts an attack
difference between −3.15% and −3.42%, and it measures **−3.39%**: in its slot, the kind of test
10-12's and 09-18's were. No rate-axis pair is added (two, unchanged) and the rate ρ rises
(0.9964 → 0.9969). On the raw axis it predicts between −102 and −176 lines and measures −124, inside
that band, but −124 outranks 09-03's −120 against a larger 09-03 shortfall (4.79), so the raw axis
gains one discordant pair (nineteen to twenty) while its ρ rises (0.8860 → 0.8978) — a 68-round
session beside the 46-round one, which is the session-length confound again at its smallest. Both
ρ's are hand-measured by a probe that reproduces the nineteen-session row exactly; nothing
committed re-derives either.

**2026-11-01 is an interior point too, and it is the long-session confound at the largest size
since 09-19.** Its shortfall is **1.97 pp** — a 1038-piece surplus buying 8.76 pp against C004's
10.73 pp gap [C004][C005][C009] — between 09-10's 1.51 and 07-24's 2.66, so the ordering predicts
an attack difference between −1.41% and −2.42%, and it measures **−1.77%**: in its slot on the rate
axis, bracketed on both sides. No rate-axis pair is added (two, unchanged) and the rate ρ rises
(0.9969 → 0.9974). On the raw axis it predicts between −47 and −72 lines and measures **−138**,
outside that band: a 130-round night's raw deficit outranks 07-24's −72, 09-03's −120, 10-12's −102
and 10-29's −124, all four sessions with larger shortfalls, so the raw axis gains FOUR discordant
pairs (twenty to twenty-four) and its ρ falls (0.8978 → 0.8962). That is 09-18's and 09-19's
result a third time — in its slot on one axis, breaking the ordering on the other — from data
collected after the axis was changed. Both ρ's are hand-measured by a probe that reproduces the
twenty-session row exactly; nothing committed re-derives either.

**2026-11-05 is an interior point bracketed on both sides, and it lands on the rate axis.** Its
shortfall is **0.45 pp** — a 392-piece surplus buying 5.69 pp against C004's 6.14 pp gap
[C004][C005][C009] — between 07-22's −0.67 and 07-28's 0.50, so the ordering predicts an attack
difference between +0.63% and −0.46%, and it measures **−0.42%**: in its slot, the kind of test 10-12's
and 10-29's were. No rate-axis pair is added (two, unchanged) and the rate ρ rises (0.9974 → 0.9977). On
the raw axis it predicts between +28 and −15 lines and measures **−18**, three lines outside that band,
so it swaps with 07-28 and the raw axis gains one discordant pair (twenty-four to twenty-five) while
its ρ rises (0.8962 → 0.9086) — a 67-round session beside a 64-round one, so the raw miss is three
lines and not the session-length confound. Both ρ's are hand-measured by a probe that reproduces the
twenty-one-session row exactly; nothing committed re-derives either.

**2026-11-17 is an interior point bracketed on both sides, and it is the session-length confound from the SHORT
side, at the largest size the table has had.** Its shortfall is **7.38 pp** — a 71-piece surplus buying 3.08 pp
against C004's 10.46 pp gap [C004][C005][C009] — between 08-19's 6.89 and 08-09's 10.03, so the ordering predicts
an attack difference between −6.13% and −8.50%, and it measures **−6.68%**: in its slot. No rate-axis pair is added
(two, unchanged) and the rate ρ rises (0.9977 → 0.9980). On the raw axis it predicts between −236 and −271 lines and
measures **−97**: the corpus's smallest night (24 rounds) has a raw deficit smaller than ten sessions with smaller
shortfalls (08-14, 08-19, 08-25, 09-03, 09-18, 09-19, 10-03, 10-12, 10-29 and 11-01), so the raw axis gains TEN
discordant pairs (twenty-five to thirty-five), the most any session has added, and its ρ falls (0.9086 → 0.8528).
That is 09-03's case — a short night read as a small attack difference — and the rate axis is what files it. Both
ρ's are hand-measured by a probe that reproduces the twenty-two-session row exactly; nothing committed re-derives
either.

Five things follow, and the third is the one that matters most for how this file is written.

* **This is a units correction, not a re-fit.** The x-axis is a ratio of rates, so the y-axis has
  to be one too; the percentage is **already printed beside every raw figure** in the paragraph
  above this table and in every per-session write-up below it. Nothing was searched for — the
  correct axis was in the document the whole time, in the same sentences.
* **It was strictly better on the OLD data, before this session existed.** The rate axis had
  **zero** discordant pairs at nine, ten and eleven sessions, where the raw axis already had two.
  So the improvement is not something 09-19 bought; 09-19 only made the difference large enough
  to see.
* **09-03 never missed its slot — the axis did.** This file has carried 「the perfect ordering is
  broken」 and 「one session out of place」 for four revisions, and the session it named is the
  corpus's SHORTEST (46 rounds), whose raw attack difference is small because it is short. On the
  rate axis 09-03 sits exactly where its shortfall puts it, and the ordering was perfect through
  eleven sessions rather than broken at nine. The 2.1 pp neighbour spacing that made it read as a
  「genuine miss」 was real; the miss was not.
* **The one discordant pair that survives is 08-09 / 09-17**, italicised above (this bullet's
  「one」 is the eighteen-session record; 10-22 adds 09-11 / 10-22, bold-italicised, see its
  paragraph) — the 0.03 pp
  adjacent swap the next-but-one paragraph already describes as beyond this quantity's resolving
  power. It is the same pair on both axes, which is the right outcome: a real limit of resolution
  does not care which units you plot.
* **The repo already had the rule and applied it one level down.** 「Windows of different sizes
  must be compared as cross-multiplied rates, never as raw sums」 is stated in the windowed-claims
  section above for claims *inside* a session. This table compared windows of very different
  sizes — whole sessions — as raw sums. A rule stated for one scope is not enforced at another,
  and nothing in this repo reads prose.

The raw row is kept in the table on purpose: it is what every earlier revision published, and
deleting it would leave the paragraph above making a claim the table no longer shows. The
normalisation choice is not load-bearing — 「per 1000 pooled pieces」 gives an identical ranking and
an identical ρ to four decimal places, so the finding is about raw-versus-rate and not about which
rate.

08-01's surplus bought 6.27 pp against a 7.27 pp gap — shortfall 1.00, and it landed within 32
lines. 08-19's bought **5.51 against a 12.40 gap** — shortfall 6.89. **So 08-19 did not fail for
lack of volume: its surplus is 08-01's.** It failed because the gap it was asked to cover was 1.7×
bigger. Never write 「加粒數買唔返」 without the shortfall beside it — the route works, and what
predicts the outcome is how much of the gap was handed to it.

**08-25 is the first point added since the ordering was written, so it is a prediction rather than
a fit — and it lands.** Its surplus is the largest in the corpus (645 pieces, buying 8.09 pp) but
the gap handed to it was 11.91 pp [C004][C009], for a shortfall of 3.82. The ordering says the
attack difference must fall between 08-01's −72 (shortfall 2.66) and 08-14's −206 (4.61); measured,
it is **−176**. Seven points can be arranged to rank-order by construction; the eighth arriving in
its slot is the first evidence that the ordering is a property of the data.

**09-03 was the ninth point and was recorded here for four revisions as MISSING its slot — and it
did not.** Its shortfall is 4.79 pp (a 207-piece surplus buying 4.75 pp against C004's 9.54 pp
gap), which sits between 08-14's 4.61 and 08-19's 6.89. On the RAW line axis the ordering predicts
an attack difference between −206 and −236 and measures **−120**, two places out; that is what was
published. On the RATE axis it predicts between −4.19% and −6.13% and measures **−4.38%**, in its
slot. 09-03 is the corpus's shortest session at 46 rounds, so its raw attack difference is small
because the night is short — which is exactly the confound the 2026-09-19 table above identifies.
**Struck at its original site rather than corrected only in a later section**, per this file's own
rule about closing an item where it was filed: there was no ninth-point miss.

**09-10 is the TENTH point, the second genuine out-of-sample test, and it LANDS.** Its shortfall
is 1.51 pp (a 276-piece surplus buying 5.14 pp against C004's 6.65 pp gap [C005][C009]), which sits
between 08-01's 1.00 and 07-24's 2.66, so the ordering predicts an attack difference between −32
and −72. Measured, it is **−47**: in its slot, and in its slot on the rate axis too (−1.41%
between −0.93% and −2.42%). Spearman on the raw axis rose from 0.950 at nine to **0.9636** at ten;
on the rate axis it was 1.0000 at both, with no inversion at either.

**09-11 is the ELEVENTH point, the third out-of-sample test, and it LANDS — at the far end.** Its
shortfall is 10.28 pp (a 110-piece surplus buying 2.13 pp against C004's 12.41 pp gap
[C005][C009]), which is the largest in the corpus, so the ordering predicts an attack difference
past 08-09's −271. Measured, it is **−309**. This is a weaker test than 09-10's and the paragraph
must say so: predicting a rank at the END of an ordering only requires beating one neighbour,
where 09-10's slot had to be bracketed on both sides. Spearman on the raw axis rises to **0.9727**
at eleven; on the rate axis it is still 1.0000, with no inversion at all — the last revision at
which the two axes could not be told apart by anything but a single session's rank.

**09-17 is the TWELFTH point and it is the case the ordering cannot resolve — which is a different
thing from a miss, and the difference is 0.03 pp.** Its shortfall is 10.06 pp (a 455-piece surplus
buying 10.05 pp against C004's 20.11 pp gap [C005][C009]), which sits between 08-09's 10.03 and
09-11's 10.28, so the ordering predicts an attack difference between −271 and −309. Measured, it
is **−250**: outside that band, on the side where a shortfall near 7 belongs. By the letter it is
a second inversion and the honest reading is weaker than that: **the two sessions it swaps with
are 0.03 pp apart on the x-axis**, which is well inside anything this quantity can distinguish, so
「09-17 missed its slot」 and 「the ordering has no resolving power at a 0.03 pp separation」 describe
the same fact and only the second is informative. Contrast 09-03's genuine miss, which is two
places out against neighbours 2.1 pp away. Spearman is **0.9720** at twelve — essentially
unmoved from eleven's 0.9727, which is what an unresolvable adjacent swap does to a rank
correlation.

**Both ends of this session's arithmetic were corpus records at twelve sessions, and they nearly cancel** (10-09's surplus and 10-22's gap have since passed both). The surplus
buys 10.05 pp, the largest the route has ever had; the gap handed to it is 20.11 pp, the largest in
the corpus. 08-09 reached almost the same shortfall from 8.04 against 18.08. Same residue, both
components two points higher — which is the cleanest statement available that the shortfall is
what the ordering ranges over and the size of either term is not.

**The p beside that ρ needs its convention named, because the two published so far disagree about
one.** At twenty-three sessions the exact permutation p over all 23! orderings is **1.9e-20 two-sided**
on the rate axis (9.1e-21 one-sided) and **7.5e-07 two-sided** on the raw axis (both ceiled, since
each supports a rejection; the same probe reproduces the twenty-two-session pair exactly before
adding the twenty-third point). At twenty-two they were 3.8e-19 (1.9e-19 one-sided) and 2.7e-08 — the raw p
WORSENS at twenty-three, by a factor of about 28, on 11-17's ten new discordant pairs. At twenty-one they were 7.6e-18 (3.8e-18 one-sided) and 1.7e-07.
At twenty they were 1.5e-16 (7.2e-17 one-sided) and 3.3e-07 — the
raw p improves at twenty-one although its ρ falls and it gains four discordant pairs, because n
grew. At nineteen they were 2.6e-15 (1.3e-15 one-sided) and 1.6e-06. At eighteen they were 5.7e-15 (2.9e-15 one-sided) and 1.1e-06 —
the rate p still improves at nineteen although ρ falls, because n grew. At seventeen they were 9.6e-14 (4.8e-14 one-sided) and 7.1e-06. At sixteen they were 1.6e-12 (7.7e-13 one-sided) and 4.3e-05. At fifteen they were 2.3e-11 (1.1e-11 one-sided) and 2.3e-04. At fourteen it
was 3.2e-10 (1.6e-10 one-sided) against 9.0e-05 — a factor of 280 000 between the two axes, the
same finding as the ρ pair. At thirteen the rate axis read 4.2e-09 and the raw
2.4e-05; at
twelve the raw axis read 1.6e-06 two-sided over 12!; at eleven 6.1e-06 over 11!; and at ten 4.9e-05
two-sided while the figure published here was 2.5e-05 — the one-sided value, unlabelled.
(Note the raw p WORSENED three times running, 1.6e-06 → 2.4e-05 → 9.0e-05 → 2.3e-04, while every session
before 09-19 improved it: n grows and the fit gets worse, which is what an axis error looks like
once the corpus contains sessions long enough to separate the two axes. The rate axis improved on
all three of those same sessions. 10-09 then improves the raw p to 4.3e-05 — by landing at the end
of the ordering on both axes, which the shortfall paragraph above explains is no evidence for the
raw axis, 10-12 to 7.1e-06 by landing in an interior slot a 55-round session could not miss on
either axis, and 10-20 to 1.1e-06 by landing at the end again; 10-22 worsens it to 1.6e-06 with three new
discordant pairs, 10-29 improves it to 3.3e-07 with one, 11-01 to 1.7e-07 with four, on n alone, and 11-05 to 2.7e-08 with one; 11-17 worsens it to 7.5e-07 with ten.) The p is exact rather than sampled: the null distribution of
S = Σd² over n! orderings is computed by a subset DP, self-checked against n! and against the two
counts it must reproduce (one permutation at S = 0, n−1 at S = 2, none at S = 1 by parity). That
self-check is written against n rather than against 13 because it had to survive a fourteenth
point — a control whose own constants are a session count is the guard this file names elsewhere
as a copy of the measurement.
Nothing downstream compares these p's to anything, so no conclusion
moves, but this file elsewhere records a mixed one-/two-sided convention costing months of a wrong
comparison, so the convention is stated: **two-sided, matching the binomial table above.**

What survives is a strong monotone relationship over twenty-three sessions with **two discordant pairs**
— 08-09 against 09-17, 0.03 pp apart and below this quantity's resolution, and 09-11 against
10-22, 0.32 pp apart at the top of the table — and it survives on the
rate axis, which is the axis the units require. The history is worth keeping in the order it
happened: the ordering was published as perfect at eight points, read as broken at nine, and is
now neither. It was never broken; it was measured against a y-axis that carried session length.
**Do not repair anything further by re-fitting.** It is still a rank-ordering and not a curve,
there is still no coefficient to read off it, and the axis was changed because of units and not
because of fit — the test of that is that the change improves the ordering on data collected
before the change was made, which it does (0 discordant pairs at nine, ten and eleven against the
raw axis's 2), AND on data collected after it, which 09-18 supplied and 10-03, 10-09, 10-12 and 10-20
have not contradicted. 10-22 adds the second rate-axis pair and three raw-axis pairs, so it
worsens both axes; 10-29 lands in its rate-axis slot and adds one raw-axis pair, so the rate
axis is the one with two pairs against twenty; 11-01 lands in its rate-axis slot and adds four
raw-axis pairs, so it is two against twenty-four; 11-05 lands in its rate-axis slot and adds one
raw-axis pair, so it is two against twenty-five; 11-17 lands in its rate-axis slot and adds ten
raw-axis pairs, so it is two against thirty-five.


**09-11 is the other half of 09-10's demonstration, and the pair is the cleanest statement of the
section's thesis the corpus will produce.** Its surplus (2.13 pp) is the SMALLEST in the corpus
and its gap (12.41 pp) among the largest, so the route covered a sixth of what it was handed and
the attack totals finish 309 lines apart out of 3378. One session earlier the same route covered
all but 47 of 3327. **Neither session's route changed; the hole did** — from 6.65 pp to 12.41 pp
in one night. 「加粒數買唔返」 is literally true for the seventh time running and is still the
wrong sentence: 09-10 and 09-11 are the same route against holes differing by a factor of two, and
the outcomes differ by a factor of six.

**09-18 is the FOURTEENTH point to arrive and the third genuine out-of-sample test bracketed on
both sides, and it LANDS.** Its shortfall is 5.22 pp (a 426-piece surplus buying 3.70 pp against
C004's 8.93 pp gap [C005][C009]), which sits between 09-03's 4.79 and 09-19's 5.96, so the
ordering predicts an attack difference between −4.38% and −5.36%. Measured, it is **−4.80%** —
in its slot, and almost exactly in the middle of the predicted band. This is the stronger kind of
test, the kind 09-10's was and 09-11's was not: a slot bracketed on both sides can fail in two
directions, where the end of an ordering only has to beat one neighbour. On the raw axis it
predicts between −120 and −476 lines and measures −352, which is inside that band but adds four
discordant pairs elsewhere, because a 127-round session's raw deficit outranks the raw deficits
of shorter sessions with larger shortfalls. Same session, same data: in its slot on one axis,
breaking the ordering on the other.

**09-19 is the THIRTEENTH point in date order and the one that changed the axis rather than the ordering.** Its
shortfall is 5.96 pp (a 714-piece surplus buying 5.20 pp against C004's 11.16 pp gap [C005][C009])
— mid-table, between 09-03's 4.79 and 08-19's 6.89. On the rate axis it lands in its slot: −5.36%
between −4.38% and −6.13%. On the raw axis it predicts between −120 and −236 lines and measures
**−476**, the largest raw attack difference the corpus holds, which is four new discordant pairs
in one session. The session did not behave unusually; it was just long enough for the two axes to
disagree. See the table above — this paragraph deliberately does not repeat the ρ figures, which
have one home there.

**09-10 is also the cleanest demonstration of what the shortfall is FOR**, and it is worth stating
because it is the sentence six sessions of failure kept obscuring. Its surplus (5.14 pp) is
mid-corpus and smaller than 08-19's; the difference is that the gap handed to it was **6.65 pp, the
narrowest in the corpus**, so the route very nearly covered it — the attack totals finish 47 lines
apart out of 3327. The route did not improve. The hole shrank. 「加粒數買唔返」 is still literally
true for the sixth time running, and it is still the wrong sentence: what changed the outcome was
the size of the gap, exactly as the shortfall says. **And 「爭 47 行」 itself is one round's** —
`rel` 0.766, 得一局撐住（留一局：抽走 m2r9，數字變 -11 行，即係郁 36 行）。The
statement that survives leave-one-out is that the route covered nearly all of it; the 47 does not.

**Neither 08-19 nor 08-25 needs a 「得一局撐住」 annotation, and that absence is itself a
measurement.** In each, no published figure flips sign under leave-one-out and none reaches
`check_loo.THRESHOLD = 0.5`; the largest relative move is **0.281** for 08-19 (the won-gap,
dropping m1r5) and **0.271** for 08-25 (the won-gap again, dropping m8r1). 08-19 was the first
session since 07-24 to need none — worth stating because 07-28, 08-01, 08-09 and 08-14 each carry
one above, and four in a row reads as though the caveat were universal rather than measured per
figure. Two in a row now say the opposite just as loudly, and neither direction is the rule: the
caveat is per figure, per session, and measured.

**09-03 ends that run, and it does so with the corpus's most CONCENTRATED single-round
dependence — which is not the same as its most fragile figure, and the difference is worth
keeping.** Its won-gap sits at `rel` 0.622 — sixth-largest in the corpus and the lowest of the six
that crossed THRESHOLD when written; at sixteen and seventeen sessions it is eighth of the ten that
cross, 09-10 having added two above it and 09-18 and 10-09 one each below it, and 10-12 none
(`check_loo --check` prints the live list). Of those above it when written, 08-01's `score_diff` (20.931), 07-28's `attack_diff` (2.267), 08-14's
`app_gap_lost` (1.615), 08-09's `app_gap_won` (1.306) and 08-01's `attack_diff` (0.969) are all
more fragile, and four of those are figures whose VALUE is near zero, which `check_loo`'s own
header says is correctly the most fragile kind. What IS a corpus maximum is the `x2nd` column:
09-03's worst round moves the figure **2.57× as far as the next round does**, against 1.72 for the
runner-up — so the dependence is unusually concentrated in one round rather than spread over
several. m3r6 is that session's longest round (~210 s) and its highest line count (198), so it
brings more pooled pieces than any other round in a 46-round session; a pooled ratio over the
corpus's smallest session is exactly where this shows up. The annotation is in the series
paragraph above. Read it as the reason 09-03 is filed 「roughly level」 rather than as a mirror of
08-14: without m3r6 its two gaps are +2.9 and +3.9.

**`equiv.py`'s single-value 100% for 07-28 was an artefact, and `--two-site` now measures it
as 60%.** A windowed claim shares its rounds with the session total meant to imply it, so no
*single*-value mutation falsifies one without the other. Two changes break the tie: moving
pieces from a match-3 round to a match-1 round keeps `total_pieces`, `total_garbage_attack`
and C008 true while flipping C005 false. The second family does exactly that, and the four
claims that drop out (C002, C004, C005, C006) are precisely 07-28's windowed ones.
Measured with `--two-site round`. Per-session: 07-22 81% → **79%**, 07-24 96% → **94%**, 07-28 100% → **60%**, 08-01 100% → **92%**, 08-09 82% → **73%**, 08-14 84% → **68%**, 08-19 82% → **76%**, 08-25 82% → **76%**, 09-03 81% → **69%**, 09-10 81% → **81%**, 09-11 80% → **80%**, 09-17 81% → **75%**, 09-18 89% → **89%**, 09-19 89% → **89%**, 10-03 87% → **83%**, 10-09 83% → **74%**, 10-12 79% → **68%**, 10-20 71% → **64%**, 10-22 84% → **74%**, 10-29 84% → **74%**, 11-01 86% → **83%**, 11-05 83% → **72%**, 11-17 77% → **62%**, 11-19 73% → **60%**, 11-23 78% → **67%**, 11-24 76% → **65%**, 11-25 75% → **62%**, 11-26 78% → **67%**, 11-27 75% → **62%**, 12-11 75% → **62%**, 12-12 81% → **71%**, 12-13 81% → **67%**.

**07-28 is not the exception — <!--equiv:sf-match-->27 of the 32<!--/equiv:sf-match--> measured sessions lose coverage
to the second family**, and
every claim that drops is windowed or per-match (08-01 C002, 08-09 C005, 08-14 C007/C019/C020,
08-19 C007, **09-17 C007**, **10-03 C007**, **10-09 C024/C025**, **10-12 C007/C020**, **10-20 C016**, **10-22 C020/C021**, **10-29 C020/C021**, **11-01 C030**, **11-05 C019/C020**). **That count used to be at `match` granularity only, and `match` used
to be the only reading on which any session was exempt**: 07-24 loses nothing there (48 → 48) but
loses R018 at `round`, so for nine sessions the `round` count was every session measured. At eighteen
it is **<!--equiv:sf-round-->28 of the 32<!--/equiv:sf-round-->**, because 2026-09-10,
2026-09-11, 2026-09-18 and 2026-09-19 are the four that lose nothing at EITHER
granularity — 13 of 16, 12 of 15, 24 of 27 and 25 of 28 at all three, the same covered
set each time.
Two granularities in one paragraph is how "five of the six" outlived the six-session corpus it
was measured on — check which one a count came from before carrying it forward.

**Why 09-10 and 09-11 are exempt is worth reading, because it is not those sessions being better
covered.** 09-10's 81% was joint-lowest with 07-22 and 09-03; **09-11's 80% was the corpus low
outright** until 10-12's 79%, which is not exempt. Each holds exactly ONE windowed claim (C010 both times — the round totals, plus the
28-28 after seven matches on 09-10 and the 8-20 after four on 09-11), and C010 is already in the
`covered` set at single value — a generated claim implies it — so the second family has nothing
left to take. The other sessions' drops are all claims that single-value could not falsify and
two-site could; here there are none of those, because both ledgers put their windows in one claim
rather than spreading them across the regime and route claims. **So a session can be exempt for
having FEWER windowed claims, not better ones**, and 「loses nothing to the second family」 must
never be read as 「is well covered」. C002, C003 and C008 are
uncovered at all three granularities in both, exactly as they are at single value.

**That paragraph used to end 「the two exempt sessions are the two LEAST covered in the corpus,
which is as sharp a statement of that as the data can make」, and 2026-09-19 falsified the sharp
half while confirming the mechanism.** It was the THIRD exempt session — 89% at all three
granularities, losing nothing — and the best-covered session in the corpus bar 07-24 and the
two 100%s. So exemption does not track poor coverage, and the sentence that said it did was an
observation about two sessions dressed as a principle.

**2026-09-18 is the FOURTH, at the same 89% and with the same uncovered set, and it settles what
the exemption does and does not track.** Four exempt sessions now span 80% to 89% coverage and 51
to 150 rounds — the corpus low at the time (second-lowest since 10-12) and two of its three highest, its smallest-but-four and its largest
and third-largest — so neither coverage nor size predicts exemption. Every one of the four has the identical
uncovered set **{C002, C003, C008}**, and every one of them mints no claim the second family can
falsify: 09-10's and 09-11's windows sit in C010 alone, 09-19 minted no C007 because its per-match
ordering interleaved, and 09-18 did not either, for the same reason. The mechanism is the whole
of it.

**2026-10-03 is NOT exempt, and it is the third test of the mechanism from the other side.** It
mints C007 (its per-match ordering separates) and loses exactly that claim to the second family —
26 of 30 at single value, 25 of 30 at both granularities — as 09-17 did.

**2026-10-09 is NOT exempt either, and it is a further confirmation of the 09-17 reading rather
than a new one.** Its ordering interleaves, so no C007 was minted — on 09-19's reading it would be
exempt. It is not: 19 of 23 at single value, 17 of 23 at both granularities, and the claims it
loses are **C024**, 「the higher attack total won 10 of 12 matches」 — per-match, and implied by no
generated family — and **C025**, m7r8's own attack (207 against 172) and the 23 the session lead
falls to without it, a single-round datum read against the session total that a value-preserving
move between rounds breaks while every total stays put. It is the first of the mechanism's tests
since 09-17 in which the claim lost is not C007, but not the first in the corpus — 08-14's C019 and
C020 are per-match too and dropped the same way — so it confirms the shape reading the 09-17
paragraph already states and adds nothing to it. Its single-value uncovered set is
{C002, C003, C008, C023}: the usual three plus C023, the all-twelve-matches APP lead together with
the cross-multiplied ordering that makes m10's gap the smallest and m4's the second-largest, which
is uncovered at every granularity.

**2026-10-12 is NOT exempt, and it is 10-03's case with a second per-match claim beside it.** It
mints C007 (its per-match ordering separates) and loses it to the second family, as 09-17 and 10-03
did, and loses **C020** with it — m3 as the one match in which yachi's APP is the higher, a
per-match claim a value-preserving move between matches breaks while every total stays put: 15 of
19 at single value, 13 of 19 at both granularities, C006 untested. Its single-value uncovered set
is {C002, C003, C008, C019}: the usual three plus C019, the attack total deciding all eight matches
— per-match like 10-09's C024 and, like it, implied by no generated family. Nothing here is new to
the mechanism; it is recorded because the exempt/not-exempt split is a set, and a session that
lands on the side the mechanism predicts is still a session that could have landed on the other.

**2026-10-20 is NOT exempt, and it loses the per-match claim it holds instead of a C007.** Its
ordering interleaves, so no C007 was minted; what it loses is **C016** — m2 as the one match in
which yachi's APP is the higher, the same shape as 10-12's C020: 10 of 14 at single value, 9 of 14
at both granularities, C006 untested. Its single-value uncovered set is {C002, C003, C008, C015}:
the usual three plus C015, the attack total deciding all four matches — 10-12's C019 again, implied
by no generated family.

**2026-10-22 is NOT exempt, and both claims it loses are per-match.** Its ordering interleaves, so
no C007 was minted; it loses **C020** (pinglamb's APP higher in all nine matches, with m8's gap the
smallest and m5's above 31%) and **C021** (the attack total deciding 7 of the 9, m1 and m6 the two
yachi wins with less attack): 16 of 19 at single value, 14 of 19 at both granularities, C006
untested. Its single-value uncovered set is the usual {C002, C003, C008} alone — the first session
since 09-19 with nothing beyond those three at single value.

**2026-10-29 is NOT exempt, and it is 10-22's case again, claim for claim.** Its ordering
interleaves, so no C007 was minted; it loses **C020** (pinglamb's APP higher in all nine matches,
with m4's gap the smallest and m2's above 32%) and **C021** (the attack total deciding 7 of the 9,
m3 and m7 the exceptions): 16 of 19 at single value, 14 of 19 at both granularities, C006
untested, and the single-value uncovered set the usual {C002, C003, C008} alone.

**2026-11-01 is NOT exempt, and it is the controlled comparison 09-18 and 09-19 never got.** It has
eighteen matches and therefore eighteen `round_seq` claims (C011-C028), every one implied at single
value, and its ordering interleaves, so no C007 — on 09-18's and 09-19's shape it would be exempt.
It is not, because its ledger also holds two per-match claims those two did not: it loses **C030**
(the attack total deciding 17 of the 18, m5 the exception) at both granularities, 25 of 29 at
single value and 24 of 29 at both, C006 untested. Its single-value uncovered set is {C002, C003,
C008, C029}: the usual three plus C029, yachi's four APP-leading matches, uncovered at every
granularity. The mechanism again, from a session the size of the exempt pair: what decides the
exemption is a per-match claim no generated family implies, and the denominator lifts the
percentage to 86% without changing where it is uncovered.

**2026-11-05 is NOT exempt, and it is 10-22's and 10-29's case again, on eight matches.** Its ordering
interleaves, so no C007 was minted; it loses **C019** (pinglamb's APP higher in seven of the eight
matches, m7 the exception) and **C020** (the attack total deciding 7 of the 8, m2 the exception): 15 of
18 at single value, 13 of 18 at both granularities, C006 untested, and the single-value uncovered set
the usual {C002, C003, C008} alone. Eight `round_seq` claims (C011-C018) are all implied at single value.

**2026-11-17 is NOT exempt, and it is the same case on three matches.** Its ordering is degenerate (yachi won no
match), so no C007 was minted; it loses **C014** (pinglamb's APP higher in all three matches, m1's gap over 25%) and
**C015** (the attack total deciding 2 of the 3, m3 the exception): 10 of 13 at single value, 8 of 13 at both
granularities, C006 untested, and the single-value uncovered set the usual {C002, C003, C008} alone. Three
`round_seq` claims (C011-C013) are all implied at single value.

What actually moved is the DENOMINATOR, and it is the same arithmetic the shortfall table's y-axis
turned out to have. 09-19 has twenty matches, so its ledger carries twenty `round_seq` claims
(C011-C030), every one of which a generated per-match family already implies. Twenty easy covered
claims lift 25/28 to 89% without anything about the hard claims changing: its uncovered set is
**C002, C003 and C008 — exactly 09-10's and 09-11's**. Read as a fraction the session looks
better covered; read as a set it is covered in precisely the same places and uncovered in
precisely the same places. **A coverage percentage over a ledger whose size the session's match
count controls is not comparable across sessions**, which is the reason `check_equiv_coverage`
stores verdict SETS rather than percentages — its own docstring says a scalar gate is structurally
blind, and this is what that blindness looks like from the reader's side rather than the gate's.

**Two sessions was where this stopped being an anecdote about one ledger and started being a
property of how these ledgers get written; at four it is that property and nothing more.** The windowed claims of 07-28 through 09-03 are spread across
the regime and route claims, so the second family finds them; 09-10's and 09-11's are concentrated
in one claim a generated family already implies. Nothing about the second family changed — what
changed is where a hand-written ledger puts its windows, which is an authoring choice and not a
measurement. Read the exemption as a fact about the ledger, never about the session.

**2026-09-17 is the test that explanation needed, and it passes.** That ledger holds C010 exactly
as 09-11's does — one windowed claim, already implied at single value — so on a reading where the
exemption were about the session it would be exempt too. It is not: it drops from 13 to 12, and
**the claim it loses is C007**, the per-match separation. C007 is the only claim this ledger adds
beyond 09-11's shape, and per-match is precisely what the second family can falsify and
single-value cannot. So the mechanism is confirmed by the one session that could have refuted it:
what decides the exemption is whether the ledger holds a windowed claim a generated family does
NOT already imply, and nothing else. It also prices the authoring choice — minting C007 is what
cost the point, and it was worth it.

**2026-09-19 is the second such test and it passes the same way, from the opposite side.** Its
ledger holds C010 and mints NO C007 — the per-match ordering interleaves, so the claim was not
available to write — and it is exempt, exactly as the mechanism predicts. Put beside 09-17 the
pair is a controlled comparison the corpus supplied by itself: same ledger shape, the presence or
absence of one per-match claim, and the exemption follows that claim and not the session, the
size or the coverage. Twenty matches did not cost it a point, because twenty `round_seq` claims
are all implied at single value; one C007 would have.
`sum_round_range` arrived at 07-28 and every session since uses it, so a single-value figure
published alone is blind to exactly the headline claims. `check_equiv_coverage.py` fails the
build if one is published without its two-site companion for a session holding windowed claims.

**The single-value figures were a seeded sample until 2026-08-15.** One perturbation kind was
drawn per site, so 07-22 read 85% at the committed seed, 87% at seed 3, 83% at seed 42 — with
the denominator moving too — while the docstring claimed the whole space of one-value changes.
Every kind is enumerated now: ~5× the mutants, deterministic across seed and `PYTHONHASHSEED`,
and 07-22 settles at 81%. `--seed` survives only because `--samples` still draws.

**The delta is HALF the source, and that is not a detail.** The first implementation moved the
whole value, leaving every source round at 0 — 145 615 of 145 615 moves — so its evidence was
rounds like `pieces=0, lines=48, lifetime=65591`, which no extractor can emit. It also made
both its asserts tautologies (`(va-d)+(vb+d)==va+vb` is an integer identity; `va-d>=0` with
`d==va` is `0>=0`), i.e. decorative guards sitting under a comment claiming the very standard
the code broke. And it *inflated* the result: 07-24 read 96% under whole-value moves against
98% under legal ones. Sources below 2 are dropped and counted. The surviving guard
(`1 <= d <= va - 1`) is unreachable by data and guards the delta *rule* — mutate it to `d = va`
and it fires, which is the mutation test that licenses keeping it.

`--two-site` is off by default; `match` granularity is an upper bound on coverage and `round`
must be re-run before publishing a figure.

07-28's own finding is about *change over a night*, which no earlier session asked: yachi won
the first two matches and lost six straight, but his rate did not collapse — in matches 1-2 the
two players' APP were level (0.62305 vs 0.62216, yachi ahead by 0.0009) and from match 3 they
separated, pinglamb +4.99% and yachi −4.92%. Both totals are nearly equal (attack 3264 vs 3249)
because yachi threw 378 more pieces to get there. 企得穩嘅係「兩邊差唔多」,唔係個差額:
「差 15 行」得一局撐住（留一局：抽走 m8r8，數字變 -49 行，即係郁 34 行），連正負號都反轉。
That is what `sum_round_range` exists for.

08-01 asks the next question down: **APP decides a round, and it does not decide a night.**
pinglamb's APP was higher in all seven matches and in both regimes — his won rounds beat
yachi's won rounds, his lost rounds beat yachi's lost rounds — yet he lost the series 3:4. The
totals land on top of each other (attack 3394 vs 3426, in-game score 1087345 vs 1087921, 0.05%
apart) because yachi bought the 7% efficiency gap back with 326 extra pieces at a higher PPS
in all seven matches. 兩個差額都係一局話事——攻擊差額
（留一局：抽走 m1r4，數字變 -1 行，即係郁 31 行），分數差額
（留一局：抽走 m6r5，數字變 +11480 分，即係郁 12056 分），兩個都會反轉正負號。
所以「差 32 行」同「差 576 分」唔好照抄,企得穩嘅係「兩邊撞埋一齊」。 Two routes, one destination; the night was then decided by *which* rounds
fell where — the seven matches alternate winners perfectly, so it came down to the last one.
Same window operator, per-match windows this time: `sum_round_range(pl, f, mi, mi+1)` is how
"in all seven matches" gets proved match by match instead of asserted from a session sum.
The visible cost of the volume route is in the death tally: 6 of the 8 topouts are yachi's.

## 速率紀錄要有局長下限 — and the two holes cutting one opens

For three sessions the APM/VS records were the plain argmax and were **all** short-round
artifacts. A rate has the round's length in its denominator, so over a short round it is a
sample mean over a small n. Measured in `analysis/rate_records.R` over all
<!--rate:corpus-->4722 player-rounds<!--/rate:corpus--> (<!--rate:sessions-->thirty-two sessions<!--/rate:sessions-->):
regressing log SD on log t gives **<!--rate:slopes-->−0.669 for VS and −0.741 for APM<!--/rate:slopes-->**,
slope 0 rejected for both (p <!--rate:slope-p-->2.8e-07 / 5.6e-06<!--/rate:slope-p-->).
**<!--rate:records-->88<!--/rate:records-->** of the
<!--rate:records-denom-->96<!--/rate:records-denom--> unqualified records
(<!--rate:records-basis-->3 metrics × 32 sessions<!--/rate:records-basis-->) came from the shortest
quartile — p = <!--rate:records-p-->1.5e-43<!--/rate:records-p--> — and 07-22's headline
約<!--rate:headline-vs-->262.5<!--/rate:headline-vs--> was a <!--rate:headline-t-->15.6 s<!--/rate:headline-t--> round,
<!--rate:headline-pct-->46%<!--/rate:headline-pct--> above that session's qualified peak.

**That sentence read 「All 21 … (3 metrics × 7 sessions)」 until 2026-08-25, and the eighth session
broke the absolute.** 24 records, 23 in the shortest quartile: 08-25's VS record (pinglamb, m2r1,
178.1 over a 45.5 s round) is the first that is not. The wording had to change, not just the
numbers — 「All N (= 3×S)」 encodes an equality between two fragments that had been equal by
accident for seven sessions, and the renderer supplies them independently, so pasting alone would
have published 「All 23 (3 metrics × 8 sessions)」, i.e. 23 = 24. **A fragment pair whose sentence
asserts a relation between them is not made safe by both fragments being gated.** The conclusion is
untouched and in fact sharpened by every session since: 23 of 24 against a 0.25 base rate was
p = 2.6e-13 at eight. **Those two figures are the EIGHT-session record and are deliberately not
refreshed** — the live pair is the gated one in the paragraph above, and the denominator there is
now rendered rather than typed for the reason given in 冇第二份's eighth instance: it spent three
sessions as a literal 24 beside a factor pair that had moved to 3 × 11.

Read the quartile per SESSION, not against the corpus-wide cut the script prints beside it (「under
32.6s」 at seventeen sessions; this sentence carried a typed 35.5 s, from an earlier corpus, until
2026-10-12's pass — re-read it off the script's section 1, never from here). That figure is
the corpus-wide first quartile and is context only; `findInterval` uses each session's own
quantiles, so a record is 「in the shortest quartile」 relative to the night it was set. 08-25's PPS
record sits at 38.8 s — above the corpus cut, inside its own session's shortest quarter, and
therefore counted.

**Every figure in that paragraph, and in the three below it, is a marked fragment byte-compared
against `analysis/rate-records.json` by `pipeline/check_rate_records.py`.** Until 2026-08-23 they
were hand copies of a script that ran in no workflow and no `bin/` script. Two of them were
wrong — the band below, and 「約262.6」, which this very document identifies six hundred lines
further down as the ROUNDED figure the 2026-07-26 約-floor pass replaced with 約262.5 in every
report. (`check_prose_figures` runs over a session's report directory, so the one place still
publishing the value it corrected away was the file that records the rule.) A third copy lived
outside this section entirely: twenty-six lines of FOUR-session statistics in a comment beside
`QUALIFYING_MS` in `generators.py`, deleted rather than refreshed.

**Two things in that paragraph changed when the sixth session was added, and the honest version
is weaker than the five-session one. Both still hold.** (a) APM's −0.5 is **outside**
its CI — [−0.918, −0.525] at six, <!--rate:apm-ci-->[−0.863, −0.620]<!--/rate:apm-ci--> now — so
the decay is *steeper* than a pure sample mean and the conclusion holds a fortiori, but "both with
−0.5 inside the CI" is no longer true; (b) the mean is **no longer flat for VS**
(<!--rate:vs-mean-->97.5 → 120.4<!--/rate:vs-mean--> across the bins, p = <!--rate:vs-mean-p-->5.2e-04<!--/rate:vs-mean-p-->)
— longer rounds do carry a mildly higher mean VS. The SD still falls several times over the same
span, so the variance effect dominates and the qualifier stands, but the control is now "the mean
moves a little, the spread moves a lot", not "the mean is flat". **PPS's mean is NOT flat
again, and only just**: it read flat for sixteen sessions (p = 0.06 at sixteen), crossed at
seventeen (0.048, ceiled to 0.049), read flat at eighteen (0.0505, floored to 0.050), and at
nineteen it was 0.048 (ceiled; unrounded 0.0470), at twenty 0.047 (ceiled; unrounded 0.0466), and
at twenty-one 0.030 (ceiled; unrounded 0.0299), at twenty-two 0.036 (ceiled; unrounded 0.0354), and at
twenty-three it is p = <!--rate:pps-mean-p-->0.028<!--/rate:pps-mean-p--> (ceiled; unrounded 0.0365),
i.e. under 0.05 by about a hundredth and a third — still
the 0.048 / 0.059 kind of margin and not a finding, and under the line at nineteen, twenty,
twenty-one, twenty-two and twenty-three, the last five sessions. It moves the
OTHER way from VS, <!--rate:pps-mean-->1.474 → 1.425<!--/rate:pps-mean-->
across the bins, so shorter rounds carry the higher mean PPS; the SD still falls about three
times over the same span, so the control for PPS reads as VS's — the mean moves a little, the
spread a lot — and PPS carries no record qualifier for it to bear on.

**A rounding DIRECTION is per claim, not per number, and applying that moved three of these.**
A p supporting 「rejected」 must ceil, because a p rounded down claims more significance than the
fit gives — 8.6e-05 / 5.3e-05 became 8.7e-05 / 5.4e-05. A p supporting 「still flat」 must floor,
which is why PPS's 0.25 did not move — and why, at seventeen sessions, PPS's p CEILED: the sentence
beside it stopped saying 「flat」, and a direction belongs to the claim, so it flipped with it; at
eighteen the sentence says 「flat」 again and the p FLOORS again. The precision had to move as well
at seventeen, and stays at three places through the flip back. At two places 0.048 ceils to 0.05, which does not support the
rejection it is printed under; the right direction at the wrong precision still publishes a
figure contradicting its own sentence, so the fragment is quoted at three. A CI quoted to show −0.5 lies outside it widens rather than
narrows. And the two ratios below are quoted against each other, so the one the argument needs to
be large floors and the one it needs to be small ceils.

**The rule for every hand-typed figure, stated once (from 2026-11-17 on; earlier figures stay as
measured).** A figure is rounded in the direction that weakens the sentence it sits in, at a
precision where the rounded digit still supports that sentence: a p or ρ supporting 「rejected」 or
「strong」 rounds toward the weak side (p ceils, ρ floors); a figure supporting 「flat」, 「small」 or
「weak」 rounds the other way; a band floors its low end and ceils its high end. A figure with no
claim riding on it (a series value, a shortfall cell, a percentage in a table) is round-half-up at
the precision of its neighbours. Nothing gates this — `check_rounding` does not read prose — so it is
a rule a reader applies, and the repair that would gate it is a renderer for the ρ/p tables.

**Do not quote a number for that SD fall from here, and do not put one in the report either** —
paste it. `records.r_stats()["sd_ratio"]` derives it through `fmt.ratio1`, which floors:
4.1× at six sessions, **<!--rate:sd-ratio-->4.3×<!--/rate:sd-ratio--> now**. The report's
footnote said 「足足細咗四倍」 as a typed word for six sessions, where it was true, and shipped
**false into all seven rendered reports** the day 08-19 landed, because 足足 asserts a floor of
four and the ratio had fallen to 3.82. Nothing could catch it: `check_prose_figures` resolves
約-figures against facts.json, and this is a derived R statistic that appears in no dataset. It is
computed now, and guarded — `_MIN_SD_RATIO = 2.0`, which is the ratio the *argument* needs (the
mean moves <!--rate:mean-ratio-->1.24×<!--/rate:mean-ratio--> over the same span, so the spread must
clearly dominate it), deliberately not the 4 the number happens to sit near. A guard set to
today's measurement is a copy of the measurement.

**The script's session list was the last unguarded one in the repo, and it is gone**: `sessions`
is globbed off disk, `--json` writes `analysis/rate-records.json`, and `pipeline/records.py` reads
that artefact instead of holding copies of its output. The artefact records the md5 of every
`facts.json` it read AND of the R script itself, which is what closes the half a session-count
guard never could — on 2026-08-16 the rates were re-sourced from the live tick to
`results.aggregatestats` and the shortest bin's VS SD moved 59.91 → 59.60 with the corpus
unchanged at six. Three ways to go stale, three loud failures: a session lands, the data moves,
the analysis moves. The script hash is over the WHOLE file, comments included, because a rule
that tries to tell a comment from a statistic can be fooled; the cost is one re-run.
(Two older repairs, kept because both are still the reason a line reads as it does: the records
test carried a literal `12` for "3 metrics × 4 sessions" and `binom.test(15, 12, ...)` aborts when
the fifth session landed, so `n_records` is derived; and `repo` was an absolute path to one
checkout, so a git worktree silently regressed the *other* tree's sessions.)

`QUALIFYING_MS = 60_000` is where definition and data agree: APM and VS are per-*minute*, and
every session's record for both names the same round for every cut-off in
<!--rate:band-->[60, 60] s<!--/rate:band-->, so the exact number is load-bearing on BOTH sides by one
second. That band was [59, 61] through sixteen sessions; 2026-10-12's
APM record (yachi, m7r8, 約71.1 over a 60.7 s round) is what closed its top, because a 61 s cut-off
excludes the round, and 2026-11-05 closed its bottom: a 59 s cut-off admits pinglamb's m4r8, 約75.5
APM over a 59.1 s round, which outranks the record the 60 s cut-off names (yachi's m6r1, 約74.1 over
106 s). This sentence said 「within a few seconds either side」 until 2026-10-12's pass,
a reading of a band that no longer exists. **It is not the 「50 s to 70 s」 this paragraph claimed until 2026-08-23, and
how that survived is worth more than the correction.** [50, 72] is VS's band *alone*; the sentence
named APM as well, and APM's is [54, 62] — 07-24 and 08-14 each move their APM record at a cut-off
inside 50-70, 07-24 twice. The evidence printed underneath was section 4 of the R script, **a
table of VS only**, so the one metric the claim was false for was the one the evidence could not
display. A check that cannot fail, arriving from a direction this file has not listed before: not
a tautology, not a vacuous clause, but a table scoped to a subset of the claim beside it. The
script prints all three metrics and computes each band now. Over all three the band is
<!--rate:band-all-->[60, 60] s<!--/rate:band-all-->, and **60 sits at its TOP edge**, not near its
centre as this sentence said (false for the all-metric band at sixteen sessions already, where
PPS's [58, 60] set its top at 60). So the form of "not a tuned knob" the data supports is now the
weakest one: one record moves one second below 60 and one record one second above. (This read
「nothing moves between 59 and 60 s」 until 11-05 landed.) 60 is the
threshold because APM and VS are per-minute, which is the definitional half of the argument and
the one that does not move with the corpus. Counts are deliberately unqualified —
fitting more lines into a short round is harder, not easier.

Two holes opened the moment the qualifier was written, and both are now gated:

1. **The record's `count_rounds(... > v) == 0` conjuncts stopped ranging over short rounds**,
   so their APM/VS constants lost their upper bound — the only remaining constraint,
   "the winner had the higher VS", survives every increase. `mutation_test.sh` caught it
   with a 14-of-4557 random sample, i.e. by luck. `unqualified_rate_peaks` fixes it by
   keeping the unqualified maximum as its own claim (worded as the burst it is), and
   `pipeline/check_rate_coverage.py` is the deterministic gate: every short round, both
   players, both fields, must be falsifiable by *raising*. Checking "some perturbation is
   caught" is too weak (the winner-gt-loser claim catches every decrease) and checking both
   directions is too strong (a round loser's VS has never been pinned from below, and
   inventing a claim to fix that would be writing for the checker, not the reader).
   **That fix had a branch no session took for seventeen sessions, and 2026-10-20 took it.**
   `unqualified_rate_peaks` skipped a rate whose peak landed in a QUALIFYING round, on the
   grounds that the record claim 「already covers it」 — but the record's conjuncts range over
   qualifying rounds only, so 10-20's VS peak (pinglamb m3r7, a 60 s-plus round) left all
   sixteen short-round VS constants unbounded and `check_rate_coverage` went red. The repair is
   a new family at the END of `generators.py`, `qualified_rate_peaks_unbounded`, which bounds
   every round when the peak is the record; it emits nothing for the seventeen earlier sessions,
   so every earlier ledger re-emits byte-identical and no claim id moved.
2. **`==` had never appeared in a Cond**, so nobody had noticed `smt.py` passed the operator
   through verbatim — SMT-LIB spells equality `=`, and both solvers answered
   `unknown constant ==` rather than a verdict. Only `check_smt` caught it; Python and Dafny
   accept `==` happily. `smt.py` now maps operators explicitly and dies on an unknown one,
   and `spec.py`'s `c_field`/`c_dur` reject an unsupported operator at construction, so the
   failure is a build error rather than a solver error.

## C-Spin 同 DT 砲 — the second quarantined section, and its three controls

`sim/opener-facts.json` → `pipeline/opener_section.py`, gated by `check_opener_section.py`. Same
quarantine as the forecast section and for the same reason: one simulator, no second independent
implementation, so **no claim ids and no ✓ badges**, and nothing merges into `facts.json`.

The two openers are the same pair of T-spins in the two orders — **DT 砲 is a Double then a Triple,
the C-Spin a Triple then a Double** — which is why one section covers both. Order is a property
`facts.json` does not have (it counts `tspin_doubles` and `tspin_triples`, not which came first), so
it is exactly the kind of question the quarantined tier exists for.

Each metric ships with the control that says what it is NOT, and each control is enforced, not
merely documented:

- **ordering** — control is *exposure*: scored only on rounds holding both spins, and re-run over
  the whole simulated round so the short verified prefix cannot manufacture the result. Twenty-three
  sessions: **1863 of 1948 run the C-Spin order and 88 run the DT order** (09-19 adds 165
  rounds holding both, 155 C-Spin orders and TEN DT orders; 09-18 adds 127, 124 and FOUR; 10-03
  adds 163, 145 and EIGHTEEN; 10-09 adds 143, 114 and TWENTY-NINE; 10-12 adds 64, 61 and
  THREE; 10-20 adds 32, 28 and FOUR; 10-22 adds 78, 76 and TWO; 10-29 adds 73, 69 and FOUR; 11-01 adds 145, 141 and FOUR; 11-05 adds 79, 75 and FIVE; 11-17 adds 22, 22 and NONE). The two
  counts no longer sum,
  because since 09-10 a single round can register both orders — see below.

  **2026-09-19 TRIPLED the DT count in one night, and 2026-09-18 — the night BEFORE it — puts
  four more in the same band.** Per round holding both spins the DT rate
  runs 0 · 0 · 0 · 0 · 0 · 0.99 · 0 · 1.11 · 0 · 1.22 · 0 · 4.00 · **3.15** · **6.06** · **11.04** ·
  **20.28** · 4.69 · **12.50** · 2.56 · 5.48 · 2.76 · 6.33 · 0 %, so the twelve sessions from 09-17 on hold 85 of the 88 on 1141 of the 1948 rounds — 7.44%
  against 0.37% for the first eleven (3 of 807); 11-17 is the first of the twelve with none. **11-05's five are not one player's.** Four are
  yachi's and the SDPC Spin lock pattern again — `replay-2026-11-05-03.ttrm` round 2, `-06` round 0,
  `-07` round 1 and `-08` round 7 (0-based; m3r3, m6r1, m7r2, m8r8), verified to locks 145, 158, 59
  and 58, every window complete and all four DT-only; all four are stick-spin bag-1 cases
  (`DT_AND_STICKSPIN` 67 → 71). The fifth is pinglamb's `replay-2026-11-05-04.ttrm` round 3 (m4r4,
  verified to 33), a window holding one Double and two Triples, so it registers BOTH orders — the
  third such round after 09-10 m7r3 and 09-18 m2r3, and it goes to `DT_NOT_STICKSPIN` as
  `both_orders`. 11-05 holds no exact DT Cannon first bag, so none adds to the corroboration below.
  **11-01's four are yachi's and all four are the
  SDPC Spin lock pattern** — `replay-2026-11-01-01.ttrm` round 4, `-04` rounds 1 and 4, and `-09`
  round 0 (0-based; m1r5, m4r2, m4r5, m9r1), Single on lock 6, Double on 12-13, Triple on 19-20,
  verified to locks 45, 109, 66 and 76, every window complete and all four DT-only; all four are
  stick-spin bag-1 cases (`DT_AND_STICKSPIN` 63 → 67). 11-01 holds no exact DT Cannon first bag, so
  they add nothing to the corroboration below. **10-29's four are yachi's and all four are SDPC
  Spin cases** — `replay-2026-10-29-01.ttrm` round 3, `-02` rounds 0 and 4, and `-09` round 8 (0-based),
  verified to locks 51, 138, 32 and 117, every window complete and all four DT-only; three of them
  reach SDPC Spin's `3.first`. 10-29 holds no exact DT Cannon first bag, so they add nothing to the
  corroboration below. **10-22's two are yachi's and are not one opener** —
  `replay-2026-10-22-06.ttrm` round 4 (m5r5) is the Single 6 / Double 13 / Triple 20 pattern again,
  verified to lock 40, and `replay-2026-10-22-02.ttrm` round 6 (m2r7, Double 13, Triple 19, no
  Single, verified to 61) is an exact DT Cannon first bag, the fifth the first-bag metric
  corroborates; both windows are complete and both are DT-only. **10-20's four are yachi's and the same pattern a
  fourth night** — `replay-2026-10-20-01.ttrm` round 3, `-02` round 2, `-03` round 4 and `-04` round 0
  (0-based), verified to locks 66, 43, 150 and 116, every window complete and all four DT-only; 10-20
  has no exact first-bag match of any opener, so they add nothing to the corroboration below. **10-12's three are yachi's and are that same
  pattern again** — Single on lock 6, Double on 13, Triple on 20, in `replay-2026-10-12-01.ttrm`
  round 2, `-03` round 3 and `-07` round 3, every window complete and all three DT-only — so the
  opener is now on three nights, at 3 of his 31 rounds holding both spins rather than 10-09's 29 of
  65. **10-03's eighteen are all yachi's**, and seventeen of them share one lock pattern —
  a T-spin Single on lock 6, a Double on lock 13 (12 once), a Triple on locks 18-20 — so this is
  one opener he played repeatedly that night, not eighteen independent events. The eighteenth,
  `replay-2026-10-03-07.ttrm` round 2 (Double 14, Triple 19, no Single), is an exact DT Cannon first
  bag; `replay-2026-10-03-15.ttrm` round 4 has its Triple on lock 20 with the prefix verified to
  exactly 20, i.e. on the boundary. **10-09's twenty-nine are all yachi's too, and all
  twenty-nine are that same pattern** — Single on lock 6, Double on 13 (12 twice), Triple on
  18-20 — in at least one round of every one of the twelve match files: 29 of the 65 rounds in
  which he held both spins (44.6%), against pinglamb's 0 of 78. The smallest verified prefix among
  them is 29 locks and every window is complete, so none sits on the prefix edge. Two consecutive
  sessions six days apart now show the same opener played over and over by one player, which is
  a description of what he chose to open with, not a mechanism, and still not a reason to relax
  the list: all 29 are named in `DT_ORDER_IN_OPENER` and `DT_ONLY_IN_OPENER`.
  None of 09-19's ten is a prefix artefact (`ordering_full_round` drops the verification
  requirement and finds the same ten), and 09-18's four verify to locks 86, 81, 30 and 135 against
  the opener window. The repeated pattern now has a name — stick spin, two paragraphs down — and
  that is an identification of the opener, not a mechanism for why he chose it; what IS settled is
  that 「exactly five, each investigated」 is no longer the right description of this column, and
  `DT_ORDER_IN_OPENER` says so at its own site rather than only here.

  **Every lock number in this section counts from 0, and the ordering metric's window is 22 locks,
  not 21.** `emit-opener-facts.ts` gives each spin `i`, its 0-based lock index (`.map((lk, i) => …)`),
  and `inOpener` is `i <= WINDOW_PIECES`, so the window is locks 0-21; the donation and cave
  `in_opener` columns use the same `lock <= WINDOW_PIECES` on the same 0-based index. So 「Single on
  lock 6, Double on 13, Triple on 18-20」 above is the 7th, 14th and 19th-21st piece, 「Double 14,
  Triple 19」 the 15th and 20th, and the cave paragraph's 「lock 21, the last lock inside the window」
  the 22nd piece. `emit-attack-facts.ts` numbers its locks from 1 and its opener window is 21 pieces,
  so **the two emitters import one `WINDOW_PIECES` and disagree by one about what it covers** — found
  on 2026-10-13 while checking this paragraph, and left as found: aligning either re-emits every
  session's artefact and moves published counts, which is a decision for its own pass, not a side
  effect of this one. (This paragraph said 「a 21-lock window」 in two places until then.)

  **The repeated yachi opener is SDPC Spin (Ecchou's, harddrop's `SDPC_Spin` page) — see
  「定式路線頁」, ### SDPC Spin.** It read as stick spin (SDパフェ, shiwehi.com's `stickspin.php`) for one
  pass, and that identification was of BAG 1 ONLY: SDPC Spin's bag 1 is stick spin's six-piece board
  letter for letter and the T laid flat into its T-spin Single (`bag1.pc`, the パフェ派生 branch),
  mirrored, so both route pages file the same bag-1 rounds. ~~bag 2 sits a few cells off the page's
  SDパフェ bag-2 board … bag 3 is his own TST build, matching none of this page's bag-3 boards — that
  last part is hand-measured by a 2026-10-13 probe and nothing committed re-derives it~~ — **struck
  2026-10-16: bag 3 is not his own build.** Bag 2 is still a few cells off stick spin's `2.sd` (he
  stands the L up at the right where that page lays the J flat; `BAG2_NONE_NEAR` stays true of the
  stick spin page), and it IS SDPC Spin's Second-bag board (`2.tsd`); bag 3 is SDPC Spin's Third-bag
  build, mostly its first form (`3.first`). Those figures are re-derived by `sdpcspin.test.ts`, never
  by this paragraph: `NODE_CASES` for the per-node counts, `STOPS_AT_2TSD` for every round that
  reached `2.tsd` and no bag-3 board (with the measured reason), `STICKSPIN_NEAR_NOT_2TSD` for stick
  spin's near-`2.sd` rounds that are not SDPC Spin bag-2 cases, and `DT_AND_SDPCSPIN` for the overlap
  with this column. Stick spin's own test re-derives its half: `stickspin.test.ts` reads every
  session's `ordering.per_round` and pins that **71 of the 88 Double-first rounds are stick-spin
  bag-1 rounds, all yachi's** (`DT_AND_STICKSPIN`), and names the other seventeen with a verified
  reason each in `DT_NOT_STICKSPIN`: the five DT Cannon rounds above, the three windows holding both
  orders (09-10 m7r3, 09-18 m2r3, 11-05 m4r4), and nine J/L-split boards — the stick-spin shape with the J and L
  cells divided another way, four of them pinglamb's (10-20 adds two of yachi's, m1r4 and m3r5, and
  10-29 two more, m1r4 and m2r5). **That J/L split is SDPC Spin's other drawn
  colouring** (`bag1.lj`; SingleYou draws it too), so on the SDPC Spin page those rounds are ordinary
  cases, and `sdpcspin.test.ts` asserts that every stick-spin bag-1 case is an SDPC Spin case and names
  every difference. Per session, hand-summed on 2026-10-13 from the
  same two artefacts and to be re-derived, not carried: 09-17 1 of 2, 09-18 1 of 4, **09-19 8 of 10**
  (the other two pinglamb's J/L split, so 09-19's DT rounds are mostly this opener, which is the
  reading that night lacked), **10-03 16 of 18** (the others the DT Cannon m7r3 and the J/L split
  m7r7 — together the seventeen that share the lock pattern), 10-09 29 of 29, 10-12 3 of 3 and
  10-20 2 of 4 (the other two its J/L split; all four are SDPC Spin cases reaching `3.first`) and
  10-22 1 of 2 (the other its DT Cannon m2r7), 10-29 2 of 4 (the other two its J/L split),
  11-01 4 of 4 and 11-05 4 of 5 (the other pinglamb's both-orders m4r4).

  **What 09-18 removes is the reading that 09-19 was one anomalous night**, which was the only
  way to hold the column's history and its last entry together at thirteen sessions. It does not
  replace it with a mechanism. Note also that 09-18's four arrived AFTER 09-19's ten in this
  repo's history while sitting BEFORE them in date order, so 「the last five sessions」 above is a
  date-ordered statement and the exception list's own numbering is an arrival-ordered one; the two
  disagree here for the first time and both are labelled at their own sites.
  **The corroboration by the first-bag metric is 5 of 88 — it was 3 of 5, then 3 of 15, then 3 of
  19, then 4 of 37, then 4 of 66, then 4 of 69, then 4 of 73, then 5 of 75, then 5 of 79, then 5 of 83 (and stayed there through 11-17, which added no DT round), and the ratio has fallen because the denominator grew rather than because the
  instrument changed.** 09-19 has zero
  exact DT Cannon first bags and both players' nearest is 6 cells away, and 09-18 likewise has
  none, so between them they contribute fourteen to the denominator and nothing to the numerator;
  10-09 has no exact first-bag match of ANY opener, so its twenty-nine add nothing to it either,
  and neither has 10-12, whose three add nothing. 10-22 is the first session since 10-03 to move the
  numerator: one of its two is an exact DT Cannon first bag (m2r7). 10-29's four add to the
  denominator only, and so do 11-01's four and 11-05's five.
  「3 of 5」 must not be carried forward; it was a statement about five rounds, and 「3 of 15」 was
  one about fifteen. 09-17 remains what settles that the corroboration is a property of
  the ROUND rather than of the session, the player or the metric.
  The first, yachi's `replay-2026-08-14-2.ttrm` round 3 (m3r4): a T-spin Double on lock 13 and a
  Triple on lock 18, and — from a completely different input, the board's occupancy at the end of
  bag 1 — an **exact** match against harddrop's DT Cannon page, as drawn and mirrored. Through five
  sessions every exact first-bag match had been a PCO, which made "the instrument only ever finds
  one thing" a fair worry; it is answered.

  **2026-08-25 is the second, and the corroboration repeated.** yachi again, this time
  `replay-2026-08-25-09.ttrm` round 2 (m9r3): Double-before-Triple inside the window, and the
  first-bag metric independently reaches the same round as an exact DT Cannon match. Two for two,
  from inputs that share nothing but the round — bag-1 occupancy on one side, spin lock indices on
  the other. **That is what the exception list bought.** Both are pinned in `openers.test.ts`
  (`DT_ORDER_IN_OPENER`, and the exact-match block) as a *named exception list* rather than a
  relaxed bound, so the second one arrived as a RED BUILD to investigate rather than as a number
  absorbed under a `<= 1`; a `dt_order <= 1` bound would have been satisfied by it silently and the
  pairing would never have been looked for. A third must be investigated the same way.
  Neither is a short-prefix artefact: the verified prefixes run to lock 208 and lock 117
  respectively, well past the opener window (0-based locks 0-21). `opener_section.py` needed no change — it already
  had the branch for a non-zero DT count.

  **2026-09-10 is the third, it arrived exactly as the list was built to make one arrive, and it
  BREAKS the pairing.** `replay-2026-09-10-07.ttrm` round 2 (m7r3), prefix verified to lock 67, so
  not a short-prefix artefact either. Two things are new and only one of them is cosmetic. It is
  **pinglamb's**, the first not yachi's. And the first-bag metric does not reach it: 2026-09-10 has
  **zero** exact first-bag matches of any opener, and pinglamb's nearest DT Cannon first bag all
  session is 8 cells away. So the corroboration is **2 of 3, not a property of the metric**, and
  「both positives have two independent metrics naming the same round」 has to be read as what it
  was — a statement about two rounds. That sentence was written when it covered every case, which
  is the correct way to write one; it is the carrying-forward that would have been the mistake.
  What survives is better than what it replaced: the ordering metric finds Double-first openers
  that the first-bag metric cannot see, which is what two metrics scored on different inputs are
  FOR. A fourth must be investigated the same way, and the question to ask it is which of the two
  patterns it joins.

  **2026-09-17 supplies the FOURTH AND FIFTH, both yachi's, in one night — and between them they
  answer that question with 「one each」.** Neither is a short-prefix artefact.

  * `replay-2026-09-17-02.ttrm` round 6 (m2r7), prefix verified to lock 28, past the 21-lock
    window. **No first-bag corroboration** — 09-10's pattern.
  * `replay-2026-09-17-07.ttrm` round 3 (m7r4), prefix verified to lock 103. **The first-bag
    metric independently reaches this exact round** as an exact DT Cannon match, as 08-14's and
    08-25's did.

  So the corpus holds five Double-first openers and the first-bag metric reaches three of them.
  The informative part is not the ratio, it is that **one session, one player and one night
  produced both outcomes**: whatever decides whether the first-bag metric sees a Double-first
  opener, it is not the session, not the player and not a change in either instrument. It is the
  round — which is what two metrics scored on different inputs are supposed to be able to
  establish, and could not while every instance pointed the same way. Both are named in
  `DT_ORDER_IN_OPENER`, and both are DT-ONLY rounds so they appear in `DT_ONLY_IN_OPENER` too;
  09-10 is in the first list and not the second, which is what keeps the two quantities separate.
  A sixth must still be investigated the same way.

  **A round can register BOTH orders, and nine sessions never showed it — now three rounds do.**
  09-10's m7r3 window holds one
  Double and two Triples, so it reads Triple-Double-Triple: `cspin_order` 1 and `dt_order` 1 in the
  same round. **2026-09-18's `replay-2026-09-18-02.ttrm` round 2 is the second**, the same shape
  on pinglamb, and **2026-11-05's `replay-2026-11-05-04.ttrm` round 3 is the third**, pinglamb's again,
  so 09-10 is no longer the only session where `DT_ORDER_IN_OPENER` and

  `DT_ONLY_IN_OPENER` disagree — a sentence both lists carried until this session. `openers.test.ts` asserted `cspin_order === rounds_with_both - DT_ORDER_IN_OPENER[…]`,
  which silently encoded 「a DT round is not also a C-Spin round」 — true whenever the window carries
  exactly one of each, which is every earlier case. The subtraction now goes through
  `DT_ONLY_IN_OPENER`, a separate named list that is empty for 09-10; the arithmetic identity it
  was standing in for is `rounds_with_both - cspin_order` = rounds showing no Triple before a
  Double, which is a different quantity from `dt_order`.
  **It names a CLASS, not the C-Spin, and that was found by measuring the named openers.**
  harddrop files **38** openers under `Category:Triple Double openers` — C-Spin, Honey Cup, Stray
  Cannon and Mountainous Stacking among them — and every one opens Triple-before-Double. A session
  playing Honey Cup every round would produce the same near-unanimity. The category is transcribed into
  `wiki-openers.json` (a class this repo drew itself would be a class chosen to fit the result) and
  `check_opener_section.py` fails if the table is published without the paragraph saying so.
- **first bag vs the catalogue** — control is *set choice*. `isCSpin` is a substring match whose
  three hits are `Fake C-Spin`, `Secspin` and an `SDPC-Spin` compound — arguably no real C-Spin at
  all — so every number is reported over a narrow and a widest reading of both openers
  (`NAME_SETS`). The reportable finding is that the answer does not move. A null here is always
  "not these catalogued pages", never "not this opener". **For sixteen sessions no clean first bag
  came within 4 cells of any C-Spin page, and 2026-10-12 ends that absolute with one board** —
  pinglamb's `replay-2026-10-12-07.ttrm` round 0, exactly 4 cells from the mirrored `SDPC-Spin`
  compound page, i.e. the doubtful third hit above. It is not a C-Spin: the board is 2 cells from
  SE Cannon 2, matches nothing exactly and the round holds no Triple, and the widest name set reads
  the same 1 within 4. It is pinned by name in `openers.test.ts` rather than under a bound, and it
  is the case this control exists for.
- **slot geometry vs harddrop's 38 diagrams** — control is the *cross-tab by lines*, and it is the
  reason this may be printed at all: ~9 in 10 Triples match the window against ~1 in 10 Doubles, so
  it detects a Triple-shaped slot, not an opener. `check_opener_section.py` fails if the Doubles
  sentence is deleted while the share stays, because that edit turns a shape test into "89% of
  these were C-Spins".

**The per-round and per-match rows carry the C-Spin count beside the T-spin counts it is bounded
by, and the two sides are NOT the same rounds.** `ordering.per_round` gives every (file, round,
player) its `cspin_order`, `dt_order`, the WINDOW-scoped `tspin_doubles_window` /
`tspin_triples_window` the order is decided on, and the WHOLE-ROUND `tspin_doubles` /
`tspin_triples` read out of the replay's own twice-extracted counters; `ordering.per_match` rolls
all five up per (file, player). The two T-spin pairs are both published because reading one as the
other is the hazard — 08-19 m1r0 pinglamb has **one** Double in the opener window and **six** in the
round. The `column_legend` and `denominators` fields say this inside the artefact.

`cspin_order <= min(tspin_doubles, tspin_triples)` holds on every row and is **asserted at build
time**, so a mis-joined emitter cannot produce an artefact at all; it lived only in `openers.test.ts`
until 2026-08-24, i.e. it was checked where the rows are read and not where they are written. What
the test keeps is the part only it can do: the emitted columns must EQUAL facts.json's, which is two
independent readers of the `.ttrm` agreeing rather than one value copied twice, plus the off-by-one
join mutant that gives the bound its teeth. **Never divide the two sides into each other**:
`cspin_order` sums over SCORED rounds only (a round whose window the verified prefix never reached
is in `rounds_unscored`), while the counters cover every round, so 「呢啲 spin 入面咁多個 % 係
C-Spin」 does not follow from the row.

`emit-opener-facts.ts` exports `build()` so `openers.test.ts` can assert the committed artefact
reproduces byte-for-byte — the same rule facts.json, the ledgers and the .dfy are held to.

## 六個具名定式 — the fourth table, and the coverage bug it exposed

Honey Cup, Stray Cannon, Mountainous Stacking 1/2/3, TKI-3, PCO. Same quarantine; the metric is
"is the opening board this opener's field, cell for cell".

**Sampling at seven locks only was a coverage bug, not a choice.** A player who holds a piece
through bag 1 has locked **six** pieces when the bag ends, and that is how harddrop draws four of
the six (Stray Cannon says "keep either S or Z in hold"). A 24-cell field can never equal a 28-cell
board, so those openers were never *compared*, not scoring zero. `OPENER_LOCKS = [6, 7]` fixes it
and also reaches the 75 clean 24-cell catalogue pages that were invisible — including the PCO setup
that keeps I on hold. Pre-existing blocks re-emit byte-identical on all pre-existing sessions.

**`opener_db` alone cannot answer this**, which is why `wiki-openers.json` exists: 484 of its 783
pages are drawn on a filled base, and a page with a full row is a state that would have cleared.
TKI-3 has 12 catalogue pages and **none** are clean. Where both sources draw an opener (MS1, PCO)
they agree cell-for-cell — `cross_check()` gates that, and the mutant proving it flips a cell on an
opener both draw.

**Read the exact column, never `≤4 格`.** The baseline — the same boards against openers the player
is *not* playing — reaches the ≤4 band about as often, because these boards sit 3-4 cells from
almost any opener page. Only exact separates. `occupancy_aliases` and `round_overlap` name the
columns that are the same rounds twice: MS1 and MS2 are one bag-1 shape built from different
pieces, so their rows are identical in every session and must never be added.

**The route pages count bag 1 differently, on purpose, and say so.** Three of these columns have a
route page — Stray Cannon (`docs/stray-cannon.html`), Honey Cup (`docs/honey-cup.html`) and
Mountainous Stacking 2 (`docs/mountainous2.html`) — and each column here is that opener's harddrop
field by occupancy, while the page follows shiwehi.com's tree, which also takes a second bag-1 board
(the 6-lock held-piece field for the first two, the 7-lock board with the L stood on end for
山岳積み2号, whose harddrop field is itself the 6-lock one), so every page's bag-1 total is LARGER
than its column. Each route artefact carries the column's own predicate as a flag (`matched_at_6`,
`matched_harddrop`), its test compares that flag with this table per (session, player), and each
overview prints both totals — see 「定式路線頁」. MS1 has no page: it is the same occupancy as MS2.
A fourth route page, stick spin (`docs/stickspin.html`), has NO column here: harddrop's transcription
draws no stick spin field, so it carries no flag, and its test cross-checks against the ordering
metric's Double-first rounds instead (see 「定式路線頁」 and 「C-Spin 同 DT 砲」). A fifth, ガムシロ積み
(`docs/gamushiro.html`), has no column either, for the same reason, and is a REFERENCE opener the
corpus barely plays; its test cross-checks against the ordering metric's Triple-first rounds. A
sixth, SDPC Spin (`docs/sdpcspin.html`), has no column either (`wiki-openers.json` draws no SDPC
field), and is the opener yachi's Double-first rounds actually are: its test cross-checks against the
ordering metric's Double-first rounds both ways and against stick spin's bag-1 cases. A seventh,
合掌TSDパフェ (`docs/gasshotsd.html`), has no column either: the catalogue entry is the hole-empty
基本形, not a harddrop field, and the corpus does not play it (`gasshotsd.test.ts` pins an empty
case list).

The repertoires split, reproduced independently in each of the first twenty-eight sessions and broken on two of its claims by 2026-11-27, which `openers.test.ts` names in `ORDINAL_BROKEN` (yachi 14 Honey Cup boards against pinglamb's 13; yachi no TKI-3 at all):
**pinglamb opens Honey Cup** more than yachi does, **yachi opens Mountainous Stacking** more than
pinglamb does **and opens TKI-3 far more** (219 against 9 over the corpus; pinglamb's nine are the
named exceptions below, and 「the only one who plays it at all」 is a sentence this file used to
carry and can no longer). PCO appears only for yachi, on 07-24, 08-01, 09-19, 10-03, 10-29 and 11-01. **The per-session counts are deliberately not
written here** — read them off `sim/opener-facts.json`, or off the `openers.test.ts` assertions,
which pin the ORDERING and nothing else.

**That is a decision, not an omission, and it comes out of a defect.** This paragraph used to carry
per-session ranges — Honey Cup 17-25, MS1 11-25, TKI-3 5-8 — and **two of the three were already
false when 2026-08-14 landed**, five days before anyone looked: the true seven-session ranges are
17-30, 11-26 and 5-15. Nothing noticed because **no file in the repo contains those numbers**;
they existed only in this prose, so there was nothing to re-derive them from and nothing to
disagree with them. The obvious repair — a gate that recomputes the bands — is the wrong one:
three of the five bands moved inside seven sessions, so its normal state would be red, and a gate
whose normal state is red is not a gate. The ordinal claims are what has actually reproduced
nine times, so those are what is published.

**One of those ordinal claims had a stronger absolute inside it, and 2026-09-03 broke the
absolute.** 「yachi is the only one who plays TKI-3 at all」 held at pinglamb 0 for eight sessions;
09-03 has one board of his matching a TKI-3 field EXACTLY, and the outcome column corroborates it
(`matched_and_delivered` 1 of 1). The ORDINAL claim — yachi opens TKI-3 more than pinglamb — is
untouched at twenty-three sessions and is what `openers.test.ts` asserts; **the 10-against-1 beside it is
09-03's OWN counts, not a corpus total** (that is 219 against 9). 09-10 and 09-11 put pinglamb back
to 0, and then **2026-09-17 supplies the SECOND exception** — one more board of his matching a
TKI-3 field exactly, again corroborated by the outcome column (`matched_and_delivered` 1 of 1),
against yachi's 9 that night. All are named in `TKI3_OFF_REPERTOIRE` rather than absorbed into a
bound, following `DT_ORDER_IN_OPENER`.

**THE 「ONE EVERY SIX SESSIONS」 READING IS DEAD, AND IT WAS ALREADY DEAD ONE SESSION BEFORE ANYONE
NOTICED.** This paragraph said 「two boards in twelve sessions against yachi's 96」 — a rate of about
one every six sessions — and kept saying it after 2026-09-19 put **three** of pinglamb's on the
board in a single night. 09-18 then put three more, and 10-03 one (`replay-2026-10-03-04.ttrm`
round 6, delivered); 10-09, 10-12, 10-20, 10-22, 10-29, 11-01, 11-05 and 11-17 put none (yachi 11, 7, 3, 3, 8, 15, 7 and 4, pinglamb 0 all eight nights). The corpus
total is **219 against 9**,
and the nine are 09-03's one, 09-17's one, three each on 09-18 and 09-19, and 10-03's one: **six of
the nine arrived on two adjacent nights**, which is not a rate of one every six sessions by any
reading.

Three things follow, and the first is about this file rather than about pinglamb:

* **The stale figure survived the session that falsified it**, because 09-19's pass updated
  `TKI3_OFF_REPERTOIRE` in the test — where the gate reads — and not the prose here, where nothing
  does. That is 冇第二份 exactly: the pinned table was right the whole time and the sentence beside
  it was wrong for a session, and only a hand re-derivation found it.
* **The ordinal claim is untouched and is still the one to cite.** 219 to 9 is a wider split than
  the 96-to-2 it replaces, and `openers.test.ts` asserts the ordering rather than either number.
* **What is genuinely new is a rate, and it is too young to read.** Three in each of two adjacent
  nights, after eleven sessions holding two between them, is either the start of something or two
  nights; this file's own rule says two sessions is not a trend, and those two sessions are one
  day apart. Recorded as counts, with no mechanism proposed.

**PCO's payoff is bounded by facts.json, and its timing is the one simulator figure with a verified
counterpart.** PCO is defined by an outcome, so the row splits in two. HOW MANY perfect clears is
`clears.allclear`, twice-extracted — see 全消 below. WHEN each landed only the simulator can say, and
what licenses printing it is that `perfect_clear_timing` compares the simulator's per-round count
with the replay's own counter for **every** player-round and emits the piece numbers as `null` unless
all of them agree. They do: **3392/3392 rounds, 415/415 perfect clears**, twenty-three sessions, no
unknowns.
`check_opener_section` fails if the piece numbers are published without that agreement figure or
without harddrop's ten-piece deadline beside them.

The finding is that **12 of the 415 arrived inside that deadline**, all twelve on piece 10 exactly,
and the bulk land on piece 20. These are mid-game perfect clears, not the opener. 08-01 held the
corpus's only completed PCO (yachi matched the field twice and delivered once) until 10-03:
yachi's `replay-2026-10-03-13.ttrm` round 1 is an exact PCO first bag, delivered on piece 10.
**2026-10-03 has the most All Clears of any session (38: pinglamb 24, yachi 14)**, tied since by
11-01's 38 (pinglamb 21, yachi 17 [G048]), past 09-18's
36 (pinglamb 24, yachi 12) and 09-19's 32 (pinglamb 18, yachi 14); 09-11 had 22, 08-14 20 and 08-19 ten.
The top three are the three largest sessions, so this column is reporting session length; as a
rate 09-18's 36 over 127 rounds, 10-03's 38 over 146 and 09-19's 32 over 150 are 28.3%, 26.0%
and 21.3% of rounds. 10-03's two inside the window are both yachi's, both on piece 10. **10-09 has
23 (pinglamb 12, yachi 11 [G041]), 22.5% of its 102 rounds** — fourth by count, as it is fourth
by size — and two more inside the window, again both yachi's and both on piece 10
(`replay-2026-10-09-01.ttrm` round 5 and `-12.ttrm` round 1). Neither is a completed PCO on the
first-bag metric, and the reason is worth one clause: both rounds have an EMPTY verified prefix
(the reconstruction check fails at lock 9, because the game sends that clear's attack as two
packets, 1 + 10, where the oracle sends one of 11 — the shape 10-03-04 round 2 already showed), so
the first-bag metric cannot see them. Their TIMING is still licensed, by the per-round count
agreement (204/204 for the session), which is what this row has always rested on. **10-12 has 11
(yachi 6, pinglamb 5), none inside the window** — nine on piece 20 and one each on 15 and 21.
**10-22 has 25 (pinglamb 22, yachi 3), none inside the window, every one on piece 20** — 25 over 63
rounds is 39.7%, the highest rate any night holds (09-18's 28.3% was the previous high), and it is
not a session-length effect: 10-22 is eleventh by size. pinglamb's 22 is two short of his 24 on
09-18 and 10-03, on less than half their rounds. **10-29 has 16 (pinglamb 11, yachi 5), one inside
the window** — yachi's `replay-2026-10-29-06.ttrm` round 2 (0-based), on piece 10 — and the other
fifteen on piece 20. **11-01 has 38 (pinglamb 21, yachi 17 [G048]), 29.2% of its 130 rounds** —
tying 10-03 for the most by count, second by rate to 10-22's 39.7% — **and two inside the window**,
both yachi's and both on piece 10: `replay-2026-11-01-15.ttrm` round 5 (m15r6) and `-16.ttrm` round
1 (m16r2). The rest are 33 on piece 20, two of yachi's on 15 and one of pinglamb's on 35. **m15r6
is an exact PCO first bag, delivered — the corpus's third completed PCO**, after 08-01's and
10-03's; its verified prefix runs to lock 8, so the first bag is scored. m16r2 is 10-09's case,
verified prefix empty (the check fails at lock 9, the perfect clear itself), so the first-bag metric
never sees it. Both timings are licensed by the per-round count agreement (260/260 for the
session). **11-05 has 15 (pinglamb 8, yachi 7), 22.4% of its 67 rounds, none inside the window**, every
one on piece 20 (134/134 rounds agreeing). **11-17 has 9 (pinglamb 5, yachi 4), 37.5% of its 24 rounds, none inside the
window** — eight on piece 20 and one of yachi's on 15 (48/48 rounds agreeing); the rate is second to 10-22's 39.7%,
on the corpus's smallest night.

**That numerator was 3 for five sessions, 2026-09-10 moved it to 4 and 2026-09-17 moved it to 5,
so the streak reading is retired for good and the rate reading is what is left.** It once read
「the denominator has grown by 29 across two more sessions without moving the numerator — the
reading is *reinforced* by each of them」. Both of those movers are yachi, and **both landed on
piece 10, exactly harddrop's deadline** — the same boundary twice, which is worth noticing and is
not a mechanism. The honest version is the simple one: the RATE has been stable at roughly one
PCO-timed clear in forty, and it has never been zero. 「Still the same three」 was a
sentence that could only ever be falsified by a session doing what those two did, and after five
sessions of not moving it moved twice in three — which is the argument for writing the rate
rather than the streak, made twice over. `IN_PCO_WINDOW` in `openers.test.ts` pins it per session,
so the next one is a red build either way.

**2026-09-19 was the largest test the rate reading had had and the numerator did not move:
32 more perfect clears, none inside the window. 2026-09-18 then added 36 more and the numerator
did not move either, so the count was 5 of 235.** 10-03 added 38 and moved it to **7 of 273** —
two more on piece 10, the same boundary again, and the rate reading is the one that absorbs that
without a new sentence. Two consecutive sessions had each added more perfect clears than any
earlier session held, and neither put one inside the window; the previous largest addition was
20. That is exactly the shape the streak reading would be re-tempted by, twice over. It must not
be: a zero after two ones is
not a return to anything, and the correct summary is still the rate, which has drifted 1-in-33 to
1-in-48 and back to 1-in-39, and 10-09's two take it to **9 of 296**, i.e. 1-in-33 again, without
any session doing anything unusual; 10-12's eleven, none in the window, leave it at **9 of 307**,
and 10-20's five (pinglamb 3, yachi 2, all on piece 20) at **9 of 312**, and 10-22's twenty-five at **9 of 337**; 10-29's sixteen, one of them on piece 10, take it to
**10 of 353**, and 11-01's thirty-eight, two of them on piece 10, to **12 of 391** — 1-in-33 once
more — and 11-05's fifteen, none in the window, leave it at **12 of 406**, and 11-17's nine, none in the window, at **12 of 415**. Note what two long sessions with 68 perfect
clears between them and none in the opener window does say — the window result is not an artefact
of small per-session counts, which is the one thing the first twelve sessions could not rule
out.

**An earlier revision of this section said the opposite** — that `eng.board.perfectClear` invented
clears the sessions did not have — and it was wrong for a reason worth keeping: the facts.json
lookup it rested on read `players[u].allclear`, one level above the counter, and `?? 0` turned every
undefined into a plausible zero. All five reports published 「一個 Perfect Clear 都冇出過」 while the
`.ttrm` files held 65. Nothing caught it: the value was in range, the artefact re-emitted
byte-identically, and the test recomputed the total down the same wrong path, so it agreed with
itself. Two rules came out of it — **a required field that goes missing must throw, never default**
(`sessionPerfectClears` declares `clears.allclear` non-optional and dies on a non-number), and **a
test that re-derives a value the way the code does can only catch a typo** (`openers.test.ts` now
pins each session's counts as literals and asserts the total is not zero).

## 全消 — the Perfect Clear section, and the two questions it keeps apart

`pipeline/pc_section.py`, region `perfect-clear`, **inside** the trust chain: every figure is read
out of the proved claims' own specs (`pc_rounds`, `pc_solo_lost`, `clears_allclear`), never
re-derived from facts.json, so the table cannot print a number no lemma covers. `clears.allclear` is
read out of the `.ttrm` independently by both extractors, which is why this one is badged while the
opener tables are not.

The point is not the count. Across twenty-three sessions, **333 rounds had exactly one player with a
perfect clear and that player lost 133 of them** (11-17 adds 5 and 1 [G069][G071]; 11-05 adds 15 and 8 [G081][G083]; 11-01 adds 33 and 18 [G090][G092]; 10-09 adds 21 and 8 [G088][G090]; 10-12 adds 7 and
3 [G078][G080]; 10-20 adds 5 and 2 [G072][G074]; 10-22 adds 23 and 8 [G082][G084]; 10-29 adds 14 and 6 [G078][G080]). For the pooled AUC and its corrected p, read the
AUC table above rather than this paragraph — this sentence's copy is the one 冇第二份's seventh
instance names as having gone stale at 「50.67 over 450」 and again at 「51.66 over 634」, which is
twice in the same sentence, and the fix is to stop keeping a second copy at all rather than to
refresh it a third time. **That matters more this revision than last**: the PC row crossed its
correction threshold for the first time at thirteen sessions, entirely on 09-19's 26 decided
pairs, and a stale duplicate here would now disagree with the table about a VERDICT and not only
about a digit. So the section prints "rounds won" beside "rounds with one" and refuses to print a
rate: the denominators are 2-18 rounds per player, and a percentage over two rounds reads far more
confident than the data is. Two more controls it may not lose: 全消次數 ≠ 有全消嘅局 (a round can hold two), and
"whether" is facts.json while "when" is the simulator's, in the quarantined section below.

## 最癲一局 — one round, deep-dived, and why it needed no new operator

`pipeline/intense_round.py`, region `intense-round`, **inside** the trust chain. The round is the one
`most_intense_round` already selects — highest combined VS among rounds of `QUALIFYING_MS` or more —
via the shared `generators._intense_round`, so the section and the claim that announces it cannot
describe different rounds. Seven new families per session (`intense_round_profile` ×2, `_edges`,
`_attack_rate`, `_downstack_rate`, `_vs_split` ×2); every printed figure is read back out of the
proved spec by `intense_round.py`'s readers, never re-derived.

**The selected round is often won by the player losing the attacking exchange**, which is the reason
the section exists: 逐局全數據 gives every round the same row and explains none.

| session | round | winner trailed on | DS/piece W:L |
|---|---|---|---|
| 07-22 | m1r5 | APM, attack, PPS, maxspike, **APP** | ×2.00 |
| 07-24 | m6r8 | APM, attack, maxspike, topbtb, **APP** | ×2.20 |
| 07-28 | m8r8 | lines | ×0.51 |
| 08-01 | m7r3 | topbtb | ×1.12 |
| 08-09 | m5r7 | **nothing — led on everything** | ×0.82 |
| 08-14 | m11r2 | APM, PPS, pieces, attack, maxspike, topbtb | ×1.81 |
| 08-19 | m8r2 | lines | ×0.74 |

The 08-19 row is read out of that session's proved claims (G084's axis count and non-axis column,
G086's two per-piece figures), not re-derived — the same route `intense_round.py`'s readers take.
It is 07-28's shape: the winner trailed on one column only, led on APP (0.929 vs 0.669 [G085]),
and is behind on one *non-axis* column (清走) which the table does not list because the claim does
not count it as an axis.

The table lists **columns**, while the claim and the rendered section count **axes** — APM and 攻擊量
are one axis, PPS and 粒數 are another, so 07-22's five columns are three axes and the section says
「3 條軸」. That is two vocabularies on purpose (a reader scanning the table wants the columns; the
claim must not double-count an axis), and the bolded **APP** is a third thing again: it comes from
`intense_round_attack_rate`, not from `_edges`, so it is proved but it is not one of the axes the
count ranges over. Do not reconcile these by making the numbers agree — check which family a figure
came from first.

08-09 is why the generator has two shapes. A section that only had the dramatic sentence would be
writing for the sessions it liked; the flat case prints「呢局冇得拗」 as the result it is.

**07-22's PPS entry arrived on 2026-08-16 and is the sharpest argument in the repo for sourcing a
rate at results-time.** Under the old `player.stats` tick both players read PPS 1465 in that round, so
`intense_round_edges` rendered `==` and 落速 was not a trailing axis — the claim said "2 of 4". They
threw the same 108 pieces, but yachi survived 250 ms longer (73982 vs 73732 ms), so his PPS is
strictly lower: 108/73.9667 = 1.4601 against 108/73.7167 = 1.46506, exact under the frame-count T.
The tie was two stale samples coinciding, and a verified lemma was proving it. Nothing but
re-sourcing finds that class: the value was in range, every gate was green, and an equality is
exactly the shape a mutation test cannot flag as suspicious.

**Two idioms worth reusing, both of which the algebra already supported.** The algebra has no
division, so a derived rate is *pinned* — not merely compared — by bounding the numerator against the
denominator: `v = floor(1000·num/den)` iff `v·den <= 1000·num < (v+1)·den`, one `between`. It has
teeth because the band is `den` wide while a one-unit change to `num` moves the left side by 1000.
And `|d| <= ε` is `between(d, -ε, ε+1)` — `between` is `lo <= x < hi` in all three backends.

**The VS split is a BOUND, never an equality, and that wording is load-bearing.** `vs_x1000 ·
finaltime_ms == 10⁸ · (garbage_attack + garbage_cleared)` is an identity *observed in this data*;
TETR.IO publishes no such formula and this repo must not assert one. Corpus-wide the residual is
median 1.1e-4 for the player who died and at most **6.3e-4** for a survivor, so `intense_round_vs_split`
**skips any player whose residual reaches half a unit** rather than print a bound wide enough to
swallow a line of attack. On the six selected rounds through 08-14 the worst residual is 0.028 of a one-unit change,
which is also what makes every one of them mutation-killable.

**That paragraph read "reaches 13.4% for a survivor" and "0.489" until 2026-08-16, and the 13.4% was
an artefact of the reader, not a property of the data.** The rates came from `player.stats`, a live
in-game tick sampled before the round ended, so a survivor's mid-round VS was being checked against an
end-of-round attack count — the asymmetry was in the timestamp, which is exactly why it fell on
survivors. Re-sourced from `results.aggregatestats` the identity holds to floating point, and the guard
that fired on **13 of the 760 player-rounds then in the corpus** now fires on
**<!--stat:vs-guard-->0 of 4722<!--/stat:vs-guard-->**. Do not read that as a reason to
delete it: the residual does not go to zero, it goes to a quantization floor. The `13` stays a
six-session figure on purpose — it is a measurement of the data BEFORE the 2026-08-16 re-source
and there is nothing at 900 for it to be re-derived from; the `0` beside it is re-derived by
`analysis/stat_sources.py` over every round, which is the only form of "does it still fire"
worth publishing. `finaltime_ms` is
milliseconds while the clock is frames, so the residual grows with `attack + cleared`; the corpus's
worst player-round sits at <!--stat:vs-guard-worst-->0.071 of the trigger (~14× headroom)<!--/stat:vs-guard-worst-->, and on that round `attack + cleared`
would have to reach <!--stat:vs-guard-need-->~311 against its actual 22<!--/stat:vs-guard-need-->. That is a fact about how much garbage these two move
in a round, not a theorem.

Two gate gaps the new figures exposed, both now closed in `check_prose_figures.pools`: it had no
per-*round* derived rates (only session aggregates), and its seconds pool held `lifetime` but not
`finaltime_ms` — 169748 ms floors to 169 and no `lifetime` in that session does. A correctly floored
figure that resolves against nothing is the state the gate cries wolf from.

**Every column in `_INTENSE_EDGES` must also be a row the section prints.** In-game `score` was in it
and is not now: it has no row (it rewards drop distance, so it is not an attack proxy), which made the
claim count seven trailing columns while the table could only mark six — and the section's sentence
points *at* the marked cells. Caught by reading the rendered page, not by any gate.

## 捐窿 同 STMB Cave — two techniques that are not openers, and the arithmetic trap under one

`pipeline/openers/wiki-tspin-techniques.json` → tables five and six of the quarantined section.
Same tier as slot geometry: a **per-T-spin board-state predicate over the whole round**, scored on
the verified prefix, no claim ids and no badges.

**Neither page is an opener, and reading them as openers is the first mistake available.** harddrop
files both under `T-Spin techniques / Mid-game T-Spin setups`; their diagrams are 24-112 cells drawn
on partial stacks, so a 24- or 28-cell opening board can never equal one. Putting them in the
六個具名定式 table would have printed a column of zeros meaning "never compared" while reading as
"these players never do this" — the same shape as the `OPENER_LOCKS` coverage bug.

**The naive Donation clause is forced by arithmetic: it fires on 100% of T-spin clears.**
"The well column is filled through the rows the spin cleared" cannot fail: a full row *requires*
every column filled, so that clause counts line clears. That is not a measurement any more — it is
`NaiveClauseForced` in `spec/DonationCave.dfy`, and the corpus agrees at exactly
<!--don:naive-->100.00%<!--/don:naive--> of all <!--don:scored-->25352<!--/don:scored--> scored
clears. As a *predicate* — the shipped thresholds (cavity ≥ 4, walled) with the re-opening clause
deleted — it fires on <!--don:noreopen-band-->1.32-3.92%<!--/don:noreopen-band-->. Until 2026-10-25 all the
discriminating power was in the **re-opening** clause (every filled cell of the column must lie
inside the cleared rows, so the clear leaves it open surface-to-floor): without it the predicate fired on
15-21%. Since then a second clause carries most of it, **the well came first** (yachi: 「個窿用 O 塞住嘅時候，
窿未出現，應該唔算」): when the piece at the bottom of the plug locked, the well under it must already have
been at least four deep — on the provenance grid right after that lock, less the garbage rows that came in
on its own tick (`wellAtPlug`). A plug laid on the floor with garbage rising under it later, its hole in
that column, covered nothing. The two clauses now overlap almost entirely, which is why the band above
sits just over the shipped one. With both, the rate is
<!--don:shipped-band-->0.88-3.36%<!--/don:shipped-band--> per session
(<!--don:donations-->537<!--/don:donations--> donations across
<!--don:sessions-->thirty-two<!--/don:sessions--> sessions).

**Every band above is RENDERED from the seven artefacts, and until 2026-08-24 none of them was.**
`pipeline/check_donation_bands.py --render` prints each marked fragment; `donation.ablation` in
every `sessions/*/sim/opener-facts.json` carries that session's own counts. The per-session series
read <!--don:noreopen-series-->2.77 · 2.94 · 2.88 · 2.61 · 2.12 · 1.79 · 2.75 · 1.78 · 2.12 · 1.63 · 2.65 · 2.70 · 2.50 · 2.07 · 1.80 · 1.75 · 2.02 · 2.21 · 2.65 · 2.02 · 3.65 · 2.42 · 1.32 · 2.47 · 2.27 · 1.87 · 2.44 · 3.92 · 2.67 · 2.87 · 2.73 · 2.61<!--/don:noreopen-series-->
for shipped-minus-re-opening (<!--don:noreopen-ceiling-->2026-11-26<!--/don:noreopen-ceiling--> is
the ceiling) and
<!--don:cav1-series-->19.75 · 18.20 · 21.41 · 18.79 · 18.76 · 16.80 · 18.54 · 17.04 · 15.83 · 18.30 · 17.74 · 16.18 · 18.08 · 17.71 · 16.71 · 17.46 · 17.37 · 16.57 · 20.40 · 18.04 · 19.77 · 18.82 · 22.37 · 18.39 · 18.26 · 18.56 · 18.05 · 19.34 · 21.07 · 23.88 · 19.85 · 18.12<!--/don:cav1-series-->
for the `cavity ≥ 1` composite, whose band is
<!--don:cav1-band-->15.83-23.88%<!--/don:cav1-band-->. Pooled, neither says anything: noReopen
<!--don:pooled-noreopen-->2.42<!--/don:pooled-noreopen-->, cav1
<!--don:pooled-cav1-->18.48<!--/don:pooled-cav1--> — a per-session band can break while no pooled
number moves, which is why the series is published beside them. A session above
<!--don:cav1-ceiling-->23.88<!--/don:cav1-ceiling--> moves that band and the fix is a paste.

**The bands are quoted at two decimals on purpose, and rounding them cost the third defect.** At one
decimal the shipped band was published as 「2.1-3.3%」 while its floor is 2.08 — a band's low end
must FLOOR and its high end must CEIL or the band no longer contains what it ranges over, and 2.1
excludes 07-28. Quoting a band at the same precision as its own series removes the decision
entirely. The same rounding is what made 「74.6-77.0%」 survive four sessions unchanged: 08-14's
77.04 tied 08-09's 76.99 only at one decimal place.

**`29-34%` was wrong in ten places at once, and seven of them were byte-identity gated.** Two
comments in `emit-opener-facts.ts`, one in `openers.test.ts`, and the `means` prose of all seven
committed artefacts said the predicate minus its re-opening clause "fires on 29-34%"; the range is 28.93-36.84%, wrong at both
ends and at the ceiling by nearly three points. Re-emitting an artefact reproduced the string
exactly, so **every gate in the repo agreed with it** — a byte-identity gate certifies *unchanged*,
never *correct*, and a typed figure inside one is pinned rather than checked. The repair has two
halves and the second is the transferable one: the band is rendered here, and a per-session
artefact no longer carries a corpus figure at all, because it cannot see the other sessions and so
has no way to check one.

**This is the repair the repertoire ranges refused, and the difference is a renderer.** That entry
rejected "a gate that recomputes the bands" because three of five bands moved inside seven sessions,
so its normal state would be red — and a gate whose normal state is red is not a gate. The
objection was never to recomputing; it was that red meant *hand-measuring again*. With `--render`,
a moved band costs a paste, which is this repo's standing rule for every figure that has one.

**The two paragraphs below are the RECORD of what was corrected, and their figures are the ones
that were published at the time.** They are deliberately not re-derived; read the fragments above
for the live values.

> **This paragraph said 70-89% until 2026-08-14, and that figure names no variant of the clause it
> describes.** The bare clause is 100%; at the shipped thresholds it is 28.9-36.8%; only a composite
> with `cavity ≥ 1` lands in the band (74.6-77.0%), and it never reaches 89%. A rate was being quoted
> for something proved to be always true — the same shape as the 3379-vs-3142 note above, and the same
> lesson: a figure quoted in prose is not the thing it describes.
>
> **Quote the band as a band, and re-measure it every session — it moved on the sixth.** Through five
> sessions the shipped-thresholds-minus-re-opening rate sat in 28.9-33.6%; 2026-08-14 fires at
> **36.8%**, three points above that ceiling, while the pooled rate barely moves (31.1% → 32.4%). The
> pooled figure alone would have hidden it.

`D = 4` and "walled at the **deepest** 4 cavity rows" are harddrop's numbers, not tuned: of its 20
named setups 17 draw a four-cell cavity and 3 draw five, never three or six; and requiring *every*
cavity row to be walled drops TSS L Donation, which the page draws as a donation.

**No column is excluded for holding the T, and every plug cell must be a complete piece (since 2026-10-25, yachi:
「跟 harddrop 都計，但要完整 pieces」).** harddrop's Donation page lets the T be part of the plug — J Donation 2, T
Donation and Example 2 put the well under the T's arm, and its Shachiku_Train page's 「Donation T-Spin Double」 plugs it
with the nub — so the code no longer skips the T's own slot (it did, by its first version) and no longer skips any T
column (#88 did, for one day). In its place, `plugComplete`: every cell plugging the well inside the cleared rows that is
not the T must carry a lock index whose four cells are all still on the board in the provenance grid before the T
(`provSnaps[i - 1]`), so garbage (`-1`) and a fragment a line clear left behind are no plug. `PlugIncomplete` in
`spec/DonationCave.dfy` mirrors it, `openers.test.ts` asserts it bites on every harddrop positive (the plug re-labelled
as garbage, or split, stops being a donation on the same occupancy), and the technique tests' `donationVerdict` reads
the digest's ownership grid (`shachikutrain-qualify.ts`'s `owners`) and calls the failure `incomplete`. The ablations
keep the clause (only `naive` drops it, being the whole naive reading), so every band above moved with it.

**Nearly every donation in this corpus sits on a garbage-derived well, and 2026-09-10 is the
session that ended the absolute**
(<!--don:latest-garbage-->12-13 adds 28 of 28<!--/don:latest-garbage-->;
**<!--don:self-built-->27 of 537<!--/don:self-built-->** self-built corpus-wide).
This sentence read 「every donation … 0 self-built, every session」 for nine sessions; 09-10 and 09-11
held the first three, all yachi's mid-game `natural` plugs (`replay-2026-09-10-01.ttrm` r6 plugs a
4-cell cavity at lock 40 of a prefix verified to 64, `replay-2026-09-10-07.ttrm` r7 a 5-cell cavity
at lock 75 of one verified to 82). Counting the T's columns again (2026-10-25) took the list to ten
sessions and both players (measured, not explained). They
are named per session in `SELF_BUILT_WELLS` in `openers.test.ts` rather than absorbed into a bound,
following `DT_ORDER_IN_OPENER`; read the counts there, never here. The three long sessions hold 81
of the 294, and 09-18 carries four of the self-built ones — so 「not one of them self-built」, which
this paragraph said of those nights until then, is no longer true either. **The same
absolute was also written into every per-session artefact**, in
the `donation.caveat` string, which is the `29-34%` defect exactly: a corpus claim inside a file
that cannot see the corpus. The caveat now points at the per-player `garbage_derived_well` /
`self_built_well` split instead, and every artefact was re-emitted.
The substantive caveat is untouched and does not rest on that column either way:
the oracle keeps the engine's own seeded-RNG garbage hole *columns*, and the replay records none to
check them against, so the count says the board offered the shape that often and can never say which
column was donated into. (This read 「which disagree with the ige-recorded ones 97 of 103 times」 until
2026-10-31: that compared the hole with an `interaction` event's `x`, which TETR.IO's client sets to
the SENDER's falling-piece position, not a hole. The engine's columns are probably the game's: the
client's garbage RNG is the engine's, and a wrong seed collapses admission. See `oracle-source.ts`'s
note. The same 97-of-103 sentence sat in `opener_section.py`, `check_opener_section.py`,
`emit-opener-facts.ts` and every `opener-facts.json` and report until 2026-12-04, when they were
corrected; the re-emit changed only those strings.) The check that finds this must
read the row's **filled** cells for the `-1` garbage sentinel: the well cell is empty by
construction and carries `null`, so testing it directly is a guard nothing can fire — that exact
bug reported every well as self-built for a whole round of measurement.

**The STMB cave is OFFSET from the T and its roof test is vacuous.** The cave shares two of the T's
three columns and reaches one past them, so the test is *overlap*, never containment — containment
misses all six drawn Basic Structures. And the cave's roof is the nub row the Double just
completed, which roofs everything beneath it by definition. A roof test would have been a decorative
guard — and since 2026-08-14 that is **proved, so there is no count here to keep current**. Two
five-session counts used to stand in for the proof and had drifted into disagreeing with each other
by 2026-08-17 — "0 unroofed runs in 1914" here against "0 of 2378 real T-spin Doubles" at
`emit-opener-facts.ts:324` — neither re-derivable from any committed artefact, because nothing emits
a count of unroofed runs. Both are deleted rather than re-measured: a corpus count is weaker evidence
than the proof it now duplicates, and it is the half that goes stale every session
(`RoofForced` / `RoofCannotDiscriminate` in `spec/DonationCave.dfy`:
conjoining a roof test
to the cave predicate yields an equivalent predicate, over the whole board width and not merely over
cave runs). The proof also shows the code assumes more than it needs: **maximality is not used** —
any cleared row above the run roofs it, and a Double always has two full rows. `IsMaxCleared` and the
two-row hypothesis are kept for fidelity to `caveAt`, not because the argument rests on them.

Two cross-tabs, and the section may print neither number without both: **by depth**, 210 of the 212
width≥3 hits are one row deep — a dimple, not a cave — leaving **2 genuine caves in 3392
player-rounds** (see below for the second); **by lines**, the same gap appears under T-spin Triples
at a *higher* RATE (9.0% vs 1.7% on 08-09; pooled over the twenty-three sessions, 196 hits on 2780
scored Triples is 7.05% against 212 on 12844 scored Doubles, 1.65%), where it is ordinary TST residue.
(The Double side read 「191 on 11224, 1.70%」 at twenty-one sessions, a twenty-session figure; the
twenty-one-session one was 206 on 12179.) A shape that fires more often under the spin the technique is not about is a shape test — and the
Triple-side rate is the higher one in **every one of the twenty-three sessions**.

(**That is a rate claim, and the RAW counts beside it used to be read as one.** Through fifteen
sessions the pooled raw counts also pointed the same way (136 against 131); at sixteen they
reverse, 146 against 162, because 10-09's 31 Double-side hits on 796 scored Doubles — 3.9%, twice
any earlier session's Double-side rate — sit beside 10 Triple-side hits on 183. The parenthesis that
stood here called 09-18 「the one session where the Triple side is LOWER」 (10 against 13): that was a
raw-count statement and false when written, since 08-01 (4 against 8), 08-25 (6 against 11),
09-03 (5 against 6) and 09-19 (19 against 20) were lower on the Triple side too — six of sixteen
sessions on raw counts once 10-09 (10 against 31) is added, none on rate. 10-12 (5 against 4) is
not one of them, so it is six of seventeen, and the pooled raw counts stay reversed at 151 against
166; nor is 10-20 (8 against 6), so six of eighteen, at 159 against 172; and 10-22 (5 against 5) is level on raw counts and
higher on rate, so six of nineteen, at 164 against 177; 10-29 (9 against 14) is lower on raw counts
and higher on rate (8.2% against 2.9%), so seven of twenty, at 173 against 191; 11-01 (13 against 15) is lower on raw counts and higher on
rate (6.0% against 1.6%), so eight of twenty-one, at 186 against 206; 11-05 (7 against 4) is not one
of them, so eight of twenty-two, at 193 against 210; 11-17 (3 against 2) is not one of them either, so eight of
twenty-three, at 196 against 212. (The first version of
THIS correction named only 08-01 and 08-25, missing 09-03 and 09-19 — the latter already landed
when the 09-18 sentence was written; re-derived from `stmb_cave` in every opener-facts.json.) 冇第二份's eighth class once
more — a superlative over a per-session list nobody had re-derived — and the reason the pair is
printed here as rates with their denominators.)

**2026-09-19 was the strongest version of the depth cross-tab the corpus could produce, and 09-18
repeats it.** Between them they add 33 width≥3 hits — 25% of the corpus's 131 at fifteen sessions, from two
nights — and **every one is `min_depth` 1**, so the genuine-cave count stays at the same single
round it has been at
since the metric existed, over 2314 player-rounds instead of 1468 — and 10-03 adds 18 more,
all `min_depth` 1. That the ratio held through the three largest sessions in the corpus is what makes 「dimple, not cave」 a
measurement rather than an artefact of how few hits each earlier session contributed.

**2026-10-09 holds the corpus's SECOND genuine cave — the first new one since the metric
existed.** pinglamb, `replay-2026-10-09-01.ttrm` round 5, lock 55 of a prefix verified to 73: a
T-spin Double clearing two rows over a gap 3 wide and 2 deep to the floor in columns 2-4, offset
from the T over columns 3-5 — the drawn shape, not a dimple. It is mid-game, so the CAVE claim
below (no genuine cave inside the opener window) is untouched. The session's other 30 width≥3 hits
are all `min_depth` 1 (as are 10-12's four, 10-20's six and 10-22's five), so 「dimple, not cave」 survives at 175 of 177 (189 of 191 once 10-29's fourteen, all `min_depth` 1, land, and 204 of 206 with 11-01's fifteen, and 208 of 210 with 11-05's four, and 210 of 212 with 11-17's two); what does not survive is
「exactly one, the same single one」, which this paragraph and the window section both said, and
which was a count, not a law.

**The class control is the article's own comparison list, not a category.** harddrop has no
"floating T-spin" category; `Mid-game T-Spin setups` (63 pages) is a *when*, not a shape, and
`Back-to-Back T-Spin setups` (38) does not even contain STMB Cave. The page itself says the cave
"is just Sky Prop but with 3 columns wide hole" and that a variant "has the same shape and steps as
Shachiku Train", so the metric names a **class** — the same move the `Triple Double openers`
category makes for the ordering metric. All three category counts are recorded as evidence.

Both metrics are licensed by one check: the per-lock board snapshot plus the lock's cells must make
exactly the rows full that the engine independently recorded clearing. Different state, so it is a
real gate — **18177/18177 across twenty-three sessions**, and a spin it cannot reconstruct is dropped, never
scored. (This line read **3379/3379** until 2026-08-14. 3379 is the *whole-round* T-spin clear total
over the five sessions there were then; the check is scoped to the verified prefix, which was 3142.
The figure was written from a whole-round probe and matched no committed artefact —
`donation.check.tspin_clears` is what sums to the gate, and the whole-round total is now 19590, so
the two still differ by 1413. Nothing caught it because CLAUDE.md is prose: a gate figure quoted here
is not the gate.)

### 分母錨咗 replay 自己數嘅 counter — the one part of this section that is not simulator-only

The reconstruction check above is *internal*: two states the same engine built separately. It says
the boards are coherent; it cannot say the engine counts T-spins the way the game does. That
question has an outside witness — `results.stats.clears.tspindoubles` and its seven siblings, which
`extract.py` and `extract2.ts` each read into facts.json as `tspin_doubles` etc. **Both extractors
agree on them, so they are inside the trust chain**, and `tspinCounterCheck` compares them per
player-round, per kind, over the whole round:

| | |
|---|---|
| rounds where every kind agrees | **3392 / 3392** (twenty-three sessions, no unknowns, 0 unclassified sim clears) |
| whole-round T-spin clears, sim vs replay | **19590 = 19590** |
| what the verified prefix scores of them | **18177**, i.e. **92.78%** coverage (floored) |

So the two tables' **denominator** leaves quarantine: `tspin_clears_scored` is now a subset of a
total the trust chain already carries, and 「可核覆蓋」 names the subset. This is the
`perfect_clear_timing` pattern (3392/3392 against `clears.allclear`) applied to a denominator
instead of a timing.

**The numerators do not.** Which clear was a donation, and how wide the gap under it was, still come
from one simulator with no second implementation — so the section keeps `report_eligible: false`,
mints no claim ids and carries no ✓ badges. `ANCHOR_MARKERS` / `CAVE_ANCHOR_MARKERS` in
`check_opener_section.py` demand **both** sentences at both tables, because deleting the second
while keeping the first is exactly the edit that reads as "this table has been verified".

Two traps, both of which have shipped here before in other forms:

- **Minis are part of the denominator**, so they are part of the anchor. The collection loop scores
  any T lock with `spin !== 'none'` that cleared, so an anchor over `tspinsingles/doubles/triples`
  alone would license a smaller set than it covers. All eight kinds are enumerated in
  `TSPIN_COUNTERS`, including the four that are zero throughout — a kind that starts appearing must
  surface as a disagreement, not vanish from both sides.
- **A missing counter is UNKNOWN, never 0.** `?? 0` on both sides makes a corpus of zeros agree with
  itself and `agrees` stay true — the same shape as the `?? 0` that published 「一個 Perfect Clear
  都冇出過」 for five sessions holding 65. A round carrying none of the eight counters is excluded
  and counted in `unknown_rounds`; `openers.test.ts` pins `tspin_clears_replay` per session as a
  literal and asserts it is nonzero, and the mutant that zeroes both sides is killed by it.

### 第二個引擎 — `dual_engine`, and why its headline rate is never the sentence

The other route is a second implementation, and two engines already exist that share no code: the
hand-port `runCase` and the vendored clean-room Triangle `runCaseOracle`. `dualEngineCheck` runs
both over every case and compares the two board-state verdicts lock by lock, as far as **both** are
verified.

**What is published is the confusion matrix, never the agreement rate**, and that distinction is the
whole finding. Both verdicts are rare —
<!--dual:rare-->261 caves and 537 donations in 25352 scored clears<!--/dual:rare--> — so an
overall rate is negatives agreeing with negatives. Split by the oracle's own verdict:

| | overall | **on the positives** |
|---|---|---|
| cave | <!--dual:cave-overall-->10417/10417 (100%)<!--/dual:cave-overall--> | **<!--dual:cave-pos-->104 / 104<!--/dual:cave-pos-->** |
| donation | <!--dual:don-overall-->10080/10417 (96.8%)<!--/dual:don-overall--> | **<!--dual:don-pos-->36 / 135<!--/dual:don-pos-->** (<!--dual:don-pos-pct-->26.7%<!--/dual:don-pos-pct-->) |

The donation's overall rate is **<!--dual:don-bothno-->10044 of 10080<!--/dual:don-bothno-->**
agreements being both engines saying "no". On the thing the
table actually counts the two engines disagree about **seven donations in ten** — the opposite
reading from the one the rate gives, and the same failure mode as a detector clause entailed by its
siblings. `openers.test.ts` asserts `both_no / overall_agreements > 0.99` (it is
<!--dual:bothno-share-->0.9964<!--/dual:bothno-share--> over the whole corpus, as rendered) so a future change cannot
quietly make the rate look meaningful, and `DUAL_ENGINE_MARKER`
fails the build if the section prints a rate without the sentence saying what is in its denominator.
`pipeline/check_dual_engine.py` asserts the same bound a second way — **it fails if `both_no` stops
dominating while the section still prints the rate**, because the bound is what makes the sentence
beside the table true and not merely what the number happens to be.

**Neither metric leaves quarantine on this.** The hand-port verifies a far shorter prefix
(<!--dual:prefix-->25.3 locks against 83.4<!--/dual:prefix--> on average), so the comparison reaches
**<!--dual:coverage-->10417 of 25352<!--/dual:coverage-->** scored clears — cave's
<!--dual:cave-of-corpus-->104 of the corpus's 261<!--/dual:cave-of-corpus-->. It is a check on the
verdicts, not a re-scoping of the tables,
exactly as the counter anchor licenses a denominator without redefining it. What it buys the
donation table is a *caveat it did not have*: the one metric here with no second implementation
backing it, stated as a measurement.

**The disagreement is the BOARD, not the predicate, and that is what `board_split` says.** Only
**<!--dual:same-board-->5969 of the 10417<!--/dual:same-board-->** comparison points put the two
engines on the same board, so at **<!--dual:diff-share-->42.6%<!--/dual:diff-share-->** of
them they are judging boards that differ cell for cell (median
<!--dual:diff-median-->12<!--/dual:diff-median--> cells), and every figure in the
table above is read inside that. Split the positives by board equality and the donation resolves
completely:

| | positives | on identical boards | agree | **agree · identical** | **agree · differing** |
|---|---|---|---|---|---|
| cave | <!--dual:row-cave-->104 | 18 | 104/104 | 18/18 | 86/86<!--/dual:row-cave--> |
| donation | <!--dual:row-don-->135 | 36 | 36/135 | 36/36 | 0/99<!--/dual:row-don--> |

So the two engines do not disagree about what a donation *is* — they disagree about the board, which
is `oracle-source.ts`'s garbage-hole problem showing through. **The cave's row is a different claim
and must never be worded like the donation's**: agreeing on every positive on boards that differ is the
verdict being *robust* to the drift (consistent with the drift sitting in low garbage rows while the
cave is local to the spin), not independent confirmations. `DUAL_SPLIT_MARKER` and
`CAVE_SPLIT_MARKER` fail the build if either sentence goes missing.

**Every figure in this section is a marked fragment as of 2026-08-24, and all but one of them was
already correct.** That is the point rather than a footnote: correct-today is the normal state of an
ungated figure, and this same section has watched two copies of these numbers go stale — a
five-session set in `emit-opener-facts.ts` that survived the sixth session by two days, and a
six-session set that replaced it *under a sentence promising it was "not a remembered one"* and was
wrong the day the seventh landed. `prefix_locks` and `board_diff_hist` are emitted per session now,
so the two figures that had no artefact behind them at all — the prefix means and the median board
difference — roll up like the rest. The one that was wrong is the prefix pair: published as 「27
locks against 81」, measured at 26.2 and 80.4. The hand-port's figure was rounded the harmless way
and the oracle's the flattering way, which made the gap look bigger than it is — **the fourth
figure on this branch to fail in exactly that direction**, after the shipped band's floor, the
`sd_ratio` and the cut-off band. A rounding rule is per CLAIM: the short prefix ceils and the long
one floors, so 「26.3 against 80.3」 holds at the most generous reading of the one and the least
generous of the other. `check_dual_engine.py --selftest` re-renders every directional figure with
the opposite rule and prints the pair, so a direction this corpus cannot discriminate is NAMED
rather than assumed.

A false start worth not repeating: the first version of that probe pushed both engines through the
reconstruction check and the hand-port licensed **0 of 1355** (over the five sessions there were
then). A 0%/100% split is a bug report about the comparison, not a result. **The reason recorded here
was wrong until 2026-08-14** — it said `records[].clearedRows` means different things in the two
engines, "the hand-port leaves it empty on most clearing locks". Measured: **0 empty of 5472**, and
`clearedRows.length == lines` every time in both engines. The real cause is that `records` and
`locks` are **index-aligned in the oracle only** (`records[i].frame == locks[i].frame` 18951/18951);
`sim.ts` pushes a record only inside the clear branch, and twice on an all-clear bonus, so the
alignment holds **0 of 5472** times there and `records[i]` reads an unrelated record. Looked up by
the lock's own **frame**, the hand-port passes the strong check at that call site on every
comparable lock — **<!--dual:strong-licence-->10417 of 10417<!--/dual:strong-licence-->** over the whole
corpus (the per-session figures are each session's
`locks_comparable`, so the artefacts cross-check it and this number tracks them), so
`dualVerdict` now uses the same reconstruction
check as the shipped path — the weaker licence is gone, and every artefact was byte-identical
under the change.

Two things that follow, and both are load-bearing:

- **The strong licence has no teeth from the artefacts.** Reverting to the index lookup or
  off-by-one-ing the frame collapses `locks_comparable` to 0 and byte-identity catches it; but
  weakening the *licence* (back to `rows.length == lk.cleared`, or comparing only the length of
  `clearedRows`) leaves every artefact byte-identical — re-checked on the sixth session, both
  mutants, rather than carried over. `dualVerdict` is exported and tested directly on synthetic
  boards for exactly that reason. A guard no gate can falsify is decorative.
- **A missing record is an EQUIVALENT mutant, not a coverage gap.** `?? []` instead of excluding it
  cannot change any output: a lock with `cleared > 0` always makes at least one row full, so an empty
  `theirs` never matches. The branch was also unreachable through the first six sessions (0 of
  2027). It is written
  explicitly because it states the intent — do not add a test that pretends to cover it.

## 開局定式 定 中盤手法 — the window was asserted, now it is measured

Three metrics answer "opener or mid-game" three different ways, and only one of them used to answer
it at all:

- **全消** always did: `pco_window_locks = 10`, `within_pco_window` per player, 12 of 415 inside it.

- **The ordering metric did NOT.** Its spins are filtered to lock ≤ `WINDOW_PIECES` before counting,
  so mid-game pairs were *excluded rather than counted*, and「先 Triple 後 Double」 was a claim about
  openings that a reader had no way to check — it reads identically to a claim about how these
  players throw T-spins at any point in a round, and the two mean completely different things about
  the C-Spin. `ordering.players[].mid_game` is the missing control. **Inside the window 1948 rounds
  hold both spins and 1863 run Triple-first — 88 exceptions in twenty-three sessions, five of
  them corroborated by the first-bag metric (see above); outside it, 97 rounds hold
  both and the order goes BOTH ways (71 Triple-first, 65 Double-first — a round can register both,
  so these do not sum to 97, and since 2026-09-10 that is true INSIDE the window too).** The rate of
  Double-first orders is still more than an order of magnitude higher outside the window than
  inside it when POOLED — 4.51% against 67.0%, about 14.8× — **but that is a pooled sentence pinglamb
  carries, and it must say so.** Per player: pinglamb 7 of 1132 (0.62%) inside against 18 of 40
  outside, about 73×; yachi 81 of 816 (9.93%) against 47 of 57, about 8.3×. 「Near-unanimous
  Triple-first inside the window」 is pinglamb's property; it was yachi's too through 09-19 (13 of
  469, 2.8%) and is not since 10-03 (68 of 347, 19.5%, mostly one repeated 0-based Single 6 / Double 12-13 /
  Triple 18-20 opener on eight nights — SDPC Spin, see 「C-Spin 同 DT 砲」 — 10-03's eighteen, of
  which sixteen are that opener, 10-09's twenty-nine, 10-12's three, 10-20's four, one of
  10-22's two, the other an exact DT Cannon, 10-29's four, all SDPC Spin cases, 11-01's four and
  11-05's four; 11-17 adds none).
  **The test used to assert a pooled 20× ratio, and 2026-10-09 broke it (about 93× at twelve
  sessions, 22× at fifteen, 14× at sixteen, 13.7× at seventeen, 13.2× at eighteen, 14.0× at nineteen, 14.1× at twenty, 15.0× at twenty-one, 14.7× at twenty-two, 14.8× at twenty-three).** The bound was not lowered and was not kept: the 20
  was never a claim, only 「a twentieth」 borrowed from `DT_RIVALS_CSPIN_AT`, sitting about 5× under
  the measurement the day it was typed, and it passed pooled only because pinglamb's rounds carried
  yachi's. `openers.test.ts` now asserts what the test's name says — the window SEPARATES opening
  from mid-game — **per player**, as a one-sided exact Fisher test at α = 0.05 Bonferroni-corrected
  over the players (the AUC table's convention, fixed before the data): p ≈ 3e-33 for yachi and
  3e-23 for pinglamb at twenty-three sessions (2e-31 and 2e-22 at twenty-two, 2e-28 and 3e-23 at twenty-one, 2e-23 and 4e-19 at twenty, 4e-22 and 3e-16 at nineteen, 2e-20 and 2e-13 at eighteen, 3e-21 and 6e-12 at
  seventeen, 5e-21 and 1e-10 at sixteen; ceiled, R's `fisher.test`, and an independent exact
  implementation that reproduces the eighteen- and nineteen-session pairs; the twenty-one-, twenty-two- and twenty-three-session pairs are R's
  alone, which reproduces the previous pair first). What would have to be true for it to fire, outside counts held fixed: yachi's
  inside DT count reaching about 569 of 816 (69%), pinglamb's about 328 of 1132 (28%) (554 of 807 and 327 of 1119
  at twenty-two, 513 of 772
  and 335 of 1075 at twenty-one, 442 of 707 and 279 of 995 at twenty), i.e. a
  player whose openings are as Double-first as his mid-game. A drift short of that is not that
  test's job: every Double-first round is still pinned by name in `DT_ORDER_IN_OPENER`, which is
  where near-unanimity was always really gated. Hand-summed from `ordering.players[]` and its
  `mid_game` in each artefact, and pinned as per-player quartets in the test — re-derive when a
  session lands. (`DT_RIVALS_CSPIN_AT`, the sibling pooled 20× bound, has FIVE DT rounds of headroom at
  twenty-three — 88 × 20 = 1760 against 1863, after 88 × 20 = 1760 against 1841 at twenty-two, 83 × 20 = 1660 against 1766 at twenty-one, 79 × 20 = 1580 against 1625 at twenty, 75 × 20 = 1500 against 1556 at nineteen, 73 × 20 = 1460 against 1480 at eighteen,
  69 × 20 = 1380 against 1452 at seventeen and 66 × 20 = 1320 against 1391 at sixteen — and yachi
  alone is 81 against 735. 10-20's four took three rounds of headroom down to one on a 30-round
  night; 10-22's two DT rounds against 76 C-Spin orders took it back up to two, 10-29's four against 69 left it at two, 11-01's four against 141 took it to five on a
  145-round night, and 11-05's five against 75 took it to four, and 11-17's none against 22 took it back to five; a session with
  three more Double-first openers than C-Spin orders allow breaks it. The sentence that stood here said 「the next session like 10-09
  will break it」; 10-12 was not one like 10-09 (3 Double-first openers, not 29), so it did not, and
  the prediction stays a conditional rather than a forecast. Decide it the same way when one does.)
- **Donation / STMB Cave** now carry `in_opener` / `mid_game` too. Donation splits about 1:5.4
  (58 in-opener, 312 mid-game; it read 58 and 310 at twenty-two, 57 and 294 at twenty-one), so it is not purely mid-game.


**The cave's window result was an absolute for six sessions and 2026-08-19 broke half of it. Read
the two halves apart — they are not one claim.**

- the **SHAPE** claim — "no ≥3-wide hit falls inside the opener window". Held 0 of 39 for six
  sessions. **BROKEN**, and now broken twice over. 08-19 has two, both in
  `replay-2026-08-19-9.ttrm`: round 4, pinglamb, lock 20, and round 5, yachi, lock 17. 08-25 adds
  two more, both pinglamb and in *different* files: `replay-2026-08-25-04.ttrm` round 1 at lock 11
  and `replay-2026-08-25-06.ttrm` round 3 at lock 18. 09-03 adds a fifth:
  `replay-2026-09-03-06.ttrm` round 1, yachi, lock 18. 10-03 adds a sixth and seventh, both yachi's
  and both on lock 21, the last lock inside the window: `replay-2026-10-03-02.ttrm` round 2 and
  `replay-2026-10-03-04.ttrm` round 1, prefixes verified to 33 and 58. 10-12 adds the eighth, the
  third on lock 21: `replay-2026-10-12-04.ttrm` round 2, yachi, prefix verified to 102. All eight
  are width exactly 3, `minDepth` 1. Corpus-wide the width≥3 hits are now **177: 169 outside the
  window, 8 inside** — 09-17, 09-18 and 09-19 added five, thirteen and twenty, every one of them
  outside, 10-03 eighteen, two of them inside, 10-09 thirty-one, every one outside, 10-12
  four, one of them inside, 10-20 six, every one outside, 10-22 five, every one outside, 10-29 fourteen, every one outside, 11-01 fifteen, every one
  outside, 11-05 four, every one outside, and 11-17 two, both outside. So the corpus figure is now **212: 204 outside,
  8 inside**.
- the **CAVE** claim — "no genuine cave falls inside the opener window". **STILL UNBROKEN** at
  twenty-three sessions, and it is the one the section's sentence rests on. All eight hits are `minDepth`
  1, i.e. dimples; every session from 07-28 to 10-03, and 10-12, 10-20, 10-22, 10-29, 11-01, 11-05 and 11-17, has `min_depth_ge_2` **0** (08-19 is only where
  the in-opener exception list starts); and the corpus
  holds **two** genuine caves in 3392 player-rounds — the original one and 10-09's (pinglamb,
  `replay-2026-10-09-01.ttrm` round 5, lock 55) — neither of them in an opener. 10-09 is the first
  session since 07-24 — the one holding the original cave — with `min_depth_ge_2` above zero, and it carries no in-opener exception, so
  the test's coupling (an exception-carrying session must have no genuine cave) is not engaged.
  None of 09-10, 09-17, 09-18 or 09-19 added an exception, so the SHAPE list sat
  at five for four sessions while its denominator grew fourfold; 10-03 takes it to seven, 10-09
  leaves it there, 10-12 takes it to eight and 10-20, 10-22, 10-29, 11-01, 11-05 and 11-17 leave it there.

  So harddrop's filing of the technique under `Mid-game T-Spin setups` is still a measurement and
  not a citation — what was lost is the right to state it as an absolute over the *raw width
  column*, which is the trap `width_ge_3` sets everywhere else in this file arriving from a new
  direction.

Four of the first five hits are clearly not short-prefix artefacts: those rounds verify to locks 62, 64,
49 and 45 against spins at 20, 17, 11 and 18. **The fourth is the one to read carefully** —
`replay-2026-08-25-06.ttrm` round 3 has its spin at lock 18 with the prefix verified to exactly 18,
i.e. ON the boundary. The reconstruction check licensed that lock, so it is a real detection and
not a guess, but it is *not* ruled out as a prefix-edge effect the way the others are. **The fifth
exception is what that note was waiting for, and it answers the question the other way**: 09-03's
hit is also at lock 18 but its prefix runs to 45, two and a half times past the spin, so it is ruled
out as an edge effect exactly as the first three are. 08-25's boundary case therefore stays a single
unexplained instance rather than becoming a pattern, and the edge suspicion is **not** raised.
All eight are pinned in `openers.test.ts` as `CAVE_IN_OPENER_EXCEPTIONS`, a **named exception
list** rather than a relaxed bound (following `DT_ORDER_IN_OPENER`), so a new one — or any of
these moving — fails and has to be investigated instead of absorbed. **What makes that a list and
not a bound in disguise is structural, and you can see it by reading the assertion**: it compares
each player's `in_opener` against *the number of entries naming that session and that player*, so a
phantom entry fails by construction (`known` exceeds a count the data does not support) and a
deleted real hit fails the same way from the other side. A bound — `in_opener <= 2` — would be
satisfied by any in-opener hits anywhere in the corpus; this is satisfied only by these eight.
Note what is deliberately *not* claimed here: nothing in the repo re-runs a mutation over this, so
the evidence is the shape of the assertion, not a mutation score. **The cave claim is now
enforced rather than commented**: a session
carrying an in-opener exception must have `min_depth_ge_2 === 0`, so the two claims can never be
separated by session without the test saying so. That 08-19's two hits share a file, sit in
consecutive rounds and take one player each was recorded **with no proposed mechanism** — and
08-25's two are the reason that restraint was right: they are both one player's, in two *different*
files, so whatever pattern the first pair looked like, it is not that one. 09-03's fifth is a third
shape again — a lone hit, the other player, its own file. 10-03's two are one player's, in two
files, on the same lock. 10-12's eighth is a lone yachi hit on that same last lock, 21 — the
third there, which is the window's edge rather than a mechanism. Two events were not a pattern;
eight events across four shapes are still not one.

`ordering_full_round` is **not** the mid-game counterpart and must not be read as one — it applies
the *same* window (0-based locks 0-21, see the lock-numbering note above) and only drops the verification requirement, so its numbers are within a
round of `ordering`'s rather than identical, which is the whole of what dropping verification buys:
**1958 / 1873 / 88** against `ordering`'s **1948 / 1863 / 88** (rounds with both · C-Spin order ·
DT order, summed over the twenty-three committed artefacts). Ten extra rounds clear the window
unverified: 08-01's one, which stood alone from six sessions through twelve, plus two from 09-18,
one from 09-19, one from 10-12, one from 10-22 (pinglamb's), two from 11-01 (one each), one from
11-05 (pinglamb's) and one from 11-17 (yachi's); 10-03,
10-09, 10-20 and 10-29 add none. (This sentence still said 「one extra round」 for the two
sessions after 09-18 and 09-19 landed — 冇第二份 again, a count re-derivable from the artefacts
that nobody re-derived.) It answers "did the verified prefix
manufacture this", not "what happens later in the round" — and the answer being *a handful of
rounds*, not zero, is what makes it evidence instead of a tautology.

**The mid-game denominator is 97 rounds corpus-wide, so it is printed as counts and never as a rate**
— rounds usually end before accumulating both spin types that late, and the verified prefix truncates
what is left. Same rule 全消 follows for its 3-12 round denominators; two of the twenty-three sessions
(07-24, 08-01) have no such round at all, which renders as an absence rather than a zero.

New claim families go at the **end** of `generators.py`. `build_claims` numbers claims in FAMILIES
order, prose cites those ids, and a shifted id still resolves — to the wrong claim. Nothing checks
that.

**A new `SECTIONS` entry must also be placed in `skeleton.LAYOUT` or named in `SELF_INSERTING`,
and a CONDITIONAL section belongs in the latter.** `skeleton._check_coverage` refuses to emit
otherwise, which is how 2026-08-14 — the first session created after 全消 shipped — failed at step
6 of `bin/new-session` with `build_report.SECTIONS owns ['perfect-clear'] but LAYOUT does not place
it`. The fix is `SELF_INSERTING`, not `LAYOUT`: `generators.perfect_clears` emits nothing for a
session with no All Clear, so `pc_section.build` returns `None`, and an unconditional empty region
in the skeleton would then trip `render`'s stale-region guard on that session instead. Same shape
as `forecast` and `openers`.

A `SECTIONS` entry's anchor must be a **marker comment**, not a `<section id=…>` tag. `<section
id="coaching">` lives inside the coaching region, so anchoring there inserts the new block into a
span a later pass rewrites: `build_report` prints `inserted: <name>` and the finished file contains
nothing at all.

## 一個 quantizer,三條規則 —— 邊條規則有數撐住,係度出嚟嘅

**印出嚟嘅數要縮短,縮短就要有規則,而條規則淨係得一樣嘢守住:corpus 入面有個值令兩條規則
答案唔同。** 冇咁嘅值,條規則就係一句 comment —— 換咗佢,byte-identity gate、ledger 重生、
report 重 render 全部照綠,因為佢出嘅嘢一個 byte 都冇變。`forecast_section` 用 `:.0f`
(round-half-even)印一個周圍都 floor 嘅 ratio,冇人見到,就係因為冇一個 ratio 啱啱落喺半格上面。

`pipeline/check_rounding.py` 逐個 site 答兩條問題,第二條先係之前冇人問嘅:

1. **條規則有冇被行使過?** 把每一個記低咗嘅 call 用另外兩條規則重播。有 call 出唔同嘅字,
   就係 corpus 分得開,條規則有 artefact 撐住。
2. **條規則有冇宣告過?** `fmt.quant` 收 rule 做參數,所以每個 call 都講明自己要邊條。冇宣告
   嘅 site 根本查唔到,而 `_uncovered` 當佢係 failure,唔係當佢唔存在。

**佢做唔到嘅嘢,照直講** —— 佢分唔到一條**宣告咗嘅方向啱唔啱**。「27 locks against 81」有規則、
一致地applied、方向錯。佢報邊啲 site 有數撐住、邊啲係靠信,揀方向仍然係人手判斷,寫喺 call
旁邊。

七個 helper,一個 quantizer:`quant`(x1000 整數)、`quantf`(float,弱啲,因為個 input 已經
甩咗 bit)、`permille`(num/den 出 x1000)、`mean_x1000`,加上 `r1`/`r2`/`r3`/`bound2`/`pct1`。
**呢個 rule 之前有六份 copy** —— `fmt.r1`/`r2`、`generators._one_dp`/`_two_dp`、
`intense_round._r1`/`_r2`、三份一模一樣嘅 `_pct`、`build_round_table.ratio`/`pct`、
`opener_section._share` —— 每份自己 spell `x // 100 / 10`。Copy 就係點解條 convention 只可以
被記錄、唔可以被 enforce:一條規則住喺六個地方就有六個 site,而佢哋一致與否冇嘢守住。全部
consolidate 之後七份 artefact、七份 report 同 ledger **全部 byte-identical**,呢個就係 control。

一次 sweep 行晒全部 session,行到 **<!--round:figures-->105132<!--/round:figures--> 個
quantized figure、<!--round:sites-->92<!--/round:sites--> 對 (site, helper)**:
<!--round:enforced-->67<!--/round:enforced--> 個有 corpus 撐住,
<!--round:ontrust-->25<!--/round:ontrust--> 個至少有一對規則分唔開。四個 `_pct` 兩個方向都靠信,
而且係**結構性**咁靠信 —— 餵入去嘅 per-mille 已經 floor 咗,所以第二次 quantize 係精確嘅,
條規則永遠行使唔到:呢五對唔會因為多幾個 session 而變。

**2026-10-11 嘅 攻擊由邊度嚟 section 加咗 18 對 (site, helper),全部嚟自 `attack_section`,唔係因為
加咗 session。** 14 對有 corpus 撐住；4 對(`app`、`apl`、`lpp`、`app_w` 嘅 `quant`)靠信,原因同
上面幾個 `_pct` 一樣:`permille` 已經 floor 咗,再 `quant` 去三個位係精確嘅,所以呢四對都係結構性
咁靠信,多幾個 session 都唔會變。上面嗰幾個 fragment 嗰陣由 22 / 15 / 7 跳到 40 / 29 / 11,就係呢 18 對(之後再郁嘅,見下面 10-29 嗰段之後)。

**但第六對會,而且已經變咗七次 —— 呢個先係「有冇數撐住」點解要度而唔係估。** `records._dp1`
喺七個 session 之下分得開 floor 同 ceil(當時 14 個 call),分唔開 floor 同 round(0 個
call)。冇人郁過一行 code,一路加 session 落去,兩欄都郁:ceil 嗰欄而家係
<!--round:dp1-split-->32 個 call<!--/round:dp1-split-->,而 round 嗰欄行過
0 → 10 → 24 → 0 → 14 → 15 → 0 → 19 → 0 → <!--round:dp1-round-->32 個 call<!--/round:dp1-round-->。

**第十三個 session 將佢由 enforced 打返落「靠信」,第十四個又推返上去——同一個 site,兩個方向,
三次。** 「真正 enforced,唔再係靠一欄撐住」嗰句喺十二個 session 之下係啱嘅:當時 round 嗰欄
係 24,兩條 alternative 都逐個 call 分得開。09-19 加咗 150 局之後 round 嗰欄歸零,即係話 corpus
入面再冇一個 `_dp1` 嘅 call 令 floor 同 round 出唔同嘅字;09-18 加多 127 局,佢又返到十幾個
call。所以「有一個 alternative 分得開」唔算數,**每一個 alternative 都要分得開**先報 ok ——
而一個今日靠信嘅 site,唔代表佢永遠靠信,反之亦然,呢句嘅**兩個方向而家都有實例**,而且係同
一個 site 來回行咗兩轉:條 rule 一路都係嗰條,郁嘅係啲數。

**兩次之間仲有樣嘢要分開睇:郁嘅係邊個 session,唔係「幾多局」。** 09-19 一百五十局令佢跌落靠信,
09-18 一百二十七局令佢升返,兩晚大細差唔多而方向相反 —— 所以呢一欄唔係「局數夠多就分得開」,
係嗰批數啱啱好落喺半格上面定唔落,而咁樣嘅嘢冇得預。

**第十五個 session(10-03)冇郁到佢嘅類別:round 欄 14 → 15,enforced 16、靠信 6 同十四個
session 一樣。**點解佢
咁易郁:`_dp1` 嘅 call 全部係 `records.py` 嘅 `sd_short` 同 `sd_long` 兩個 **corpus-wide** 數,
每份 report 嘅 footnote 印一次,所以 30 個 call 其實係 15 個 session × 同一對數。成欄由兩個數
話事,即係個 SD 啱唔啱好落喺半格兩邊;邊一晚、幾多局都唔係原因。上面「郁嘅係邊個 session」
嗰句應該咁讀:郁嘅係 corpus 加咗嗰晚之後嘅兩個 SD。

**第十六個 session(10-09)又將佢打返落靠信 —— 同一個 site 第四次轉類別。** round 欄 15 → 0,
enforced 16 → 15,靠信 6 → 7;ceil 欄 30 → 32 個 call,即係 16 個 session × 同一對數。上面嗰段
講嘅機制完全照用:加咗 10-09 之後 corpus-wide 嘅 `sd_short` 同 `sd_long` 啱啱好冇一個落喺
floor 同 round 會出唔同字嘅半格上面,所以成欄一齊歸零。102 局唔係原因,10-09 本身亦唔係;
係個 SD 郁咗,而 SD 係成個 corpus 嘅。

**第十七個 session(10-12)又將佢推返上 enforced —— 同一個 site 第五次轉類別。** round 欄
0 → 17,enforced 29 → 30,靠信 11 → 10;ceil 欄 32 → 34 個 call,即係 17 個 session × 同一對數。
(29 同 11 已經包埋上面 2026-10-11 加嘅 18 對,所以同 10-09 嗰段嘅 16 / 15 / 7 唔可以直接比。)
17 啱啱好係 34 嘅一半:加咗 10-12 之後 `sd_long` 係 13.8603,floor 出 13.8、round 出 13.9,而
`sd_short` 嘅 62.9311 兩條規則都係 62.9 —— 即係每份 footnote 嗰對數入面一個分得開、一個分唔開。
55 局,大細得 10-09 一半左右,照樣將佢推返上去:又一次唔係局數,係個 SD 落喺半格邊一邊。

**第十九個 session(10-22)將 `_dp1` 拆開做兩個 site,所以上面條鏈最後一格同之前嘅格唔係同一樣嘢。**
加咗 10-22 之後 footnote 嗰對數係 63.7 同 14.1(floor),而 63.7 / 14.1 floor 出 4.5,大過未
round 嘅 4.4948 —— `_check_sd_ratio` 拒絕咗份 footnote,因為「足足細咗 4.5 倍」講多咗。分母係
跌勢嘅細嗰頭,floor 佢就係誇大個跌幅,所以而家 `sd_long` 行 `records._dp1_up`(ceil,14.2),
`sd_short` 留喺 `records._dp1`(floor)。即係話 `_dp1` 由「19 個 session × 一對數」變成
「19 個 session × 一個數」:佢兩欄而家都係 19,全部分得開,所以 enforced;新嘅 `_dp1_up` 嘅
round 欄係 0(14.1x 嘅 ceil 同 round 都出 14.2),入咗靠信,呢個就係 site 數 40 → 41、靠信
10 → 11 嘅來源。之前嘅 0 → 10 → … → 18 係嗰對數合埋嘅紀錄,唔可以同最後嗰個 19 直接比。

**第二十個 session(10-29)又將 `_dp1` 打返落靠信 —— 同一個 site 第六次轉類別,而且係拆開之後第一次。**
`_dp1` 而家淨係印 `sd_short`,加咗 10-29 之後係 63.4499,floor 同 round 都出 63.4,所以 round 欄
19 → 0,enforced 30 → 29,靠信 11 → 12;ceil 欄係 20 個 call,即係 20 個 session × 一個數。`_dp1_up`
(`sd_long` 14.2846,ceil 同 round 都出 14.3)冇轉類別,照舊靠信。拆開之前成欄由兩個數話事,一個分得開
就撐得住;拆開之後得一個數,佢一落喺半格嘅同一邊,成個 site 就跌落靠信 —— 即係拆開令呢欄更易轉類別,
唔係更穩。

**第二十一個 session(11-01)又將 `_dp1` 推返上 enforced —— 同一個 site 第七次轉類別。** 加咗 11-01 之後
`sd_short` 係 63.5636,floor 出 63.5、round 出 63.6,所以 round 欄 0 → 21,即係 21 個 session × 一個數,
個個都分得開;enforced 69 → 70,靠信 25 → 24(呢對數已經包埋下面 2026-10-30 加嘅 53 對,所以同上面
10-29 嗰行嘅 29 / 12 唔可以直接比)。`_dp1_up`(`sd_long` 14.49,ceil 同 round 都出 14.5)照舊靠信。
130 局,corpus 第三大,但原因同之前六次一樣:唔係局數,係加咗佢之後嗰個 corpus-wide SD 落喺半格邊一邊。

**第二十二個 session(11-05)冇郁到 `_dp1` 嘅類別。** 加咗 11-05 之後 `sd_short` 係 63.2557,floor 出 63.2、
round 出 63.3,所以 round 欄 21 → 22,即係 22 個 session × 一個數,個個都分得開,照舊 enforced;`_dp1_up`
(`sd_long` 14.1838,ceil 同 round 都出 14.2)照舊靠信。enforced 同靠信兩個數都冇郁。

**第二十三個 session(11-17)又將 `_dp1` 打返落靠信 —— 同一個 site 第八次轉類別。** 加咗 11-17 之後 `sd_short`
係 63.2407,floor 同 round 都出 63.2,所以 round 欄 22 → 0,enforced 66 → 65,靠信 24 → 25;ceil 欄係 23 個 call,
即係 23 個 session × 一個數。`_dp1_up`(`sd_long` 14.4919,ceil 同 round 都出 14.5)照舊靠信。24 局,corpus 最細嘅一晚,
同 130 局嘅 11-01 一樣郁得到佢:原因照舊唔係局數,係加咗佢之後嗰個 corpus-wide SD 落喺半格邊一邊。

**第二十五個 session(11-23)之後 `_dp1` 仍然係靠信。** `sd_short` 係 63.0153,floor 同 round 都出 63.0,round 欄 0,ceil 欄
25 個 call;`_dp1_up`(`sd_long` 14.375,ceil 同 round 都出 14.4)照舊靠信。11-19 嗰晚冇單獨量過,所以佢有冇令 `_dp1` 中途轉過類別
係唔知,唔好當佢冇轉過。

**2026-10-30 嘅 每粒攻擊 section 再加咗 53 對 (site, helper),全部嚟自六個 `app_*` module,冇加
session。** 上面幾個 gated fragment 而家嘅數就係咁嚟;總數唔喺呢度再寫,淨係住喺嗰幾個 fragment。

**同一個 session 入面,兩個 gated 嘅數一個 byte 都冇郁,而佢哋數緊嗰個 set 換咗兩個成員 ——
呢個先係今次最值得記低嘅嘢。** 上面段嗰兩個 fragment(enforced 同 ontrust)十二同十三個
session render 出嚟嘅字一個 byte 都冇分別,兩個都有 renderer、都有 byte-compare、都綠。
但入面換咗兩個成員:`records._dp1` 由 enforced 跌落靠信,而 `forecast_pooled.homogeneity_p`
由靠信升上 enforced(佢個 round 欄由 0 變到分得開)。一減一加,個總數啱啱好唔郁。

**而第十四個 session 郁法又唔同:enforced 嗰個加一,靠信嗰個冇郁,而 (site, helper) 嘅總數
加一。** 兩件事一齊發生:`records._dp1` 由靠信升返上 enforced(即係上面講嗰個第三次反覆),
而**多咗一個之前冇出現過嘅 site —— `forecast_section._num`**。佢一直都喺 code 入面,不過
之前十三個 session 冇一個嘅數據行到嗰條 path;09-18 嘅 forecast section 印到嗰個數,佢先第一次
有 call(得兩個,兩條 alternative 都分唔開,所以佢入咗靠信嗰欄)。一升一新,所以 enforced 加一
而靠信維持原數。

**呢個係第三種郁法,而頭兩種都估佢唔到。** 十三個 session 嗰次係 set 換咗成員而總數唔郁;
十四個 session 呢次係 set 多咗一個成員,而嗰個成員係新嘅 —— 唔係邊個 site 轉咗類,係
corpus 第一次行到嗰個 site。所以「個總數郁唔郁」同「個 set 郁唔郁」之外,仲有第三個問題:
**個 set 嘅範圍本身會唔會大咗**,而一個 site 有幾多個 call 係數據話事,唔係 code 話事。
三種都唔可以由嗰兩個數字讀返出嚟,所以要知邊幾個 site,唯一嘅路仍然係行 `check_rounding`
睇逐個 site 嘅 `ok` / `--`。

(順帶一提,寫呢一段嘅第一稿喺呢度再抄多次嗰兩個數,即刻俾 `check_rounding` 打回頭——
「exactly one pair per document」。即係話「一個量得一個屋企」呢條規則,喺講緊「個數唔夠睇」
嘅段落自己身上都要守,而且今次係 gate 而唔係人捉到。)

呢個正正就係 `check_equiv_coverage` 用 **verdict SET** 而唔用百分比嘅理由,原文寫喺嗰個 gate
自己嘅 docstring:「a scalar gate of ANY shape — a floor, a byte-compared percentage, a delta
bound — is structurally blind to the exact edit that motivated this work」。嗰度講嘅係 hand-claim
coverage,今次同一件事發生喺呢一節自己嘅 fragment 上面。可以做嘅嘢:讀呢兩個數嘅時候,唔好當佢
哋係「邊幾個 site 有數撐住」嘅答案,佢哋淨係個數;要知邊幾個,行 `check_rounding` 睇佢逐個
site 嘅 `ok` / `--`。要 gate 住個 set 就要 emit 個 set,而呢個未做。

**呢一段自己中過一次同款嘅招,而且係第十個 session 先照出嚟。** 上面兩個數本來得一個
fragment(`round:dp1-split`),render 出嚟嘅係 **ceil** 嗰欄,但包住佢嗰句講嘅係 **round** 嗰
對——即係話個 fragment 有 gate、有 renderer、每次都啱,而佢隔籬嗰句描述緊另一個量。八個 session
嗰陣 round 嗰欄仲係 0,兩句都啱得晒,睇唔出;第十個 session 一到,round 變 10 而 ceil 變 20,
嗰句就靜靜咁攞住 20 去講一件 10 嘅事。呢個就係 CLAUDE.md 自己寫過嘅
「a fragment pair whose sentence asserts a relation between them is not made safe by both
fragments being gated」,不過今次連「pair」都冇——係一個 fragment 頂兩個位。而家兩欄各自有 fragment,
一句講邊欄就印邊欄。

**個 key 一定要係 (site, helper) 而唔係 site。** `build_round_table.ratio` quantize 兩次(一次
per-mille、一次 quant),同一個 site 名;淨係用 site 做 key 嘅話第二次會冚咗第一次,個 summary
就報 7 954 而個 trace 有 11 554 —— **靜靜咁跌咗自己已經記低嘅 3 600 個 call**,而個數字讀落
完全正常。

**個 scanner 自己中過同一個窿,而且係第一次行就中。** 條 pattern 本來係 `//\s*\d`,讀落似
「integer division」但唔係:`opener_section._share` 用 `num * 1000 // den` floor,除嘅係一個
**名**,所以個 scan 報咗嗰個 module 乾淨,而成個 約 convention 靠住嗰個 floor 完全冇睇過。
而家係淨一個 `//`,over-report,每個 index 減半同每個毫秒轉換都要入 `EXCUSED` 連理由 ——
**over-report 先係佢應該壞嘅方向**。`EXCUSED` 用**函數名**做 key 唔用行入面嘅 substring:
一個 substring excuse 會靜靜咁擴大(寫嚟 excuse 一個 `// 1000` 嘅,連之後任何人加嘅
`// 1000` 都一齊 excuse 埋),而**一條配唔到任何嘢嘅 excuse 都係 failure**,因為一份開始講大話
嘅 list 同一份冇講大話嘅睇落一模一樣。

## 約 means the floored value — everywhere, and it is gated

`pipeline/fmt.py` floors; every generator uses it. Hand-written text is where a *rounded*
figure gets in, and it did: for weeks 約262.6 (C009/C010) and 約262.5 (G017) were the same
`vs_x1000 == 262582`, in one report. 45 figures across both sessions were rewritten on
2026-07-26 — Cantonese, `english_gloss` (which ships inside the claims island, so it is just
as published), and the prose typed straight into `report.html`.

`pipeline/check_prose_figures.py` is now the gate: it resolves every 約 / `~` / `≈` figure
against `facts.json` and fails when no datum *floors* to it but one *rounds* to it. Run it on
any session whose prose changed:

```bash
python3 -m pipeline.check_prose_figures sessions/<date>/report
```

Notes for future prose: a figure the checker cannot resolve is reported, not failed — sums and
differences legitimately print values no single datum produces. Figures in minutes are skipped
(a different divisor). `check_claims` will never catch this class, because every predicate
compares the integer, not the printed text.

**The gate used to skip the generated ledger, on the grounds that the generators floor by
construction. They did not.** Several families formatted the Cantonese with `_one_dp`/`_two_dp`
and the `english_gloss` with a bare `:.1f`, so one claim published 約167.9 and "VS 168.0" for
the same datum across all three sessions; the flat-rate family printed "差距唔夠 0.01 / under
0.01" for a bound its lemma only proved at 0.015 — a sentence strictly stronger than its proof.
Fixed 2026-07-28: every printed figure goes through a helper, and `_bound_dp` **ceils** because
an upper bound is the one figure that must round the other way. `check_prose_figures` now scans
every ledger, and its datum pool includes the derived quantities a generator can legitimately
print (per-round means, and the won/lost per-piece rates) — without them a correctly floored
rate resolves against no datum, collides with some unrelated datum's rounded rendering, and the
gate cries wolf at exactly the figures it just added.
