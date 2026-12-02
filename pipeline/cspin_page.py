"""C-Spin 中盤手法 — harddrop's C-Spin as a mid-game technique: one overview and the constructed demo page.

    python3 -m pipeline.cspin_page --out-dir /tmp/cspin   # render both pages into a directory
    python3 -m pipeline.cspin_page --selftest             # the audit's mutants

The renderer and every audit rule are the shared `technique_page.py` (read its header: inputs, pages,
quarantine, figures); this file is C-Spin's `TechniqueSiteProfile`, and its words are `cspin_prose.json`.

Inputs, all committed: `pipeline/openers/cspin-technique.json` (transcribed and gated by
`extract_cspin_shapes`), `analysis/cspin-facts.json` (`emit-technique-facts.ts --technique cspin`)
and `analysis/cspin-demos.json` (`emit-technique-demos.ts --technique cspin`).

The opportunity is a T-spin TRIPLE (the T stood up), and the follow-up is a full TSD whose cells cover the
two cells the TST leaves for it (the cell over its spine and the cell under its nub column), carried
through the TST's clear. Its source is harddrop, so the prose carries a `source_credit` (King Crimson's
precedent). Hits inside the opener window are never counted here: the C-Spin opener is the 定式 page's.
Every letter the transcription draws has a route-page class, so no `cell_classes` are added.
"""
import os

from pipeline.technique_page import HERE, TechniqueSite, TechniqueSiteProfile

PROFILE = TechniqueSiteProfile(
    module="cspin_page",
    prefix="cspinmid",
    transcription_rel=os.path.join("pipeline", "openers", "cspin-technique.json"),
    facts_rel=os.path.join("analysis", "cspin-facts.json"),
    demos_rel=os.path.join("analysis", "cspin-demos.json"),
    prose_path=os.path.join(HERE, "cspin_prose.json"),
    transcription_schema="technique-shapes/1",
    facts_schema="technique-facts/1",
    demos_schema="technique-demos/1",
    variant="cspin",
    opportunity="TST",
    max_page_bytes=1_000_000,
    selftest_board="tst.after",
    corpus_qualified_only=True,
)

SITE = TechniqueSite(PROFILE)


def main(argv=None):
    return SITE.main(argv, __doc__)


if __name__ == "__main__":
    raise SystemExit(main())
