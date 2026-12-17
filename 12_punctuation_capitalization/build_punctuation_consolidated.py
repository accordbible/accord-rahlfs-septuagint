#!/usr/bin/env python3
"""
punctuation_consolidated.tsv — single adoption-ready delta file combining:
  1. punctuation_revised.tsv  (etnachta fallback commas removed)
  2. punctuation_hints_from_abt.tsv (ABT-LXX English sentence-boundary hints)

Rows = only words whose punctuation CHANGES or needs a decision, relative to
morphologyLXX.sqlite as shipped. Everything not listed below stays byte-for-byte.

Change values:
  remove-etnachta   SuggestedPunct=''   (10,650; accent cue, not Swete)
  dot-to-question   SuggestedPunct=';'   (135; EN '?' + Greek interrogative)
  dot-to-ano-teleia SuggestedPunct='·'   (16; EN ';')
  review-open       SuggestedPunct=''    (569; EN sentence continues past verse — candidate removal, NEEDS REVIEW, do not blind-apply)
  fill-hint         SuggestedPunct=mark  (2,459; currently empty words, order-aware placement)
"""
import csv
import sqlite3

BASE = '/home/eliran/dev/LXX-Rahlfs-1935/21_new_lxx_updates/20_formatted_greek_text'
LXX_DB = '/home/eliran/dev/LXX-Rahlfs-1935/21_new_lxx_updates/morphologyLXX.sqlite'
OUT = BASE + '/punctuation_consolidated.tsv'

CHANGE = {
    'verse-end-confirmed': None,       # keep '.' — not listed (no change)
    'verse-end-question': ('dot-to-question', ';'),
    'verse-end-semicolon': ('dot-to-ano-teleia', '·'),
    'open-across-verse': ('review-open', ''),
}
FILL_CHANGES = {
    'intra-sentence-fill': 'fill-hint',
    'intra-question-fill': 'fill-hint',
    'intra-semicolon-fill': 'fill-hint',
    'intra-exclamation-fill': 'fill-hint',
    'intra-ellipsis-fill': 'fill-hint',
}


def main():
    # DB current state
    con = sqlite3.connect('file:%s?mode=ro' % LXX_DB, uri=True)
    cur_p = {}
    word_of = {}
    src_of = {}
    for b, c, v, w, word, p, src in con.execute(
            'SELECT Book,Chapter,Verse,WordID,Word,Punctuation,Source FROM morphology'):
        cur_p[(b, c, v, w)] = p
        word_of[(b, c, v, w)] = word
        src_of[(b, c, v, w)] = src
    con.close()

    out = []

    # 1. etnachta removals from punctuation_revised.tsv
    with open(BASE + '/punctuation_revised.tsv', encoding='utf-8') as f:
        rd = csv.reader(f, delimiter='\t')
        next(rd)
        for b, c, v, w, stream, cur, rev, prov, change in rd:
            if change != 'removed':
                continue
            k = (int(b), int(c), int(v), int(w))
            out.append([b, c, v, w, stream, cur, '',
                        'remove-etnachta',
                        'punctuation_revised.tsv (etnachta fallback)'])
    n_etn = len(out)

    # 2. hint rows
    n_hint_end = 0
    n_fill = 0
    with open(BASE + '/punctuation_hints_from_abt.tsv', encoding='utf-8') as f:
        rd = csv.reader(f, delimiter='\t')
        next(rd)
        for b, c, v, w, word, src, cp, hint, case, reason in rd:
            k = (int(b), int(c), int(v), int(w))
            if case == 'verse-end-confirmed':
                continue  # '.' stays — no change
            if case.startswith('intra'):
                change = FILL_CHANGES[case]
                if cur_p.get(k) != '':
                    continue  # safety: never override a populated DB cell
                out.append([str(b), str(c), str(v), str(w), src, cp, hint,
                            change, 'hint: ' + reason])
                n_fill += 1
            else:
                change, sugg = CHANGE[case]
                out.append([str(b), str(c), str(v), str(w), src, cp, sugg,
                            change, 'hint: ' + reason])
                n_hint_end += 1

    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['Book', 'Chapter', 'Verse', 'WordID', 'Stream',
                    'CurrentPunct', 'SuggestedPunct', 'Change', 'Provenance'])
        w.writerows(out)

    print('rows:', len(out))
    print('  remove-etnachta:', n_etn)
    print('  verse-end remaps + review-open:', n_hint_end)
    print('  fill hints:', n_fill)
    # reconciliation
    from collections import Counter
    cc = Counter(r[7] for r in out)
    print('by change:', dict(cc))


if __name__ == '__main__':
    main()
