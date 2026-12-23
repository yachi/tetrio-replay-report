# tetrio-replay-report — operating context

Public repo: <https://github.com/yachi/tetrio-replay-report> · Site: <https://yachi.github.io/tetrio-replay-report/>

Turns a batch of TETR.IO `.ttrm` replays into a Cantonese match report where every factual
sentence is badge-linked to a Dafny-verified lemma, plus the opener (定式路線) and mid-game
(中盤手法) pages built from the same replays. Players: yachi and pinglamb.

**This file is the short operating context, loaded into every session. The long form lives in
`handbook/`, which is NOT auto-loaded: read the file for the area you touch before you touch it.**
Until 2026-12-22 everything below was one 683 KB CLAUDE.md (yachi: 「Go 2」); every section was
moved verbatim under its old heading, so a code comment that says 「see CLAUDE.md, 「X」」 means
`grep -n "## X\|### X" handbook/*.md`.

| file | read it before |
|---|---|
| `handbook/sessions.md` | landing or writing up a night: the per-session paragraphs and ranks. **The hand-typed corpus prose is frozen at 23 sessions** (since 2026-12-23); only rendered fragments are current |
| `handbook/corpus.md` | citing or changing any corpus figure: data semantics, the AUC / regime / shortfall / topout series, rate records, the opener and donation metrics, rounding. **Every marked fragment the gates byte-compare is here; every hand-typed figure is a frozen 23-session record** |
| `handbook/engineering.md` | touching the proof backends, CI, `bin/verify-repo`, the input-closure skip, the 冇第二份 rules in full, front-end traps, perturbation |
| `handbook/report-sections.md` | changing a report region (tiers, routes-techniques, APP, finesse, pc-miss, C-Spin miss, replay) |
| `handbook/route-pages.md` | an opener route page (迷走砲 … SDPC Spin, 合掌TSD) |
| `handbook/technique-pages.md` | a 中盤手法 page or the shared technique framework / qualify rules |
| `handbook/other-pages.md` | DPC, Forecast, SDPC loop, Second PC, TST openers, video examples |
| `handbook/commands.md` | the full command list (every page's emit / test / gate line) |

## The one invariant

**Dafny proves "claim ⇔ extracted data", not the extraction.** That the dataset matches
the `.ttrm` files rests on two independently written extractors agreeing byte-for-byte.
Never let a report, README, or commit message blur those two things — every audit round
in this project's history caught someone doing exactly that.

Corollaries that are gates, not preferences:
- a proof-map status may only come from real `dafny verify` output, never stamped by codegen —
  and `pipeline.build_proof_map` refuses to write a map unless that output's summary says
  0 errors or every error is attributed to a lemma (`--selftest` plants fake `dafny` runs)
- a proof-map entry must name a lemma that still exists. `codegen` builds lemma *names* from
  each claim's `english_gloss`, so editing a gloss renames the lemma and strands the badge's
  link while the verifier still reports 0 errors and the status gate still counts 54/54.
  `pipeline/check_proof_links.py` is the gate; rebuild a stranded map with the session's
  `build_proof_map.py` (the committed hand layout) or `pipeline.build_proof_map` (generated)
- a lemma that no mutation can kill is decorative; `mutation_test.sh` must kill every mutant —
  with the SAME escalation ladder `check_smt --mutate` uses, because it is the same question
  and a second copy of the operator drifted from the first for months (see 「Three backends」 in handbook/engineering.md)
- **before adding a check, ask whether an existing gate already entails it.** A check that cannot
  fail against correctly-produced data is not a weak gate, it is a comment — and this repo has
  produced four of them by four different routes: the naive Donation clause (`NaiveClauseForced` —
  entailed by what a line clear *is*), the STMB cave's roof test (`RoofCannotDiscriminate` —
  vacuous), `width_ge_3` in `openers.test.ts` (a tautology of the data it was written against,
  which broke the day that data changed), and `cspin <= min(TST, TSD)` (entailed by
  `tspinCounterCheck`'s existing 900/900 agreement, caught before shipping on 2026-08-23). The
  screening question is one line and catches all four: *what would have to be true for this to
  fire?* If the answer needs a bug that another gate already rejects, the check belongs somewhere
  else or nowhere — `cspin <= min(TST, TSD)` survives only because it was re-scoped to guard the
  ROW JOIN, which nothing else does, and given a mutant that fires
- every countable statement in a report needs a claim id whose predicate covers *that*
  number — not a weaker one nearby
- a **rate** record (APM, VS) is only over rounds of `generators.QUALIFYING_MS` or more;
  **count** records (lines, spike, combo, B2B, T-spin) are over every round. See
  「速率紀錄要有局長下限」 in handbook/corpus.md — the rule is measured, not a preference

## Rules that apply to every change

- **Figures.** A figure with a renderer is PASTED (`bin/paste-fragments`), never typed. A figure
  with no renderer is either pointed at what re-derives it or said, in its own sentence, to be
  hand-measured. **A quantity gets ONE home**; a second copy is a defect even while both are
  correct. A count over a list is re-derived from the list, never carried. 「N of M」 is
  re-derived from the corpus, never carried. When a marked fragment's value changes, re-read the
  whole paragraph for unmarked numbers that move with it. (Long form: 冇第二份 in `handbook/engineering.md`.)
- **約 means the floored value**, everywhere (`pipeline/fmt.py`). A hand-typed figure rounds in
  the direction that weakens its sentence: a p supporting 「rejected」 ceils, a ρ supporting
  「strong」 floors, a band floors its low end and ceils its high end.
- **A claim's prose must not say more than its spec proves.** No gate reads the Cantonese; ask
  「what would have to be true for this to fire?」 of every word like 攞低, 最, 淨係.
- **Report prose is Hong Kong colloquial Cantonese, traditional characters** (`build_claims.py`
  asserts no simplified glyphs).
- **Simulator output is quarantined**: one engine, no second implementation, so no claim id, no
  ✓ badge, no `data-claim`, `report_eligible: false`. Counts as 「N / M」 with the denominator.
- **Named exception lists, not bounds.** A new exception is a red build to investigate.
- **New claim families go at the END of `generators.py`** (prose cites ids by position).
- **A new `SECTIONS` entry** goes in `skeleton.LAYOUT` or `SELF_INSERTING` (conditional sections
  in the latter) and needs a tier in `report_order.TIERS`; its anchor is a marker comment.
- **Generated CSS is scoped** under its section id with a section prefix
  (`check_generated_css`). `--accent` exists only on match cards.
- **Closing a ROADMAP item means striking it at its original site.**
- **A deterministic sampler does not produce flakes**: a mutation survivor is a finding, never
  「re-run it」.
- **Data semantics that bite**: `lifetime` is ms; `ige interaction_confirm` is queued attack
  before cancellation (射埋 vs 食); raw `tspins` includes zero-line spins; kills = round wins;
  player order is not stable across files (key by username); a match's `index` is its position,
  not the export number; finesse `faults` are events, `perfectpieces` are pieces (name the
  denominator). Full list: 「Data semantics」 in `handbook/corpus.md`.

## CI and workflow

- The Pages site is rendered by CI (`bin/build-docs`), never committed; `docs/` is git-ignored.
- CI skips a job whose input closure (`pipeline/input_closure.py`) is unchanged since a green run;
  the daily schedule runs everything and audits the closures, except a job a previous daily run
  already ran and audited green on the same commit (since 2026-12-23, `bin/input-hash`
  `daily_green`). `bin/dafny-memo` replays a passing `dafny verify` of byte-identical files and
  the same Dafny (verify and pipeline jobs, via actions/cache saved only by main pushes); the
  schedule and dispatch never use it. `bin/verify-repo` reads the
  workflows and runs each job's own `run:` blocks; `bin/verify-repo --check` must stay green when
  a workflow changes; `bin/verify-repo --fast` skips the slow tier (coverage, oracle-image).
- **A research workflow takes at most 8 hosted runners and waits for the previous one (since
  2026-12-22, yachi: 「Go 1」).** The hosted pool is ~20 runners and verify.yml needs most of
  them; a 90-job research matrix with no cap made verify wait up to ~4 h per job that day. Every
  workflow but verify.yml keeps the hosted jobs that can run at once to 8
  (`strategy.max-parallel`), and every dispatch-only workflow sets
  `concurrency: {group: research-hosted, cancel-in-progress: false}`;
  `pipeline/check_runner_share.py` gates it in `workflow-plan`. It reads the tree it runs on, so a
  workflow living only on an unmerged branch (a TEMP push trigger) must follow the rule by hand.
  GitHub keeps one pending run per group: a third dispatch while one runs and one waits cancels
  the waiting one.
- **I commit; the user pushes.** `git push` and remote changes are blocked for the agent.
  Stage, commit with a Conventional Commit message, then tell the user to push.
- Landing a night: `bin/new-session` (or new-session.yml), then `bin/session-todo`,
  `bin/add-session-dates`, `bin/emit-corpus`, `bin/paste-fragments`; add the night's paragraph to
  `handbook/sessions.md`. The hand pins a night needs are listed in 「Workflow」 in
  `handbook/engineering.md`.

## Everyday commands

```bash
bin/new-session sessions/<date> <replay-dir>   # extract → claims → Dafny → verify → proof map
bin/verify-session sessions/<date>/report      # re-run all gates (MUTATION=1 adds mutation test)
bin/session-todo sessions/<date> [--corpus]    # what the corpus-wide gates still need after a session lands
bin/add-session-dates <date> [--check]         # append a new session's date to every full-corpus test list
bin/emit-corpus [--check] [--only <name>]      # re-emit every analysis/*.json in dependency order
bin/paste-fragments [--check] [--only <name>]  # run every --render and paste each marked fragment
bin/verify-repo [--fast] [--only <job>] [--session <date>] [--check]   # CI's own run: blocks, locally
bin/build-docs [--out <dir>] [--only <date>]   # render the Pages site
bin/derive-doc-numbers <date>                  # read-only: the hand-typed per-session doc figures
python3 -m pipeline.build_report sessions/<date>/report [--check]
python3 -m pipeline.check_runner_share [--selftest]   # research workflows leave runners for verify
```

Every other command (each page's emit / test / gate line, the proofs, the solvers) is in
`handbook/commands.md`.

## Relevant skills / tools

R 4.6.1 with `jsonlite` is installed; `analysis/rate_records.R` is the worked example of
using it against `sessions/*/report/facts.json`. Reach for it before changing a metric's
definition — `QUALIFYING_MS` (「速率紀錄要有局長下限」 in handbook/corpus.md) came out of it and the argument for the threshold is a
regression, not an opinion.

- `dataviz` (bundled) — its palette validator is authoritative: run
  `node scripts/validate_palette.js "<hex,hex>" --mode light|dark`. The yachi/pinglamb pair
  passes all six checks in both modes, so colour is not the thing to change.
- `html-skills:html-data-explorer` (installed from `f-labs-io/agent-html-skills`) — the round
  table follows its structure: row count, live summary, detail drawer, export, URL hash, plus
  its mandatory secret-scan-before-embedding rule.
- `web-artifacts-builder` is a **bad fit** here: it pulls React + Tailwind + shadcn (~150KB)
  for interactivity already delivered by ~20KB of vanilla JS, and the reports are deliberately
  single-file with zero external requests.
