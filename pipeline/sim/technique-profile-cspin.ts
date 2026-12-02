/**
 * The C-Spin technique profile for `technique-facts.ts`: harddrop's `C-Spin` page (oldid 42266), a mid-game
 * technique page at yachi's request (2026-12-01: 「加埋cspin 落中盤」). Data only; every rule is the shared matcher's,
 * and the shape (the agreement-box window, the stood T's cells, the follow-up slot) is the gated transcription
 * `pipeline/openers/cspin-technique.json`.
 *
 * The C-Spin is a T-spin Triple and then a T-spin Double: a J roofs a stood-T TST slot, and the TST leaves two
 * cells for the TSD — W, the cell over the spine, and N, the nub-column cell under the spine's foot. The
 * opportunity is the FIRST spin, a full TST with the T stood up; the follow-up is the TSD, the T flat, nub down,
 * its arms on W's row and its nub on N, carried through the TST's three cleared rows (`followup.lines` 2).
 *
 * Most C-Spins in the corpus are opener C-Spins (the route pages: ガムシロ積み, はちみつ砲, 迷走砲, 山岳積み2号,
 * SDPC Spin all draw it, and the gate's `cross:` rule fires the window on their boards). This page is a MID-GAME
 * page, so a hit inside the opener window never qualifies (`withMidGameOnly`, `in_opener`). No `crossRoute`: the
 * routes' C-Spins are opener spins, which this page does not count.
 */
import type { TechniqueProfile } from './technique-profile.ts';
import { techniqueQualifier } from './technique-qualify.ts';
import { DPC_LOCKS } from './shachikutrain-qualify.ts';
import { WHOLE_SHAPE_RULE, withWholeShape } from './technique-wholeshape.ts';
import { withMidGameOnly } from './hamburger-cover.ts';

const SIM = import.meta.dir;
const OPENERS = `${SIM}/../openers`;
const REPO = `${SIM}/../..`;

export const CSPIN: TechniqueProfile = {
  key: 'cspin',
  tag: 'cspin',
  transcriptionPath: `${OPENERS}/cspin-technique.json`,
  artefactPath: `${REPO}/analysis/cspin-facts.json`,
  hashFiles: {
    classifier: [`${SIM}/technique-facts.ts`, `${SIM}/technique-wholeshape.ts`, `${SIM}/technique-profile.ts`, `${SIM}/technique-profile-cspin.ts`,
                 `${SIM}/emit-technique-facts.ts`, `${SIM}/route-facts.ts`,
                 `${SIM}/technique-qualify.ts`, `${SIM}/shachikutrain-qualify.ts`, `${SIM}/hamburger-cover.ts`],
  },
  opportunity: { spin: 'full', lines: 3 },
  controlSpins: [
    { name: 'TSS', kind: { spin: 'full', lines: 1 } },
    { name: 'TSD', kind: { spin: 'full', lines: 2 } },
    { name: 'mini_TSS', kind: { spin: 'mini', lines: 1 } },
    { name: 'mini_TSD', kind: { spin: 'mini', lines: 2 } },
  ],
  anchor: 'spin_t_cells',
  garbage: 'filled',
  artefact: {
    schema: 'technique-facts/1',
    means: 'For every scored T-spin in the corpus (a T with an engine spin credit that cleared lines, inside '
      + 'the verified prefix, passing the reconstruction check), whether harddrop\'s C-Spin local shape stood '
      + 'around it: the lock\'s cells are the page\'s T stood up (as drawn, or mirrored), and every cell of the '
      + 'window around it — the J roofing the slot, the TST slot, W (the cell over the spine) and N (the nub-column '
      + 'cell under the spine\'s foot), both empty — is filled or empty as drawn. The opportunity is a full T-spin '
      + 'Triple; every hit is followed to the next T lock to see whether the TSD covering W and N fired.',
    notEligible: 'simulator output: which local shape a T went into is read off the vendored Triangle '
      + 'engine\'s boards, and nothing on the corpus side has a second implementation of it. No claim id, '
      + 'no badge, no figure in a report.',
    caveat: 'garbage is read as FILLED inside the window, and its hole columns are the engine\'s seeded-RNG '
      + 'columns, which disagree with the recorded ones (oracle-source.ts); a hit with garbage in its window '
      + 'is named in garbage_in_window for that reason. At a full TST the three cleared rows are entailed by the '
      + 'clear (NaiveClauseForced): the roof, W and N discriminate. A mid-game page: a hit in the opener window '
      + 'never qualifies. Counts only, always N / M with the denominator.',
  },
  rules: () => [
    'opportunity: a T lock with spin "full" clearing 3 lines, at a 0-based lock index <= the verified index, '
      + 'whose board-before plus its cells makes exactly the rows the engine recorded clearing (the '
      + 'reconstruction check, counted exactly as opener-facts.json donation.check counts it)',
    'match: the lock\'s cells equal the variant\'s stood T under one translation (mirrored: columns '
      + 'reflected in the window), and every other window cell is filled (a piece or garbage) or empty as '
      + 'the page draws it; colour is never compared; cells outside the window are not read',
    'mirrored is tried only when as-drawn fails; a window leaving the board is no match (window_off_board)',
    'follow-up: the TSD the page draws next (the T flat, nub down, arms on W\'s row, nub on N) carried through '
      + 'every clear and garbage insertion to the next T lock, each step verified against the engine\'s next '
      + 'board; fired iff that T is the slot and a scored full TSD',
    'controls: the same window at scored TSS, TSD, mini TSS and mini TSD; ablations no_must_empty, no_roof '
      + 'and t_overlap at the opportunity; orientation_baseline = opportunities whose T stands up',
  ],
  lists: (hits, name) => ({
    cspin_hits: hits.map(h => `${name(h)} lock ${h.lock}${h.mirrored ? ' (mirrored)' : ''}`),
    followup_not_fired: hits.filter(h => !h.followup.fired)
      .map(h => `${name(h)} lock ${h.lock} (${h.followup.reason}${h.followup.lock !== null ? ` at lock ${h.followup.lock}` : ''})`),
    garbage_in_window: hits.filter(h => h.garbage_in_window).map(h => `${name(h)} lock ${h.lock}`),
    cspin_in_opener: hits.filter(h => h.in_opener).map(h => `${name(h)} lock ${h.lock}`),
  }),
  qualify: {
    rules: [
      'fragment: a key cell — the J roofing the slot (roof_cells), which every drawing places before the TST — '
        + 'belongs to a piece not all four of whose cells are on the board before the T (a line clear cut it)',
      'garbage_in_shape: a key cell is garbage',
      'shape_cell_empty: a key cell is empty (the window requires it filled, so only a weakened window can admit this)',
      'in_opener: the TST locks inside the opener window (0-based lock <= WINDOW_PIECES); this is a mid-game page, '
        + 'so an opener C-Spin never counts (yachi: 「開局唔洗計啦，叫得中盤」)',
      `dpc: the board is empty after one of the ${DPC_LOCKS} locks before the T, the T itself, or one of the ${DPC_LOCKS} after it (the DPC setup)`,
      'ownership_unverified: a lock before the T has a row map the digest could not verify, so its pieces cannot be told apart',
      WHOLE_SHAPE_RULE,
      'qualifies iff none applies; the shape stood at every hit either way',
    ],
    check: withMidGameOnly(withWholeShape(`${OPENERS}/cspin-technique.json`,
                          techniqueQualifier(`${OPENERS}/cspin-technique.json`))),
  },
};
