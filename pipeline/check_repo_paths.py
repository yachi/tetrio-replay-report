"""Every repo-relative file path named in code, prose JSON, or workflows must name a tracked file.

Why this exists as a gate. PR #211 renamed `tst-openers-tp.test.ts` to `tst-openers-tp-checks.ts`
plus four `tst-openers-tp-*.test.ts` wrappers, updating three files by hand and missing
`pipeline/tst_openers_tp_prose.json` (which renders live onto `docs/tst-openers*.html`). Scanning
the repo caught older instances of the same drift in `pipeline/check_loo.py`,
`pipeline/openers/cutcopy-native.test.ts`, `pipeline/sim/forecast-saturation.test.ts` and
`pipeline/sim/arrival-key.test.ts`.

What counts as a reference. A path that starts with one of `ROOTS`, is anchored at a non-path
boundary or behind `./` or a repo-root variable (`ROOT_VARS`), so `src/bin/x.rs` inside another
repo's tree and the absolute `/bin/bash` and `$HOME/bin/z3` are not ours; it is built from
`[A-Za-z0-9_-]` segments joined by `.` or `/` (so `a.py..b.py` never reads as one path), and either ends in one of `EXTS` or is an extensionless
`bin/<name>`. A sentence-ending `.` after it is punctuation, not part of the path.

What counts as existing. In a git checkout: a TRACKED file that is still on disk, so the
answer is the same on a laptop with build outputs lying around and on a clean CI checkout. Outside
git: the working tree. A path that is cited on purpose and is not tracked goes in `ALLOWED` with
its reason; an entry nothing cites, or one that is now tracked, is itself a failure.

    python3 -m pipeline.check_repo_paths [<root>]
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
SCAN_EXTS = {".py", ".ts", ".js", ".mjs", ".json", ".yml", ".yaml", ".sh", ".rs", ".R", ".toml",
             ".md"}

ROOTS = ("pipeline", "bin", "analysis", "spec", "tools", "lean", "nix", r"\.github", r"\.goal")
EXTS = ("py", "ts", "js", "mjs", "rs", "json", "yml", "yaml", "sh", "dfy", "tsv", "html", "css",
        "txt", "md", "toml", "R", "lean", "nix", "patch")
_SEG = r"[A-Za-z0-9_-]+"
PATH_RE = re.compile(
    r"((?:" + "|".join(ROOTS) + r")/"
    r"(?:" + _SEG + r"[./])*?" + _SEG + r"\.(?:" + "|".join(EXTS) + r"))"
    r"(?![A-Za-z0-9_/-]|\.[A-Za-z0-9_-])"
)
# Extensionless scripts under bin/ (bin/new-session, bin/verify-repo, ...).
BIN_RE = re.compile(r"(bin/" + _SEG + r")(?![A-Za-z0-9_/-]|\.[A-Za-z0-9_-])")

_PATHCH = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-/")
# Variables that name the repository root in this repo's scripts and workflows. `$HOME/bin/z3` is
# not ours, so the list is explicit rather than any `$VAR`.
ROOT_VARS = ("REPO", "ROOT", "REPO_ROOT", "GITHUB_WORKSPACE")
_PREFIX_OK = re.compile(r"\.|\$(?:" + "|".join(ROOT_VARS) + r")|\$\{(?:" + "|".join(ROOT_VARS) + r")\}")

SELF = "pipeline/check_repo_paths.py"

# Paths cited on purpose that are not tracked: {path: why}. Keep each reason specific.
ALLOWED: dict[str, str] = {}


def _anchored(text: str, start: int) -> bool:
    """True when the match at `start` is a repo-relative path, not the tail of a longer one."""
    if start == 0:
        return True
    c = text[start - 1]
    if c == "$":
        return False  # `$bin/x` is a shell variable, not a path
    if c == "." and start >= 2 and text[start - 2] == ".":
        return True   # right-hand side of an `a..b` range
    if c not in _PATHCH:
        return True
    if c != "/":
        return False
    i = start - 1
    while i > 0 and (text[i - 1] in _PATHCH or text[i - 1] in "${}"):
        i -= 1
    tok = text[i:start - 1]
    # An empty token is an absolute path (`/bin/bash`); `src/bin/x` is another tree.
    return bool(_PREFIX_OK.fullmatch(tok))


def references(text: str) -> list[tuple[int, str]]:
    """Every (offset, path) this gate treats as a repo-relative reference in `text`."""
    out = []
    for rx in (PATH_RE, BIN_RE):
        for m in rx.finditer(text):
            if _anchored(text, m.start(1)):
                out.append((m.start(1), m.group(1)))
    return sorted(out)


def _git_files(root: pathlib.Path) -> list[str] | None:
    if not (root / ".git").exists():
        return None
    return subprocess.run(
        ["git", "-C", str(root), "ls-files"],
        capture_output=True, text=True, check=True,
    ).stdout.splitlines()


def _scanned(root: pathlib.Path, rels: list[str]) -> list[pathlib.Path]:
    files = []
    for rel in rels:
        if not rel.startswith(SCAN_PREFIXES):
            continue
        if any(s in rel.split("/") for s in SKIP_PARTS):
            continue
        p = root / rel
        if p.suffix in SCAN_EXTS or rel.startswith("bin/"):
            files.append(p)
    return files


def check(root: pathlib.Path = REPO, allowed: dict[str, str] | None = None) -> tuple[list[str], int]:
    """Return (problems, number of files scanned) for `root`."""
    allowed = ALLOWED if allowed is None else allowed
    tracked = _git_files(root)
    if tracked is None:
        rels = [os.path.relpath(p, root).replace(os.sep, "/")
                for p in sorted(root.rglob("*")) if p.is_file()]
        exists = lambda ref: (root / ref).is_file()  # noqa: E731
    else:
        rels = tracked
        known = set(tracked)
        # Tracked AND still on disk: a file deleted locally but not `git rm`'d is gone.
        exists = lambda ref: ref in known and (root / ref).is_file()  # noqa: E731
    files = _scanned(root, rels)
    problems: list[str] = []
    cited: set[str] = set()
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            problems.append(f"{path.relative_to(root).as_posix()}: unreadable")
            continue
        rel_src = path.relative_to(root).as_posix()
        for off, ref in references(text):
            if exists(ref):
                continue
            if ref in allowed:
                # The exception table names its own keys; that is not a citation.
                if rel_src != SELF:
                    cited.add(ref)
                continue
            line = text.count("\n", 0, off) + 1
            problems.append(f"{rel_src}:{line}: missing repo path {ref!r} — "
                            f"update the reference after renaming/splitting, or remove it")
    for ref in sorted(allowed):
        if exists(ref):
            problems.append(f"ALLOWED[{ref!r}]: now tracked — delete the exception")
        elif ref not in cited:
            problems.append(f"ALLOWED[{ref!r}]: nothing cites it — delete the exception")
    if not files:
        problems.append(f"{root}: no files scanned — wrong root?")
    return problems, len(files)


def _expect(label: str, got: list[str], want: list[str]) -> list[str]:
    """`want` substrings must each appear in some problem, and nothing else may."""
    errs = []
    for w in want:
        if not any(w in g for g in got):
            errs.append(f"{label}: missed {w!r} (got {got})")
    extra = [g for g in got if not any(w in g for w in want)]
    if extra:
        errs.append(f"{label}: unexpected {extra}")
    return errs


def selftest() -> int:
    j = "/".join
    real = j(("pipeline", "openers", "real.test.ts"))
    script = j(("bin", "do-thing"))
    gone = j(("pipeline", "openers", "gone"))
    local = j(("pipeline", "local.py"))
    controls = (
        f"see {real} and {script}.\n"                    # sentence dot after both
        f"also ./{real}, $REPO/{script}, ${{ROOT}}/{real}\n"
        "external bot/src/bin/cc-coach.rs and src/bin/x\n"
        "shebang #!/bin/bash and /usr/bin/env python3 and $HOME/bin/z3\n"
        f"range {real}..{real}\n"
        "a directory pipeline/openers is fine; $bin/z3 is a variable\n"
    )
    mutants = {
        "sentence dot": (f"see {gone}.test.ts.", f"{gone}.test.ts"),
        "dot-slash": (f"run ./{gone}.py", f"{gone}.py"),
        "$REPO": (f"run $REPO/{gone}.sh", f"{gone}.sh"),
        "${VAR}": (f"run ${{ROOT}}/{gone}.py", f"{gone}.py"),
        "bin script": (f"run {j(('bin', 'gone-tool'))} now", j(("bin", "gone-tool"))),
        "mjs": (f"see {j(('tools', 'x', '_gone.mjs'))}", j(("tools", "x", "_gone.mjs"))),
        "md": (f"see {j(('spec', 'GONE.md'))}", j(("spec", "GONE.md"))),
        "comma list": (f"{real},{gone}.py", f"{gone}.py"),
        "range rhs": (f"range {real}..{gone}.py", f"{gone}.py"),
        "dir not file": (f"run {j(('bin', 'adir'))} now", j(("bin", "adir"))),
    }
    errs: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        (root / "pipeline" / "openers").mkdir(parents=True)
        (root / "bin").mkdir()
        (root / real).write_text("// ok\n")
        (root / script).write_text("#!/bin/sh\n")
        (root / "bin" / "adir").mkdir()
        unscanned = j(("spec", "real.md"))
        (root / "spec").mkdir()
        (root / unscanned).write_text("x\n")
        note = root / "pipeline" / "note.json"
        for mode in ("tree", "git"):
            if mode == "git":
                subprocess.run(["git", "init", "-q", str(root)], check=True)
                # An untracked file on disk must not count as existing in a git checkout.
                (root / local).write_text("")
            note.write_text(controls)
            if mode == "git":
                subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
                subprocess.run(["git", "-C", str(root), "rm", "-q", "--cached",
                                local], check=True)
            errs += _expect(f"{mode} control", check(root, {})[0], [])
            for name, (text, want) in mutants.items():
                note.write_text(text)
                errs += _expect(f"{mode} {name}", check(root, {})[0], [want])
            if mode == "git":
                note.write_text(f"see {local}")
                errs += _expect("git untracked", check(root, {})[0], [local])
                # Tracked but deleted locally (not `git rm`'d) is gone too.
                (root / unscanned).unlink()
                note.write_text(f"see {unscanned}")
                errs += _expect("git deleted", check(root, {})[0],
                                [f"missing repo path {unscanned!r}"])
                (root / unscanned).write_text("x\n")
                note.write_text(f"see {local}")
                # Exceptions: one that is used passes; unused or now-tracked ones fail.
                errs += _expect("allowed used", check(root, {local: "x"})[0], [])
                note.write_text("nothing")
                errs += _expect("allowed unused", check(root, {local: "x"})[0],
                                ["nothing cites it"])
                errs += _expect("allowed tracked", check(root, {real: "x"})[0], ["now tracked"])
        empty = root / "empty"
        empty.mkdir()
        errs += _expect("empty root", check(empty, {})[0], ["no files scanned"])
    for argv in (["--help"], ["--check"], ["a", "b"], ["/nonexistent-root-xyz"]):
        if main(argv, quiet=True) == 0:
            errs.append(f"argv {argv} exited 0")
    if errs:
        for e in errs:
            print(f"SELFTEST FAIL: {e}", file=sys.stderr)
        return 1
    print(f"selftest ok — {len(mutants)} mutants caught in both tree and git modes; "
          "untracked, deleted, exception, empty-root and bad-argv cases all fail")
    return 0


def main(argv: list[str], quiet: bool = False) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if len(argv) > 1 or (argv and argv[0].startswith("-")):
        if not quiet:
            print("usage: python3 -m pipeline.check_repo_paths [<root>] | --selftest",
                  file=sys.stderr)
        return 2
    root = pathlib.Path(argv[0]) if argv else REPO
    if not root.is_dir():
        if not quiet:
            print(f"FAIL: {root} is not a directory", file=sys.stderr)
        return 1
    problems, n = check(root)
    if problems:
        if not quiet:
            for p in problems:
                print(f"FAIL: {p}", file=sys.stderr)
        return 1
    print(f"ok — every repo path cited in {n} files is tracked"
          f"{f' ({len(ALLOWED)} named exceptions)' if ALLOWED else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
