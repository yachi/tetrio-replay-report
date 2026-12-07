#!/usr/bin/env python3
"""
Vacuity gate for the HAND-WRITTEN spec.

`pipeline/check_lemma_vacuity.py` is the SMT gate over the GENERATED session claims. `spec/Forecast.dfy`
is hand written and outside it; until 2026-08-08 its only anti-vacuity coverage was a prose comment
listing three witnesses by hand.

The test: for each lemma that has hypotheses and does not `returns`, emit

    lemma Probe(<same params>) <same requires> ensures false { }

If Dafny PROVES that, the hypotheses are contradictory and the original lemma is vacuously true —
green verifier, no content.

ONE-DIRECTIONAL, and saying so is the point. A probe that verifies is proof of vacuity. A probe that
FAILS is not proof of the opposite: it may only mean Dafny could not derive `false` unaided. So the
output separates VACUOUS (proved) from `not shown` (no claim either way). Reporting the second as
"healthy" would be exactly the overclaim this gate exists to catch.

Two controls run every time, because a uniform verdict is the signature of a broken harness rather
than a finding — this repo has already shipped a vacuity gate that reported EVERY lemma vacuous
because of an awk bug, and `dafny verify` on a file with no lemmas prints "0 verified, 0 errors" and
exits 0. The poison control must be caught and the healthy control must not be; either failure exits 2.

ONE DAFNY RUN PER MODULE (since 2026-12-07). Every probe, controls included, is its own sibling
module `Vac_<name>` in ONE file, verified by one `dafny verify --cores 4`; each block's line range is
recorded and every `<file>(L,C): Error` line is attributed to the block holding line L. A block with no
error is VACUOUS. The probes cannot see each other (sibling modules import only the spec), so batching
changes the process count, not what each probe can prove. The run is refused (exit 2) rather than read
when the verifier prints no summary line, reports a time out or out-of-resource, names an error in
another file (a broken include or a spec that no longer resolves) or an error on a line no block holds,
or when the summary's error count disagrees with the attributed errors. Until then each probe was its
own process, which paid .NET start-up and spec resolution once per lemma. `parse()` is pure, and
`--selftest` feeds it synthetic verifier outputs.

    python3 spec/check_spec_vacuity.py [spec/Forecast.dfy]
    python3 spec/check_spec_vacuity.py spec/DonationCave.dfy
    python3 spec/check_spec_vacuity.py --selftest
"""
import os
import re
import subprocess
import sys

LEMMA = re.compile(r'^  lemma\s+(\w+)\s*\(([^)]*)\)([^\{]*?)\n  \{', re.M | re.S)

# The controls are written in each spec's OWN vocabulary on purpose, which is why they are
# per-module rather than one shared pair. A module-agnostic control (`a < b && b < a` over bare
# ints) would still pass with a BROKEN `include`, and catching that is half of what a control is
# for. Generalising only the `import opened` line below is therefore not enough: pointed at
# DonationCave.dfy, Forecast's `Step` / `Survives` fail to COMPILE, the poison probe reports "not
# contradictory", and the gate exits 2 with HARNESS BROKEN. A module with no entry is a hard error
# rather than a silently skipped check.
CONTROLS_BY_MODULE = {
    'RouteOrders': [
        ('poison', 'B0: seq<seq<int>>, G: seq<Grp>, w: nat, a: int, b: int', ['T1Hyp(B0, G, w)', 'a < b', 'b < a'], True),
        ('healthy', 'B0: seq<seq<int>>, G: seq<Grp>, w: nat', ['T1Hyp(B0, G, w)'], False),
        ('healthy_hold', 'st: seq<char>', ['StarOnlyLast(st)'], False),
    ],
    'Forecast': [
        # (name, params, requires, must_be_flagged)
        ('poison', 's: Step, a: int, b: int', ['a < b', 'b < a'], True),
        ('healthy', 's: Step, a: int', ['Survives(s, a)'], False),
    ],
    'OpenerBoard': [
        ('poison', 'g: Grid, h: nat, w: nat, a: int, b: int', ['Wf(g, h, w)', 'a < b', 'b < a'], True),
        ('healthy', 'g: Grid, h: nat, w: nat', ['Wf(g, h, w)'], False),
    ],
}

SUMMARY = re.compile(r'^Dafny program verifier finished with (\d+) verified, (\d+) errors?(.*)$', re.M)
ERROR = re.compile(r'^(.*)\((\d+),(\d+)\): Error\b:?\s*(.*)$', re.M)
POST = 'a postcondition could not be proved'


class Harness(Exception):
    """The verifier's output cannot be read as verdicts; the run proves nothing."""


def build(include: str, module: str, probes: list[tuple[str, str, list[str]]]):
    """One file holding every probe as a sibling module. Returns (text, {name: (first, last) line})."""
    lines = [f'include "{include}"', '']
    ranges = {}
    for name, params, reqs in probes:
        first = len(lines) + 1
        lines += [f'module Vac_{name} {{', f'  import opened {module}', f'  lemma Probe({params})']
        lines += [f'    requires {r}' for r in reqs]
        lines += ['    ensures false', '  { }', '}']
        ranges[name] = (first, len(lines))
        lines.append('')
    # A newline inside one entry would shift every later probe's range off the file's real lines.
    if any('\n' in l for l in lines):
        raise Harness('a probe line holds a newline; its block range would be wrong')
    return '\n'.join(lines) + '\n', ranges


def parse(out: str, probe_file: str, ranges: dict[str, tuple[int, int]]) -> dict[str, bool]:
    """{name: vacuous} from one verifier run over the probe file, or Harness."""
    sums = SUMMARY.findall(out)
    if len(sums) != 1:
        raise Harness(f'expected one verifier summary line, found {len(sums)}')
    _, n_err, rest = sums[0]
    if rest.strip(' ,'):
        raise Harness(f'verifier summary reports more than errors: {rest.strip(" ,")!r}')
    hit = {name: 0 for name in ranges}
    errors = 0
    base = os.path.basename(probe_file)
    for path, line, _, msg in ERROR.findall(out):
        if os.path.basename(path.strip()) != base:
            raise Harness(f'error in another file: {path.strip()}({line})')
        line = int(line)
        owner = [n for n, (a, b) in ranges.items() if a <= line <= b]
        if len(owner) != 1:
            raise Harness(f'error on line {line}, which no probe block holds')
        a, b = ranges[owner[0]]
        # Only `ensures false` failing on the probe's body counts as "not shown". Any other error
        # (a `requires` that is not well formed, say) would leave `ensures false` unread, so a
        # vacuous probe would pass as not shown; refuse it instead.
        if line != b - 1 or not msg.startswith(POST):
            raise Harness(f'error on line {line} of probe {owner[0]} is not its postcondition: {msg!r}')
        hit[owner[0]] += 1
        if hit[owner[0]] > 1:
            raise Harness(f'probe {owner[0]} has more than one error')
        errors += 1
    if errors != int(n_err):
        raise Harness(f'summary says {n_err} errors, {errors} attributed to probe blocks')
    return {name: hit[name] == 0 for name in ranges}


def lemmas(src: str):
    cases = []
    for m in LEMMA.finditer(src):
        name, params, clauses = m.group(1), m.group(2), m.group(3)
        if 'returns' in clauses:
            continue                                  # a witness lemma must assign its outputs
        reqs = [r.strip() for r in re.findall(r'^\s*requires\s+(.+?)$', clauses, re.M)
                if not r.strip().startswith('//')]
        if reqs:
            cases.append((name, ' '.join(params.split()), reqs))
    return cases


def selftest() -> int:
    ranges = {'control_poison': (3, 9), 'control_healthy': (11, 16), 'L': (18, 24)}
    P = '/tmp/vac_M.dfy'
    ok_out = (f'{P}(15,2): Error: a postcondition could not be proved on this return path\n'
              f'{P}(14,12): Related location: this is the postcondition that could not be proved\n'
              f'{P}(23,2): Error: a postcondition could not be proved on this return path\n\n'
              'Dafny program verifier finished with 1 verified, 2 errors\n')
    want = {'control_poison': True, 'control_healthy': False, 'L': False}
    bad = []
    if parse(ok_out, P, ranges) != want:
        bad.append('clean output misread')
    if parse(ok_out.replace(f'{P}(23,2): Error: a postcondition could not be proved on this return path\n', '')
             .replace('2 errors', '1 error'), P, ranges)['L'] is not True:
        bad.append('an error-free block not read as VACUOUS')
    harness_cases = {
        'no summary': ok_out.replace('Dafny program verifier finished with 1 verified, 2 errors\n', ''),
        'resolution error': 'spec/Forecast.dfy(3,4): Error: unresolved identifier: Stepp\n1 resolution/type errors detected in vac_M.dfy\n',
        'time out': ok_out.replace('2 errors', '2 errors, 1 time out'),
        'out of resource': ok_out.replace('2 errors', '2 errors, 1 out of resource'),
        'error in another file': ok_out.replace(f'{P}(23,2)', 'spec/Forecast.dfy(23,2)'),
        'error between blocks': ok_out.replace(f'{P}(23,2)', f'{P}(10,2)'),
        'count disagrees': ok_out.replace('2 errors', '3 errors'),
        'two summaries': ok_out + 'Dafny program verifier finished with 0 verified, 0 errors\n',
        'requires not well formed': ok_out.replace(f'{P}(23,2): Error: a postcondition',
                                                   f'{P}(21,14): Error: index out of range\n{P}(23,2): Error: x')
                                          .replace('2 errors', '3 errors'),
        'requires error alone': ok_out.replace(f'{P}(23,2): Error: a postcondition could not be proved',
                                               f'{P}(21,14): Error: function precondition could not be proved'),
        'second error in a block': ok_out.replace(f'{P}(23,2): Error', f'{P}(23,2): Error')
                                         + f'{P}(23,2): Error: a postcondition could not be proved\n',
    }
    for label, out in harness_cases.items():
        try:
            parse(out, P, ranges)
            bad.append(f'{label}: not refused')
        except Harness:
            pass
    text, rng = build('/x/S.dfy', 'S', [('a', 'x: int', ['x < 0', 'x > 0']), ('b', 'y: int', ['y > 0'])])
    tl = text.split('\n')
    wrapped = lemmas('  lemma W(x: int,\n         y: int)\n    requires x < y\n  {\n  }\n')
    if wrapped != [('W', 'x: int, y: int', ['x < y'])]:
        bad.append(f'lemmas: a wrapped parameter list not joined onto one line: {wrapped!r}')
    try:
        build('/x/S.dfy', 'S', [('c', 'x: int,\n y: int', ['x < y'])])
        bad.append('build: a newline in a probe line not refused')
    except Harness:
        pass
    for name, (a, b) in rng.items():
        if not (tl[a - 1].startswith(f'module Vac_{name} ') and tl[b - 1] == '}'):
            bad.append(f'build: block {name} range {a}-{b} does not span its module')
    print(f'selftest: {4 + len(harness_cases) + len(rng)} checks, {len(bad)} failed')
    for b in bad:
        print('  FAIL', b)
    return 1 if bad else 0


def main() -> int:
    if sys.argv[1:] == ['--selftest']:
        return selftest()
    SRC = sys.argv[1] if len(sys.argv) > 1 else 'spec/Forecast.dfy'
    ABS = os.path.abspath(SRC)
    src = open(SRC).read()
    mod = re.search(r'^module\s+(\w+)', src, re.M)
    if not mod:
        sys.exit(f'{SRC}: no `module <Name>` declaration — a probe module has nothing to import')
    MODULE = mod.group(1)
    if MODULE not in CONTROLS_BY_MODULE:
        sys.exit(f'{SRC}: module {MODULE} has no CONTROLS_BY_MODULE entry — add a poison and a healthy '
                 f'control written in its own vocabulary, or the run proves nothing')
    controls = CONTROLS_BY_MODULE[MODULE]
    cases = lemmas(src)

    probes = [(f'control_{n}', p, r) for n, p, r, _ in controls] + cases
    text, ranges = build(ABS, MODULE, probes)
    path = f'{os.environ.get("TMPDIR", "/tmp")}/vac_{MODULE}.dfy'
    with open(path, 'w') as fh:
        fh.write(text)
    run = subprocess.run(['dafny', 'verify', '--cores', '4', path],
                         capture_output=True, text=True, timeout=1800)
    try:
        verdict = parse(run.stdout + run.stderr, path, ranges)
    except Harness as e:
        print((run.stdout + run.stderr)[-4000:], file=sys.stderr)
        print(f'\nHARNESS BROKEN: {e} — no verdict below would mean anything', file=sys.stderr)
        return 2

    bad_control = False
    for name, _, _, must_flag in controls:
        got = verdict[f'control_{name}']
        ok = (got == must_flag)
        print(f'control/{name:<8} flagged={got}  expected={must_flag}  {"ok" if ok else "HARNESS BROKEN"}')
        bad_control |= not ok
    if bad_control:
        print('\nthe controls did not behave — every verdict below is meaningless', file=sys.stderr)
        return 2

    print(f'\n{len(cases)} lemmas with hypotheses\n')
    vacuous = []
    for name, _, _ in cases:
        hit = verdict[name]
        if hit:
            vacuous.append(name)
        print(f'{"VACUOUS  " if hit else "not shown"}  {name}')

    print(f'\nVACUOUS (hypotheses provably contradictory): {len(vacuous)}')
    for n in vacuous:
        print(f'    {n}')
    print(f'not shown (no claim either way): {len(cases) - len(vacuous)}')
    return 1 if vacuous else 0


if __name__ == '__main__':
    sys.exit(main())
