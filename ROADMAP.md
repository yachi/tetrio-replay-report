# Plan: `tetrio-replay-report` — a repo that turns a batch of .ttrm replays into a proof-backed Cantonese report

Decisions locked: **public repo**, **everything included** (replays + reports + full pipeline), goal = **repeatable: drop in a batch of replays → get a report**.

> **呢個 header 之下、去到「## 7. Open risks」為止,係 2026-07 寫嗰份原始計劃,照原文留低做記錄,
> 唔會改成今日份 tree。所以嗰個 tree diagram 同 reuse audit 表入面有幾個名而家已經唔啱:
> 兩個 `report/` 嘅 `codegen_dafny.py` 同兩個 session-local `build_proof_map.py` 喺 2026-08-16
> 刪咗(`d7e6384`,四個檔;`sessions/2026-07-24/proof/codegen_dafny.py` 係第三個,留低,見
> 「跟手要決定嘅三樣」item 3),
> emitter 係 `pipeline/codegen.py`;`check_claims.py` 唔再係「argv,原樣重用」——佢一度變成八份
> byte-identical 嘅副本,而家淨返一個 module(`python3 -m pipeline.check_claims`)。要睇今日嘅
> 結構,睇 CLAUDE.md,唔好睇呢一段。

## 0. What the repo is

Not an archive with two reports in it. A **tool** (`pipeline/`) plus **data** (`sessions/`), where adding a session is one command plus an optional prose pass.

```
tetrio-replay-report/
├── README.md                  # what it is, honest trust chain, how to run
├── LICENSE                    # MIT for code (data note in README)
├── .gitattributes             # *.ttrm linguist-vendored + -diff (65k-char single-line JSON)
├── .gitignore                 # .playwright-cli/ __pycache__/ .playwright/ shots/ *.zip
├── pipeline/
│   ├── extract.py             # extractor A (python)      — parameterized by session dir
│   ├── extract2.ts            # extractor B (typescript)  — independent impl, diff gate
│   ├── claims/
│   │   ├── generators.py      # ~20 claim FAMILIES (the core new work — see §2)
│   │   ├── dafny_lib.py       # generic emitters harvested from codegen_dafny.py
│   │   └── build_claims.py    # facts.json → claims.json (canto + python_check + dafny body)
│   ├── codegen_dafny.py       # claims.json → Facts.dfy + Claims.dfy   (already data-driven)
│   ├── check_claims.py        # python_check gate
│   ├── build_proof_map.py     # verifier output → proof map (never aspirational)
│   ├── build_report.py        # facts + claims + proof map + prose → report.html
│   ├── templates/             # design system, SVG chart renderers, appendix (from session-1/2 HTML)
│   ├── mutation_test.sh       # anti-vacuity gate
│   └── gen_consistency.sh     # codegen byte-identity gate
├── sessions/
│   ├── 2026-07-22/  replays/*.ttrm  facts.json  claims.json  dafny/  prose/  report.html
│   └── 2026-07-24/  (same shape; also keeps the lighter report-2026-07-24.html)
├── tools/analyzer.html        # standalone drop-a-.ttrm analyzer (client-side)
├── docs/                      # GitHub Pages: index + one page per session report
├── bin/new-session            # the one command (see §3)
└── .github/workflows/verify.yml   # CI re-runs every gate on push (SHA-pinned actions)
```

## 1. Reuse audit (measured, not assumed)

| Component | Today | Repo |
|---|---|---|
| `extract.py` / `extract2.ts` | filename glob hardcoded per session | parameterize input dir + ordering rule → **reuse as-is** |
| `check_claims.py` | already generic (argv) | **reuse unchanged** |
| ~~`codegen_dafny.py` Facts emitter + helper lib~~ | ~~generic (`bal`, `sum_rf`, `sumsq_rf`, `max_pp_is`, `rmin_is`, `rmax_is`, `lb_max_is`, `variance`, `count_expr`)~~ | ~~**promote to `dafny_lib.py`**~~ — OBSOLETE 2026-08-16: the two `report/` copies of `codegen_dafny.py` were deleted by the 106-claim spec port, `dafny_lib.py` was never created, and the nine helper names in the middle column name nothing in the repo today. **Correction, same day:** an earlier version of this note said `codegen_dafny.py` "itself is gone", which is wrong and contradicted this document's own 「跟手要決定嘅三樣」 item 3 — `sessions/2026-07-24/proof/codegen_dafny.py` survives, and it is the corpus's last session-local emitter. It is a cross-check artefact carrying no published badge, and removing it is a live contract decision, not a tidy-up. **決定咗 2026-08-18:留 —— 理由喺「跟手要決定嘅三樣」item 3 原址,量過先寫。** |
| `codegen_dafny.py` claim bodies | **hand-written `bC001…bR024` per session** ← the bottleneck | replaced by generators (§2) |
| Claim text + predicates | hand-written by 2 opus agents per session | auto-generated for ~85%, agents add flavor |
| `mutation_test.sh` / `gen_consistency.sh` / `build_proof_map.py` | near-generic | parameterize paths → **reuse** |
| report HTML | prose+layout hand-built per session | split: auto layer (scoreboard, match cards, charts, appendix) + prose layer |

## 2. Core work: claim generators (the thing that makes it repeatable)

One generator = one claim family = works on every future session. Each emits all three artifacts so nothing is hand-written downstream:

```python
class Generator:
    def find(facts) -> list[Params]      # locate the instances in THIS session (argmax, streak scan, …)
    def canto(p)   -> str                # 口語廣東話 sentence, with 約 + floor convention applied
    def check(p)   -> str                # python_check expression (integer-only)
    def dafny(p)   -> str                # lemma body via dafny_lib helpers
```

Families harvested from the 52 existing claims (each already proven twice):

**Structural / score** — series result; round-win totals; per-match final scores; sweeps (5-0) and who owns them; deciders (full-length matches); match-win order.
**Superlatives** — session-max single-round APM / VS / spike / combo / B2B / T-spins; longest & shortest round; highest match-level APM; per-player maxima. (`max_pp_is` / `rmin_is` / `lb_max_is` already exist.)
**Streaks** — longest consecutive round-win run, with the cross-match-boundary disclosure baked into the wording (session-2 review finding, now permanent).
**Pressure / comeback** — rounds won while facing more queued attack; queued-vs-materialized cancellation totals (semantics enforced in wording, not left to a writer).
**Player aggregates** — totals & per-piece rates for attack, quads, T-spin subtypes, all-clears, holds, finesse faults/perfects, inputs; kills.
**Consistency** — integer variance identity `n·Σx² − (Σx)²` comparisons (already integer-only).
**Situational** — fast-round (<40s) records, high-APM-round records, bounce-back-after-loss rates, sweep-match collapse stats.

Guardrails encoded once, so past bugs cannot recur:
- floor convention for 「約N秒」 (session-2 minor m5)
- streak wording must disclose match boundaries (session-2 minor m2)
- queued vs materialized garbage phrasing (session-1 recurring)
- no simplified glyphs in generated text (assert on output)
- kills ≡ round wins in 1v1 — never presented as independent corroboration (session-2 minor m3)

**Validation gate for this refactor:** regenerate both existing sessions with the generators and diff against the committed hand-made ledgers. Target ≥85% of the 52 claims reproduced with an equivalent predicate; the remainder stay as per-session bespoke entries. This is the phase's acceptance test — no hand-waving.

## 3. The one command

```fish
bin/new-session sessions/2026-08-01 ~/Downloads/replay-batch/
```
Runs, failing loudly at the first bad gate:
1. copy/normalize replays → `sessions/<id>/replays/`
2. both extractors → `facts.json` + `facts2.json`, **diff gate**
3. `build_claims.py` → `claims.json` (auto families) + `check_claims.py` **100% gate**
4. `codegen_dafny.py` → `dafny/*.dfy`; `dafny verify` **0-errors gate**; `mutation_test.sh` **all-killed gate**; `gen_consistency.sh` **byte-identity gate**
5. `build_proof_map.py` → statuses from real verifier output only
6. `build_report.py` → `report.html` with charts, scoreboard, match cards, 52-row appendix — prose sections marked `TODO`
7. print a summary table + the paths

Then the optional prose pass (Claude Code, the phase that genuinely needs judgment): narrative beats + coaching recommendations written against the auto claims, re-run `build_report.py`. ~~The adversarial audit prompt ships in the repo as `docs/AUDIT-PROMPT.md` so the review loop is reproducible too.~~ **False, and it was never true** (2026-08-16): no commit in this repo's history has ever added that file, and `docs/` is `bin/build-docs`' generated Pages output, so a hand-written document there would not survive a rebuild anyway. The review loop is NOT reproducible from the repo — the two `sessions/*/report/audit-phase5.md` files are records of audits that happened, not a prompt anyone can re-run. Left as a real gap rather than quietly deleted: the sentence was aspirational when written and hardened into a claim by sitting there.

## 4. CI + Pages

- `.github/workflows/verify.yml`: on push/PR — install Dafny, then re-run for every session: extractor diff → `check_claims` → `dafny verify` → mutation test → consistency. **The repo's central claim is "these numbers are proven"; CI is what keeps that true.** Actions SHA-pinned.
- GitHub Pages from `docs/`: index listing sessions (date, players, result) → each report + the analyzer tool. Reports are already self-contained, so publishing is a copy.
- Badge in README: verification workflow status.

## 5. Migration of existing work

Both sessions land intact, then get re-verified through the new pipeline (their committed reports stay as-is; only the tooling path changes). Excluded from git: `.playwright-cli/`, `__pycache__/`, `.playwright/`, `proof/shots/`, `*.zip` (~11 MB of QA screenshots). Payload ≈ **17 MB / 83 files** — comfortable.

Session-2's `proof/` (the lighter 20-claim report and its Dafny layer) moves under `sessions/2026-07-24/` as a second artifact rather than being deleted.

## 6. Phasing

| Phase | Output | Ships when |
|---|---|---|
| P1 | Repo created, both sessions + reports + existing scripts committed, README, .gitignore/.gitattributes, Pages live | immediately usable as an archive |
| P2 | CI green: every gate re-runs on push for both sessions | proves the archive's claims stay honest |
| P3 | `pipeline/` extracted & parameterized; both sessions reproducible from it | tool separated from data |
| P4 | Claim generators + `build_claims.py`; ≥85% reproduction gate against existing ledgers | **new sessions become one command** |
| P5 | `build_report.py` templating; prose-only agent pass | full loop |

P1+P2 are mechanical. P4 is the real engineering.

## 7. Open risks — THREE OF FOUR RETIRED (audited 2026-08-16)

- **Third-party data** — **RETIRED.** README's "Credits & licence" credits both players by name and
  records that the replays are "published with the agreement of both players", plus an explicit
  request not to repurpose them to characterise either player out of context. The `--anonymize` flag
  was never built and no longer needs to be: it was insurance against *not* having consent, and the
  consent is recorded. ~~Worth a heads-up to them; README should credit both players. An
  `--anonymize` flag in the pipeline is cheap insurance if they'd rather not be named.~~
- **Generator coverage**: if a future session's drama doesn't fit a family, the pipeline still produces a valid report — bespoke claims are additive, never required. **Still true, and it is a standing design property rather than a risk to close.**
- **Dafny in CI** — **RETIRED, and the timing figure was wrong.** The version is pinned in
  `verify.yml` *and* sha256-pinned (`dafny-4.11.0-x64-ubuntu-22.04.zip`, against the signed release
  listing, and GitHub's asset digest agrees — the `22.04` is the asset Dafny publishes, not the
  runner, which has been 24.04 since 2026-08-18), which is stronger than the "pin the Dafny
  version" this asked for. ~~verify time is
  ~3-5s per session~~ — measured, it is **3.8s (07-24, 52 lemmas) to 8.3s (07-22, 54 lemmas)** at
  `--cores 4`; see the SMT-vs-Dafny table in CLAUDE.md. The conclusion ("CI stays fast") survives;
  the number did not, and it is the number someone would budget against.
- **`.ttrm` churn** — **RETIRED.** `.gitattributes` carries `*.ttrm linguist-vendored` and
  `*.ttrm -diff`, and has since grown the same treatment for generated Dafny, `facts*.json`, the
  reports, `claims.smt2`, and the extracted board JSON.

---

## P4 — DONE (2026-07-25)

Claim generators shipped. A session's ledger and its Dafny proofs are now generated from
`facts.json` by `bin/new-session`; only the Cantonese prose still needs a person.

**Design.** A family never writes a predicate string. It builds a *spec* (a nested dict
in `pipeline/claims/spec.py`) which is rendered to a Python predicate and to a Dafny
`ensures` clause by two backends, so the checked statement and the proved statement
cannot drift apart. 32 families live in `pipeline/claims/generators.py`.

**Measured coverage** (`pipeline/claims/equiv.py`). Comparing generated to hand-written
predicates by string is useless — every predicate is True on the real data. Instead every
single-value mutation of the dataset is applied (exhaustive: 4,440 sites for the 7-match
session, 7,019 for the 10-match one) and a hand claim counts as covered only when a
generated claim's truth is impossible without it, and both are falsifiable somewhere.

| Session | Coverage | `--two-site match` | `--two-site round` | Identical behaviour |
|---|---|---|---|---|
| 2026-07-22 | 43/53 testable = **81%** | 42/53 = **79%** | 42/53 = **79%** | 24 |
| 2026-07-24 | 48/50 testable = **96%** | 48/50 = **96%** | 47/50 = **94%** | 29 |
| 2026-07-28 | 10/10 testable = **100%** | 6/10 = **60%** | 6/10 = **60%** | 2 |
| 2026-08-01 | 13/13 testable = **100%** | 12/13 = **92%** | 12/13 = **92%** | 1 |
| 2026-08-09 | 9/11 testable = **82%** | 8/11 = **73%** | 8/11 = **73%** | 0 |
| 2026-08-14 | 16/19 testable = **84%** | 13/19 = **68%** | 13/19 = **68%** | 1 |
| 2026-08-19 | 14/17 testable = **82%** | 13/17 = **76%** | 13/17 = **76%** | 1 |
| 2026-08-25 | 14/17 testable = **82%** | 13/17 = **76%** | 13/17 = **76%** | 1 |
| 2026-09-03 | 13/16 testable = **81%** | 11/16 = **69%** | 11/16 = **69%** | 2 |
| 2026-09-10 | 13/16 testable = **81%** | 13/16 = **81%** | 13/16 = **81%** | 2 |
| 2026-09-11 | 12/15 testable = **80%** | 12/15 = **80%** | 12/15 = **80%** | 2 |
| 2026-09-17 | 13/16 testable = **81%** | 12/16 = **75%** | 12/16 = **75%** | 2 |
| 2026-09-18 | 24/27 testable = **89%** | 24/27 = **89%** | 24/27 = **89%** | 2 |
| 2026-09-19 | 25/28 testable = **89%** | 25/28 = **89%** | 25/28 = **89%** | 2 |
| 2026-10-03 | 26/30 testable = **87%** | 25/30 = **83%** | 25/30 = **83%** | 2 |
| 2026-10-09 | 19/23 testable = **83%** | 17/23 = **74%** | 17/23 = **74%** | 4 |
| 2026-10-12 | 15/19 testable = **79%** | 13/19 = **68%** | 13/19 = **68%** | 3 |
| 2026-10-20 | 10/14 testable = **71%** | 9/14 = **64%** | 9/14 = **64%** | 3 |
| 2026-10-22 | 16/19 testable = **84%** | 14/19 = **74%** | 14/19 = **74%** | 3 |
| 2026-10-29 | 16/19 testable = **84%** | 14/19 = **74%** | 14/19 = **74%** | 3 |
| 2026-11-01 | 25/29 testable = **86%** | 24/29 = **83%** | 24/29 = **83%** | 3 |
| 2026-11-05 | 15/18 testable = **83%** | 13/18 = **72%** | 13/18 = **72%** | 3 |
| 2026-11-17 | 10/13 testable = **77%** | 8/13 = **62%** | 8/13 = **62%** | 3 |
| 2026-11-19 | 11/15 testable = **73%** | 9/15 = **60%** | 9/15 = **60%** | 3 |
| 2026-11-23 | 14/18 testable = **78%** | 12/18 = **67%** | 12/18 = **67%** | 3 |
| 2026-11-24 | 13/17 testable = **76%** | 11/17 = **65%** | 11/17 = **65%** | 3 |
| 2026-11-25 | 12/16 testable = **75%** | 10/16 = **62%** | 10/16 = **62%** | 3 |
| 2026-11-26 | 14/18 testable = **78%** | 12/18 = **67%** | 12/18 = **67%** | 3 |
| 2026-11-27 | 12/16 testable = **75%** | 10/16 = **62%** | 10/16 = **62%** | 3 |
| 2026-12-11 | 12/16 testable = **75%** | 10/16 = **62%** | 10/16 = **62%** | 3 |
| 2026-12-12 | 17/21 testable = **81%** | 15/21 = **71%** | 15/21 = **71%** | 2 |
| 2026-12-13 | 17/21 testable = **81%** | 14/21 = **67%** | 14/21 = **67%** | 3 |

Every cell is measured, and gated on push — see "Gating equiv.py coverage" below for what
that replaced. Claims no mutation can falsify are reported separately rather than counted
as covered.

**The ≥85% acceptance gate this phase set is not met by <!--equiv:gate-count-->25 of the 32<!--/equiv:gate-count--> sessions**, and
2026-07-22 — the session it was declared on — is one of them, at 81% rather than the 85%
recorded here for three weeks. That figure was a seeded draw; enumerating every
perturbation kind settles it lower. The gate is therefore restated as a measurement rather
than a threshold: no honest floor exists when one hand claim is worth 10.0 points on
2026-07-28, and a floor all twenty-four pass would sit at 60%. (The session count in that clause is
the ungated neighbour CLAUDE.md's 冇第二份 section names: it read 「eight」 for four sessions while
the fragment two lines above it moved every time. Re-derive it from the corpus, never carry it.)

2026-07-28 is the session where the two families' distinction bites: 10/10 = 100% on single
values, 6/10 = 60% under `--two-site`, because all four of its windowed claims survive every
single-value change. It is not an isolated artefact — <!--equiv:sf-match-->27 of the 32<!--/equiv:sf-match--> sessions lose
coverage under the second family at `match` granularity (and <!--equiv:sf-round-->28 of the 32<!--/equiv:sf-round-->
at `round`), and every claim that drops is a windowed or per-match one. See README's "Where this metric breaks down".

**Bugs this phase's own gates caught**
* the "only one decider" claim restated that match's score without proving it was the
  *only* one — fixed by adding a match-margin counter to the algebra
* `total_rounds` rendered to Dafny as a literal, making "50 rounds" the tautology
  `50 == 50` — real in Python, vacuous in Dafny; now the sum of the `nrounds` consts
* `Facts.dfy` emitted the whole dataset, leaving dead consts no lemma reads, so mutation
  survivors were meaningless — now only load-bearing data is emitted
* `+1` mutations could not kill values that are only constrained beyond a threshold; the
  operator escalates before calling a mutant a survivor (14/14 killed)

## P5 — DONE (2026-08-02); this header read 「in progress」 until 2026-08-16

Report templating: `build_report.py` generating the scoreboard, match cards, charts and
appendix from `facts.json` + the ledger, leaving prose sections as the only hand-written
part. That closes the loop from replays to published report.

**Shipped (2026-07-25): the `chart-data` island.** Every chart in the report — the per-match
scoreboard strip, the VS small multiples, the clear-type bars, the tape chart, the match
timeline — reads one JSON island that until now was written by hand. Nothing tied it to
`facts.json`, so a chart could disagree with the proved data and no gate would notice; in a
repo whose whole claim is "these numbers are checked", that was the largest remaining hole.

`pipeline/chart_data.py` derives it, `pipeline/build_report.py` injects it into a marker
region, and `--check` fails CI if the committed report differs from what `facts.json`
generates.

Validation, in the same style as P4:
* the generator reproduces both committed islands exactly on the first run — every count,
  every float — with a single addition: session 2026-07-22's island was missing `kills`
  (43/36), which 2026-07-24's already carried
* the drift gate was mutation-tested (perturb one committed value → `--check` exits 1;
  restore → 0), so it is not decorative
* both reports were re-rendered in a browser: 10/7 match cards, 10/7 small multiples, both
  charts, 110 badges, 54/52 appendix rows, 158/100 round rows, no console errors

**Shipped (2026-07-25): the hero and scoreboard**, and with it the prose split the rest of P5
follows. `pipeline/hero.py` derives the date, both player names and the series score from
`facts.json`; the headline, taglines, lede and the optional eyebrow kicker come from
`<report_dir>/prose/hero.json`. Derived values are HTML-escaped; prose is inserted raw because
it legitimately carries `<span class="hl-y">`, `<strong>` and badge spans.

Validation:
* both committed heroes were *extracted* into prose files and regenerated **byte-for-byte** —
  the migration only wrote a prose file where the round-trip was exact, so no prose was
  silently rewritten. The reports' only diff is the two marker lines.
* five adversarial probes, all caught: hero drift vs the committed report, a simplified glyph
  in prose, an empty prose field, a missing prose file, and a session whose replay timestamps
  disagree with the directory it was dropped into
* both heroes re-rendered in a browser: one `.hero`, correct eyebrow (including 07-24's
  第二回合 kicker), score in player order (6:4 / 3:4), taglines, and every badge resolving

**Shipped (2026-07-25): the match cards.** `pipeline/matches.py` generates the `match-copy`
island from `<report_dir>/prose/matches.json`; the card's numbers (score, winner, the
per-round pip trail) already came from the chart island.

The interesting part was what had to stop being code. Two editorial constants were baked into
each report's inline script — `m.index === 7` (which card gets the spotlight) and a literal
`data-claim="C026"` on every card's score — and they differed per session, which is a large
part of why the script could not be shared. Both are now `hero_match` and `score_claim` in the
prose file. The score itself is built from DOM nodes instead of an `innerHTML` string, and
reads `CD.players` by position rather than `m.score.yachi`, so that renderer no longer knows
who is playing. `chart_data` emits `players` for it.

Validation: both islands round-trip (the committed copy regenerates exactly); six adversarial
probes all caught (a match with no card, an unknown card index, an empty body, `hero_match`
out of range, a simplified glyph, and drift in the committed island); both reports re-rendered
— 10/7 cards, exactly one spotlight card at the right index, scores in player order with
07-22's C026 badge and none on 07-24, pip trails summing to 79/50 rounds, 110 badges, no
console errors.

**Shipped (2026-07-26): 全場之最 — the session records.** The generators already found every
session superlative; they were only readable as rows in the 52-row appendix, which is the wrong
form for a headline number. Nine stat tiles per session now carry them (single-round max VS,
APM, lines, spike, B2B, T-spin, combo, plus the longest and shortest round), ordered by how
much each measure actually says about who won the round — the paired AUC, so COMBO's tile comes
last rather than first.

Design references: Leetify's "NEW PERSONAL BEST" callouts (a superlative deserves a card, not a
table row) and Lichess's habit of stating the finding as a sentence under the figure. The form
follows the bundled `dataviz` procedure: a KPI row of stat tiles, no hover layer, proportional
figures (`tabular-nums` is for columns), identity as a coloured dot beside ink-coloured text,
and no new colours.

The load-bearing decision: **each tile's figure is read out of the claim's own spec** — the
operands of the equality Dafny proved — via `claim_cards.round_operand()`, never re-derived
from `facts.json`. Swap the literal in a spec and the tile changes with it; give a claim a spec
of another shape and it gets no tile at all rather than an invented figure. `match_apm_max` is
listed in the table on purpose so its exclusion prints in a footnote instead of vanishing. The
claim's full sentence sits under every figure, which is what keeps disclosures like
「呢個數字全場出現過 3 次」 attached to the number.

Also folded out: `pipeline/fmt.py` (the floored formatters) and `pipeline/claim_cards.py` (one
ledger + proof-map loader), both of which `build_round_table.py` now uses instead of its own
copies — its output verified byte-identical after the change.

This surfaced a **pre-existing inconsistency**, since fixed (below): the hand ledgers rounded
their 約 figures while the generated ledger floors them (C009 約262.6 vs G017 約262.5, one
integer).

## The 約 convention, enforced (2026-07-26)

45 rounded figures were rewritten to their floored values across both sessions — 25 + 6 in the
Cantonese and prose, 12 + 2 in `english_gloss`, which ships inside the claims island and is
therefore just as published. Every replacement was computed from `facts.json` and applied only
where the data gave exactly one floored candidate, so nothing but the last digit changed.

Three passes were needed, and each found what the previous one had missed — worth recording,
because the misses were all *scope* misses rather than logic errors:

1. one-decimal 約-figures in the ledgers and prose files
2. figures in seconds (「約128.6秒」 is the same artifact), and prose typed straight into
   `report.html` rather than into a prose file
3. two-decimal figures (`約1.84` — the pattern for one decimal never matched it) and the
   `~` / `≈` markers used in `english_gloss`

`pipeline/check_prose_figures.py` now closes the class instead of the instances: it resolves
every 約 / `~` / `≈` figure in every hand-written surface against `facts.json` and fails when no
datum floors to it but one rounds to it. Wired into CI per session. `check_claims` could never
have caught this — every predicate compares the integer, not the printed text.

**「every hand-written surface」 was the whole class only while every section had a ledger — corrected
2026-08-17 (`bd01eec`).** The gate strips generated regions (`check_prose_figures.py:171`,
`GENERATED.sub`) on the sound grounds that they are covered by the ledgers it scans. The two
QUARANTINED sections have no ledger **by design** — their data lives in `sessions/*/sim/*.json` — so
their 約-figures were covered by nothing at all, and `forecast_section.py`'s spread clause rendered
`f"爭大約 {ratio_lo:.0f}–{ratio_hi:.0f} 倍"`. `:.0f` is round-half-even, so a ratio of 4.6 printed
大約 **5** — above the value, the one direction 約 must never go. **Latent, not shipped**: every
committed `sim` width is 1, so every ratio is an exact integer (16 · 19 · 20 · 23 · 19; 08-14 renders
no clause) and floor, ceil and round agree on all of them.

**The rule went to the quarantine gate, not here, and that was decided by measurement.** Extending
`check_prose_figures` to the quarantined regions would have scored its five newly-visible figures as:
one **false FAILURE** (07-22's 16 is in the round pool and not the floor pool — that gate's exact
failure condition), two coincidental passes, two unresolved. Not one checked for the right reason,
because the ratio is DERIVED (`samp / sim`, from an artefact this gate never opens) and has no
counterpart in a pool built from `facts.json`. Making it work would mean a second implementation of
`_spread_clause` inside the gate. `check_forecast_section` already re-renders the region by calling
the section builder, so it owns the arithmetic by construction; the fix is `math.floor` / `math.ceil`
in the module that derives the number, and the mutant lives in that gate's `--selftest`.

**The generalisation is worth more than the fix**, and it is why `opener_section.py` came back clean
on the same audit while this did not: **a rounding rule is only guarded by byte-identity while the
corpus contains a value that discriminates it.** The opener section floors 26 of 36 published figures
across a floor/round boundary, so a regression there moves bytes and the existing gate kills it — no
new mutant needed, and adding one would be decorative. The forecast ratio discriminated nothing, so
its `:.0f` sat correct-by-coincidence until the data changed shape, invisible to every gate in the
repo. A section whose figures are all integers today has an unguarded rounding rule tomorrow.

### The second-order bug it caused

`codegen` builds each lemma's *name* from the claim's `english_gloss`, so correcting 14 glosses
renamed 14 lemmas and stranded 8 proof-map entries — badges pointing at lemmas that no longer
existed. Every existing gate stayed green: the verifier still reported 0 errors, and the
status check still counted 54/54 verified, because it only reads statuses. The maps were rebuilt
from real verifier output, and `pipeline/check_proof_links.py` now fails when any entry names a
missing lemma (mutation-tested). It runs per artefact in CI, plus once against the generated
`Claims.dfy` in the temp directory CI builds it in, since those lemmas are not committed.

Worth remembering as a pattern: a *derived identifier* (lemma name ← gloss text) turns a
cosmetic edit into a structural one. Nothing in the pipeline had declared that dependency.

## SMT-LIB as a third backend (2026-07-26)

**The finding that motivated it, measured not assumed:** all 106 hand lemmas and all 153
generated ones have **empty bodies**, and use no quantifiers, no functions and no loops. Dafny
was translating a ground arithmetic statement into Boogie, which generated a verification
condition, which Z3 evaluated. None of Dafny's proving machinery was in use — only its syntax,
and the Boogie layer that caused the balanced-tree workaround in `spec.bal`.

So `pipeline/claims/smt.py` renders the same specs to SMT-LIB 2.6, `pipeline/codegen_smt.py`
emits one self-contained `claims.smt2` per session (facts as `define-fun`, one
`(assert (not claim))/(check-sat)` per claim, every answer must be `unsat`), and
`pipeline/check_smt.py` gates it. Constant names match `Facts.dfy` exactly so the two backends
can be read side by side; sums are emitted n-ary because an s-expression has no AST-depth limit
to work around.

Measured over the same claims: **40 ms and 10 ms** versus Dafny's ~4.6 s and ~3 s. That is what
makes the anti-vacuity mutation test cheap enough to run on **every push** (`--mutate 12`, under
a second) instead of weekly — the mutation escalates (+1, +1000, far) because banded predicates
like `135000 <= v < 136000` survive +1 by design.

Validation: 77/77 and 76/76 `unsat`; the committed file regenerates byte-for-byte; 12/12
perturbations falsified at least one claim. Dafny stays exactly as it was — this is a
cross-check, not a replacement, and the report's badges still cite Dafny lemmas.

**Two encoding facts, both found by a solver refusing the file rather than by reasoning:**

* strings are **integer codes** with a legend in the header, not the `String` sort. The sort
  worked with z3 and cvc5 and locked everyone else out, which defeats the point of emitting a
  standard format so an independent solver can read it.
* the logic is **`QF_NIA`**, not `QF_LIA`. The integer variance identity squares a datum, and
  `QF_LIA` rejects `(* v v)` outright.

The second attempt at that first point also exposed a hole in the gate itself: with the wrong
logic declared, z3 answered nothing and printed `(error "logic does not support nonlinear
arithmetic")` per claim — and the token-based output parser read the words inside those errors
as claim ids and answers, so a **refused file reported 15 kills per mutation**. The parser is
line-based now, solver errors are a failure in their own right, and that is mutation-tested by
re-declaring the wrong logic.

### What CI caught that local runs did not (2026-07-28)

The first push with cvc5 went red, and the failure was real rather than environmental: CI
sampled 12 constants where local runs had sampled 6, and hit
`m5_r2_yachi_gameoverreason` — a constant **no perturbation could kill**. Chasing it found
three separate defects in the mutation operator, each hidden behind the last:

1. **Categorical codes need a category, not an offset.** That constant is `5 = winner`, and
   G065 counts death reasons (42 `garbagesmash`, 8 `topout`). Adding 1, 1000 or 10⁶ moves it to
   a value that is still neither, so both counts hold. `5 → 3` falsifies it immediately.
2. **Coded-ness must come from the name, not the value.** The first fix asked "is this value in
   the code range 1–5?", which reclassified a `topcombo` of **4** as a category and mutated it
   to 1/2/3/5 — none of which crosses the `> 6` its claim tests. Six genuine measurements were
   reported as survivors. The emitter already marks coded constants with a trailing `; label`,
   so that is what is read now.
3. **Escalation has to go both ways.** `m4_r3_pinglamb_inputs` feeds "yachi's keys-per-piece is
   lower than pinglamb's" — *raising* pinglamb's keypresses keeps that true at any magnitude.
   Only lowering it (to 0) falsifies anything. The operator was increase-only.

The sample is now **stratified by kind of datum** rather than uniform, since all three bugs
lived in a kind, and CI mutates 96 constants covering all 32 kinds instead of 12 uniform draws.
Both sessions: 96/96 killed, and a 250-constant sweep also came back 500/500 clean.

The lesson worth keeping: a mutation gate reporting "all killed" says as much about the operator
as about the data, and an operator that only knows one kind of perturbation will certify
whatever it cannot express.

### The second solver, done (2026-07-26)

**z3 4.16.0 and cvc5 1.3.4 both answer `unsat` on all 153 generated claims.** That is the
argument the SMT backend existed to make: the same file, two independently implemented solvers,
same verdict — the dual-extractor design applied to the proof side.

Finding cvc5 took a wrong turn worth recording: `brew install cvc5` fails and
`brew search --formula cvc5` finds nothing, because cvc5 is packaged as a **cask in the
project's own tap** (`brew install --cask cvc5/cvc5/cvc5`). The PyPI package is Python bindings
with no CLI. The cask is also what makes CI pinning trustworthy — it carries the release
sha256, GitHub's asset digest reports the same hash, and the downloaded bytes matched both
before the binary was run.

Then two invocation facts, both found by the solver refusing to work rather than by reading
docs: `check_smt` had hardcoded z3's `-in`, which cvc5 rejects outright, and cvc5 will not
honour the file's `push`/`pop` without `--incremental` (it errors with
`cannot push when not solving incrementally`). `SOLVERS` maps each name to its flags now, and
the file is passed as a path, which every front end accepts.

Cost of the whole gate with both solvers, byte-identity and 8 mutations: **0.33 s**.

~~z3 is deliberately not in CI: recent z3 releases ship only `x64-glibc-2.39` builds, which cannot
run on the `ubuntu-22.04` runner the Dafny step pins (glibc 2.35), and the ≤ 4.14.1 builds that
target 2.35 have no GitHub-reported digest to pin against. So z3 runs locally and cvc5 in CI,
over the same committed artefact.~~

**CLOSED 2026-08-18 — the constraint was the runner, and the runner moved.** Every job is
`ubuntu-24.04` now (glibc 2.39), so the `pipeline` job installs z3 4.16.0 alongside cvc5 and
`check_smt` runs both over the same committed `claims.smt2`. "The two solvers agree" was the
repo's only published cross-solver result that no CI job checked; it is checked on every push
now. The digest objection is gone the same way — 4.16.0's `x64-glibc-2.39` asset has one, and
`Z3_SHA256` is copied out of it, so the workflow's `sha256sum -c` compares against a number
somebody else computed. **One authority, not the cvc5 pin's two**: z3 has no Homebrew cask
(the formula builds from source) and no attestation, so do not write this up as reaching that
standard.

Nothing about the solvers is what forced this. `ubuntu-22.04` begins deprecation 2026-09-17 and
is fully unsupported 2027-04-17, with four brownout windows through March and April 2027
(`actions/runner-images` #14254); the solver improvements are what fell out of moving. 24.04
rather than 26.04 because 24.04 is what `ubuntu-latest` resolves to, i.e. the image with the most
traffic over it, and this migration runs the Dafny proof on an asset Dafny builds for neither.

The one thing that did NOT move: Dafny still installs `dafny-4.11.0-x64-ubuntu-22.04.zip`,
because that is the only Linux asset it publishes at 4.11.0 or at latest. The workflow calls it
`DAFNY_ASSET_OS` so nobody edits the three install steps into a 404. glibc-2.35-on-2.39 is the
supported direction and Dafny's own workflows run on `ubuntu-24.04`, but what the argument rests on
is that the dependency is fail-closed: `dafny --version` runs before any claim is checked, so a
verifier that will not load reddens the job rather than passing an unverified session.

What was measured before this landed, rather than argued: the lemma-vacuity gate settles all six
artefacts with z3 4.16.0 as the only solver on PATH — the `verify` job's exact configuration — and
that gate counts `unknown` as a failure, so passing means decided. `check_smt` is green 2-solver on
every session, 96/96 mutants killed.

### Dead constants, found by the same probe

Mutating `m9_r8_yachi_vs` killed nothing, which turned out to be correct (a banded predicate),
but checking why exposed a real defect: the per-session `codegen_dafny.py` scripts emitted the
whole dataset, so **157 constants in 2026-07-22, 6 in 2026-07-24 and 15 in `proof/` were read
by no lemma**. A const nothing reads cannot be killed by a mutation, so it inflates how much of
the data the proofs appear to pin down. `pipeline/codegen.py` had filtered the generated ledger
this way from the start; the three legacy scripts now do too, and
`pipeline/check_dead_consts.py` keeps it that way. All three artefacts re-verify: 56, 52 and 22
lemmas, 0 errors.

## The appendix (2026-07-26)

`pipeline/appendix.py` now owns 證明附錄 — the trust-chain note, the status line, and one table
row per claim — plus the `claims-data` island the badges resolve through. The rows are **static
HTML** rather than assembled in the browser, which deletes the last concatenating row builder
(44 lines of JS per report), makes the appendix exist without JavaScript, and lets it print.
The two per-session `build_appendix.py` scripts are deleted: the pipeline supersedes them.

Three things stopped being hand-maintained:

* the island's `generated_at` timestamp, which nothing displayed and which made the artefact
  differ on every run — the opposite of what every other gate here checks
* 「7 個 replay 檔案」 and 「52 條」 in the trust-chain prose, typed by hand per session and now
  derived from `facts.json` and the ledgers
* the three status-line wordings, which all shipped in the JS so the browser could pick one;
  only the applicable branch is emitted now

Verified by snapshotting the JS-rendered appendix in a browser *before* the change and comparing
after: 54 and 52 rows, **every cell identical**, same status line, same `data-all-verified`, 110
badges. Probes: a hand-edited row fails `--check`; a claim downgraded in the proof map renders
驗證中（failed） with `data-all-verified="false"` and no tick; markup injected into a claim's
Cantonese comes out escaped.

**關鍵時刻 done (2026-08-02)** — `pipeline/moments.py` + `prose/moments.json`, extracted from
the committed HTML rather than retyped and verified to render identical content in all four
reports. The trivia numbers stopped being hand-typed (they are positional now), and the
figures gained per-field attribution: `prose/moments.json cards[3].body` instead of an
anonymous "report.html hand-written prose". Doing it exposed that `check_prose_figures`
enumerated prose files by NAME, so the move silently removed 4 figures per session from the
scan; it now walks `prose/*.json` generically.

**數據對決 and 建議 done (2026-08-02)** — `pipeline/stats_section.py` and
`pipeline/coaching.py`, built in parallel by two agents and wired in serially, because both
touch `build_report.SECTIONS` and all four reports. Verified by an independent harness rather
than by the agents' own reports: all 8 section renders are content-identical to the committed
markup, the element-id sets match (the chart mount points are read by the inline JS, so
losing one silently blanks a chart), and each whole report reproduces its own content. The
`約`-figure coverage landed back on 102/49/43/48 — the number to watch, since moving prose out
of report.html is what silently narrowed that gate when 關鍵時刻 moved.

**P5 — DONE (2026-08-02).** `pipeline/skeleton.py` emits the shell, the marker regions
in document order, and TODO prose; `bin/new-session` calls it as step 6 and never touches a
report.html that exists. Verified end to end from raw replays: 6617 lines, every region
filled, `build_report --check` clean, `check_report_shell` clean, and re-running leaves a
written report byte-unchanged.

The copy-forward workflow it replaces had been propagating stale constants. The VS small
multiples' emphasised rounds were literals computed once for 07-24 and carried into three
later reports, where they marked unremarkable rounds and missed the real extremes (07-28's
168s marathon, 08-01's 206s). Now derived in `chart_data.extreme_rounds()`, so they are
covered by `build_report --check`. Two more of the same shape were fixed on the way: BSD
`cp -n` exits 1 when it skips, so `set -e` aborted `bin/new-session` at step 1 on any
re-run; and the player colours are now positional `--p1`/`--p2` with `--yachi`/`--pinglamb`
kept as aliases, because `records.py` and `build_round_table.py` emit `var(--yachi)`
literally into the regions they own.

Residue, deliberately not done: the four committed reports still declare the palette under
the old names (the aliases make both spellings work), and the `<title>` is the one authored
string outside any region.
2. a report skeleton, so `bin/new-session` emits a report with TODO prose rather than
   expecting one to be copied from a previous session. This is also where the inline script
   stops being player-hardcoded: ~110 occurrences of `yachi`/`pinglamb` remain in colours,
   keys and labels, and they should be resolved once, by the template, not chipped at.


---

## Board reconstruction — open (2026-07-29) — TWO CLAIMS BELOW ARE NOW FALSE

**Corrected 2026-08-16, at the two places it matters.** This section is otherwise a fair record of
where things stood on 2026-07-29, but two of its statements read as present-tense fact and are not:

- **"A frame-stepped TETR.IO simulator (session scratchpad, not in this repo)."** It IS in this repo,
  and has been for a long time — `pipeline/sim/`, with a vendored clean-room second engine beside it
  (`pipeline/sim/vendor/`). Every gate in the 開局定式 / 捐窿 / forecast sections runs on it.
- **"2001/14517 placements, 13.8%".** That is 2026-07-22 under the hand-port. The oracle board source
  (`147e7f8`) took the same session to **12180/14517 = 83.9%**, and the corpus to **61656/70493 =
  87.5%** (measured 2026-08-16 from the six committed `sim/forecast-facts.json`, whose `session`
  block carries both numbers). Per session: 83.9 · 89.2 · 88.2 · 87.8 · 89.9 · 87.5.

The "what blocks it" diagnosis below is still the right shape — the board is provable only on a
prefix — but a prefix of 87.5% supports a different set of questions than one of 13.8%, so do not
re-derive scope decisions from the old figure.

Everything above derives from `results.stats`. A whole class of question cannot: where the stack
was, how deep the well ran, what the board looked like when the kill landed. Those need the board,
and the board needs a simulator that replays the input stream.

**What exists.** A frame-stepped TETR.IO simulator (session scratchpad, not in this repo) on top of
the SRS geometry from `yachi/td-opener-trainer`. Solved and verified: the piece queue (MINSTD
`16807`/`2147483647` over the `ZLOSIJT` bag, 158/158 rounds well-formed), the 60 fps frame clock
(`frames == finaltime_ms * 0.06`, 158/158), incoming garbage content (`amt`/`x`/`size` are in the
`ige` payload — no RNG derivation), and the outgoing attack timeline (recoverable from the
*opponent's* ige stream, 156/158 against `garbage.sent`).

**What blocks it.** Attack timing is **100% correct before the first garbage and ~6% after**. The
insertion rule is wrong, not its parameters — 40 combinations of `garbagespeed`/`garbagecap`/insert
mode/cancel mode were swept and the best still survives only 7/158 rounds. So the board is provable
only on a *prefix* of each round, using the opponent's ige stream as a per-attack oracle:
**2001/14517 placements, 13.8%**, and systematically the early part of every round.

**What it produced so far.** One metric, T-Spin Forecast, written up in
`sessions/2026-07-22/forecast-metric.md`. It came back a **negative result** — AUC 61.4%, on top of
TSD's 60.9%, inside the no-signal band. Worth reading before extending this work, because the
loose version of the same metric scored 72.7% and would have looked like a finding.

**Superseded 2026-08-02 — see [`FORECAST-PLAN.md`](FORECAST-PLAN.md).** The instrument was pointed
at the other three sessions (it had always honoured `REPLAY_DIR`; nobody had tried). On the three
sessions it was *not* tuned on the round-level signal is **exactly 50.0%** — 17W-17L-43T, p = 1.000
— against 68.8% on 2026-07-22, at 78% power versus a true 70% effect. The descriptive level
survives and is homogeneous across all four sessions (χ² p = 0.978): **14.5% [11.9%, 17.5%]** over
654 verified T-spins. That document also records four defects the work found in committed code,
and the plan for P0–P4.

### 1 — DONE (2026-07-29): the triage says no

Eight board-derived measures, paired AUC over the 26 rounds with a decided winner and a verified
prefix on both sides:

| measure | AUC | W-L-T | two-sided p | 95% CI |
|---|---|---|---|---|
| height when garbage lands | 28.6% (inv) | 4-10-0 | 0.180 | 45–88% |
| holes at end of prefix | 32.7% (inv) | 7-16-3 | 0.093 | 49–84% |
| max stack height | 36.5% (inv) | 8-15-3 | 0.210 | 45–81% |
| bumpiness | 38.5% (inv) | 10-16-0 | 0.327 | 43–78% |
| well depth | 38.5% (inv) | 10-16-0 | 0.327 | 43–78% |
| holes per piece | 42.3% (inv) | 10-14-2 | 0.541 | 39–76% |
| clear rate | 46.2% | — | — | — |
| average height | 50.0% | — | — | — |

**Nothing reaches significance**, and every confidence interval includes chance. All six
non-trivial measures point the same way — lower, cleaner board wins — which reads less like six
findings than like six proxies for *played well*, a thing `APP` already measures at 91.5% AUC
straight out of `results.stats`. Against a baseline of VS 100% / APM 93.8% / APP 91.5%, a
board metric would have to be far stronger than any of these to earn a column.

**Caveat, stated so nobody over-reads this:** n=26 is underpowered, and the verified prefix is
systematically the *early* part of every round — precisely excluding the deep stacks and heavy
downstacking where these measures should matter most. This is "not justified on current evidence",
not "proven worthless". If the simulator ever gets fixed for another reason, re-run the triage on
full coverage before concluding again.

### 2 — DONE (2026-07-29): mutation coverage closed, 5/5

The two survivors needed adversarial boards, and both took a search rather than an argument:

* **accepts non-rotation landings** — a vertical T slides down a 2-wide channel and comes to rest
  with three corners filled. It satisfies the corner rule but the last action was a downward move,
  so it is a placement, not a spin. Dropping the `rot` guard scores it 2 lines.
* **`bestTspinLines` drops the spin test** — a 3-deep 1-wide well; the T rotates in and completes a
  row with only two corners filled. Dropping the corner test scores it 1.

The first search for the second board returned boards whose rows were **already full**, which
cannot persist in a real game — an invalid state that would have certified a mutant as equivalent.
Excluding pre-existing full rows found a valid one immediately. Worth remembering: a mutation
search over synthesised boards needs the game's own invariants applied to the search space, or it
answers with states the game can never reach.

### 3 — advanced, not finished (2026-07-29)

Worked on despite (1), at the user's direction. Two hypotheses tested and refuted: rising the
*remaining* garbage after a clearing placement (`insertAfterClear`), and using the ige wrapper's
frame rather than the outer event frame for arrival. Neither moved the matched-attack prefix.

**The attack table is not the problem — it is now confirmed correct.** Aggregating every attack
against the opponent's ige stream, keeping only samples where nothing was cancelled:

| signature | observed | formula |
|---|---|---|
| `full-3 b2b0` | 6 (n=50) | TST 6 |
| `full-2 b2b0/1/2/3` | 4 / 5 / 5 / 6 | base 4, then +1, +1, +2 |
| `none-4 b2b0/1/2/3` | 4 / 5 / 5 / 6 | quad 4, same escalation |
| `none-2 c0/c1/c2` | 1 / 1 / 1 | combo multiplier ×1.25, ×1.5, floored |
| `full-2 b2b1 c1` | 6 (n=2) | (4+1)×1.25 = 6.25 → 6 |

**The residual is a board error, and specifically a line-count one.** The minority readings are
`full-1 b2b0 → 6` (the sim cleared 1 line where the real game cleared 3) and `none-2 b2b-1 → 4`
(the sim called a T-spin double a plain double). A missed line also breaks the B2B chain, so a
single early board error cascades into every later attack — which is why one mistake destroys a
whole round rather than one claim.

**Where the error starts, measured:** of the 42 rounds that diverge, **16 diverge before any
garbage has been inserted at all**, 25 after, 1 with no garbage in the round. So this is not one
bug in the garbage model — there is a garbage-independent placement bug too, and it is the more
tractable of the two because no garbage timing is involved. That is the next thing to chase.

**IRS/IHS implemented and refuted (2026-07-29).** The handling block carries `irs: "tap"` and
`ihs: "tap"`, and 3 of 35 pieces in a sample round are hard-dropped with a rotate or hold key still
held — so initial-rotation looked like a strong candidate for the garbage-free bug. Implementing it
made things sharply *worse* (matched attacks 197 → 76, survivors 7 → 2). The reading is that
**"tap" mode fires only on a fresh press, not on a key held across a spawn**, so the baseline was
already correct. Kept behind a default-off flag; the refutation is the result worth keeping,
because it removes handling from the suspect list.

**A note on formal methods, since it comes up:** Dafny and the SMT backend prove *claim ⇔ extracted
data*. Whether the simulator matches TETR.IO is an empirical question about an external system, and
no proof assistant can settle it — only the replay oracle can. Formal proof becomes applicable
once the sim passes its gate and its outputs enter `facts.json` as data, at which point claims
about those numbers are provable like any other.

This corrects the earlier claim that timing is "100% correct pre-garbage": that was measured over
the prefix before the first garbage *arrival*, a shorter window than before the first *insertion*.

### 3b — the method was wrong, and fixing it localised the bug to single pieces (2026-07-29)

Six hypotheses had been refuted one at a time, each costing a full 158-round sweep. That is the
wrong shape for this problem. The field this belongs to is **deterministic-lockstep desync
debugging**, and its standard method is *per-tick state checksums on both sides, compare every
frame, then per-subsystem hashes to narrow which subsystem broke* — a search over **time**, not
over hypotheses. The companion technique is **ddmin** (Zeller & Hildebrandt, IEEE TSE 2002), which
minimises a failing input until removing any single element makes the failure vanish.

Sources: Zeller & Hildebrandt, *Simplifying and Isolating Failure-Inducing Input*;
`bugnet.io/blog/how-to-debug-desync-in-deterministic-lockstep-games`;
`gafferongames.com/post/deterministic_lockstep`.

Applying the search-over-time half properly — bisecting each round on the opponent's ige stream and
keeping only divergences that occur before any garbage is inserted — narrows the bug from "somewhere
in the round" to **a single piece**:

| replay | round | player | piece | sim said | real |
|---|---|---|---|---|---|
| `…-3.ttrm` | 1 | yachi | **14** (O) | 2 lines, no spin → 11 | 1 |
| `…-2.ttrm` | 6 | yachi | **19** (T) | 2 lines, no spin → 11 | 1 |
| `…22-.ttrm` | 0 | pinglamb | **20** (T) | 2 lines, full spin → 6 | 7 |
| `…-9.ttrm` | 0 | pinglamb | **33** (I) | 3 lines, no spin → 1 | 2 |

Nine such single-piece cases exist. An attack of **11** for a two-line non-spin clear can only be
`double(1) + allclear(10)`, so at those pieces the simulated board is empty when the real one is
not. Aggregate check: the sim reports **7** perfect clears where the real games had **19** — it is
losing real all-clears, another board-divergence signature rather than a scoring one.

**What remains is the oracle half.** TETR.IO's own client is the reference implementation (a
`.ttrm` dropped into the PC or web client plays back); no third-party board renderer exists. With
the window already down to one piece, the capture needed is a handful of board states from one
round — a bounded task, not the screen-scraping pipeline it was estimated as earlier. It needs a
logged-in TETR.IO session, which the agent cannot and must not do.

### 3c — differential test run, and it found a mechanic that was never modelled (2026-07-29)

The oracle half was executed: `replay-2026-07-22-3.ttrm` round 1 loaded in the TETR.IO client,
paused, scrubbed to a chosen frame. The transport exposes a **frame counter** under the scrubber
(`0:27.583 FRAME 1655`), which independently re-confirms the 60 fps clock and makes frame-accurate
comparison possible.

At **frame 421**, yachi's real board against the simulator's board at its last preceding lock
(frame 387):

```
sim @387            real @421
36 XXX..XXXXX       XXX..XXXXX     <- identical
37 XXX..XXXXX       XXX..XXXXX     <- identical
38 XXX...XXXX       XXXXXXXXXX     <- full, magenta T at cols 3,4,5
39 XXXX.XXXXX       XXXXXXXXXX     <- full, magenta at col 4
```

The overlapping stack matches **cell for cell**. The two bottom rows are full in the real client
because a T-spin Double had just completed them and they were still on screen — caught mid
**line-clear animation**. The simulator performs the same TSD at frame 429 and reaches the same
`XXX..XXXXX / XXX..XXXXX`.

**So placement geometry is not the bug.** Queue, hold, DAS/ARR, rotation and hard drop all produce
the right stack. What differs is *when a completed row vacates*: the simulator clears instantly on
lock, while TETR.IO holds completed rows for a **line-clear delay** — about 34 frames in this
instance. Nothing in the simulator models that, and it was not on the suspect list, which is why
six hypothesis sweeps walked straight past it.

It also explains the phantom perfect clear: at frame 449 the simulator drops an O into the two
remaining gaps, empties the board and scores `double + allclear = 11`, where the real game sent 1.
With a clear delay, a piece can land before the rows vacate, leaving residue that makes a perfect
clear impossible.

**Next:** capture frames 429–470 the same way and confirm what the real board holds when the
simulator empties it, then model the line-clear delay (and check whether `results.stats` or the
options block pins its length rather than fitting it).

### 4 — SUPERSEDED BY POLICY, not pending (annotated 2026-08-16)

Gated on (3). Nothing from a simulator can carry a badge without a second independent
implementation agreeing byte-for-byte, and there is no point writing one against a simulator that
still fails its own gate.

**Both halves of that have since happened, and the conclusion was replaced rather than reached.**
Two engines sharing no code exist and are differentialed (`runCase` vs `runCaseOracle` —
`dualEngineCheck`'s confusion matrix, cross-tslot's 61 656 boards with `unexplained` empty). But the
goal as stated — simulator outputs entering `facts.json` carrying badges — was consciously abandoned
for the **denominator-anchor** architecture: a twice-extracted counter licenses a denominator, the
numerator stays quarantined, and the dual-engine figure is published as a confusion matrix
*precisely because* it does not license badges. Read this item as a route not taken, not a route
still planned. See CLAUDE.md's 分母錨咗 section.

### Original TODO, for reference

1. **AUC-triage candidate board metrics on the existing 13.8%.** Before spending days on simulator
   fidelity, ask whether *any* board-derived measure carries signal: stack height when garbage
   lands, covered holes created per piece, well depth, downstack rate under pressure, height
   differential at the kill. The probe already exists. If they all sit at 50–60% like forecast did,
   stop here — that is the whole answer and it costs an hour.
2. **Close the two surviving mutants** on the T-spin availability probe ("accepts non-rotation
   landings", "`bestTspinLines` drops the spin test"). Either construct a board that distinguishes
   them or demonstrate equivalence. ~~Currently recorded as open, not as equivalent.~~
   **DONE 2026-07-29 — see 「2 — mutation coverage closed, 5/5」 above**, which constructs exactly the
   two boards this item names. This sentence stayed false for eighteen days because the closure was
   written in a new section instead of struck here.
3. **Fix the post-garbage divergence** — only if (1) says the sim is worth finishing. The per-attack
   oracle localises failures to individual pieces now, so this iterates far faster than it did.
4. **A second independent simulator**, agreeing byte-for-byte on emitted per-round values. The
   dual-extractor rule applied to derived data; nothing from a simulator can carry a badge without
   it.

Items 3 and 4 are gated on 1. Item 2 is independent and small.

---

## T-Spin Forecast — the mechanism is settled, the gate in front of it is not (2026-08-02)

**This heading has since INVERTED, and both halves of it (2026-08-16).** The gate is what got settled
and the mechanism is what kept moving — the exact opposite of what the title says:

- **The gate is settled.** Clause 2 landed 2026-08-03, clause 4 on 2026-08-06, the `rejected_by`
  breakdown on 2026-08-16 (`4d0f2f5`), and the global-vs-slot-local question — the gate that decides
  which events reach the mechanism at all — was decided on 2026-08-12 in favour of the global measure
  and is now gated by `forecast-saturation.test.ts`. See item 2b above.
- **The mechanism was not settled.** It gained a FIFTH value on 2026-08-16 (`22ab03e`): `access` /
  `path_opened`, for a clear that opened the PATH to an already-existing slot rather than forming one.
  `bestTspin` measures reachability and the step model only asked about formation, so the model had a
  whole class it could not express — which is not what "settled" describes.

**`Rate is 1 of 654` is a four-session figure. At six sessions it is `6 of 3926`** (measured
2026-08-16 by summing the six committed `sim/forecast-facts.json`). Every "654" in the sections below
is the same vintage and should be read as such.

### 0 — RESOLVED: the user's own definition agrees with the published number

Stated by the user on 2026-08-02: *"putting an overhang over a few lines far of a hole, when the lines
between them clear, like 1,2,3,4,5+ **cleared by not tspin**, it becomes a tspin hole."* Implemented in
full it is a **necessity** test — track the overhang cell and the cell the T lands on, and count the
event when rows are removed from between them — plus the clause that the removing clear must not itself
be a T-spin.

Measured over all four sessions:

| step | events |
|---|---|
| gap between overhang and landing cell closes | 181 |
| ... rows removed **only by T-spin clears** | 180 |
| ... mixed | 0 |
| ... rows removed **only by plain clears** | **1** |

The 180 are the C-Spin: a T-spin triple removes three rows under an overhang laid in bag 2 (174 of 181
roofs are pieces 7-13), the overhang descends three, the T-spin double goes in. The clear that opens the
slot is itself a T-spin, so the "not tspin" clause excludes them — correctly, since that is the opener,
not a read of the board. The single survivor is `pinglamb replay-2026-07-28-6 r5 lock 32`, closed by a
plain double then a plain single, overhang at piece 19.

**That is the same event the committed metric publishes.** Four routes reach it independently: step
localisation with the straddle test (the shipped rule), the gap-closure necessity test, the not-a-tspin
clause, and a hand-check of the raw boards. No figure changes.

Two things this settled that were previously recorded here as open puzzles:

* **Prophecy and Forecasting are not independent axes.** Implemented as separate predicates over 649
  events, both off-diagonal cells are EMPTY (181 both, 0 either-only). Nothing except a line clear can
  lower an overhang — filling under it does not move it and garbage pushes it up — so placing a roof
  above its final position forces a clear to be what completes it. four.lol's two sections describe one
  event from its two ends.
* **The bimodal gap distribution was not an artefact.** Gap-at-placement being 2 or 5 and never 3 or 4
  is a T-spin triple removing exactly three rows, every time.

### 1 — CLOSED: the leak was not a leak, and the defect was in the counterfactual's deletion set

This item used to read: *"`improved` collapses the board to one number, so a mechanism that replaces
one two-line spin with a different two-line spin moves nothing… 1 event of 654 has garbage that IS
load-bearing at execution."* The sizing run it asked for was done on 2026-08-04. **Every part of that
claim is false except the arithmetic.**

**The event is not load-bearing.** `yachi replay-2026-07-28-1 r5 lock 36`: the T tucks into a garbage
row that arrived at **lock 11**, and the roof is at lock 33. The only garbage that arrived inside the
window `(33, 36]` is a single row at lock 34, sitting at the very bottom of the field twelve rows
below the slot. Delete just that row and the executed spin is untouched — still two lines. The 2 → 1
drop comes from `withoutGarbage` (the PRE-FIX function, deleted in `7a7aefe`; the counterfactual is
`withoutRows` + `garbageArrivedAfter` now, deleting only post-roof arrivals) stripping **all thirteen**
garbage rows, including the one that is
the slot's own floor and predates the roof by 22 locks. The scalar falls because the board was
mangled, not because any post-roof garbage held the spin up.

**Zero events of 654 depend on post-roof garbage.** Restricting the deletion set to rows whose derived
arrival lock is in `(j, k]`: 121 events have such a row (`|D|` from 1 to 14), and the executed spin
survives its removal in **all 121** — 0 gone, 0 degraded, 0 undecidable. The remap was mutation-tested
(drop the row-shift term → 0 reachable / 121 gone), the arrival tagging was validated against the
board at 17,076 lock-steps with 0 disagreements, and a BFS matching the executed cell set reproduces
the actual placement, line count and spin grade on 654/654 events.

**The proposed replacement does not subsume `improved`; it contradicts it in the wrong direction.**
`improved` asks about the board's best slot, the executed-spin test asks about the one slot the player
used, and those differ whenever the mechanism opens a *better* slot than the one executed. At least
**81** currently-accepted events get re-decided INDEPENDENT by the garbage arm alone. Direction B —
`improved = false` and the executed spin DEPENDS — is **empty**. And the line-clear arm has no
execution-time form at all: re-inserting a cleared row yields a board carrying a full row, a state
`lockPiece` cannot leave behind. Back-mapping the executed cells across a cleared row leaves a shape
that is not a T in 47 of 50 cases, so a naive version reports "load-bearing" for 100% of clearing
steps. Retiring `improved` in its favour would delete the corpus's only positive, which is a
`forecast_lineclear`.

**The deletion set is now restricted, and the last disagreement is gone.** `withoutGarbage` is
replaced by `withoutRows(board, garbageArrivedAfter(r, j, k))`. Arrival is derived rather than
tracked, by replaying each step's row edits over one boolean per row; the marks reproduce the real
garbage mask of `boards[t]` at all **110,927 lock-steps** of the four sessions across all seven
swept configs, ordered oldest-on-top everywhere — including `reference_queue`, the one config that
inserts garbage before the piece rather than after it. `loadBearingButNotImproved` is 0, the four
`forecast-facts.json` regenerate byte-identical (the counterfactual observes, it does not classify),
and five new mutants guard the set, `deletion-set-unrestricted` among them.

Note what the corpus test now asserts: `0` is a far weaker statement than the `1` it replaces. It
says only that the two instruments never diverge. The census and the mutants are what hold the rule
in place now, which is the usual cost of fixing the event a test was pinning.

**Also settled:** the sizing sweep costs **2.1 seconds** for all four sessions, not the hour this item
budgeted. `audit-mechanism.ts` already walks them cross-session and needs no `REPLAY_DIR`.

### 2 — CLOSED: the two-slot board exists, and the mutant is live (2026-08-05)

`metric/localise-skip-placement` sat unlisted as "equivalent for every step in the corpus": with no
clear at the causing step `B` IS `Bpre`, so the next branch runs the identical test, and all 388
placement attributions land on steps that cleared nothing. The separating shape has now been built
by hand and the mutant is in the sweep.

What made it awkward is worth recording, because the obvious construction cannot work. The board
needs a second slot that reaches the target in `Bpre` while the post-clear best slot straddles the
cleared row — but **a slot's rows go full, so nothing can descend past them**. Any ordinary second
slot placed above the low well seals it in both `Bpre` and `B`, and the low slot is never reachable.
Three attempts died there.

The way through is that `bestTspin` counts every full row in the board it produces, including the
one about to be cleared. So the high spin need clear nothing of its own: a nook confined to the
right-hand columns, worth exactly 1 in `Bpre` and 0 in `B`, blocking no column. With `target = 1`
the early return fires and the answer is `placement`; drop the early return and the same board is
`line-clear`. The fixture asserts both, so it also demonstrates the two branches genuinely disagree
rather than merely that one of them runs.

### Closed since the last roadmap entry

The "Original TODO" item 2 above — the two surviving mutants on the availability probe
(`best/no-rotation`, `best/no-spin-test`) — is **done**. Both are killed in the current sweep,
which stands at **36/36**. The probe they guard is now `bestTspin`, a single BFS returning both the
line count and the slot's rows; the second copy that once carried a different cap is gone.

### 3 — CLOSED: the garbage-floor events were the same five events as item 1, and they are decidable

This item used to read: *"When the cell the T lands on is GARBAGE it has no placing lock… That is 5
events."* Both halves are now settled, and the two items turned out to describe one population.

The five are `pinglamb 07-24-2 r6 lock 45`, `pinglamb 07-24-3 r7 lock 29`, `yachi 07-24-5 r7 lock 20`,
`yachi 07-28-1 r5 lock 36`, `yachi 07-28-8 r6 lock 21` — every one a TSD tucking into a garbage well
whose lower row is garbage. Item 1's "leak" is the fourth of them. They looked undecidable only under
the strip-all deletion set; under the restricted one **D never touches the slot in any of the five**,
because in every case the in-slot garbage arrived 8 to 22 locks *before* that event's own roof. All
five are decidable and none depends on post-roof garbage.

The tracing problem is also gone, and not by tracking cells. Clause 2 now reads **every cell holding
the piece up**, not the deepest row alone, so a garbage cell under the nose is no longer the only
evidence available — the shoulders usually rest on player stack whose provenance is exact. Where a
genuine support *is* garbage, the existing two-ended test decides it (no garbage at the roof ⇒ it
arrived later; no garbage event in the window ⇒ it predates), and only a straddling window is reported
`undetermined`. Corpus-wide that is **10 of 654**, reported and never counted either way.

What prompted the rewrite was measuring the branch this item leaned on. `floorOrigin` used to return
`'field-floor'` — documented as "the nose reaches the bottom of the playfield, which predates all
play" — in two structurally different situations, and the second one had inspected nothing at all.
Measured over 654 events: 161 nose-on-row-39 and **95 nose-over-empty**, all counted clause 2 TRUE.
Judging the real supports flips **36** of them (35 true→false, 1 true→null). The label is deleted: a
piece supported by the playfield bottom **alone** occurs 0 times in 654 events across all seven
configs, so the case it named does not exist. More generally the inspected cells were a *proper
subset* of the genuine supports in **all 654** events — 294 missed one, 204 two, 156 three — and the
missed cells carried strictly newer provenance in 258 of the 398 events where both sets were
non-empty. The old rule was reaching the right verdict from an input that did not entail it.

The published rate is unchanged at **0 of 654**, under all seven simulator configs.

### 6 — CLOSED: the scalar does conflate slots, and it changes nothing (2026-08-05)

Opened by the player disputing the published sentence — *"forecast is quite common"* — and closed by
the same player reading the boards. Both directions were wrong before the evidence arrived, mine
worse than theirs.

**The mechanism is real.** `localiseMechanism` and `improved` both track `avail(t)`, the board's
BEST T-spin, so neither can see a new slot born beside an existing one of equal line count. Item 1
said exactly this and was closed on 2026-08-04 by testing the GARBAGE arm alone — the line-clear arm
has no counterfactual, so the scalar was never checked there.

**The consequence is nil, and the first three measurements of it were wrong.** A slot-tracking test —
carry the executed T's cells back through every row edit and ask in each frame whether the slot is
spinnable — settles it, but only once it SELF-CHECKS: it must report spinnable at the frame the T
was really executed in. Two versions did not, and each produced a confident number. Requiring every
row the T occupies to fill (a T-Spin Single spans two rows and fills one) gave 323 events where the
spin demonstrably happened but the slot "did not exist"; requiring the roof above a TOP-ROW cell (a
vertical T's roof usually sits over the other column) gave 298. A looser straddle test gave 183.
With the self-check passing 654/654:

| what first made the executed slot spinnable | n |
|---|---|
| already spinnable when the overhang landed — the roof was the last piece | 585 |
| the player's own later placement | 64 |
| garbage | 4 |
| a line clear | 1 |

Four of the five fail clause 2. The survivor, `pinglamb 07-28-6 r6 lock 19`, is a vertical-T
three-row clear in a well walled by the player's own pieces, with the garbage five rows below it;
the arrival only shifted the stack. **So the published 0 of 654 holds under the player's own
criterion** — a clear or garbage before the hole becomes spinnable — and a slot-tracking rewrite
would land on 0 as well. It is therefore not worth doing.

**Re-probed 2026-08-09 from the executed-slot angle, and now GATED.** Recomputing `improved`
slot-locally — `bestTspin`'s BFS constrained to the columns the T actually occupied — over every
reactive event in all four sessions: **0 of 265** rose slot-locally (probe validated: 0 probe-misses,
and it reports a rise on 385/388 self_built and 1/1 forecast_lineclear, so it discriminates). 122 of
the 265 had garbage/clear co-occurrence in-window and none formed the executed slot. So a slot-local
gate reclassifies nothing; the 0% is real, not a saturation artifact. `forecast-saturation.test.ts`
pins it with a non-vacuity self-check (mutation-killed) — if a future session ever makes a reactive
event's own slot rise, that test fails and forces the slot-local rewrite decision on the data.

**What the detour found.** The 183 the loose test flagged are the C-Spin: **179** have a vertical T
clearing three rows as the piece that closes the gap, 175 laid the overhang in bag 1-2, and 173
executed in bag 3 — matching harddrop.com/wiki/C-Spin, *"a T-Spin Triple which is usually followed
by a T-Spin Double within three bags"*. Nothing in the code knows that. They are excluded because
the slot was already spinnable when the overhang landed, which is what an opener is, and clause 2 is
no help — it returns `pre-existed` for 146 of them. `forecast-corpus.test.ts` now pins the outcome
as an oracle (46 such events in 2026-07-28, 0 counted), demonstrated to fail when openers are
admitted. Deliberately NOT a rule in `forecast.ts`: a "vertical T, three rows, first bags"
blacklist needs one entry per named opener and encodes folklore where a property will do.

The wiki is reachable at `harddrop.com/wiki/<page>?action=raw`; the rendered HTML is 403.

### 4 — CLOSED: a dangling nose is still an overhang over a hole, at any depth (2026-08-05)

This item asked whether a T whose nose hangs into a well, with the shoulders carrying the piece,
is really "an overhang over a hole" — the worry being that there might be no cavity under the
overhang at all. **Ruled by the player, and the answer is that depth is not a criterion:** the hole
under a T-spin may be arbitrarily deep, and the nose failing to reach its floor only means the
shoulders got there first. The well the nose points into IS the hole. Nothing changes.

Re-derived while putting the decision to them, and the population was misstated here: it is **95**
events with a dangling nose, of which clause 2 already rejects 21. The **74** was the surviving
subset, not the population. Depth of the well beneath the nose, among those 74:

| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 9 |
|---|---|---|---|---|---|---|---|
| 36 | 8 | 13 | 4 | 3 | 7 | 1 | 2 |

Half sit at depth 1, which is simply what an ordinary T-Spin Double looks like — the cell under the
nose stays empty, and that is exactly why it clears two rows rather than three. Had a cutoff been
adopted anywhere it would only have moved the clause-2 census (568 `pre-existed`, down to 494 at
most); the published rate is 0 of 654 either way. Also confirmed while measuring: **0** events have
a piece resting on nothing at all, which is the case `'field-floor'` used to name.

No code change. The item is closed because the question was answered, not because it was worked
around, and clause 2 was right as written.

### 5 — CLOSED: the simulator's tests ran nowhere, and a dead import proved it

`forecast.test.ts` imported `isForecastOrUnverified`, which no file in the repo exports. It had been
there for weeks and the suite was green throughout, because three things are true at once: Bun does
not validate named exports, a name that is imported but never called is never evaluated, and there
is no `tsc` step. The third is the one that mattered — `bun test` was not in CI at all. Only
`cross-extractor` runs Bun, and only to re-run the extractors, so every assertion about this metric
(the corpus census, the wiki fixtures, the clause-2 verdicts, the mutation-guarded gates) was
verified on a laptop and nowhere else.

Both halves are fixed by a `typescript` job: `pipeline/check_ts_imports.py`, then the suite, which
takes under four seconds. The gate has a `--selftest` like `check_forecast_section` does, and it was
run against the actual historical defect — restoring the import makes it fail with the right
message. It reports rather than skips any import form it cannot parse, because a checker that
silently ignores what it does not recognise reports "all clear" for the files it never read.

It is deliberately not a typechecker. A real `tsc` pass would subsume it and is worth doing; it
needs a `tsconfig.json` and a pinned `typescript`, which is a dependency decision, not a gate.

---

## Original TODO 1 — DONE (2026-08-06): four of five candidates are dead, one is not

`pipeline/sim/board-metrics.ts`, all four sessions, 120 rounds with a decided winner and a verified
prefix on both sides. Everything is computed over the verified prefix only, so none of it depends on
the part of the simulation known to diverge. Paired winner-vs-loser AUC through the same
`decideWinner` the forecast AUC uses, with Holm across the five candidates.

| metric | pairs | decided | AUC | p | p (Holm) |
|---|---|---|---|---|---|
| height at garbage | 54 | 50 | 53.7% | 0.672 | 1.000 |
| holes per piece | 120 | 104 | 54.2% | 0.378 | 1.000 |
| well depth | 120 | 114 | 55.0% | 0.303 | 1.000 |
| **downstack rate under pressure** | 54 | 51 | **67.6%** | **0.011** | 0.077 |
| height at end | 120 | 109 | 45.4% | 0.338 | 1.000 |

Four land in the 45–55% band this project already files under "no signal", which is the answer the
item was asking for: **items 3 and 4 (post-garbage divergence, a second simulator) are not justified
by any of them.**

The exception is downstack rate under pressure — rows cleared per piece while garbage is on the
board. Two pre-declared controls were computed in the same run, before the result was read:

- **clear rate with NO garbage on the board: 45.4%** (p=0.343). The winner does not simply clear
  more; the effect is specific to pressure, which is what a confound would not respect.
- **verified prefix length: 59.6%** (raw p=0.033). Exposure is imbalanced — winners' prefixes are
  longer — and that is a caveat, not a refutation, since the metric is a rate per pressure-lock.

Per session the sign is the same in all four (71.9 · 71.9 · 58.3 · 65.0), none individually
significant at 9–15 decided pairs each.

**What it does NOT license.** Holm-adjusted p = 0.077 is not significant, and all four sessions have
now been used, so nothing is held out. This is exploratory. Confirming it needs a NEW session, run
against a pre-registered direction and threshold — the same exploratory/confirmatory split the
forecast metric used, with git as the audit trail. Until then it is a candidate, not a finding, and
it does not earn a column.

### Fallout: a stale cache was feeding the published artifacts

`pairs-cache.json` was keyed on the rule flags and the replay directory but not on the code that
decides the rows. Clause 2 changed `isVerifiedForecast` on 2026-08-05 without bumping `CACHE_V`, so
every consumer kept reading pre-clause-2 rows: the committed `forecast-facts.json` carried
`round AUC p=0.211` on 16 decided pairs while the live classifier scored 0 forecasts for everyone
and therefore tied every pair. Fixed by keying the cache on a sha256 of `forecast.ts`, `sim.ts` and
`verified-prefix.ts`, so a rule change invalidates it without anyone remembering to. All four
artifacts re-emitted. `emit-forecast-facts.ts` now also says "round AUC undecidable — 0 decided
pairs" instead of silently dropping the line when the test has nothing to decide.

---

## Open — 2026-08-07

### 1 — Pre-register `downstack rate under pressure` BEFORE the next session is recorded

**Instrument question DECIDED 2026-08-18 (see the end of this item); the test itself is still parked
on the bank, which is about half full.** Nothing here was breached — the registration landed
2026-08-07, before every session it governs.

The triage above left exactly one candidate alive: rows cleared per piece while garbage is on the
board. Pooled AUC **67.6%** on 51 decided pairs, exact p=0.011, Holm 0.077, same sign in all four
sessions (71.9 / 71.9 / 58.3 / 65.0), and its pre-declared control — the same rate with *no* garbage
on the board — sits at 45.4%, so it is not "clears more" in disguise.

It cannot be strengthened with the data already in this repo. All four sessions were used to find it,
so nothing is held out, and re-reading them is exactly how a 0.077 turns into a 0.03 that means
nothing. The only thing that can move it is a session that does not exist yet — and only if the
prediction predates that session. So it is written down now, in full:

- **Estimand** — paired AUC, winner vs loser, of `downstack rate` exactly as `board-metrics.ts`
  computes it today: rows cleared per piece over locks whose PRE-lock board carries at least one
  garbage row, over the verified prefix only. No re-definition afterwards.
- **Unit** — the player-round, paired by `decideWinner` (the player still alive at the end).
- **Direction** — ONE-SIDED, winner higher. A significant result the other way is a failure, not a
  discovery.
- **Test** — exact sign test over decided pairs, with the decided count always printed beside it.
- **Threshold** — p < 0.05 one-sided **on the new data alone**. Pooling the new session with these
  four is not a confirmation and must not be reported as one.
- **Controls that must also hold** — the calm-clear-rate control stays inside 45–55%, and the
  verified-prefix-length imbalance is reported alongside (59.6%, raw p=0.033 on the exploratory set:
  exposure is not balanced, and that is a caveat carried forward, not a fixed bug).
- **What kills it** — a new session at or below 50%, or the calm control moving with it.

**How much data this actually needs, computed rather than hoped:** the exact sign test needs
≥12 of 15 wins to clear 0.05 one-sided, which at the observed 68% has **24% power**. One session
(9–15 decided pairs) cannot decide this and running it as though it could is how a null gets called
a finding.

| decided pairs | wins needed | power at true 68% | at true 60% |
|---|---|---|---|
| 12 | 10 | 21% | 8% |
| 15 | 12 | 24% | 9% |
| 30 | 20 | 65% | 29% |
| 50 | 32 | 78% | 34% |

So: bank sessions until **~50 decided pairs exist outside the exploratory four** (roughly four more
sessions at the current rate), test once, and report whatever comes out. Anything short of that is
parked, not pending. Nothing here goes in a report until the above is satisfied.

**Two updates this pre-registration needs, recorded 2026-08-16 and neither noticed when they
happened.** First, the bank is about half full: 2026-08-09 and 2026-08-14 arrived after registration,
134 rounds between them, so "roughly four more sessions" is now roughly two.

Second, and this is the one that matters: **the estimand froze a computation that no longer exists.**
The registration says "exactly as `board-metrics.ts` computes it today ... over the verified prefix
only. No re-definition afterwards." Since then the hoisted-DAS fix (2026-08-11) lengthened the
verified prefix by **+31%** and the board source moved to `runCaseOracle`. The metric is the same
formula over a materially larger and differently-produced denominator. That is not cheating — nobody
changed it to chase a result, and both changes are improvements — but it does mean "as computed then"
is now ambiguous, and the ambiguity must be resolved **before** the test runs, not after seeing it.
The honest options are: re-register against the current implementation and treat 08-09/08-14 as
exploratory too (safest, costs two sessions), or run it on the current implementation and report the
prefix change as a deviation with the exploratory figures re-derived under the new prefix for
comparison. ~~**Pick one in writing before the seventh session lands.**~~ A pre-registration that
quietly tracks its own implementation is not a pre-registration.

**DECIDED 2026-08-18 — option two. Run on the current instrument, pinned by hash; 08-09 and 08-14
stay in the confirmatory bank; the instrument change is reported as a deviation.**

- **The instrument, named by bytes rather than by "today".** `runCaseOracle` as the board source,
  over the post-hoisted-DAS verified prefix, pinned at commit `5ee5796`. The estimand is not one
  file: `pipeline/preregistrations.json` pins the hash and `pipeline/check_preregistrations.py`
  walks the import closure of `board-metrics.ts` — **46 files**, the vendored Triangle engine
  included, because a re-vendor changes the boards and therefore the number.
- **This is a deviation in instrument, not a new hypothesis.** Estimand (paired AUC of rows cleared
  per piece over locks whose PRE-lock board carries garbage, verified prefix only), unit (the
  player-round, paired by `decideWinner`), direction (one-sided, winner higher), test (exact sign
  test with the decided count printed beside it), threshold (p < 0.05 one-sided on the new data
  alone) and controls (calm-clear rate inside 45–55%, prefix-length imbalance reported) are all
  unchanged from 2026-08-07. What changed is the machine that computes it, and it changed for
  reasons documented independently and blind to this hypothesis: the hoisted-DAS fix (`c9f3065`,
  2026-08-11) and the oracle board source (`a38ccc1`, 2026-08-12) are both drift work, neither
  mentions downstack, and the estimand has never been computed on either banked session.
- **The ambiguity was sharper than "the prefix moved".** `board-metrics.ts:25` still imports the
  hand-port `runCase` and `:109` still calls it; the file was last touched 2026-08-06 (`f5ee923`),
  *before* the oracle migration. Fifteen other files in `pipeline/sim` and `pipeline/openers` are on
  `runCaseOracle`. So "exactly as `board-metrics.ts` computes it today" named an instrument the rest
  of the repo has demoted — the registration was not tracking its own implementation, it was frozen
  against an implementation nothing else uses. Naming `runCaseOracle` is what makes the pin mean
  the same thing as the rest of the corpus work.
- **The apm/pps/vs re-source (2026-08-15) does not touch this.** `board-metrics.ts` reads none of
  that triple — grep count 0 — so the third instrument change of the month is not a deviation here.
- **PARTIAL UNBLINDING, disclosed.** CLAUDE.md publishes the *unconditional* per-piece DS paired AUC
  for both banked sessions (08-09: 66.0, 08-14: 70.2). That is not the registered estimand — the
  registered one conditions on garbage being on the pre-lock board — but the two are correlated, so
  the bank is not blind and the confirmatory test must say so when it runs. This is a caveat carried
  forward, like the prefix-length imbalance above, not a reason to discard the bank: the conditional
  estimand itself has never been computed on 08-09 or 08-14.
- **What is still parked.** The test. Two banked sessions is roughly half of the ~50 decided pairs
  the power table above prescribes. Nothing goes in a report until that is satisfied.

The rule this encodes, and the reason it is a gate and not this paragraph: **a pre-registration is a
script plus a pinned hash plus a gate, or it is a wish.** Three times in one week this repo has
measured the same shape — an obligation with no gate does not survive contact with its own velocity.
`check_cross_artefact` was one (two artefacts of one session drifting because `verify-session` only
ever sees one directory), the 2026-08-16 ROADMAP audit was another (six items filed open that were
already done). This item was the third, and the only thing that had noticed in eleven days was a
person re-reading it.

### 2 — The C-Spin negative is bounded by CATALOGUE COVERAGE, not by the matcher

**Updated 2026-08-10: the corpus is five sessions now (358 clean bags), the same null holds, and it
has been shown to survive the set choice — which is what the rest of this item asked for.** See
`pipeline/openers/README.md` for the table. Two things changed:

- **The C-Spin set is worse than "3 openers" suggested.** Not one of the three names `isCSpin`
  selects is the C-Spin as harddrop draws it: `Fake C-Spin {JP: 偽TKI}` is by its own name a fake,
  `Secspin` merely ends in those letters, and the third is a compound page listing `SDPC-Spin`
  among eight names. The set arguably contains **zero** genuine C-Spins, so a null computed over it
  alone was a statement about very little. `openers.test.ts` now asserts the three names, so this
  paragraph fails a test rather than quietly outliving the catalogue.
- **Widening it does not move the answer**, which is the finding that makes the null reportable.
  C-Spin is commonly identified with TKI; `TKI-3 {Alt: TKI}` is catalogued with 12 pages `isCSpin`
  does not select; adding them (6 openers, 24 pages) leaves the nearest bag at **6 cells** and the
  within-4 count at **0**. So the null no longer depends on settling whether C-Spin *is* TKI. Same
  shape for DT Cannon: narrow (6 openers) and widest (48 openers, any name carrying "DT") agree.

What remains true and unfixed is the sentence below.

`pipeline/openers/` establishes: 0 of 358 clean first bags come within four cells of a catalogued
C-Spin. The catalogue behind that sentence is **3 distinct C-Spin openers across 8 drawn pages**, out
of 360 openers and 783 pages. So the claim the repo can make is "**not these C-Spins**". "No C-Spin
anywhere" is not available at any distance threshold, and no amount of tuning gets it.

Better matching code cannot fix this. The matcher already round-trips every C-Spin page it holds,
finds their mirrors, rejects a junk board, and is alignment-checked against a one-row shift. What is
missing is **data**:

- harddrop's own C-Spin page draws setups the community catalogue does not carry —
  `pipeline/sim/wiki-cspin-boards.json` already holds 38 placements parsed from it, in a different
  format, so a converter would widen coverage today;
- the wiki calls C-Spin a **family** ("there are many C-Spin openers", ZST core, vertical and
  horizontal T), which means an enumeration BY CONSTRUCTION — J and L building an overhang over a
  1-wide covered well — would bound the family instead of sampling it;
- `knewjade/solution-finder` enumerates setups satisfying a pattern, and is the right tool for that
  enumeration if it is worth doing.

Until one of those exists, every C-Spin statement in this repo carries the coverage caveat, and
`pipeline/openers/README.md` says so in the same words.

**What the first bag could never answer, and now is answered elsewhere.** Board comparison asks
"did they build this shape", which coverage bounds. The two openers are also distinguishable by
something coverage cannot touch — the ORDER of their two T-spins. DT Cannon (開幕DT砲, "Double
Triple Cannon") is a Double then a Triple; the C-Spin is a Triple then a Double.

**The five-session figures below were superseded by the sixth session, and the difference is the
finding, not a rounding.** At six sessions the split is **454 C-Spin order to 1 DT order of 455**
(summed from the committed `sim/opener-facts.json`, 2026-08-17) — so "0 run the DT order" is no
longer true, and the single exception is the corpus's **first and only DT Cannon**: 2026-08-14
`replay-2026-08-14-2.ttrm` r3 yachi, named independently by two metrics (the spin ORDER, and an exact
first-bag match against harddrop's DT Cannon drawing). Through five sessions every exact first-bag
match had been a PCO, which made "the instrument only ever finds one thing" a fair worry; that is
what the sixth session answered. It is pinned as a named exception in `openers.test.ts`
(`DT_ORDER_IN_OPENER`) rather than absorbed into a relaxed bound, so a second one must be
investigated. The rest of this item's argument — that the null is bounded by catalogue coverage, and
that widening the set does not move it — is unaffected.

**A trap worth recording, because I nearly published it.** `first_bag.clean` in the artefacts sums to
**663 of 760** at six sessions, and `pipeline/openers/README.md` says **358 of 592**. Those are NOT
the same quantity measured at two corpus sizes: the README counts *7-piece* clean first bags, while
`first_bag.clean` counts 6-**or**-7-lock ones, since `OPENER_LOCKS = [6, 7]` was added later to reach
the players who hold a piece through bag 1. Replacing one number with the other would have looked
like a routine staleness fix and would have silently changed what the sentence measures. The README's
table is dated "all five sessions" and is a correct record of that date.

Over five sessions,
of the 221 verified rounds holding both spins, **221 run the C-Spin order and 0 run the DT order**,
and dropping the verified-prefix window widens it to 277/277 with the split unchanged. That is a
clean separation with no catalogue in it at all, and it is the spine of the new report section
(`pipeline/opener_section.py`, fed by `pipeline/sim/emit-opener-facts.ts`, quarantined outside the
claims chain like the forecast section).

### 2b — The saturation gate has fired, and the decision it defers is now live — DONE (RESOLVED, global)

**DONE 2026-08-12, `147e7f8`; struck here 2026-08-16.** The decision was taken, **in favour of the
GLOBAL gate**, and it is gated — not deferred. What settled it: the switch to the oracle board source
(verified prefix 24.8% → 92.3%) took the deferred list from 2 risers to **14**, and on all 14 a T-spin
was **already globally available when the roof went up**. A forecast is a slot built while none was
available; if one was already on the board, executing a different slot that happened to rise
slot-locally is opportunism, not foresight. So `forecast-saturation.test.ts` stopped pinning identities
and now asserts the PROPERTY that makes the decision sound (`roseWithoutRoofTspin` empty) — a future
riser on a board with NO global T-spin at the roof would be a genuine masked-forecast candidate and
fails there, which is what the list protected, without enumerating a growing corpus.

**Everything below this line is superseded.** In particular "changing `improved` moves every published
forecast figure in four sessions" is no longer the reason to hesitate — the reason is that the global
gate is now the *justified* choice, and a slot-local rewrite would be a regression rather than a
deferred improvement.

Measured 2026-08-16 at six sessions while confirming this, because the numbers below are worth having
and the entry quoted none of them — global vs slot-local `improved` over all 3 926 records in the
verified prefixes.

**Provenance, per this section's own measured/unverified convention.** The counterfactual was computed
by an agent's probe; what I re-ran on the main thread is its **control**, which is the part that can be
checked against something committed: the probe's GLOBAL side reproduces all **12 player-entries of all
six `sim/forecast-facts.json` exactly, 0 mismatches**, and its baseline corpus `forecast_total` of 6 is
the committed sum. So the driver is the shipped one and the global column is not a re-derivation. The
slot-local column has no committed counterpart to check it against and is **unverified** in that
narrower sense — it is one probe, and its own `roseWithoutRoofTspin` analogue is separately gated by
`forecast-saturation.test.ts`, which is green at six sessions.

| | slot-local YES | slot-local NO |
|---|---|---|
| **global YES** | 1 769 | **20** |
| **global NO** | **18** | 2 119 |

Both off-diagonal cells matter and this entry counted neither correctly. `global-no / local-yes` is
**18**, not the "two deferred risers" recorded below — the 2 were a five-session, hand-port figure.
And `global-yes / local-NO` — 20 events the global max credits while the executed slot did not
improve — **had never been counted at all**, in either direction. A slot-local rewrite is not
"catch 2 more": it is 38 reclassifications, 20 of them removals.

Following all 38 through clauses 2-4: `mechanism_established` 9 → 15, `forecast_total` **6 → 7**
corpus-wide. The one addition is `2026-07-22 pinglamb replay-8 r0 lock 48`, which is the same event
the `access` branch would claim if it were inserted before the strictly-inside test — so the two
open questions overlapped on exactly one record. No session's published headline breaks: 2026-08-14 is
the only session printing 「冇一個 tucked 消行 T-spin 符合曬四項條件」 and it stays at 0.

The 2026-08-16 note further up — "the `access` branch must not be written so a slot-local rewrite has
to redo it" — is satisfied and moot in the same stroke: the branch is a counterfactual on `A` alone,
so global-vs-slot-local lives entirely in the availability function it calls, and there is no rewrite
coming anyway.

**`forecast-saturation.test.ts` held `reactiveRose === 0` over four sessions. On 2026-08-10 it went
to one:** `2026-08-09 pinglamb replay-2 r5 lock 26` rises 1 → 2 slot-locally while the board's
global best does not move, out of 313 reactive events across five sessions. So `improved`'s
global-max gate is losing exactly one forecast today, and the slot-local rewrite the test was
written to force is no longer hypothetical.

**Not done here, deliberately.** Changing `improved` moves every published forecast figure in four
sessions; that is a decision to take on its own terms, not as a side effect of adding an unrelated
metric. The test now pins the riser BY IDENTITY rather than by count, so a second one still fails —
a count can only be updated by writing a bigger number, which is how a gate that found something
becomes a gate that records that something was found.

**Update (2026-08-11): the second riser has now landed** — `2026-08-01 pinglamb replay-6 r4
lock16` (localJ 0 → 1), surfaced not by new behaviour but by the hoisted-DAS fix's longer verified
prefix bringing lock16 into scope (see "Simulator drift" below). Both risers are now named in
`ROSE_KNOWN`. The by-identity design worked as intended — it forced this to be a conscious
addition rather than a silent count bump — but two deferred instances now stand, so the slot-local
decision is that much more live.

**How it stayed hidden is the more useful half.** That test's `SESSIONS` admits a session only once
it has a `sim/` directory. 2026-08-09 had none until `opener-facts.json` was written into one, so
the test scanned four sessions while appearing to scan every session present — a corpus defined by
an incidental directory's existence, reporting full coverage. Worth a sweep for the same shape
elsewhere; `pipeline/sim/cross-tslot.test.ts` carried a hardcoded four-session list and had
likewise never seen 2026-08-09. **That sweep happened on 2026-08-15 (`ab962bc`) and found three
instances, all now at six sessions** — the workflow loop, `cross-tslot.test.ts:74`, and
`cross-tslot-multi.ts`. Extending the test's list failed it immediately, 39033 → 61656 boards, while
its differential stayed empty. This paragraph read as still-open for a day after the fix landed, two
sections above the entry recording it; that is the same staleness class it describes.

**And the sweep fixed the three on ONE axis while leaving them inconsistent on another — closed
2026-08-17 in `cd0ee11`.** The evidence was already sitting in this paragraph: `cross-tslot.test.ts`
reports **61 656** boards, while `cross-tslot-count.ts` and `cross-tslot-multi.ts` reported **20 226**
over the same six sessions. Same corpus, three-times-different denominators, because the test had
migrated to `runCaseOracle` on 2026-08-12 and the two gates had not — they were still building their
board population with `runCase`, the hand-port. So the two gates that check `bestTspinLines` against
the compiled Rust `cc-oracle` — the scalar every published forecast figure is computed from — covered
**32.8%** of the boards the metric actually consumes, under a CI comment advertising "every
verified-prefix board of every session".

Widening them to `runCaseOracle` makes both go red on **6** boards, and that is the part worth
recording: it is not a detector defect. All six are near-topout (`stackTop` 17-19, no T-spin
reachable at all), which is precisely the sanction `cross-tslot.test.ts` already carried and the two
gates had never heard of — two gates on one question with different rules, and the weaker one scoped
to the board source that hid the disagreement. `cd0ee11` moves both to the oracle source and hoists
the sanction into `pipeline/sim/tslot-sanction.ts` so a third rule cannot drift in. **The two halves
are not separable**: at the hand-port scope the sanction is unkillable (0 false negatives with and
without it), so hoisting it alone would have shipped a decorative guard.

**A session list going stale is the shape this section is about; a BOARD SOURCE going stale is the
same defect one axis over, and nothing was watching that axis.** `147e7f8` moved the board source on
2026-08-12; `ab962bc` swept the session lists three days later and reported "three instances, all now
at six sessions" — a sweep along the axis it was looking at, past two gates left on the old source by
the migration three days before it. Widening a gate's corpus is a mutation test of that gate; nothing
plays the same role for the gate's INPUTS.

**2026-08-16 —— 呢一項同下面個 fifth `Mechanism` 係同一個形狀,做嗰陣要一齊諗。** 兩者都係「個
metric 攞成塊板一個 global 數字嚟答一個 slot-local 嘅問題」:`improved` 用嘅係成塊板嘅 best
availability,而兩個 riser 都係 slot-local 升;而 `localiseMechanism` 冇 access bucket,係因為
`bestTspin` 嘅 availability 係 reachability,而個 step model 淨係識問 formation。新嗰個 access
branch 都係用 `bestTspinLines`(即係 global),所以 slot-local 改寫一落嚟,佢要一齊改。寫個 branch
嗰陣要留意呢一點,唔好寫到 slot-local 改寫要重做佢。

**收咗(2026-08-16),而且兩邊都收:** access branch 落咗(`22ab03e`),個形狀係「淨係喺 `A` 度刪走
同一批行」嘅 counterfactual,global 定 slot-local 完全困喺佢叫嗰個 availability function 入面,所以
一個 slot-local 改寫係換個 measure,唔使動個 branch 本身 —— 呢個 note 要求嘅嘢做到咗。而個 slot-local
改寫本身亦都唔會嚟:上面 2b 已經話咗,個決定 2026-08-12 就落咗,揀咗 global,而且有證有 gate。所以呢
兩件事嘅共同點仍然啱(兩者都係 global 數字答 slot-local 問題),但佢已經唔再係一個要一齊做嘅顧慮。

## T-Spin Forecast — covering the definition's state space (2026-08-08)

A four-agent sweep enumerated the metric's dimensions and cross-tabbed every cell against corpus
instances, fixtures and lemmas. Two commits landed from it (`7b4eb51`, `58378a5`). What follows is
the part that did **not** land: the inventory is the deliverable here, so "cover all possibilities"
is a finite task rather than an aspiration. Roughly a third of it is done.

Every item is marked **measured** (I ran it) or **unverified** (reported by an agent, not reproduced).
That distinction is load-bearing — of the four agent reports, each contained at least one claim that
did not survive checking: a wrong symptom, a wrong file path, a crash misread as a false positive, a
re-derivation of an already-closed finding, and a "surviving" mutant that dies.

### 1 — The two-piece roof: a rule the corpus can NEVER exercise. Highest value. — DONE

**DONE 2026-08-09, `33b233b`; struck here 2026-08-16.** The second two-placer fixture is
`twoPlacerRoof()` in `forecast.test.ts`, provs {1,4}, and it asserts all three things this entry asks
for: the window (`roofFrom` 4, `separation` 3), the ANSWER (`reactive` under `max`, a VERIFIED
`forecast_garbage` under `min`), and clause 2's comparison base (its own test, one floor provenance
either side of 4). With it and the provs-{1,5} fixture both skipped, the `max`→`min` mutant survives
the entire corpus — so this entry's "no corpus can distinguish them" is now measured rather than
argued. **This closure sat unrecorded for seven days**: it landed in `33b233b`'s commit message and
the entry below was never touched, which is the failure mode CLAUDE.md names — a commit message is not
documentation, nothing re-derives it.

**measured.** `Math.max(...placers)` (`pipeline/sim/forecast.ts`) is the whole "the roof's most recent
builder is the piece that set up the slot" rule. Censused over all 654 tucked T-spins: **every roof is
exactly one cell, 654 of 654.** So `placers` is a singleton in every real event and the corpus cannot
distinguish `max` from `min` — not now, and not at any corpus size. One fixture exists
(`forecast.test.ts`, provs {1,5}) and it is the only thing killing `metric/roof-oldest-builder`.

Near-forced rather than surprising: a flat T needs a three-wide pocket and covering a second cell
seals its only entry. That makes it permanent, which is exactly why it needs a fixture rather than
more data. Build a second two-placer board where `j` differs between `max` and `min`, and assert the
window, `separation` and clause 2's comparison base all move with it.

### 2 — A mini spin has never been the EXECUTED spin — DONE

**DONE 2026-08-09, `33b233b`; struck here 2026-08-16.** No mini/full asymmetry exists, and the
identity is now pinned (`forecast.test.ts`, "the EXECUTED spin has never been a mini") so a future one
fails rather than passing unnoticed. Same seven-day recording gap as item 1.

**measured.** `forecast.ts` admits any `spin !== 'none'`, and `bestTspin` counts minis as available.
Across the four sessions the verified prefix holds **exactly one mini lock**; it cleared lines and is
excluded only by the no-roof filter, never by the spin filter. So: 0 of 654 records, 0 fixtures. The
`mk` helper defaults `spin: 'full'` and the clause-4 loop varies the CLOSING clear's spin, not the
executed one. Any mini/full asymmetry is invisible today.

### 3 — `bestTspinLines` counts pre-existing full rows, and only `Bpre` has any

**CLOSED 2026-08-09 — the count is correct, not a latent bug.** `bestTspin` sets `lines` to the
TOTAL full-row count of the post-placement board, not the rows the T completes. That is the
game-faithful contract: the game clears every full row on lock, so "the lines this T-spin would
clear if it locked here" IS the total full-row count, and reading only the rows the T's own cells
complete would be the wrong number. It never misattributes because `bestTspin` only ever sees a full
row on `Bpre`, and every such row was completed by that step's own placement: `A = boards[t-1]` is
post-clear (never full), `B` and every `avail(t)` board have their full rows removed, and
`Bpre = A + this step's placement` — so the full rows are the placement's. The comment above
`localiseMechanism` ("can only LOWER avail(Bpre)") describes the descent-blocking effect; the
inflating effect it fights with only ever applies to placement-completed rows, so it credits
`placement` exactly rather than by mistake.

Probed on a real TSD to see the two effects: 0 extra full rows -> 2, one -> **3**, two -> **3**,
three or more -> **0** (the rows block the T's descent). Those extra full rows are a constructed
input, not a corpus one — exposure is **1 of 389** events whose causing step clears anything (the
single line-clear event), and even its inflated reading stayed under target, so nothing moves.
`bestTspin`'s doc now states the contract so the "total full-row count" is not re-read as a bug.

### 4 — `forecast_garbage` has no corpus instance and no spec backing

**measured.** 0 of 654 events, 0 with `mechanism = 'garbage'`, 0 with `garbageLoadBearing = true`,
and `roofIsGarbage` false for all 654. The arm rests on three hand fixtures over wiki boards.

`58378a5` establishes why the spec cannot help: `GarbageAmountCannotChangeAnyGap` proves two steps
clearing the same rows and differing only in `garbageRows` are indistinguishable to every gap-based
predicate, so **the model cannot adjudicate this branch in either direction** — it fires on garbage
CONTENT and `Step` has no hole column. `GarbageAloneCannotMakeAForecast` is not a refutation of it.
Adjudicating it needs `Step` to carry the hole column per inserted row, which is a model change.

~~Related and open: `garbageLoadBearing` is vacuous. Garbage arrives in-window in **121 of 654** events
and the flag is true in 0, so the corpus test asserting classifier/oracle agreement asserts `0 === 0`.
It needs the anti-vacuity treatment `property-forecast.test.ts` already applies elsewhere.~~

**DONE 2026-08-09 (item 4b), `33b233b`; struck here 2026-08-16.** Reachable after all: 288 constructed
cases, 144 of them load-bearing, so the corpus's 0 is asserted against a population where the flag is
true rather than against an empty one. The arm's lack of a corpus instance (the rest of item 4 above)
is unchanged and stays open — it is a different statement from the flag being untestable.

### 5 — Clause 2 `'undetermined'` has never reached a forecast kind — DONE

~~**measured.** `undecidedClause2` and the emitted `clause2_undecided` are 0 in all four artifacts. The
verdict is unit-tested but the reporting path that exists to stop a zero rate hiding an undecidable
case has never carried a non-zero value.~~

**DONE 2026-08-09, `33b233b`; struck here 2026-08-16.** Constructed end to end in `forecast.test.ts`:
`expect(r.undecidedClause2).toBe(1)`. The reporting path has now carried a non-zero value, so a zero
in an artefact means "none occurred" rather than "this path has never run". It is still 0 in all
**six** artefacts — that is the corpus, not the code. Same seven-day recording gap as item 1.

### 6 — Clause 3 is still witness-only — DONE

**DONE 2026-08-09, `6866f7a`; struck here 2026-08-16.** All three proposals below landed, plus one
correction to this entry: clause 3 is **not** unconditionally redundant beside clause 4 at
`minLines >= 1` — only given `BothSurvive`. See "Closed · 6" below for the detail; it is not repeated
here, because two copies of a closure is how this inventory got into the state this sweep is fixing.
The entry as originally written follows.

**measured.** Clauses 2 and 4 each have a universal `...IsNotAForecast` lemma; `58378a5` added clause
1's (`NotASpinIsNeverAForecast`). Clause 3 has none — nothing states `!GapClosed ==> !IsForecast`, and
`GapClosesOnlyByClearsBetween` / `GarbageNeverClosesAGap` are both single-step. Three proposals, in
dependency order:

- `GapEqualsRowsRemovedBetween` — lift the header's identity to a window of any length. Induct via
  `TrackSplit` / `RemovedBetweenSplit` with `h` symbolic, so the three-step ground blow-up does not
  apply. Needs `CountBetweenIsDistinctCount` (landed) as a prerequisite.
- `Clause3FollowsFromClause4` — turns the prose claim that `GapClosed` is redundant beside clause 4 at
  `minLines >= 1` into a theorem. One-line corollary of the above.
- `NothingRemovedIsNotEvenForecastShaped` — clause 3's first universal; strictly generalises
  `GapClauseIsLoadBearingAtZero` and the `minLines == 0` case `GarbageAloneCannotMakeAForecast` excludes.

### 7 — Modelling `improved` in Dafny is BLOCKED, not pending — DONE

**DONE 2026-08-09, `300b358`; struck here 2026-08-17.** `spec/Forecast.dfy` carries `availAtJ` /
`availAtK` (`:452-453`), `predicate Improved` (`:895`) and both halves of the difference theorem
(`:967` onward). **Read "Closed · 7" below before quoting a reason** — that entry already records
that the justification this item and `300b358` both gave is unsound, and it is not repeated here,
for item 6's reason: two copies of a closure is how this inventory reached the state the 08-16 sweep
was fixing.

**The blocker below was not discharged — it was side-stepped, and that distinction is the whole
content of this closure.** `availAtJ`/`availAtK` are `nat` FIELDS of `Event`, pure extractor input
(`spec/Forecast.dfy:451`), so no `BestTspinLines` function exists in the spec and no bounded position
set is ever needed. `<= 3` (`:485-486`) is a well-formedness assumption about the caller — every
board handed to `bestTspin` is post-clear — written down as `BestTspinLinesIsBoundedOnlyOnClearedBoards`
(`:830`), not a geometric fact about the T. So the final sentence below is **still true as stated**:
`:797` records that the spec does not prove `availAtJ`/`availAtK` are computed correctly, nor that
`Improved` and clause 3 measure the same thing. The repo does still say so — in the spec rather than
here, which is why this entry could sit stale for eight days.

~~**measured, from the codebase's own words.** It needs `BestTspinLines` as a max over reachable
placements; a finite max needs a bounded position set; `forecast.ts` states outright that the ROW
coordinate is not bounded by the engine (`vendor/core/srs.ts` is `if (row < 0) continue`), that the
`4*10*42 = 1680` bound is an ASSUMPTION resting on kick-table reasoning "nobody has turned into a
proof", and that `h < 40000` is "a LIVE belt rather than dead code". Discharging that boundedness
lemma is the prerequisite; until then the spec's clause 3 and the implementation's are different
predicates and the repo should keep saying so.~~

### 8 — Two sources of truth for "was a spin" — DONE

**DONE 2026-08-09, `6866f7a`; struck here 2026-08-16.** `WellFormed` now requires
`spinAtK == h[k-1].wasSpin`. Doing it exposed that `OnlyClause1SeparatesAFromF` had been green only
because the flag floated free of the history, and that 17 witnesses carried the same defect — all
fixed without weakening the invariant. See "Closed · 8" below. The entry as written follows.


**measured.** In every witness in both spec files `e.spinAtK == true` while `h[e.k - 1]` has
`wasSpin == false`, and nothing relates them. More broadly `WellFormed` never relates `spinAtK`,
`holeOpenAtJ`, `roofAt` or `floorAt` to `h` at all — clauses 1 and 2 have **zero history-side
content**, so the spec can prove the predicate reads those flags and never that a flag is right. The
corpus result turns on clause 2, which is one of the two.

### 9 — The spec mutation suite is 15 killed + 1 unresolved, not 16/16 — DONE

**DONE 2026-08-09, `6866f7a`; struck here 2026-08-16.** The root cause was not the time limit: the
harness tested TIMEOUT before ERROR, so a mutant with nine proved errors sitting behind one slow
obligation scored as a whole-file timeout. Fixed, and the obligation sped up — **18/18 killed**, so
the "either raise the CI limit or speed it up" choice below was a false one. See "Closed · 9".


**measured.** `58378a5` made `mutate-forecast-spec.sh` read the verifier's output instead of its exit
code, because Dafny exits 4 on a TIMEOUT and the harness scored that as a kill. It immediately
reclassified "gap test inverted (>= not <)", which times out at the default and resolves to KILLED at
`DAFNY_TIME_LIMIT=300`. Either speed that obligation up or run the suite at the higher limit in CI; a
standing TIMEOUT is an unread survivor.

### 10 — Unverified, carried from the sweep so they are not lost — DONE

**DONE 2026-08-09, `33b233b`; struck here 2026-08-16.** Both were reproduced, and the first was
**refuted rather than fixed**: the negative roof row is the correct generalisation and clamping it
would regress the straddle test, so it got a comment and no code change. Two of the three
"unreachable" guards are reachable through the exported `localiseMechanism` and got mutants plus
contract fixtures; the third is provably unreachable and got a comment. The census is **7,544
boards, not the 7,579 claimed below**. See "Closed · Item 10".

~~Neither was reproduced. Do not act on them without checking first.~~

- **Negative-row slots.** `bestRows` appends `min(rows) - 1`, so a slot topping at row 0 yields roof
  row -1; `back(-1)` then finds no match and returns -1, and the straddle test would admit every
  cleared row below the slot's bottom — over-attribution to `'line-clear'`. Claimed 0 of 7,579 boards
  observed, constructible.
- **Three unreachable guards** that survive mutation: `avail(t) >= target` at the garbage branch (the
  walk's exit condition may already establish it), `if (!slot)` after a positive `bestTspinLines`, and
  the `t <= j` early return. If genuinely unreachable they want deletion or a comment, not a mutant.

### 11 — Decision, not a task: does `insertMode` join the swept configs? — OBSOLETE

**OBSOLETE, struck here 2026-08-17.** There is no swept set left for `insertMode` to join:
`pipeline/sim/emit-forecast-facts.ts:88` is `const CONFIGS: [string, any][] = [['triangle-oracle', {}]]`
— **one** config, not seven. The decision below is about a sweep that no longer exists, so it cannot
be taken either way. CLAUDE.md's rule applies: the reason the entry existed is gone, so it goes
rather than getting redesigned.

What survives the deletion is the *figure*, and it is unchanged in kind: the published spread is now
a claim about **one** simulator config, which is a narrower statement than the seven-config one this
item was arguing about — `forecast_section._spread_clause` reads `simulator_configs_for_range` out of
the artefact and prints the count, so the report says which it is rather than implying a sweep.
Whether one config is enough is a live question, but it is not this one.

~~**measured.** `insertMode: 'immediate'` is legal, is used by `coverage-strict.ts` and
`triage-garbage-totals.ts`, and is not among the seven swept. Before `7b4eb51` it returned **13
verified forecasts** across the four sessions (2.83%) against 0.00% for `best`, every one
`mechanism: 'garbage'` with `garbageLoadBearing: false`. It now throws 20 times instead, and all seven
swept configs are unaffected. So the metric no longer reports a number it cannot justify — but the
published 0% is still a claim about seven configs, and whether that set is the right one is an
editorial call about what the figure asserts, not a bug.~~

## T-Spin Forecast — inventory resolved (2026-08-09)

A parallel expert sweep (four implementation agents + a fable-model reviewer + a read-only
verifier) worked the inventory above. Three commits landed: `33b233b` (sim fixtures + mutants +
the j=-1 fix), `6866f7a` (spec + the spec's first CI job), `5cc6573` (a numerator bug the
inventory could not see). Every agent claim was reproduced on the main thread before landing;
several did not survive that check and are called out below.

### Closed

- **1 — two-piece roof.** Second multi-placer fixture whose *answer* moves with max-vs-min, not
  just an intermediate. With both it and the provs-{1,5} fixture skipped, the max→min mutant
  survives the whole corpus — the "no corpus can distinguish them" claim, now measured, not argued.
- **2 — mini executed spin.** No asymmetry exists (nothing reads `lk.spin` but the admission test
  and the record's field); the identity is pinned so a future asymmetry fails, and it is the right
  answer — clause 4 already refuses a size exemption at the other end of the window.
- **4b — `garbageLoadBearing` vacuity.** Reachable: 288 constructed cases, 144 load-bearing via a
  landing shift, 144 not. The corpus's 0 is now asserted against a population where the flag is
  true, not `0 === 0`. Reproduced the 121/654-and-0 census independently.
- **5 — clause 2 `'undetermined'`.** Constructed end to end by the strict rule; `undecidedClause2`
  carries 1 for the first time.
- **6 — clause 3 universals.** `GapEqualsRowsRemovedBetween` (any-length window),
  `Clause3FollowsFromClause4`, `NothingRemovedIsNotEvenForecastShaped`. One correction to the
  inventory: clause 3 is **not** unconditionally redundant beside clause 4 at `minLines >= 1` —
  only given `BothSurvive`; the old `IsForecastShape` comment claimed the stronger thing and was
  provably imprecise.
- **8 — grounding `spinAtK`.** `WellFormed` now requires `spinAtK == h[k-1].wasSpin`. This exposed
  that `OnlyClause1SeparatesAFromF` was green only because the flag floated free of the history; 17
  witnesses carried the same defect. Fixed all without weakening the invariant.
- **9 — spec mutation suite.** Root cause was the harness testing timeout before error (a mutant
  with nine proved errors behind one slow obligation scored as a whole-file timeout). Fixed, and
  the obligation sped up. 18/18 killed, was 15 + 1 unread timeout.
- **The numerator blind spot (new, not on the list).** Four published reports carried a split-half
  reliability from the superseded `kind !== 'reactive'` numerator; under the live metric the figure
  does not exist. Fixed, re-emitted, and closed with a source scanner + an artifact test, both of
  which fail on the pre-fix artifact. This is the class the inventory structurally could not see:
  every item asked "is each cell of the definition exercised?", none asked "does every published
  figure come from this definition?". See `5cc6573`.
- **Item 10 — refuted, not fixed.** Claim A (negative roof rows) is a **non-bug**: the negative
  bound is the correct generalisation and clamping it would regress the straddle test — a comment
  records why, no code change. Two of the three "unreachable guards" are reachable via the exported
  `localiseMechanism` and got mutants + contract fixtures rather than deletion; the third is
  provably unreachable and got a comment. The census is **7,544 boards, not 7,579** (7,544 matches
  project memory; the inventory's figure was the outlier). The `j = -1` crash the sweep surfaced is
  fixed (it read `boards[-1]`, contradicting its own doc comment; 0 corpus exposure).

### Re-classified (fable-model review) — ALL ACTIONED

**The header read "not yet actioned" until 2026-08-16, by which point every item under it was
actioned** — 3 CLOSED, 7 DONE in `300b358` (the same day the line was written), 11 OBSOLETE. Each
body entry was updated in place and the heading above them was not, so a reader scanning headings got
the opposite of what the section says. That is the `## P5 — in progress` shape CLAUDE.md records,
and this section is where the audit that found it was written down — which is the useful part: a
heading is the one line nobody re-reads when they update the thing underneath it.

- **3 — `bestTspinLines` counts pre-existing full rows — CLOSED, the count is correct** (fable
  reversed its own "recommend fixing" on second look; the main thread had already reverted the code
  change). Measured under a patched classifier over 654 events × 6 configs: **zero classification
  changes, zero rate changes**. The reversal: counting every full row of the resulting board IS the
  contract — `bestTspin.lines` is "the lines this T-spin would clear if it locked here", and the game
  clears every full row on lock, not "the rows the T's own cells complete". `bestTspin` only ever
  sees a full row on `Bpre`: `A = boards[t-1]` is post-clear so never full, and `B` and every
  `avail(t)` board have their full rows removed, so every full row in `Bpre = A + this step's
  placement` was completed by THAT placement — crediting `placement` is exact, not an artifact.
  Subtracting the pre-existing count would be identity on every corpus board and would BREAK the
  contract on the constructed boards where it is not, so nothing is subtracted. Verified against
  `localiseMechanism` source before closing; `bestTspin`'s doc now carries the contract line.
- **7 — DONE 2026-08-09 in `300b358`, the same day this line was written — and its stated reason
  is unsound.** `spec/Forecast.dfy` has carried `availAtJ`/`availAtK`, `predicate Improved` and both
  halves of the difference theorem since then. The justification BOTH this item and that commit give
  for the `<= 3` bound — "a max over LINE COUNTS, bounded by 3, regardless of the position set" — is
  false: `bestTspin` scores every full row of the RESULTING board, so over n pre-existing full rows it
  measures 1 · 2 · 3 · 4 · 6 · 11. That is settled correct behaviour (Re-classified item 3), but it
  makes `<= 3` a well-formedness assumption about the caller — every board handed to `bestTspin` is
  post-clear — rather than a geometric fact about the T. Corrected in the spec 2026-08-16 with
  `BestTspinLinesIsBoundedOnlyOnClearedBoards` and `TheBoundOfThreeIsAttained`. A DONE record that
  repeats a wrong reason is worth less than none.
- ~~**7 — modelling `improved` was NOT blocked.**~~ The premise "a finite max needs a bounded position
  set" is false: `BestTspinLines` is a max over LINE COUNTS, bounded by 3, regardless of the
  position set's size. Cheap path (hours): add `availAtJ`/`availAtK: nat` to `Event` (exactly like
  the two flags already there, `<= 3`), prove `Improved` and `GapClosed` are *different* predicates
  with two witnesses + an anti-vacuity witness. No boundedness lemma. This matters: `improved`
  performs 653 of 654 corpus exclusions and is the single largest unmodelled thing.
- **11 — OBSOLETE (2026-08-16): the seven-config sweep it argues about no longer exists.**
  `emit-forecast-facts.ts:88` is now `CONFIGS = [['triangle-oracle', {}]]`, and :84-87 records why —
  the multi-config sweep hedged the hand-sim's option uncertainty, the reference engine has no such
  options, "so the sweep collapses to a single authoritative config and the printed simulator range
  is a point" (`147e7f8`). Both recommendations below target a mechanism that was deleted rather than
  narrowed; the artefact already states its config basis in `simulator_configs_for_range`.
- ~~**11 — `insertMode`, keep seven not eight.**~~ Four *other* legal garbage-timing configs
  (`cancelMode:inTransit`, `readyFrom:confirm`, `garbagespeed:0`, `insertAfterClear`) all measure 0
  without throwing, which strengthens the 0%. But the published `simulator_range [0,0]` is over seven
  configs, six of which vary piece kinematics and only one touches garbage — the axis the metric is
  actually about. Recommend: add the four that run (free, all 0), and emit the `insertMode`
  exclusion as data (`simulator_configs_excluded`) rather than dropping a throwing config silently.

### Consolidated

- **4 (main) + 8 (clause 2) are one model change.** Grounding `holeOpenAtJ`/`roofAt`/`floorAt` and
  adjudicating `forecast_garbage` both need a board-carrying `Step` (column information, which
  `Step` has none of today). Grounding clause 2 strictly subsumes `forecast_garbage`: clause 2 needs
  to know which cells each *placement* filled (`roofIsGarbage` is false for all 654), of which
  garbage hole columns are a subset. Driver is clause 2. Cheaper than it sounds — `Cell`, `Board`,
  `Filled`, `Width` are already declared in `Forecast.dfy` — ~~and referenced by nothing (dead
  today)~~. **No longer dead, as of 2026-08-16**, which makes this item's case stronger rather than
  weaker: `BestTspinLinesIsBoundedOnlyOnClearedBoards` (`Forecast.dfy:830`) and
  `TheBoundOfThreeIsAttained` (`:857`) are stated over exactly that vocabulary, with `FullRow` /
  `Filled` exercised in the proof. So the board vocabulary is not merely declared — it has been
  proved about, and a board-carrying `Step` would extend something live instead of resurrecting
  something dead. (`654` is a four-session figure; see the corrected heading above.)

### New, carried so they are not lost

- **`roofIsGarbage` anti-vacuity — CLOSED 2026-08-09.** Was 0 of 654 with no fixture, same vacuity
  class as 4b. Unlike `garbageLoadBearing` it gates no classification — it is the diagnostic
  `run-forecast.ts` prints as "roof literally IS garbage (strongest signal)" — so the fix is one
  discriminating pair rather than a population: `roofOwner: -1` (garbage overhang) → true,
  `roofOwner: 2` (built) → false, both non-empty, mutation-checked (hardcoding the flag false fails
  the test). `forecast.test.ts`.
- ~~**`determinable` degrades silently at `j = -1`.** Even with the crash fixed, a garbage roof has
  `determinable === false`, so the strict clause-2 rule falls back to loose co-occurrence there.~~
  **DONE 2026-08-17. It was worse than "degrades", and the entry understated it.** The kind ladder's
  first condition was `!(strict && determinable)`, so a STRICT run with an undeterminable window took
  the LOOSE branch outright and could emit `forecast_garbage` / `forecast_lineclear` with
  `loc === null` — a forecast KIND with no mechanism behind it. Nothing downstream catches that:
  `isVerifiedForecast` tests the kind and clauses 2 and 4 and never asks whether a mechanism was
  established, and `emit-forecast-facts.ts` computes `mechanism_established` as `fg + fl`, so the
  event would have been published as mechanism-established *by construction*. Proved on a constructed
  fixture before the change, not argued: a garbage roof plus garbage in the window yielded
  `forecast_garbage` with `mechanism: undefined` under `strict = true`.

  Fixed by splitting the condition — `!strict` takes the loose ladder, `strict && !determinable` is
  `reactive` (no board at the roof, so no mechanism can be established). `reactive` rather than a new
  kind because the record already carries `determinable: false`, which is where "could not be asked"
  is distinguishable from "did not improve".

  **Exposure is 0 of 3926 records over six sessions** — `boardJ` is null exactly when `j === -1`, a
  roof with no placing lock, i.e. a garbage overhang, and `roofIsGarbage` is false everywhere — so all
  six artefacts are byte-identical under the change. That is what makes it safe, and it is also why
  only a fixture can hold it: `forecast.test.ts`'s `a garbage roof (j = -1) is NOT scored by
  co-occurrence in strict mode`. Reverting the condition kills 2 tests.

  **One existing test was asserting the bug.** `forecast_lineclear: a line clear falls between
  roof-build and execution` called `forecastMetric` at its default `strict = true` and asserted
  co-occurrence behaviour — it passed only because `mk` without boards emits `boards: []`, which is
  itself how `determinable` goes false. It is now an explicit `forecastMetric(f, false)` test of the
  LOOSE rule (which `LOOSE=1` must keep reproducing) plus the strict assertion that would have caught
  the fallback. A test that reads as covering the strict rule while exercising the fallback is the
  same shape as this file's header already warns about.
- **Layer 1 of the numerator gate is deferred.** A branded `VerifiedCount` type would make a
  hand-rolled numerator a *compile* error rather than a scanner finding — the right fix — but this
  tree has no typechecker (no tsconfig, no tsc step; `check_ts_imports.py` is the homemade stand-in).
  Its true cost is "adopt a typecheck step for the whole TS tree", a separate decision.

## BFS arrival key — landed, and what it left behind (2026-08-10)

`bestTspin` deduped on `(rotation, col, row)` while its admission test also read the arrival mode,
so a shift or soft-drop reaching a position first discarded the kicked rotation arrival behind it.
Found by porting cold-clear-2's movegen as a second opinion, which keys on `Placement` (spin
included) and does not lose it. Fixed in `0b0aaf6`; proved in `spec/BfsKey.dfy` (`dfd2834`);
191 of 8 995 verified-prefix boards gained exactly one line, 0 lost, published classifications
unchanged on all five sessions, every committed `forecast-facts.json` byte-identical. Open items
below are what the work turned up and did not close.

- **`bfs-cap.ts` measured a REPLICA of the search — CLOSED 2026-08-16.** It imported `sim.ts` and
  `vendor/core/srs.ts` and never imported `forecast.ts`; it walked its own copy of the BFS. So it
  printed the same 688 for the shipped and the fixed engine, and **that agreement was worth nothing
  as evidence** — it cannot disagree with an engine it never calls. It now drives the shipped
  `bestTspin` through a new opt-in `withBfsTrace`, which derives its figures by walking the real
  `q` AFTER the search, so the hot path pays one null test per call and nothing per edge.
  **No published figure moves**, which is the useful part of the result: 688 distinct positions
  and 848 pair queue both reproduce exactly, at 1.23 entries per position — verified against the
  pre-change file run out of `git show HEAD:`, not against this entry's account of it. Every
  committed `sessions/*/sim/*.json` re-emits byte-identical under the change.

  **The replica was wrong TWO ways, and the second is the stronger argument for deleting replicas.**
  The first is the one above: it could not disagree with an engine it never called. The second is
  that it **printed a different number from the file it was supposedly measuring** — it divided the
  40 000 cap by the position count and reported 58x of headroom, where `forecast.ts`'s own header
  says ~47x. Those two numbers sat one file apart, in contradiction, and nobody noticed, because
  noticing required knowing that「states explored」in one file and「pair queue」in the other were
  different quantities wearing the same name. "It printed the same number twice" is a weak
  indictment; "it silently disagreed with its subject" is the real one. It prints both quantities
  now, separately labelled, and 47.17x.
- ~~**PARTIAL (checked 2026-08-16): the machinery is done and better than this asked; the controls
  themselves still do not exist.**~~ **CLOSED later the same day** — the audit was right at the time
  it was written: `mutate-forecast.ts` carried the full expected-verdict system
  (`Verdict = 'killed' | 'survived'` per entry, a control that starts dying fails the run, STALE as
  a distinct outcome) and **no entry declared `expect: 'survived'`**, with no poison entry. The
  three controls and the poison were added hours later; see the entry directly below, which is the
  same item and carries the measurement.
- **The control mutants `pipeline/sim/README.md` claimed did not exist and never had — CLOSED
  2026-08-16.** The claim was corrected in `8d44543` by *deleting* it, not by building them, and
  the machinery-without-controls state was annotated PARTIAL by the 2026-08-16 ROADMAP audit. Both
  halves are now real. The machinery: each entry in `mutate-forecast.ts` carries an optional
  `expect` defaulting to `killed`, and a mismatch in either direction fails the run. The controls:
  three `expect: 'survived'` entries — `bestTspinLines(b) > 0` → `>= 1` on an integer count,
  `x !== 'none'` → `!(x === 'none')`, `filter(...).length` → `reduce` — and `poison/spawn-column`,
  the BFS spawning at column 9. Measured over the default suite: **52/55 killed, 3 controls held,
  0 mismatched**, the poison among the killed.

  **Each control is equivalent by an argument checkable by eye, and deliberately not by "the suite
  still passes"** — justifying a control that way is circular, because the suite agreeing with it
  is the exact thing the control exists to test. What the four buy is the one failure a mutation
  harness cannot see about itself: if `bun test` silently stopped reaching `forecast.ts` — wrong
  path, a test file erroring on import, an `execSync` throwing for its own reasons — every defect
  injection would report `killed` and the run would look like the best in the file's history. So
  the deleted companion sentence ("a sweep where everything dies is a syntax error") is true now
  and was not before: everything dying means the three controls died.
- **`mutate-forecast.ts` restored its startup snapshot unconditionally — CLOSED 2026-08-16.** It
  snapshotted `forecast.ts`, planted, tested, restored — with no check that the file moved
  underneath it, so a concurrent write was silently overwritten. Strictly worse than the abort fixed
  in `d17a454`, because it destroyed work rather than mis-reporting. The guard is `ours()`: the
  harness compares the file against what IT last wrote and refuses rather than clobbers.
  **Checked before every PLANT, not only before the restore** — a restore-time check alone protects
  the last write and nothing before it, because the next `writeFileSync` in the loop would have
  overwritten the concurrent edit long before the restore ran and the comparison would then match
  again. A refusal leaves the file alone, says so loudly, and deliberately does NOT unlink
  `.mutbak`. Demonstrated, not reasoned: a write planted into `forecast.ts` mid-sweep aborts the run
  at the next plant with rc 1 and the backup still on disk. Two related traps, both hit on
  2026-08-10 and both still true: a planted mutant in a tracked file is exactly `+1/-1` on
  `git diff --stat`, and a test run against a planted tree reports plausible failures that are not
  regressions.
- **`arrival-key.test.ts` was not in the mutation baseline — CLOSED 2026-08-16.** `mutate-forecast.ts`'s
  default set was `['forecast.test.ts', 'wiki-fixtures.test.ts', 'forecast-corpus.test.ts']`, so the
  fixture that proves this whole fix contributed no kills to the main sweep, and there was no mutant
  for the arrival key in that harness at all. Both halves are done: the file is in the default set,
  and `key/revert-to-position` plants the pre-`0b0aaf6` behaviour (rotation arrivals dedup on the
  position key, `expand: true`). The two are one change, not two — without the fixture the mutant is
  not reliably killed by the corpus (191 of 8 995 boards gain a line and no published classification
  moves), and without the mutant the fixture guards a line nothing attacks.

  **This entry itself understated the hole, and that is worth recording.** It said a future revert
  "would be caught only by the separate `mutate-arrival-key.ts`" — **there is no such file**, in
  this tree or in git. So the honest statement of the pre-fix state is that a revert of the visited
  key would have been caught by no mutation harness at all; `arrival-key.test.ts` would have failed
  under `bun test`, but nothing was measuring whether that line was attackable. A named file that
  does not exist reads as coverage.
- **`sessions/2026-08-09/sim/forecast-facts.json` — CLOSED 2026-08-11 (`c9f3065`).** Was
  untracked, so the newest session was uncovered by the forecast-section gate (`verify.yml:280`
  guards with `if [ -f ... ]` and skipped it) and the blast radius of any forecast change was
  silently four sessions, not five. Committed alongside the hoisted-DAS regeneration, so all five
  sessions are now covered. Worth confirming `verify.yml` no longer skips it.
- **DONE — `cross-movegen.test.ts` (`fe9d64b` + `5ab03cb`), in CI at `verify.yml:717-720`.** Five
  deviations from the spec below, each deliberate: the oracle is the ORIGINAL cold-clear run as an
  external nix-built binary rather than a vendored CC2 port (executing a binary sidesteps the
  MPL-2.0 concern entirely); the invariant is `cc ⊆ ours`, not equality; the anti-vacuity liveness
  assertion is present; `fast_mode` under-reporting is handled via `MovementMode::ZeroGComplete`;
  and the no-180 shared-blind-spot statement lives in `pipeline/sim/README.md:233`, not the test.
  The kick tables got the separate exact check the item asked for as well (`cross-srs-tables.test.ts`).
  ~~The `cc-movegen.ts` standing gate is not built.~~ `cc-tslot.ts` cross-checks slot *presence* by
  shape-matching and structurally could not have caught this defect, which is about *reachability*.
  A cold-clear-2 port did catch it. Port from **CC2** (MIT/Apache — CC1 is MPL-2.0, see `fba5ddc`),
  run with `fast_mode` pruning disabled or it under-reports, carry an anti-vacuity liveness
  assertion, and state that it shares this engine's **no-180-rotation** blind spot so it can never
  detect the `wiki-fixtures.test.ts` `UNREACHABLE = {31,35,37}` class. No claim ids, no badges, same
  quarantine as `cc-tslot.ts`.

## Simulator drift — the hoisted-DAS fix, and what it leaves open (2026-08-11)

The Triangle.js oracle (`tools/triangle-oracle/`) was built as a headless, batchable board
oracle to map where `pipeline/sim` diverges from a faithful engine. Following its disagreement
map to a root cause found a real sim bug and closed the entire opening-divergence class.

**DONE (2026-08-11), `c9f3065`.** `.ttrm` keydowns carry `hoisted: true` when the client
recorded that direction as ALREADY held when the piece spawned — DAS is pre-charged, so the
piece slams to the wall rather than moving a single tap. The sim dropped the flag
(`verified-prefix.ts` never plumbed it, `InEvent` had no field) and treated every keydown as a
fresh tap. `scan-lock0.mjs` found 148/592 openers (25%) diverged sim-vs-oracle; `scan-hoisted.mjs`
found 146 of them carried a hoisted opening move-key. The ground truth was the client's OWN
recorded flag, stronger than a pixel capture — no live capture needed. Fix:
`dasTimer = e.hoisted ? handling.dcd : handling.das`, arming ARR when no charge remains.
Result: opening divergences **148 → 3**, corpus bit-exact **39.5% → 49.6%**, verified prefix
**+31%** (cross-tslot step total 7544 → 9878). `facts.json` is python-extracted, so claims,
Dafny and SMT were untouched (08-09 `verify-session`: 88/88 verified); the ripple was confined to
the quarantined opener/forecast tiers and their audit count-pins, re-blessed with comments. Guarded
by `pipeline/sim/hoisted-das.test.ts`.

**TODO — three open items the fix left, in the order they were surfaced.** ~~three~~ **TWO: item 1
below was resolved on 2026-08-12 and this copy of it was never struck** (see the DONE block on item
2b). The decision went to the **GLOBAL** gate, with evidence — all 14 slot-local risers had a T-spin
already globally available at the roof, so none was a masked forecast — and
`forecast-saturation.test.ts` now asserts that property instead of pinning identities. `ROSE_KNOWN`,
which item 1 names as the place both risers are pinned, was deleted with the list.

This is the same closure as 2b's, at a second site, and it is worth naming as a pattern rather than
just fixing: **the deferred decision was written down in three places** (2b, "T-Spin Forecast" item 7,
and here), each pointing at the others, so resolving it required striking three entries and only one
was struck. A cross-reference is not a single source of truth — it multiplies the sites that go stale.

1. ~~**Resolve slot-local gating (the decision two gates now force).**~~ RESOLVED 2026-08-12,
   `147e7f8` — global. The paragraph below is left for its measurement record only. The hoisted fix's longer
   prefix admitted a SECOND slot-local riser — `2026-08-01 pinglamb replay-6 r4 lock16`
   (localJ 0 → 1) — alongside the 08-09 one that section 2b already flagged. Both are now named
   in `forecast-saturation.test.ts`'s `ROSE_KNOWN`, and the full-round ordering control picked up
   one stray Double-then-Triple subsequence in two sessions (past the verified prefix, so
   `openers.test.ts` bounds it rather than pinning zero). All three point at the same latent
   decision — should the forecast/ordering metrics gate slot-locally instead of using the global
   `improved`? — which moves every published forecast figure and must be taken on its own terms
   (see 2b and "T-Spin Forecast" item 7). Not resolved unilaterally.

2. ~~**Chase the 3 residual lock-0 divergences.** After the fix, 3/592 openers still diverge
   sim-vs-oracle (2 "plain", i.e. non-hoisted, + 1). A separate, rarer cause — likely a
   movement/spawn edge case. `diag.mjs <file> <round> <user>` dumps the boards to localise it.~~
   **DONE 2026-08-17 — there was nothing to chase, and the hypothesis was wrong.** Re-measured at
   six sessions: **0 of 760 placement divergences**, against the 3 of 592 recorded here. Two closed
   under later work (the corpus grew 592 → 760 while the count fell), and the third was never a
   divergence:

   `scan-lock0.mjs` samples the oracle at `sim.locks[0].frame + 2`, a tolerance with no derivation
   behind it. The survivor — 2026-07-22 `replay-2026-07-22-2.ttrm` r0 pinglamb — has the sim locking
   an S at frame 1028 and the oracle laying **the same two rows, cell for cell**, at 1032. At the
   sample instant the oracle's board is still EMPTY, which encodes as a total mismatch and buckets as
   centroid `?` — there being nothing to take a centroid of. So "likely a movement/spawn edge case"
   was a guess at a phantom: the placement never differed.

   The scanner now re-asks at a wider window before calling anything a divergence, and counts the two
   outcomes separately, because they are different questions: a LATE LOCK is lock-timing (item 3's
   territory), a differing PLACEMENT is handling/spawn. Corpus reads 0 placement divergences and 1
   late lock, within +4 frames. **A tolerance constant that turns a timing difference into a
   placement difference is worse than no tolerance** — it does not merely lose precision, it
   misattributes the cause, and the misattribution is what got written down here for six days.

3. **Certify mid-round garbage timing (`garbagespeed`/cap).** ~~The opening class is closed but the
   corpus is still only 49.6% bit-exact~~ — **stale: it is 85.6% (2026-08-17, reproduced from
   `bun driftmap.mjs`: 34311/40064 locks over 760 cases), and 97.9% restricted to the verified
   prefixes (19803/20226, `--prefix`).** `tools/triangle-oracle/README.md` already carried both
   figures, measured 2026-08-15; this entry was not updated alongside it, so the remaining work was
   filed against a remainder of 50.4% when it is 14.4%. The two sites moved apart because nothing
   re-runs `driftmap` — the same shape as `dual-backed.json`'s stacked staleness behind an un-run
   `--check`. (97.9% is NOT the dual-backed section's 96.2%; the README says so explicitly and the two
   answer different questions.) The item itself stands — the bulk of the remainder is garbage-insertion TIMING,
   where the oracle's `TL_DEFAULTS` are best-effort (holes and gravity are pinned; speed/cap are
   not; see the README caveat). Pin them against a live-capture sample of the early mid-round
   divergences to turn the disagreement map into a certified drift oracle for that class too.

## 最癲一局 — one round deep-dived, and the gate class it re-exposed (2026-08-15)

**DONE (2026-08-15), `2177531` + merge `177dfa5`.** Every report gains a section on the session's
highest-combined-VS round. The selector is not new — `most_intense_round` has picked that round since
the first session — so `generators._intense_round` was factored out and shared, and the section
cannot describe a different round than the claim announcing it. Seven families per session
(`intense_round_profile` ×2, `_edges`, `_attack_rate`, `_downstack_rate`, `_vs_split` ×2), 42 new
lemmas, 526 generated + 164 hand = 690 claims. `pipeline/intense_round.py`, region `intense-round`,
`SELF_INSERTING` (the selector returns None when no round qualifies).

The finding it exists for: **in three of six sessions the winner of that round trailed on APM, on
attack, or both**, and won on downstack — 07-22 m1r5 (DS/piece ×2.00) and 07-24 m6r8 (×2.20) with the
winner also behind on APP, and 08-14 m11r2 (×1.81). 08-09 m5r7's winner led on everything, which is
why the generator has two shapes; the flat case prints「冇得拗」as the result it is rather than as a
failed reveal.

Two idioms the algebra already supported, both reusable. With no division, a derived rate is **pinned**
rather than merely compared: `v·den <= 1000·num < (v+1)·den`, one `between`, with teeth because the
band is `den` wide while a one-unit change moves the left side by 1000. And `|d| <= ε` is
`between(d, -ε, ε+1)` — `between` is `lo <= x < hi` in all three backends.

The VS split is a **bound, never an equality**: `vs·time == 10^8·(attack + cleared)` is observed in
this data, not a published formula. The residual is median 1.1e-4 for the player who died and at most
**6.3e-4** for a survivor, so the family skips any player whose residual reaches half a unit. (It read
**13.4%** for a survivor until the rates were re-sourced from `aggregatestats` on 2026-08-16; that
figure was a live in-game tick being compared against an end-of-round count, which is why it landed on
survivors. The guard now fires on 0 of 760 player-rounds where it fired on 13 — kept, because the
residual grows with `attack + cleared` and the corpus sits ~18× under the trigger, not because it is
structurally impossible.)

**TODO — seven open items, the first three raised by the user, in priority order:**

1. **DONE (2026-08-15) — see 「Gating equiv.py coverage」 below. Item 2 closed with it.**
   ~~Gate `equiv.py` coverage — and it demonstrated the gap itself.~~ The coverage figure is published
   in a table and nothing re-derives it on push. This session added 7 generated claims per session
   directly under that table and the numbers held **by luck**, not by a check: claim-id stability was
   verified, coverage was not. Sharpest remaining instance of the manual-only-gate class. Same fix
   shape as `tools/triangle-oracle/cross-extract.mjs --check`, path-filtered in CI on
   `pipeline/claims/**` and `sessions/**/claims-generated.json`. While doing it: 07-28's 100% is the
   known single-value-mutation artefact and a new gate must not bless it as measured.

2. **DONE (2026-08-15), with item 1 — measured at `round` for all six sessions, not just 07-22.**
   ~~Run `--two-site` on 07-22.~~ Its 83% is a MATCH UPPER BOUND, labelled as such in three documents.
   One ~8-minute run replaces it with the measured figure; update all three together, since a resolved
   bound still described as a bound is the same staleness class as item 1.

3. **CLOSED (2026-08-16) — it is not a forecast, and the instrument that found it was wrong for
   three of its four candidates.** ~~The 4th `forecast_lineclear` candidate — 08-14 yachi r2
   lock19.~~ The verdict is `reactive`: availability at the true roof is 2 and at the spin 1, so it
   **fell**, and `improved` fails. Clause 2 fails independently — a support of the T is garbage while
   `garbageRows(boards[j]) = 0` — so the event could not have passed even had `improved` held.

   **Three independent confirmations, none of which needs the other two.** (a) The roof cell is drawn
   `S`; `oracle-forecast.mjs` attributed it to lock 12, whose piece is a `T`. (b) A backward trace
   using only `boards[]` and each lock's own `cells` — no provenance at all — follows the cell from
   `boards[18]` row 30 back through the two-row clear at lock 12 and the garbage inserts at 14 and 18
   to lock 10, an `S`; lock 12's only column-3 cells were cleared away at lock 13. (c) Both production
   engines say lock 10, and they share no code: `runCaseOracle` (cell-identity provenance over the
   vendored engine) and the `sim.ts` hand-port (its own bookkeeping). Lock 19 is **inside** the
   hand-port's verified prefix (`verifiedIndex` 21), so its agreement is over a board that provably
   matches the real game.

   **Root cause: a superseded file nobody moved.** `tools/triangle-oracle/oracle-forecast.mjs`
   (2026-08-11) rolled its own provenance by mirroring the engine's shift/splice with a force-align
   fallback. `pipeline/sim/oracle-source.ts` replaced that a day later — 2026-08-12, `a53a952`, whose
   message is "95% -> 100%" — with exact cell identity, a WeakMap tag on the engine's own cells. The
   tool was never moved onto it. Same class as `25878d7` and the `dual-backed.json` staleness: not a
   wrong calculation, a right one living in the wrong copy.

   **The census that settles it needs no second engine and no frames.** A provenance index on a
   non-garbage cell is admissible only if that lock's piece is the letter the board draws. Measured
   over six sessions: the tool names an impossible placer for **544 of 2024 (26.9%)** roof cells and
   **1 191 905 of 3 811 813 (31.3%)** placed cells; `oracle-source.ts` for **0 of 4202**, the hand-port
   for **0 of 1988**. That check is now `pipeline/sim/check_provenance.ts` — seven named rules, one
   planted mutant each, plus a positive control that the clean fixture reports nothing — carried into
   CI by `pipeline/sim/provenance.test.ts` so it cannot become another manual-only gate.

   **Three of the four candidates evaporate under the published board source, and nothing published
   moves.** A's roof goes lock 12 → 8 (its `Z` roof cell blamed on a `T`) and C's 6 → 16 (an `L` cell
   blamed on an `I`); both become `reactive`, as does D. Only B survives, roof lock 19 bit-identical
   under both sources — and B still fails clause 2. None of A/C/D was ever in `forecast-facts.json`,
   which is computed over `runCaseOracle` and the verified prefix, so no session artefact, ledger or
   report changes; the four forecast test files pass unedited.

   **The tool's second defect is larger than the first.** It also relocated garbage holes in the live
   engine board — the move `oracle-source.ts:48-58` records as verified dead — and over the corpus it
   produced **90 078** locks where the replays record **70 493** pieces placed. Its PHASE 2 was not
   "scanning 100% of the material"; it was running 28% past the end of rounds that had finished.
   `runCaseOracle` gives 70 500, seven locks off the game's own count over 760 rounds. So the fix was
   a deletion: `oracleSim` is gone, the three probes that imported it read `oracle-source.ts` now, and
   PHASE 1 went **204/205 rounds and 549-vs-548 to 205/205 and 549 = 549**. That "99%" had been read
   as reconstruction noise for four days.

   `ForecastCandidate.dfy`'s `ExactlyOnePreExistedAmongABC` is now `NonePreExistedAmongABCD`: its one
   `PreExisted` disjunct rested on A. The A and C lemmas are kept and marked UNINSTANTIATED — the
   arithmetic is sound, the constants name the wrong lock — and a `AdmissiblePlacer` layer proves the
   letter test that withdrew them. `dafny verify`: 10 verified, 0 errors, and both mutants (declaring
   D admissible; collapsing the predicate to `false`) are killed.

4. **DONE (2026-08-16), `0cc719c` — and the section's stated lede was not what the corpus supports.**
   ~~Measure the new section's metric set.~~ The 13 printed columns are reasoned, not measured — the
   research that was to settle it died on a usage limit. Three angles: paired AUC per candidate;
   a sourced external glossary for what TETR.IO and the community mean by VS/DS/APP, so the Cantonese
   labels are defensible; and an overlap map against all 10 existing generators. If 逐局全數據 already
   prints the whole row, this section's value is the ANALYSIS and the printed set should shrink.

5. **DONE (2026-08-16), `0cc719c` — `pipeline/check_loo.py`, and M11 R2 is rank 3 of the corpus.**
   ~~A leave-one-out gate for published pooled figures.~~ M11 R2 moves 08-14's published lost-regime
   APP gap by 2.874 pp — rank 1 of 84 and 1.72× the next. "The floors have met" is substantially a
   statement about one round and the narrative does not say so. A check that fails when one round
   moves a pooled figure past some fraction of its own value generalises well past this case. Likely
   falls out of item 1's harness rather than needing its own.

6. **CLOSED (2026-08-16) — both counter anomalies. Neither was about the players.**

   **(a) The VS-identity residual is a two-object artefact, not a measurement.** A round carries
   three stat objects and `extract.py:160-162` reads across two of them: `apm_x1000` / `pps_x1000` /
   `vs_x1000` come from `player.stats`, a **live in-game tick**, while `garbage_attack` /
   `garbage_cleared` / `finaltime_ms` come from `player.replay.results.stats`, the **final
   snapshot**. Two objects, two frames — so the identity is being asked of a rate and counters that
   are one tick apart. The third object, `player.replay.results.aggregatestats` = `{apm, pps,
   vsscore}`, is the final rate triple and nothing in the repo reads it.

   The clean instrument is the **time-free** form, which removes the clock entirely:
   `vs·60·attack == apm·100·(attack+cleared)`. Over all 760 player-rounds — **6 above 1% residual
   using `player.stats`, 0 using `aggregatestats`.** (Under the original 2%-of-`10⁸(attack+cleared)`
   screen the count is the roadmap's 8; against `max(|lhs|,|rhs|)` it is 7. All yachi, all
   `alive=True`, under every denominator.)

   The player skew follows mechanically and is not a fact about how anyone plays. The live snapshot
   is stale in **183 of 760** player-rounds, and **181 of those 183 are the round's SURVIVOR** —
   because the survivor keeps playing frames after the opponent tops out, and `player.stats` freezes
   before those frames fold in. The dead player has nothing left to accumulate, so their live tick
   and their final snapshot are the same object's worth of data: 2 of 380. Sharpened, staleness needs
   a conjunction — **179 of the 181** rounds that are both `alive` and have that player's `finaltime`
   running past the opponent's are stale, against **6 of the other 579**. yachi's recording runs later
   in **374 of 380** rounds, so he is stale in 174 of his 177 survivals (98.3%) against pinglamb's 7
   of 203 (3.4%). "8 of 8, same player" was whose client recorded the longer round, not a fact about
   a person.

   `aggregatestats` also settles the formula, and the honest statement is **exact up to `finaltime`'s
   own millisecond rounding, not exact simpliciter**: `100·(attack+cleared)/T`, `60·attack/T`,
   `pieces/T` reproduce all three fields to ≤4.2e-16 when T is read at the clock's true resolution,
   **T = ⌊finaltime_ms·60/1000⌋/60** — the integer FRAME count, floored. Take `finaltime_ms/1000`
   instead and the same identity leaves up to **1.2e-3** relative error on 247 of 760 rounds, all of
   it traceable to the clock and none to the counters. That is large enough to look like a finding;
   a probe using the millisecond value will report a discrepancy the data does not have.

   **DONE (2026-08-16) — the rates are re-sourced.** The sizing below is kept because it is what the
   decision was made on, and every number in it held.

   `intense_round_vs_split` skips any player whose residual reaches half a unit, and on the six
   selected rounds it *was* one stale tick from firing: five of six sat at **0.16–0.49** of the
   0.50 threshold, and all five were the round's **surviving** player (07-22 0.449, 07-24 0.426,
   07-28 0.393, 08-01 0.489, 08-09 0.164; 08-14's survivor is pinglamb at 0.024, which is why it was
   five and not six). The fix was re-sourcing the three rate fields from `aggregatestats` — it
   changed **183 player-rounds** of published APM/PPS/VS (45/22/30/28/20/38, exactly as sized) and
   forced a full re-extraction of all six sessions, both extractors, every ledger and every proof map.

   Those five residuals are now 0.028, 0.0002, 0.0005, 0.0009, 0.0003; 08-14's 0.024 is unchanged
   because pinglamb's rates in that round were already final. The guard is **kept** — see the note
   above — but it no longer fires anywhere in the corpus.

   **That collapse is measured from the committed artefacts, not from a probe**, which is what makes
   it the strongest single number here: the `intense_round_vs_split` claims themselves re-emit with
   `residual under 0.66` becoming `residual under 0.01` (08-01; 07-22 0.61→0.04, 07-24 0.57→0.01,
   07-28 0.55→0.01, 08-09 0.13→0.01). A probe can be written to agree with whoever wrote it; a
   published bound that moves two orders of magnitude when the source is corrected was describing
   the reader, not the data. The guard's old docstring said it existed because the residual "reaches
   13% on some surviving players' records" — that 13% was a mid-round VS being checked against an
   end-of-round attack count, which is why it fell on survivors and only on survivors.

   Seven things the sizing did not predict, all recorded because they are the reusable part:

   - **A published lemma was proving a spurious tie.** 07-22 m1r5 had both players at PPS 1465 under
     the live tick, and `intense_round_edges` rendered `==`. They threw the same 108 pieces but yachi
     survived 250 ms longer, so his true PPS is strictly lower. The claim goes from "trailed on 2 of
     4 attacking axes" to "3 of 4". An equality that holds only because two stale samples coincided
     is the worst case for this repo, and nothing but re-sourcing would have found it.
   - **The correction is not directional in the way the sizing said.** APM falls in 172 of the 183,
     which made "winners' rates are overstated" the natural summary — but 11 rise, and three of them
     cross a threshold: the `rounds with APM >= 65` counts go 15/15 → 16/16 (07-22), 6/6 → 7/7
     (08-09) and 7/10 → 8/11 (08-14). Two published 約-figures also move *up*.
   - **The session-local emitters are a SECOND SOURCE OF TRUTH for every bound, and that is a
     standing hazard, not an incident.** 07-22's `codegen_dafny.py` writes each claim's constant as a
     literal (`/ 1000 == 74`, `/ 79 == 1433`, `== 1630`, `== 74105`, and the C008/C024 bands) with no
     reference to the ledger's `python_check`. Only the *comment* above each lemma is derived from the
     ledger, so editing the claim JSON produced five lemmas proving the OLD bound underneath a comment
     quoting the NEW value — the two disagreeing in the same file, three lines apart. `dafny verify`
     caught it only because all five stale bounds happened to be falsified by the corrected data. **A
     stale bound that still held would have verified clean, kept its status in the proof map, and
     shipped a badge whose lemma proves something other than what the ledger says it proves** — with
     no gate anywhere that compares the two. R021's value turned out to live in *three* places: the
     ledger, this emitter, and `mutation_test.sh` (below).
     **07-28 onward are immune** — their bounds are rendered from the spec by `pipeline.codegen`, so
     the ledger is the only source and `gen_consistency.sh` byte-compares the result. The exposure is
     exactly the two sessions whose hand claims predate the spec algebra, 07-22 and 07-24.
     ~~**CLOSED (2026-08-16)** — both sessions ported to the spec algebra and both emitters deleted;
     see 「106 條手寫 claim 入返 spec 代數」 below. The exposure is now zero sessions.~~
   - **A third copy again, and the mutation test found it.** `sessions/2026-07-22/report/
     mutation_test.sh:58` hardcoded `"m9_r8_yachi_apm: int := 74105"` as mutant [8]. After the
     re-source it reported `NOT-APPLIED ... pattern not found — TEST BROKEN` and the suite came out
     11/12, which `bin/verify-session` fails on. Credit where due: it announces a broken mutant rather
     than scoring it, which is the only reason a *weakened* mutation suite could not pass silently.
   - **A claim can re-emit with identical rendered text and a changed underlying record.** 07-28's
     G039 and 08-14's G043 both print the same gloss before and after while their claim objects
     differ. Diffing glosses — the obvious thing to do, and what a person reviewing a ledger does by
     eye — would report those as unchanged. Compare claim objects field by field. Same lesson as the
     equiv coverage figures: the rendered surface is not the artefact.
   - **A hand list of affected prose runs about 30% short, and some corrections go UP.** The figures
     to fix were enumerated by one method and came to 15; resolving every 約/~/≈ literal in every
     `prose/*.json` against a datum pool built from the old and new facts, then disambiguating each
     candidate by the sentence's own badge, found **22 across 13 sentences** — and ruled out 5
     apparent hits that matched an unrelated datum by coincidence. Two of the seven missed go the
     wrong way for any heuristic: 08-09's 約1.461 → **約1.462** and 08-14's 約50.2 → **約50.3**. The
     method for this class is a datum pool plus badge resolution; `check_prose_figures` is not (it
     passes on all six both before and after), and neither is a list.
   - **`equiv.py` coverage did not move at all — including 07-22, which was expected to.** A full
     `--write` re-measure of all three modes over all six sessions came back **byte-identical**:
     corpus counts, and every mode's `covered` / `identical` set. The reason is worth keeping, because
     it says what the artefact actually measures: coverage is a statement about *logical structure* —
     which generated claim's truth vector implies which hand claim's under the same mutation sites —
     and the hand constants were moved to track the data, so no claim's truth flips. A value change
     that keeps every predicate true and every site in place is invisible to it **by design**. The
     corollary is the warning: coverage being unchanged is not evidence the data is unchanged, and it
     must never be read as one.

   **(b) The finesse counters are on two different units.** `perfectpieces` counts **pieces**;
   `faults` counts **fault events**, and one piece can register several. Pooled over six sessions,
   11 865 faults over 7 510 non-perfect pieces = **1.580 fault events per faulty piece**, which is
   the whole of the excess.

   **The control this item stated was itself wrong.** It is **650/760**, not 168/168 — with **110
   exact equalities and 0 below**; 168 was simply 2026-08-14's player-round count quoted as if it
   were the corpus. The invariant is `perfect + faults >= pieces`, strict in 85.5%.

   The decisive round admits no per-piece reading: **2026-07-24 `replay-2026-07-24-2.ttrm` r0
   pinglamb — `pieces=30, perfect=29, combo=29, faults=7`.** A finesse combo of 29 leaves exactly
   ONE non-perfect piece and it carries all 7 faults. Supporting, all 760/760: `perfect <= pieces`,
   `faults >= pieces - perfect`, `combo <= perfect`; and `combo == perfect` in all 10 zero-fault
   rounds. Each of the three is tight somewhere (10, 110 and 12 rounds respectively), so none is a
   decorative guard. Excess rises monotonically across KPP quartiles (1.41 → 1.54 → 1.60 → 1.75
   pooled, 1.42 → 1.50 → 1.59 → 1.81 as a mean of round ratios), which is why hold-swap was
   refuted — holds are not what varies.

   **No published spec exists**: `finesse`, `perfectpieces` and `faults` appear nowhere on
   <https://tetr.io/about/api/>. The mechanism is inferred from the data plus the official wiki's
   PRO MODE wording ("a percentage of perfect pieces placed, and total faults" — two counters, two
   units) and TetraStats' `finessePercentage => perfectPieces / piecesPlaced`. The
   per-excess-input granularity is **inferred, not specified**, and this repo should say so wherever
   it says anything.

   `pipeline/finesse-counters.test.ts` pins all of it — the three invariants at 760/760, the
   650/110/0 split per session, session totals as literals rather than re-derived, the decisive
   round, and the four rates as four different numbers. The units rule is in CLAUDE.md: **any
   finesse rate must name its denominator.**

7. **Decide the 07-22/07-24 island question.** ~~The section prints claim ids that are not in those two
   reports' claims islands (their generated ledgers sit behind a separate proof map; the island is
   deliberately capped at 54/52 rows). `pc_section` already does this, so the new section matched the
   pattern rather than diverging — but an unresolvable id is close to the failure `check_badge_links`
   exists to prevent.~~ **MEASURED and GATED 2026-08-17; the decision itself is still open, but it is
   no longer unquantified and no longer able to grow in silence.** Three corrections to the above:

   - **It is not close to the badge failure, and saying so was wrong in a useful way.** These ids
     carry no `data-claim` and no `<b>` wrapper — `intense_round` prints
     `<p class="ir-note">Claim：G084 · …` and `pc_section` prints `<td class="pc-cid">G080 · G081 ✓`
     — so `expandShorthandBadges` never builds a badge and **nothing renders ⏳**. What is real is
     narrower: a reader of those two reports is pointed at a claim the report does not carry.
   - **It is not this section's issue, and it is 33 per session, not 7.** Measured over every
     generated region: **33 dead citations in 2026-07-22 and 33 in 2026-07-24, 0 in the other four.**
     They span several generated regions, so filing this under 最癲一局 understated it by a factor of
     five and attributed a systemic property of two capped islands to one new section.
   - **`check_badge_links` could not see any of it**, because it scanned `data-claim` attributes and
     `<b>` shorthand only. It now has a third check, scanned over every generated REGION rather than
     by label — `pc_section`'s citations carry no label at all, so a `Claim：` pattern would have
     caught one section and silently missed the other, which is the enumerate-the-containers trap
     `check_prose_figures` already paid for. The 66 ids are a named exception list, exact in both
     directions: dropping one fails, and an entry that starts resolving fails too, so extending the
     islands later cannot leave a stale exemption behind. Both mutants verified.

   **Correction, same day, to the sentence that stood here for one commit.** I wrote that "extending
   the islands remains the only option that makes the citations true". That is wrong, and the reason
   is the whole point of the item. The island is capped at claims **whose lemma is committed in this
   session's `dafny/`** — measured: 2026-07-28's `Claims.dfy` carries 84 `lemma G0…`, while 07-22's
   and 07-24's carry **0** (54 and 52 hand lemmas only). Their generated lemmas are generated and
   verified **in CI and never committed**, which `check_proof_links.py`'s own header states as a
   deliberate exclusion. So extending those two islands without committing the Dafny would point
   badges at lemmas that are not in the tree — exactly the dangling-lemma condition
   `check_proof_links` exists to gate. It would convert a dead reference into a worse one.

   The options, restated with that measured:

   - **(a) accept** — now bounded rather than open-ended: the 66 ids are named, and a 67th fails.
   - **(b) migrate those two sessions to the 07-28+ model** — VERIFIED VIABLE 2026-08-17, and it is a
     migration rather than an addition. Running codegen over all three of 07-22's ledgers emits
     **144 lemmas** (54 hand + 90 generated, 1016 lines) and `dafny verify` returns **144 verified, 0
     errors in ~22s** locally on the CI-pinned 4.11.0, so the proof side is not the obstacle.

     What makes it a migration is a constraint neither this item nor the option list had recorded:
     `gen_consistency.sh` emits **only the hand ledgers, deliberately** — "the generated ledger's
     lemmas are not committed — CI renders them into a temp dir and checks
     `claims-generated-proof-map.json` against that — so committing them here would put the same
     lemma in two places." So (b) is not "also commit the .dfy"; it is switching these two sessions
     off the temp-dir path entirely: regenerate `dafny/{Facts,Claims}.dfy` (Facts goes 4400 → 6525
     lines, Claims 386 → 1016), widen `gen_consistency.sh` to all ledgers, fold
     `claims-generated-proof-map.json` into `claims-proof-map.json` and delete it, drop the two
     conditional steps in `verify.yml` that exist for the split, re-render both reports (the island
     and appendix go 54 → 144 and 52 → 141), drop `PLAIN_CITE_ISLAND_GAP`, and re-verify every pinned
     count that names 54/52 or 110 badges.

     That is a change to two PUBLISHED sessions' proof artefacts, which is why it is still filed as a
     decision and not done here: the repo's own rule is that this kind of thing is taken on its own
     terms rather than as a side effect of an unrelated fix.
   - **(c) stop printing the ids** in those two sessions — cheapest, and it removes provenance a
     reader of the other four sessions gets.

   (b) is the recommendation. Whichever is chosen still has to apply to `pc_section` as well as
   `intense_round`, since the measurement shows both are affected and across several regions.

## Gating equiv.py coverage — and the sampled figure underneath it (2026-08-15)

**DONE.** `pipeline/claims/check_equiv_coverage.py` re-derives the hand-claim coverage figures on
push and fails when they drift. `.github/workflows/equiv-coverage.yml` runs it, path-filtered *and*
weekly, per `dual-backed.yml`'s rule that neither alone is sufficient. Items 1 and 2 of 最癲一局's
list both close here.

**The item said the numbers "held by luck". They held by construction, which is worse.** The
numerator is monotone non-decreasing in the generated ledger — adding a family can only ever cover
more hand claims — so the seven `intense_round` families of 最癲一局 could not have moved the
percentage whatever they did. Ablating them confirms it: 07-22 stays 45/53, 08-14 stays 16/19, the
whole attribution block diffs clean. **A scalar gate of any shape — a floor, a byte-compared
percentage, a delta bound — is structurally blind to the edit that motivated the item.** So the
artefact stores verdict SETS and the percentages are derived at read time: a family that newly
covers C007 moves it from `uncovered` to `covered` even when the count stands still, and that is a
line in a diff.

**The figure being gated turned out to be a seeded sample.** `equiv.py` was exhaustive over mutation
*sites* but drew ONE of five perturbation kinds at each, so 07-22 read 85% at the committed seed,
87% at seed 3, 83% at seed 42 — 82.7-86.8% across twelve seeds, with the *denominator* moving
(51-53) because which claims are falsifiable at all depends on which mutants were drawn. The module
docstring said the opposite in so many words: "the whole space of one-value changes — not a random
sample of it." Pinning the seed would have gated a sample and inherited the false claim, so the draw
is gone: every kind at every site, de-duped. ~5× the mutants, deterministic across `--seed` and
`PYTHONHASHSEED`, and `--seed` survives only because `--samples` still draws.

Three consequences, none of them cosmetic:

- **Two published figures fall.** 07-22 85% → **81%**, 07-24 98% → **96%**. The mechanism is exact:
  more samples can only BREAK implications, and 07-22's two losses (C007, C024) were pair-covered
  conjunctions. 07-24 is the instructive one — C024 leaves the numerator while R006 is rescued from
  `untested` into both sides, so the percentage falls with a flat numerator.
- **The ≥85% acceptance gate P4 declared is not met by three of six sessions**, including 07-22, the
  session it was declared on. Restated as a measurement rather than enforced: one hand claim is worth
  10.0 points on 07-28, so no honest floor exists, and one all six pass would sit at 60% and bless
  that session's artefact by definition.
- **Three sessions had never been measured in public at all** (08-01, 08-09, 08-14), and every
  `--two-site` figure ever published was a `match` upper bound. All six are now measured at all three
  granularities, so the table carries no bounds.

**07-28 was never the exception.** Five of six sessions lose coverage to the second family, and every
claim that drops is windowed or per-match — 08-01 C002, 08-09 C005, 08-14 C007/C019/C020, the last of
which are 08-14's own headline claims. `sum_round_range` arrived at 07-28 and every session since uses
it. The gate therefore fails a single-value figure published without its two-site companion for any
session holding windowed claims — a property, not a threshold, so session seven needs no edit.

Four things worth keeping, each a bug that was live:

- **The old match-vs-round gap was an artefact of the draw.** The docstring read "`round` finds two
  implications `match` does not (44/53 vs 42/53)" — backwards, since `match`'s moves are a strict
  subset of `round`'s and extra mutants only break implications. Under the exhaustive family both
  granularities read 42/53 on 07-22, and the two claims that used to separate them are exactly the two
  the single-value family now falsifies by itself. A gap that closes when the cheap family stops
  sampling was never a fact about granularity.
- **The equivalence proof for sharing one sweep across granularities did not gate what it claimed.**
  Mutating the per-mode vector copy to an alias left all three modes returning unchanged results — the
  leaked corpus is a superset and no implication happened to break on the extra moves. A length assert
  in `_search` kills the mutant now. The check that was supposed to prove the refactor safe would have
  passed over a real leak.
- **The path filter `pipeline/claims/**` that this item proposed is too narrow.** The measured import
  closure includes `pipeline/perturb.py` — the make/unmake module the sweep's correctness rests on,
  whose failure mode is a silently *raised* baseline, i.e. a gate that passes when it should not.
- **`PERF-PLAN.md`'s two `claims.equiv` rows stopped being that command's runtime** the moment the
  corpus grew 5×. Annotated rather than rewritten: a speedup table that silently absorbs a scope change
  stops being a measurement.

Cost, measured: push tier (`--modes single_value,two_site_match`) **4m13s** for the whole corpus;
weekly tier (all three granularities) **25m49s**. Neither is a matrix — the gate globs sessions off
disk and takes no session argument, so adding a session cannot leave a list behind. Two such lists were
found stale on the way, and all three are now fixed: `verify.yml`'s cross-tslot loop stopped at 08-01,
leaving 134 rounds outside it, and `pipeline/sim/cross-tslot-multi.ts` and `cross-tslot.test.ts` each
carried their own copy of the same four-session list — so that CI step covered four sessions whatever
the workflow said. Extending the test's list failed it immediately, **39033 → 61656 boards**, which is
a pinned table doing its job. The result worth keeping is not the larger denominator but that
`unexplained` stayed EMPTY over the extra 22 623 boards: the two implementations sharing no code still
disagree on nothing, now over six sessions. ~~A repo-wide sweep found every other session list
(`bin/build-docs`, `analysis/rate_records.R`, `cross-movegen`, `cross-tspin`, `openers.test.ts`)
already at six.~~

**That last sentence measured the wrong property, and it is struck 2026-08-17 (`722ef5c`).** "Already
at six" is a statement about COVERAGE; the defect is about MEMBERSHIP, and the two are not the same
check. Every list named there was indeed at six — and every one of them would still have admitted a
seventh session in silence, because being complete today says nothing about failing tomorrow. The
sweep also missed the two loops that matter most: `verify.yml:435,460`, which gate this repo's ONE
invariant (that two independently written extractors agree byte-for-byte), and which
`equiv-coverage.yml`'s own header had already named "the two stale loops in verify.yml" without
anyone acting on it.

Closed in `722ef5c` — the loops now discover artefact directories from disk (predicate: carries
`extract2*.ts`; measured, exactly today's 7, same 7 verdicts as the hardcoded list, and a planted
7th session whose two extractors disagree passes the old loop at exit 0 and fails the new one),
`bin/build-docs` calls `docs_gate.row_membership`, and `openers.test.ts` / `finesse-counters.test.ts`
assert their lists against disk in BOTH directions via `pipeline/corpus-membership.ts`.
`cross-movegen.test.ts`'s absolute path into a second checkout was resolved to `import.meta.dir` in
the same commit. **Finding nothing is now a failure in both loops** — a sweep over nothing prints
exactly like a clean one, which is the shape this whole entry is about.

**Still open, deliberately: the two matrices** (`verify.yml:44-51,179-180`). They cannot glob —
`strategy.matrix` is evaluated before any step of the job runs, so the only route is a discovery job
plus `fromJSON`. Held because the conversion can make CI *weaker*: an empty matrix SKIPS the job, and
a skipped required job reads green in branch protection, which is worse than a stale list. Needs its
own review, with an emptiness guard as a precondition rather than an afterthought.

## 最癲一局 items 4 and 5, written up (2026-08-16)

Both landed in `0cc719c`. They were left reading as OPEN in the list above for a day, and neither
`pipeline/check_loo.py` nor `pipeline/docs_gate.py` was named anywhere in this file or CLAUDE.md —
found by an adversarial audit, not by a gate. **That is this session's own failure mode occurring
inside the session that was about it**: the commit message described the work, the ROADMAP did not,
and a reader of the ROADMAP would have concluded two shipped gates were future work. A commit message
is not documentation; nothing re-derives it.

### 4 — the metric set, measured. The section's own lede was not supported.

380 decided rounds over six sessions, reusing `pipeline/sim/pairs.ts`'s tie handling and reproducing
CLAUDE.md's published 129-round AUC block exactly as a control first.

- **入力 dropped** — AUC 61.6 overall but **89.8 / 16.1** split by whether the winner also placed more
  pieces, and 44.7 once normalised as KPP. It is exposure wearing a hat, and it was the only one of
  the 13 rows 逐局全數據 does not already print.
- **手順失誤 dropped with it** — 62.5 inverted overall but 30.5 / 50.0 across the same strata. Cutting
  both is what retired the disclaimer paragraph whose only job was to tell the reader to ignore them;
  keeping one would have left that paragraph paying rent for a single row.
- **最高 B2B demoted out of the edges, row kept** — it loses signal exactly where this section looks:
  terciles 71.0 → 67.7 → **53.1**, rho −0.183, Holm p 0.0068.
- **Edges count AXES, not columns** — APM↔攻擊量 agree directionally 98.2%, PPS↔粒數 97.1%, while no
  other pair among the seven exceeds 73.4%. The old sentence inflated its own finding; this is a
  correctness fix, not taste.
- **The lede moved onto downstacking.** "The winner trailed on attack" is not an intensity effect —
  APM/攻擊 rho ≈ −0.07, ns, and their apparent decay is a round-LENGTH effect (−0.187 / −0.184, Holm
  0.0040 / 0.0098). What survives is 清走/DS rho **+0.200 / +0.210**, Holm **0.0020 / 0.0028**, against
  a length control at +0.054 / +0.058 (Holm 1.000) and a death-bias control that *strengthens* it
  (normalising by garbage received → +0.236, while 食 — same bias, no skill — does not trend).

**The set did not shrink to nothing, and the reason is proof, not ink**: 逐局全數據 prints 12 of the
13 rows already, but as *unproved* table cells — 10 of the 13 fields acquire a Dafny lemma only here.

Two defects found by reading the rendered page rather than by any gate: the flat branch said "led on
every axis" while listing only the *ahead* ones, so a level axis would be proved equal and then
described as a lead; and "more cells than axes" is false when the only trailing axis is a singleton.

### 5 — the leave-one-out gate. The motivating case is rank 3.

`pipeline/check_loo.py` + `pipeline/docs_gate.py`, in `verify.yml` on **every push at 0.062 s**.

The control reproduces (2.8742 pp, rank 1 of 84, 1.7233×), but over the 17 published round-pooled
figures m11r2 is **third**. Worse are 08-01's in-game score gap (`rel` **20.93** — one round moves it
20.9× its own value, while the two players differ by a **median 3 038 points per round**, so "0.05%
apart" is cancellation across 53 rounds, not convergence) and 07-28's attack gap (2.27, sign flips).

**`rel` = largest single-round shift / |value|, and the threshold 0.5 is derived, not picked**: among
cuts that still catch the motivating case, 0.969 → 0.406 is the widest gap at 2.386×. 5 of 17 fire,
0 false positives. Absolute shift does **not** distinguish these — m11r2's 2.87 pp is only 1.17× the
largest absolute shift anywhere.

**The remedy is the caveat, not silence**: a crossing figure is satisfied by its sentence carrying its
own leave-one-out annotation, and the four affected CLAUDE.md sentences now do. `ANNOTATED` is a named
exception list (`DT_ORDER_IN_OPENER` pattern) so a sixth crossing must be investigated rather than
absorbed — and a *named* figure that stops crossing also fails, because an unearned caveat is as stale
as a missing one. The gate prints the sorted `rel` distribution every run, so a seventh session filling
the gap in is visible.

Three limits stated in the artefact rather than in prose: the AUC block is **structurally immune**
(one round moves a mean of {0, 0.5, 1} scores by at most 1/(n−1); measured `rel` ≈ 0.012); the claim
layer is a **dead end** (260 of 463 claims break under some single-round drop, because any `sum == N`
claim does); and **match granularity is not a bound on round granularity** in either direction.

Lifting the doc parser into `docs_gate.py` — so CLAUDE.md is parsed in exactly one place — exposed a
latent off-by-one in `paragraph()`: `rfind(...) + 2` returns index 1 for a paragraph at byte 0,
silently dropping its first character. Harmless for equiv's anchors, not harmless for a substring gate.

## `localiseMechanism` has no bucket for "the clear opened the PATH" (2026-08-16) — DONE

**DONE (2026-08-16).** `access` is the fifth `Mechanism` and `path_opened` the fifth `ForecastKind`,
inserted after the clear's own geometry and before the piece's, exactly as Design A below specifies.
Both corpus events are reclassified, `unattributed` is 0 in every session and player,
`step-model-gap.ts` is deleted, and **no published rate, CI or statistic moved** — the six artefacts
differ only by the schema string, the new key, and `self_built` falling by 1 in two sessions.
`sessions/2026-08-09/report/report.html` no longer says 「玩家自己落嗰隻棋整出嚟」 of the slot that
Z did not make, which was the concrete cost this item was filed for.

Four things came out of the implementation that the design below did not anticipate, and all four
are worth more than the item itself:

1. **The rejected row's own number was wrong here: it is 9, not 7.** Measured twice, independently —
   a fresh probe that first reproduces all 1789 shipped verdicts, and `forecast-access-class.test.ts`'s
   pre-existing sweep, whose `clearAlone` is 9 = 5 `formed` + 2 overdetermined + 2 `access`. The "7"
   counted the 5 `formed` and the 2 `access` and silently dropped the 2 overdetermined. The chosen row
   (2, in-prefix, 0 beyond) is confirmed by both.
2. **The `touches` exit is now UNREACHED on this corpus, and that is the shape of the repair.** 11
   records reach that block across six sessions: 9 `formed`, 2 `access`, **0** either way below.
   Before the branch, `touches` fired exactly once — 08-09 r7 pinglamb lock 24, i.e. the entire
   confidently-wrong half. It is kept as live code (a clear displacing a slot the piece *did* build is
   an ordinary board), but the only thing exercising it is `forecast.test.ts`'s `DISP_*` fixture — and
   that fixture is the **sole** killer of the mutant that asks the counterfactual of `Bpre` instead of
   `A`. That mutant makes the branch fire unconditionally and **no corpus test notices**, because
   everything reaching there takes the `access` exit anyway. A corpus-only mutation suite would have
   scored it a survivor.
3. **`run-forecast.ts` reproduced its own documented bug, one line under the comment describing it.**
   Its hand-written zeroed tally had omitted `self_built` in 2026-08-08, printing `NaN` for 388 of 654
   records; `path_opened` was about to do it again verbatim. The literal is gone rather than extended —
   `FORECAST_KINDS` + `zeroKindTotals()` derive it, and the runner throws if its printed breakdown does
   not sum to its own header. `satisfies Record<ForecastKind, number>` was written first and rejected:
   **there is no `tsc` step in this repo**, so a type-level guard there fires on nothing. The same
   `else`-swallows-a-bucket hazard existed in `emit-forecast-facts.ts`, where the fifth kind would have
   been published as `reactive` — i.e. as "the available spin did not improve", the opposite of what it
   means.
4. **The first draft of the rendered sentence claimed more than the predicate proves.** It said
   「個窿位一格都冇變過，一早就已經喺度」. Cell-identity is measured and true of both events (recorded
   per entry in `ACCESS_CLASS`) but is **not** what puts an event in the bucket — the branch tests only
   that the cleared rows alone already reach the target. The section renders off the artefact's *count*
   and never sees that list, so the sentence would have rested on a property no gate in the render path
   can check. It now states the counterfactual. Same family as the 4d0f2f5 trap: the gate re-renders
   from the artefact, so it compares the sentence against itself and never against the truth.

`check_forecast_section.py` gains two anchors — one for the CLAIM, one for the clause-3 REASON — for
the reason `check_opener_section`'s `ANCHOR_MARKERS` exist: checks 1-2 are render-vs-renderer and are
blind to a sentence the renderer stops producing. Its `path_opened` mutant is MANUFACTURED, since four
of six sessions hold none and a perturbation mutant is vacuous there; the partition-assert case expects
a **raise**, not a rejection, because with the assert deleted the input still renders. 17 corruptions,
all caught, on every session.

`forecast-access-class.test.ts`'s mutation header was re-measured rather than carried forward (the old
13/10 described a file whose `ACCESS_CLASS` held different verdicts): **20 planted, 16 killed, 4
survive**, nothing regressed. The fourth survivor is new and is an honest correction — widening the
cross-check back to `access || placement || unattributed` survives, so tightening it to the exact
`access` is *correctness, not coverage*, and must not be described as what catches a deleted branch.

The original entry, unedited, follows.

Found by looping `forecast-facts.test.ts` over every session instead of the one it defaulted to. The
test read `DISCOVERED[0]`, which is the *oldest* session, so a default run checked 2026-07-22 six
times and reported as though it covered the corpus. Rescoped (236 → 312 tests, and a session
directory with no artefact now fails); 2026-08-14 immediately went red on an invariant the file
itself asserts.

**`bestTspin` is a BFS from spawn, so its availability is REACHABILITY, not shape** — and the step
model only reasons about *formation*. `forecast.ts:494` says a cleared row outside the slot
"displaces the slot rigidly and cannot have formed it", which is true, and leaves **a clear that
removes the lid over a pre-existing but unreachable slot** with nowhere to go.

Demonstrated by deleting the cleared row from the pre-board **alone** — no piece cells, nothing else —
with three controls, on 2026-08-14 `-0.ttrm` r4 yachi lock 74 (step 70):

```
A                        best= 1 rows [32,32,32,33,31]
A minus row 33 (no T)    best= 2 rows [36,36,36,37,35]     <- the slot, already there
A minus row 31 (control) best= 0 null
A minus row 32 (control) best= 0 null
A minus row 34 (control) best= 1 rows [33,33,33,34,32]
rows 34..39 identical A vs A-minus-33: true
```

**The counter detects only half of its own class, and the undetected half is the dangerous one.**
Sweeping all six sessions for the property rather than the bucket — cleared rows alone reach the
target, no cleared row strictly inside the slot — gives **2 events in 1789 localised records**, 0
beyond the verified prefixes, so neither is a coverage artefact waiting to grow. (1789 is the
localised count; 3926 is every record in the verified prefixes, most of which are `reactive` or
not-determinable and never reach `localiseMechanism` at all.)

| session | event | filed as | why |
|---|---|---|---|
| 2026-08-14 | `-0.ttrm` r4 yachi lock 74 | `unattributed` | the piece does not touch the slot, so nothing claims it |
| 2026-08-09 | `-6.ttrm` r7 pinglamb lock 24 | **`placement`** | a Z whose cells are provably outside the slot; `touches` fires on adjacency alone |

So the same defect gives an honest "don't know" when the piece sits away from the slot and a
**confident wrong verdict** when it happens to sit beside it. **2026-08-09's published report
therefore says 「玩家自己落嗰隻棋整出嚟」 of a slot that piece did not make.** That sentence is the
concrete cost, and it is the reason this is filed as a defect rather than a curiosity.

**The repair is a fifth `Mechanism`, not a widened line-clear branch.** The report's line-clear gloss
「消嗰行啱啱夾喺天花板同窿位中間」 *is* the strictly-inside test, so widening the branch would falsify
a printed sentence to fix a miscount. Access needs its own value so both glosses stay true.

**設計已經定咗:出 `access` 呢個 Mechanism,同時出一個新 kind,但個新 kind 唔入
`isVerifiedForecast`(Design A)。** 三樣量過嘅嘢定咗佢:

1. **淨係加一個 Mechanism 乜都唔會變。** `forecast.ts:717-726` 個 kind ladder 收尾係
   `: 'self_built'`,所以一個新 mechanism 會靜靜雞跌落 self_built,上面講嗰個
   404 → 403 根本唔會發生。要一齊加 kind。
2. **插邊度係量出嚟嘅,唔係揀嘅。** 新 branch 放喺 strictly-inside 測試之後、`touches` 之前:

   | 位置 | 全 corpus 重新分類幾多條 |
   |---|---|
   | strictly-inside 之前 | ~~**7**~~ **9** —— 兩條 access 加**全部 5 條 `formed`**(即係成個 corpus 出街嗰批 forecast_lineclear)**再加兩條 overdetermined**,原文漏咗最後嗰兩條。唔收得。 |
   | line-clear 之後、touches 之前 | **2** —— in-prefix,prefix 以外 0 |
   | touches/placement 之後 | **1** —— `touches` 會 short-circuit 咗 08-09 嗰條做 placement,即係confidently-wrong 嗰半原封不動 |

3. **新 kind 唔可以入 `isVerifiedForecast`,因為 `spec/Forecast.dfy:506-530` 唔准。** Clause 3
   `GapClosed` 講嘅係「天花板同個底之間嗰啲行縮咗」——就係 strictly-inside 嗰條規則,寫喺手寫嘅概念
   spec 入面。一條 access event 消嘅行喺 `[roofAt, floorAt]` 之外,所以 `IsForecast` 係 false。畀佢
   入 numerator 就係 TS 同 Dafny spec 對唔上,而喺呢個 repo 入面 spec 先係定義。個 spec 亦都完全冇
   reachability 呢個詞彙(`availAtJ`/`availAtK` 係 opaque int)。個 kind 亦都**唔好**用 `forecast_`
   做前綴:今日 `forecast_*` 剛剛好標住可以入 numerator 嗰兩個 kind。

**上面「加一個 clause2_undecided」嗰句要更正。** 喺 Design A 之下 `clause2_undecided` 維持 0。佢只
會喺 Design B(新 kind 入 numerator)之下先至出現,因為 08-14 嗰條 event 個 floorOrigin 量出嚟係
`undetermined`——即係 clause 2 對佢係*查唔到答案*,唔係「通過」。原文寫「rejected by clause 4」讀落
好似 clause 2 過咗,兩句都啱但合埋會誤導。

**`step-model-gap.ts` 修好之後應該刪,唔係清空。** 08-14 嗰條變咗 `access`,所以每個 session 每個
player 嘅 `unattributed` 都係 0,個 record 會變空——而一張空嘅具名例外清單,正正就係佢自己個 header
話唔准嘅嘢(「一條例外唔到嘢嘅 stale entry,同漏咗一條一樣衰」),而且 `forecast-facts.test.ts:71-85`
嗰個 reciprocal test 係 iterate entries 嘅,空 record 令佢變 vacuous。文件內容(點解呢一類存在、點解
個 counter 淨係見到一半)要搬入新 branch 嘅 doc comment 同 `forecast-access-class.test.ts` 個 header,
唔可以連檔案一齊冇咗。

**No published rate moves**, which is why this could be deferred rather than rushed: 08-14's event is
rejected by clause 4 (its closing clear was itself a T-spin) and 08-09's by clause 2
(`floorOrigin: arrived-later`), so `forecast_total`, `forecast_rate_x1000`, the CIs and the
"0 forecasts" headline are all untouched. What moves on repair is the `self_built` count and gloss
(08-14: 404 → 403 plus a `clause2_undecided`; 08-09: 232 → 231).

Pinned meanwhile as a **named exception list** (`UNATTRIBUTED_STEP_MODEL_GAP` in
`forecast-facts.test.ts`, the `DT_ORDER_IN_OPENER` shape), exact in both directions and with a
reciprocal test so a renamed session cannot carry its own exception out of scope. Six mutants kill it:
entry removed, count drifts up, named event disappears, exception spreads to another session, stale
entry, wrong player named.

~~**What that list does NOT cover, stated because it would otherwise be invisible: the 08-09 event is
unpinned.** The list keys on the `unattributed` counter, and 08-09's event is filed `placement`, so it
reaches no assertion — a third event arriving in the confidently-wrong shape would pass silently.
Pinning it needs the record, which needs the simulator rather than the committed artefact. Until the
fifth `Mechanism` lands, the only thing holding that half is this paragraph.~~

**Both paragraphs above are obsolete as of the DONE block.** `UNATTRIBUTED_STEP_MODEL_GAP` and
`step-model-gap.ts` are deleted — with `unattributed` at 0 everywhere the list would have been empty,
and an exception list excusing nothing is what its own header forbade, besides making
`forecast-facts.test.ts`'s reciprocal test vacuous. Both halves of the class are pinned by verdict in
`forecast-access-class.test.ts`'s `ACCESS_CLASS`, which keys on the measured property rather than on a
counter, so the 08-09 half is no longer held by prose.

**Related scoping, narrower than it first looked — and the first version of this paragraph
overstated it.** `REPLAY_DIR=sessions/2026-07-22 bun test` (`verify.yml:569`) supplies the session for
exactly **one** file, `pipeline/sim/ige-y-oracle.test.ts`, whose third test measures the ige-`y`
oracle's agreement rate over whatever `REPLAY_DIR` names — so in CI the other five sessions' rates are
never measured, while its other two tests are hand-worked fixtures and session-independent. Every
other sim and opener test names its own sessions, and the workflow comment at `:567` already says so
("One test reads it; the rest name their sessions themselves"). Documented scope, not an accident.

~~**Genuinely the same shape, and still open:** `pipeline/sim/forecast-corpus.test.ts:71` hardcodes
2026-07-28 and pins `unattributed: 0` inside its bucket `toEqual`, commented "an improvement the step
model cannot explain would invalidate the buckets above it". Choosing 07-28 is deliberate — it carries
the corpus's only mechanism-established forecast — but it means that file never saw 08-14's 1 either.
One file wide, same `DISCOVERED[0]` failure mode.~~

**DONE (2026-08-16), `fac914c`.** `forecast-corpus.test.ts` now pins all six sessions' bucket totals
and reads `unattributed` from `UNATTRIBUTED_BY_SESSION` in `pipeline/sim/step-model-gap.ts` — the one
list both granularities derive from, so a third event is added once instead of being mirrored by hand
in two files that agreed "by inspection".

*(Superseded the same day by the fifth `Mechanism`: `unattributed` is 0 everywhere, so that shared
list had nothing left to hold and the file is deleted. The bucket pins remain, with `path_opened`
added. The point the file made — one fact in one place, never mirrored by hand — is why its content
went into `localiseMechanism`'s own doc rather than into a second test header.)*

## 106 條手寫 claim 入返 spec 代數 — 兩個 session-local emitter 刪清 (2026-08-16) — DONE

**DONE.** 2026-07-22 同 2026-07-24 嘅 54 + 52 條手寫 claim 全部改寫成 spec，
`sessions/*/report/codegen_dafny.py`（783 + 522 行）同 `build_proof_map.py`（71 + 55 行）四個檔案
一齊刪走。刪 **1431 行**、加 1232 行（四個 `hand_claims_*.py` 共 1162 行，加 `pipeline/claims/idioms.py` 70
行），淨減 199 行 —— 但重點唔係行數，係刪走嗰 1431 行係**第二份 bound**。呢個直接收咗上面「The session-local emitters are a SECOND SOURCE OF
TRUTH」嗰粒 —— 而家零個 session 有第二份 bound。

### 收咗嘅係一整類，唔係一單嘢

那兩個 emitter 將每條 claim 嘅 bound 硬寫多一次，同 ledger 無任何關係，所以 ledger 一改就出現
「lemma 證住舊 bound、上面三行 comment 引住新數」。上次靠 `dafny verify` 見到，純粹因為五個過時
bound 啱啱好被新數據 falsify —— **一個仍然成立嘅過時 bound 會 verify 得乾乾淨淨、proof map 照樣
verified、badge 照樣出街**，全 repo 冇一個 gate 會比較兩者。而家 bound 只有 ledger 一個來源，
`gen_consistency.sh` 逐 byte 比對，呢一類冇咗。

### 代數加咗七樣嘢，全部有等價論證

`score_of_winner` · `dur` · `nrounds` · `nmatches` · `count_rounds_window` · `count_round_pairs` ·
`alive` 用 0/1 出（`_int_lit`，因為 Python `bool` 係 `int` 嘅 subclass，f-string 會寫出 `True`，
Dafny 同 SMT-LIB 都唔收）。三個要記住嘅決定：

- **代數繼續係 conjunctive** —— 冇 `or`、冇 negation。「最大值係 V」寫成
  `count_rounds(f > V) == 0` 同 `count_rounds(f == V) >= 1` 一對，`pipeline/claims/idioms.py` 收埋
  等價論證。用 witness round 釘住反而**證多過句子講嘅嘢**，同 badge 證少過句子一樣係 drift。
- **兩個 window index space，揀錯會靜靜雞改咗個 claim。** `count_rounds_range` 係**場**嘅窗，
  `count_rounds_window` 係全 session **局**位置嘅窗。連勝會跨場，所以只可以用後者；用前者會把個
  run 截喺場界。
- **C021 個 window bound 冇得用「放鬆 bound」嚟 mutate。** 5 放到 6 個 conjunct 仍然真，帶住一個
  被削弱但仍然真嘅 conjunct 嘅 conjunction 一樣 verify 到 —— 個 mutant 生還講唔到個 lemma 任何嘢。
  真正殺得死佢嘅係改**數據**：m1r3 由 pinglamb 反做 yachi，兩個相鄰嘅 run 併成一個七局嘅 run，
  其他 conjunct 全部照樣成立，得個 window bound 捉到。`mutation_test.sh` 入面兩個 mutant 都係咁釘。

### 驗證：八個 layer 入面跑咗六個

| | 07-22 | 07-24 |
|---|---|---|
| `dafny verify` | 54 verified, 0 errors | 52 verified, 0 errors |
| `gen_consistency.sh` byte-identity | ok | ok |
| `mutation_test.sh` | **17/17 killed**（原本 12） | **16/16 killed** |
| `check_lemma_vacuity` | 144/144 falsified | 141/141 falsified |
| `claims.smt2` + z3 + cvc5 | 144 claims, 100 ms | 141 claims, 60 ms |
| `equiv.py` verdict sets | 逐 byte 不變 | 逐 byte 不變 |

**Port 唔止要「照樣成立」，要「逐個 dataset 都一樣」—— 而呢個測試捉到一單嘢。** `bin/verify-session`
只證到每條 ported predicate 喺 committed facts.json 上面係 True，但**一條被削弱嘅 predicate 一樣係
True**，所以嗰個 gate 分唔到翻譯同放水。攞 `git HEAD` 嘅舊 `python_check` 同新嗰個，喺 `equiv.py`
同一份窮舉 single-value mutation corpus 上面逐個 dataset 比對真值：07-24 **52 條 claim × 22 060 個
dataset 完全一致**，07-22 **53 條一致，C021 唔一致**。

C021 唔一致嘅原因唔係個 port 錯，係**舊嗰條 predicate 喺 `equiv.py` 入面根本 evaluate 唔到**。佢用
`all(facts[...] for mi,ri in [...])` —— `facts` 出現喺 generator **body** 而唔係第一個 iterable，而
generator body 有自己嘅 scope，睇唔到 `eval` 嘅 locals。`equiv.py`（同 `build_claims.validate`）將
`facts` 放 locals，`check_claims.py` 放 globals，所以同一條 predicate 喺主 gate 年年綠、喺 equiv 入面
年年 `NameError`。量過：HEAD 有兩條係咁，07-22 C021 同 `sessions/2026-07-24/proof/claims-24.json`
C018。

**一條 evaluate 唔到嘅 hand claim 會被算做 covered。** C021 喺三個 mode 嘅 `covered` 入面 —— 一條真值
向量全部 undefined 嘅 claim，vacuously 被任何 generated claim implies。Port 之後佢真係 evaluate 到
（10 + 21 個 dataset falsify 佢），而 `covered` 個 set 照樣一樣，所以出街嗰個百分比冇郁；但**佢之前係
啱嘅原因係錯嘅**。Spec 代數由構造上出唔到呢個形狀（每個 `facts` 引用都喺 top level 或者第一個
iterable），`build_claims.validate` 又用嚴格 scoping，所以 106 條 ported claim 全部即刻入咗閘。
~~**未收嘅係兩個 evaluator 用緊唔同 scoping** —— `check_claims.py` 寬鬆嗰個先係 `bin/verify-session`
行嘅嗰個。下一個 increment 收。~~ **收咗,同日,`7151499`。** `pipeline/claims/evaluate.py` 出一個
`ClaimEvaluator`,五個 call site 全部行佢(`check_claims.py`、`check_rate_coverage.py`、
`claims/equiv.py`、`claims/build_claims.py`)。綁 **lenient**,而個理由係包含關係唔係口味:top-level
名先查 locals 再查 globals,所以 strict ⊆ lenient,將唯一嗰個 `facts` 綁去 globals 改變唔到任何一條
本來已經 resolve 到嘅 expression,只會多咗 strict 本身冇嘅 resolution。夾埋捉到**第四個** evaluator
—— `check_rate_coverage.py`,`math` 同 `statistics` 兩個都冇綁 —— 而佢個失敗方向係差嗰邊:一條
raise 嘅 predicate 會被當成 falsified,即係個 gate 會**綠住**兼且瞞住一個窿。「三個」呢個數當時亦都
係錯嘅。

**`equiv-coverage.json` 逐 byte 不變係最有力嗰個獨立證據。** 個 coverage 講嘅係邏輯結構 —— 邊條
generated claim 嘅 truth vector 喺同一批 mutation site 下 implies 邊條 hand claim —— 完全冇經過
呢次改寫嘅任何一行代碼。106 條 claim 換晒表示法而每條嘅 truth vector 一個 bit 都冇郁，係翻譯
而唔係重寫嘅證據。

**唯一真係郁咗嘅一個 field，本身就係一個發現。** `windowed_claims` 由 `null`（＝「讀唔到，因為
冇 spec」）變成量得出嚟嘅值：07-22 係 `[]`，07-24 係 `["R015", "R018"]`。即係話 07-24 一直帶住兩條
`count_rounds_range` claim，而 single-value coverage figure **原則上 falsify 唔到佢哋** —— 呢個
session 過去一直被當成冇 windowed claim 嚟讀。

### 順手捉到一個 CI 窿，佢同呢次 port 係同一個形狀

`verify.yml` 個 hand-ledger byte-identity step 寫死 `[ -f "$W/hand_claims.py" ] || exit 0`。07-22 同
07-24 拆咗做 narrative + coaching 兩個模組，所以個 step 會**靜靜雞跳過**，兩個 session 嘅 hand
ledger 冇任何嘢睇住佢哋同模組同步。而家改成行 `build_hand.hand_ledgers()`，佢對**冇模組重建嘅
ledger 直接 raise**，唔係跳過；`--selftest` 四個 case（兩個 mutant 兩個 control）證明兩邊都有牙。
Control 唔可以省：一個乜都 raise 嘅 check 會免費「殺死」兩個 mutant。

### 出街嘅嘢郁咗 108 行，全部係 lemma 名

兩份 `report.html` 各自嘅 appendix 同 `claims-data` island 入面嘅 `lemma` 值變長咗 —— 舊
emitter 截 60 個字元，`pipeline.codegen` 截得闊啲，所以而家印出嚟嘅名同真正 emit 嗰個一致。冇一行
散文、數字或者 status 郁過（逐行核過），`check_proof_links` 同 `check_badge_links` 兩個都綠。

### 跟手要決定嘅三樣（唔係 bug，係 contract）

1. ~~**`codegen.partition_spec_ledgers` 而家永遠 `without == []`。**~~ **決定咗:留,而且個前提
   要拆開兩件事(2026-08-17,量過)。** 本項將「函數」同「講明我漏咗乜嗰段」當咗同一件事,佢哋
   嘅證據唔同:

   - **個函數殺得死,唔係擺設。** Mutant:令佢將每個 ledger 都當成冇 spec(`with_spec` 永遠唔
     收)。`check_smt --regen` **exit 1**(`usable` 變空 → `claims.smt2` 重出唔返 144 條 → byte
     identity 爆),而 `verify.yml:365` 攞嘅 `[0]` 亦都會變空 list,即係 codegen 乜都唔出、
     `dafny verify` 0 條 lemma。留意個 mutant 喺**冇** `--regen` 嗰陣生還(輸出一模一樣)——
     byte-identity 嗰條路淨係 `--regen` 行,所以「跑咗 check_smt」唔等於「試過呢個 guard」。
   - **真係喺現有資料上面行唔到嘅,係 `for p in skipped: print(...)` 嗰三行。** 冇工具整得出冇
     spec 嘅 ledger,所以個 loop 一世唔會行。呢個係 `bestTspin` 個 null-slot return 同一類
     ——「for the type, not the value」,旁邊擺住個量度。刪佢慳三行,而代價係本 repo 最硬嗰條
     規矩(「name what you left out」)冇咗一個寫低嘅實例。

   所以:函數留(有證據),reporting loop 都留(當佢係 contract,同 `bestTspin` 一樣待遇),但
   兩者嘅理由由今日起分開寫,唔好再當成一件事。
2. ~~**`check_equiv_coverage.windowed_claims` 個 `None` 分支同上。** 得 selftest 嘅合成 session 行到。~~
   **決定咗:留(2026-08-17)。「得 selftest 行到」喺呢度唔係擺設嘅證據,啱啱相反。** 個 selftest
   特登 plant `a["windowed_claims"] = None` 做一個 **control**,而佢自己嘅註釋寫明點解要有:
   「Without this case the rule could be "always demand a two-site column", which is a different rule
   that happens to catch the same mutant.」即係話呢個 case 分開緊兩條**唔同嘅規則**,而唔係重複
   驗證同一條。一個淨係 selftest 行得到、但用嚟分開兩條規則嘅分支,同一個乜都唔做嘅分支係兩回事。
   (路徑係 `pipeline/claims/check_equiv_coverage.py`,唔係 `pipeline/check_equiv_coverage.py` ——
   核過 2026-08-16。個 docstring 自己亦都寫住點解而家冇 ledger 行得到嗰條分支:07-22 同 07-24 係
   最後兩個,port 咗入 spec 代數之後,佢哋個 `null` 變咗真係量到嘅 `[]` 同 `["R015", ...]`。)
3. ~~**`sessions/2026-07-24/proof/` 仲有佢自己嘅 `codegen_dafny.py`。** 佢係 cross-check artefact，
   `check_cross_artefact` 睇住佢同 `report/` 講同一件事，`bin/verify-session` 亦全綠。但佢係
   corpus 入面最後一個 session-local emitter，同上面收咗嗰個 hazard 同一個形狀 —— 分別係佢冇
   badge 出街。~~
   **決定咗:留(2026-08-18)。CLAUDE.md 講嘅係「port 咗佢入 spec 代數再刪,或者留低但寫明點解」
   —— 之前一直冇人寫,係因為之前冇人量過。而家量咗:port 唔係做唔到,係要郁到共用嘅代數,而
   代價同收益倒轉。**

   - **佢唔係死 code,呢點要講清楚。** `bin/verify-session sessions/2026-07-24/proof` 今日全綠
     (`22 verified, 0 errors`、proof map `20/20`、byte-identical、3.5 秒),而入面**有兩步係穿過
     呢個 emitter 行**嘅:`sessions/2026-07-24/proof/gen_consistency.sh:8` 直接 `python3
     codegen_dafny.py` 再逐 byte 比對 committed 嗰份 `.dfy`;`sessions/2026-07-24/proof/
     mutation_test.sh:42-47` 逐個 mutant plant 入 `Facts24.dfy` / `Claims24.dfy`,連 const 名都寫死。
     兩步都由 `bin/verify-session:101-113` 行。所以刪佢唔係清走剩餘物,係要重寫兩個仲有牙嘅 gate。
   - **20 條 claim 入面有 13 條,代數而家寫唔出。** C006–C018 每條都 assert `m{mi}_index == N`
     (`sessions/2026-07-24/proof/codegen_dafny.py:106-107` 嘅 `MI(mi)`),而 `pipeline/claims/spec.py`
     冇任何一個 constructor 讀得到嗰個 field。個 const 本身係有嘅 —— `pipeline/codegen.py:169`
     照出 `m{mi}_index` —— 但因為冇嘢引用得到,`referenced_consts` 就當佢係 dead const 掃走。
     **`MI` 嘅工作係將位置 `m4` 綁死喺印出嚟嗰個「第 5 場」**,而 CLAUDE.md 入面「A match's
     `index` is its position in the session」嗰段記低咗佢擋緊嘅係邊個 bug:2026-08-01 之前,
     一個證緊 m1 嘅 badge 可以貼喺一張寫住「第 2 場」嘅卡上面。所以掉咗嗰粒 conjunct 唔係簡化,
     係鬆咗個 claim。
   - **C018 仲要多一樣:跟住嗰局個 winner 揀邊個玩家嘅 garbage 總和。** `spec.py:181` 個
     `sum_ge(pl, mi, ri)` 淨係收一個寫死嘅玩家名,而 `codegen_dafny.py:130-135` 嗰個 `wq`/`lq`
     係讀住 `m{mi}_r{ri}_winner` 即場揀。**繞開佢嘅三條路都試過,三條都令個 truth vector 變,
     呢個先係呢粒 item 企得穩嘅理由 —— 唔係估,係量過。**

     | 繞法 | 郁咗個 winner datum 之後 | 判定 |
     |---|---|---|
     | build 時就將 winner 焗死 | 原本嗰條會變 FALSE,我嗰條照 TRUE | **鬆咗** |
     | 焗死 + 補返一粒 `round_winner` | 原本嗰條照 TRUE(掉轉個差額都仲係 ≤ 20),我嗰條變 FALSE | **緊咗** |
     | 改成對稱嘅 `\|wq − lq\| <= 20` | 輸嗰邊射多過贏嗰邊 20 行以上嗰陣,原本 TRUE,我嗰條 FALSE | **緊咗** |

     一鬆一緊都唔係同一條 claim。本 repo 記低咗嘅標準就係「『照樣 evaluate 到 True』分唔開一個
     翻譯同一個放寬」,所以三條都唔收貨。
   - **第三個障礙細啲但都係真嘅:** `hand_ledgers()` 今日行落 `sessions/2026-07-24/proof` 會直接
     **raise** ——「hand ledger(s) with no module to rebuild them: claims-24.json」
     (`pipeline/claims/build_hand.py:68-74`)。個 convention 係 `hand_claims.py` → `claims-narrative.json`,
     而 `claims-24.json` 對唔到。即係話 port 埋要順手改個 ledger 名(連 `proof-map-24.json`、
     `mutation_test.sh` 嗰堆引用),或者擴 `hand_ledgers` 個 mapping。
   - **解得開佢嘅係兩個 operator:** 一個 `match_index(mi)`,一個 winner 揀邊邊嘅 `sum_ge` —— 三個
     backend(`spec.py` 嘅 Python 同 Dafny、`smt.py`)加埋大約 +40 行。C004/C020 嗰個整數除法
     (`codegen_dafny.py:191-195`)反而唔使加嘢:`floor(N/D) == V` ⟺ `V·D <= N < (V+1)·D`,一粒
     `between` 就寫得返,同 CLAUDE.md 講嗰個 pinned-rate idiom 一模一樣。
   - **點解今日唔加:blast radius 同收益倒轉。** `spec.py` / `smt.py` 係六個 session、526 條
     generated claim 全部行經嘅路;為咗一個**冇 badge 出街**嘅 cross-check artefact 入面 20 條
     claim 去郁佢,係攞成條 trust chain 去換 401 行 plumbing。呢粒嘢由「刪一個舊檔」中途變成
     「改共用代數」,L8 自己嗰條規矩就係要對 scope 講唔。將來要做係另一件事,唔係一個 session
     尾巴上面順手加嘅 extension。
   - **順手改返一個數:** 上面 2026-08-16 嗰段(同 `d7e6384`)刪嘅係**四個**檔 —— 兩個
     `codegen_dafny.py`(783 + 522 行)加兩個 `build_proof_map.py`(71 + 55 行),服務 07-22 同
     07-24 兩個 **`report/`** ledger(54 + 52 條)。而家留低呢個係**第三個** emitter,服務 `proof/`
     自己嗰 20 條 `claims-24.json`,同嗰四個唔係同一批嘢。
   - **「冇 badge 出街」核過:** `bin/build-docs` 淨係出六份 `report/`,`docs/` 冇任何 `proof/`
     artefact。`proof/report-2026-07-24.orig.html` 入面嗰 20 個 `data-claim` 係即場 JS 驗證
     (佢自己嗰段方法論寫住「唔係 Dafny 形式證明」),而嗰個檔本身係封存,唔上線。

## 兩份出街報告寫錯咗個 event 為咩唔計數 (2026-08-16) — DONE (`4d0f2f5`)

`pipeline/forecast_section.py:333-340`:一見到 `mechanism_established > forecast_total`,就render
一句寫死咗嘅理由 ——「但（當中 N 個）嘅底係天花板之後先至嚟嘅,所以計唔到數」。嗰句係 **clause 2**
(`floorOrigin === 'arrived-later'`)。但 JSON 冇任何一個 field 講邊條 clause 否決咗個 event,所以嗰句
係假設,唔係讀返嚟嘅。

量過(獨立探針,行 `runCaseOracle` + `verifiedIndex`,重現到六個 artefact 嘅
`mechanism_established` 1·1·2·2·2·1):三個唔計數嘅 event 入面**得一個**係 clause 2。

| session | event | floorOrigin | closingClearWasSpin | 真正否決佢嘅 | 出街嗰句 |
|---|---|---|---|---|---|
| 2026-07-28 | `-6.ttrm` r5 pinglamb lock 32 | arrived-later | false | **clause 2** | 啱 |
| 2026-08-09 | `-6.ttrm` r6 yachi lock 213 | pre-existed | **true** | **clause 4** | **錯** |
| 2026-08-14 | `-2.ttrm` r3 yachi lock 18 | pre-existed | **true** | **clause 4** | **錯** |

08-14 嗰句最斬釘截鐵——「但佢個底係天花板之後先至嚟嘅」——而嗰個 event 個底係 pre-existed,佢唔計數
係因為**收尾嗰下消行本身就係一個 T-spin**。而且嗰局就係全 corpus 唯一嗰個 DT 砲(`-2.ttrm` r3
yachi),即係成個 repo 講得最多嗰局,個錯誤理由就貼喺嗰度。

**點解冇 gate 捉到:** `check_forecast_section.py` 係攞住 JSON 再 render 一次同出街嗰份逐 byte 比,
而 JSON 根本冇 clause 資料。一個由假設砌出嚟嘅句子,喺一個「重新 render 再比對」嘅 gate 面前永遠一致。
同 `check_prose_figures` 捉唔到 finesse 標籤、同 tape chart 住喺 shell 入面係同一個形狀:gate 睇住
generated content,但個**理由**唔喺數據入面。

**收法:** emit 一個 `rejected_by` breakdown(每個 mechanism-established 但唔計數嘅 event 由邊條
clause 否決),句子照住佢分支。**唔好**改成「clause 2 或者 clause 4」——嗰個係寫嚟氹 checker,唔係
寫俾讀者。同時要有一個 mutant:將 `rejected_by` 嘅值調轉,而 render 出嚟嘅句子必須要變。

呢單同下面個 fifth `Mechanism` 係兩單嘢,但兩單都要改 `forecast-facts` 個 schema 同重出六份 artefact
加六份報告,所以要順住做,schema `/8` → `/9` → `/10`,唔好夾埋一個 commit。

**收咗(`4d0f2f5`),schema `/9`。** `forecast.ts` 出 `rejectedBy()`,六個互斥兼窮盡嘅 bucket;
emitter 當場比對 `rejectedBy(rec)==='counted'` 同 `isVerifiedForecast(rec)`,唔一致就掟;section
逐條 clause 分支,裸讀 `rejected_by` 加一個 partition assert。`check_forecast_section --selftest`
加咗個 mutant:將一個 event 由 clause 2 改做 clause 4,render 出嚟嘅句子一定要變 —— 佢係**砌**個
rejection 出嚟而唔係攞現成嘅,所以六個 session 都有牙(三個 session 根本冇 uncounted event)。

**兩樣要記低嘅。** 第一,`clause2_undecided` 唔再由 section 讀:佢本來另開一段講「查唔到」,而上面
嗰句已經將同一批 event 當成 clause 2 否決咗數過一次 —— 同一件事講兩次兼且講成兩樣嘢。而家
`rejected_by` 對每個 uncounted event 淨係數一次,而 `forecast-facts.test.ts` 拿兩個 undecidable
bucket 同 `clause2_undecided` 對數,所以個 field 唔會冇人睇住就飄。

第二,寫 clause 4 嗰句解說嗰陣行差咗一步,值得記:第一版寫「屬於自己砌,唔係垃圾或者對手逼出嚟嘅
外力」。喺呢一節自己嘅詞彙入面兩句都錯 —— 上面兩段先啱啱定義 外力 = 「垃圾升起或者消行」,即係消行
本身就係外力;而 自己砌 係 `self_built` 嗰格嘅名,呢個 event 係 `forecast_lineclear`,唔喺嗰格。
即係話:**改一句寫錯咗嘅理由,好容易換成另一句寫錯咗嘅理由**,而個 gate 一樣係綠嘅,因為 gate 對
嘅係 render 出嚟同 artefact 一唔一致,唔係對嗰句講得啱唔啱。真正嘅理由係循環:開個窿位嗰下消行就係
個 spin 自己。`spec/Forecast.dfy` 個 `GapClosedIsExactlyRowsRemoved` 講緊同一件事。散文啱唔啱,
到今日為止仲係要人讀。

## Corpus derivation — five sites closed, and the sweep before them measured the wrong property (2026-08-17)

`cd0ee11` · `722ef5c` · `bd01eec`. **Struck at their original sites, not only here** — the closures
live at 「T-Spin Forecast — covering the definition's state space」 item 7 and item 11, at the
cross-tslot session-list paragraph, at the equiv.py coverage section's 「already at six」 sentence,
and at the `check_prose_figures` 「closes the class」 paragraph. This section records only what is
NEW or still OPEN; going and reading those five is the point of striking them there.

The class in one line: **a population or a figure is fixed by hand where it could be derived, and
nothing detects the drift when the thing it describes moves.** Three axes — which sessions a gate
iterates, which engine's boards it scores, and which figures sit in prose that no script re-derives.

### Still open, and each one is a measurement rather than a guess

- **The two CI matrices** (`verify.yml:45-52`, `:180-181`). Deliberately held; the reason is at the
  cross-tslot session-list entry and is the whole finding — an empty matrix SKIPS the job, and a
  skipped required job reads green in branch protection. Worse than a stale list, so an emptiness
  guard is a precondition of the conversion, not a follow-up. **Re-affirmed 2026-08-19: this is a
  DECISION, not a backlog item.** Both were updated by hand for the seventh session and both are
  correct today. Do not "finish the job" by converting them — the emptiness guard has to come
  first, and until it exists a glob here trades a loud failure for a silent green.
- ~~**`intense_round.py`'s section lede and its `ir-note` control paragraph publish a corpus-wide
  statistical result that no script in this repo computes.** 380 decided rounds; tercile paired AUC
  **62.3 → 65.0 → 83.5**; Spearman rho **+0.210**; Holm-adjusted **p 0.0002** over 20 columns; plus
  four control figures (rho +0.058 / p 1.000; −0.187 / −0.184 at p 0.0040 / 0.0098; +0.236;
  +0.096 / p 0.06) in the note. Rendered into every report and onto the site, gated by
  nothing; the region is generated, so `build_report --check` agrees with the stale source by
  construction and a seventh session stamps the same sentence into the new report too.~~
  **DONE (2026-08-18/19).** `analysis/corpus_stats.py` derives the family and
  `pipeline/check_intense_corpus.py` gates all three links: derivation → `intense_round.CORPUS`
  (a dict diff over one key space, so a key on one side only is reported rather than skipped),
  CORPUS → the two module docstrings (`DOCSTRING_OWES`, and the two owe DIFFERENT sets on purpose —
  requiring the deriving module to quote its own output is the coupling the gate exists to break),
  and CORPUS → the rendered `report.html` of every session (`RENDERED`, needles carrying the words
  that precede each figure, because a bare `＋0.212` is four characters that could fall out of a
  table cell). CI runs it as the `intense-round-corpus:` job — `--selftest` on both modules then
  `--check` — and that job is in `HEAD`, so it predates this session rather than being added with
  the closure. Verified green here: `ok CORPUS re-derives and is quoted intact by 7 rendered
  report(s) and 2 module docstring(s)`, over 450 decided rounds, family m = 26.
  **Every figure quoted above is now stale, which is the point of the gate rather than a footnote
  to it**: at seven sessions it is **450** rounds, terciles **64.3 → 67.0 → 81.0**, rho **+0.176**,
  Bonferroni-adjusted **0.0045** over m = 26 — and the correction is *Bonferroni, not Holm*, because
  Holm's value for one test is a function of the whole family's raw p and therefore not
  re-derivable from anything a report prints. The seventh session did not stamp the old sentence
  into the new report: the gate went red and forced the re-render. (I verified the gate, the CI job
  and the current figures directly; that it fired red *at the moment* the seventh session landed is
  the team lead's account, not something the artefacts record.)
- **`records.py`'s `sr-foot` footnote** — 六個 session · 760 player-round · SD 59.9→14.5 · mean
  104→120 · 18 項速率紀錄 — has the same shape. **HALF DONE (2026-08-19); read both halves before
  striking it.**
  - ~~the footnote's own figures are unguarded~~ **CLOSED.** `R_STATS_SESSIONS` is checked against
    `corpus_scope()` and the renderer raises `SystemExit` rather than emit — refuse-to-render, not
    a warning — because the derived half would otherwise describe seven sessions while the copied
    half still described six. The SD ratio is DERIVED (`fmt.ratio1(R_VS_SD_SHORT, R_VS_SD_LONG)`)
    behind a `_MIN_SD_RATIO = 2.0` floor whose failure message says in as many words not to lower
    the bound to make the build pass. `fmt.py --selftest` covers it with **7 discriminating cases**
    — every one a value where flooring and rounding differ, so it cannot pass by coincidence.
    **What this cost, and why the guard is shaped as refuse-to-render:** the footnote shipped a
    FALSE 「足足細咗四倍」 into all seven reports the day the seventh session landed. 足足 asserts a
    floor of four and the real ratio had fallen to **3.8195**. Flooring to one decimal is what lets
    足足 stay in the sentence at all — the printed 3.8 is a lower bound on the truth, where the typed
    「四倍」 was not a bound on anything.
  - ~~**STILL OPEN: `analysis/rate_records.R` runs in no workflow and no `bin/` script.**~~
    **CLOSED 2026-08-23** — see 「`rate_records.R` —— 個 producer 都要有 gate」 below. The script
    globs its sessions, emits `analysis/rate-records.json`, and `records.py` READS that artefact
    instead of holding copies of its output; `rate-records` is the CI job. The fix that mattered
    is not "it runs now" but WHAT the artefact carries: the md5 of every facts.json it read and
    of the script itself, which is the half a session-count guard could never see.
- ~~**Ten hardcoded session lists remain**, of the fifteen inventoried: `verify.yml:44-51`,
  `:179-180`, `:736`; `analysis/rate_records.R`'s `sessions`; `pipeline/records.py`;
  `pipeline/intense_round.py`; and the four TypeScript consts `cross-tslot-multi.ts`'s `SESSIONS`,
  `cross-tslot.test.ts`'s `SESSIONS`, `cross-tspin.test.ts`'s `SIM_SESSIONS`,
  `cross-movegen.test.ts`'s `SIM_SESSIONS`.~~ **RE-COUNTED 2026-08-19: ONE is open and unguarded,
  not ten.** The count was right when written; six of the ten moved during the seventh session.
  **「Ten remain」 is the wrong shape of statement anyway, and that is the durable lesson here** —
  it pools three states with completely different risk. A list that is *checked against disk* is not
  the defect this entry is about; the defect is a list that goes stale in SILENCE. Counted by state:

  | state | sites | risk |
  |---|---|---|
  | **derived from disk** | `intense_round.py` (no list at all — `CORPUS` comes from `corpus_stats` and is triple-gated), `cross-tslot-multi.ts`, `cross-tspin.test.ts`, `cross-movegen.test.ts` (all three now `discoverCorpus(...)`) | none |
  | **listed but asserted against disk** | `cross-tslot.test.ts:61` and `openers/openers.test.ts:36` (both `assertCorpusIsEverySessionOnDisk`), `records.py`'s `R_STATS_SESSIONS` (a COUNT, checked against `corpus_scope()`, refuse-to-render on mismatch) | fails loudly; a list on purpose, because per-session literals are pinned below it and a session nobody has measured must not reach them |
  | **deliberately held** | `verify.yml:45-52`, `:180-181` | see the first bullet of this section — NOT to be converted |
  | ~~**open and unguarded**~~ | ~~`analysis/rate_records.R:25`~~ | **CLOSED 2026-08-23** — globbed off disk. The inventory is now empty at every state that fails silently |

  Two corrections to the old list itself. **`verify.yml:736` no longer names anything**: the
  workflow now holds exactly two session enumerations (the two matrices) plus a single-session
  `REPLAY_DIR=sessions/2026-07-22` smoke run at `:635`, which is not a corpus list — and `HEAD`
  reads the same, so that citation was either already closed when written or rotted immediately.
  And **`openers/openers.test.ts:36` was never in the fifteen** — it is a guarded list today, so it
  costs nothing, but an inventory that missed it is evidence the inventory was assembled by memory.
  Six sites already fail loudly on an unlisted session and are the shape to copy: `check_loo.py:203`,
  `forecast-corpus.test.ts`, `forecast-facts.test.ts:269`, `forecast-access-class.test.ts:324`,
  `cross-tslot.test.ts:61`, `openers/openers.test.ts:36`.

- ~~**Candidate, not built: a standing rounding-discrimination check.** For every rendered rate, assert
  that some corpus value distinguishes floor from round, and flag the ones where none does. It would
  have found the `:.0f` above without anyone reading `forecast_section.py`, because the defect was
  invisible precisely where no value discriminated the rule. New scope, recorded so it is not
  re-derived from scratch next time. **Still not built as of 2026-08-19** — no module in
  `pipeline/` or `analysis/` implements it; `fmt.py --selftest`'s 7 discriminating cases are the
  same IDEA applied to one formatter, not the standing corpus-wide check this describes.~~
  **搞掂咗(2026-08-24)** —— `pipeline/check_rounding.py`,見下面嗰節。個 item 講「one
  formatter」講得啱,不過低估咗:嗰條 rule 當時有**六份 copy**,所以要先合埋做一個
  `fmt.quant`(rule 做參數)先有得講「一個 site」。11 554 個 figure、21 對 (site, helper)、
  15 個有 corpus 撐住。

- **NEW (2026-08-19): the quarantined section's per-session RANGES and BANDS are published figures
  that no gate re-derives, and the failure mode is already demonstrated.** Two families:
  - **The opener repertoire ranges** — Honey Cup 17-25, MS1 11-25, TKI-3 5-8. **Two of the three
    were already false, and had been for five days before anyone noticed**, because no file in the
    repo contained them: a grep for the numbers returned nothing, so there was no artefact to go
    stale and no gate that could have fired. **Resolved by DELETION, not by a gate** — CLAUDE.md now
    states the repertoire split qualitatively (「pinglamb opens Honey Cup more than yachi does」) and
    keeps only the ordinal claims the committed artefacts pin. The deleted ranges are recorded at
    their own site with the history, so the next session cannot re-introduce them by accident.
  - ~~**The `cavity >= 1` donation band, 74.6-77.0% — STILL OPEN, and it must be re-measured by hand
    every session.** Nothing recomputes it. Its ceiling survives only by a rounding coincidence:
    08-14's 77.04% ties 08-09's 76.99% at one decimal place, so any future session landing anywhere
    in **77.05-77.94%** moves a figure that reads as stable. 08-19 came in at 76.51% and did not
    move it — which is luck, not a gate. The per-session comment at `openers/openers.test.ts:964`
    records the arithmetic; it is a comment, so it warns rather than fails.~~
    **搞掂咗(2026-08-24)** —— 見下面 `donation.ablation` 嗰節。三條 band 全部由七份 artefact
    render 返出嚟,`pipeline/check_donation_bands.py` byte-compare CLAUDE.md 入面嘅 fragment。
    順帶執返個 `77.05-77.94%`:個 band 而家報到兩個位,所以「高過 77.04 就郁」,冇咗個
    round-to-1dp 嘅窿。

  **The `corpus_stats.COLUMNS` route was considered and NOT taken, and that refusal still stands —
  the route actually taken is a different one.** Adding these columns to `analysis/corpus_stats.
  COLUMNS` would make them re-derivable, but `FAMILY` is the cross-product of `COLUMNS` and
  `X_VARS` and `m = len(FAMILY)` is the Bonferroni denominator, so **adding a column moves every
  adjusted p in the published corpus block.** That coupling is intended — it is what a multiplicity
  correction MEANS — which makes it a decision about what the family IS, not a refactor. The 08-24
  fix does not touch `corpus_stats` at all: the counts are emitted into each session's own
  artefact and rolled up by a gate that reads the seven artefacts, so nothing enters the
  multiplicity family and the trade above never has to be made.

### TWO decisions still with the user — recorded at their own sites, listed here only as an index

*(This header read 「Four」 until 2026-08-19 while its own last line already said 「而家淨返第 1、第 2
兩粒」 — items 3 and 4 were decided on 2026-08-18 and struck below, and the count above them was not
touched. Same shape as the `## P5 — in progress` header CLAUDE.md records, and the reason the
striking rule says to fix the ORIGINAL site: the strike landed on the items and stopped there.
Items 1 and 2 re-verified still open — 07-22 / 07-24 still hold 54 and 52 proof-map rows, and there
is no `tsconfig.json`.)*

1. **The 07-22 / 07-24 claims-island migration** (54 → 144 and 52 → 141 rows, drop
   `PLAIN_CITE_ISLAND_GAP`, re-verify every pinned count) — see the 最癲一局 write-up. Largest blast
   radius open, two *published* sessions.
2. **Adopting `tsc`.** `check_ts_imports.py` is the homemade stand-in and says so; a real pass would
   subsume it. A dependency decision, not an engineering one.
3. ~~**The downstack-under-pressure pre-registration.** ⚠️ **This one has a deadline: 「Pick one in
   writing before the seventh session lands.」**~~ **決定咗(2026-08-18)— 行現時嘅 instrument,
   用 commit hash 釘死,08-09 同 08-14 留喺 confirmatory bank,instrument 改動當 deviation 報。**
   寫喺 `## Open — 2026-08-07` item 1 本身度,而家由 `pipeline/check_preregistrations.py` +
   `pipeline/preregistrations.json` 睇住,唔再係一段散文。
4. ~~**`sessions/2026-07-24/proof/codegen_dafny.py`**, the corpus's last session-local emitter — item 3
   of 「跟手要決定嘅三樣」, where items 1 and 2 were decided on 2026-08-17 and this one was not.~~
   **決定咗(2026-08-18)— 留,理由寫喺 item 3 原址。** 一句講晒:20 條 claim 有 13 條要
   `match_index`、1 條仲要 winner 揀邊嘅 `sum_ge`,兩個都要加落共用代數;繞開嗰三條路量過全部
   令 truth vector 變(一鬆兩緊)。呢四粒 decision 而家淨返第 1、第 2 兩粒。

## 兩個仲未有 gate 嘅數 — 開第八個 session 之前 (2026-08-20)

Filed after 2026-08-19 landed (PR #14, `f77a22e`). Both are the 冇第二份 class CLAUDE.md now
names: a figure published as a measurement with nothing that would re-derive it.

**A third candidate was investigated and is NOT open, which is why it is written down.**
`bin/build-docs`'s `ARTEFACTS` was believed to be self-satisfying — "without an entry the site
renders one fewer card and `--check` STILL PASSES, because it compares docs/ against that same
list". Measured 2026-08-20: **false**. `bin/build-docs:243` builds `arts` by globbing
`sessions/*` off disk and hands it to `docs_gate.row_membership`, the helper
`check_equiv_coverage` and `check_loo` already share; dropping the newest entry fails with
`publishes 6 of the 7 sessions on disk`. Mutation-tested, not read. The stale version of that
claim had outlived its fix in a memory file and would otherwise have been re-filed every
session — a wrong DONE record is worth less than none, and so is a wrong OPEN one.

1. **The two hand-typed counts beside the equiv-coverage tables.** — **DONE (2026-08-23)**;
   see the section below. Both sat next to tables `check_equiv_coverage.py` already parses, and
   neither was derived from them:

   - 「**Four of the seven** rows above sit below the ≥85% acceptance gate」 (README.md,
     ROADMAP.md). This read 「**Two**」 until 2026-08-20. Two was correct at *five* sessions
     (81%, 82%); 2026-08-14 landed at 84% making it three and 2026-08-19 made it four, so it
     was wrong for two full sessions, one paragraph below the table that refutes it.
   - 「**six of the seven** sessions lose coverage to the second family」 (ROADMAP.md,
     CLAUDE.md). This one was never stale — it is **granularity-ambiguous**, which is worse
     because re-measuring does not surface it. It is true at `match` (07-24 goes 48 → 48 and
     loses nothing there) and false at `round` (all seven lose, 07-24 by R018), and it sat in
     a paragraph quoting `round` figures. Both readings are now stated explicitly.

   ~~The fix is not to re-type them. `DOCS` already runs `per_table` hooks (`_granularity`,
   `_companion`); a third hook can recompute both counts from the parsed rows and fail on
   drift, and `render()` can emit them so the sentence is pasted rather than written.~~
   **A third `per_table` hook was the wrong shape and the reason is worth keeping: a hook is
   handed the parsed columns, not the document, so it cannot see a sentence at all.** Shipped
   instead as four *marked fragments* — an inline HTML-comment pair around each figure, whose
   contents are byte-compared against a renderer. Not a parse, because an anchor regex over
   editorial prose can be shadowed by an earlier paragraph carrying the same words, and both
   sentences have exactly that hazard in ROADMAP.md's own dated 2026-08-15 section (「three of
   six sessions」, 「Five of six sessions lose coverage」). Done: `--selftest` is at **108
   corruptions, all caught** (was 68), of which 40 are the fragments, plus two new controls
   over the committed documents.

2. **The `x of 760` family — 11 lines in CLAUDE.md, all six-session numbers in a seven-session
   document.** — **DONE (2026-08-23)**; see the section below. It was 28 figures, not 11, and
   17 more copies sat in `extract.py` / `extract2.ts` / `SCHEMA.md`. `183 of 760` (stale live tick), `201 of 760` (`kills` the other way),
   `257 of 760` and `245 of 760` (the `finaltime_ms` flooring), `13 of 760` → `0 of 760` (the
   VS-split guard), `650 of 750` (faults outnumbering non-perfect pieces), `7 and 1 of 760`
   (`garbagesent`/`garbagereceived`). Every one is **scoped honestly** — the text says it was
   measured over the first six sessions and has not been re-run — so no sentence is false, and
   that is exactly why nothing goes red. The corpus is 900 player-rounds now.

   ~~The ratios are what carries forward, not the numerators, so this is not urgent~~ — **and
   that is now measured rather than assumed: every FLOAT bound is byte-identical at six sessions
   and at seven** (the worst-case rounds all sit in the first six), so only the counts ever
   moved. It is filed
   because "scoped" is a caveat, not a measurement, and the caveat has already survived one
   session. Done when each figure is either re-derived at 900 or pointed at a committed
   artefact that re-derives it. Note that `0 of 760` is the one that must NOT be silently
   refreshed: it is a guard's firing count, and whether it still fires at 900 is a per-session
   check, not a re-pool. **Honoured**: the `13` beside it stays a six-session figure, because it
   measures the data BEFORE the 2026-08-16 re-source and nothing at 900 can re-derive it; the
   `0` is derived per round over all 900.

~~Not filed, because it is already open above: `analysis/rate_records.R` running in no workflow and no `bin/` script.~~ **CLOSED 2026-08-23.**

## `bin/verify-repo` — 個 last mile 冇工具 (2026-08-23) — DONE (2026-08-23)

Filed from the 2026-08-20 retrospective. Four gates went red on PR #14 (`docs`, `manifest`,
`preregistrations`, `coverage`) and **three of them were reproducible locally in minutes** — they
were found by pushing and reading GitHub instead, which cost three push→CI→fix cycles and put the
user in the loop for each one.

That is not four oversights. It is a missing tool, and the shape is measurable:

| | |
|---|---|
| job definitions | **13** across 3 workflows (26 check runs on 2026-08-20; `verify` and `pipeline` are matrices) |
| repo-wide (not per-session) | `cross-extractor` `docs` `leave-one-out` `intense-round-corpus` `typescript` `spec` `oracle-image` `preregistrations` `manifest` `coverage` — **10** |
| runnable from `bin/` | **1** — `docs`, via `bin/build-docs --check` |

`bin/new-session` covers steps 1-6 of adding a session. `bin/verify-session` takes ONE artefact
directory and every gate it runs is internal to it — that scoping is deliberate and is what
`check_cross_artefact` exists to compensate for. Neither is wrong; there is simply no third thing
that runs the cross-cutting set.

**The one design constraint that matters: derive the command list from the workflow files, do not
copy it.** A hardcoded list inside `bin/verify-repo` would be the eleventh hand-maintained session
list in this repo, and it would fail in the direction that reads green — a job added to CI and not
to the script leaves the script silently narrower than the thing it stands in for. That is exactly
the `bin/build-docs` `ARTEFACTS` failure mode, which was closed by checking the list against disk
rather than by maintaining it more carefully.

~~Two tiers, because wall clock is the reason a person skips it: `--fast` omits `coverage`
(~25 min for the corpus at two granularities) and `oracle-image` (~6 min); the default runs
everything.~~ **Shipped with four tiers rather than two, and that parenthetical was wrong in a way
worth keeping: ~25 min is the UNNARROWED `check_equiv_coverage --check`, which is the
`coverage-round` job.** The `coverage` job runs `--modes single_value,two_site_match` and takes
~4 min. Two figures from the same tool, one of them six times the other; the workflow's own comment
distinguishes them and this item did not.

**Done, on both criteria.** The four failures of 2026-08-20 are all caught by `bin/verify-repo`
(`docs`, `manifest`, `preregistrations`, `coverage` — measured, all four run and pass locally), and
a job added to a workflow and unknown to the script is an error rather than a skip — demonstrated
against the real thing, because appending the `workflow-plan` job to `verify.yml` made
`bin/verify-repo --check` exit 1 naming it before its `PLAN` entry was written. See the section
below for what the build turned up.

## C-Spin 逐局／逐場 — Phase 1 landed, the section and its gates are not (2026-08-23)

Asked for: "C-Spin count with successful TST and TSD count each round / match". Measuring it first
changed the shape of the answer twice, and both changes are the point of this entry.

**Half of it already shipped.** `build_round_table.py:626-627` has carried `("TSD", …)` and
`("TST", …)` since the round table existed; they sit in `OPTIONAL_COLS:597`, so they render behind
the 全部 28 欄 toggle rather than not at all. Per-round TSD/TST is already in every report, from
`facts.json`, inside the trust chain. Nothing to build — at most one line if they should be visible
by default. **This was found by reading `COLUMNS`, not by grepping for the feature**, which is the
reusable part: "does the report already do this" is a question about a list, and the list is short.

**A per-ROUND C-Spin count is a boolean wearing a costume.** Over the 900 player-rounds, greedy
non-overlapping Triple→Double chains inside the 21-lock window never reach 2 — the distribution is
`{0: 373, 1: 527}`, identical to the existing per-round predicate. Only an unordered (T,D)-pair
count reaches 2 (29 rounds), and that counts one Triple against two later Doubles, i.e. it is a
counting artefact. The granularity that carries information is the MATCH: 1-9 per match-player over
118 rows, and on 2026-08-19 that is 6-vs-1 in m6 and 6-vs-2 in m10, both invisible in the session
totals 43 and 30.

### What landed (Phase 1)

`Round` now carries `file`/`round` (`emit-opener-facts.ts:402`; `Case` always had them, the push at
`:475` dropped them, which is the whole reason every ordering figure could only be a session total).
`ordering` gained `per_round`, `per_match` and `cell_legend`. All seven artefacts re-emitted:
**byte-identical outside the three new keys**, and every `per_match` fold reproduces that session's
committed `players[].cspin_order` exactly.

| | 1 | 0 | null | rows |
|---|---|---|---|---|
| `per_round.cspin_order`, seven sessions | **527** | 312 | **61** | 900 |

Nulls per session: 9 · 3 · 8 · 8 · 10 · 11 · 12, pinned as literals in `openers.test.ts`
(`ORDER_NULLS`) rather than re-derived — a test that recomputes a value the way the code does can
only catch a typo.

### The null rule is ASYMMETRIC, and the symmetric one was wrong

First draft was "verified prefix ended before lock 21 → emit `—`". Measured, that drops the corpus
headline **527 → 469 (−11.0%)** and moves all seven sessions. A *rendering* rule would have quietly
restated a published measurement, and in the wrong direction.

Truncation can only ever LOSE a C-Spin, never invent one. A round verified to lock 15 with a Triple
at 12 and a Double at 14 genuinely ran the order; what cannot be answered is a round that *looks*
like 0 with the window unobserved. So: **an observed 1 stays 1; only an unobservable 0 becomes
null.** Under that rule every session's `cspin_order` is reproduced exactly and 61 cells go null —
19 with no verified prefix at all, 42 truncated-and-zero. The general form is worth keeping: before
adopting a rendering rule for missing data, check whether it moves a number that is already
published, and check the direction the underlying defect can actually push.

### The obvious gate is a tautology; it is kept for a different reason

`cspin <= min(TST, TSD)` looks like a strong cross-boundary check — 0 violations in 900, binding on
520. It is **entailed by a gate that already exists**: `cspin = 1` ⟹ the simulator saw both spins,
and `tspinCounterCheck` already agrees with the replay's counters 900/900, so both are ≥ 1. Shipping
it as a check on the METRIC would be `width_ge_3` again, and the 520 bindings are 519 rounds where
TST happens to be exactly 1 — a fact about how rarely these two throw a second Triple, not evidence.

It survives as a **join gate**, which is not vacuous: `file`/`round` is new plumbing, and this
repo's canonical failure at that seam is index misalignment (`records[]`/`locks[]`, a licence that
passed 0 of 1355). Because the bound binds on 520 of 900 rows, almost any shuffle violates
somewhere. The licensing mutant is in the test: shift the join by one round, and it must fire — it
does, on every session.

### Phase 2 landed the same day — items 1-5 below are DONE, 6 is not

~~1. **The section.**~~ **DONE.** `_per_match_block` in `opener_section.py`, under 「一 · 次序」 as
   its own 逐場 table. Not a column in 逐局全數據 — that table's other 25 columns are all
   `facts.json`, and a simulator column among them reads as verified.
~~2. **`check_opener_section.py` markers.**~~ **DONE** — `PER_MATCH_SCOPE_MARKER`,
   `PER_MATCH_NULL_MARKER` / `PER_MATCH_NULL_ZERO_MARKER`, `CLASS_BOTH_MARKER`, all four registered
   in the `--selftest` deletion loop, plus a named `?? 0` mutant that zeroes every unanswerable
   round. Selftest went 117 → 116-127 corruptions per session, all caught.
~~3. **The window gate.**~~ **DONE**, and mutation-tested: dropping the window filter from
   `orderingRounds` and re-emitting all seven makes it fail. One correction to what was filed here
   — the join test ALSO fails on that mutant, but on its pinned tightness literals `[839, 520]`,
   not on the bound, which does still hold on every row. The distinction is written into the test's
   own comment so the next reader does not conclude the bound covers this case.
~~4. **The header must never say 「C-Spin」.**~~ **DONE**, and applied to the pre-existing aggregate
   table too, which read 「C-Spin 次序（先 Triple）」 — leaving two headers in one section naming the
   same order two different ways would have been worse than either. Both now say 先 Triple 後
   Double / 先 Double 後 Triple; the opener names live in `_class_note` and the preamble, where the
   caveat that governs them is. `openers/README.md:36` records 0 of 358 clean first bags within 4
   cells of any catalogued C-Spin (nearest 6 cells, widest name set does not move it), so the
   identity is refuted by this repo's own metric one table away. Measured mechanism for the 527:
   **pinglamb opens Honey Cup 153 times pooled against yachi's 62** (`named_openers`, harddrop's own
   drawings), and Honey Cup is a `Triple Double openers` member.
~~5. **Rewrite the `ordering_class` caveat in both directions.**~~ **DONE** — `_class_note` now
   carries both, gated by `CLASS_BOTH_MARKER`. harddrop, fetched 2026-08-23:
   `Triple_Double_Attack_Setups` says "The Triple Double attack, also known as … **C-Spin** …
   consists of a T-Spin Triple followed by a T-Spin Double" and "Empty field Triple Double setups
   are also known as C-Spins" — which argues the ordering metric IS the wiki's own definition. But
   `C-Spin` (oldid 42266) attributes the name to the C shape formed by J and L, says the Double is
   「usually」 the follow-up rather than part of the definition, and in 「T-Spin Triple and Imperial
   Cross」 says to *replace the T-Spin Double* with a Triple or an Imperial Cross. **That is ONE
   continuation, not the six this entry first claimed** — the six came from counting the section
   headings; reading them, LST Stacking and T-Spin Triple Tower both describe what happens AFTER a
   T-Spin Double and Trinity / STSD branches on whether the TSD was already done, so all three
   still fire the column. Caught while transcribing the page for item 6, i.e. by doing the thing
   the item exists to force. So Triple→Double over-counts AND under-counts, and the caveat stated only
   the over-direction — the sentence-stronger-than-its-lemma pattern. **The wiki contradicting
   itself is not a licence to adopt the reading that flatters the metric**; record both.
~~6. **`wiki_cspin` provenance.**~~ **DONE** — `pipeline/sim/wiki-cspin-source.json`, merged into
   `wiki_cspin` by the emitter. Both revisions are pinned by **two independent authorities that
   agree**: MediaWiki's own `rev_sha1`, and a sha1 recomputed here from `action=raw` (C-Spin
   `0fa75e5a…`, 31 806 bytes, oldid 42266; Triple Double Attack Setups `7f141bd8…`, 18 082 bytes,
   oldid 42795). That is the cvc5 standard in CLAUDE.md, not z3's trust-on-first-use — worth saying
   because a sha256 of our own download would have looked identical in the file and proved less.
   Everything outside `wiki_cspin` re-emitted byte-identical on all seven sessions.

   **Transcribing the page corrected a figure this very ROADMAP entry had shipped.** Item 5 above
   said harddrop lists SIX non-Double continuations. That was arrived at by counting the page's
   section headings. Reading them, of the 7 continuations exactly **one** replaces the Double —
   「T-Spin Triple and Imperial Cross」, which says so in those words; 「LST Stacking」 and 「T-Spin
   Triple Tower」 both describe what happens AFTER a T-Spin Double and 「Trinity / STSD」 branches on
   whether the TSD was already done, so all three still fire the metric. The wrong count reached
   `CLAUDE.md`'s neighbouring text, this file, `opener_section.py` and all seven `report.html`
   before the transcription existed to contradict it. `replaces_the_double` is now a per-heading
   flag set by reading, pinned as literals in `openers.test.ts`, and the whole episode is the
   argument for the item: **the under-count claim was itself a sentence stronger than its evidence,
   and only a committed copy of the source could catch that.** A URL in a comment could not.

   Left as originally filed, because it is still true: It carries `placements: 38` and nothing else, where the five
   `named_openers` pages each carry `oldid` + `sha256`. Add `oldid: 42266`, and transcribe the
   definition into a committed JSON — a wiki sentence quoted only in prose is the 冇第二份 class.
   Note also that `wiki_cspin.placements` (38 drawings) and `ordering_class.openers` (38 category
   members) are unrelated quantities that collide numerically; any prose naming 38 must say which.

**Never a rate, at any granularity.** Per-match `rounds_scored` is 4-8. Same rule 全消 follows for
its 3-12 round denominators, and `per_match` carries `rounds_unscored` so the denominator travels
with the count rather than being reconstructed by a reader.

## `bin/verify-repo` — 個 last mile 有工具喇 (2026-08-23)

Closes the item above. `bin/verify-repo` runs the repo-wide CI jobs locally; `workflow-plan` is the
CI job that checks it still can.

**The shape is the deliverable, not the coverage.** The item's one design constraint was "derive the
command list from the workflow files, do not copy it", and the script takes that literally: it scans
`.github/workflows/*.yml`, and the text it executes is each step's own `run:` block. Nothing in the
script names a gate. What it carries instead is a `PLAN` — one entry per job, either a tier to run it
at or a reason it cannot run here — and six completeness rules, each of which is an error rather
than a skip:

| rule | the drift it closes |
|---|---|
| every job in CI is in `PLAN` | a job added to CI, script silently narrower |
| every `PLAN` entry names a real job | a job removed or renamed, entry rots |
| every skipped step name exists | a step renamed, its skip silently covers nothing |
| every step carrying `if:` is decided in `PLAN` | a conditional step neither run nor declared |
| every runnable step's `${{ }}` resolves | a step run with a hole in it, green and wrong |
| every `$GITHUB_*` / `$RUNNER_*` read is supplied | a runner variable that dies mid-matrix under `set -u` |

And one rule that runs the other way, which is the one that says the list is derived: **a plain new
`run:` step is absorbed and runs**, with a control asserting it. If that control ever fails, the
command list has become a copy and the argument for the script's shape is gone.

**The gate was demonstrated against the real workflow, not only against a mutant.** Appending
`workflow-plan` to `verify.yml` made `bin/verify-repo --check` exit 1 —
`verify.yml:908: job 'workflow-plan' is in CI and unknown to bin/verify-repo` — before its `PLAN`
entry existed. That is the acceptance criterion firing on the first real job added after it was
written, which is better evidence than any planted case.

**Two independent parsers, and PyYAML is the oracle.** The scanner is stdlib-only, because every
python gate in this repo runs on whatever `python3` is on PATH and a runtime dependency on PyYAML
would be a new way for the gate to be absent rather than red. It is strict: any construct it does
not recognise is a parse error, so it cannot silently read less than is there. `--selftest`
cross-checks it against PyYAML when PyYAML is importable, on every job id, step name and `run:` text
— 14 jobs, 72 steps. **The oracle earned its place on the first run**: the scanner kept the trailing
`# v4.2.2` on `uses: actions/checkout@<sha>  # v4.2.2`, where YAML ends a plain scalar at an unquoted
` #`. Harmless there, but it is the class of difference that would have made a `run:` line execute a
shell comment as an argument.

`--selftest` is 10 planted corruptions (all caught) plus 4 controls: the committed workflows parse
and are fully planned, the PyYAML oracle agrees, no scanned matrix is empty (an empty one would make
`--sessions` a silent no-op), and the absorption control above.

**The tenth corruption exists because the first real matrix run failed, and the failure is the most
transferable thing here.** `--only pipeline` died on all seven sessions in nine seconds:
`RUNNER_TEMP: unbound variable`. `RUNNER_TEMP` is provided by the GitHub runner, the `pipeline` job's
Dafny step reads it, and `set -u` does the rest. Running CI's commands verbatim means providing CI's
*environment* too — and the fix is not only to supply it. Supplying variables one crash at a time is
the same shape as discovering red jobs one push at a time, one level down. So the ones with an
honest local equivalent are supplied (`RUNNER_TEMP` → a scratch dir, `GITHUB_WORKSPACE` → the repo,
`GITHUB_ENV`/`GITHUB_PATH`/`GITHUB_OUTPUT`/`GITHUB_STEP_SUMMARY` → scratch files) and **any other
`$GITHUB_*` or `$RUNNER_*` reference is a completeness error**. The mutant plants `$RUNNER_ARCH` in a
step and requires it refused.

### Measured, and one of them changes what the item said

| | |
|---|---|
| jobs | **14** across 3 workflows (13 before `workflow-plan`) |
| repo-wide | **11** — was 10; `bin/` could run 1 of them, now 10 of 11 on a Mac (`oracle-image` needs Linux) |
| `bin/verify-repo --fast` | **4 m 12 s**, 8 jobs, all pass — `bun test` is 177 s of it |
| `bin/verify-repo` (default) | **10 m 20 s**, 10 of 10 jobs pass |
| `bin/verify-repo --sessions` | **16 m 00 s**, **25 of 25 jobs pass**, working tree clean after |
| `--only pipeline` / `--only verify` | **3 m 31 s** (7 sessions) · **3 m 50 s** (8 artefacts) |
| the `coverage` job | **~4 min**, not the ~25 min the item wrote |
| toolchain divergence | none — local dafny 4.11.0, z3 4.16.0, cvc5 1.3.4 are the pins |

The `~25 min` in the item was the unnarrowed `check_equiv_coverage --check`, i.e. the `coverage-round`
job, quoted against `coverage`. Both figures are in `equiv-coverage.yml`'s own comments and the item
took the wrong one, which is the ordinary way a number goes wrong here: not measured freshly and
wrong, but measured correctly for a neighbour.

### What the build found that the item did not: `bin/verify-session` is narrower than CI

Writing the `PLAN` entry for the `pipeline` matrix meant reading its steps, and they do not match
what any `bin/` script runs:

| | steps |
|---|---|
| CI's `pipeline` job, per session | **18** |
| `bin/verify-session`, per artefact | **7** |

`build_report --check`, `check_prose_figures`, `check_generated_css`, `check_finesse_denominator`,
`check_badge_links`, `check_report_shell`, the forecast / opener / wiki-transcription gates and
`check_smt` are in the first list and not the second. That is not a defect in `verify-session` —
its scope is one artefact directory and it says so — but it does mean the per-session last mile had
the same hole as the repo-wide one, one level down, and the item only named the repo-wide half.
`bin/verify-repo --sessions` expands both matrices **from the workflow's own matrix lists** and runs
them, so it is now the only local command that runs everything a push runs.

Note what it inherits by doing that: those two matrix lists are hand-maintained session lists
(`verify.yml:44-51,179-180`), and 「Gating equiv.py coverage」 (2026-08-15) records them as
deliberately still open because they cannot glob. `--sessions` reproduces CI faithfully, which means
it reproduces that staleness too. It does not make the lists worse and it does not fix them; a fix
is still that item's.

### Standing rules this adds

- **A script that stands in for CI must be checked BY CI.** `workflow-plan` exists for the reason
  `dual-backed.yml` and `equiv-coverage.yml` exist: this repo has measured three times what a gate
  nobody runs is worth. A completeness check that only runs when someone remembers to run the tool
  degrades exactly when the tool is most out of date.
- **One escape hatch, not two.** The first draft could excuse a job two ways — a `why=` reason and a
  `linux_only=` flag — and only the second was ever taken, so the first was a capability the
  contract advertised and nothing exercised. They are one named predicate now, evaluated per run,
  which also means a Linux machine runs `oracle-image` instead of excusing it forever.
- **Print every skip.** The summary names each unrun job, each skipped step, each toolchain whose
  local version is not the workflow's pin, and the per-session gates it did not run. A run that
  quietly covered less than it claimed is the failure this tool was written to stop; a tool that
  produced it would be the joke version of itself.

## 表旁邊嗰兩個數 —— marked fragments (2026-08-23)

Closes item 1 of 「兩個仲未有 gate 嘅數」. The cells of the equiv-coverage tables were gated from the
day `check_equiv_coverage.py` existed; the **sentences beside them** were not, and both went wrong,
in the two different ways prose goes wrong.

| | how it failed |
|---|---|
| 「Four of the seven rows sit below the ≥85% gate」 | ordinary **staleness** — read 「Two」 for two whole sessions |
| 「six of the seven sessions lose coverage to the second family」 | never stale, **granularity-ambiguous** — true at `match`, false at `round`, in a paragraph quoting `round` figures |

The second is the harder one and the reason this is not just "recompute it": **re-measuring does not
surface an ambiguity.** A gate that recomputed "six" would agree with the sentence forever while the
sentence went on meaning two different things. The fix has to make the granularity part of the
figure, so it ships as *two* figures — `sf-match` and `sf-round` — that cannot be written as one.

### Why a hook was the wrong shape, and a marker the right one

The item proposed a third `per_table` hook. That cannot work, and finding out why took one reading
of `docs_gate.Table.check`: **a hook is handed `(name, published_columns, arts)` — it never sees the
document.** The counts are not in the table.

The available alternative was a `Prose` spec, which is what CLAUDE.md's per-session sentence already
uses: anchor a paragraph by regex, pull figures out of it, compare. It is the wrong tool here for a
specific reason rather than a general one. **An anchor over editorial prose can be shadowed by an
earlier paragraph carrying the same words, and both sentences have exactly that hazard inside
ROADMAP.md itself** — the dated 2026-08-15 section says 「**The ≥85% acceptance gate P4 declared is
not met by three of six sessions**」 and 「**Five of six sessions lose coverage to the second
family**」. Those are historical records of a six-session corpus and must stay as written. An anchor
loose enough to match the live sentence matches the dead one too, and `paragraph()` takes the FIRST
match — so the gate would have checked the historical paragraph and reported the live one as fine.
This is `check_equiv_coverage.DOCS`'s own documented hazard (CLAUDE.md: the spec matches the first
line carrying the anchor token) arriving from a direction the rule did not cover: not a *mention*
shadowing the sentence, but a *previous version of the sentence*.

So each figure is wrapped in an inline HTML-comment pair and **byte-compared against its renderer**:

```
**The ≥85% acceptance gate this phase set is not met by
<!--KEY-->four of the seven<!--/KEY--> sessions**
```

The example above writes a bare `KEY`, outside the `equiv:` namespace, and both halves of that
are load-bearing. **Writing the real fragment name broke the build in the minute this section was
drafted** — `expected exactly one pair, found 2`. Writing `equiv:KEY` broke it a second time,
after the gate learned to reject any marker in its namespace that no spec claims — because a
marker nobody reads is a figure that looks gated and is not.
That is the third time this repo has walked into the anchor-shadowing hazard *inside the paragraph
describing it* (CLAUDE.md's own coverage-line bullet did it on 2026-08-20 and again on 2026-08-23).
The difference is that this time the rule is enforced rather than written down, so the cost was one
red run instead of a silently disabled gate. Prose warning readers off a token loses to a gate that
counts them.

Four fragments — `gate-count` (README, ROADMAP), `gate-sessions` (README, the named list),
`sf-match` and `sf-round` (ROADMAP, CLAUDE) — rendered by `--render` beside the table blocks. The
comments render invisibly on GitHub, so the published sentence is unchanged prose.

Three properties the marker buys that a parse does not:

- **Exactly one pair per document, or it fails.** Not "at least one". A second copy is precisely
  the shadowing case above, and this turns it from a rule somebody has to remember into a red build.
- **A fragment in a document that does not publish it fails too.** A second copy of a gated figure
  is a second place for it to go stale, so the gate runs over *every* document, not only the ones
  a `FRAGMENTS` entry lists.
- **The editorial prose around it is free.** README says "is missed by", ROADMAP says "is not met
  by"; only the quantified clause is pasted, so a reword costs nothing and a figure cannot be typed.

### What each figure is measured over, stated because both choices could have gone the other way

- **below the gate** reads the **published** `pct` string, not a fresh division. A reader checks the
  sentence against the row above it, so a session printed as 85% counts as 85 even if it divides to
  84.6. Same formatter, one place.
- **loses coverage** compares the **covered COUNT**, not the percentage. `testable` moves between
  modes, so a percentage can fall with a flat numerator — that is not a session losing coverage,
  and the sentence itself cites 07-24's `48 → 48`.

### Measured

| | |
|---|---|
| `--selftest` | **108 corruptions, all caught** (was 68) — 40 of them the fragments |
| new controls | the committed documents carry every fragment they publish; and those fragments **byte-match the committed artefacts** |
| fragment mutants per owned fragment | wrong value · deleted · **appears twice** · closing marker lost · markers swapped |
| the renderer's first output | reproduced all four published values verbatim — the figures were correct today, and now they cannot silently stop being |

**One thing the build had to fix that is not about markers.** `figures()` raises `SystemExit` when an
artefact lacks a mode, which is right for a renderer and wrong for the gate: `_artefact_problems`
has already reported the missing mode, and dying there reports ONE problem where a run should list
all of them. The fragment functions raise `_Incomplete` instead; `_fragment_problems` turns it into a
line and `render_fragments` turns it back into the same `SystemExit` a reader of `--render` needs.
Found by a pre-existing selftest case ("a mode is missing from the artefact") going from rejected to
*crashed*, which is why the count is the thing to watch and not the exit code.

## `x of 760` —— 28 個數,一句都冇錯過 (2026-08-23)

Closes item 2 of 「兩個仲未有 gate 嘅數」. `analysis/stat_sources.py` re-derives every corpus figure
CLAUDE.md publishes about a round's three stat objects; `pipeline/check_stat_sources.py` gates the
sentences; `stat-sources` is the CI job.

**This is the hardest row in the 冇第二份 table and the reason is worth stating plainly: none of
these sentences was wrong.** Each carried an honest caveat — 「measured over the 760 player-rounds of
the first six sessions and has not been re-run at 900」 — which is exactly why nothing ever went red.
A caveat is not a measurement. It is a promise to re-measure later, published in the same typeface
as a result, and it reads to any later hand as a number somebody still stands behind. The other
rows in that table go stale; this one **announces** that it is stale and stays published anyway.
There is no gate shape that catches that except one that re-derives the figure.

### The control is the whole argument

At 900 rounds there is no published number left to disagree with, so a fresh derivation could be
measuring something adjacent and every run would be green. `--selftest` therefore restricts the
derivation to the six sessions the figures were hand-measured on and requires every published
integer back **exactly**:

    183 · 181 · 172 · 257 · 245 · 201 · 7 · 1 · 758 · 11865 · 7510 · 650 · 750 · 760 · 98

Fourteen of the fifteen came back first try. **The fifteenth is the useful one.** 「245 of the 760」
came back 243, and the hand measurement was right where the re-derivation was not: 245 is the count
only when the residual is maximised over **all three** rates. VS and APM alone give 243, and the two
rounds between them are the entire difference. `aggregatestats` is a triple, so a route claiming to
reconstruct it has to reconstruct the triple — the definition was corrected, not the figure.

### What actually moved, and what did not

| | six sessions | seven |
|---|---|---|
| live tick stale | 183 of 760 | **211 of 900** |
| … of them the survivor | 181 | **209** |
| `floor(ft·60/1000)` wrong | 257 | **313** |
| `finaltime_ms/1000` above 1e-4 | 245 | **289** |
| `kills` disagree | 201 | **243** |
| `garbagesent` / `garbagereceived` | 7 and 1 | **9 and 2** |
| faults > non-perfect pieces | 650 of 750 | **770 of 884** |
| pooled faults / non-perfect pieces | 11 865 / 7 510 | **13 964 / 8 772** |
| **every float bound** | — | **byte-identical** |

That last row is the finding. `1.81899e-12`, `2.43096e-16`, `4.16852e-16`, `6.13187e-16`,
`1.51976e-3`, `1.25354e-3` and the VS guard's `0.0565699` are the SAME at six sessions and at seven,
to every digit — the worst-case rounds all sit in the first six. 「The ratios are what to carry
forward, not the numerators」 was written as a hedge and turns out to be exactly true.

### Five published bounds were rounded the wrong way

Every one of those floats is an 「up to X」 statement, and five of the six were published rounded
DOWN — each asserting a **tighter** bound than the data supports:

| measured | published | correct |
|---|---|---|
| 1.81899e-12 | 1.8e-12 | **1.9e-12** |
| 2.43096e-16 | 2.4e-16 | **2.5e-16** |
| 6.13187e-16 | 6.1e-16 | **6.2e-16** |
| 1.51976e-3 | 1.5e-3 | **1.6e-3** |
| 1.25354e-3 | 1.2e-3 | **1.3e-3** |

This is the rule `pipeline/fmt._bound_dp` already states for the reports — an upper bound is the one
figure that must round the other way — applied to CLAUDE.md, which no formatter had ever touched.
`check_stat_sources._bound` ceils at two significant figures and has its own controls, because a
rounding helper that rounds would pass every other case in the file. The corrections are tiny; the
class is 「差距唔夠 0.01」 against a lemma proving 0.015, which this repo has shipped before.

### 17 copies with no home

`183 of 760`, `181`, `172` and `0 of 98` also sat in **seven `extract.py`, seven `extract2.ts` and
three `SCHEMA.md`** — seventeen copies of one comment, all stale at once. Those are not gated;
the numerals are **deleted**, and the comments now point at `analysis/stat_sources.py`. Nobody
maintains a figure in seventeen places, and CLAUDE.md's own rule allows removing a figure as well as
gating one. The one fact worth keeping from them — that no leaderboard entry carries
`aggregatestats`, which is why the match-level rollup stays on the live tick — moved into CLAUDE.md
as a gated fragment, so it went from seventeen ungated copies to one derived one.

### The mechanism, shared

The marked-fragment machinery moved out of `check_equiv_coverage` into `pipeline/docs_gate.py`, so
both gates use one implementation of the marker format, the per-document check and the mutant sweep
— a second caller cannot ship the mechanism with a thinner sweep than the first. Two things were
added while generalising it:

- **A marker in the namespace that no spec claims is an error.** Without that rule
  `fragment_problems` simply never looks at it, so the figure inside reads as gated while nothing
  reads it. Found by typing two — `stat:corpus2` and `stat:corpus3` sat unclaimed in CLAUDE.md and
  the gate said everything agreed. The rule then immediately failed ROADMAP.md's own example, which
  is why the example above writes a bare `KEY` outside any namespace.
- **`Incomplete`** — a fragment whose data is not yet derivable is reported as a line, never as a
  crash. `figures()` exits the process on a missing mode, which is right for a renderer and wrong
  for a gate that should list every problem in one run.

`--selftest` counts: `check_equiv_coverage` 108 → **111**, `check_stat_sources` **141**.


## `rate_records.R` —— 個 producer 都要有 gate,唔係淨係個 consumer (2026-08-23)

**收咗個 roadmap 最後一條「open and unguarded」。** 但真正值錢嗰樣唔係「而家會 run」,係度到嘅
三個錯 —— 全部係啲 figure 有 consumer 有 gate、個 **producer** 冇。

### 個 shape

`analysis/rate_records.R` 係 `QUALIFYING_MS = 60_000` 嘅全部證據。之前:
session list 硬寫、冇 workflow 行、冇 `bin/` script 行,output 手抄入 `pipeline/records.py`
(八個 `R_*` const) 同 CLAUDE.md 十八個 figure。個 guard 淨係一個 session **count**。

而家:`sessions` glob 落 disk,`--json` 寫 `analysis/rate-records.json`(commit 咗),
`records.py` **讀** 佢(八個 const 刪晒),`pipeline/check_rate_records.py` gate 十八個
marked fragment,`rate-records` 係 CI job。個 artefact 帶住佢讀過嘅每個 `facts.json` 嘅 md5
**同埋 script 自己嘅 md5** —— 三條 staleness 路全部會紅:落新 session、data 郁、analysis 郁。
第二條就係 2026-08-16 真係發生過嗰條(rates re-source,corpus 停喺六個 session,VS SD
59.91 → 59.60),而 session-count guard 睇唔到嗰半。

### 三個錯,同點解冇人捉到

1. **「50 s to 70 s」是錯嘅。** 呢句話講「APM 同 VS 兩個 metric,每個 session 嘅紀錄喺 50-70 秒
   任何一個 cut-off 都係同一局」。[50, 72] 係 **VS 一個 metric** 嘅 band;APM 嘅係 **[54, 62]**
   —— 07-24 同 08-14 都會喺 50-70 之間換咗個 APM 紀錄,07-24 換兩次。**點解冇人捉到先係重點**:
   句下面印住嘅證據係 R script section 4,一張 **淨係 VS 嘅表**。個 claim 錯嗰個 metric,
   啱好就係張表冇得顯示嗰個。呢個係 repo 一路捉緊嘅「個 check fire 唔到」再多一個形狀 ——
   唔係 tautology、唔係 vacuous clause,而係 **證據個 scope 窄過佢旁邊句 claim**。
   `rate_records.R` 而家三個 metric 都印,而且每條 band 都係 **算** 出嚟。三個夾埋係 [58, 62],
   60 差唔多喺正中,呢個先係啲數撐得住嘅「唔係 tuned knob」講法。
2. **`generators.py` 個 `QUALIFYING_MS` 上面有 26 行四個 session 嘅數。** 492 player-rounds、
   slope −0.616/−0.697、「both with −0.5 inside the 95% CI」、「the MEAN stays flat (108 → 118)」、
   12 records、p = 6e-08。**CLAUDE.md 自己已經記低咗其中兩條喺七個 session 度係假嘅** ——
   APM 個 −0.5 出咗 CI,VS 個 mean 唔平(p = 0.01)—— 但個 comment 由頭到尾冇人掂。
   source comment fire 唔到,所以刪咗,唔係更新。
3. **CLAUDE.md 仲寫住 約262.6。** 每份 report 都係 **約262.5**;2026-07-26 嗰次 約-floor pass
   就係改呢個。同一份文件喺六百行之後,列 262.6 做嗰次 pass 改走咗嘅**錯處**。
   `check_prose_figures` 只行 session 嘅 report directory,所以唯一仲登住舊值嗰處,
   就係寫住條 rule 嗰份文件。

### 兩樣可以搬去第二度嘅嘢

- **Rounding 有方向,而且係 per claim,唔係 per number。** 撐「rejected」嘅 p 要 **ceil**
  (round 落去等於話個 significance 大過度到);撐「still flat」嘅 p 要 **floor**;攞嚟證
  −0.5 喺 CI **外面** 嘅 interval 要 **闊** 唔可以窄;兩個互相比較嘅 ratio,argument 要佢大嗰個
  floor、要佢細嗰個 ceil。行落去郁咗三個已出街嘅數:8.6e-05 → 8.7e-05、5.3e-05 → 5.4e-05、
  1.11× → 1.12×。(上一個 commit 係「bounds ceil」,呢個係佢嘅一般式。)
- **唔使用 R 落 CI 都 close 到。** 個 artefact 有 fingerprint,所以三條 staleness 路唔使 re-run
  都睇得到;`--rerun` 加多一層 byte-identity,而 **行唔行係睇部機有冇 Rscript,唔係睇邊個
  runner** —— CI 印「Rscript not on PATH — fingerprints only」,本機 `bin/verify-repo` 就真係
  re-derive。同一條命令,兩個誠實結果,弱嗰個會自己出聲。個 emitter round 到六個有效數字
  (published 最多三個,BLAS 之間差 ~1e-15),byte-identity 先量得到個 analysis 而唔係部機。

### 仲喺度嘅

`bin/verify-repo --check` 一加咗個 job 就即刻紅(「job 'rate-records' is in CI and unknown to
bin/verify-repo」),即係上個 commit 起嗰個 derive-don't-copy 性質係真嘅。16 個 job 喇。

## `29-34%` —— 一個數,錯足七份 byte-identity gated 嘅 artefact (2026-08-24)

捐窿 metric 有三條 band 冇人 re-derive:donation 2.1-3.3%、shipped-minus-re-opening
28.9-36.8%、`cavity ≥ 1` composite 74.6-77.0%。開工前以為淨係「攞返個 renderer 出嚟」,
埋到去先發現個窿深好多。

### 個窿

`emit-opener-facts.ts` 兩個 comment、`openers.test.ts` 一個 comment,加埋七份
`sessions/*/sim/opener-facts.json` 嘅 `means` prose,全部寫住個 predicate 拆走 re-opening
clause 之後「fires on 29-34%」。**真數係 28.93-36.84%,兩頭都錯,個天花板差近三個 point。**

要緊嘅唔係個數錯,係**佢錯得幾靜**:嗰七份 artefact 係 byte-identity gated 嘅,重新 emit 一次
會一個 byte 都唔差咁噴返同一句錯嘢出嚟,所以 repo 入面**每一個 gate 都同意佢**。
Byte-identity 證嘅係「冇變過」,唔係「啱」;一個人手打嘅數擺喺 byte-identity gate 入面
係釘死咗,唔係查過。

### 兩個修法,第二個先係可以搬走嘅嗰個

1. 三條 band 由 `pipeline/check_donation_bands.py` render,CLAUDE.md 嗰幾句用 marked
   fragment byte-compare。
2. **一份 per-session artefact 唔可以再寫 corpus band。** 佢睇唔到第二個 session,所以寫落去
   嗰個 band 係佢冇辦法 check 嘅一句話 —— 呢個就係點解一句嘢可以同時錯足七份檔。而家
   `donation.ablation` 淨係擺自己嗰個 session 嘅 counts 同 rate,`means` 都改成講自己嗰個數,
   仲寫明「呢個係本 session 嘅,唔係 corpus 嘅」。

### Ablation 係 predicate 嘅 parameter,唔係 copy

`DONATION_ABLATIONS` 拆一條 clause、其餘照行 shipped 嗰條 code path。Emitter 見到
`shipped` ablation 同 shipped path 唔同就 throw。抄一份出嚟寫嘅 ablation 寫嗰日會啱,
之後 predicate 一改就永世答緊舊問題。

### 第三個錯:band 嘅 rounding direction

Shipped band publish 咗做 2.1-3.3%,但個地板係 **2.08** —— band 嘅低位要 floor、高位要 ceil,
唔係就個 band 包唔住自己 range 到嘅嘢(2.1 剔走咗 07-28)。而家三條 band 全部報兩個位,
同佢自己條 series 一樣精度,連個決定都唔使做。同一個 rounding 亦係「74.6-77.0%」四個 session
都冇郁過嘅原因:08-14 嘅 77.04 同 08-09 嘅 76.99 淨係喺一個小數位度打和。

### 點解呢次 recompute 係啱,repertoire ranges 嗰次唔係

上面 2026-08-19 嗰粒否決咗「整個 gate recompute 啲 band」,理由係七個 session 入面五條
band 郁咗三條,個 gate 平時就係紅嘅,而**平時紅嘅 gate 唔係 gate**。個反對從來唔係反對
recompute,係當時紅代表「再度過一次」。有咗 `--render`,band 郁咗嘅成本係 paste 一次 ——
呢個就係 repo 對任何有 renderer 嘅數嘅企硬規矩。

### 順手清咗嘅,同刻意唔清嘅

`dualEngineCheck` 個 comment 入面六個 session 嘅數(39 caves / 103 donations / 4035 scored /
1719 comparable / 16 of 16 / 9 of 43)第七個 session 落地嗰日就錯咗,而佢自己上面寫住
「every figure in this block is the sum over the six committed sim/opener-facts.json, not a
remembered one」。**冇 refresh,係刪咗** —— 論點留低,數叫人自己 roll up。同樣處理 STMB
嗰句「1 in 760 player-rounds」。

**仲未清嘅,filed here:**

- `emit-opener-facts.ts:219`、`:224` 嘅 `0 of 4326`,同 `:867` 嘅 `0 of 522 / 0 of 431` ——
  同一批六個 session 嘅數,冇度過就唔亂改。
- ~~CLAUDE.md 第二個引擎嗰節成家人(11/58、23/23、2019/2019、96.3%、1933/1944、0.9943、
  1146/2019、43.2%、split table 全部)。**今日查過,七個 session 之下全部啱**,所以唔急,
  但一個都冇 gate。全部 derivable from `donation.dual_engine`,除咗「median 12 cells」。
  下一粒就係佢。~~ **搞掂咗(2026-08-24)** —— 見下面 `check_dual_engine` 嗰節。
  「median 12 cells」原本真係 derive 唔到,所以 emitter 加咗 `board_diff_hist`;
  順帶連「27 locks against 81」都 emit 埋(`prefix_locks`),而嗰個 81 係錯嘅。

## 第二個引擎 —— 十七個啱嘅數,冇一個有 gate (2026-08-24)

上面嗰粒 file 落嚟嘅時候寫住「今日查過全部啱,所以唔急」。**「啱」正正就係一個冇 gate 嘅數
嘅正常狀態** —— 呢一節自己已經睇住兩份 copy stale 過:`emit-opener-facts.ts` 入面五個
session 嗰份撐咗第六個 session 兩日;換佢嗰份六個 session 嘅,**上面寫住「not a remembered
one」**,第七個 session 落地嗰日就錯,錯足五日。所以呢粒唔係「唔急」,係「未紅過」。

### 兩個數本身 derive 唔到,所以 emitter 要改

- `prefix_locks`(每個 session 兩條 prefix 嘅總長 + 局數)—— corpus mean 要 roll up,唔可以
  攞七個 session 嘅 mean 再平均。
- `board_diff_hist`(兩個 engine 塊板差幾多格,只 bin 差異 > 0 嗰啲)—— **median 唔會 roll
  up**,所以出 histogram 唔出 median。順手拆咗個 early exit:原本數到第一格唔同就收工,
  而「差幾遠」先係話到「啲 drift 係幾行垃圾,唔係另一場波」嗰個數。

七份 artefact 重新 emit,其餘部分 byte-identical。

### 個錯:`27 locks against 81`

真數 **26.2 同 80.4**。Hand-port 嗰個向上冚(冇殺傷力嘅方向),oracle 嗰個都向上冚
(**擦鞋嘅方向**)—— 個 gap 睇落大過真實。**呢條 branch 第四個同一個方向嘅錯**,前面三個係
shipped band 個地板、`sd_ratio`、同個 cut-off band。

Rounding 方向係跟 **claim**,唔係跟個數:短嗰條 ceil、長嗰條 floor,所以「26.3 against 80.3」
喺最益短嗰條、最蝕長嗰條嘅讀法下都仲企得住。`--selftest` 會攞每個有方向嘅數用相反規則
re-render 再夾埋印出嚟,所以**呢個 corpus 分唔到方向嗰個數會被點名**,唔會靜靜當有 check。
今次五個全部分得到。

### Gate 唔淨係查啲位數,查埋個 shape

`_invariants` 十條,其中三條係論點本身:

- **`both_no` 一定要壓倒性咁多數**(`_MIN_BOTH_NO_SHARE = 0.99`,係 `openers.test.ts` 已經
  assert 嘅 bound,唔係今日度到嗰個 0.9943 —— set 做今日個 measurement 嘅 guard 係
  measurement 嘅 copy)。呢句一唔啱,「個 overall rate 係負對負」就唔再係真,而個 section
  仲印緊個 rate。
- **hand-port 一定要係短嗰條 prefix**,唔係嘅話 coverage 嗰句講緊第二個 engine。
- **個 board split 一定要係 partition**(兩邊 positives 加返等於總數,agreements 同樣),
  唔係嘅話「個分歧係塊板」係企喺一個冇人講過嘅 subset 上面。

另外 `roll_up` 會 assert `donation.dual_engine == stmb_cave.dual_engine` —— 讀其中一份當另一份
publish 係睇唔到嘅,只要佢哋仲一樣。

### 一個 loader,兩個 gate

`check_donation_bands.opener_artefacts` 而家兩邊共用。兩個 gate 各自 glob `sessions/*` 嘅話,
第一次有 session directory 生咗個 exception 就會唔同步 —— 而**讀少咗 session 嗰個會靜靜咁綠**。

18 個 job,15 個 repo-wide。


## 條 rounding rule邊個守住 —— 一個 quantizer,六份 copy (2026-08-24)

2026-08-19 file 落嚟嗰粒:「For every rendered rate, assert that some corpus value distinguishes
floor from round, and flag the ones where none does.」開工先發現個 item 低估咗個規模。

### 做唔到,因為條 rule 有六份 copy

`fmt.r1`/`r2`、`generators._one_dp`/`_two_dp`、`intense_round._r1`/`_r2` 三對一模一樣嘅
`x // 100 / 10`;三份逐個字一樣嘅 `_pct`;`build_round_table.ratio`/`pct`;
`opener_section._share`。**一條規則住喺六個地方就有六個 site,而佢哋一致與否冇嘢守住** ——
「呢個 site 條規則有冇數撐住」呢句嘢根本問唔出。

所以先合埋:`fmt.quant`(x1000 整數)、`quantf`(float,弱啲)、`permille`、`mean_x1000`,
**rule 係參數**。同 `DONATION_ABLATIONS` 一樣嘅道理:抄一份出嚟嘅 alternative 唔係呢段 code 嘅
alternative。`check_rounding` 重播嗰陣行返同一個 helper,唔係自己寫多次。

七份 artefact、七份 report、七份 ledger 合埋之後 **全部 byte-identical** —— 呢個就係 control。

### 結果

**11 554 個 quantized figure、21 對 (site, helper)**:15 個 corpus 分得開,6 個至少有一對規則
分唔開。四個 `_pct` 兩個方向都靠信,而且係**結構性**咁靠信:餵入去嘅 per-mille 已經 floor 咗,
第二次 quantize 精確,條規則永遠行使唔到。`records._dp1` 分得開 floor/ceil(14 個 call),
分唔開 floor/round(0 個)—— 所以報 ok 嘅條件係**每一個** alternative 都分得開,唔係其中一個。

### 個 scanner 自己中咗同一個窿

條 reducer pattern 本來係 `//\s*\d`,讀落似「integer division」但唔係:`_share` 用
`num * 1000 // den` floor,除嘅係一個**名**。個 scan 報咗嗰個 module 乾淨,而成個 約 convention
靠住嗰個 floor 完全冇睇過。而家淨一個 `//`,over-report,每個 index 減半同毫秒轉換都要入
`EXCUSED` 連理由。

`EXCUSED` 用**函數名**做 key 唔用 substring —— 一個 substring excuse 會靜靜咁擴大。而且
**一條配唔到嘢嘅 excuse 都係 failure**:一份開始講大話嘅 list 同一份冇講大話嘅睇落一樣。

### 兩個自己整出嚟嘅 bug,都係同一類

- 個 summary 用 site 做 key,但 `build_round_table.ratio` quantize 兩次(per-mille + quant),
  同一個 site 名 —— 第二次冚咗第一次,報 7 954 而 trace 有 11 554,**靜靜跌咗 3 600 個
  call**,而個數字讀落完全正常。而家 key 係 (site, helper)。
- Fragment mutant 嗰行用咗**累積**嘅 `ok` flag,所以早啲有 case 炒咗就會賴落 mutant 度。同一個
  bug 上個禮拜喺 `check_donation_bands` 出過一次。

### 佢做唔到嘅嘢

分唔到一條**宣告咗嘅方向啱唔啱**。「27 locks against 81」有規則、一致地 applied、方向錯。呢個
gate 報邊啲 site 有數撐住、邊啲靠信;揀方向仍然係人手判斷。

19 個 job,16 個 repo-wide。


## `rate-records.json` 嘅 byte-identity 靜靜咁停咗檢查 (2026-08-25)

**唔係呢條 branch 整出嚟嘅,亦都唔會令 CI 紅 —— 呢兩樣加埋先係個問題。**

`bin/verify-repo --fast` 本地行 `rate-records` 紅咗:重新行一次 `analysis/rate_records.R`
出唔返 committed 嗰份 `analysis/rate-records.json`。內容**一個 field 都冇差**(逐個 key 比較過),
差嘅係 **array 嘅排版** —— committed 嗰份每個 element 一行,重生嗰份 short array 打橫擺。

```
<   "sessions": [
<     "2026-07-22",
...
>   "sessions": ["2026-07-22", "2026-07-24", ...],
```

`toJSON(..., pretty = 2)` 喺唔同 jsonlite 版本之下排法唔同。呢度係 jsonlite 2.0.0 / R 4.6.1;
2026-08-23 我喺同一部機生嗰份係打橫嘅,而家 committed 嗰份係打直 —— 即係第八個 session 落地
嗰陣(PR #21)係喺**另一個環境**重生嘅。

### 點解冇人見到

`check_rate_records --rerun` 個 byte-identity check **淨係喺 Rscript 裝咗先行**。CI 冇 R,所以
CI 一路淨係行 fingerprint(session list、facts.json md5、script md5)—— 嗰三條路照樣捉到「落多個
session」同「data 郁咗」,但捉唔到「份 artefact 同個 script 而家出唔返同一份」。

**所以呢個 gate 最強嗰半,喺冇人留意之下停咗喺一個冇人行嘅地方。** 呢個係
CLAUDE.md「manual-only gate fails silently」嗰一類,不過換咗個樣:唔係冇人行,係**行嘅人同
唔行嘅人分開咗**,而行嗰個(本地)紅咗都唔會擋 push。

### 唔喺呢條 branch 修,理由

用我部機重生一次會令 bytes 反返轉頭,即係下次另一個環境重生又紅一次 —— **嗰個係搬窿唔係補窿**。
真正嘅修法二選一,兩個都係另一件事:

1. 個 writer 出一份**同版本無關**嘅 canonical JSON(自己 format,唔靠 jsonlite 個 pretty),或者
2. 有 Rscript 嗰陣比較 **parsed content** 而唔係 bytes,而 bytes 嗰層改由一個 canonical writer 保證。

第 2 個聽落弱啲,但其實係啱嘅分工:byte-identity 想守嘅係「份 artefact 同個 script 一致」,
唔係「你部機部 jsonlite 同我嗰部一樣」。

## 第九個 session：一個寫低咗先落地嘅 prediction，miss 咗 (2026-09-03)

2026-09-03 落地(6 場、46 局、pinglamb 5:1)。**呢個 session 值得寫低嘅唔係佢自己嘅數，係佢
證偽咗一個之前寫死咗嘅 corpus claim** —— 而個 claim 之所以證偽得到，正正因為佢當初係寫成
一個 out-of-sample prediction，唔係一個 fit。

### 1. 個 shortfall ordering 唔再係 perfect

CLAUDE.md 之前寫:「Subtract it from the session's APP gap and the remainder — the shortfall —
rank-orders the attack difference **perfectly** across all eight sessions」，仲寫明「the eighth
arriving in its slot is the first evidence that the ordering is a property of the data」。

09-03 個 shortfall 係 4.79 pp，夾喺 08-14 嘅 4.61(−206 行)同 08-19 嘅 6.89(−236 行)之間，
所以個 ordering 預測佢個 attack difference 要落喺 −206 同 −236 之間。實際量到:**−120** ——
喺個 band 之外，落咗喺 shortfall 大約 3 應該去嘅位。九個點入面排錯兩格。

- Spearman ρ 由 1.000(八個 session)跌到 **0.950**(九個)，exact permutation p = 0.0002。
- **即係話個關係企得住，「perfect」呢個字企唔住。** 條路照樣有用，shortfall 照樣預測得好過
  surplus 自己，但「rank-orders perfectly」係八個點嘅性質，唔係啲數嘅性質。
- **唔好用 re-fit 嚟修佢。** 佢係一個 rank-ordering，唔係一條 curve，冇 coefficient 讀。

呢個係呢個 repo 第一次有一個**寫低咗、跟住先有新數據嚟考**嘅 corpus claim 真係俾人考到。
值得記住嘅係當初點解寫得成:因為嗰段特登寫明咗「08-25 is the first point added since the
ordering was written, so it is a prediction rather than a fit」—— 有咗嗰句，第九個點先至有嘢
可以 miss。冇嗰句嘅話，今次就會變成靜靜咁加多一格入個 table。

### 2. 個 pooled AUC table 嘅 p 值，唔係佢自己講嗰個 test 出嘅

個 table 有一句係特登加落去嘅:「**The test is the two-sided exact binomial sign test over
decided pairs** — named here because the previous revision of this table published p's that
nothing in the repo could re-derive」。

重新量嗰陣發現:**啲 AUC 逐個 session 完全對得返(九個 session、十六條 column，一個唔差)，
但啲 p 值對唔返嗰個 test。** 八個 session 嘅數據之下:

| | published | 個 test 實際出 |
|---|---|---|
| COMBO | 0.000316 | 0.00037 |
| TST | 0.000208 | 0.00025 |
| KPP | 0.0097 | 0.011 |
| PC | 0.473 | 0.54 |

四個都係 published 細過實際，即係方向一致，唔似打錯字。用 `binom.test`(R)同一個獨立嘅 exact
implementation 對過，兩邊逐個位一樣。冇一個 verdict 郁過，冇一個 AUC 郁過 —— 但**「呢個數係
邊個 test 出嘅」呢一行，要對得住旁邊嗰個數**，唔係就同佢想修嗰個問題一模一樣。九個 session
嘅版本兩欄一齊重新量過。

**呢個係 CLAUDE.md 講嘅 冇第二份 class 最尷尬嗰個變種:唔係冇人講個 test 係乜，係講咗，
但講嘅同做嘅唔同。** 一句「我用嘅係 X test」讀落好似一個 gate，其實佢係一句 prose，同一份
prose 一樣冇嘢守住。

### 3. 三個「從來冇發生過」變咗「未發生過」

- **TKI-3**:「yachi 係唯一一個會開 TKI-3 嘅人(pinglamb 每個 session 都係 0)」—— 八個 session
  之後，09-03 有 pinglamb 一塊板 exact match 到 TKI-3，而且 outcome column 對得返
  (`matched_and_delivered` 1/1)。**個 ordinal claim(yachi 開得多過 pinglamb)九個 session 都企得住
  (10 對 1)**，跌嘅係入面嗰個 absolute。跟 `DT_ORDER_IN_OPENER` 嘅做法，用
  `TKI3_OFF_REPERTOIRE` 一個 named list 收起佢，唔用 `<= 1` bound。
- **STMB cave 第五個 in-opener exception**:08-25 嗰個坐喺 prefix boundary 上面(lock 18 / verified
  to 18)，當時寫低咗「if a fifth exception also lands at its boundary, the two facts together are
  a reason to suspect the edge」。09-03 呢個都係 lock 18，但 verified to **45** —— 即係
  **答咗嗰條題，答案係唔使懷疑條邊**。08-25 嗰個維持一個孤例。呢個係「寫低個 follow-up 條件」
  真係派到用場嘅一次。
- **個 cave claim 本身冇跌**:五個 exception 全部 `minDepth` 1，全 corpus 仍然得一個真 cave，
  而佢唔喺 opener 入面。

### 4. 全 corpus 逐局計最脆嗰個數

09-03 個 won-gap(+7.66%)嘅 `check_loo` rel 係 **0.622**，係第二大嗰局嘅 **2.57 倍** ——
兩樣都係 corpus 之最。m3r6 係嗰晚最長(約 210 秒)兼清行最多(198 行)嗰局，所以佢一局嘅
pooled 粒數重過任何一局；46 局係九個 session 入面最少，兩樣夾埋就係咁。抽走佢之後
won-gap 剩 +2.89% 對 lost-gap +3.88%，所以呢個 session 係入「roughly level」嗰組，唔係
08-14 嗰種 mirror。已經入咗 `ANNOTATED`。

### 未做嘅

個 pooled AUC table 仍然係 冇第二份 —— 今次係人手量、人手核(兩個 implementation 夾過)，
但依然冇 committed artefact re-derive 佢。第 2 點嘅教訓話俾我哋聽，**「份 prose 講明用邊個
test」唔等於個 test 有人行過**。想真係關咗呢個窿，要嘅係一個好似 `check_rate_records` 咁嘅
renderer + gate，唔係再寫多一句。

## 中盤手法：階段のドネイト 收咗，アンカーセット 未收 —— open (2026-10-19)

階段のドネイト（`template/kaidansetup.php`）係第九個中盤手法頁，冇郁任何 shared 規則檔(matcher、planner、gate、renderer)；郁咗嘅 shared 檔係 `technique-profile.ts` 嘅
docstring(所有 technique artefact 嘅 md5 行跟住郁)、社畜トレイン 嘅 `other_windows` 同新嘅 shared 測試 helper
`technique-donation-checks.ts`(由 `parapet.test.ts` 搬出嚟)(見 CLAUDE.md
「### 階段のドネイト」)。同一轉睇埋 アンカーセット（`template/anchorset.php`，2021-01-27 版），**決定唔做頁、唔出
artefact**，記低喺度做 open item，理由全部係量出嚟嘅：

1. **佢唔係 T-spin 手法。** shiwehi 個定義係打完 TST 之後保住 B2B 轉去 72積み；アンカーセット 嗰一下(一粒 J 或者 L
   落位)本身冇 spin(pattern 3 嗰粒 t 唔係：量過，得一個角)。頁面嘅 spin 圖係前後嘅 T-spin，唔係アンカーセット 嗰粒：
   「TSM→平積み」畫咗一下 T-spin mini，「DTパフェ／新DTパフェからのアンカーセット」畫咗 DT 之後階段のドネイト 嗰下 TSD。harddrop 將佢歸入 `Category:Tetris techniques`(「a mid-game upstacking technique … ignore an
   overhang by making a Tetris near it. Use L or J mino as an "anchor"」)。件事係一粒 J(或者 L)落位，而
   `technique-facts.ts` 每一個 opportunity loop 數嘅都係 T-spin。
2. **冇一個長方形可以對。** 以 J 嘅格做 anchor，量 shiwehi 基本形、S 屋頂形、harddrop generic J 同 harddrop 兩個
   TST 殘留形，唯一一個最大 agreement box 係 J 嘅 −3..2 行、0..1 欄 —— 即係個窿同 anchor 本身，冇埋個 overhang
   嘅洞。J 頂旁邊、overhang 上面嗰格，喺 shiwehi #1 同 harddrop #1 係空，喺 shiwehi #6、harddrop #10、#12 係滿，所以
   任何同時包到 J 同個洞嘅長方形入面都有一格唔一致。
3. **將來要對，要兩個 shared 改動，每一個都郁晒所有 technique artefact 嘅 md5 行：** (a) 新 `anchor: 'lock_cells'`
   (J 照畫、L 係佢反轉)：每粒過咗重組核對嘅 J/L lock 都係 opportunity，用一個 opt-in 嘅
   `digestSession(…, {lockPieces})` 收，等 `tspins` 同 `check.by_session` 保持 byte-identical，再加一個獨立嘅
   `classifyLocks`；(b) 唔係長方形嘅窗口(明列嘅格)，`windowMatch` 同 `window_fires` 兩邊都要改，agreement 亦要改成
   對一個 cell set。現成嘅 `wellPayoff` 可以照用做 Tetris payoff(個窿格喺 J 隻腳上面)；gate 嘅 (d') 要一個 opt-in，
   接受由 anchor 托住、唔係通到底嘅窿。harddrop 仲畫咗一個 L 形(企、窿、洞：個窿喺 anchor 隻腳上面)，J 嘅窗口對唔到，
   會係另一個網站嘅第二個 variant。改用 Tetris 做件事(anchor 喺 I 度)一樣要非 spin 嘅 opportunity，而且淨返兩格唔係
   消行 entail 嘅。
4. **淨轉錄唔出頁，唔建議。** 要喺 `technique_transcription.py`(零 variant)、`technique_page.py`(冇 facts 冇 demos)
   同 `bin/build-docs` 加 default-preserving 嘅分支，換一版寫住「冇對」嘅頁。階段のドネイト 頁已經畫咗 アンカーセット
   嗰幅(`dt.anchor`)，亦已經 pin 咗 harddrop 嘅 Anchor_Set 頁(oldid、MediaWiki sha1、我哋嘅 sha256 同 bytes，
   `check_wikitext_sources` 每星期重讀)，下一轉由一個 pin 好嘅來源開始。

shiwehi 嘅 anchorset.php 抓過一次(raw HTML，TLS verification on)，冇 commit，冇入任何 gate。第 1、2 點嘅量度(角數、agreement box、邊幾幅一致)係 2026-10-19 一個冇 commit 嘅 scratch probe 量嘅 —— 冇嘢 re-derive 佢哋，下一轉要用 gate 自己嘅 `window_fires` 重量，唔好照抄。

## 第十七個 session：兩邊各剃一次光頭，排序又分得開 (2026-10-12)

2026-10-12(**8 場、55 局,pinglamb 5 比 3,局數 30 比 25**),日期同到達次序都係第十七。

1. **兩邊各有一場 5 比 0**(m1 pinglamb、m3 yachi),係 09-18、10-03 之後第三晚有齊兩邊剃光頭;
   冇一場打到第九局,之前得 09-11 係咁。yachi 喺 m2-m3 連贏 9 局 [G013]。C010:頭三場 10 比 7、
   m4-m6 7 比 15、尾兩場 8 比 8 —— 成晚嘅差距全部喺中間三場。
2. **per-match APP 排序分得開** [C007]:yachi 三場贏嘅 gap 全部細過 5%,pinglamb 五場贏嘅全部大過
   11%(個 cut 喺 +4.54 同 +11.97 之間)。1/C(8,3) = **1 in 56**,屬於中間嗰級(09-17 嘅 1 in 21 同
   08-19、08-25 嘅 1 in 120 / 126 之間),個 count 變 5 of 17。m3 yachi 每粒攻擊高過 pinglamb 超過
   38% [C020],係全 corpus 最大嘅一場 yachi 領先。攻擊總數多嗰個贏晒八場 [C019]。
3. **regime**:won-gap +7.14、lost-gap +15.44 [C002],比率 0.46 —— 「天花板貼、地板分開」嗰類,
   同 07-22、08-19、08-25 一齊。兩個數 leave-one-out 都企得穩(rel 0.318 同 0.156)。
4. **volume route**:yachi 多咗 468 粒(+9.92% [C009])、少咗 102 行攻擊(−3.15% [C005]),
   shortfall 3.58,喺 07-24 嘅 2.66 同 08-25 嘅 3.82 中間;兩條軸都落返喺個位上面。
5. **equiv coverage**:79% → 68%(15/19 → 13/19),唔係 exempt,跌嘅係 C007 同 C020 ——
   per-match claim,同 09-17、10-03 一樣係機制預咗嘅形狀。
6. **C-Spin 嗰個「零」破咗**:十六個 session 冇一個乾淨嘅 first bag 喺 C-Spin 頁 4 格之內,今次
   pinglamb `replay-2026-10-12-07.ttrm` 第 0 局有一個 —— 但係撞嘅係 `isCSpin` 用 substring 撈埋嘅
   「SDPC-Spin」頁,塊板離 SE Cannon 2 先 2 格,而嗰局冇 Triple,所以唔係 C-Spin。已經寫成
   `openers.test.ts` 入面一個得一個 entry 嘅 named list。
7. **rate records**:PPS 嘅 mean 唔再平(p 0.049,啱啱過線),而 qualifying 嘅 cut-off band 由
   [59, 61] 收窄到 [59, 60] —— 10-12 嘅 APM 紀錄(yachi m7r8,60.7 秒)令 61 秒 cut-off 唔得。
   `records._dp1` 第五次轉類別,又返去 enforced。

## 第十六個 session：加粒數真係買得返，但係仲係輸 (2026-10-09)

2026-10-09(**12 場、102 局,pinglamb 7 比 5,局數 53 比 49**),場數同局數都係全 corpus 第四,
淨係細過 09-19、10-03 同 09-18。以局數比率計係第二咁接近嘅一晚(51.96%),淨係 09-10 嗰晚和波更接近。

1. **12 場入面 7 場打到第九局** [G016],之前冇一晚多過 4 場。C010:打完八場係 4 比 4、局數
   33 比 34,成個系列嘅差距全部喺 m9-m11 —— 同 09-03 一樣「差距嚟得遲」。
2. **shortfall 表多咗一個新嘅底**:yachi 多咗 1064 粒(+12.64%,兩個量度都係全 corpus 最大),
   買返 12.64 pp 對住 11.52 pp 嘅缺口,shortfall −1.12,係 07-22 之後第一個負數。攻擊總數
   yachi 反超 58 行(+1.00%),但呢個數嘅大細係 m7r8 一局話事(抽走佢剩 +23 行),正負號就企得穩。
   兩條軸都啱啱落格,rate 軸 ρ 0.9964 → 0.9970,依然得一對排錯;raw 軸 0.8321 → 0.8618,排錯
   對數冇變(16)—— 一個喺排序尾嘅點兩條軸都會順,所以呢個唔係 raw 軸嘅證據。
3. **per-match APP 排序分唔開**(1/C(12,5) = 1 in 792),冇 mint C007,個 count 停喺 4 of 16。
   pinglamb 十二場 APP 都高過 yachi [C023];決定場數嘅係攻擊總數 —— 攻擊多嗰個贏咗 12 場入面
   10 場 [C024]。
4. **equiv coverage**:83% → 74%(19/23 → 17/23),唔係 exempt,跌嘅唔係 C007 而係 C024 同 C025
   (m7r8 一局嘅攻擊)。08-14 嘅 C019/C020 早就係 per-match 而唔係 C007,所以呢個唔係新發現,
   係再一次證實 09-17 嗰段講嘅:機制講嘅係 claim 嘅形狀(冇 generated family 包到),唔係某一個 id。
5. **pooled AUC 表**(仍然係人手量):PC 同 COMBO 抽走任何一晚都企得住(COMBO 抽走 09-18 係
   0.049,得一個千分之一);KPP 抽走 09-19 同 10-03 兩晚就返過條線(0.062)。
6. **DT 先嘅開局 29 個,全部係 yachi 同一個樣式**,令 openers.test.ts 嘅窗口比率由約 22 倍跌到
   約 14 倍,低過條 test 嘅 20 倍。條 bound 冇郁;要決定嘅係條 assertion 想講乜。
7. **全 corpus 第二個真正嘅 STMB cave**(pinglamb,10-09-01 第 5 局,中盤),之前一直得一個。

## 第十五個 session：最有力嘅一次分得開 (2026-10-03)

2026-10-03(**20 場、146 局,pinglamb 14 比 6,局數 82 比 64**)係全 corpus 第二大嘅一晚,淨係
細過 09-19 嘅 150 局。佢第一次出街嗰陣淨係用咗最後五個 replay(5 場、36 局),而家用齊二十個
重做;嗰個版本嘅數字全部作廢。

1. **per-match APP 排序分得開,mint C007,1/C(20,6) = 1 in 38 760** —— 全 corpus 最有力嘅一次,
   比 09-18(1 in 31 824)同 09-19(1 in 15 504)兩晚都分唔開嘅更有力。個 count 變 4 of 15。
   C031:APP 高嗰個贏咗 20 場入面 19 場,例外係 m12。
2. **shortfall 表**:4.86 pp,喺 09-03 同 09-18 中間;rate 軸啱啱落格(−4.53%),ρ 0.9956 →
   0.9964,依然得一對排錯;raw 軸因為 −395 行而多五對(11 → 16),ρ 0.8321。
3. **兩個 regime gap 都細**(+4.70 / +5.83),入「兩邊都爭得唔多」嗰一類,冇一個數要 check_loo
   annotation(最高 `rel` 0.158)。
4. **equiv coverage**:87% → 83%,同 09-17 一樣喺 second family 之下跌咗 C007,所以唔係 exempt。
5. **pooled AUC 表**(仍然係人手量):KPP 抽走任何一晚都企得住,但 09-19 同 10-03 一齊抽走就返過條線(校正後 0.056);PC 抽走 09-19 一晚就返過條線
   (校正後 0.051),COMBO 抽走 09-18 都係(0.056)。
6. **DT 先嘅開局**:yachi 一晚 18 個,其中 17 個係同一個 lock 樣式,即係一個佢嗰晚重複打嘅開局。

## 第十三個 session：一晚夠大，照出一條度錯咗嘅軸 (2026-09-19)

2026-09-19 落地(**20 場、150 局、pinglamb 15 比 5**)。呢晚係全 corpus 最大嘅一晚 —— 局數係
之前最大嗰晚(08-14 嘅 84)嘅 1.79 倍、最細嗰晚(09-03 嘅 46)嘅 3.26 倍,一晚就佔咗歷來所有
局數嘅 17%,而 corpus 由 734 局去到 884 局。

**個比數係最唔緊要嗰部分。** 91 比 59 即係 60.67% 嘅局,喺 corpus 排**第三**(09-11 62.75%、
09-17 61.22%);場數 75.00% 同 07-28 並列**第四**(08-09 100%、09-11 85.71%、09-03 83.33%),
即係兩個量度都唔係最一面倒,而且兩個都唔係差少少。

(呢兩個位第一稿寫咗「第二」同「第三」——兩個都係憑印象寫,冇對返隔籬張表。呢個正正係
CLAUDE.md 自己講嘅第八類 冇第二份:一個 count 擺喺一份自己已經有齊數據嘅文件入面,睇落似
係喺總結佢,其實冇人對過。改法唔係改個數字,係每次都由表度數返。)C002 兩個
regime gap 都返返自己嗰欄嘅中間(第十同第七,第七即中位數),即係 09-17 嗰個「兩邊一齊大」
**冇重複到**,佢照舊係一個 instance。

### 1. 個 shortfall ordering 個 y 軸一直係「條數」,唔係「比率」

CLAUDE.md 有一張表,用 shortfall(個窿減返粒數盈餘買到嘅,單位係百分點)去排「攻擊差幾多」。
**個 x 軸係比率,個 y 軸一直係 raw lines —— 一個會跟住 session 長短一齊大嘅數。**

十二個 session 全部喺 46 到 84 局之間,差唔夠 1.8 倍,所以兩個讀法排出嚟一模一樣,冇人分得開。
今晚 150 局就分得開:

| y 軸 | ρ@12 | ρ@13 | discordant pairs @ 9/10/11/12/13 |
|---|---|---|---|
| raw lines | 0.9720 | **0.9231** | 2 · 2 · 2 · 3 · **7** |
| % of pinglamb's attack | 0.9930 | **0.9945** | 0 · 0 · 0 · 1 · **1** |

用條數排,今晚應該落 −120 同 −236 之間,實際 −476,一次多咗四對排錯;用比率排,應該落 −4.38%
同 −6.13% 之間,實際 −5.36%,啱啱好落格。Exact permutation p(13! 全枚舉,subset DP)分別係
**2.4e-05** 同 **4.2e-09**。

**四樣嘢要分清楚,因為好易寫成「再 fit 過」:**

1. 呢個係**單位改正**,唔係 re-fit。x 軸係兩個 rate 嘅比,y 軸就一定要係 rate;而嗰個百分比
   **本來就已經寫喺每個 raw 數字隔籬**,同一段文入面。
2. **佢喺舊數據上面本來就已經好過。** 比率嗰個版本喺九、十、十一個 session 之下係**零個**
   discordant pair,而條數嗰個已經有兩對。即係話呢個改進唔係今晚買返嚟嘅,今晚淨係令佢大到
   睇得出。
3. **09-03 從來冇 miss 過個位 —— miss 嘅係個軸。** 呢份文件四個版本一直寫住「the perfect
   ordering is broken」同「one session out of place」,而佢點名嗰個 session 就係 corpus 最短
   嗰個(46 局),佢個 raw attack difference 細係因為佢短。喺比率軸上面佢啱啱好落返自己個位,
   即係話個 ordering 去到十一個 session 都仲係完美嘅。呢個更正係**喺原地劃走**,唔係淨係喺
   新一節度寫 —— 跟返呢個 repo 自己嗰條「closing a ROADMAP item means striking it AT ITS
   ORIGINAL SITE」。
4. 剩返嗰一對 discordant 係 08-09 / 09-17,兩者喺 x 軸上面相差 0.03 pp,份文件本來就已經寫咗
   呢個量度分唔開咁細嘅距離。兩個軸都係同一對,啱晒 —— 一個真正嘅解析度極限唔會理你用邊個單位。

**呢個 repo 本來就有呢條規矩,只係喺另一層執行。**「Windows of different sizes must be
compared as cross-multiplied rates, never as raw sums」寫咗喺 windowed-claims 嗰節,講緊一個
session **入面**嘅 claim。呢張表比較嘅係唔同大細嘅 window —— 成個 session —— 而用咗 raw sum。
**一條喺某個 scope 寫低咗嘅規矩,唔會自動喺另一個 scope 被執行**,而呢個 repo 冇嘢讀得明 prose。

### 2. 兩個「歷來最大」,兩個都係假嘅

同一個陷阱喺今晚出咗三次,兩次喺 session 入面:

* yachi 多疊 **714 粒**、少打 **476 條**攻擊[C005] —— 兩個都係呢條路歷來最大嘅數字,
  兩個都係因為今晚最長。換做比率,476 條即係 pinglamb 總攻擊嘅 **5.36%**,十三晚排第五。
* 佢頂爆咗 **15 次**[C006] —— 單一個人歷來最多,過咗 08-14 嘅 11 次。但 15 除 150 局係
  **10.0%**,反而低過 08-14 嗰 11 除 84 局嘅 13.1%。個 raw record 同個 rate 講緊相反嘅嘢。

所以 C005 特登連個百分比一齊釘住,唔淨係釘兩個 count;C006 釘 count,而個 rate 由 report
嘅文字孭。

### 3. 順手照出嘅四樣嘢

* **報告個 footnote 讀錯咗 artefact 嘅欄。** `records.py` 攞 `art["records"]["n"]`(**分母**)
  去印「全部 N 項速率紀錄都落喺最短嗰四分一」。真正個分子係 `in_shortest_quartile`,而由
  2026-08-25(08-25 個 VS 紀錄係第一個唔喺最短四分一嗰個)開始,呢句就已經係假嘅 —— 五個
  session 嘅 report 一路出住一句 artefact 自己隔籬就否定咗嘅 absolute。CLAUDE.md 嗰邊嗰句
  當日改咗做「35 of the 36」,report 呢邊冇。冇 gate 捉得到:個數**係**由 artefact 讀嘅,所以
  睇落有 gate,錯嘅係讀錯欄,而隔籬個「全部」係 hardcode 嘅字,冇 gate 讀。而家無條件印
  「N 項之中有 M 項」,M == N 都啱,所以以後唔會再變成一個要靠數據一路守住嘅 absolute。
* **`localiseMechanism` 撞到兩個 lock 同一個 frame。** `boards[]` 係逐個 lock index,但係逐個
  frame 影相,所以兩個 lock 同 frame 嗰陣,第一個嗰張相已經有埋第二個。全 corpus 24 個,喺 8 個
  session 嘅 23 個 player-round 入面,15 個喺 verified prefix 入面,**24 個全部都係 yachi 嘅**
  (24 個 lock 得 23 局,因為有一局自己有兩對);之所以十二個
  session 都冇響過,係因為呢個 function 淨係去到有 forecast record 行返轉頭嗰啲 step,而之前
  嗰十三個啱啱好冇一個喺嗰啲 step 上面。**一個瞓着咗嘅 assertion 唔等於冇 assertion。** 改法
  係將成串同 frame 嘅 lock 一次過重建、照舊 assert(所以個 model 冇鬆過),然後出
  `unattributed` —— 一個 step 有兩隻棋,「邊個 edit 令 availability 升」喺個 model 入面根本冇
  答案。七個舊 session 重出 artefact 全部 byte-identical,即係呢個改動對舊數據係 inert 嘅。
* **`forecast-facts.test.ts` 嗰個「永遠 0」嘅 counter 響咗。** 佢自己寫住「a counter that is
  identically zero is not a dead field … the next gap is what it is for」。The next gap 就係上面
  嗰個。而家改成 named table(`UNATTRIBUTED`),唔係放寬做 bound。
* **access class 第五個成員。** 五個 session 冇新成員之後,今晚出一個(`replay-2026-09-19-12`
  r3 yachi lock 73)。逐個 counterfactual 度返:A 得 0、A 減走清咗嗰行得 2、Bpre 得 0、target 2,
  控制組(隨便清另一行)全部 0,清咗嗰行下面 19 行 occupancy 完全一樣 —— 即係個窿本來就喺度,
  嗰隻棋淨係揭開個蓋。**佢係 O,唔係 L** —— 08-19 嗰兩個「都係 L」嘅巧合斷咗。跟 CLAUDE.md
  嗰條「a count measured against a pinned SET is void the moment that set changes」,四人 set
  上面度過嘅 mutation score 全部作廢咗,重新行咗七個 mutant(全部 killed)加一個 control。

### 4. AUC 表:KPP 第三次過線,PC 第一次

* **KPP 0.048 → 0.059 → 0.0010。** 過線、退返、再過。三次都有寫住個 margin,所以份記錄讀落
  係一串量度而唔係三次互相矛盾。今次郁佢嘅係**大細**唔係新效應:抽走今晚就變返 44.55 / 0.059。
* **PC 第一次過 correction(0.022)。** 而份文件已經寫咗四個版本解釋點解呢一行過線會係最冇意思
  嗰一行。164 個 decided pair 入面,今晚一晚佔 26 個;抽走今晚就變返 0.23。照原文講:呢個係
  嗰個預言嘅證據,唔係「全消決定局」嘅證據。

## 第十二個 session：兩邊 gap 第一次一齊大，同一個自己應驗咗嘅預言 (2026-09-17)

2026-09-17 落地(7 場、49 局、**pinglamb 5 比 2**)。個比數唔係重點。**打完頭三場，逐局係
14 比 10 — yachi 領先**[C010]；之後二十局佢贏五局，收 19 比 30。七場比數 4-5、5-2、5-3、
1-5、1-5、3-5、0-5，即係尾四場逐場贏 1、1、3、0 局。呢個唔係慢慢滑落，係四場之內冇咗。

### 1. 「兩邊 gap 從來冇一齊大過」—— 十一個 session 之後，今晚發生咗

    won-gap    yachi .6093  pinglamb .6981  ->  +14.57%   [C002]
    lost-gap   yachi .5120  pinglamb .5920  ->  +15.63%   [C002]
    session                                    +20.11%   [C004]

**照 CLAUDE.md 自己嗰條規矩,逐欄排位先講得:** won-gap 喺自己嗰欄排 **第二**(十二個
session，中位數 +7.78)，lost-gap 排 **第三**(中位數 +6.65)。之前最接近嘅 07-24 係第四同
第六，而佢第二個數啱啱高過中位數少少 —— 所以 CLAUDE.md 一直叫佢做「最接近嘅 case」而唔係
一個 instance，寫法一直啱。

**有兩句唔可以寫。** 呢晚**唔係**最平衡嘅一晚 —— won/lost ratio 0.93，07-28 係 0.98，貼近 1
啲。新嘅嘢係「平衡喺兩個都大嘅數上面」:07-28 係 +5.9/+6.0，兩個都喺中位數之下，即係「打成
平手」嗰一類，讀法啱啱相反。同埋呢晚**唔係** mirror 都唔係 mirror 嘅反面 —— mirror(08-14、
09-10)係「天花板闊、地板貼實」，兩半都唔似呢晚。

C004 個 +20.11% 係全 corpus 最闊，越過 08-09 個 +18.08%；佢**大過兩個 regime 各自嘅 gap**,
呢個係兩個唔同大細嘅 round pool pool 埋嘅算術，唔係一個發現。

**兩個數都唔使加「得一局撐住」，而呢一次「冇加註」本身就係主張嘅一部分。**「兩邊都大」係
一個關於兩個 pooled ratio 嘅講法，所以第一個要問嘅就係有冇一局孭住:won-gap `rel` 0.107
(而且 x2nd 1.02 倍 —— 全 corpus 最平嘅一欄，即係冇一局特別突出)，lost-gap `rel` 0.226。
兩個都唔夠 THRESHOLD 一半，正負號都唔變。量度過先講，記喺 `check_loo.PUBLISHED`。

### 2. KPP 過咗界，跟住一個 session 就退返 —— 而上一版文件白紙黑字預告過

11 個 session KPP corrected p 係 **0.048**，過咗 0.05 兩個千分之一。當時嗰段寫住:
「0.048 對住 0.05 呢條界，一個 session 就推得返出去，正如當初一個 session 推佢入嚟」。
隔一個 session，佢係 **0.059**。

呢個係成份文件最抵讀嘅一次自我驗證,而佢證明嘅唔係 KPP 有咩性質,係**「講個 margin,
或者唔好講個結果」呢條規矩本身**:

- 如果當時寫嘅係「KPP survives correction」而冇擺 0.048 喺隔籬，今晚就唔係「過時」，
  係「錯」。個 margin 就係令呢個反轉變成記錄嘅延續而唔係記錄嘅矛盾。
- **一條界唔係一個發現，兩個方向都係。** AUC 由 44.23 郁到 44.55，即係三分之一點,
  因為 09-17 個 49.0 幾乎係 chance,拉個 pool 埋佢嗰邊。
- 個標準結論由頭到尾都唔靠呢個 crossing。「KPP is flat — reported as a negative result」
  而家捱過咗過界同退返界兩次，比淨係捱過其中一邊好。

順帶:COMBO 亦都反方向郁。佢 corrected p 兩個 session 由 0.022 行到 0.029,一路行埋去條界;
09-17 個 67.3(全 corpus 第二高)一到，佢返到 **0.0028**。所以上兩版嗰句「the row to watch」
係收返，唔係帶落去 —— 而收返佢嘅係一個反方向嘅 session，同 KPP 嗰行一模一樣嘅道理。

### 3. 第三個「逐場排開分得開」—— 但證據弱六倍，所以要連份量一齊講

七場按 pinglamb 每粒方塊嘅優勢排:+3.90、+13.47(yachi 贏嗰兩場)、+16.91、+21.17、+30.83、
+36.82、+44.36，13.47 同 16.91 中間乜都冇[C007]。**兩勝七場排成咁，隨機有 1/C(7,2) = 1/21
機會。** 08-19 三勝十場係 1/120，08-25 四勝九場係 1/126。

**1/21 唔係 1/120，亦都唔係 09-11 嗰 1/7。** 09-11 嗰個 CLAUDE.md 當 degenerate 處理 ——
一勝七場，個 ordering 幾乎冇得失敗;兩勝七場有二十種失敗方法而佢一種都冇行，所以 claim 照
mint,但個 1/21 要跟住句子行。個 count 變 **3 of 12，而三個唔係同一種證據**。

條規矩而家有三層而唔係兩層，而三層都係機率:夠 power(08-19、08-25)、中間(09-17)、
degenerate(08-09、09-11)。第四個 instance 要先計 1/C(m,k) 再睇個大細，唔係數場數。

m7 個 +44.36% 係全 corpus 單場最闊，越過 08-19 個 +40.67%。

### 4. shortfall ordering:第十二點，而佢係個 ordering 分唔開嗰種

shortfall 10.06 pp(455 粒盈餘買到 10.05 pp，對住 C004 個 20.11 pp gap)。個 ordering 預測
attack 差額喺 −271 同 −309 之間,實際 **−250** —— 出咗界。

**但照字面叫佢做「第二個 miss」係講大咗，而個分別係 0.03 pp。** 佢同 08-09 喺 x 軸上面爭
0.03 個百分點,呢個距離呢個量度根本分唔開,所以「09-17 排錯位」同「個 ordering 喺 0.03 pp
嘅距離冇解析度」係同一件事,而淨係第二句有資訊。對比 09-03 嗰個真 miss:排錯兩位,而佢兩個
鄰居喺 2.1 pp 以外。ρ 由 0.9727 變 **0.9720**,即係幾乎冇郁 —— 一個分唔開嘅相鄰對調對
rank correlation 就係咁。

**兩頭都係紀錄，而且啱啱抵銷。** 個盈餘買到 10.05 pp 係全 corpus 最多;個窿 20.11 pp 係全
corpus 最大。08-09 係 8.04 對 18.08 —— 同一個 residue,兩個部分各高兩點。呢個係「個
shortfall 先係話事嗰個」最乾淨嘅一次示範:個 ordering 睇嘅係個 residue,唔係任何一頭嘅大細。

### 5. 第四同第五個 DT order，一晚兩個，一邊一個

`DT_ORDER_IN_OPENER` 由 3 變 5，兩個都係 yachi，同一晚:

- `replay-2026-09-17-02.ttrm` r6，prefix verify 到 28(過咗 21-lock window)。**冇 first-bag
  corroboration** —— 09-10 嗰個 pattern。
- `replay-2026-09-17-07.ttrm` r3，prefix verify 到 103。**first-bag metric 獨立咁行到同一局**,
  exact DT Cannon match —— 08-14 同 08-25 嗰個 pattern。

09-10 嗰陣 CLAUDE.md 問嘅係「第四個會加入邊個 pattern」。答案係**兩個都加入,一邊一個**。
所以個 corroboration 係 3 of 5，而真正有用嗰句唔係個比例,係**一個 session、一個 player、
一晚之內兩種結果都出現** —— 即係決定 first-bag metric 見唔見到一個 Double-first opener 嗰樣
嘢,唔係個 session、唔係邊個打、亦唔係邊個 instrument 變咗。係嗰一局。兩個都係 DT-only,所以
兩個 list 都有佢哋;09-10 淨係喺第一個 list —— 呢個就係點解兩個 list 要分開。

### 6. TKI-3 第二個例外

`TKI3_OFF_REPERTOIRE` 由 1 變 2:pinglamb 又有一塊板 exact match 一個 TKI-3 field,
`matched_and_delivered` 1 of 1，對住 yachi 嗰晚嘅 9。**佢證明嘅唔係「pinglamb 打 TKI-3」**
—— 十二個 session 兩塊板對住 yachi 96 塊,個 ordinal claim 反而闊咗(96 比 2,之前八個
session 係 82 比 1)。佢收返嘅係「再絕對化」呢個誘惑:09-03 嗰個單一事件可以係一次過,隔三個
session 又一個,「pinglamb 從來唔打 TKI-3」呢句已經被證偽咗兩次。第三個一樣要查。

### 7. 一個 gate 嘅條件粗過佢個 generator

`check_opener_section` 見到 artefact 有 `board_split` 就同時要求 donation 同 cave 兩句
caveat。09-17 係第一個 session 個 dual-engine comparison 行到 2 個 donation positive 而
**cave 一個都冇**,所以 `_board_split_note` 照計冇印 cave 嗰句(冇嘢好 caveat),個 gate 就
fail 咗一份完全正常嘅 report。

**呢個修正唔係放寬。** 而家每句 caveat 各自睇自己 metric 有冇 positive —— 即係 generator
自己嗰個條件。有 positive 嘅 metric 照樣欠嗰句,`--selftest` 喺 09-11 同 08-19 照樣殺得死
刪走 cave 嗰句嘅 mutant。新過到嘅淨係「冇嘢好講」嗰啲 report。教訓同 `OPENER_LOCKS` 嗰個
coverage bug 一樣:**一個條件粗過佢 generator 嘅 gate,會將「呢個表係空嘅」讀成「呢句
caveat 唔見咗」。**

### 8. 兩個新嘅 冇第二份 instance，第二個最嚴重

- 「pinglamb 每場 APP 都高過 yachi」嗰句寫住 **eight of ten sessions**。實際係 five of ten。
  而上面隔幾行嗰個 bullet 自己列住 08-19 三個最細嘅 gap 係「−10.13, −0.98, +0.72」—— 兩個
  負數,即係兩場 yachi 高,而個 count 當嗰個 session 一場都冇。**份文件自己載住自己嘅反證,
  而個 count 照樣帶咗兩個 session。**
- topout 嗰個 bullet 有**兩份自己嘅 series**,一份十個值喺段中間、一份十一個值喺下面。兩份
  寫嗰陣都啱;第一份只係喺第二份加入之後冇再更新。

**由呢兩個逼出嚟嘅一般化係關於「重複」,唔係關於「數數」。** 第八類原本假設個 list 同個 count
擺埋一齊,所以解藥係「向上望」。呢兩個都唔係擺埋一齊:一個隔住四行同一個段落,另一個根本就係
佢唔同意嗰個 list 嘅複本。所以解藥要係結構性而唔係靠專心 —— **一個量喺呢份文件淨係得一個
家,見到第二份就係 defect,就算兩份而家都啱。** 第二份就係令第一份讀極都讀唔出問題嗰樣嘢:
查咗其中一份嘅讀者,冇理由懷疑另一份存在。

## 補做 09-11 嗰轉漏咗嘅數，同第九個 冇第二份 instance (2026-09-12)

09-11 落地嗰轉 paste 晒所有 marked fragment，但**冇逐段重讀隔籬冇 marker 嗰啲數**——即係
CLAUDE.md 自己第七個 instance 講嘅嗰件事，喺寫完嗰段之後嗰一轉就再犯一次。漏咗十四處，
全部都係同一個形狀:一個 session count 或者一個 corpus 總數，擺喺一個有 gate 嘅 fragment 隔籬。

度返、改咗嘅（每個都用 data 重新度過，唔係估）:

| | 舊 | 新 |
|---|---|---|
| 全消 solo-PC 局數 | 114 局、輸 47 | **127 局、輸 48** |
| 全消 PC pooled AUC | 51.66 / 634 局 / corrected 1 | **52.26 / 685 局 / corrected 0.14** |
| cave 一行深 | 68 of 69 | **74 of 75** |
| cave 分母 | 1268 player-rounds | **1370** |
| PCO window | 4 of 138 | **4 of 160** |
| dual cave 差板同意 | 24 of 24 | **25 of 25** |
| 逐場排開 | twice of ten | **twice of eleven** |
| 其餘七處 session count | ten / seven sessions | **eleven** |

**入面有一個唔係 stale，係一路都錯——而且錯法值得記。**「`pinglamb leads every match` …
it held in eight of ten sessions and this is one of the two where it does not」:度返係
**十一個 session 入面得六個成立**(07-22、07-28、08-14、08-19、09-10 都至少有一場 yachi 領先)，
而十個嗰陣嘅真數係五個，唔係八個。**冇人度過**——隔籬段講 09-10 嗰兩場，個「two」就係由嗰一個
session 讀出嚟，唔係由 corpus 讀出嚟。

呢個係 冇第二份 **第八個 instance 嘅同一個 sub-class**(由同一份 document 入面一個 list 數出嚟
嘅 count)，不過個 list 隔咗一節而唔係隔三行。第八個 instance 嗰兩個數，個 series 就印喺上面
三行;呢個嘅證據要行去另一節先搵到，所以更加冇人對。可操作嘅補充:**「N of M」呢種寫法，M 係
session 數嘅時候要當佢係一個 measurement，唔係一個 summary**——會隨 corpus 郁，而且冇 gate。

同一轉仲有一個教訓係關於改嘅人:第一版嘅修正寫住「nine of eleven」，**都係估嘅，一樣錯**。
度完先寫，係呢一節唯一行得通嘅做法。

## 第十一個 session：全 corpus 最一面倒，同兩個計錯咗嘅數 (2026-09-11)

2026-09-11 落地(7 場、51 局、**pinglamb 6 比 1**)。**逐局計 32 比 19，即係佢食咗 62.7% 嘅
局 —— 係全 corpus 最一面倒嘅一次**，越過 08-09 同 08-19 嗰 60.0%。場數嗰邊 6 比 1 排第二,
輸畀 08-09 個 6 比 0。兩個量度指去唔同 session，所以講「最一面倒」嗰陣一定要講明講緊邊個。

佢緊接住全 corpus 唯一一個打成平手嘅 session。呢件事記低，唔解釋:兩晚就係兩晚。

### 1. 個 shortfall ordering 收到第三個 out-of-sample 點，中咗

shortfall 10.28 pp(110 粒盈餘買到 2.13 pp，對住 C004 個 12.41 pp gap)。**個 shortfall 同個
attack 差額兩樣都係全 corpus 最大**;要講清楚邊樣係邊樣——個 gap 唔係最大(08-09 嗰 18.08 大過
佢)，而個盈餘 2.13 係全 corpus 最細。個 ordering 預測佢排最尾，實際 attack 差額 **−309 行**,
排最尾。ρ 由 0.9636 升到 **0.9727**，09-03 仍然係唯一排錯位嗰個。

**但呢個測試弱過 09-10 嗰個，段落要寫明。** 排喺一個 ordering 嘅盡頭，只需要贏過一個鄰居;
09-10 個位兩邊都要夾住。一個 claim 收到一個「中咗」嘅點嘅時候，最容易發生嘅錯係唔分呢兩種
中法。

順帶手執返個 p 嘅 convention:published 嗰個 2.5e-05 係 **one-sided**，而隔籬個 binomial
table 全部 two-sided。冇結論郁到(冇嘢攞呢兩個 p 嚟比)，但 CLAUDE.md 自己記低過「one-sided
擺喺 two-sided 隔籬」搞咗幾個月，所以而家寫明:**two-sided，6.1e-06**。

### 2. 09-10 同 09-11 合埋先係「條路 vs 個窿」最乾淨嘅示範

同一條路、隔一晚:09-10 要填 6.65 pp，差 47 行;09-11 要填 12.41 pp，差 309 行。**個窿大咗
一倍，個結果差咗六倍，而條路冇變過。**「加粒數買唔返」第七次字面上啱，第七次都係錯嘅講法。

### 3. KPP 過咗 correction 條線 —— 而個 margin 就係成件事

KPP 一路都係呢個 repo 嘅標準 negative result。11 個 session pooled AUC 44.23、corrected
p **0.048**。過咗 0.05，過咗兩個千分之一，而推佢過去嘅係一個 session(09-11 嘅 37.3，全
corpus 最低，corrected p 由 0.16 跌到 0.048)。

三件事跟住嚟，冇一件係「KPP 係 inverted」:

- **講個 margin，唔係就唔好講個結論。** 0.048 對 0.05，一個 session 推得過就一個 session
  推得返。
- **一條線唔係一個發現。** 個 data 喺 0.05 嗰度冇發生過任何事，郁咗嘅係個 p 企喺條線邊一邊。
  AUC 由 44.79 郁到 44.23，即係半點。
- **方向係舊聞，effect 細。** 44.23 即係贏嗰個 KPP 低啲，喺大約 56% 嘅 decided round ——
  真嘅、細嘅、同每個 session 嘅讀數一致。Coaching 結論「KPP 係平嘅」冇郁過。

### 4. 兩個計錯咗嘅數，同一個新嘅 冇第二份 sub-class

執呢個 session 嗰陣度到兩個錯數，兩個都係講 within-player APP separation 嗰個 series 嘅:

- 「Three of ten with pinglamb wider」—— 實際係五個
- 「09-10 makes it three in a row」—— 實際係兩個

**佢哋 summarise 緊嘅嗰個 series，就印喺上面三行。** 兩個數都可以抬頭望一望就證偽，兩個都
冇人望。同一個形狀隔一個 section 仲有第三個:「APP … 14 of 14 player-sessions」，一個七
session 嘅數企到十個 session，而個量根本就係 session 數乘二。

呢個係 CLAUDE.md 冇第二份 嘅**第八個 instance**，而佢同前七個唔同:**啲證據本身就喺同一份
document 入面。** 普通嘅 冇第二份 figure 冇嘢可以對;呢種乜都有得對，但一樣冇人對,因為一句
擺喺 list 後面嘅句子睇落就係喺 summarise 嗰個 list。可操作嘅規矩:**同一份 document 入面
由一個 list 數出嚟嘅 count，要由個 list 重新數，唔可以照抄** —— 而如果個 list 係逐個
session 嘅 series，寫「十一個入面 N 個」(配住個 series)好過寫「連續三個」(呢個係講 ORDER
嘅 claim，新 session 兩頭都可以證偽佢)。

同一個 pass 仲執咗兩樣:`rate:records` 嗰句個分母(一路寫住 24，而個 basis fragment 已經係
3 × 11，即係「32 of the 24」呢個算術上不可能嘅句子)而家由 `rate:records-denom` render 出嚟;
08-19 條 decomposition 線一路用 ratio-percent 但標住「pp」，同隔籬幾條線唔同 convention，
改返同埋寫明。

### 5. 差啲寫錯:「兩個 gap 一齊大」——其實冇

呢一段第一版寫住 09-11 打爆咗「what does NOT happen is both gaps large together」。**打唔爆。**
+9.8/+4.6 睇落似兩個都大，但逐欄排返位:won-gap 喺十一個入面排第四，**lost-gap 排第八**，
即係喺佢自己嗰欄嘅中位數(+6.1)之下。兩者之比 2.11，同 09-03(1.98)一組，差 08-14(10.6)同
09-10(9.6)好遠 —— 係一個溫和嘅 mirror，十個 session 嗰句話企得住。

可以一般化嘅一點:**一對數要講「兩個都大」，一定要逐個同自己嗰欄比。** +4.6 擺喺 +1.3 同
+1.8 隔籬睇落好大 —— 而嗰兩個係全 corpus 最細嘅兩個，亦啱啱好係讀 mirror 嗰段嘅人啱啱睇完
嘅兩個數。先排位，再形容。

底下條規矩(每個 session 要重新拆一次)冇事，而且更硬淨:08-19 同 09-11 兩個 session 嘅
session-level gap 都係 112.4%，拆開一個係 +6.2/+11.1、一個係 +9.8/+4.6。

### 6. 一個 formally separate 但唔算數嘅 per-match ordering

將七場按 pinglamb 每粒方塊嘅優勢排開，yachi 贏嗰一場(+0.21%)啱啱好排最細，其餘六場
+5.57% 到 +19.57%，中間乜都冇。**照字面係第三個 separating session。唔係，而且個理由計得出:**
k 場贏喺 m 場入面，隨機排都全部排晒最底嘅機會係 1/C(m,k) —— 08-19 係 1/120、08-25 係 1/126、
今次係 **1/7**。冇開 C007，個數仍然係 11 個 session 入面 2 個。

呢個 case 補咗兩樣落條規矩:**degenerate class 唔係「一場都冇贏」**，係「贏得太少，個 ordering
根本冇得失敗」，而條界係一個機率唔係一個場數;同埋**一個 session 可以滿足個明文條件而幾乎
唔提供證據** —— 一個喺每個 instance 都夠 power 嗰陣寫低嘅條件，唔會自己帶住個 power。

### 7. 第三個 self-built well

`SELF_BUILT_WELLS` 由 2 變 3:`replay-2026-09-11-02.ttrm` r4，又係 yachi，lock 135 嘅
4-cell cavity，prefix verify 到 219，`natural` plug、mid-game。同 09-10 嗰兩個同一個 shape、
同一個 player。**買到嘅嘢細過睇落嘅:** 三件事、兩個相鄰 session、全部一個人，同「習慣」一樣
consistent，同「兩晚」一樣 consistent。仍然係 named count 唔係 bound，第四個一樣要查。
pinglamb 十一個 session 全部係 0。

## 第十個 session：第一次打成平手，同三個「九個 session 都係咁」嘅假設 (2026-09-10)

2026-09-10 落地(8 場、65 局、**4 比 4**)。**呢個 session 值得寫低嘅唔係佢打成平手，係佢
順手照出三個假設 —— 三個都係「一路都啱，因為證偽佢嗰個 case 從來未出現過」。**

場數 4 比 4、局數 32 比 33、打完七場 28 比 28[C010]：兩樣量度都係全 corpus 最貼，08-25
(5:4、38 比 35)兩樣都退做第二。

### 1. 一句 verified、mutation-killed、proof-map 100% 嘅假話

`series_result` 見到 4 比 4，用 `max(w, key=…)` 揀咗頭嗰個 player，寫住「yachi 攞低個系列」。
佢個 spec pin 住兩個 match-win count，**冇 pin 邊個贏**。結果:

- `build_claims` 話 predicate True
- `dafny verify` 話 86 verified, 0 errors
- `check_smt --mutate 12` 話 12/12 killed，冇 survivor
- `claims-proof-map.json` 話 86/86 verified

**成個 proof chain 同意咗一句錯嘅嘢，因為 chain 入面冇一個 gate 讀 Cantonese。** 呢個係
`29-34%` 嗰個窿換咗個殼:嗰次係 byte-identity gate 證明「冇變」當咗「啱」，今次係 verifier
證明「個 spec 講嘅嘢」當咗「隔籬句 prose 講嘅嘢」。

可以一般化嘅兩點，已經入咗 CLAUDE.md 嘅 冇第二份 section 做第六個 instance:

- **一個 claim 嘅 prose 加咗個 spec 冇 carry 嘅字，就係 unfalsifiable by construction。**
  攞低、全面壓住、最、淨係 —— 全部係呢個形狀。screening question 同 section 上面嗰條一樣:
  *乜嘢要成立先會 fire 到佢?* 答案係「spec 冇提過嘅嘢」嘅話，個字要入 spec，唔係就唔好寫。
- **一枝從來未行過嘅 branch，九個綠色 session 唔算測過佢**，係未測過。
  `match_rate_dominance` 隔幾行有一模一樣嘅窿(打成平手嗰陣照寫「全面壓住對手」)，今次唔
  fire，一齊補咗 —— 一個從來未打成平手嘅 corpus，唔係「打成平手嗰枝行得通」嘅證據。

修嘅時候中咗個副作用值得記:第一版順手把兩個 count 改成 players order，**七個 session 嘅
committed ledger 即刻唔 byte-identical** —— conjunct 嘅次序係 emitted spec 嘅一部分。decided
branch 保持返 champion-first，十個 session 全部 byte-identical。

### 2. 「0 self-built well, every session」—— 兼且寫死咗喺十份 artefact 入面

09-10 十五個 donation 入面有 **2 個唔係 garbage-derived well**(兩個都係 yachi，兩個都係
mid-game natural plug，兩個都喺 verified prefix 深處 —— lock 40/64 同 lock 75/82，唔係
prefix edge)。

問題唔淨止係個數字。嗰句 absolute **同時寫死咗喺每一份 per-session `opener-facts.json` 嘅
`donation.caveat` 入面**:「every donation in this corpus sits on a GARBAGE-derived well」。
即係話一份**睇唔到其他 session** 嘅檔案，carry 住一句關於 corpus 嘅 claim —— 同 `29-34%` 當年
pin 喺七份 byte-identity-gated artefact 入面一模一樣。re-emit 會原原本本重出嗰串字，所以每
一個 gate 都同意佢。

改法跟返 `29-34%` 嗰次:**caveat 指返自己嗰兩欄**(`garbage_derived_well` / `self_built_well`)，
corpus 級嘅嘢交返俾睇得到 corpus 嗰啲 gate。十份 artefact 重出，diff 逐份淨係嗰一行。個
substantive caveat(oracle 嘅 seeded-RNG hole column 信唔過)一個字都冇郁 —— 佢本來就唔靠嗰欄。
兩個 exception 入咗 `SELF_BUILT_WELLS`，named list，唔係 `<= 2` bound。

### 3. 第三個 DT order 冇佐證 —— 而個 pairing 本身先係之前寫低嘅結果

頭兩個 DT order(08-14、08-25)各自有第二個 metric(first-bag occupancy)指住同一局，
CLAUDE.md 寫住「Both positives have two independent metrics naming the same round, and that
pairing is now the result rather than the coincidence」，同埋「A third must be investigated
the same way」。

第三個嚟咗:pinglamb `replay-2026-09-10-07.ttrm` r2，prefix verify 到 lock 67(唔係 short-prefix
artefact)。兩樣嘢新:佢係第一個**唔係 yachi** 嘅，同埋 —— 重要嗰樣 —— **first-bag metric 完全
搭唔到佢**:09-10 一個 exact match 都冇，pinglamb 成晚最近嘅 DT Cannon first bag 差 8 格。

所以個 pairing 係 **2 of 3，唔係個 metric 嘅性質**。嗰句當初寫得啱(佢 cover 晒當時每一個 case)，
錯嘅會係照抄落去。留返嘅講法反而好過原本嗰句:**ordering metric 搵到 first-bag metric 睇唔到
嘅 Double-first opener** —— 兩個 metric 食唔同 input，本來就係為咗呢樣。

順帶撞爆咗一條減數。m7r3 個 window 有一個 Double 兩個 Triple，即係 Triple-Double-Triple，
**同一局同時 register 咗 cspin_order 1 同 dt_order 1**。`openers.test.ts` 一路寫住
`cspin_order === rounds_with_both - DT_ORDER_IN_OPENER[…]`，即係靜靜咁假設咗「一局 DT 就唔係
C-Spin 局」—— window 得一個 Double 一個 Triple 嗰陣係啱嘅，而之前每一個 case 都係咁。而家個
減數行 `DT_ONLY_IN_OPENER`(09-10 冇 entry，因為佢減零)，而條 identity 講返正確嗰個量:
`rounds_with_both - cspin_order` = 冇 Triple 行喺 Double 之前嘅局數，同 `dt_order` 唔同嘢。

### 4. 一個 fragment 頂兩個位

`check_rounding` 個 `round:dp1-split` fragment render 嘅係 `records._dp1` 嘅 **ceil** 欄，但
CLAUDE.md 包住佢嗰句講緊 **round** 嗰對(「分唔開 floor 同 round(0 個 call)…佢就分得開喇」)。
八個 session 之下 round 欄真係 0，兩句都啱得晒，睇唔出;第十個 session 一到，ceil 變 20、
round 變 10，嗰句就攞住 20 去講一件 10 嘅事。

**個 fragment 有 gate、有 renderer、每次都啱 —— 佢隔籬嗰句描述緊另一個量。** 呢個係
CLAUDE.md 寫過嘅「a fragment pair whose sentence asserts a relation between them is not made
safe by both fragments being gated」，不過今次連 pair 都冇，係一個 fragment 頂兩個位。而家
`round:dp1-round` 有自己個 fragment，一句講邊欄就印邊欄。

### 5. 個 shortfall ordering:第二個 out-of-sample 點，今次中

09-03 打爆咗 perfect ordering(ρ 1.000 → 0.950)。09-10 係第二個 out-of-sample 點:shortfall
1.51 pp(276 粒盈餘買到 5.14 pp，對住 C004 個 6.65 pp gap)，夾喺 08-01 嘅 1.00(−32 行)同
07-24 嘅 2.66(−72 行)之間 —— 個 ordering 預測 −32 至 −72，實際 **−47**，中咗。
ρ 由 0.950 升到 **0.9636**(exact permutation p = 2.5e-05)，09-03 仍然係唯一嗰個排錯位。

**兩個點各企一邊，先至係呢個 claim 而家嘅狀態:** 一個打爆「perfect」，一個印證返「strong
monotone」。09-03 嗰段特登寫住「Do not repair it by re-fitting」，冇 re-fit 過，所以今次呢個
點係真嘅 out-of-sample，唔係一格靜靜咁加入去嘅 table row。

順帶一提呢個 session 點解係 corpus 入面最細嗰次失手(−47 行):**唔係條路變好，係個窿變細。**
6.65 pp 係十個 session 最窄嘅 gap，而條路照樣交足佢嗰 5.14 pp。「加粒數買唔返」第六次字面上
啱，第六次都係錯嘅講法。

### 6. 第一個「second family 攞唔走嘢」嘅 session —— 但唔係因為 cover 得好

`equiv.py` 逐個 session 量:09-10 三個 granularity 全部 **13/16 = 81%**，covered set 逐個
一模一樣。之前九個 session 入面，`round` granularity 個個都俾第二個 family 攞走嘢(07-24
淨係喺 `match` 度豁免，一到 `round` 就跌 R018)，所以「nine of the nine」呢個數而家變
「nine of the ten」。

**點解豁免 —— 呢個先係要記嘅嘢:唔係佢 cover 得好，係佢 windowed claim 少。** 佢個 81% 同
07-22、09-03 打和，係全 corpus 最低嗰組。佢得一條 windowed claim(C010:局數同打完七場
28 比 28)，而 C010 喺 single-value 已經係 covered —— 有 generated claim implies 咗佢 ——
所以第二個 family 冇嘢剩返可以攞。其他 session 跌嗰啲，全部係 single-value falsify 唔到、
two-site falsify 到嗰種;呢度一條都冇，因為呢個 ledger 把 window 集中喺一條 claim 度，冇
散落 regime 同 route 嗰幾條。

C002、C003、C008 三條喺三個 granularity 都係 uncovered，同 single-value 一模一樣。
**所以「second family 攞唔走嘢」永遠唔可以讀成「cover 得好」**，兩句講緊完全唔同嘅嘢。

### 未做嘅

個 pooled AUC table 依然係 冇第二份，第九個 session 個 entry 講嘅嘢一個字都冇變:今次一樣係
人手量、人手核(逐個 session 十六條 column 對得返 published 值，binomial 用兩個獨立
implementation 夾過)，但依然冇 committed artefact re-derive 佢。今次 COMBO 由 corrected
0.0081 行到 **0.022** —— 仲係 survivor，但已經唔算舒服，再多一個 sub-50 session 就過返界。
**一個會郁到 verdict 邊緣嘅 table，冇 gate 守住，係而家個 repo 最大嗰個 冇第二份 exposure。**

## TST 開局排名頁 — T-placed page replaces it (2026-11-22)

`docs/tst-openers.html` is now the T-placed ranking (`pipeline/tst_openers_tp_page.py`, artefact `analysis/tst-openers-tp.json`, crate
`pipeline/sim/tst2bag-tp-rs`); the first page is kept as the reference `docs/tst-openers-held.html` (yachi: 「Replace the page, but keep the page
as reference」). See CLAUDE.md, 「TST 開局排名頁」.

- [ ] A mirror pair whose partner exceeds the 36% threshold while the representative does not is excluded from the ranking; count them and rank them.
- [ ] If `analysis/tst-openers-tp.json` is the fallback (`mirror.assumed: true`), re-emit with the mirror half counted.
- [ ] The hand-typed OPEN opener labels on cards are checked by nothing (out of scope for this page).
- [ ] The detail rows have no dashed TST marker on their figures.

## TST 開局排名頁 (2026-11-21)

Added `docs/tst-openers.html`: every two-bag TST shape from harddrop's Triple Double openers category, the committed route pages, johnbeak's
Gamushiro bag-2 fumens and one hand-drawn board, counted by the Rust crate `pipeline/sim/tst2bag-rs` and ranked (see CLAUDE.md, 「TST 開局排名頁」).
Constructed and quarantined; the artefact is `analysis/tst-openers.json`.

Open items:

- [ ] The shape sources other than harddrop and the committed routes files are recorded rows only: johnbeak's fumens (decoded once, outside the repo)
      and the one user-drawn board. Nothing re-reads them; pin and transcribe them like a `*-routes.json` source, or say on the page they are unchecked.
- [ ] harddrop's wikitext for the category pages was fetched without saving revision ids, so `check_wikitext_sources` cannot discover it. Re-fetch,
      record each page's oldid and `revision_sha1` in the shapes file, and the weekly job will re-read them.
- [ ] The full recount (counter and bag-4 sampler, hours of CPU) is not re-run by any job; only a pinned cheap subset is, byte for byte. A weekly or
      manual job on a larger runner would close it. `bin/emit-corpus` skips the node on purpose.
- [ ] The bag-4 sampler (`pc4`) has no line for some tilings; their bag-4 PC column reads – (no sample), never zero. Run the missing lines.
