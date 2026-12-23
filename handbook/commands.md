# Commands (full list)

The whole command list that stood in CLAUDE.md until 2026-12-22. CLAUDE.md keeps the everyday ones.

## Commands

```bash
bin/new-session sessions/<date> <replay-dir>   # extract → claims → Dafny → verify → proof map
bin/verify-session sessions/<date>/report      # re-run all gates (MUTATION=1 adds mutation test)
bin/build-docs [--out <dir>]                   # render the Pages site (default docs/, git-ignored; CI deploys it)
CC_COACH=<cc-coach binary> bin/new-session …   # also builds sim/cspin-miss-facts.json (without it: no C-Spin 冇砌 section, said loudly)
bin/session-todo sessions/<date> [--jobs N] [--corpus]  # read-only: what the corpus-wide gates still need after a session lands (--corpus adds emit-corpus --check)
bin/add-session-dates <date> [--check]          # append a new session's date to every full-corpus test list (the per-session literals beside them are still measured by hand)
bin/emit-corpus [--check] [--only <name>] [--jobs N] [--list]  # re-emit every analysis/*.json in dependency order (--all adds the constructed ones; --check writes nothing)
bin/verify-repo --session <date>               # the repo-wide gates plus both matrices for that session only
bin/verify-repo --only verify --only pipeline --session <date>  # just the two per-session matrices for it
bin/verify-repo --jobs 4 [--changed] [--timings t.json]  # run jobs in parallel (verify matrix stays serial); --changed skips a job whose input closure is unchanged since a local green run
bin/verify-repo --audit-inputs --only <job>    # run under strace; fail on a file opened outside the job's derived input closure
bin/input-hash hash <job> [<matrix value>]     # the closure digest CI's `Input gate` step looks up (gate/record/audit are CI's)
bin/build-docs --only <date> --out <dir>       # render one night's report + replay page only (preview; --check refuses it)
node tools/site-check/check.js <site-dir> [--shots <dir>]  # drive a rendered site at 390 px (Playwright): errors, links, nav, replay, tiles
node tools/site-check/selftest.js <site-dir>   #   its mutants: one planted defect per check, every one must be reported
bin/session-loop <date>                        # rebuild one session's report and run its per-session gates (read from verify.yml)
bin/fold-hand-claims <date> [--no-dafny]       # refold hand claims: one Dafny pass, proof map, equiv for that session
bin/paste-fragments [--check] [--only <name>]  # run every --render and paste each marked fragment in place
bin/derive-doc-numbers <date>                  # read-only: the hand-typed per-session doc figures, re-derived
bin/build-cc-coach [--path]                    # build/cached cold-clear coach; bin/new-session uses it as CC_COACH by default
python3 -m pipeline.build_report sessions/<date>/report         # regenerate the derived report sections
python3 -m pipeline.build_report sessions/<date>/report --check # CI gate: fail if they drifted from facts.json
python3 -m pipeline.video_snap sessions/<date> --video <mp4> --id <id> --write  # snap every round to a GO (refuses an ambiguous window)
python3 -m pipeline.video_verify sessions/<date> --video <mp4>  # mandatory: in-game win counters AND opening piece sequence (VOD NEXT vs replay seq) at each play_start, plus win counters at each 落 T 之前 moment; max_snap_s is not this check
python3 -m pipeline.video_snap --selftest
python3 -m pipeline.video_verify --selftest
python3 -m pipeline.check_prose_figures sessions/<date>/report   # CI gate: every 約-figure is floored
python3 -m pipeline.check_proof_links sessions/<date>/report      # CI gate: every badge's lemma exists
python3 -m pipeline.check_generated_css sessions/<date>/report    # CI gate: generated CSS stays in its region
python3 -m pipeline.build_round_table sessions/<date>/report   # regenerate the 逐局全數據 section
python3 -m pipeline.claims.build_claims <facts> --out <ledger> # generated ledger
python3 -m pipeline.codegen <facts> --claims <ledger> --outdir <dir>
python3 -m pipeline.claims.equiv <facts> --hand <ledgers...>   # coverage by exhaustive mutation
python3 -m pipeline.claims.equiv --selftest [--selftest-round]  # the relevance index vs the frozen oracle
python3 -m pipeline.codegen_smt <facts> --claims <ledger> --out <dir>/claims.smt2
python3 -m pipeline.check_smt sessions/<date>/report --regen --mutate 12
python3 -m pipeline.check_dead_consts sessions/<date>/report
python3 -m pipeline.check_mutation_ladder   # CI gate: mutation_test.sh's escalation ladder
python3 -m pipeline.check_mutation_ladder --selftest   #   still covers check_smt's
python3 -m pipeline.check_rate_coverage sessions/<date>/report  # CI gate: short rounds' rates still pinned
python3 -m pipeline.check_badge_links sessions/<date>/report    # CI gate: every badge citation resolves
python3 -m pipeline.check_report_shell sessions/<date>/report   # CI gate: no hand-written <section> in the body
python3 -m pipeline.check_cross_artefact             # CI gate: two artefacts of ONE session agree
python3 -m pipeline.check_cross_artefact --selftest  #   its mutants (8 planted, 4 controls)
python3 -m pipeline.check_repo_paths              # CI gate: every repo path cited in pipeline/ bin/ tools/ workflows is tracked
python3 -m pipeline.check_repo_paths --selftest   #   its mutants (tree and git modes, exceptions, bad argv)
bin/dafny-memo <file.dfy>... [-- <dafny args>]  # dafny verify, replayed from DAFNY_MEMO_DIR for identical bytes
bin/dafny-memo --selftest                         #   its fake-dafny cases
python3 -m pipeline.check_runner_share           # CI gate: research workflows cap their hosted jobs (max-parallel) and share one concurrency group
python3 -m pipeline.check_runner_share --selftest #   its mutants
python3 -m pipeline.check_finesse_denominator sessions/<date>/report  # CI gate: every per-piece rate names 每粒
python3 -m pipeline.check_finesse_denominator sessions/<date>/report --selftest  # its mutants
python3 -m pipeline.check_opener_section sessions/<date>/report  # CI gate: the C-Spin / DT 砲 section
python3 -m pipeline.check_opener_section sessions/<date>/report --selftest
python3 -m pipeline.check_donation_bands            # CI gate: the Donation ablation bands, rolled
python3 -m pipeline.check_donation_bands --render   #   up from the seven artefacts. --render prints
python3 -m pipeline.check_donation_bands --selftest #   the fragments to paste; --selftest its mutants
python3 -m pipeline.check_dual_engine               # CI gate: the dual_engine confusion matrix, its
python3 -m pipeline.check_dual_engine --render      #   board split, coverage and prefix lengths —
python3 -m pipeline.check_dual_engine --selftest    #   --selftest also checks each rounding DIRECTION
python3 -m pipeline.check_rounding           # CI gate: every rendered figure declares a rounding
python3 -m pipeline.check_rounding --selftest #   rule, and which rule PAIRS the corpus enforces
python3 -m pipeline.openers.extract_wiki_openers            # CI gate: harddrop's own opener drawings
python3 -m pipeline.openers.extract_wiki_openers --selftest # its mutants
python3 -m pipeline.openers.extract_wiki_techniques            # CI gate: the Donation / STMB Cave
python3 -m pipeline.openers.extract_wiki_techniques --selftest #   drawings and their controls
python3 -m pipeline.openers.extract_wiki_openers \
  --html-dir <dir> --write                                 # re-transcribe (needs the pages fetched)
REPLAY_DIR=sessions/<date> bun pipeline/sim/emit-opener-facts.ts \
  --out sessions/<date>/sim/opener-facts.json                   # the C-Spin / DT Cannon metrics
REPLAY_DIR=sessions/<date> bun pipeline/sim/emit-replay.ts \
  --out sessions/<date>/sim/replay-facts.json                   # the animated replay's timeline (quarantined)
bun test pipeline/sim/replay.test.ts                           #   its round trip + named exception lists
bun pipeline/sim/oracle-cache.ts --warm [--jobs 4]             # fill the shared oracle-replay cache bun test reads; ON by
                                                               #   default only under bun test (ORACLE_CACHE=off|on|verify,
                                                               #   ORACLE_CACHE_DIR); emitters never read it. PERF-PLAN.md
bun test pipeline/sim/oracle-cache.test.ts                     #   cached == fresh, the key moves with pipeline/sim, closure stays inside
python3 -m pipeline.check_replay_section sessions/<date>/report  # CI gate: the replay region re-renders
python3 -m pipeline.check_replay_section sessions/<date>/report --selftest  #   and stays quarantined
python3 -m pipeline.replay_page --selftest      # the docs/<date>-replay.html audit's mutants
python3 -m pipeline.replay_links --selftest     # docs/<date>.html's match/round → replay links
python3 -m pipeline.section_anchors --selftest # docs/<date>.html's section titles → #<section id>
python3 -m pipeline.openers.extract_meisou_routes            # CI gate: the 迷走砲 route transcription
python3 -m pipeline.openers.extract_meisou_routes --selftest #   its mutants; --html-dir <dir> re-checks a refetch
bun pipeline/sim/emit-stray-cannon-facts.ts \
  --out analysis/stray-cannon-facts.json                        # which corpus round reached which route node (quarantined)
bun test pipeline/openers/stray-cannon.test.ts                 #   byte rebuild + named lists + mutants
python3 -m pipeline.stray_cannon_page --selftest # the docs/stray-cannon*.html audit's mutants
bun pipeline/sim/emit-stray-cannon-demos.ts \
  --out analysis/stray-cannon-demos.json                        # the constructed 迷走砲 demos (quarantined, not corpus data)
bun test pipeline/openers/stray-cannon-demos.test.ts           #   re-run, classify, board, completeness + mutants
python3 -m pipeline.stray_cannon_page --out-dir <dir>  #   render the pages somewhere other than docs/
python3 -m pipeline.openers.extract_honeycup_routes            # CI gate: the はちみつ砲 route transcription
python3 -m pipeline.openers.extract_honeycup_routes --selftest #   its mutants
bun pipeline/sim/emit-route-facts.ts --opener honeycup \
  --out analysis/honey-cup-facts.json                           # はちみつ砲's corpus route artefact (quarantined)
bun pipeline/sim/emit-route-demos.ts --opener honeycup \
  --out analysis/honey-cup-demos.json                           # the constructed はちみつ砲 demos (quarantined, not corpus data)
bun test pipeline/openers/honey-cup.test.ts pipeline/openers/honey-cup-demos.test.ts  # its two tests
python3 -m pipeline.honey_cup_page --selftest   # the docs/honey-cup*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_mountainous2_routes            # CI gate: the 山岳積み2号 route transcription
python3 -m pipeline.openers.extract_mountainous2_routes --selftest #   its mutants; --html-dir <dir> re-checks a refetch
bun pipeline/sim/emit-route-facts.ts --opener mountainous2 \
  --out analysis/mountainous2-facts.json                        # 山岳積み2号's corpus route artefact (quarantined)
bun pipeline/sim/emit-route-demos.ts --opener mountainous2 \
  --out analysis/mountainous2-demos.json                        # the constructed 山岳積み2号 demos (quarantined, not corpus data)
bun test pipeline/openers/mountainous2.test.ts pipeline/openers/mountainous2-demos.test.ts  # its two tests
python3 -m pipeline.mountainous2_page --selftest # the docs/mountainous2*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_stickspin_routes            # CI gate: the stick spin route transcription
python3 -m pipeline.openers.extract_stickspin_routes --selftest #   its mutants; --html-dir <dir> re-checks a refetch
bun pipeline/sim/emit-route-facts.ts --opener stickspin \
  --out analysis/stickspin-facts.json                           # stick spin's corpus route artefact (quarantined)
bun pipeline/sim/emit-route-demos.ts --opener stickspin \
  --out analysis/stickspin-demos.json                           # the constructed stick spin demos (quarantined, not corpus data)
bun test pipeline/openers/stickspin.test.ts pipeline/openers/stickspin-demos.test.ts  # its two tests
python3 -m pipeline.stickspin_page --selftest   # the docs/stickspin*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.route_video --selftest      # the video example + exact route artefact's mutants
cargo build --release --locked --manifest-path pipeline/sim/route-pc-rs/Cargo.toml --bin route6
echo 911,911,515,2 | NO180=1 JOBS=4 pipeline/sim/route-pc-rs/target/release/route6 > /tmp/r6.json   # exact, ~40 min on 4 cores
python3 pipeline/sim/emit-route6.py /tmp/r6.json --out analysis/stickspin-video-routes.json        # wraps + hashes it
python3 -m pipeline.openers.extract_gamushiro_routes            # CI gate: the ガムシロ積み route transcription
python3 -m pipeline.openers.extract_gamushiro_routes --selftest #   its mutants; --html-dir <dir> re-checks a refetch (with harddrop's page beside it)
bun pipeline/sim/emit-route-facts.ts --opener gamushiro \
  --out analysis/gamushiro-facts.json                           # ガムシロ積み's corpus route artefact (quarantined)
bun pipeline/sim/emit-route-demos.ts --opener gamushiro \
  --out analysis/gamushiro-demos.json                           # the constructed ガムシロ積み demos (quarantined, not corpus data)
bun test pipeline/openers/gamushiro.test.ts pipeline/openers/gamushiro-demos.test.ts  # its two tests
python3 -m pipeline.gamushiro_page --selftest   # the docs/gamushiro*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_hdgamushiro_routes            # CI gate: harddrop's ガムシロ積み route transcription
python3 -m pipeline.openers.extract_hdgamushiro_routes --selftest #   its mutants; --html-dir <dir> re-checks the Gamushiro_Stacking wikitext snapshot
bun pipeline/sim/emit-route-facts.ts --opener hdgamushiro \
  --out analysis/hdgamushiro-facts.json                         # its corpus route artefact (quarantined)
bun pipeline/sim/emit-route-demos.ts --opener hdgamushiro \
  --out analysis/hdgamushiro-demos.json                         # its constructed demos (quarantined, not corpus data); emit AFTER the facts
bun test pipeline/openers/hdgamushiro.test.ts pipeline/openers/hdgamushiro-demos.test.ts  # its two tests
python3 -m pipeline.hdgamushiro_page --selftest # the docs/hdgamushiro*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_sdpcspin_routes            # CI gate: the SDPC Spin route transcription
python3 -m pipeline.openers.extract_sdpcspin_routes --selftest #   its mutants; --html-dir <dir> re-checks the two harddrop wikitext snapshots (SDPC_Spin + SingleYou)
bun pipeline/sim/emit-route-facts.ts --opener sdpcspin \
  --out analysis/sdpcspin-facts.json                            # SDPC Spin's corpus route artefact (quarantined)
bun pipeline/sim/emit-route-demos.ts --opener sdpcspin \
  --out analysis/sdpcspin-demos.json                            # the constructed SDPC Spin demos (quarantined, not corpus data); emit AFTER the facts
bun test pipeline/openers/sdpcspin.test.ts pipeline/openers/sdpcspin-demos.test.ts  # its two tests
python3 -m pipeline.sdpcspin_page --selftest    # the docs/sdpcspin*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_gasshotsd_routes            # CI gate: the 合掌TSDパフェ route transcription
python3 -m pipeline.openers.extract_gasshotsd_routes --selftest #   its mutants; --html-dir <dir> re-checks gasshotsd.html
bun pipeline/sim/emit-route-facts.ts --opener gasshotsd \
  --out analysis/gasshotsd-facts.json                           # 合掌TSD's corpus route artefact (quarantined)
bun pipeline/sim/emit-route-demos.ts --opener gasshotsd \
  --out analysis/gasshotsd-demos.json                           # its constructed demos (quarantined, not corpus data); emit AFTER the facts
bun test pipeline/openers/gasshotsd.test.ts pipeline/openers/gasshotsd-demos.test.ts  # its two tests
python3 -m pipeline.gasshotsd_page --selftest   # the docs/gasshotsd*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_stsd_shapes            # CI gate: the STSD technique transcription
python3 -m pipeline.openers.extract_stsd_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch
bun pipeline/sim/emit-technique-facts.ts --technique stsd \
  --out analysis/stsd-facts.json                               # STSD's corpus artefact (quarantined)
bun pipeline/sim/emit-technique-demos.ts --technique stsd \
  --out analysis/stsd-demos.json                               # the constructed STSD demos (quarantined, not corpus data); emit AFTER the facts
bun test pipeline/openers/stsd.test.ts pipeline/openers/stsd-demos.test.ts  # its two tests
python3 -m pipeline.stsd_page --selftest        # the docs/stsd*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_stmbcave_shapes            # CI gate: the STMB Cave technique transcription
python3 -m pipeline.openers.extract_stmbcave_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch
bun pipeline/sim/emit-technique-facts.ts --technique stmbcave \
  --out analysis/stmbcave-facts.json                           # STMB Cave's corpus artefact (quarantined)
bun pipeline/sim/emit-technique-demos.ts --technique stmbcave \
  --out analysis/stmbcave-demos.json                           # its constructed demos (quarantined; none built, each board's reason published); emit AFTER the facts
bun test pipeline/openers/stmbcave.test.ts pipeline/openers/stmbcave-demos.test.ts  # its two tests
python3 -m pipeline.stmbcave_page --selftest    # the docs/stmbcave*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_imperialcross_shapes            # CI gate: the Imperial Cross technique transcription
python3 -m pipeline.openers.extract_imperialcross_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch
bun pipeline/sim/emit-technique-facts.ts --technique imperialcross \
  --out analysis/imperialcross-facts.json                      # Imperial Cross's corpus artefact (quarantined)
bun pipeline/sim/emit-technique-demos.ts --technique imperialcross \
  --out analysis/imperialcross-demos.json                      # its constructed demos (quarantined; none built, each board's reason published); emit AFTER the facts
bun test pipeline/openers/imperialcross.test.ts pipeline/openers/imperialcross-demos.test.ts  # its two tests
python3 -m pipeline.imperialcross_page --selftest # the docs/imperialcross*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_doubledagger_shapes            # CI gate: the Double Dagger technique transcription
python3 -m pipeline.openers.extract_doubledagger_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch
bun pipeline/sim/emit-technique-facts.ts --technique doubledagger \
  --out analysis/doubledagger-facts.json                       # Double Dagger's corpus artefact (quarantined)
bun pipeline/sim/emit-technique-demos.ts --technique doubledagger \
  --out analysis/doubledagger-demos.json                       # its constructed demos (quarantined; none built, each board's reason published); emit AFTER the facts
bun test pipeline/openers/doubledagger.test.ts pipeline/openers/doubledagger-demos.test.ts  # its two tests
python3 -m pipeline.doubledagger_page --selftest  # the docs/doubledagger*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_btcannon_shapes            # CI gate: the BT砲 (途中BT) technique transcription
python3 -m pipeline.openers.extract_btcannon_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch (with harddrop's BT_Cannon.wikitext beside it)
bun pipeline/sim/emit-technique-facts.ts --technique btcannon \
  --out analysis/btcannon-facts.json                           # BT砲's corpus artefact (quarantined)
bun pipeline/sim/emit-technique-demos.ts --technique btcannon \
  --out analysis/btcannon-demos.json                           # its constructed demos (quarantined; none built, each board's reason published); emit AFTER the facts
bun test pipeline/openers/btcannon.test.ts pipeline/openers/btcannon-demos.test.ts  # its two tests
python3 -m pipeline.btcannon_page --selftest      # the docs/btcannon*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_cutcopy_shapes            # CI gate: the 千鳥格子 (Cut Copy) technique transcription
python3 -m pipeline.openers.extract_cutcopy_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch (with harddrop's Cut_copy.wikitext beside it)
bun pipeline/sim/emit-technique-facts.ts --technique cutcopy \
  --out analysis/cutcopy-facts.json                            # 千鳥格子's corpus artefact (quarantined)
bun pipeline/sim/emit-technique-demos.ts --technique cutcopy \
  --out analysis/cutcopy-demos.json                            # its constructed demos (quarantined; none built, each board's reason published); emit AFTER the facts
bun test pipeline/openers/cutcopy.test.ts pipeline/openers/cutcopy-demos.test.ts  # its two tests
python3 -m pipeline.cutcopy_page --selftest       # the docs/cutcopy*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_shachikutrain_shapes            # CI gate: the 社畜トレイン (Shachiku Train) technique transcription
python3 -m pipeline.openers.extract_shachikutrain_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch (with harddrop's Shachiku_Train.wikitext and STMB_Cave.wikitext beside it)
bun pipeline/sim/emit-technique-facts.ts --technique shachikutrain \
  --out analysis/shachikutrain-facts.json                      # 社畜トレイン's corpus artefact (quarantined)
bun pipeline/sim/emit-technique-demos.ts --technique shachikutrain \
  --out analysis/shachikutrain-demos.json                      # its constructed demos (quarantined; none built, each board's reason published); emit AFTER the facts
bun test pipeline/openers/shachikutrain.test.ts pipeline/openers/shachikutrain-demos.test.ts  # its two tests
python3 -m pipeline.shachikutrain_page --selftest # the docs/shachikutrain*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_parapet_shapes            # CI gate: the 欄干 (Parapet) technique transcription
python3 -m pipeline.openers.extract_parapet_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch (with harddrop's Parapet.wikitext, tetrisch_parapet.html and tetrisch-parapet/ beside it)
bun pipeline/sim/emit-technique-facts.ts --technique parapet \
  --out analysis/parapet-facts.json                            # 欄干's corpus artefact (quarantined; two variants, a payoff)
bun pipeline/sim/emit-technique-demos.ts --technique parapet \
  --out analysis/parapet-demos.json                            # its constructed demos (quarantined; none built, each board's reason published); emit AFTER the facts
bun test pipeline/openers/parapet.test.ts pipeline/openers/parapet-demos.test.ts  # its two tests
python3 -m pipeline.parapet_page --selftest       # the docs/parapet*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_kaidan_shapes            # CI gate: the 階段のドネイト (Kaidan Setups) technique transcription
python3 -m pipeline.openers.extract_kaidan_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch (with harddrop's Kaidan_Setups.wikitext, Anchor_Set.wikitext and STMB_Cave.wikitext beside it)
bun pipeline/sim/emit-technique-facts.ts --technique kaidan \
  --out analysis/kaidan-facts.json                             # 階段のドネイト's corpus artefact (quarantined; a payoff, harddrop's)
bun pipeline/sim/emit-technique-demos.ts --technique kaidan \
  --out analysis/kaidan-demos.json                             # its constructed demos (quarantined; none built, each board's reason published); emit AFTER the facts
bun test pipeline/openers/kaidan.test.ts pipeline/openers/kaidan-demos.test.ts  # its two tests
python3 -m pipeline.kaidan_page --selftest        # the docs/kaidan*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_dtcannon_shapes            # CI gate: the 途中DT砲 (mid-game DT Cannon) technique transcription
python3 -m pipeline.openers.extract_dtcannon_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch (dtcannon.html, with harddrop's Double_Triple_Cannon_Setups.wikitext beside it)
bun pipeline/sim/emit-technique-facts.ts --technique dtcannon \
  --out analysis/dtcannon-facts.json                           # 途中DT砲's corpus artefact (quarantined; a TSD into a TST)
bun pipeline/sim/emit-technique-demos.ts --technique dtcannon \
  --out analysis/dtcannon-demos.json                           # its constructed demos (quarantined; none built, each board's reason published); emit AFTER the facts
bun test pipeline/openers/dtcannon.test.ts pipeline/openers/dtcannon-demos.test.ts  # its two tests
python3 -m pipeline.dtcannon_page --selftest      # the docs/dtcannon*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_basicdonating_shapes            # CI gate: the 基本的なドネイト (basic donating) technique transcription
python3 -m pipeline.openers.extract_basicdonating_shapes --selftest #   its mutants; --html-dir <dir> re-checks a refetch (basicdonating.html)
bun pipeline/sim/emit-technique-facts.ts --technique basicdonating \
  --out analysis/basicdonating-facts.json                      # 基本的なドネイト's corpus artefact (quarantined; the donation rule, a payoff)
bun pipeline/sim/emit-technique-demos.ts --technique basicdonating \
  --out analysis/basicdonating-demos.json                      # its constructed demos (quarantined; none built, each board's reason published); emit AFTER the facts
bun test pipeline/openers/basicdonating.test.ts pipeline/openers/basicdonating-demos.test.ts  # its two tests
python3 -m pipeline.basicdonating_page --selftest # the docs/basicdonating*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_kingcrimson_shapes            # CI gate: the King Crimson technique transcription (harddrop's page)
python3 -m pipeline.openers.extract_kingcrimson_shapes --selftest #   its mutants; --html-dir/--wikitext-dir <dir> re-checks King_Crimson, T-Spin_Triple_Setups and Super_T-Spin_Double .wikitext
bun pipeline/sim/emit-technique-facts.ts --technique kingcrimson \
  --out analysis/kingcrimson-facts.json                        # King Crimson's corpus artefact (quarantined; a TST into an STSD)
bun pipeline/sim/emit-technique-demos.ts --technique kingcrimson \
  --out analysis/kingcrimson-demos.json                        # its constructed demos (quarantined); emit AFTER the facts
bun test pipeline/openers/kingcrimson.test.ts pipeline/openers/kingcrimson-demos.test.ts  # its two tests
python3 -m pipeline.kingcrimson_page --selftest   # the docs/kingcrimson*.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_dpc_setups            # CI gate: the DPC setups of とんぼ's video
python3 -m pipeline.openers.extract_dpc_setups --selftest #   its mutants; --video <mp4> re-reads every board off the video
bun pipeline/sim/emit-dpc-facts.ts --out analysis/dpc-facts.json  # the first T-spin after each PC, against those setups (quarantined)
bun test pipeline/openers/dpc.test.ts            #   byte rebuild, the allclear anchor, named list + mutants
python3 -m pipeline.dpc_page --selftest          # the docs/dpc.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_secondpc_setups            # CI gate: harddrop's Second Perfect Clear page
python3 -m pipeline.openers.extract_secondpc_setups --selftest #   its mutants; --wikitext-dir <dir> re-checks a refetch
bun pipeline/sim/emit-secondpc-facts.ts --out analysis/secondpc-facts.json  # a PC straight into a 4-line PC, against those setups (quarantined)
bun test pipeline/openers/secondpc.test.ts       #   byte rebuild, the allclear anchor (= dpc-facts'), every drawn solution, named list + mutants
python3 -m pipeline.secondpc_page --selftest     # the docs/secondpc.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.check_video_examples            # CI gate: the 影片實戰例子 boards and verdicts (both ? readings)
python3 -m pipeline.openers.check_video_examples --selftest #   its mutants; python3 -m pipeline.video_examples --selftest the section audit's
bun test pipeline/openers/video-examples.test.ts           #   key cells and whole shapes against each page's own qualify module
python3 -m pipeline.openers.check_sdpc_loop            # CI gate: the SDPC loop video read (JayKob)
python3 -m pipeline.openers.check_sdpc_loop --selftest #   its mutants; --video <mp4> re-reads every frame
python3 -m pipeline.sdpc_loop_page --selftest          # the docs/sdpc-loop.html audit's mutants (--out-dir <dir> renders)
python3 -m pipeline.openers.extract_tst_opener_shapes            # CI gate: the TST-opener shapes (--wikitext-dir <dir> re-reads harddrop)
python3 -m pipeline.openers.extract_tst_opener_shapes --selftest #   its mutants
bun test pipeline/openers/tst-openers.test.ts                  #   artefact md5s, a pinned cheap re-run through tst2bag-rs, every tiling checked
python3 -m pipeline.tst_openers_page --selftest                # the docs/tst-openers.html audit's mutants (--out-dir <dir> renders)
bun pipeline/sim/emit-sdpc-loop-demos.ts \
  --out analysis/sdpc-loop-demos.json                           # every SD Perfect Clear × DPC that closes the loop, engine-built (constructed, quarantined)
bun test pipeline/openers/sdpc-loop-demos.test.ts              #   byte rebuild, engine re-run, independent decode, completeness + mutants
bun pipeline/sim/emit-route-orders.ts --opener sdpcspin \
  --out analysis/sdpcspin-orders.json                           # which dealt orders build each SDPC Spin node (constructed, quarantined)
bun pipeline/sim/emit-route-orders-cc.ts --opener sdpcspin \
  --out analysis/sdpcspin-orders-cc.json                        # Cold Clear's verdict on every edge (needs result/bin/cc-oracle)
bun test pipeline/openers/route-orders.test.ts pipeline/openers/route-orders-cc.test.ts  # its two tests
dafny verify spec/RouteOrders.dfy          # T1, T2, T4 of the route-order proofs
python3 spec/route_orders_data.py analysis/sdpcspin-orders.json --check   # T3: the proved DP recounts the artefact
bash spec/mutate-routeorders.sh            # its proof mutants (serial; a TIMEOUT is UNRESOLVED)
bash lean/check.sh                         # the Lean half, written independently; never a bare `lake build`
bash lean/mutate.sh                        # its mutants
REPLAY_DIR=sessions/<date> bun pipeline/sim/emit-attack-facts.ts \
  --out sessions/<date>/sim/attack-facts.json                   # the 攻擊由邊度嚟 split (quarantined)
bun test pipeline/sim/attack-facts.test.ts                     #   byte identity + named anchor exceptions
REPLAY_DIR=sessions/<date> bun pipeline/sim/pc-miss.ts \
  --out sessions/<date>/sim/pc-miss-facts.json                  # 行錯咗嗰一步: which placement made a Perfect Clear impossible (quarantined; run from the repo root)
bun test pipeline/sim/pc-miss.test.ts                           #   every artefact's md5s current + 10-20 rebuilt byte for byte
python3 -m pipeline.check_pc_miss_section sessions/<date>/report  # CI gate: the pc-miss region (--selftest its mutants)
python3 -m pipeline.pc_miss_page --selftest     # the docs/pc-miss.html audit's mutants (--out-dir <dir> renders)
REPLAY_DIR=sessions/<date> bun pipeline/sim/cspin-miss.ts \
  --cc <cold-clear jsonl> --out sessions/<date>/sim/cspin-miss-facts.json  # C-Spin 冇砌 (quarantined; --windows lists cold-clear's inputs)
bun test pipeline/sim/cspin-miss.test.ts                        #   every artefact rebuilt byte for byte from its committed cold-clear steps
python3 -m pipeline.check_cspin_miss_section sessions/<date>/report  # CI gate: the cspin-miss region (--selftest its mutants)
python3 -m pipeline.cspin_miss_page --selftest  # the docs/cspin-miss.html audit's mutants (--out-dir <dir> renders)
bun test pipeline/sim/pc-solver.test.ts                         #   the PC solver's rules + engine movegen ⊇ SRS movegen
bun test pipeline/sim/pc-solver-native.test.ts pipeline/sim/pc-engine-gen-native.test.ts  #   the Rust solver == the TS one (sampled; PC_NATIVE_FULL=1)
python3 -m pipeline.check_attack_section sessions/<date>/report  # CI gate: the attack-sources region
python3 -m pipeline.check_attack_section sessions/<date>/report --selftest  #   its mutants
REPLAY_DIR=sessions/<date> bun pipeline/sim/emit-finesse-facts.ts \
  --out sessions/<date>/sim/finesse-facts.json                  # the 最多犯錯嘅 finesse 擺位 artefact (quarantined)
bun test pipeline/sim/finesse-facts.test.ts                    #   byte identity + named anchor exceptions + the softDrop mutant
python3 -m pipeline.check_finesse_section sessions/<date>/report  # CI gate: the finesse-placements region
python3 -m pipeline.check_finesse_section sessions/<date>/report --selftest  #   its mutants
python3 -m pipeline.check_routes_techniques sessions/<date>/report  # CI gate: 定式路線同中盤手法 + 建議's tagged items
python3 -m pipeline.check_routes_techniques sessions/<date>/report --selftest  #   its mutants
python3 -m analysis.app_decomposition [--json]  # the corpus APP-gap roll-up over every attack-facts.json
python3 -m pipeline.check_app_decomposition     # CI gate: CLAUDE.md's APP-gap figures; --render
python3 -m pipeline.check_app_decomposition --selftest  #   prints them, --selftest its mutants + probe control
Rscript analysis/rate_records.R                                 # the evidence for QUALIFYING_MS
Rscript analysis/rate_records.R --json analysis/rate-records.json  #   ...as the committed artefact
python3 -m pipeline.check_rate_records            # CI gate: that artefact is current, and every
python3 -m pipeline.check_rate_records --rerun    #   figure CLAUDE.md quotes from it agrees
python3 -m pipeline.check_rate_records --selftest #   its mutants
dafny verify spec/Forecast.dfy spec/ForecastExamples.dfy       # the hand-written concept spec
dafny verify spec/BfsKey.dfy               # why bestTspin's visited key carries the arrival mode
bash spec/mutate-bfskey.sh                 # its mutants — a lemma none can kill is decorative
bash spec/mutate-forecast-spec.sh          # spec mutants — a TIMEOUT is UNRESOLVED, not killed
dafny verify spec/DonationCave.dfy         # why the naive Donation clause and the cave's roof test
bash spec/mutate-donationcave.sh           #   discriminate nothing; 10 mutants, all killed
python3 spec/check_spec_vacuity.py         # no lemma in the spec is vacuously true — controls are
python3 spec/check_spec_vacuity.py spec/DonationCave.dfy   # per-module, so run it once per file
python3 -m pipeline.forecast_examples      # the drawn boards (example-boards.ts) agree with the
                                           #   proven witnesses (ForecastExamples.dfy); --write regens
                                           #   spec/forecast-examples.json, --selftest proves teeth
python3 -m pipeline.sim.extract_jp_forecast # re-extract the 38 Tetrisちゃんねる forecast diagrams from
                                           #   their JPEGs (needs Pillow); --write regens the JSON.
                                           #   CI gate is bun test pipeline/sim/jp-forecast.test.ts
python3 -m pipeline.sim.extract_four_forecast # re-decode four.lol's 26 forecast frames from the
                                           #   committed fumen codes (needs py_fumen); CI gate is
                                           #   bun test pipeline/sim/four-forecast.test.ts
```
