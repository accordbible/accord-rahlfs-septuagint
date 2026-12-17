#!/usr/bin/env python3
"""Build punct_review/packet.tsv — per-verse review evidence for the 569
`open-across-verse` rows of punctuation_hints_from_abt.tsv.

Reviewer sees, per verse: EN tail (untagged), EN head of the next verse,
paragraph flag on the next verse, Greek tail words (text order), Greek head of
the next verse (same stream), quote parity AT THE VERSE END (parity is walked
over whole chapters in verse order, because speeches open in one verse and
close in another), chapter-end flag.
"""
import csv
import html
import re
import os
import sqlite3

BASE = '/home/eliran/dev/LXX-Rahlfs-1935/21_new_lxx_updates/20_formatted_greek_text'
LXX_DB = '/home/eliran/dev/LXX-Rahlfs-1935/21_new_lxx_updates/morphologyLXX.sqlite'
OUT_DIR = BASE + '/punct_review'
TAG_RE = re.compile(r'<[^>]*>')


def plain(s):
    return html.unescape(TAG_RE.sub('', s))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    with open(BASE + '/punctuation_hints_from_abt.tsv', encoding='utf-8') as f:
        rd = csv.reader(f, delimiter='\t')
        next(rd)
        for b, c, v, w, word, src, cur, hint, case, reason in rd:
            if case == 'open-across-verse':
                rows.append((int(b), int(c), int(v), int(w), src))
    print('open-across-verse rows:', len(rows))

    con = sqlite3.connect('file:%s?mode=ro' % LXX_DB, uri=True)
    greek = {}
    for b, c, v, w, word, src in con.execute(
            'SELECT Book,Chapter,Verse,WordID,Word,Source FROM morphology '
            'ORDER BY rowid'):
        greek.setdefault((b, c, v, src), []).append((w, word))
    con.close()

    bibles = {}
    for src, path in (('main', '/home/eliran/dev/ABT-LXX/ABT-LXX.bible'),
                      ('alternate', '/home/eliran/dev/ABT-LXX/ABT-LXX-a.bible')):
        d = sqlite3.connect('file:%s?mode=ro' % path, uri=True)
        bibles[src] = {((b, c), v): sc for b, c, v, sc in
                       d.execute('SELECT Book,Chapter,Verse,Scripture FROM Verses')}
        d.close()

    # walk whole chapters in verse order to carry quote parity correctly
    keys = sorted({((b, c), 'main' if s == 'main' else 'alternate') for b, c, v, w, s in rows})
    parity = {}
    for (b, c), stream in keys:
        verses = bibles[stream]
        par = 0
        for v in sorted(v for (bb, cc), v in verses if (bb, cc) == (b, c)):
            txt = plain(verses[((b, c), v)])
            for ch_ in txt:
                if ch_ == '“':
                    par += 1
                elif ch_ == '”':
                    par = max(0, par - 1)
                elif ch_ == '"':
                    par = 0 if par else 1
            parity[((b, c), stream, v)] = par % 2

    # paragraph / heading signals come from the per-chapter raw `Bible` table
    VID_RE = re.compile(r'<vid id="v(\d+)\.(\d+)\.(\d+)"')
    bible_raw = {}
    for src, path in (('main', '/home/eliran/dev/ABT-LXX/ABT-LXX.bible'),
                      ('alternate', '/home/eliran/dev/ABT-LXX/ABT-LXX-a.bible')):
        d = sqlite3.connect('file:%s?mode=ro' % path, uri=True)
        bible_raw[src] = {(b, c): sc for b, c, sc in
                          d.execute('SELECT Book,Chapter,Scripture FROM Bible')}
        d.close()

    def break_flags(b, c, v, stream):
        """(paragraph-before-next, heading-before-next) from the Bible table."""
        sc = bible_raw[stream].get((b, c))
        if not sc:
            return 0, 0
        pos = {m.group(3): m.start() for m in VID_RE.finditer(sc)}
        seg_v = sc[pos.get(str(v), 0): pos.get(str(v + 1), len(sc))]
        para = 1 if '<br><br>' in seg_v else 0
        head = 0
        if str(v + 1) in pos:
            nxt_pos = pos[str(v + 1)]
            nxt_next = pos.get(str(v + 2), len(sc))
            head = 1 if '<u><b>' in sc[nxt_pos:nxt_next] else 0
        return para, head

    packet = []
    for b, c, v, w, src in rows:
        stream = 'main' if src == 'main' else 'alternate'
        verses = bibles[stream]
        raw = verses.get(((b, c), v), '').strip()
        nxt_raw = verses.get(((b, c), v + 1))
        chapter_end = 0 if nxt_raw is not None else 1
        nxt_head = '' if nxt_raw is None else plain(nxt_raw.strip())[:160].strip()
        para, head = break_flags(b, c, v, stream)
        gk = greek.get((b, c, v, src), [])
        wid2word = dict(gk)
        gk_next = greek.get((b, c, v + 1, src), [])
        packet.append({
            'ref': '%d.%d.%d' % (b, c, v),
            'stream': src,
            'wid': w,
            'fallback_word': wid2word.get(w, ''),
            'chapter_end': chapter_end,
            'paragraph_before_next': para,
            'heading_before_next': head,
            'quote_open_at_end': parity.get(((b, c), stream, v), 0),
            'en_tail': plain(raw).rstrip()[-180:],
            'greek_tail': ' '.join(t for _, t in gk[-10:]),
            'greek_next_head': ' '.join(t for _, t in gk_next[:4]),
            'en_next_head': nxt_head,
        })

    cols = ['ref', 'stream', 'wid', 'fallback_word', 'chapter_end',
            'paragraph_before_next', 'heading_before_next', 'quote_open_at_end',
            'en_tail', 'greek_tail', 'greek_next_head', 'en_next_head']
    with open(OUT_DIR + '/packet.tsv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(packet)

    # integrity: every row must carry the fallback word and some evidence
    bad = [p for p in packet if not p['fallback_word'] or not p['en_tail']]
    dup = len(packet) - len({(p['ref'], p['stream']) for p in packet})
    print('packet rows:', len(packet), 'bad rows:', len(bad), 'dups:', dup,
          '->', OUT_DIR + '/packet.tsv')
    quote_open = sum(p['quote_open_at_end'] for p in packet)
    para = sum(p['paragraph_before_next'] for p in packet)
    head = sum(p['heading_before_next'] for p in packet)
    chend = sum(p['chapter_end'] for p in packet)
    print('quote-open at end:', quote_open, 'paragraph-before-next:', para,
          'heading-before-next:', head, 'chapter-end:', chend)


if __name__ == '__main__':
    main()
