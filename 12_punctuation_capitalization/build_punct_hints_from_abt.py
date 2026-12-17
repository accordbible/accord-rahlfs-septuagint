#!/usr/bin/env python3
"""
punctuation_hints_from_abt.tsv — sentence-boundary hints for Swete-uncovered verses,
mined from the ABT-LXX English translation via its `<en id="wlWID">` word anchors.

Policy (Swete-first, read-only wrt the DB):
  * Scope = exactly the 6,701 `verse-end-fallback` verses in punct_fallback_log.tsv
    (verses where Swete 1930 has no coverage; mostly apocrypha books).
  * Never overrides an existing Punctuation value. Fills only word rows whose
    Punctuation is empty; the verse-end fallback `.` gets a confirm / flag verdict.
  * Every hint row carries provenance (Case + Reason) and is advisory only.
    Adoption is a separate, owner-gated UPDATE, as with punctuation_revised.tsv.

Mechanism:
  The English text is bound WordID-by-WordID. Where an English sentence ends
  (. ? ! ; …), the mapped segment holds the Greek clause boundary (as a hint).

  ENGLISH/GREEK WORD ORDER: English word order often differs from Greek. A Greek
  clause-final mark must attach to the Greek-final word, not to the word owned by
  the English-final span. So each fill is placed as follows:
    1. Segment the English spans between consecutive sentence-end events.
    2. Among the Greek words owned by that segment, take the LATEST word in
       Greek text order (morphology rowid order).
    3. Then cling up to 3 unowned Greek words (postpositive particles such as
       γάρ / δέ / οὖν / τε, which own no English span but follow the clause
       core), stopping before the next segment's first Greek word.
  The verse-end verdict itself is order-safe: the fallback `.` sits on the last
  Greek word of the verse by construction, and the EN evidence only decides
  whether a sentence really ends at the verse boundary.

  Quote parity is tracked in verse order across each chapter, because speeches
  open in one verse and close in a later one.

  EN '.'  -> GR '.'      EN '?'  -> GR ';' only if the verse contains an
                                  interrogative lexeme, else '.'
  EN ';'  -> GR '·'      EN '!'  -> GR '!'      EN '…' -> GR '…'
"""
import csv
import html
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict

BASE = '/home/eliran/dev/LXX-Rahlfs-1935/21_new_lxx_updates/20_formatted_greek_text'
LXX_DB = '/home/eliran/dev/LXX-Rahlfs-1935/21_new_lxx_updates/morphologyLXX.sqlite'
MAIN_BIBLE = '/home/eliran/dev/ABT-LXX/ABT-LXX.bible'
ALT_BIBLE = '/home/eliran/dev/ABT-LXX/ABT-LXX-a.bible'
OUT_TSV = BASE + '/punctuation_hints_from_abt.tsv'

EN_RE = re.compile(r'<en id="wl(\d+)">(.*?)</en>', re.S)
TAG_RE = re.compile(r'<[^>]*>')
SENTFINAL_EN = {'.', '?', '!', ';', '…'}
CLOSE_QUOTES = set('”"’»')     # closing marks ignored when hunting the verse-final terminal
MAX_CLING = 3                   # unowned postpositives allowed to cling to a clause end

# Interrogative lexemes (accent-stripped, lowercase, final sigma -> 'ϲ');
# τίς/τις collide once accents are stripped — acceptable for an advisory hint.
INTERROG = {'τιϲ', 'τι', 'τινα', 'τινοϲ', 'τιϲιν', 'τιϲι',
            'πωϲ', 'που', 'ποθεν', 'ποιοϲ', 'ποια', 'ποιον', 'ποιοι',
            'ποϲοϲ', 'ποϲον', 'αρα', 'μητι', 'ποτε'}


def norm(s):
    s = unicodedata.normalize('NFD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return s.lower().replace('ς', 'ϲ').strip()


def render(s):
    """Strip non-en markup, unescape entities."""
    return html.unescape(TAG_RE.sub('', s))


def parse_verse(raw):
    """Return (spans, chunks): spans = [(wid, text)] in English render order;
    chunks = [(span_index, text)] where inter-span text belongs to the previous
    span (index -1 = strictly leading text, owning nothing)."""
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


def map_char(en_char, interrog):
    if en_char == '.':
        return '.'
    if en_char == '?':
        return ';' if interrog else '.'
    if en_char == ';':
        return '·'
    if en_char == '!':
        return '!'
    if en_char == '…':
        return '…'
    return ''


def verdict_for(en_char, interrog):
    if en_char == '?':
        return 'verse-end-question' if interrog else 'verse-end-confirmed'
    if en_char == ';':
        return 'verse-end-semicolon'
    return 'verse-end-confirmed'


def main():
    # ---------- 1. scope: the verse-end-fallback verses ----------
    targets = {}
    with open(BASE + '/punct_fallback_log.tsv', encoding='utf-8') as f:
        it = iter(f)
        next(it)
        for line in it:
            p = line.rstrip('\n').split('\t')
            if len(p) >= 6 and p[4] == 'verse-end-fallback':
                b, c, v, w = int(p[0]), int(p[1]), int(p[2]), int(p[3])
                targets[(b, c, v, w)] = True
    print('fallback targets:', len(targets))

    vkeys = sorted({(b, c, v) for b, c, v, w in targets})

    # ---------- 2. morphology rows for the target verses ----------
    con = sqlite3.connect('file:%s?mode=ro' % LXX_DB, uri=True)
    con.execute('CREATE TEMP TABLE tk(b int, c int, v int)')
    con.executemany('INSERT INTO tk VALUES(?,?,?)', vkeys)
    rows = con.execute(
        'SELECT m.Book,m.Chapter,m.Verse,m.WordID,m.Word,m.Lexeme,'
        'm.Punctuation,m.Source,m.rowid FROM morphology m '
        'JOIN tk t ON t.b=m.Book AND t.c=m.Chapter AND t.v=m.Verse '
        'ORDER BY m.rowid').fetchall()
    con.close()

    verse_words = defaultdict(list)   # (b,c,v,source) -> [(WordID, Word, Lexeme, Punct)] in rowid order
    for b, c, v, w, word, lex, punct, src, rid in rows:
        verse_words[(b, c, v, src)].append((w, word, lex, punct))

    # ---------- 3. chapter texts from the ABT-LXX editions ----------
    need_ch = sorted({(b, c) for b, c, v in vkeys})
    texts = {'main': defaultdict(dict), 'alt': defaultdict(dict)}
    for path, store in ((MAIN_BIBLE, texts['main']), (ALT_BIBLE, texts['alt'])):
        con = sqlite3.connect('file:%s?mode=ro' % path, uri=True)
        con.execute('CREATE TEMP TABLE ck(b int, c int)')
        con.executemany('INSERT INTO ck VALUES(?,?)', need_ch)
        for b, c, v, sc in con.execute(
                'SELECT x.Book,x.Chapter,x.Verse,x.Scripture FROM Verses x '
                'JOIN ck t ON t.b=x.Book AND t.c=x.Chapter'):
            store[(b, c)][v] = sc
        con.close()
    missing = sum(1 for b, c, v in vkeys
                  if v not in texts['main'].get((b, c), {})
                  and v not in texts['alt'].get((b, c), {}))
    print('verses with no English row at all:', missing)

    # ---------- 4. walk chapters in verse order, tracking quote parity ----------
    need_ch_set = set(need_ch)
    out = []
    stats = Counter()
    C = Counter()
    seen_rows = set()

    def emit(b, c, v, wid, word, src, cur, hint, case, reason):
        key = (b, c, v, wid, case)
        if key in seen_rows:
            return
        seen_rows.add(key)
        out.append([b, c, v, wid, word, src, cur, hint, case, reason])
        stats[case] += 1

    for b, c in need_ch:
        for stream in ('main', 'alt'):
            ch_verses = (texts['main'] if stream == 'main' else texts['alt']).get((b, c), {})
            if not ch_verses:
                continue
            src = 'main' if stream == 'main' else 'alternate'
            par = 0
            for v in sorted(ch_verses):
                # quote parity must run even for non-target verses of the chapter
                spans, chunks = parse_verse(ch_verses[v])
                rendered = [(ei, render(txt)) for ei, txt in chunks]
                events = []   # (en_char, span_index)
                for ei, txt in rendered:
                    for ch_ in txt:
                        if ch_ == '“':
                            par += 1
                        elif ch_ == '”':
                            par = max(0, par - 1)
                        elif ch_ == '"':
                            par = 0 if par else 1
                        elif ch_ in SENTFINAL_EN:
                            events.append((ch_, ei))

                tw = verse_words.get((b, c, v, src))
                is_target = any((b, c, v, w) in targets for w, _, _, _ in (tw or []))
                if not is_target:
                    continue

                cur_by_wid = {w: p for w, _, _, p in tw}
                word_text = {w: wd for w, wd, _, _ in tw}
                pos_of = {w: i for i, (w, _, _, _) in enumerate(tw)}  # Greek text order
                verse_owned = {wid for wid, _ in spans if wid is not None}
                last_db_wid = tw[-1][0]
                interrog = any(norm(lex or '') in INTERROG for _, _, lex, _ in tw)

                wid_target = None
                for w, _, _, _ in tw:
                    if (b, c, v, w) in targets:
                        wid_target = w

                joined = ''.join(txt for _, txt in rendered).rstrip()
                final_terminal = None
                if joined:
                    j = len(joined) - 1
                    while j >= 0 and joined[j] in CLOSE_QUOTES:
                        j -= 1
                    if j >= 0 and joined[j] in SENTFINAL_EN:
                        final_terminal = joined[j]

                end_events = events[:-1] if final_terminal is not None else events

                # ---- verse-end verdict (order-safe: pinned to the last Greek word) ----
                if final_terminal is not None:
                    C['wid_mismatch'] += (wid_target != last_db_wid)
                    hint = map_char(final_terminal, interrog)
                    case = verdict_for(final_terminal, interrog)
                    owner = wid_target if wid_target is not None else last_db_wid
                    emit(b, c, v, owner, word_text.get(owner, ''), src,
                         cur_by_wid.get(owner, ''), hint, case,
                         "EN verse-final '%s' (ABT-LXX sentence boundary)" % final_terminal)
                else:
                    # English sentence continues into the next verse:
                    # the mechanical '.' fallback is a review flag, not a fact
                    if wid_target is not None:
                        last_char = joined[-1] if joined else ''
                        emit(b, c, v, wid_target, word_text.get(wid_target, ''), src,
                             cur_by_wid.get(wid_target, '.'), '', 'open-across-verse',
                             "EN verse continues (ends %r; quote-parity %d at verse end)"
                             % (last_char, par))
                        C['open'] += 1

                # ---- intra-verse fills with Greek-order-aware placement ----
                def fill(idx, ch_event):
                    """idx = index into events; place on Greek-final word of segment."""
                    en_c, ei = ch_event
                    prev_ei = events[idx - 1][1] if idx > 0 else -1
                    if ei < 0:
                        return
                    seg = [spans[k][0] for k in range(prev_ei + 1, ei + 1)
                           if k < len(spans) and spans[k][0] is not None]
                    ps = [pos_of[w] for w in seg if w in pos_of]
                    if not ps:
                        return
                    end = ps[-1]
                    # ceiling: first Greek word owned by the next segment
                    nxt_ei = events[idx + 1][1] if idx + 1 < len(events) else len(spans) - 1
                    nxt_ps = [pos_of[spans[k][0]] for k in range(ei + 1, nxt_ei + 1)
                              if k < len(spans) and spans[k][0] in pos_of]
                    nxt = min(nxt_ps) if nxt_ps else len(tw)
                    k = end
                    while k + 1 < min(nxt, len(tw)) and k - end < MAX_CLING \
                            and tw[k + 1][0] not in verse_owned:
                        k += 1
                    tgt = tw[k][0]
                    naive = spans[ei][0]
                    if tgt != naive:
                        C['order_fixes'] += 1
                    cur = cur_by_wid.get(tgt)
                    if cur is None or cur != '' or tgt == (wid_target or -1):
                        C['busy_skips'] += (cur != '' if cur is not None else 0)
                        return
                    hint = map_char(en_c, interrog)
                    if not hint:
                        return
                    case = {'.': 'intra-sentence-fill', '?': 'intra-question-fill',
                            ';': 'intra-semicolon-fill', '!': 'intra-exclamation-fill',
                            '…': 'intra-ellipsis-fill'}[en_c]
                    if en_c == '?' and not interrog:
                        hint, case = '.', 'intra-sentence-fill'
                    cling = k - end
                    emit(b, c, v, tgt, word_text.get(tgt, ''), src, cur, hint, case,
                         "EN intra-verse sentence end '%s' (ABT-LXX); Greek-final word of "
                         "mapped segment%s" % (en_c, ' (+%d unowned postpositive)' % cling
                                               if cling else ''))

                for i, ev in enumerate(end_events):
                    fill(i, ev)

    # ---------- 5. write ----------
    with open(OUT_TSV, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['Book', 'Chapter', 'Verse', 'WordID', 'Word', 'Stream',
                    'CurrentPunct', 'Hint', 'Case', 'Reason'])
        w.writerows(out)

    print('hint rows:', len(out))
    for k in sorted(stats):
        print('  %-22s %d' % (k, stats[k]))
    print('wid_mismatch (fallback wid vs last morphology word):', C['wid_mismatch'])
    print('fills moved by Greek-order rule:', C['order_fixes'])
    print('fills skipped (target word already punctuated):', C['busy_skips'])


if __name__ == '__main__':
    main()
