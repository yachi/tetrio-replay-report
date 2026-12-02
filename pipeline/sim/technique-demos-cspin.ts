/**
 * C-Spin's half of the constructed demos (`technique-demos.ts`): which boards a demo is planned on, which boards none
 * can stand on and why, and the artefact's strings. Data only; every rule is the planner's. A file of its own, not
 * part of `technique-profile-cspin.ts`, so a demo edit never stales `analysis/cspin-facts.json`.
 *
 * NO CHAIN. The TST board holds 56 cells, 52 of them not the T: 13 pieces, and the planner's dealing (two bags, each
 * non-T piece at most once a bag) holds at most 12, so it finds no cover. The boards after the TST hold 26 and (less
 * the T) 50 cells, neither a multiple of four, and this planner never clears a line. The opener boards are the page's
 * bag-1 illustration, which carries no T-spin to fire. Each figure is re-derived by `cspin-demos.test.ts`.
 */
import type { TechniqueDemoProfile } from './technique-demo-profile.ts';

const SIM = import.meta.dir;
const OPENERS = `${SIM}/../openers`;
const REPO = `${SIM}/../..`;

const LIMIT = '唔係 4 嘅倍數：要消過行先砌得出，而呢個 planner 唔消行（係 planner 嘅限制，唔係砌唔出）';
const NOCOVER = '除咗 T 有 52 格，要 13 粒；planner 每巡每款非 T 方塊最多一粒，兩巡最多 12 粒，'
  + '所以搵唔到鋪法（係呢個 planner 發牌嘅限制，唔係砌唔出）';
const OPENER = '係開局第一巡嘅插圖（28 格），呢幅未有 T-spin 打；示範要由 TST 嗰幅開始，而嗰幅砌唔到';

export const CSPIN_DEMOS: TechniqueDemoProfile = {
  key: 'cspin',
  tag: 'cspin',
  transcriptionPath: `${OPENERS}/cspin-technique.json`,
  artefactPath: `${REPO}/analysis/cspin-demos.json`,
  hashFiles: {
    planner: [`${SIM}/technique-demos.ts`, `${SIM}/technique-demo-profile.ts`, `${SIM}/technique-demos-cspin.ts`,
              `${SIM}/emit-technique-demos.ts`, `${SIM}/route-demos.ts`],
  },
  variant: 'cspin',
  chains: [],
  unbuilt: {
    'opener': OPENER,
    'opener.muted': `同 opener 一樣嘅盤面，淨係顏色唔同：${OPENER}`,
    'tst.spin': `TST 嗰幅有 56 格：${NOCOVER}`,
    'tst.after': `係 TST 之後嘅盤面，有 26 格，${LIMIT}`,
    'tst.after.muted': `同 tst.after 一樣嘅盤面，淨係顏色唔同：有 26 格，${LIMIT}`,
    'tsd': `係 TSD 嗰幅，除咗 T 有 50 格，${LIMIT}`,
  },
  artefact: {
    schema: 'technique-demos/1',
    means: 'One constructed replay per C-Spin board the planner can build: from an empty board, pieces WE chose, the '
      + 'stood T into the TST slot the corpus window reads, then the flat T into the TSD the TST leaves. Run through '
      + 'the vendored Triangle engine. A board no demo stands on is published unbuilt with its reason.',
    notEligible: 'constructed, not played: the queue, the hold and the key inputs are ours. No claim id, no badge, '
      + 'no figure in any count.',
    caveat: 'a demo stands only on what the planner can build from an empty board without clearing a line, in two '
      + 'bags; the TST board needs 13 non-T pieces, more than two bags hold, and every board after it holds a cell '
      + 'count that is not a multiple of four.',
  },
  rules: () => [
    'a demo starts from an empty board, as every decoder does; the terrain is an exact cover of its cells by '
      + 'pieces the planner chose, every one reachable from spawn by the engine\'s own moves, no line cleared',
    'the stood T is the one T placement at which the corpus window (technique-facts.ts windowMatch, as drawn) '
      + 'matches the board, and must be credited a full T-spin clearing the variant\'s lines',
    'the engine is the arbiter: every lock must land where the plan put it, with its spin, lines and hold flag',
  ],
};
