"""Static Python hygiene checks over `pipeline/` and `bin/`.

Two recurring defects caught in 2026-12-06 PRs:
  1. Duplicate top-level imports (PR #206 left two `import itertools` lines in
     `pipeline/tst_openers_tp_page.py`).
  2. Mutating a module-level boolean flag via `global` (PR #212 added a module-level
     `_FIRST_FAIL = False` flag flipped by `global _FIRST_FAIL` inside a worker closure,
     which leaks across calls whenever the function is invoked in-process instead of forked).
     Pass an explicit keyword argument instead.

    python3 -m pipeline.check_py_hygiene
    python3 -m pipeline.check_py_hygiene --selftest
"""
from __future__ import annotations

import ast
import os
import pathlib
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
SCAN_PREFIXES = ("pipeline/", "bin/")
SKIP_PARTS = ("vendor", "node_modules", ".git", "target", "__pycache__")


def _python_files(root: pathlib.Path) -> list[pathlib.Path]:
    if (root / ".git").exists():
        rels = subprocess.run(
            ["git", "-C", str(root), "ls-files"],
            capture_output=True, text=True, check=True,
        ).stdout.splitlines()
    else:
        rels = [
            os.path.relpath(p, root).replace(os.sep, "/")
            for p in sorted(root.rglob("*"))
            if p.is_file()
        ]
    out: list[pathlib.Path] = []
    for rel in rels:
        if not rel.startswith(SCAN_PREFIXES):
            continue
        if any(s in rel.split("/") for s in SKIP_PARTS):
            continue
        p = root / rel
        if p.suffix == ".py":
            out.append(p)
        elif rel.startswith("bin/"):
            try:
                first = p.open("rb").readline()
            except OSError:
                continue
            if first.startswith(b"#!") and b"python" in first:
                out.append(p)
    return out


def _module_bool_flags(tree: ast.Module) -> dict[str, int]:
    """Module-level names initialized to a boolean literal (`True` or `False`)."""
    flags: dict[str, int] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, bool):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    flags[tgt.id] = node.lineno
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, bool)
        ):
            flags[node.target.id] = node.lineno
    return flags


def check_source(src: str, rel: str) -> list[str]:
    problems: list[str] = []
    tree = ast.parse(src, rel)

    # 1. Duplicate top-level imports.
    seen_imports: dict[tuple, int] = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                key = ("import", alias.name, alias.asname)
                if key in seen_imports:
                    problems.append(
                        f"{rel}:{node.lineno}: duplicate `import {alias.name}` "
                        f"(first imported at line {seen_imports[key]}) — remove the duplicate import"
                    )
                else:
                    seen_imports[key] = node.lineno
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                key = ("from", node.level, node.module, alias.name, alias.asname)
                if key in seen_imports:
                    problems.append(
                        f"{rel}:{node.lineno}: duplicate `from {node.module or ''} import {alias.name}` "
                        f"(first imported at line {seen_imports[key]}) — remove the duplicate import"
                    )
                else:
                    seen_imports[key] = node.lineno

    # 2. `global` rebinding of module-level boolean flags.
    bool_flags = _module_bool_flags(tree)
    if bool_flags:
        for node in ast.walk(tree):
            if isinstance(node, ast.Global):
                for name in node.names:
                    if name in bool_flags:
                        problems.append(
                            f"{rel}:{node.lineno}: `global {name}` mutates module-level boolean flag "
                            f"(defined at line {bool_flags[name]}) — pass a keyword argument instead "
                            f"so the flag cannot leak across calls"
                        )
    return problems


def check(root: pathlib.Path = REPO) -> list[str]:
    problems: list[str] = []
    for path in _python_files(root):
        rel = path.relative_to(root).as_posix()
        problems.extend(check_source(path.read_text(encoding="utf-8"), rel))
    return problems


def selftest() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        (root / "pipeline").mkdir()

        # Control: clean imports and keyword-only flag parameter pass.
        (root / "pipeline" / "clean.py").write_text(
            "import os\nimport sys\n\n_CACHE = None\n\n"
            "def f(*, first_fail=False):\n    global _CACHE\n    _CACHE = 1\n    return first_fail\n"
        )
        bad = check(root)
        if bad:
            print(f"SELFTEST FAIL: clean control rejected: {bad}", file=sys.stderr)
            return 1

        # Mutant 1: duplicate top-level import.
        (root / "pipeline" / "dup.py").write_text("import itertools\nimport os\nimport itertools\n")
        bad = check(root)
        if not any("duplicate `import itertools`" in p for p in bad):
            print(f"SELFTEST FAIL: missed duplicate import mutant: {bad}", file=sys.stderr)
            return 1
        (root / "pipeline" / "dup.py").unlink()

        # Mutant 2: global mutation of module-level boolean flag.
        (root / "pipeline" / "flag.py").write_text(
            "_FIRST_FAIL = False\ndef run():\n    global _FIRST_FAIL\n    _FIRST_FAIL = True\n"
        )
        bad = check(root)
        if not any("global _FIRST_FAIL" in p for p in bad):
            print(f"SELFTEST FAIL: missed global boolean flag mutant: {bad}", file=sys.stderr)
            return 1

    print("selftest ok — rejects duplicate top-level imports and global boolean flags, accepts clean code")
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
    print(f"ok — Python hygiene clean across {len(_python_files(root))} files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
