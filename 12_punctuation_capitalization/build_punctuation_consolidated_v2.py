#!/usr/bin/env python3
"""
punctuation_consolidated.tsv (v2) — the single adoption-ready delta, now with:

  1. remove-etnachta      10,650  (from punctuation_revised.tsv)
  2. dot-to-question         135  (EN '?' + Greek interrogative -> ';')
  3. dot-to-ano-teleia        16  (EN ';' -> '·')
  4. remove-open-reviewed    473  (review verdict: Greek sentence continues)
  5. fill-hint             2,459  (order-aware fills onto empty words)
  6. dot-to-comma-intro       NEW: quote-introduction boundaries. Swete's own
     convention in this dataset is a comma before direct speech (30 `,` vs 9
     `.` vs 9 `·` after speech formulas, swete-equal provenance) and the
     dataset has no colon at all. Where the English immediately after the
     boundary mark opens a quotation (parity-checked `"`), the boundary mark
     becomes `,`.

Quote-follow detection:
  verse-end rows  -> next verse's English head starts with `"` at even parity
                     (parity walked over whole chapters in verse order)
  intra fills     -> first non-space char after the terminal is `"` and the
                     quote parity at that point is even
"""
import csv
import html
import re
import sqlite3
import sys
import unicodedata
from collections import Counter, defaultdict

BASE = '/home/eliran/dev/LXX-Rahlfs-1935/21_new_lxx_updates/20_formatted_greek_text'
LXX_DB = '/home/eliran/dev/LXX-Rahlfs-1935/21_new_lxx_updates/morphologyLXX.sqlite'

EN_RE = re.compile(r'<en id="wl(\d+)">(.*?)</en>', re.S)
TAG_RE = re.compile(r'<[^>]*>')
SENTFINAL_EN = {'.', '?', '!', ';', '…'}
INTERROG = {'τιϲ', 'τι', 'τινα', 'τινοϲ', 'τιϲιν', 'τιϲι',
            'πωϲ', 'που', 'ποθεν', 'ποιοϲ', 'ποια', 'ποιον', 'ποιοι',
            'ποϲοϲ', 'ποϲον', 'αρα', 'μητι', 'ποτε'}
MAX_CLING = 3


def norm(s):
    s = unicodedata.normalize('NFD', s)
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    return s.lower().replace('ς', 'ϲ').strip()


def render(s):
    return html.unescape(TAG_RE.sub('', s))


def parse_verse(raw):
    spans = [(int(m.group(1)), m.group(2)) for m in EN_RE.finditer(raw)]
    chunks = []
    pos = 0
    for i, m in enumerate(EN_RE.finditer(raw)):
        pre = raw[pos:m.start()]
        if pre:
            chunks.append((i - 1, pre))
        chunks.append((i, m.group(2)))
        pos = m.end()
    tail = raw[pos:]
    if tail:
        chunks.append((len(spans) - 1, tail))
    return spans, chunks


def first_meaningful(text):
    for i, ch in enumerate(text):
        if not ch.isspace():
            return ch
    return None


def main():
    db_path = sys.argv[1] if len(sys.argv) > 1 else LXX_DB
    # ---------- DB ----------
    con = sqlite3.connect('file:%s?mode=ro' % db_path, uri=True)
    verse_words = defaultdict(list)
    cur_p = {}
    for b, c, v, w, word, lex, p, src in con.execute(
            'SELECT Book,Chapter,Verse,WordID,Word,Lexeme,Punctuation,Source '
            'FROM morphology ORDER BY rowid'):
        verse_words[(b, c, v, src)].append((w, word, lex or '', (p or '')))
        cur_p[(b, c, v, w)] = (p or '')
    con.close()

    # ---------- EN editions + chapter parity ----------
    bib = {}
    parity = {}
    for sfx, path in (('main', '/home/eliran/dev/ABT-LXX/ABT-LXX.bible'),
                      ('alt', '/home/eliran/dev/ABT-LXX/ABT-LXX-a.bible')):
        d = sqlite3.connect('file:%s?mode=ro' % path, uri=True)
        verses = {((b, c), v): sc for b, c, v, sc in
                  d.execute('SELECT Book,Chapter,Verse,Scripture FROM Verses')}
        d.close()
        bib[sfx] = verses
        chs = defaultdict(dict)
        for ((b, c), v), sc in verses.items():
            chs[(b, c)][v] = sc
        par = 0
        for (b, c) in sorted(chs):
            par = 0
            for v in sorted(chs[(b, c)]):
                for ch_ in render(chs[(b, c)][v]):
                    if ch_ == '“':
                        par += 1
                    elif ch_ == '”':
                        par = max(0, par - 1)
                    elif ch_ == '"':
                        par = 0 if par else 1
                parity[(sfx, b, c, v)] = par % 2

    def next_head_opens(sfx, b, c, v):
        nxt = bib[sfx].get(((b, c), v + 1))
        if nxt is None:
            return False
        return (first_meaningful(render(nxt)) == '"'
                and parity.get((sfx, b, c, v), 0) % 2 == 0)

    # ---------- inputs ----------
    out = []
    stats = Counter()

    def emit(row):
        out.append(row)
        stats[row[7]] += 1

    # etnachta English corroboration (punct_review/etnachta_english_corroboration.tsv):
    # where the ABT English independently puts a comma / sentence mark at the same
    # word boundary, the comma is VALID with better provenance (English, not MT accent)
    corr = {}
    for cr in csv.DictReader(open(BASE + '/punct_review/etnachta_english_corroboration.tsv',
                                  encoding='utf-8'), delimiter='\t'):
        corr[(int(cr['Book']), int(cr['Chapter']), int(cr['Verse']),
              int(cr['WordID']))] = (cr['ENAfter'], cr['Stream'])

    def interrog_in(b, c, v, src):
        return any(norm(lex) in INTERROG for _, _, lex, _ in verse_words.get((b, c, v, src), []))

    for r in csv.reader(open(BASE + '/punctuation_revised.tsv', encoding='utf-8'), delimiter='\t'):
        if r[0] == 'Book':
            continue
        if r[8] != 'removed':
            continue
        key = (int(r[0]), int(r[1]), int(r[2]), int(r[3]))
        src = r[4]
        en_after, _ = corr.get(key, ('', src))
        if en_after == ',' or en_after == '"':
            # keep the comma: independently corroborated by the English
            emit([r[0], r[1], r[2], r[3], src, r[5], ',',
                  'keep-english-corroborated',
                  'English comma at same word boundary (was etnachta-placed)'])
        elif en_after == '.':
            emit([r[0], r[1], r[2], r[3], src, r[5], '.',
                  'dot-english-corroborated',
                  'English sentence end at same word boundary (was etnachta-placed)'])
        elif en_after == '?':
            if interrog_in(key[0], key[1], key[2], 'main' if src == 'main' else 'alternate'):
                emit([r[0], r[1], r[2], r[3], src, r[5], ';',
                      'question-english-corroborated',
                      'English question + Greek interrogative at same word boundary'])
            else:
                emit([r[0], r[1], r[2], r[3], src, r[5], '.',
                      'dot-english-corroborated',
                      'English question, no Greek interrogative -> sentence end'])
        elif en_after == '!':
            emit([r[0], r[1], r[2], r[3], src, r[5], '!',
                  'exclaim-english-corroborated',
                  'English exclamation at same word boundary (was etnachta-placed)'])
        elif en_after == ';':
            emit([r[0], r[1], r[2], r[3], src, r[5], '·',
                  'ano-teleia-english-corroborated',
                  'English semicolon -> ano teleia at same word boundary'])
        else:
            emit([r[0], r[1], r[2], r[3], r[4], r[5], '', 'remove-etnachta',
                  'punctuation_revised.tsv (etnachta fallback; no English corroboration)'])

    hint_q, hint_s, hint_conf, hint_open, fills_spec = [], [], [], [], []
    for r in csv.DictReader(open(BASE + '/punctuation_hints_from_abt.tsv', encoding='utf-8'), delimiter='\t'):
        b, c, v, w, src = (int(r['Book']), int(r['Chapter']), int(r['Verse']),
                           int(r['WordID']), r['Stream'])
        case, hint = r['Case'], r['Hint']
        key = (b, c, v, w)
        if case == 'verse-end-question':
            hint_q.append([str(b), str(c), str(v), str(w), src, r['CurrentPunct'], ';',
                           'dot-to-question', 'hint: ' + r['Reason']])
        elif case == 'verse-end-semicolon':
            hint_s.append([str(b), str(c), str(v), str(w), src, r['CurrentPunct'], '·',
                           'dot-to-ano-teleia', 'hint: ' + r['Reason']])
        elif case == 'open-across-verse':
            hint_open.append((key, src, b, c, v))
        elif case == 'verse-end-confirmed':
            hint_conf.append((key, src, b, c, v, r['CurrentPunct'], r['Reason'], hint))
        elif case.startswith('intra'):
            fills_spec.append((key, src, b, c, v, hint, case, r['Word']))

    verdicts = {}
    with open(BASE + '/punct_review/verdicts.tsv', encoding='utf-8') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            verdicts[('%s.%s.%s' % (r['Book'], r['Chapter'], r['Verse']),
                      int(r['WordID']))] = (r['Verdict'], r['Basis'])

    for r in hint_q:
        emit(r)
    for r in hint_s:
        emit(r)

    # verse-end confirmed: '.' stands, unless a quote follows -> Swete comma
    n_comma_intro = 0
    for key, src, b, c, v, cp, reason, hint in hint_conf:
        sfx = 'main' if src == 'main' else 'alt'
        if hint == '.' and next_head_opens(sfx, b, c, v):
            emit([str(b), str(c), str(v), str(key[3]), src, cp, ',',
                  'dot-to-comma-intro',
                  'hint: EN quote opens right after verse end; ' + reason])
            n_comma_intro += 1
    # open rows, reviewed
    for key, src, b, c, v in hint_open:
        sfx = 'main' if src == 'main' else 'alt'
        verdict, basis = verdicts.get(('%s.%s.%s' % (b, c, v), key[3]),
                                      ('uncertain', 'no verdict'))
        cur = cur_p.get(key, '.')
        if verdict == 'continues':
            if next_head_opens(sfx, b, c, v):
                emit([str(b), str(c), str(v), str(key[3]), src, cur, ',',
                      'dot-to-comma-intro',
                      'review: %s; EN quote opens right after verse end' % (basis or 'continues')])
            else:
                emit([str(b), str(c), str(v), str(key[3]), src, cur, '',
                      'remove-open-reviewed', 'review verdict: %s' % (basis or 'continues')])
        elif verdict == 'ends' and next_head_opens(sfx, b, c, v):
            emit([str(b), str(c), str(v), str(key[3]), src, cur, ',',
                  'dot-to-comma-intro',
                  'review ends; EN quote opens right after verse end (%s)' % (basis or 'quote intro')])

    for r in compute_fills(fills_spec, verse_words, cur_p, bib, parity):
        emit(r)

    with open(BASE + '/punctuation_consolidated.tsv', 'w', encoding='utf-8', newline='') as f:
        wr = csv.writer(f, delimiter='\t', lineterminator='\n')
        wr.writerow(['Book', 'Chapter', 'Verse', 'WordID', 'Stream',
                     'CurrentPunct', 'SuggestedPunct', 'Change', 'Provenance'])
        wr.writerows(out)
    print('rows:', len(out))
    for k in sorted(stats):
        print('  %-22s %d' % (k, stats[k]))
    print('comma-intro (verse-end):', n_comma_intro)


def compute_fills(fills_spec, verse_words, cur_p, bib, parity):
    out = []
    skipped = 0
    bysrc = defaultdict(list)
    for key, src, b, c, v, hint, case, word in fills_spec:
        bysrc[(b, c, v, src)].append((key, hint, case))
    for (b, c, v, src), entries in bysrc.items():
        sfx = 'main' if src == 'main' else 'alt'
        raw = bib[sfx].get(((b, c), v))
        tw = verse_words.get((b, c, v, src), [])
        if raw is None or not tw:
            continue
        want = {key[3] for key, _, _ in entries}
        mark_of = {key[3]: hint for key, hint, _ in entries}
        seen = set()
        spans, chunks = parse_verse(raw)
        rendered = [(ei, txt) for ei, txt in
                    ((ei, render(t)) for ei, t in chunks)]
        par_local = parity.get((sfx, b, c, v - 1), 0)
        events = []
        cat = []
        offsets = []
        cum = 0
        for ei, txt in rendered:
            offsets.append(cum)
            cat.append(txt)
            cum += len(txt)
        joined = ''.join(cat)
        for ord_i, (ei, txt) in enumerate(rendered):
            for k, ch_ in enumerate(txt):
                if ch_ == '“':
                    par_local += 1
                elif ch_ == '”':
                    par_local = max(0, par_local - 1)
                elif ch_ == '"':
                    par_local = 0 if par_local else 1
                elif ch_ in SENTFINAL_EN:
                    events.append((ch_, ei, offsets[ord_i] + k, par_local))
        pos_of = {w: i for i, (w, _, _, _) in enumerate(tw)}
        cur_by_wid = {w: p for w, _, _, p in tw}
        word_text = {w: wd for w, wd, _, _ in tw}
        verse_owned = {wid for wid, _ in spans}
        interrog = any(norm(lex) in INTERROG for _, _, lex, _ in tw)
        prev_ei = -1
        for idx, (en_c, ei, abs_pos, par_at) in enumerate(events):
            if ei < 0:
                prev_ei = ei
                continue
            seg = [spans[k][0] for k in range(prev_ei + 1, ei + 1)
                   if k < len(spans) and spans[k][0] is not None]
            ps = [pos_of[w] for w in seg if w in pos_of]
            prev_ei = ei
            if not ps:
                continue
            end = ps[-1]
            nxt_ei = events[idx + 1][1] if idx + 1 < len(events) else len(spans) - 1
            nxt_ps = [pos_of[spans[k][0]] for k in range(ei + 1, nxt_ei + 1)
                      if k < len(spans) and spans[k][0] in pos_of]
            nxt = min(nxt_ps) if nxt_ps else len(tw)
            kpos = end
            while kpos + 1 < min(nxt, len(tw)) and kpos - end < MAX_CLING \
                    and tw[kpos + 1][0] not in verse_owned:
                kpos += 1
            tgt = tw[kpos][0]
            if tgt not in want:
                continue
            follow_q = (first_meaningful(joined[abs_pos + 1:]) == '"' and par_at % 2 == 0)
            mark = mark_of.get(tgt, '.')
            if follow_q and mark == '.':
                mark = ','
            elif en_c == '?' and interrog and not follow_q:
                mark = ';'
            got = cur_by_wid.get(tgt)
            if got != '' or mark == '' or tgt in seen:
                skipped += 1
                continue
            seen.add(tgt)
            prov = 'hint: EN intra-verse sentence end %r (ABT-LXX)' % en_c
            if follow_q and mark == ',':
                prov += '; EN quote opens right after -> Swete comma'
            out.append([str(b), str(c), str(v), str(tgt), src, '', mark, 'fill-hint', prov])
    if skipped:
        print('fills skipped (target already punctuated):', skipped)
    return out


if __name__ == '__main__':
    main()
