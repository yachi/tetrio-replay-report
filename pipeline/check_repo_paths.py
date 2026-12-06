"""Every repo-relative file path named in code, prose JSON, or workflows must exist on disk.

Why this exists as a gate. PR #211 renamed `tst-openers-tp.test.ts` to `tst-openers-tp-checks.ts`
plus four `tst-openers-tp-*.test.ts` wrappers, updating three files by hand and missing
`pipeline/tst_openers_tp_prose.json` (which renders live onto `docs/tst-openers*.html`). Scanning
the repo caught two older instances of the same drift in `pipeline/check_loo.py` (an old path for
`openers.test.ts`) and `pipeline/openers/cutcopy-native.test.ts` (an old path for `cutcopy.rs`).

    python3 -m pipeline.check_repo_paths
    python3 -m pipeline.check_repo_paths --selftest
"""
from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
SCAN_PREFIXES = ("pipeline/", "bin/", "tools/", ".github/workflows/")
SKIP_PARTS = ("vendor", "node_modules", ".git", "target", "fixtures", "video_verify_fixtures")
SCAN_EXTS = {".py", ".ts", ".js", ".json", ".yml", ".yaml", ".sh", ".rs"}

# Anchor at a non-path boundary so nested paths inside external repos (e.g. `bot/src/bin/cc-coach.rs`)
# do not match their trailing segment, and require a non-path boundary after the extension.
PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_./-])"
    r"((?:pipeline|bin|analysis|spec|tools|lean|\.github)/"
    r"[A-Za-z0-9_./-]+\.(?:py|ts|js|rs|json|yml|yaml|sh|dfy|tsv|html|css|txt))"
    r"(?![A-Za-z0-9_./-])"
)


def _tracked_files(root: pathlib.Path) -> list[pathlib.Path]:
    if (root / ".git").exists():
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files"],
            capture_output=True, text=True, check=True,
        ).stdout.splitlines()
        rels = out
    else:
        rels = [
            os.path.relpath(p, root).replace(os.sep, "/")
            for p in sorted(root.rglob("*"))
            if p.is_file()
        ]
    files = []
    for rel in rels:
        if not rel.startswith(SCAN_PREFIXES):
            continue
        parts = rel.split("/")
        if any(s in parts for s in SKIP_PARTS):
            continue
        p = root / rel
        if p.suffix in SCAN_EXTS or rel.startswith("bin/"):
            files.append(p)
    return files


def check(root: pathlib.Path = REPO) -> list[str]:
    """Return every broken repo-relative path reference under `root`."""
    problems: list[str] = []
    for path in _tracked_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel_src = path.relative_to(root).as_posix()
        for m in PATH_RE.finditer(text):
            ref = m.group(1)
            if not (root / ref).exists():
                line = text.count("\n", 0, m.start()) + 1
                problems.append(
                    f"{rel_src}:{line}: missing repo path {ref!r} — "
                    f"update the reference after renaming/splitting, or remove it"
                )
    return problems


def selftest() -> int:
    real_rel = "/".join(("pipeline", "openers", "real.test.ts"))
    gone_rel = "/".join(("pipeline", "openers", "deleted.test.ts"))
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        (root / "pipeline" / "openers").mkdir(parents=True)
        (root / "bin").mkdir()
        (root / real_rel).write_text("// ok\n")
        # Control: valid path + nested external path `bot/src/bin/cc-coach.rs` must pass.
        (root / "pipeline" / "ok_prose.json").write_text(
            f'{{"note": "see {real_rel} and bot/src/bin/cc-coach.rs"}}\n'
        )
        bad = check(root)
        if bad:
            print(f"SELFTEST FAIL: control rejected: {bad}", file=sys.stderr)
            return 1

        # Mutant: stale renamed path in prose JSON must be caught.
        (root / "pipeline" / "ok_prose.json").write_text(
            f'{{"note": "see {gone_rel}"}}\n'
        )
        bad = check(root)
        if not bad or gone_rel not in bad[0]:
            print(f"SELFTEST FAIL: missed stale path mutant: {bad}", file=sys.stderr)
            return 1

    print("selftest ok — rejects a stale repo path and accepts valid and external nested paths")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    root = pathlib.Path(argv[0]) if argv else REPO
    problems = check(root)
    if problems:
        for p in problems:
            print(f"FAIL: {p}", file=sys.stderr)
        return 1
    print(f"ok — every repo-relative file path in {len(_tracked_files(root))} files exists")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
