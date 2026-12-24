# Engineering: backends, CI workflow, the 冇第二份 rules

The long form of the rules CLAUDE.md states briefly. Moved out of CLAUDE.md on 2026-12-22 under the same headings.

## Three backends, one spec

`pipeline/claims/spec.py` renders each claim to a **Python** predicate, a **Dafny**
`ensures`, and **SMT-LIB 2.6** (`pipeline/claims/smt.py`). One spec, three targets, so what
Python evaluates, what Dafny proves and what a solver refutes cannot drift apart — the
dual-extractor argument applied to the proof side.

Why SMT-LIB exists alongside Dafny: **every generated lemma has an empty body** and uses no
quantifiers, functions or loops, so the obligation is ground integer arithmetic that Dafny
hands to Boogie which hands it to Z3. Going straight to SMT-LIB skips two layers and is about
two orders of magnitude faster — measured, over the same claims:

| | Dafny (`--cores 4`) | `claims.smt2` + z3 |
|---|---|---|
| 2026-07-22 · 144 claims | ~8.3 s (the 54 committed hand lemmas) | **100 ms** |
| 2026-07-24 · 141 claims | ~3.8 s (the 52 committed hand lemmas) | **60 ms** |

That speed is what makes the anti-vacuity mutation test affordable on every push
(`--mutate 12` finishes in under a second) rather than weekly. `claims.smt2` is committed and
byte-identity gated, so it doubles as a portable artefact: any SMT-LIB solver can re-check the
claims without this pipeline.

**The `.smt2` covers every ledger of every session — there is no longer a second kind.** Hand
claims are written as **specs** in `sessions/<date>/report/hand_claims*.py` and built with
`pipeline.claims.build_hand`, so they render to all three backends and need no per-session
emitter: `--claims` on `codegen`, `codegen_smt` and `build_proof_map` takes several ledgers,
and `pipeline.codegen.session_ledgers` defines their canonical order. A session may hold more
than one hand ledger (07-22 and 07-24 split theirs narrative/coaching); the module→ledger
mapping is `build_hand.hand_ledgers`, which **raises on a ledger no module rebuilds** rather
than skipping it, because a skip is what leaves a ledger with nothing checking it.

Two windowed operators exist for claims about how a session *changed*:
`sum_round_range` / `count_rounds_range` restrict to a contiguous window of matches. The
window is part of the claim's identity (like `sum_ge`'s explicit mi/ri), so it is rendered by
emitting only the in-window terms — never `if <window> then x else 0`, whose folded-away
`if false` would leave a const referenced in the text but unread by the proof, i.e. a mutation
that can never be killed. Windows of different sizes must be compared as cross-multiplied
rates, never as raw sums.

**Encoding, and why it is what it is.** Strings are integer codes with a legend in the header
(`1 = yachi`), not the `String` sort — the sort restricted the file to the two solvers with a
string theory, which defeats emitting a standard format. The logic is `QF_NIA`, not `QF_LIA`:
the integer variance identity squares a datum, and `QF_LIA` rejects `(* v v)` outright. Both
facts were found by a solver refusing the file, not by reading a spec.

**Mutating the SMT artefact needs an operator per kind of datum.** `check_smt --mutate`
perturbs a *stratified* sample (every kind of datum, not a uniform draw) because both bugs this
gate has had were confined to a kind:

| Kind | Operator | Why the obvious one fails |
|---|---|---|
| categorical code (`_winner`, `_gameoverreason`) | try the **other codes** | claims count members of a category; `5 → 6` changes no count, `5 → 3` does |
| measurement | escalate **both ways** (+1, −1, +1000, −1000, far up, 0) | many claims are one-sided — "yachi's KPP is lower than pinglamb's" survives *any* increase to pinglamb |

Coded-ness is read from the constant's **name** (the emitter marks them with a trailing
`; label`), never from its value — detecting by value quietly reclassified a `topcombo` of 4 as
"the code for topout" and reported six real measurements as survivors.

**THAT OPERATOR HAS TWO IMPLEMENTATIONS AND THE SECOND ONE LACKED THE BOTH-WAYS RUNG UNTIL
2026-09-21.** `pipeline/mutation_test.sh` asks the identical question of `Facts.dfy` that
`check_smt --mutate` asks of `claims.smt2`, and its ladder was `+1`, then `v*10 + 100000` —
upward only. The weekly run of 2026-09-21 is where that cost a red build.
2026-09-19's `m13_r2_yachi_finesse_perfect` is 156; the only claim naming it is **G056**, whose
spec is the one-sided `sum(yachi.finesse_perfect)·sum(pinglamb.pieces) >
sum(pinglamb.finesse_perfect)·sum(yachi.pieces)` with yachi's datum on the winning side. Evaluate
those four sums over that session's `facts.json` — which is what re-derives every figure in this
paragraph, and this is the figures' only home, the harness's own comment deliberately carrying
none of them — and the margin is 156 405, i.e. **11.39 units of that pooled sum**, so the smallest
falsifying change is a DECREASE of 12 and *every* increase leaves the claim true. The harness was
reporting a constrained datum as a vacuous lemma. Its ladder is `check_smt.perturbations`' now,
plus the rung it already had.

**It was latent, not flaky, and that distinction is how to read any mutation result here.** The
harness picks its consts deterministically — evenly spaced through the file — so *which* datum
lands in the sample is a function of how many consts the file holds and in what order, i.e. of the
session's shape, never of chance. 09-19 is the corpus's longest session, its generated `Facts.dfy`
holds the 12 343 numeric consts the harness's own first line prints, and index 8 of 12 falls on a
`finesse_perfect`. Thirteen of the fourteen `pipeline` jobs in that run were green and the same
09-19 would have failed the week before, had 09-19 existed then. **A deterministic sampler does not
produce flakes; it produces findings that arrive when the corpus grows**, so 「re-run it」 is never
the response. That rule is stated nowhere else in this file, which is why it is stated here rather
than assumed: a survivor is the one CI failure in this repo that cannot be a flake, and the
temptation to treat a once-a-week red as one is what a schedule-only gate invites.

**A RULE with two implementations drifts exactly the way a FIGURE with two copies does, and it is
harder to see.** 冇第二份 below is about numbers, and a stale number at least looks like something
a reader could check. Here both implementations were internally consistent, both gates were green
for months, and the divergence was invisible until a sampled datum happened to be one-sided. The
prose that recorded the lesson is the table above, and it named SMT alone — so **the document was
accurate and the other gate was wrong**, which is the one shape that re-reading the prose cannot
catch. What made the repair safe to land without re-measuring every session is structural rather
than empirical: keeping the harness's old rung makes the new ladder a **superset** of both
operators, and a kill is the first rung that breaks verification, so no mutant that died under the
old ladder can survive under this one.

**The two ladders are still two implementations, and `pipeline/check_mutation_ladder.py` is what
now makes them agree.** Collapsing them into one would have been the wrong repair — two
independent implementations of one question is this repo's method, on the proof side exactly as
on the extraction side — so what is gated is that the shell ladder is never WEAKER: every rung
`check_smt.perturbations` would try still appears in it, in that order. Two decisions inside it
are the transferable part. The shell side **prints** its own ladder (`mutation_test.sh --ladder
<v>`) instead of being parsed, because a gate a reformat breaks is a gate whose normal state is
red — the same objection this file records against recomputing the repertoire bands. And its
values are chosen by SHAPE rather than sampled: zero, the two points where the shell ladder's own
dedup fires, their neighbours, and a score-sized value where the two 「far up」 rungs diverge. A
uniform draw would have missed all four boundaries, which is the stratification argument the SMT
gate already makes about kinds of datum, reached here about kinds of value. It runs on every push
rather than weekly, because the drift happens at edit time and the weekly is only where it gets
found.

**Two solvers, and they agree.** z3 4.16.0 and cvc5 1.3.4 both answer `unsat` on every claim of
every committed `claims.smt2` — 690 across the six artefacts on 2026-08-18, and that total is
printed by the run rather than maintained here, because the figure that used to sit in this
sentence ("153 generated claims, 77 + 76") was a two-session number still being published at six.
`check_smt` runs every solver on PATH and reports how many it found, so an n-solver run is stated
rather than implied — and the count is derived from that list, not a literal, which is what makes
the line survive a solver being added to a job. Each solver needs different argv —
z3 reads stdin only with `-in`, cvc5 needs `--incremental` before it honours the file's
`push`/`pop` — so `SOLVERS` maps a name to its flags and the file is passed as a path.

Installing cvc5: the documented way is the project's **own Homebrew tap, as a cask**, which is
why `brew install cvc5` and `brew search --formula cvc5` both come up empty:

```fish
brew install --cask cvc5/cvc5/cvc5
```

The PyPI `cvc5` package is Python bindings only — no CLI. yices2 installs from core
(`brew install yices2`) but its nonlinear support is limited, so it may refuse the variance
claims.

CI pins cvc5 by sha256 (`CVC5_SHA256` in the workflow), and that hash has **two independent
authorities that agree**: cvc5's own Homebrew cask and GitHub's asset digest — verified against
the downloaded bytes before use.

**Which solver runs where is decided by the QUERY, not by the runner — and that only became true
on 2026-08-18.** The `verify` job installs z3 alone because verify-session step 7's lemma-vacuity
gate needs a solver and fails rather than skips without one, and it must be z3: cvc5 produced no
result in 120 s on 2026-07-24's 78 claims where z3 settles them in 2.6 s, so the two are not
interchangeable for those free-variable queries. The `pipeline` job installs **both** and runs
`check_smt` over the committed `claims.smt2`, so "the two solvers agree" is now checked on every
push instead of only locally.

Until that date the answer was the runner instead. CI sat on `ubuntu-22.04`, whose glibc is 2.35,
and every z3 release after 4.14.1 ships `x64-glibc-2.39` only — so CI could run just the one z3 old
enough to load, and the `pipeline` job could not run z3 at all. **ubuntu-22.04's deprecation is what
moved the runners**, and the solver constraint fell out with it: all 15 jobs are on 24.04
(fourteen `ubuntu-24.04`, `oracle-image` on `ubuntu-24.04-arm`, where it already was) and
`Z3_VERSION` is 4.16.0.

**The pin got better, and by exactly one step — do not write it up as two.** GitHub publishes no
asset `digest` for **any** z3 build against glibc-2.35, and those releases carry no signature,
checksum or SBOM, so 4.14.1's hash was trust-on-first-use: computed from a download of ours,
defending against the asset changing from here on but not against it having been wrong when first
fetched. 4.16.0's `x64-glibc-2.39` asset does have a digest, and `Z3_SHA256` is copied out of it,
so `sha256sum -c` in the workflow now checks the bytes against someone else's number. That is one
authority. It is **not** the cvc5 standard, which is two that agree — a Homebrew cask hash and the
GitHub digest — because z3 has no cask (the formula builds from source) and no attestation either
(`gh attestation`, still 404 at 4.16.0).

**Dafny's asset stays `x64-ubuntu-22.04` and that is not a stale pin.** It is the only Linux asset
Dafny publishes, at 4.11.0 and at latest, so the 24.04 URL a reader reaches for does not exist. The
workflow names it `DAFNY_ASSET_OS` precisely so the three install steps have nothing to "correct".
A glibc-2.35 build on a glibc-2.39 runner is glibc's supported direction, and Dafny's own xunit,
integration, refman and doc-tests workflows all run on `ubuntu-24.04`. The reason that is safe to
rely on rather than merely likely is that the dependency is **fail-closed**: a Dafny that will not
load dies at `dafny --version`, before a claim is checked. There is no arrangement in which a broken
verifier produces a green verification, which is the property worth checking whenever this pin moves
— not "does it work", but "what does it do when it doesn't".

Every generator replaces only the region between its HTML comment markers, so all of them are
idempotent and safe to re-run over a hand-edited report. `pipeline/region.py` owns that
mechanism (`markers()` / `replace()`); `build_round_table.py` predates it and carries its own
equivalent marker pair.

## Workflow

- **The Pages site is rendered by CI and NOT committed (since 2026-10-23).** `docs/` is git-ignored;
  the `docs` job in verify.yml renders the site into `_site/` with `bin/build-docs --out _site`,
  renders it again with `--check` (the second render must be byte-identical to the first), uploads
  it, and the `deploy` job publishes it to GitHub Pages on a push to main once every other job in
  verify.yml has passed — `bin/verify-repo --check` refuses a `deploy.needs` list that leaves one
  out. The repo's Pages source is "GitHub Actions". `docs/<page>` in this file names the page's
  path on the site (and in a local `bin/build-docs` render), not a committed file; a sentence below
  saying `--check` "byte-compares" a page against a committed copy is from before this change and
  now means the second render. Committing docs/ had made every pipeline change re-commit each
  report twice (`docs/<date>.html` was a byte copy of `report.html`). **Since 2026-10-30 a
  session's `docs/<date>.html` is NOT a byte copy**: `pipeline/replay_links.py` links every match
  and round the report names (m3r8, m2 第3局, 第3場第5局, 第 N 場, a bare mN, the round table's R<N>,
  a match card's 第N局, heading and pips) to `<date>-replay.html#m<pos>r<round>`, refusing any pass
  that changes the page's text. report.html is untouched, so every report gate is unaffected. The
  openers region's per-match table numbers 第 N 場 by EXPORT number (`opener_section._match_label`),
  so the pass links it through the file map; anywhere else N is the position. Subsets are copied.
  **Since 2026-10-31 every published report (subsets included) then goes through
  `pipeline/section_anchors.py`**: each section's first `h2.section-title` links to its own `#<id>`
  (text outside any existing link is wrapped, so 最癲一局's replay link is kept), with the same
  refuse-a-text-change check. report.html is still untouched.
- **Every page but the index carries one shared header (since 2026-12-02, yachi: 「同noen 合作改善成個page嘅
  navigation flows」).** `pipeline/site_nav.py` adds `<header id="site-nav">`: a breadcrumb to the page's index
  section, a 目錄 `<details>` menu (the index sections, plus a 本頁目錄 built at run time from the page's `h2`s),
  上一個／下一個 and a `<select>` over its siblings (nights, replays, openers, techniques, tools), the family's
  pages as pills, a report↔replay link, and a floating ↑ button; 「← 全部戰報」 links point at the index section.
  `bin/build-docs` renders every page first and applies it last (the header needs the whole sibling lists), so
  `--only` previews have no header. The index gets section ids and a sticky jump bar instead. A new page family
  needs its prefix in build-docs' `nav_prefixes`, or its header has no section, siblings or family.
  Its script also draws a reading-progress bar, and at run time folds a long method note (past its first block and
  any quarantine sentence) into a `<details class="sn-fold">` (opened for print); the page's static HTML, and so every
  page audit, is unchanged. The old per-page top bars (`nav.scp-top`, `nav.rpg-top`) stay in the HTML for the audits
  and are hidden by its CSS, since the header carries every link they did. Nights and replays are listed newest
  first; the index shows six of each and folds the rest in `<details class='older'>`.
- **The rendered site is driven in a phone-sized browser (since 2026-11-23, yachi's choice).**
  The `docs` job runs `tools/site-check/check.js _site` after the second render: every page at
  390 px must load with no uncaught error, console error, failed request or request to another host,
  and must not scroll sideways; every same-site link must name a page that exists and a fragment it
  carries (an id, a replay page's `m<N>r<N>`, a route or technique page's case key in its `scp-data`
  island); every ▶ 影片 link is `watch?v=<id>&t=<n>s`; and the latest report's tier nav, a replay
  page's `@p<N>` hash and a tst-openers class tile are clicked and must respond. `selftest.js` plants
  one defect per check and fails unless check.js reports each. The two cold-clear coach pages load
  Google Fonts and are the named `OFFSITE_OK` exception, not a bound. Its first run found four route
  and technique pages scrolling sideways at phone width on long ids (`.scp-node` now wraps them).
- **A research workflow takes at most 8 hosted runners and waits for the previous one (since 2026-12-22, yachi:
  「Go 1」).** The hosted pool is ~20 runners and verify.yml needs most of them; a 90-job research matrix with no
  cap made verify wait up to ~4 h per job that day. Every workflow but verify.yml keeps the hosted jobs that can run at once to 8
  (`strategy.max-parallel`), and every dispatch-only workflow sets `concurrency: {group: research-hosted,
  cancel-in-progress: false}`; `pipeline/check_runner_share.py` gates it in `workflow-plan`. It reads the tree it
  runs on, so a workflow living only on an unmerged branch (a TEMP push trigger) must follow the rule by hand.
  GitHub keeps one pending run per group: a third dispatch while one runs and one waits cancels the waiting one.
- **I commit; the user pushes.** `git push` and remote changes are blocked for the agent.
  Stage, commit with a Conventional Commit message, then tell the user to push.
- **Two more skips, since 2026-12-23 (yachi: 「Go」 on items 5 and 7 of the 100x plan).** A daily
  scheduled run skips a job that an earlier daily run of the same workflow ran in full and audited
  green on the SAME commit (`bin/input-hash`'s `daily_green`, which reads the earlier run's jobs from
  the Actions API and fails open: any API error or name mismatch runs the job). The weekly run is not
  covered. And `bin/dafny-memo` stands in for `dafny verify` in the pipeline job and in
  `bin/verify-session`: with `DAFNY_MEMO_DIR` set, a passing run of the same files (and their
  `include`s) with the same `dafny --version` is printed again instead of re-run; a failure is never
  recorded. verify.yml keeps the memo in actions/cache per matrix leg, uses it on push and pull_request only (the
  schedule and a dispatch re-prove everything), and SAVES it only on a push to main, so code under review
  cannot plant an entry a later commit of the same PR would trust. `--selftest` covers it.
- **CI skips a job whose input closure is unchanged since a green run (since 2026-11-17, yachi's decision).**
  `pipeline/input_closure.py` derives each job's closure (its PLAN roots, `bin/`, its workflow text, every entry
  point its `run:` blocks name and their import closures); each gated job's `Input gate` step looks the digest up
  among green-run artifacts and, on a hit, every later step is skipped and the check reports 「skipped: inputs
  unchanged」. PR and main pushes may skip; a daily schedule runs everything with no skip and audits the closures.
  `bin/verify-repo --check` refuses a gated job missing any part of the gate. `emit-corpus` builds the 22
  route/technique nodes off two shared digests (`pipeline/sim/emit-corpus-batch.ts`), so a batched artefact's
  `emitter_md5` names an entry file that did not literally run; `emit-corpus-batch.test.ts` holds the two paths
  byte-equal and `--unbatched` keeps the old one.
- CI re-runs every gate on push, including regenerating each ledger and checking it is
  byte-identical to what is committed. Weekly runs add mutation testing. **22 job definitions
  across 4 workflows; the 13 of 2026-08-20 expanded to 26 check runs that day** — `verify` is a matrix over
  artefact directories (24 session artefacts; the `subsets/2026-09-18-onform` filtered subset
  that used to add one more was removed on 2026-11-03 at yachi's request) and
  `pipeline` over sessions (23), so both counts move with the corpus
  and neither should be typed from memory. Re-derive the first with
  `awk 'FNR==1{j=0} /^jobs:/{j=1;next} j && /^  [a-zA-Z_-]+:$/{n++} END{print n}'
  .github/workflows/*.yml` — the `FNR==1` reset is load-bearing, because without it `j` stays set
  across files and the count comes back 21. (This bullet read 「6 jobs」 until 2026-08-23 —
  the 冇第二份 class, in the paragraph describing the gates.)
- **There is no filtered subset any more.** `subsets/2026-09-18-onform` (「兩邊都喺狀態嗰三場」)
  was removed on 2026-11-03 at yachi's request, with its index card and its `verify` matrix entry.
  `bin/build-docs` still reads a `subsets/` root and excludes it from the corpus totals, and
  `app_section --selftest` skips its subset check when none exists, so a new subset needs only its
  directory, an `ARTEFACTS` row and a `verify` matrix entry. While it existed it sat in `verify`
  and not in `pipeline`, so `build_report --check` never ran on it and its corpus-wide footnote
  had to be rebuilt by hand every time a session landed (nine times); a new subset has the same gap.
- **Landing a session hand-pins the three forecast globs.** `bin/add-session-dates` appends the date
  to every bracketed list of bare dates (its header; the command comment above says the literals
  beside those lists are still measured by hand). `pipeline/sim/forecast-corpus.test.ts`,
  `forecast-facts.test.ts` and `forecast-access-class.test.ts` discover `sessions/*` with
  `readdirSync`. After the forecast artefacts are emitted, write the new session into
  `forecast-corpus.test.ts`'s per-session maps (`PINNED_TOTALS` and the maps beside it), into
  `forecast-facts.test.ts`'s `PATH_OPENED` (one row per directory on disk), and into
  `forecast-access-class.test.ts` (`ACCESS_CLASS` when the sweep finds a new member, and the
  `SESSIONS.length` pin, which counts directories).
- **Every job but the two matrices (`verify`, `pipeline`) is repo-wide, and `bin/verify-repo` is what
  runs them** (twenty of the twenty-two on 2026-10-28, when the `lean` job landed — main already held 21 jobs while this read 「20」; eighteen of the twenty on 2026-10-16; this read 「Sixteen」 until then, and was already
  one short at nineteen jobs — derive it as the job count less two, never carry it). `bin/new-session`
  covers steps 1-7 of adding a session (step 6 runs the five bun sim emitters — forecast, opener, attack, finesse, replay — then pc-miss, whose Rust solver builds on first use, then cspin-miss only when `CC_COACH` names a built cold-clear coach binary, and says so loudly when it does not); `bin/verify-session` takes ONE artefact directory and every
  gate it runs is internal to it. Until 2026-08-23 nothing ran `cross-extractor`, `leave-one-out`,
  `intense-round-corpus`, `typescript`, `spec`, `oracle-image`, `preregistrations`, `manifest` or
  `coverage` — only `docs`, via `bin/build-docs --check` — so the last mile of adding a session was
  discovered from CI rather than locally, which on 2026-08-20 cost three push→CI→fix cycles for
  four failures that were all reproducible in minutes.

  `bin/verify-repo` closes that, and **the way it holds is the part to keep, not the fact that it
  exists**: it does not carry a list of commands, it READS the workflow files and runs each job's
  own `run:` blocks. A list would have been the eleventh hand-maintained list in this repo and it
  would go stale in the direction that reads green. So every job must appear in its `PLAN` — run at
  a tier, or excused by a named predicate with a reason — and six things are errors rather than
  skips: a job in CI that `PLAN` does not name, a `PLAN` entry no job answers to, a step skipped by
  a name no step has, a step carrying an `if:` nobody decided, a step whose `${{ }}` cannot be
  resolved here, and a step reading a `$GITHUB_*` / `$RUNNER_*` variable the script does not supply.
  A plain new `run:` step, by contrast, is **absorbed silently and runs**, and there is a control
  asserting exactly that, because it is what tells derivation from copying. `workflow-plan` is the
  CI job that checks all of it, because a script standing in for CI that CI does not check is the
  manual-only gate this repo has now paid for three times.

  ```bash
  bin/verify-repo               # every repo-wide gate a push would run
  bin/verify-repo --fast        # omit the slow tier (coverage, oracle-image)
  bin/verify-repo --weekly      # add the schedule-only jobs and steps (mutation, coverage-round)
  bin/verify-repo --sessions    # add the `verify` and `pipeline` matrices, from the workflow's own lists
  bin/verify-repo --only docs   # reproduce ONE red job, whatever its tier
  bin/verify-repo --check       # completeness only: is this script still CI's equal
  ```

  **`RUNNER_TEMP` is why "run the workflow's own commands" is not free.** The `pipeline` job's Dafny
  step reads it, and under `set -u` a local run dies with `unbound variable` — which is how the first
  `--only pipeline` failed all seven sessions in nine seconds. The runner-provided variables with an
  honest local equivalent are supplied (`RUNNER_TEMP` → a scratch dir, `GITHUB_WORKSPACE` → the repo,
  `GITHUB_ENV`/`GITHUB_PATH`/`GITHUB_OUTPUT`/`GITHUB_STEP_SUMMARY` → scratch files, `GITHUB_EVENT_NAME` → `schedule` under `--weekly` and `push` otherwise) and **any other
  `$GITHUB_*` or `$RUNNER_*` reference is a completeness error**, so the next one is refused up front
  rather than dying halfway through a matrix.

  Two things it deliberately does NOT do. `oracle-image` needs an aarch64-**linux** runner, so on a
  Mac it is named as skipped rather than quietly dropped — every unrun job, unrun step and toolchain
  version that differs from the workflow's pin is printed in the summary, because a run that covered
  less than it claimed is the failure the tool was written to stop. And it does not replace
  `bin/verify-session`: `--sessions` runs the two matrices, but the default does not, and the
  summary says so.

  **The `pipeline` matrix is where `bin/verify-session` turned out to be narrower than CI**, found
  while writing this: `verify-session` runs 7 gates over an artefact directory, while CI's
  `pipeline` job runs 18 steps per session — `build_report --check`, `check_prose_figures`,
  `check_generated_css`, `check_finesse_denominator`, `check_badge_links`, `check_report_shell`, the
  forecast/opener/wiki section gates and `check_smt` are in the second list and not the first. That
  is not a bug in `verify-session`, whose scope is deliberate, but it does mean **`bin/verify-repo
  --sessions` is the only local command that runs everything a push runs**.
- **A figure with a renderer is PASTED, never typed.** `check_equiv_coverage`, `check_intense_corpus`
  and `check_loo` each emit their published blocks (`--render`), and the renderer and the parser
  live in one file so a reword is a one-place edit. Hand-editing one of those sentences can
  disable the gate that checks it: on 2026-08-20 a scope caveat added to this file's per-session
  coverage line — honest, because the session's artefact genuinely did not exist yet — broke the
  single-line match `check_equiv_coverage.DOCS` anchors on, and the gate went from checking six
  figures to checking none. **When a required artefact is missing, generate it rather than
  documenting its absence**; the caveat is only correct when the artefact cannot yet be produced.
  **Do not write that line's anchor token anywhere else in this file.** The spec matches the
  FIRST line carrying it, so a mention shadows the real sentence and the gate fails to parse —
  which is how this very bullet broke it on 2026-08-23, one paragraph after describing the
  hazard. Quote the rule, never the token.

  **A sentence beside a table is gated by a MARKED FRAGMENT, not by an anchor regex, and the
  difference is what the paragraph above keeps failing at.** Since 2026-08-23 the four counts
  in the equiv-coverage prose — how many sessions sit below the ≥85% gate, which ones, and how
  many lose coverage to the second family at each of the two granularities — sit inside inline
  HTML-comment pairs whose contents `check_equiv_coverage` byte-compares against its renderer.
  An anchor regex could not do it: this repo's own dated sections carry EARLIER VERSIONS of both
  sentences (ROADMAP.md's 2026-08-15 block says 「three of six sessions」 and 「Five of six
  sessions lose coverage」), and `paragraph()` takes the first match, so the gate would have
  checked the historical paragraph and passed the live one. The rule the markers enforce is
  **exactly one pair per document** — not "at least one" — which is the shadowing hazard turned
  from a written warning into a red build. It fired within a minute of being written, on the
  ROADMAP section documenting it, because the example spelled a real fragment name. Use a
  placeholder when writing one down. And note what this buys over 「quote the rule, never the
  token」: the marker is enforced, the rule is not.
- Report prose is Hong Kong colloquial Cantonese, traditional characters. `build_claims.py`
  asserts no simplified glyphs; reviews have repeatedly caught 净/实/约 slipping in.
- **Closing a ROADMAP item means striking it AT ITS ORIGINAL SITE, not only writing a new dated
  section.** An audit on 2026-08-16 found **six** items filed as open that were already done in
  committed code — 最癲一局 items 4 and 5, Re-classified item 7 (done the same day it was filed
  "not yet actioned"), the `cc-movegen` standing gate, the `## P5 — in progress` header contradicted
  by its own body 266 lines later, and Original TODO item 2 (false for eighteen days) — plus one
  obsolete item arguing about a mechanism that had been deleted. Every one has the same shape: the
  closure landed in a NEW section or in a commit message, and the original entry was never touched.
  A commit message is not documentation; nothing re-derives it. **A DONE record that repeats a wrong
  reason is worth less than none** — item 7's justification for its `<= 3` bound was measurably false
  in both the item text and the commit that closed it.

## 冇第二份 — a number whose only home is this prose

**A figure whose only copy is here has nothing to disagree with it, so it cannot go stale loudly.**
It goes stale silently, stays published, and reads exactly like a measurement until somebody happens
to re-derive it by hand. Every other class of drift in this repo announces itself — a ledger stops
being byte-identical, a lemma stops verifying, a gate goes red. This one has no announcement
mechanism at all, which is what makes it the hardest class the document carries.

Four instances, all live as of 2026-08-19, and they are not the same kind of thing on the surface:

| | what it was | how it failed |
|---|---|---|
| the repertoire ranges | Honey Cup 17-25, MS1 11-25, TKI-3 5-8 | **two of three already false when 08-14 landed**; five days published. `grep` confirms no file in the repo ever contained them |
| ~~the `cavity ≥ 1` band~~ | 74.6-77.0% | nothing recomputed it; it survived only because 08-14 tied 08-09 at one decimal. **CLOSED 2026-08-24**: `donation.ablation` in each artefact carries the session's own counts and `pipeline/check_donation_bands.py` renders all three bands. The band it replaces was `29-34%` — wrong at both ends and **pinned inside seven byte-identity-gated artefacts**, which is the sharpest form this class takes: re-emitting reproduced the wrong string exactly, so every gate agreed with it |
| the raw-DS AUC series | 68.4 · 62.0 · 81.2 · 83.0 · 64.0 | quoted from a probe; stopped at five sessions and nothing said so |
| ~~the `760` numerators~~ | 183, 257, 245, 201, 650/750 … | correct when written, silently wrong the moment the corpus reached 900. **CLOSED 2026-08-23**: `analysis/stat_sources.py` re-derives all 28 of them and `pipeline/check_stat_sources.py` gates the sentences. They were the hardest row here because **every one carried an honest caveat** — 「measured over the first six sessions, not re-run at 900」 — and a caveat cannot go red |
| ~~the R statistics~~ | slopes, CIs, p's, the SD fall, the cut-off band | the only family whose producer ran in NO workflow and no `bin/` script, so its figures could not even be re-derived without remembering to. **CLOSED 2026-08-23**: `analysis/rate_records.R --json` writes a committed artefact, `records.py` reads it instead of holding copies, `pipeline/check_rate_records.py` gates the eighteen sentences. THREE of them were already wrong — the band (VS's quoted for a claim naming APM), 約262.6 (the rounded value this file's own 約 section names as the mistake), and twenty-six lines of four-session figures in `generators.py` beside the `QUALIFYING_MS` they justify |

**A gate can have the same defect, so "it is checked" is not the test.**
`expect(out).toBe(sum(width_ge_3))` in `openers.test.ts` looked like a gate and was arithmetic
standing in for the empirical claim "no ≥3-wide hit is ever in an opener" — true only while
`in_opener` was 0 everywhere, so it was a tautology of the data it was written against, and it broke
on the day that stopped being true. The question is never "is there a check", it is **"what would
have to change for this number to be recomputed"**.

The corollary, and it is where to look next: **the remaining exposure is concentrated wherever a
figure was quoted from a probe that was never committed.** A probe that ships an artefact leaves
something to diff; a probe run once and discarded leaves a number in prose and no way back to it.
So before writing a figure here, ask what re-derives it — and when the answer is "nothing", either
point at what does (a committed artefact, a test, a generator) or say plainly, in the sentence
itself, that it is hand-measured and must be re-measured. Both of those are done for each of the
four rows below; a bare number is not.

**A count measured against a pinned SET is void the moment that set changes.** The fifth instance
arrived while this section was being written, and it is the one that should worry a reader most.
`forecast-access-class.test.ts` carried 「20 planted, 16 killed, 4 survive」 in its header — a
mutation score measured on 2026-08-16 against an `ACCESS_CLASS` holding two entries. 2026-08-19
added two more, and the score silently became a statement about a file that no longer existed.
**That file already knew.** It carries a paragraph warning against exactly this, and the warning
did not prevent the recurrence, for the reason the whole section is about: *prose cannot fail*.
The header now says which five mutants were re-run and which fifteen were not. The actionable
rule: when a pinned set changes, every count measured against the old set is void until it is
re-run or explicitly scoped to the set it was measured on.

**The sixth instance is a claim's PROSE saying more than its spec proves, and it survived nine
sessions because the case that falsifies it had never occurred.** `series_result` built its
sentence with `champ = max(w, key=…)` and asserted 「{champ} 攞低個系列」. Its spec pins the two
match-win counts and nothing else, so on 2026-09-10's 4-4 the predicate evaluated True, the lemma
verified, `check_smt` found no surviving mutant and the proof map read 86/86 — **every gate in the
repo agreed with a false sentence**, because no gate in this repo reads the Cantonese. This is the
`29-34%` shape with the byte-identity gate swapped for the whole proof chain: a verifier certifies
what the spec says, never what the prose beside it says.

Two things generalise. **A claim whose prose adds a word its spec does not carry is unfalsifiable
by construction** — 攞低, 全面壓住, 最, 淨係 are all this shape, and the screening question is the
same one the section above asks: *what would have to be true for this to fire?* If the answer is
「nothing the spec mentions」, the word belongs in the spec or nowhere. And **a branch no session has
ever taken is not tested by nine green sessions**; it is untested. `match_rate_dominance` carried
the identical defect one function away, does not fire on 09-10, and was fixed in the same commit
precisely because a corpus that has never drawn is not evidence that the draw branch works.

**The seventh instance is the one this section makes MORE likely, and it landed on 2026-09-10's own
write-up.** Seven figures in this file went stale in the same pass that updated their neighbours:
「3 of the 114」 PCO-window clears, the whole-round T-spin total in the gate-figure aside (6599),
the cave's differing-board row (19 of 19), 全消's 「3 of 124」, PC's pooled AUC quoted out of the
block above (50.67 over 450), and two 「seven sessions」 that are ten. Every one sits in a paragraph
whose OTHER figures are marked fragments, and the gates went green because the gates only read the
markers. **The figures in this bullet are the STALE ones as found, deliberately without their
replacements beside them** — the first version of this paragraph printed 「now 4 of 138」, 「now
7282」, 「now 24 of 24」 and 「now 51.66 over 634」, every one of which was itself stale one session
later, so a record of a correction was generating the very class it records. Read the live values
at their own sections; this bullet is a list of what went wrong, not a table of what is true.

**A gated fragment beside an ungated one makes the ungated one harder to see, not easier.** A
paragraph with markers in it reads as a checked paragraph; the green build is evidence about the
marked spans only, and the eye takes it as evidence about the prose. That is the reverse of the
usual 冇第二份 shape — there the figure is alone and obviously unbacked, here it is camouflaged by
a neighbour that IS backed. The actionable rule: **when a marked fragment's value changes, re-read
the whole paragraph for unmarked numbers that move with it**, because the gate that just went green
did not. And the one that changed the underlying claim — the PCO numerator moving 3 → 4 — is why a
digit swap is not enough: that paragraph's argument was 「the numerator did not move」, so the
sentence had to be rewritten rather than corrected.

**The eighth instance is a sub-class the previous seven do not cover, and it is the cheapest one to
prevent: a COUNT taken over a LIST printed in the same paragraph.** Two were found on 2026-09-11's
pass, both about the within-player APP separation series, and both wrong for more than one session:
「Three of ten with pinglamb wider」 (it was five of ten) and 「09-10 makes it three in a row」 (it
was two). The series they summarise is printed three lines above them, so both counts were
falsifiable by reading upward, and neither was. A third of the same shape sat one section away:
「APP … higher in rounds won than lost in 14 of 14 player-sessions」, a seven-session count still
standing at ten, where the quantity is simply twice the session count.

What makes this class distinct is that **the evidence is already in the document and the reader's
eye treats the count as a summary of it rather than as a separate claim.** An ordinary 冇第二份
figure has nothing to check it against; this one has everything to check it against and still goes
unchecked, because summarising is what a sentence after a list appears to be doing. The actionable
rule: **a count over a list in the same document is re-derived from the list, never carried** — and
when the list is a per-session series, prefer a form that cannot drift (「N of the twelve」 with the
series beside it) over one that can (「three in a row」, which is a claim about ORDER that a new
session can falsify from either end).

**2026-09-17's pass found two more of that eighth class, and the second is the worst instance the
document has held, because the list contradicting it was four lines away.**

* 「pinglamb leads attack per piece in every match」 **held in eight of ten sessions and this is one
  of the two where it does not.** It was five of ten and 09-10 was one of five. The bullet two
  paragraphs above it lists 08-19's three smallest per-match gaps as 「−10.13, −0.98, +0.72」 — two
  of them negative, i.e. two matches where yachi leads, in a session the count treats as having
  none. The document contained its own refutation and the count was still carried for two sessions.
* the topout bullet carried **two copies of its own series**, a stale ten-value one mid-paragraph
  and a live eleven-value one below it. Neither was wrong when written; the first simply stopped
  being updated when the second was added, which is how a paragraph comes to disagree with itself
  without either half ever being edited incorrectly.

**The generalisation those two force is about REDUNDANCY, not about counting.** The eighth class as
first written assumed the list and the count sit adjacent, so 「read upward」 was the remedy. Neither
of these is adjacent: one is four lines and a paragraph break away, the other is a duplicate of the
very list it disagrees with. So the remedy has to be structural rather than attentional — **a
quantity gets ONE home in this document, and a second copy is a defect on sight, even when both
copies are currently correct.** The second copy is what makes the first unfalsifiable by reading:
a reader who checks one has no reason to suspect the other exists.

**A third arrived in the same pass and it is the sharpest instance the class has, because it sat
one line from a GATED fragment and survived four sessions anyway.** README.md and ROADMAP.md each
close the equiv-coverage section with 「a floor all eight pass would sit at 60%」. 「Eight」 was the
session COUNT, written on 2026-08-25 when there were eight; the sentence directly above it carries
`equiv:gate-count`, which is rendered and byte-compared on every push and has since moved
eight → nine → … → **nine of the twelve**. So a marked fragment and an unmarked number sat in
adjacent lines, both saying 「eight」 for one session, and then only one of them moved. Four
sessions passed. **2026-09-12's pass was specifically hunting this class and did not find it** —
which is the point worth keeping, not the fix.

Two things this adds. **The gated neighbour is what hid it**: 「eight」 beside a green fragment
reads as checked, and the rule 「when a marked fragment's value changes, re-read the whole
paragraph」 was written for exactly this and still needs a human to run it. And **the number was
not a summary of anything** — it is a session count, so it belongs to the class the previous
bullet names: re-derive 「N of M」 from the corpus, never carry it, and that applies to an M
standing alone just as much as to the N in front of it.

## Front-end traps in report.html (each one shipped a silent bug)

- **A generated section's `<style>` is injected into the body, so at equal specificity it beats
  the report's own stylesheet.** 全場之最 defined `.rec-grid` for its tile grid; 建議 had used
  `.rec-grid` for its two-column layout since long before, and the coaching columns silently
  collapsed into narrow auto-fit ones — the new section itself looked perfect, which is why
  eyeballing the section you just added does not cover this. Name generated classes with a
  section-specific prefix (`sr-`, `rt-`) and scope the rules under the section id.
  `pipeline/check_generated_css.py` is the gate: it fails any selector that could match an
  element outside its own region.
- `--accent` is defined **only** on `.match-card[data-winner=…]`. It resolves to an empty
  string everywhere else, which silently invalidates any `color-mix()` using it — that
  painted invisible bars and an unstyled card border. The round-table section carries its
  own `--rt-accent`.
- **Sticky cells must be fully opaque.** The player tints are translucent; a translucent
  sticky cell lets the scrolling columns show through, printing stat values on top of the
  pinned player name. Paint the tint as `background-image` over an opaque `background-color`.
- **`data-v` must be computed before any markup is wrapped around a cell value**, or the sort
  key becomes the markup — this broke sorting and the summary means on the four barred columns.
- Build the column-name→index map from **one** header row. Querying across all tables lets the
  last table's indices win, putting every lookup past the end of a row.
- Scores render in **player order** (`players[0] : players[1]`), never champion-first — that
  reversed the meaning on the site index once.
- **An unresolved badge is indistinguishable from a pending one.** `check_badge_links.py`
  is now the gate, and it reads `expandShorthandBadges`' regex out of the report rather
  than assuming one, because the failure was that regex being narrower than the prose.
  Both mutants are killed: a typo'd `data-claim`, and the expander narrowed back to
  `[CR]\d{3}`. It renders `⏳ G014` linked
  to an anchor that does not exist, which reads as "still being proved". Two ways that
  happened on 07-28, the first session whose prose cites generated claims: the claims island
  listed only the hand ledgers, and `expandShorthandBadges` matched `[CR]\d{3}` so `<b>G004</b>`
  in match-card copy stayed literal text. `appendix._rows` now includes every ledger the
  session's committed `claims-proof-map.json` covers — a rule that leaves 07-22 at 54 rows and
  07-24 at 52 while giving 07-28 all **96** — its `claims-proof-map.json` holds 96 entries, its
  appendix 96 data rows (`<tr>` in the region, less the header) and its island 96 claims, which is
  the rule holding exactly. It said 83 until 2026-08-17, and 83 was correct when written: the proof
  map held 83 entries that day. The rule is "every ledger the proof map covers", so its output
  tracks the map and a number written beside it does not — and `claim_cards.load` falls back to
  that map when a
  ledger has no `<stem>-proof-map.json` of its own, which is what made the round table's
  verdict cards show 待證 for claims the verifier had proved. Counting `.badge[data-status]`
  in the DOM does **not** catch either one; both were found by reading a screenshot.
- The `.ttrm` files are single-line JSON; `.gitattributes` marks them `-diff linguist-vendored`.

## Perturbation is in place now, and that trade needs a guard

Two gates ask *"if I change this one datum, which claims flip?"* — `claims/equiv.py` 4 440
times per session (7 019 on 07-22) and `check_rate_coverage.py` up to 164 times. Both used
to answer it with `copy.deepcopy(facts)`, rebuilding a 300-480 KB object graph to write one
integer: 76.5 million deepcopy calls per `equiv` run, 88 % of its wall clock.

`pipeline/perturb.py` replaces that with **make/unmake** — write in place, evaluate, write
the old value back. Same mutants, O(1) instead of O(|facts|). `equiv` went 51.8 s → 13.9 s
on 07-22, output byte-identical.

**What it costs is the one thing deepcopy gave for free: the original cannot be corrupted.**
A sweep that restores 4 439 of 4 440 sites leaves every later mutant on a wrong baseline,
prints a plausible coverage figure and exits 0 — and for `check_rate_coverage` the drift is
in the direction that makes the gate *pass*, hiding a hole rather than inventing one. So
both callers fingerprint the tree either side of the sweep and assert it came back, and
`pipeline/test_perturb.sh` plants a disabled restore to prove that assertion fires. Do not
delete the fingerprint because it "obviously can't happen" — it is the only thing standing
where deepcopy's structure used to.

Preconditions, neither enforced at runtime: the code inside the `with` must not mutate
`facts` (both callers `eval` a pure comparison), and a write must name a container and key
that already exist.

`equiv.py`'s truth vectors are **bitmaps**, not lists — `defined` and `value`, one bit per
mutant, so three-valued logic survives (`defined ^ value` is "decided and False"). The
pair-coverage search is O(|hand| × |gen|²), which was 167 M interpreter steps in one
generator expression; as `&` over ~110 machine words it is free. `implies`, `==` and the
conjunction all changed representation — anything new that consumes a truth vector must go
through `Vec`, which is why the old list-shaped `truth_vector()` was deleted rather than
left for reuse.

**`equiv` evaluates only the claims that can observe a mutant — the relevance index.**
Every mutant used to evaluate every claim, and most of those evaluations provably return
the pristine verdict: the mutant writes no key the predicate spells. **How many is printed by
every run, per mode and corpus-wide (`equiv.evals_line`), and typed nowhere** — the share this
paragraph first carried was a guess, wrong by a factor of two on the evaluated side, with three
more copies in the code; a share is exactly the figure 冇第二份 says to point at, not to type. `pipeline/claims/readset.py`
labels each write by the key it writes (a score-dict write by `score`), maps each label to the
claims whose predicate subscripts it, and the sweep evaluates only those; every other bit is
the pristine verdict, and a vector is built from the sparse exceptions (`Vec.from_sparse`).
Exact under four premises — pure deterministic predicates whose pristine run cannot raise; a
field slot observable only through `Subscript(Constant k)`; every `python_check ==
spec.to_python(spec)`; a control-flow change moves which PLAYER is read, never which key — and
each is checked on every run: **G1** the renderer equality, **G2** an AST kind system
(`readset.audit`) under which a container may only be subscripted, iterated, `.values()`-ed or
`len()`-ed, **G3** every write label in a closed set and never a player name, **G4** pristine
verdicts are bools, **G5** a stratified shadow sample that evaluates every claim and fails if
one outside the index moved. **A predicate outside the whitelist is a build error, not a slow
path** — a new spec operator fails `IndexUnsound` until `audit` and its selftest admit it.
G5 is a tripwire and not the proof; the proof is `python3 -m pipeline.claims.equiv --selftest`,
which runs `equiv_reference.py` — the exhaustive sweep, frozen verbatim and never optimised —
against the indexed one and requires the whole result dict AND every claim's `Vec` to be
identical, then plants defects (a dropped label, a raw score key, a dropped reader, an
inverted pristine fill, an off-by-one move offset, a dropped chunk, a disabled restore, two
out-of-grammar predicates, a hand-reformatted one) and fails unless every one is killed. Both
CI jobs run it first. Sessions are measured as one deterministic process pool
(`equiv.measure_many`: one task per single-value sweep, two-site families cut into
contiguous chunks the parent proves tile the family); `--jobs` changes the schedule, never a
byte. Its per-process session cache is keyed by a digest of the input files' CONTENT (a
path-only key silently re-measured a stale ledger on a second call in one process), and the
timings it prints are `process_time` CPU, not summed wall intervals labelled as CPU. The cost figures live in `equiv-coverage.yml`'s timeout comments, with what produced
them — not here.

**`check_dead_consts` tokenises once instead of searching per const** (9.1 s → 0.04 s, 206×).
It was `re.search(rf"\b{n}\b", body)` for each of ~4 700 names over ~600 KB. Aho-Corasick
(CACM 18(6), 1975) is the general answer, but every pattern here is `\b<word>\b` over `\w+`,
and `\b` *is* a token boundary — so a `set` of `re.findall(r"\w+", body)` gives the identical
answer in one pass. The hazard is that a tokeniser which is too generous prints exactly what
a clean run prints, so `--selftest` plants prefix and suffix substrings (`abc` against
`abcd`) that a naive containment check would wave through. It runs before the gate in CI.

**A profiler share is not a wall-clock share.** `cProfile` said deepcopy was 68 % of
`check_rate_coverage`; removing it gained 1.4×, because per-call instrumentation inflates
millions of tiny recursive `deepcopy` calls far more than it inflates one `eval`. Profile to
find *where* the time goes, then time the change to find out *how much*.

## Known remaining work

1. One `innerHTML` assignment left in `report.html`, and it is the legitimate one: the
   match-card body expands authored prose carrying badge shorthand (`<b>C001</b>`). The other
   two are gone — the match-card score builds nodes, and the appendix row builder was deleted
   with the section it served. Re-verify after touching anything near them by running the gate —
   `python3 -m pipeline.check_badge_links sessions/<date>/report` — which resolves every citation
   against the claims island and prints its own counts. **Not by comparing a badge count**: the
   "110" that used to sit here matched no report on any measure, and there are two measures that
   disagree by design. `data-claim` *occurrences* in the document run 77 / 88 / 96 / 111 / 119 / 119
   over the first six sessions — 08-19 is not on that list because its prose is still being written,
   which is exactly why the list is not the instruction
   (`grep -o 'data-claim=' report.html | wc -l`; `grep -c` counts lines, and
   this file puts many on one). The gate counts **distinct cited ids** and prints 43 / 40 / 49 / 55 /
   56 / 57 badge plus 20 / 23 / 27 / 33 / 31 / 48 shorthand `<b>C001</b>` citations — lower because a
   claim cited three times is one id. No single number was ever right for more than one session, so
   the instruction is to re-run the gate, not to match a figure. The appendix's 54 / 52 rows for
   07-22 / 07-24 do check out (`<tr>` inside the appendix region, less its header).
2. ROADMAP P5. **The report body is fully generated** (`pipeline/build_report.py`,
   CI-gated with `--check`): hero/scoreboard, 戰況, 數據對決, 關鍵時刻, 全場之最, 建議, the
   appendix, and the `chart-data`, `match-copy` and `claims-data` islands, plus the round
   table from its own generator. That sentence was first written while 戰況 was still
   hand-written — it had been checked by counting `SECTIONS` entries rather than by
   scanning the document. `pipeline/check_report_shell.py` now scans the document, so the
   claim is enforced instead of asserted.

   **P5 is done.** `bin/new-session` emits the report too (`pipeline/skeleton.py`): raw
   replays in, a complete rendering report out, with every generated region filled and
   TODO prose files to write into. A session no longer starts by copying the previous
   one's report.html — which is what had been silently propagating stale constants
   between sessions. Step 7 never touches an existing report.html, and step 4 never touches the Dafny or proof map of a session that has hand claims.

   What a person still writes by hand: the five `prose/*.json` files, `narrative-beats.md`
   / `recommendations.md`, `hand_claims.py`, and the `<title>` — the only string in the
   document no generator owns.

   **Nothing in the pipeline is bound to the players' names any more.** The last one was
   `build_round_table.py`, whose `tr[data-who="yachi"]` bar-tint and filter rules matched
   nothing for any other pair — the bars fell back to grey `--muted` and no gate noticed,
   because the table still rendered. Those four rules are derived per session now
   (`player_css`), and the filter classes are positional `f-p1` / `f-p2`. The colour
   tokens stay `--yachi` / `--pinglamb`: the shell defines them as aliases of `--p1` /
   `--p2`, and pointing at the slots directly would break the four committed reports whose
   `:root` predates the aliases — the `--accent` trap again. `report.html` carries the shell and marker pairs, nothing
   else. What remains of P5 is the skeleton, so `bin/new-session` emits a report instead of
   expecting one copied from the previous session.

   **Moving prose into a file can narrow a checker.** `check_prose_figures` enumerated
   `hero.json` and `matches.json` by name, so lifting 關鍵時刻 into `prose/moments.json`
   took its figures out of the scan — the region left behind is generated and therefore
   skipped, and the new file was on nobody's list. The count went 102 → 98 and nothing
   said so. It now walks `prose/*.json` and every string leaf in them, which also picked
   up fields nobody had enumerated. When adding a prose file, check the figure count goes
   UP. Add each as a new entry in `SECTIONS`; the marker region and the
   drift gate come for free.

   A `SECTIONS` entry may keep pre-existing markers instead of the standard pair — the
   `claims-data` island does, because things locate it by those comments (`check_prose_figures`
   skips it by them).

   A section that cites claims uses `pipeline/claim_cards.py` — one loader for ledger + proof
   map, so every section agrees on what "verified" means. `round_operand()` reads a figure out
   of the claim's own spec (the operands of the proved equality) rather than re-deriving it
   from `facts.json`; a spec of another shape returns None so the section skips the claim
   instead of inventing a number. Number formatting lives in `pipeline/fmt.py` and **floors**,
   because 約 has to mean "at least this much" everywhere.

   The split every section follows: numbers from `facts.json`, words from
   `<report_dir>/prose/*.json`. Prose is inserted as raw HTML because it legitimately contains
   `<span class="hl-y">` and badge spans — derived values are escaped, prose is trusted, and
   each loader runs the same simplified-glyph check as the claim generator.

   Editorial constants belong in prose, not in the script: `hero_match` (which card gets the
   spotlight) and `score_claim` (the badge on every card's score) were `m.index === 7` and a
   literal `data-claim="C026"` inside each report's inline JS, which is a large part of why the
   script could not be shared between sessions.

   **The inline script is still player-hardcoded** — ~110 occurrences of `yachi`/`pinglamb` in
   colours, keys and labels. The card renderer and the small multiples now read `CD.players`
   by position; the rest is the report-skeleton step's job, not something to chip at.
3. `sessions/2026-07-24/proof/` is a *second, lighter* report with its own 20-claim proof layer.
   It is a cross-check, not a published report — every fact in it is covered by that session's
   full report. Keep it gated by CI; do not resurrect it onto the site.

   **What made it a cross-check was unenforced until 2026-08-16.** `bin/verify-session` takes ONE
   artefact directory and every gate it runs is internal to that directory, so `proof/` and
   `report/` both went green while describing the same night differently — and the only thing
   keeping them together was somebody remembering to re-extract `proof/` whenever `report/` moved
   (most recently for the apm/pps/vs change on 2026-08-15; it was remembered, and nothing would
   have said so otherwise). `pipeline/check_cross_artefact.py` is the gate: 6 012 shared values,
   globbed over `sessions/*` so a second artefact anywhere is covered without an edit, and no pair
   at all is a failure rather than a quiet pass. The two schemas genuinely differ — `report/`
   carries 30 per-player fields `proof/` never had — so the gate **names** every uncompared field
   instead of silently intersecting, and separates a FIELD on one side only (tolerated, named)
   from a RECORD on one side only (a missing match, round, player or garbage event — a failure).
