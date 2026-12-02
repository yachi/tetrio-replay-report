"""Transcribe harddrop's C-Spin page into `cspin-technique.json`.

    python3 -m pipeline.openers.extract_cspin_shapes                  # verify the committed file (offline, CI)
    python3 -m pipeline.openers.extract_cspin_shapes --selftest       # prove the verifier has teeth
    python3 -m pipeline.openers.extract_cspin_shapes --html-dir <dir> # re-check the pinned revision
    python3 -m pipeline.openers.extract_cspin_shapes --wikitext-dir <dir>  # the same, as the weekly job runs it
    python3 -m pipeline.openers.extract_cspin_shapes --html-dir <dir> --write  # ...and rewrite

C-Spin (TKI積み): a T-spin Triple and then a T-spin Double. harddrop's page is the primary source; shiwehi.com
draws no C-Spin page (its template index lists none).

DECISION (yachi, 2026-12-01: 「C spin 好似係tst + tsd」): the spin is a FULL TST and the anchor is the T's cells,
the T STOOD UP. Its follow-up is a full TSD whose T lies flat, nub down, and covers the two cells the TST leaves for
it, carried through the TST's clear: W, the cell over the TST's spine, and N, the cell in the nub column under the
spine's foot. Both are must-empty cells of the window, and the follow-up's pre-clear cells hold both.

WHY THE WINDOW IS THE AGREEMENT BOX (`window_basis: agreement`). The page's first table draws the opener (ZST Core)
twice (coloured and muted), the TST with the T in, what it leaves, and the TSD into the Trinity. The box both opener
drawings and the TST board agree on, rows 3-8 and columns 0-3 of the TST board, holds the TST slot, W, N and the
roof over the slot; beyond column 3 the drawings disagree.

THE PAGE ORDER IS THE PAGE'S FIRST TABLE (six boards); every later board (the continuations) is
`boards_not_transcribed` and recorded instead in `cross_source.page`, measured and complete both ways: every board
whose drawn T (P) the window fires on, every OTHER drawn T with why the window misses it, and every board with no T
drawn on which some resting T placement fires. So the window does not choose its own evidence.

READINGS: P the T placed (U); T a T drawn as a piece (t); -I/-J/-L/-O/-S/-Z/-T a piece drawn muted, read as that
piece; X the page's marked free cell (the STMB Cave continuation), read empty. harddrop never mutes a cleared row,
so both spin boards are named `:muting` discrepancies.
"""
from __future__ import annotations

import copy
import hashlib
import json
import tempfile
from pathlib import Path

from pipeline.openers import route_transcription as RT
from pipeline.openers import technique_transcription as TT
from pipeline.openers.extract_btcannon_shapes import _sections, _tabled
from pipeline.openers.route_transcription import EMPTY, WIDTH
from pipeline.openers.technique_transcription import node

HERE = Path(__file__).resolve().parent
OUT = HERE / 'cspin-technique.json'

ALPHABET = frozenset('-cUtijlosz')
MAX_ROWS = 11
#: boards on the page (every {{pfstart}}), 0-based; the first six are transcribed as nodes
N_BOARDS = 96
N_NODES = 6


def _b(text: str) -> list[str]:
    return text.split()


READINGS = {'-I': 'i', '-J': 'j', '-L': 'l', '-O': 'o', '-S': 's', '-T': 't', '-Z': 'z', 'T': 't', 'X': '-',
            'P': 'U'}

SOURCE = {
    'url': 'https://harddrop.com/wiki/C-Spin',
    'edit_url': 'https://harddrop.com/w/index.php?title=C-Spin&action=edit',
    'title': 'C-Spin',
    'site': 'harddrop.com (Hard Drop Tetris Wiki, MediaWiki)',
    'author_note': 'the page is harddrop\'s, edited by its wiki editors; it says the setup 「is invented by TKI」',
    'oldid': 42266,
    'parentid': 37433,
    'revision_sha1': '0fa75e5a12a8a8a454907a11f1ea84ded0414d02',
    'revision_timestamp': '2025-01-30T09:17:20Z',
    'updated': '2025-01-30',
    'revision_note': 'MediaWiki\'s own sha1 of revision 42266 (read from the API), equal to sha1 of the saved bytes: a '
                     'second authority beside snapshot_sha256, which is ours; the page\'s latest revision when fetched',
    'fetched': '2026-12-02',
    'fetch_method': 'the pinned revision\'s own bytes from the MediaWiki API (api.php?action=query&prop=revisions&'
                    'titles=C-Spin&rvprop=ids|sha1|content|timestamp&rvslots=main&format=json&formatversion=2), with '
                    'Python\'s urllib and a descriptive User-Agent (NOT curl). Boards are {{pfstart}} … {{pfend}} '
                    'templates, read by route_transcription.wikitext_boards with `wikitext_readings`',
    'snapshot_file': 'C-Spin.wikitext',
    'snapshot_sha256': 'fc6b9fd9f7e715a77f73a83d9a9433db921efd0a8c6d7201bd7b995f20c4718b',
    'snapshot_bytes': 31806,
    'snapshot_note': 'sha256 of the revision\'s bytes as the API serves them. The page is not committed; the weekly '
                     '`wikitext-sources` job refetches the pinned revision, checks both hashes and re-runs '
                     '--wikitext-dir, and fails when the page has a newer revision.',
    'wikitext_readings': READINGS,
    'wikitext_readings_note': 'P the T placed (read U); T a T drawn as a piece (read t); -I, -J, -L, -O, -S, -T, -Z a '
                              'piece drawn muted, read as that piece; X the page\'s marked free cell, read empty',
    'boards_not_transcribed': [
        {'boards': [N_NODES, N_BOARDS - 1], 'heading': 'C-Spin Opener (the other openers), C-Spin Opener '
                                                       'Continuations',
         'reason': 'other openers and the continuations; recorded in cross_source.page (the window measured on each), '
                   'not transcribed as nodes'},
    ],
    'shiwehi': {'checked': '2026-12-02',
                'index': 'https://shiwehi.com/tetris/template/ (its 中盤テンプレ・ドネイト list names no C-Spin)',
                'note': 'no shiwehi.com page draws a C-Spin, so harddrop\'s page is the primary source'},
}

TERMS = {
    'url': 'https://harddrop.com/wiki/Hard_Drop_Tetris_Wiki:About',
    'dated': 'not stated: harddrop publishes no licence or terms page for wiki content',
    'read': '2026-10-15, for SDPC Spin (sdpcspin-routes.json): the page footer and the About page it links (no body); '
            'not re-read for this page',
    'allows': 'not stated (no licence is published)',
    'excludes': 'not stated (no licence is published)',
    'requests': 'not stated; credited by link, as this repo credits every harddrop page it reads',
    'how_met': 'source link to the harddrop page in every page header; no ads on GitHub Pages',
}

LEGEND = {
    'orientation': 'rows top to bottom as drawn; 10 columns, column 0 the left wall',
    '-': 'empty',
    'c': 'a cell drawn grey (harddrop G): placed before this diagram, any piece or garbage',
    'U': 'a cell of the T the spin places (harddrop P)',
    't': 'a cell of a T drawn as a piece (harddrop T or -T)',
    'i': 'a cell of an I', 'j': 'a cell of a J', 'l': 'a cell of an L', 'o': 'a cell of an O',
    's': 'a cell of an S', 'z': 'a cell of a Z',
    'muting': 'harddrop never draws the rows a spin clears muted, so each spin board is a named `:muting` '
              'discrepancy',
}

QUOTES = [
    {'id': 'intro', 'verbatim': "The '''C-Spin''' ('''TKI積み''') is a kind of [[Triple Double Attack Setups|Triple "
                                "Double Attack]]. It is invented by ''TKI''."},
    {'id': 'many', 'verbatim': 'There are many C-Spin openers, both with a vertical T and horizontal T piece.'},
    {'id': 'zst', 'verbatim': "* '''ZST Core''': This is the most common C-Spin opener."},
    {'id': 'trinity', 'verbatim': 'Below is an example with a [[Trinity]] followup in the third bag.'},
]

NODES = [
    {'id': 'opener', 'table': 0, 'board': 0, 'kind': 'base', 'caption_quote': 'zst',
     'label': 'the ZST Core opener: the TST slot stood up at the left, roofed by the J',
     'rows': _b('---------- ---------- ---------- jj-------- j--------- j-ttt----- l--ts---oo l-zzss--oo ll-zzsiiii')},
    {'id': 'opener.muted', 'table': 0, 'board': 1, 'kind': 'base', 'caption_quote': 'zst',
     'label': 'the same opener drawn muted', 'same_occupancy_as': 'opener',
     'rows': _b('---------- ---------- ---------- jj-------- j--------- j-ttt----- l--ts---oo l-zzss--oo ll-zzsiiii')},
    {'id': 'tst.spin', 'table': 0, 'board': 2, 'kind': 'spin', 'caption_quote': 'many',
     'label': 'the T stood up into the slot: a T-spin Triple',
     'rows': _b('---------- ---------j ---------j jj--sllijj j---sslioo jUtttslioo lUUtszzioo lUzzsszzoo ll-zzsiiii'),
     'spin_piece': 'U', 'spin': 'TST', 'lines': 3},
    {'id': 'tst.after', 'table': 0, 'board': 3, 'kind': 'after', 'caption_quote': 'many',
     'label': 'what the TST leaves: the TSD slot over W and N',
     'rows': _b('---------- ---------- ---------- ---------- ---------j ---------j jj--sllijj j---sslioo ll-zzsiiii'),
     'after_of': 'tst.spin'},
    {'id': 'tst.after.muted', 'table': 0, 'board': 4, 'kind': 'after', 'caption_quote': 'many',
     'label': 'the same board drawn muted', 'after_of': 'tst.spin', 'same_occupancy_as': 'tst.after',
     'rows': _b('---------- ---------- ---------- ---------- ---------j ---------j jj--sllijj j---sslioo ll-zzsiiii')},
    {'id': 'tsd', 'table': 0, 'board': 5, 'kind': 'spin', 'caption_quote': 'trinity',
     'label': 'the T laid flat, nub down, into W and N: the T-spin Double, with the Trinity stacked above',
     'rows': _b('---------- i--------- i--zz--l-- i---zz-l-- iss-oojllj ss--oojjjj jj--sllijj jUUUsslioo llUzzsiiii'),
     'spin_piece': 'U', 'spin': 'TSD', 'lines': 2},
]

_SLOT = [[5, 1], [6, 1], [6, 2], [7, 1]]

VARIANTS = [{
    'id': 'cspin', 'board': 'tst.spin', 'spin': 'TST', 'lines': 3,
    'window_basis': 'agreement',
    'window': {'rows': [3, 8], 'cols': [0, 3]},
    't_cells': _SLOT,
    'roof_cells': [[3, 0], [3, 1], [4, 0]],
    'window_note': 'in tst.spin\'s frame, row 0 the top: the AGREEMENT BOX of the page\'s two opener drawings and its '
                   'TST board. Rows 5-7 are the rows the TST clears (entailed by the clear at a full TST, '
                   'NaiveClauseForced); row 4 holds W, the cell over the spine, empty; row 8 holds N, the cell in the '
                   'nub column under the spine\'s foot, empty; row 3 and column 0 are the J roofing the slot. '
                   'Occupancy only, never colour; garbage is filled.',
    'agreement': [{'board': 'opener', 't_cells': _SLOT, 'mirrored': False},
                  {'board': 'opener.muted', 't_cells': _SLOT, 'mirrored': False}],
    'untested_drawn': {'cells': [[1, 9], [2, 9], [3, 4], [3, 5], [3, 6], [3, 7], [3, 8], [3, 9], [4, 4], [4, 5], [4, 6], [4, 7], [4, 8], [4, 9], [8, 4], [8, 5], [8, 6], [8, 7], [8, 8], [8, 9]],
                       'reason': 'right of column 3 the drawings disagree (the opener boards build the right side with other pieces than the TST board), so no rectangle holding the slot reaches there; the top-right J roofs nothing the TST needs'},
    'followup': {'board': 'tst.after', 'spin': 'TSD', 'lines': 2,
                 't_cells_pre_clear': [[4, 1], [4, 2], [4, 3], [8, 2]],
                 't_cells_after': [[7, 1], [7, 2], [7, 3], [8, 2]],
                 'note': 'the TSD the page draws next (its Trinity board): the T flat, nub down, its arms on W\'s row '
                         'and its nub on N, the two cells the TST left, carried through the TST\'s three cleared rows'},
    'fires_on': [],
    'misses': ['tst.after', 'tst.after.muted', 'tsd'],
}]

#: the page's other boards, measured: the window at every drawn T, and at every resting T on a board with none
PAGE = {
    'note': 'every board of the pinned revision after the six transcribed ones, read with `wikitext_readings`. A '
            'board whose drawn T (P) the window fires on is a `drawing`; a board with a drawn T the window misses is '
            'in `drawn_t_not_fired` with how the T lies and why; a board with no T drawn on which a resting T '
            'placement fires is in `fires_without_slot`, one entry per hand. Complete both ways, measured by the gate '
            'on every --wikitext-dir run. Boards 38, 83, 84 and 95 draw the T lower case (`t`), already locked with its rows not yet cleared: that is stack, not a slot, so they are read as boards with no T drawn.',
    'drawings': [
        {'board': 13, 'rows': _b('---------- cc-------- c--------- cUccciiiil cUUcczzlll cUcccczzcc cc-ccc--cc'),
         't_cells': [[3, 1], [4, 1], [4, 2], [5, 1]], 'mirrored': False},
        {'board': 14, 'rows': _b('---------- cc-------- c--------- cUcccsiiii cUUccsslll cUccccslcc cc-ccc--cc'),
         't_cells': [[3, 1], [4, 1], [4, 2], [5, 1]], 'mirrored': False},
        {'board': 15, 'rows': _b('---------- cc-------- c--------- cUcccslloo cUUccssloo cUccccslcc cc-ccc--cc'),
         't_cells': [[3, 1], [4, 1], [4, 2], [5, 1]], 'mirrored': False},
        {'board': 16, 'rows': _b('---------- cc-------- c--------- cUcccoojjj cUUccoossj cUccccsscc cc-ccc--cc'),
         't_cells': [[3, 1], [4, 1], [4, 2], [5, 1]], 'mirrored': False},
        {'board': 17, 'rows': _b('---------- cc-------- c--------- cUcccjjjoo cUUcczzjoo cUcccczzcc cc-ccc--cc'),
         't_cells': [[3, 1], [4, 1], [4, 2], [5, 1]], 'mirrored': False},
        {'board': 22, 'rows': _b('---------- i--------- i--------- i--------- i----zs--- cc--zzss-- c---zoos-- cUjjjoocll cUUcjccccl cUcccccccl cc-ccccccc'),
         't_cells': [[7, 1], [8, 1], [8, 2], [9, 1]], 'mirrored': False},
        {'board': 25, 'rows': _b('---------- l--------- l--------- ll--jj---- cc--js---- c---jssioo cUzzccsioo cUUzzccicc cUcccccicc cc-ccccccc'),
         't_cells': [[6, 1], [7, 1], [7, 2], [8, 1]], 'mirrored': False},
        {'board': 27, 'rows': _b('---------- ---------- -ss------- ss-------i cc--oo---i c---oollli cUzzccljji cUUzzccjcc cUcccccjcc cc-ccccccc'),
         't_cells': [[6, 1], [7, 1], [7, 2], [8, 1]], 'mirrored': False},
        {'board': 32, 'rows': _b('---------- ----lll--- cc--loozz- c---jooszz cUccjjjssi cUUcccccsi cUccccccci cc-cccccci'),
         't_cells': [[4, 1], [5, 1], [5, 2], [6, 1]], 'mirrored': False},
        {'board': 35, 'rows': _b('---------- ---------- ---------- cc---jjjoo c----ssjoo cUzzssccll cUUzzccccl cUcccccccl cc-ccccccc'),
         't_cells': [[5, 1], [6, 1], [6, 2], [7, 1]], 'mirrored': False},
        {'board': 36, 'rows': _b('---------- oo-------- oo---ll--- cc---jls-- c----jlssi cUzzjjccsi cUUzzcccci cUccccccci cc-ccccccc'),
         't_cells': [[5, 1], [6, 1], [6, 2], [7, 1]], 'mirrored': False},
        {'board': 41, 'rows': _b('---------- ----oo---- cc--ooslli c---zzssli cUjjjzzsli cUUcjcccci cUcccccccc cc-ccccccc'),
         't_cells': [[4, 1], [5, 1], [5, 2], [6, 1]], 'mirrored': False},
        {'board': 44, 'rows': _b('---------- --------oo --------oo jj---iiiiz j----sllzz jUcccsslzc cUUcccslcc cUcccccccc cc-ccccccc'),
         't_cells': [[5, 1], [6, 1], [6, 2], [7, 1]], 'mirrored': False},
        {'board': 45, 'rows': _b('---------- ---------- ------iiii jj---oolll j----oolss jUccczzssc cUUccczzcc cUcccccccc cc-ccccccc'),
         't_cells': [[5, 1], [6, 1], [6, 2], [7, 1]], 'mirrored': False},
        {'board': 49, 'rows': _b('---------- ---------i -----ss--i jj--ssz--i j---lzzooi jUlllzcooc cUUccccccc cUcccccccc cc-ccccccc'),
         't_cells': [[5, 1], [6, 1], [6, 2], [7, 1]], 'mirrored': False},
        {'board': 50, 'rows': _b('---------- --------ll --------zl jj---oozzl j----oozss jUiiiicssc cUUccccccc cUcccccccc cc-ccccccc'),
         't_cells': [[5, 1], [6, 1], [6, 2], [7, 1]], 'mirrored': False},
        {'board': 51, 'rows': _b('---------- ---------- ---------- jj---oolll j----oolss jUiiiicssc cUUccccccc cUcccccccc cc-ccccccc'),
         't_cells': [[5, 1], [6, 1], [6, 2], [7, 1]], 'mirrored': False},
        {'board': 52, 'rows': _b('---------- ---------- ---------- jj---llloo j----lzzoo jUiiiiczzc cUUccccccc cUcccccccc cc-ccccccc'),
         't_cells': [[5, 1], [6, 1], [6, 2], [7, 1]], 'mirrored': False},
        {'board': 63, 'rows': _b('---------- ---------j ---------j jj--sllijj j---sslioo jUtttslioo lUUtszzioo lUzzsszzoo ll-zzsiiii'),
         't_cells': [[5, 1], [6, 1], [6, 2], [7, 1]], 'mirrored': False},
        {'board': 68, 'rows': _b('---------- -z-------- zz-------- z-----jj-i cc----js-i c-----jssi cUccclllsi cUUcclccoo cUccccccoo cc-ccccccc'),
         't_cells': [[6, 1], [7, 1], [7, 2], [8, 1]], 'mirrored': False},
        {'board': 72, 'rows': _b('---------- ---------j ---------j cc--sllijj c---sslioo cUcccslioo cUUcczzicc cUcccczzcc cc-ccccccc'),
         't_cells': [[5, 1], [6, 1], [6, 2], [7, 1]], 'mirrored': False},
        {'board': 76, 'rows': _b('---------- -z-------- zz-------- z--------- cc--llls-- c---loossi cUjjjoocsi cUUcjcccci cUccccccci cc-ccccccc'),
         't_cells': [[6, 1], [7, 1], [7, 2], [8, 1]], 'mirrored': False},
        {'board': 80, 'rows': _b('---------- cc---jjlll c----jsloo cUcccjssoo cUUcczzscc cUcccczzcc cc-ccccccc'),
         't_cells': [[3, 1], [4, 1], [4, 2], [5, 1]], 'mirrored': False},
        {'board': 86, 'rows': _b('---------- cc--iiiiss c-----zssl cUccczzlll cUUcczoocc cUccccoocc cc-ccccccc'),
         't_cells': [[3, 1], [4, 1], [4, 2], [5, 1]], 'mirrored': False},
        {'board': 87, 'rows': _b('---------- cc--iiiioo c-----ssoo cUcccsslll cUUcczzlcc cUcccczzcc cc-ccccccc'),
         't_cells': [[3, 1], [4, 1], [4, 2], [5, 1]], 'mirrored': False},
        {'board': 91, 'rows': _b('---------- -------zz- cc--lllszz c---loossi cUjjjoocsi cUUcjcccci cUccccccci cc-ccccccc'),
         't_cells': [[4, 1], [5, 1], [5, 2], [6, 1]], 'mirrored': False},
    ],
    'drawn_t_not_fired': [
        {'board': 29, 'rows': _b('---------- ---------- i--------- i--zz----- i---zz-jjj icc-oo-ssj cc--oosslc cc--cclllc cUUUcccccc ccUccccccc'),
         'lie': 'flat, nub down', 'reason': "not the window's T"},
        {'board': 60, 'rows': _b('---------- -z-------- zz-------- zUUUsscccc ccUssccccc c----ccccc cc-ccccccc'),
         'lie': 'flat, nub down', 'reason': "not the window's T"},
        {'board': 66, 'rows': _b('---------- i--------- i--zz--l-- i---zz-l-- iss-oojllj ss--oojjjj jj--sllijj jUUUsslioo llUzzsiiii'),
         'lie': 'flat, nub down', 'reason': "not the window's T"},
        {'board': 69, 'rows': _b('---------- ---------- ---------- ------ooll -c---jooil cc--sjjjil cUUUssccic ccUzzsccic c---zzcccc cc-ccccccc'),
         'lie': 'flat, nub down', 'reason': "not the window's T"},
        {'board': 70, 'rows': _b('---------- ---------- ---------- ---------- jj----iiii jUUUsscccc jcUssccccc cc--cccccc c---cccccc cc-ccccccc'),
         'lie': 'flat, nub down', 'reason': "not the window's T"},
        {'board': 73, 'rows': _b('---------- s--------- ss-----i-- ls-----ijj l---zooijc ll-zzooijc cc-zcccccc cUUUcccccc ccUccccccc'),
         'lie': 'flat, nub down', 'reason': "not the window's T"},
        {'board': 74, 'rows': _b('---------- ---------- ------isll c----jissl cc---jicsl cc--jjiccc cUUUcccccc ccUccccccc cc-ccccccc'),
         'lie': 'flat, nub down', 'reason': "not the window's T"},
        {'board': 77, 'rows': _b('---------- ---------- jj-------- j--------- jc-ils--z- cc-ilsszz- c--illszoo cc-iccccoo cUUUcccccc ccUccccccc'),
         'lie': 'flat, nub down', 'reason': "not the window's T"},
        {'board': 89, 'rows': _b('---------- ---------- ---------- ---------- ccUjcccccc cUUjjjcccc ccUccccccc'),
         'lie': 'stood up', 'reason': 'disagrees'},
        {'board': 93, 'rows': _b('---------- ---------- ---------- lllssoojjj liiiiooccj ccsscccccc cUUUcccccc ccUccccccc'),
         'lie': 'flat, nub down', 'reason': "not the window's T"},
    ],
    'fires_without_slot': [
        {'board': 6, 'mirrored': False},
        {'board': 7, 'mirrored': False},
        {'board': 9, 'mirrored': False},
        {'board': 10, 'mirrored': False},
        {'board': 11, 'mirrored': False},
        {'board': 12, 'mirrored': False},
        {'board': 19, 'mirrored': False},
        {'board': 20, 'mirrored': False},
        {'board': 21, 'mirrored': False},
        {'board': 26, 'mirrored': False},
        {'board': 30, 'mirrored': False},
        {'board': 31, 'mirrored': False},
        {'board': 40, 'mirrored': False},
        {'board': 61, 'mirrored': False},
        {'board': 62, 'mirrored': False},
        {'board': 67, 'mirrored': False},
        {'board': 71, 'mirrored': False},
        {'board': 79, 'mirrored': False},
        {'board': 85, 'mirrored': False},
    ],
}

CROSS_SOURCE = {
    'kind': 'routes',
    'label_pattern': 'cspin',
    'note': 'the window, by the gate\'s predicate (technique_transcription.window_fires), over every U-slot board of '
            'every committed *-routes.json, with the U cells as the T.',
    'fires': [
        {'file': 'gamushiro-routes.json', 'node': '2.normal.tst', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's ガムシロ積み: the bag-2 TST board"},
        {'file': 'gamushiro-routes.json', 'node': '2.compromise.tst', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's ガムシロ積み: the bag-2 TST board"},
        {'file': 'hdgamushiro-routes.json', 'node': '2.a1', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's Gamushiro Stacking: the bag-2 TST board"},
        {'file': 'hdgamushiro-routes.json', 'node': '2.a2', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's Gamushiro Stacking: the bag-2 TST board"},
        {'file': 'hdgamushiro-routes.json', 'node': '2.b', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's Gamushiro Stacking: the bag-2 TST board"},
        {'file': 'hdgamushiro-routes.json', 'node': '2.c', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's Gamushiro Stacking: the bag-2 TST board"},
        {'file': 'hdgamushiro-routes.json', 'node': '2.d', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's Gamushiro Stacking: the bag-2 TST board"},
        {'file': 'hdgamushiro-routes.json', 'node': '2.a.redraw', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's Gamushiro Stacking: the bag-2 TST board"},
        {'file': 'hdgamushiro-routes.json', 'node': '2.b.redraw', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's Gamushiro Stacking: the bag-2 TST board"},
        {'file': 'hdgamushiro-routes.json', 'node': '2.c.redraw', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's Gamushiro Stacking: the bag-2 TST board"},
        {'file': 'honeycup-routes.json', 'node': '2.ideal.tst', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's はちみつ砲: the bag-2 TST board"},
        {'file': 'honeycup-routes.json', 'node': '2.compromise.tst', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's はちみつ砲: the bag-2 TST board"},
        {'file': 'meisou-routes.json', 'node': '2.ideal', 'variant': 'cspin', 'mirrored': True,
         'note': "shiwehi.com's 迷走砲: the bag-2 TST board, drawn mirrored"},
        {'file': 'meisou-routes.json', 'node': '2.normal_OS', 'variant': 'cspin', 'mirrored': True,
         'note': "shiwehi.com's 迷走砲: the bag-2 TST board, drawn mirrored"},
        {'file': 'meisou-routes.json', 'node': '2.normal_SO', 'variant': 'cspin', 'mirrored': True,
         'note': "shiwehi.com's 迷走砲: the bag-2 TST board, drawn mirrored"},
        {'file': 'meisou-routes.json', 'node': '2.i_early', 'variant': 'cspin', 'mirrored': True,
         'note': "shiwehi.com's 迷走砲: the bag-2 TST board, drawn mirrored"},
        {'file': 'meisou-routes.json', 'node': '2.z_left', 'variant': 'cspin', 'mirrored': True,
         'note': "shiwehi.com's 迷走砲: the bag-2 TST board, drawn mirrored"},
        {'file': 'mountainous2-routes.json', 'node': '2.ideal', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's 山岳積み2号: the bag-2 TST board"},
        {'file': 'mountainous2-routes.json', 'node': '2.normal#1', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's 山岳積み2号: the bag-2 TST board"},
        {'file': 'mountainous2-routes.json', 'node': '2.normal#2', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's 山岳積み2号: the bag-2 TST board"},
        {'file': 'mountainous2-routes.json', 'node': '2.normal#3', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's 山岳積み2号: the bag-2 TST board"},
        {'file': 'mountainous2-routes.json', 'node': '2.compromise', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's 山岳積み2号: the bag-2 TST board"},
        {'file': 'sdpcspin-routes.json', 'node': '3.first', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's SDPC Spin: the bag-3 TST build"},
        {'file': 'sdpcspin-routes.json', 'node': '3.second', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's SDPC Spin: the bag-3 TST build"},
        {'file': 'sdpcspin-routes.json', 'node': '3.third', 'variant': 'cspin', 'mirrored': False,
         'note': "harddrop's SDPC Spin: the bag-3 TST build"},
        {'file': 'stickspin-routes.json', 'node': '2.fire.td#1', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's stick spin: the fire branch's TST board"},
        {'file': 'stickspin-routes.json', 'node': '2.fire.td#2', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's stick spin: the fire branch's TST board"},
        {'file': 'stickspin-routes.json', 'node': '2.fire.td#3', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's stick spin: the fire branch's TST board"},
        {'file': 'stickspin-routes.json', 'node': '2.fire.td#4', 'variant': 'cspin', 'mirrored': False,
         'note': "shiwehi.com's stick spin: the fire branch's TST board"},
    ],
    'also': [],
    'labelled_not_fired': [
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin',
         'reason': "the C-Spin's TSD, the follow-up the window's TST leads to (W and N carried through the clear), not the stood T the window anchors on"},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.z_early',
         'reason': 'the same TSD with the Z placed early: the follow-up, as 3.second.cspin'},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.dt#1',
         'reason': "a DT Cannon built on the C-Spin's residue after both spins: no stood T into a C-Spin slot"},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.dt#2',
         'reason': 'a DT Cannon on the residue, as dt#1'},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.first#1',
         'reason': "a bag-5 T-spin on the C-Spin's residue (its slot, or the one the build makes): after both spins, no C-Spin slot"},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.first#2',
         'reason': "a bag-5 T-spin on the C-Spin's residue (its slot, or the one the build makes): after both spins, no C-Spin slot"},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.o_first#1',
         'reason': "a bag-5 T-spin on the C-Spin's residue (its slot, or the one the build makes): after both spins, no C-Spin slot"},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.o_first#2',
         'reason': "a bag-5 T-spin on the C-Spin's residue (its slot, or the one the build makes): after both spins, no C-Spin slot"},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.l_first#1',
         'reason': "a bag-5 T-spin on the C-Spin's residue (its slot, or the one the build makes): after both spins, no C-Spin slot"},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.l_first#2',
         'reason': "a bag-5 T-spin on the C-Spin's residue (its slot, or the one the build makes): after both spins, no C-Spin slot"},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.l_first#3',
         'reason': "a bag-5 T-spin on the C-Spin's residue (its slot, or the one the build makes): after both spins, no C-Spin slot"},
        {'file': 'sdpcspin-routes.json', 'node': '3.second.cspin.l_first#4',
         'reason': "a bag-5 T-spin on the C-Spin's residue (its slot, or the one the build makes): after both spins, no C-Spin slot"},
    ],
    'page': PAGE,
    #: every board of every OTHER committed technique transcription on which the window fires
    'other_techniques': [{'file': 'dtcannon-technique.json', 'node': 'nozomi.2', 'mirrored': True,
                          'note': '途中DT砲\'s のそみ砲 board: its TST slot is a C-Spin slot, drawn mirrored'}],
}

KNOWN_DISCREPANCIES = [
    {'id': 'tst.spin:muting', 'note': 'harddrop draws the rows the TST clears in the same letters as the rest (it '
                                      'never mutes a cleared row)'},
    {'id': 'tst.spin:colour', 'note': 'harddrop colours by piece letter and draws several pieces of one letter '
                                      'touching (two O\'s, two L\'s, two S\'s), so a letter group is not one piece'},
    {'id': 'tsd:colour', 'note': 'the TSD board draws the pieces the TST\'s clear cut (a J, two L\'s, an I, an O, '
                                 'a Z) as their residues, so their letter groups are not whole pieces'},
    {'id': 'tsd:muting', 'note': 'harddrop draws the rows the TSD clears in the same letters as the rest'},
]

PAGE_ORDER = [n['id'] for n in NODES if not n.get('derived')]


def build() -> dict:
    return {
        'schema': 'technique-shapes/1',
        'technique': 'cspin',
        'source': SOURCE,
        'terms': TERMS,
        'legend': LEGEND,
        'empty_letters': '',
        'quotes': QUOTES,
        'nodes': NODES,
        'page_order': PAGE_ORDER,
        'basic_form': [],
        'variants': VARIANTS,
        'cross_source': CROSS_SOURCE,
        'known_discrepancies': KNOWN_DISCREPANCIES,
    }



def _occ(rows: list[str]) -> list[str]:
    return [''.join(EMPTY if ch in (EMPTY, 'U') else 'c' for ch in row) for row in rows]


def external_drawings(data: dict | None = None) -> list[dict]:
    """The page's later drawings the window fires on and the routes boards it fires on, slot read empty."""
    d = data or build()
    out = [{'name': f'C-Spin board {e["board"]}', 'rows': _occ(e['rows']), 't_cells': e['t_cells'],
            'mirrored': e['mirrored']} for e in d['cross_source']['page']['drawings']]
    want = {(e['file'], e['node']): e['mirrored'] for e in d['cross_source']['fires']}
    for fn, n, rows, u in TT.route_u_boards(SPEC):
        if (fn, n['id']) in want:
            out.append({'name': f'{fn} {n["id"]}', 'rows': _occ(rows), 't_cells': sorted(list(x) for x in u),
                        'mirrored': want[(fn, n['id'])]})
    return out


# ── the whole page ───────────────────────────────────────────────────────────────────────────────
def _slot(rows: list[str]) -> set[tuple[int, int]]:
    return {(r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == 'U'}


def _lie(cells) -> str:
    rs = sorted(r for r, _ in cells)
    if len({r for r, _ in cells}) == 3:
        return 'stood up'
    top = [r for r, _ in cells].count(rs[0])
    return 'flat, nub down' if top == 3 else 'flat, nub up'


def page_record(data: dict, text: str) -> dict:
    """The window over every board after the transcribed ones, as `PAGE` records it (no notes, no sections)."""
    v = data['variants'][0]
    boards = RT.wikitext_boards(text, readings=data['source']['wikitext_readings'])
    rec = {'drawings': [], 'drawn_t_not_fired': [], 'fires_without_slot': [], 'n_boards': len(boards)}
    for k, rows in enumerate(boards):
        if k < N_NODES:
            continue
        s = _slot(rows)
        pre = [row.replace('U', EMPTY) for row in rows]
        if s:
            got = {m: TT.window_fires(data, v, SPEC, pre, s, m) for m in (False, True)}
            fired = [m for m, g in got.items() if g]
            if fired:
                rec['drawings'] += [{'board': k, 'rows': rows, 't_cells': sorted(list(x) for x in s), 'mirrored': m}
                                    for m in fired]
            else:
                lie = _lie(s)
                reason = ('not the window\'s T' if lie != 'stood up'
                          else 'leaves the board' if all(g is None for g in got.values()) else 'disagrees')
                rec['drawn_t_not_fired'].append({'board': k, 'rows': rows, 'lie': lie, 'reason': reason})
        for m in (False, True):
            if any(cs != s and TT.window_fires(data, v, SPEC, pre, cs, m) for cs in TT.t_placements(pre, SPEC)):
                rec['fires_without_slot'].append({'board': k, 'mirrored': m})
    return rec


def page_problems(data: dict, text: str) -> list[str]:
    """The page around the boards: the basic section heads the first table, the page holds the recorded number of
    boards, and the window's record over every other board is exactly `cross_source.page`."""
    bad = []
    secs = _sections(_tabled(text))
    if not secs or secs[0] != 'C-Spin Opener':
        bad.append(f'source: the first table sits under {secs[0] if secs else None!r}, not \'C-Spin Opener\'')
    try:
        got = page_record(data, text)
    except ValueError as e:
        return bad + [f'source: the page does not parse: {e}']
    if got['n_boards'] != N_BOARDS:
        bad.append(f'source: the page draws {got["n_boards"]} boards, the record says {N_BOARDS}')
    rec = data['cross_source']['page']
    for key, f in (('drawings', lambda e: (e['board'], tuple(e['rows']), str(e['t_cells']), e['mirrored'])),
                   ('drawn_t_not_fired', lambda e: (e['board'], tuple(e['rows']), e['lie'], e['reason'])),
                   ('fires_without_slot', lambda e: (e['board'], e['mirrored']))):
        a, b = sorted(map(f, got[key])), sorted(map(f, rec[key]))
        if a != b:
            bad.append(f'source: page {key} measured {[x[0] for x in a]}, the record names {[x[0] for x in b]}'
                       + ('' if [x[0] for x in a] != [x[0] for x in b] else ' (same boards, a field differs)'))
    return bad


def wikitext_checks(data: dict, html_dir: Path) -> list[str]:
    """`--wikitext-dir`: the pinned revision through the shared snapshot reader (its hash line tagged `source: hash:`),
    MediaWiki's sha1, and the window over every other board of the page."""
    src = data['source']
    p = Path(html_dir) / src['snapshot_file']
    if not p.exists():
        return [f'source: {src["snapshot_file"]} is not in {html_dir}']
    bad = [('source: hash: ' + x[len('snapshot: '):]) if x.startswith('snapshot: sha256') else x
           for x in RT.check_snapshot(data, Path(html_dir))]
    raw = p.read_bytes()
    if hashlib.sha1(raw).hexdigest() != src['revision_sha1'] or len(raw) != src['snapshot_bytes']:
        bad.append(f'source: hash: sha1/bytes {hashlib.sha1(raw).hexdigest()} / {len(raw)} are not the recorded ones')
    return bad + page_problems(data, raw.decode('utf8'))


def html_checks(data: dict, html_dir: Path) -> list[str]:
    p = Path(html_dir) / data['source']['snapshot_file']
    raw = p.read_bytes()
    bad = []
    if hashlib.sha1(raw).hexdigest() != data['source']['revision_sha1']:
        bad.append(f'source: hash: sha1 {hashlib.sha1(raw).hexdigest()} is not MediaWiki\'s revision sha1')
    return bad + page_problems(data, raw.decode('utf8'))


# ── other technique transcriptions ───────────────────────────────────────────────────────────────
def other_technique_fires(data: dict) -> list[dict]:
    """The window over every board of every other committed `*-technique.json`: a spin board at its drawn spin
    (the T only), any other board at every resting placement of a T, both hands, read with that file's empty letters."""
    v = data['variants'][0]
    out = []
    for f in sorted(HERE.glob('*-technique.json')):
        if f == OUT:
            continue
        od = json.loads(f.read_text())
        sp = copy.copy(SPEC)
        sp.empty_letters = od.get('empty_letters', '')
        for n in od.get('nodes', []):
            rows = n.get('rows')
            if not rows or len(rows) < 4:
                continue
            if n.get('kind') == 'spin':
                if n.get('spin_piece', 'T').lower() not in ('t', 'u'):
                    continue
                sc = TT.spin_cells(n)
                pre = [''.join(EMPTY if (r, c) in sc else ch for c, ch in enumerate(row)) for r, row in enumerate(rows)]
                cands = [sc]
            else:
                pre = [row.replace('U', EMPTY) for row in rows]
                cands = TT.t_placements(pre, sp)
            filled = (lambda R, C, pre=pre, sp=sp: not TT.is_empty(pre[R][C], sp))
            for m in (False, True):
                if any(TT.window_fires(data, v, sp, pre, cs, m, filled) for cs in cands):
                    out.append({'file': f.name, 'node': n['id'], 'mirrored': m})
    return out


# ── technique-only rules ─────────────────────────────────────────────────────────────────────────
def extra_checks(data: dict):
    bad, measured = [], set()
    by = {n['id']: n for n in data['nodes']}
    v = data['variants'][0]
    xs = data['cross_source']
    acc = [v['board'], v['followup']['board'], *(a['board'] for a in v.get('agreement', [])),
           *v.get('fires_on', []), *v.get('misses', [])]
    left = [n['id'] for n in data['nodes'] if n['id'] not in acc]
    if left:
        bad.append(f'window: boards neither a drawing, fired on nor missed: {left}')
    # the drawn nodes' (table, board): the page's first table, six boards, in page order
    drawn = [(by[i]['table'], by[i]['board']) for i in data['page_order']]
    if drawn != [(0, k) for k in range(N_NODES)]:
        bad.append(f'page: the drawn nodes\' (table, board) are {drawn}, not the page\'s first table')
    # the shape: the T stood up; W over its spine and N in the nub column under the spine's foot are must-empty,
    # and the follow-up TSD's pre-clear cells cover both
    tc = sorted(tuple(x) for x in v['t_cells'])
    if _lie(set(tc)) != 'stood up':
        bad.append('shape: the T is not stood up')
    else:
        cols = [c for _, c in tc]
        spine = max(set(cols), key=cols.count)
        nubc = next(c for c in set(cols) if c != spine)
        top = min(r for r, c in tc if c == spine)
        foot = max(r for r, c in tc if c == spine)
        W, N = (top - 1, spine), (foot + 1, nubc)
        wc = TT.window_cells(data, v, TT.TechniqueSpec(out=OUT, build=None, alphabet=ALPHABET), False)
        if wc.get(W) != '.' or wc.get(N) != '.':
            bad.append(f'shape: W {W} and N {N} are not both must-empty cells of the window '
                       f'({wc.get(W)!r}, {wc.get(N)!r})')
        pre = {tuple(x) for x in v['followup']['t_cells_pre_clear']}
        if not {W, N} <= pre:
            bad.append(f'shape: the follow-up TSD\'s pre-clear cells {sorted(pre)} do not hold W {W} and N {N}')
    # the page record's drawings carry rows from the page: the slot is a stood T, in the recorded hand
    for e in xs['page']['drawings']:
        if sorted(tuple(x) for x in e['t_cells']) != sorted(_slot(e['rows'])) or _lie(_slot(e['rows'])) != 'stood up':
            bad.append(f'page: drawing {e["board"]}\'s t_cells are not its drawn stood T')
    # other techniques: the window fires on exactly the recorded boards
    key = lambda e: (e['file'], e['node'], e['mirrored'])
    got2 = sorted(map(key, other_technique_fires(data)))
    want2 = sorted(map(key, xs.get('other_techniques', [])))
    if got2 != want2:
        bad.append(f'other: the window fires on {got2} of the other technique transcriptions, the record names {want2}')
    return bad, measured


SPEC = TT.TechniqueSpec(
    out=OUT, build=lambda: copy.deepcopy(build()), alphabet=ALPHABET, empty_letters='',
    upper_groups={}, max_rows=MAX_ROWS, muting_slips=True,
    extra_checks=extra_checks,
    external_drawings=lambda: external_drawings(),
    html_checks=html_checks,
    wikitext_checks=wikitext_checks,
    synthetic_wikitext=lambda d: {d['source']['snapshot_file']: _synthetic_page(d)},
    synthetic_snapshot=lambda d: _synthetic_page(d),
)


# ── synthetic page (selftests) ───────────────────────────────────────────────────────────────────
_BACK = {'-': ' ', 'c': 'G', 'U': 'P', 't': 'T', 'i': 'I', 'j': 'J', 'l': 'L', 'o': 'O', 's': 'S', 'z': 'Z'}


def _page_cell(ch: str) -> str:
    return ' ' if ch == EMPTY else _BACK[ch]


def _wikitext(tables: list[list[list[str]]]) -> str:
    return ' '.join('{| ' + ' '.join('|{{pfstart}} ' + ' '.join(
        '{{pfrow|' + '|'.join(_page_cell(ch) for ch in r) + '}}' for r in b) + ' {{pfend}}' for b in t) + ' |}'
        for t in tables)


def _synthetic_page(data: dict) -> str:
    """The page rebuilt: its two sections, the six transcribed boards in their table, the quotes as text, and every
    later board blank except the recorded ones (a drawing or a miss as recorded, a T-less board on which a placement
    fires as the opener, mirrored where only the mirrored hand fires)."""
    q = {x['id']: x['verbatim'] for x in data['quotes']}
    b = {n['id']: n['rows'] for n in data['nodes']}
    rec = data['cross_source']['page']
    blank = [EMPTY * WIDTH] * 4
    later = []
    terrain = b['opener']
    mirror = [row[::-1] for row in terrain]
    hands = {}
    for e in rec['fires_without_slot']:
        hands.setdefault(e['board'], set()).add(e['mirrored'])
    for k in range(N_NODES, N_BOARDS):
        d = next((e for e in rec['drawings'] if e['board'] == k), None)
        n = next((e for e in rec['drawn_t_not_fired'] if e['board'] == k), None)
        if d:
            later.append(d['rows'])
        elif n:
            later.append(n['rows'])
        elif k in hands:
            later.append(mirror if hands[k] == {True} else terrain)
        else:
            later.append(blank)
    return (q['intro'] + '\n== C-Spin Opener ==\n' + q['many'] + '\n' + q['zst'] + '\n' + q['trinity'] + '\n'
            + _wikitext([[b[i] for i in data['page_order']]])
            + '\n== C-Spin Opener Continuations ==\n' + _wikitext([[x] for x in later]) + '\n')


# ── selftest ─────────────────────────────────────────────────────────────────────────────────────
def _set(rows, r, c, ch):
    rows[r] = rows[r][:c] + ch + rows[r][c + 1:]


def _var(d):
    return d['variants'][0]


MUTANTS = [
    (lambda d: d['source'].pop('snapshot_sha256'), 'source hash dropped', 'provenance:'),
    (lambda d: _set(node(d, 'opener')['rows'], 0, 0, 'x'), 'a cell outside the alphabet', 'grammar:'),
    (lambda d: d['page_order'].reverse(), 'page_order swapped', 'grammar:'),
    (lambda d: node(d, 'tst.after').__setitem__('after_of', 'nowhere'), 'a dangling reference', 'grammar:'),
    (lambda d: node(d, 'tst.spin').__setitem__('lines', 2), 'the TST\'s line count', 'spin:'),
    (lambda d: _set(node(d, 'tst.after')['rows'], 0, 0, 'c'), 'the after board not what the TST leaves', 'build:'),
    (lambda d: _var(d)['window'].__setitem__('cols', [0, 4]), 'the window widened by a column', 'window:'),
    (lambda d: _var(d)['window'].__setitem__('rows', [4, 8]), 'the window without the roof row', 'window:'),
    (lambda d: _var(d)['window'].__setitem__('rows', [3, 7]), 'the window without N\'s row', 'window:'),
    (lambda d: _var(d)['roof_cells'].pop(), 'a roof cell unnamed', 'window:'),
    (lambda d: _var(d)['agreement'][0].__setitem__('mirrored', True), 'a drawing read mirrored', 'window:'),
    (lambda d: _var(d)['followup'].__setitem__('board', 'tst.spin'), 'the follow-up on no after board', 'window:'),
    (lambda d: _var(d)['followup'].__setitem__('lines', 3), 'the follow-up read as a triple', 'window:'),
    (lambda d: _var(d)['followup'].__setitem__('t_cells_after', [[6, 1], [6, 2], [6, 3], [7, 2]]),
     'the follow-up T a row higher on the after board', 'window:'),
    (lambda d: _var(d)['misses'].append('opener'), 'a drawing listed as a miss', 'window:'),
    (lambda d: _var(d)['misses'].remove('tsd'), 'a page board accounted nowhere', 'window:'),
    (lambda d: d['known_discrepancies'].pop(0), 'the TST board\'s unmuted rows unnamed', 'discrepancy:'),
    (lambda d: d['known_discrepancies'].append({'id': 'opener:colour', 'note': 'x'}), 'a stale discrepancy',
     'discrepancy:'),
    (lambda d: node(d, 'tsd').__setitem__('board', 0), 'a node\'s board index', 'page:'),
    (lambda d: node(d, 'tsd').__setitem__('caption_quote', 'nope'), 'a caption naming no quote', 'quote:'),
    (lambda d: d['cross_source']['other_techniques'].append({'file': 'stsd-technique.json', 'node': 'basic',
                                                             'mirrored': False}),
     'an other technique board recorded that does not fire', 'other:'),
]
if PAGE['drawings']:
    MUTANTS.append((lambda d: d['cross_source']['page']['drawings'][0].__setitem__(
        't_cells', [[r - 1, c] for r, c in d['cross_source']['page']['drawings'][0]['t_cells']]),
        'a page drawing\'s slot moved', 'page:'))
if CROSS_SOURCE['fires']:
    MUTANTS.append((lambda d: d['cross_source']['fires'].pop(), 'a routes board it fires on unrecorded', 'cross:'))


def _no_external(spec):
    s = copy.copy(spec)
    s.external_drawings = None
    return s


def _moved(spec):
    s = copy.copy(spec)
    ds = external_drawings()
    s.external_drawings = lambda: [{**ds[0], 't_cells': [[r - 1, c] for r, c in ds[0]['t_cells']]}] + ds[1:]
    return s


SPEC_MUTANTS = [
    (_no_external, 'no external drawing (the window checked against the opener boards alone)', 'window:'),
] + ([(_moved, 'a page drawing\'s slot read a row higher', 'window:')] if PAGE['drawings'] else [])


def selftest() -> int:
    rc = TT.run_selftest(SPEC, MUTANTS,
                         {'board': ('|P|', '|G|'),
                          'text': ('It is invented by', 'It was invented by')},
                         SPEC_MUTANTS)
    ok = rc == 0
    base = build()
    text = _synthetic_page(base)
    clean = page_problems(base, text)
    if clean:
        print(f'selftest FAILED: the synthetic page does not verify ({clean[:3]})')
        ok = False
    else:
        terrain = node(base, 'opener')['rows']
        loose = _wikitext([[terrain]])
        plants = {
            'the basic heading renamed': text.replace('== C-Spin Opener ==', '==Renamed==', 1),
            'a board added': text + '\n' + _wikitext([[[EMPTY * WIDTH] * 4]]),
            'a firing board left unrecorded': text.replace(_wikitext([[[EMPTY * WIDTH] * 4]]), loose, 1),
            'a drawing removed from the page': text.replace(
                _wikitext([[base['cross_source']['page']['drawings'][0]['rows']]]), _wikitext([[[EMPTY * WIDTH] * 4]]), 1),
        }
        for label, page in plants.items():
            got = page_problems(base, page)
            if page == text or not any(x.startswith('source:') for x in got):
                print(f'selftest FAILED: {label} was not caught ({got[:2]})')
                ok = False
            else:
                print(f'  killed: {label}  [source:]')
    with tempfile.TemporaryDirectory() as td:
        missing = wikitext_checks(base, Path(td))
        (Path(td) / base['source']['snapshot_file']).write_text(text)
        hashed = wikitext_checks(base, Path(td))
    if not any('is not in' in x for x in missing) or not any(': hash: ' in x for x in hashed) \
            or any(': hash: ' not in x for x in hashed):
        print(f'selftest FAILED: the pinned revision (missing={missing[:1]}, hashed={hashed[:3]})')
        ok = False
    else:
        print('  killed: the pinned revision missing / its bytes not the pinned revision (and nothing else)  [hash:]')
    print('selftest: C-Spin checks all caught' if ok else 'selftest: FAILED')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(TT.main(SPEC, selftest, __doc__))
