#!/usr/bin/env python3
"""
fix_capitalisation_consistency.py — align `FormattedWord` capitals with the
adopted punctuation set.

The capitalisation rule (GNT convention): a word is capitalised when the
preceding word — or the last word of the previous verse — carries sentence-final
punctuation (`.` `;` `!` `?`), except (1) proper-noun caps already in `Word`,
(2) divine-referent capitals (θεός singular; κύριος where the Hebrew counterpart
is the Tetragrammaton; Πνεῦμα in phrases; υἱός deliberately lowercase).

Scope: only the word immediately AFTER a word whose `Punctuation` changed
sentence-finality in the 2026-12-15 adoption — nothing else re-derived.
  promotions: old non-final -> new final (∅→. ; !, ,→. ; !)   [3,328]
  demotions:  old final -> new non-final (.→∅ , ·)            [562]

Decision per candidate:
  * `Word` already capital-initial → keep (rule 1).
  * special/divine lemmas (θεός, κύριος, πνεῦμα, υἱός): decided by the shipped
    build's empirical behaviour (capitalisation rate of the lemma when the
    preceding mark is sentence-final / not, measured on the pre-adoption data) —
    the divine rules are honoured without re-deriving word_mapping.
  * regular lemmas: follow the punctuation rule directly.
  * thin (n<8 after-final / n<20 mid-flow) or split (0.05..0.95) empirical
    evidence, or a book-boundary next word → punct_review/capital_fix_uncertain.tsv
    for individual reading.
"""
import csv
import shutil
import sqlite3
import unicodedata
from collections import defaultdict

BASE = '/home/eliran/dev/LXX-Rahlfs-1935/21_new_lxx_updates'
OLD_DB = BASE + '/morphologyLXX.sqlite.bak-punctadopt'
NEW_DB = BASE + '/morphologyLXX.sqlite'
SENTFINAL = {'.', ';', '!', '?'}
SPECIAL = {'θεοϲ', 'κυριοϲ', 'πνευμα', 'υιοϲ'}
LOW = 0.05
HIGH = 0.95


def norm(s):
    s = unicodedata.normalize('NFD', s or '')
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return s.lower().replace('ς', 'ϲ').strip()


def first_alpha(s):
    for ch in s:
        if ch.isalpha():
            return ch
    return None


def flip_upper(s):
    fc = first_alpha(s)
    return s.replace(fc, fc.upper(), 1) if fc is not None and fc != fc.upper() else s


def flip_lower(s):
    fc = first_alpha(s)
    return s.replace(fc, fc.lower(), 1) if fc is not None and fc != fc.lower() else s


def load(path):
    out = []
    con = sqlite3.connect('file:%s?mode=ro' % path, uri=True)
    for rid, b, c, v, w, word, lex, fw, p, src in con.execute(
            'SELECT rowid,Book,Chapter,Verse,WordID,Word,Lexeme,FormattedWord,'
            'Punctuation,Source FROM morphology ORDER BY rowid'):
        out.append((rid, b, c, v, w, word, lex or '', fw or '', (p or ''), src))
    con.close()
    return out


def main():
    shutil.copyfile(NEW_DB, BASE + '/morphologyLXX.sqlite.bak-capfix')
    old = load(OLD_DB)
    new = load(NEW_DB)
    assert len(old) == len(new)
    for o, n in zip(old, new):
        assert o[0] == n[0] and o[4] == n[4]

    # per-stream word sequence + position index
    seq = defaultdict(list)
    pos = {}
    for i, r in enumerate(old):
        seq[r[9]].append(i)
    for s, idx in seq.items():
        for k, j in enumerate(idx):
            pos[j] = (s, k)

    # candidates: (j, expect_cap, note) where j = the NEXT word of a changed row
    cands = []
    for i in range(len(old)):
        if old[i][9] not in ('main', 'alternate'):
            continue
        so, sn = old[i][8] in SENTFINAL, new[i][8] in SENTFINAL
        if so == sn or old[i][8] == new[i][8]:
            continue
        s, k = pos[i]
        idx = seq[s]
        if k + 1 >= len(idx):
            continue  # no following word in this stream
        j = idx[k + 1]
        if old[j][1] != old[i][1]:  # book boundary — original rule unclear
            cands.append((j, sn, 'book-boundary next word', i))
            continue
        cands.append((j, sn, '', i))

    # empirical lemma behaviour on the pre-adoption build
    emp = defaultdict(lambda: [0, 0, 0, 0])
    for s, idx in seq.items():
        for k, j in enumerate(idx):
            r = old[j]
            if r[9] not in ('main', 'alternate'):
                continue
            fc = first_alpha(r[7])
            if fc is None:
                continue
            cap = fc.isupper()
            afterf = (old[idx[k - 1]][8] in SENTFINAL) if k > 0 else False
            e = emp[norm(r[6])]
            if afterf:
                e[0 if cap else 2] += 1
            else:
                e[1 if cap else 3] += 1

    ups, downs, keeps = [], [], 0
    uncertain = []
    seen = set()
    n_skip_wordcap = n_skip_noalpha = 0
    for j, want_cap, note, i in cands:
        if j in seen:
            continue
        seen.add(j)
        r = new[j]
        fc = first_alpha(r[7])
        if fc is None:
            n_skip_noalpha += 1
            continue
        if first_alpha(r[5]) and first_alpha(r[5]).isupper():
            n_skip_wordcap += 1
            continue  # proper-noun cap in Word itself
        lemma = norm(r[6])
        if lemma in SPECIAL:
            e = emp.get(lemma) or [0, 0, 0, 0]
            if want_cap:
                n_fin = e[0] + e[2]
                rate = e[0] / n_fin if n_fin >= 8 else None
            else:
                n_mid = e[1] + e[3]
                rate = e[1] / n_mid if n_mid >= 20 else None
            if rate is None:
                uncertain.append((j, want_cap, i, 'thin evidence (%s)' % e))
                continue
            if not want_cap:
                if rate < LOW:
                    if fc.isupper():
                        downs.append(j)
                    else:
                        keeps += 1
                elif rate > HIGH:
                    keeps += 1  # divine rule holds the capital
                else:
                    uncertain.append((j, want_cap, i, 'split mid-flow rate %.2f (%s)' % (rate, e)))
            else:
                if rate > HIGH:
                    if not fc.isupper():
                        ups.append(j)
                    else:
                        keeps += 1
                elif rate < LOW:
                    keeps += 1  # divine rule keeps sentence-initial lowercase
                else:
                    uncertain.append((j, want_cap, i, 'split after-final rate %.2f (%s)' % (rate, e)))
            continue
        # regular lemma
        if want_cap and not fc.isupper():
            ups.append(j)
        elif (not want_cap) and fc.isupper():
            downs.append(j)
        else:
            keeps += 1

    up_forms = {j: new[j][7] for j in ups}
    down_forms = {j: new[j][7] for j in downs}
    con = sqlite3.connect(NEW_DB)
    # note: list index j corresponds to rowid j+1; use the actual rowid
    con.executemany('UPDATE morphology SET FormattedWord=? WHERE rowid=?',
                    [(flip_upper(up_forms[j]), new[j][0]) for j in ups])
    con.executemany('UPDATE morphology SET FormattedWord=? WHERE rowid=?',
                    [(flip_lower(down_forms[j]), new[j][0]) for j in downs])
    con.commit()
    con.close()
    print('candidates:', len(cands))
    print('skipped (Word-source proper-noun caps kept):', n_skip_wordcap,
          '| skipped (no alphabetic FormattedWord):', n_skip_noalpha)
    print('promotions applied:', len(ups), '| demotions applied:', len(downs),
          '| consistent as-was:', keeps)
    assert len(cands) == len(ups) + len(downs) + keeps + len(uncertain) \
        + n_skip_wordcap + n_skip_noalpha, 'accounting gap'

    with open(BASE + '/20_formatted_greek_text/punct_review/capital_fix_uncertain.tsv',
              'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['Book', 'Chapter', 'Verse', 'WordID', 'Stream', 'GreekWord', 'Lexeme',
                    'FormattedWord', 'OldPunct', 'NewPunct', 'ExpectCap', 'Note'])
        for j, want_cap, i, note in uncertain:
            r = new[j]
            w.writerow([r[1], r[2], r[3], r[4], r[9], r[5], r[6], r[7],
                        old[i][8], new[i][8],
                        int(want_cap), note])
    print('uncertain rows:', len(uncertain), '-> punct_review/capital_fix_uncertain.tsv')


if __name__ == '__main__':
    main()
