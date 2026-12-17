#!/usr/bin/env python3
"""Validate the /tmp verdict JSONLs, archive them as punct_review/verdicts.tsv,
and rebuild punctuation_consolidated.tsv with review outcomes.

review-open rows become:
  verdict=continues -> Change 'remove-open-reviewed', SuggestedPunct ''  (adoptable, reviewed)
  verdict=ends      -> no change row (the mechanical '.' stands); recorded in verdicts.tsv
  verdict=uncertain -> no change row (conservative keep); recorded in verdicts.tsv
"""
import csv
import glob
import json
import os

BASE = '/home/eliran/dev/LXX-Rahlfs-1935/21_new_lxx_updates/20_formatted_greek_text'
CONS = BASE + '/punctuation_consolidated.tsv'
PACKET = BASE + '/punct_review/packet.tsv'


def main():
    # ---------- load packet ----------
    packet = {}
    with open(PACKET, encoding='utf-8') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            packet[(r['ref'], int(r['wid']))] = r
    print('packet:', len(packet))

    # ---------- load + validate verdicts ----------
    verdicts = {}
    dup = []
    for path in sorted(glob.glob('/tmp/punct_review/verdicts_*.jsonl')):
        with open(path, encoding='utf-8') as f:
            for i, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                d = json.loads(line)
                key = (d['ref'], int(d['wid']))
                if key in verdicts:
                    dup.append(key)
                verdicts[key] = (d['verdict'], d.get('basis', ''))
    missing = set(packet) - set(verdicts)
    extra = set(verdicts) - set(packet)
    bad_v = {k: v for k, v in verdicts.items() if v[0] not in ('ends', 'continues', 'uncertain')}
    print('verdicts:', len(verdicts), 'dup:', len(dup), 'missing:', len(missing),
          'extra:', len(extra), 'bad verdict value:', len(bad_v))
    for k, v in sorted(bad_v.items())[:5]:
        print('  bad:', k, v)
    if missing:
        print('  missing keys sample:', sorted(missing)[:5])
    if extra:
        print('  extra keys sample:', sorted(extra)[:5])
    assert len(dup) == 0

    # ---------- archive verdicts (repo, auditable) ----------
    from collections import Counter
    cc = Counter(v[0] for v in verdicts.values())
    print('verdict distribution:', dict(cc))
    with open(BASE + '/punct_review/verdicts.tsv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['Book', 'Chapter', 'Verse', 'WordID', 'Stream', 'Verdict',
                    'Basis', 'FallbackWord', 'QuoteOpenAtEnd', 'ChapterEnd'])
        for (ref, wid), (verdict, basis) in sorted(verdicts.items(), key=lambda x: (tuple(int(y) for y in x[0][0].split('.')), x[0][1])):
            p = packet[(ref, wid)]
            b, c, v = ref.split('.')
            w.writerow([b, c, v, wid, p['stream'], verdict, basis,
                        p['fallback_word'], p['quote_open_at_end'], p['chapter_end']])

    # ---------- rebuild consolidated ----------
    rows = []
    n_keep_dropped = 0
    with open(CONS, encoding='utf-8') as f:
        rd = csv.reader(f, delimiter='\t')
        header = next(rd)
        for r in rd:
            if r[7] != 'review-open':
                rows.append(r)
                continue
            b, c, v, w_ = r[0], r[1], r[2], r[3]
            key = ('%s.%s.%s' % (b, c, v), int(w_))
            if key not in verdicts:
                # no verdict yet — keep flagged as before
                rows.append(r)
                n_keep_dropped += 0
                continue
            verdict, basis = verdicts[key]
            if verdict == 'continues':
                r[6] = ''
                r[7] = 'remove-open-reviewed'
                r[8] = 'review verdict: %s' % (basis or 'sentence continues across verse')
                rows.append(r)
            else:
                # ends / uncertain -> mechanical '.' stands: no change row
                pass
    with open(CONS, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)
    cc2 = Counter(r[7] for r in rows)
    print('consolidated rows:', len(rows))
    print('by change:', dict(cc2))


if __name__ == '__main__':
    main()
