#!/usr/bin/env python3
"""Full analysis of clause segmentation for the LXX Greek database.

Analyzes morphologyLXX.sqlite and derives a deterministic clause segmentation
 mirroring the Hebrew morphology.sqlite `ClauseID` semantics:

  - a clause unit begins at a clause-initial connective / relative /
    interrogative (the Greek counterpart of the Hebrew waw-class boundary)
  - clauses never span verse boundaries (verified for Hebrew: 0 cases)
  - global sequential integer ClauseID, assigned in WordID order

This script ANALYZES and reports only (no DB writes); add_greek_clauseid.py
applies the final rules to the database.
"""
import sqlite3, os, unicodedata
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
G_DB = os.path.join(BASE, "morphologyLXX.sqlite")
H_DB = os.path.join(BASE, "morphology.sqlite")

# ---- segmentation rules (tuned against Hebrew granularity) ----
# Lexemes are compared AFTER strip_accents() (NFD-stripped, lowercased,
# final sigma -> σ): use exactly the normalized forms below.
STARTERS_C = {
    "και", "οτι", "ωσ", "εαν", "ει", "ινα", "ουδε", "αλλα", "διοτι", "εωσ",
    "οπωσ", "ωστε", "επει", "διο", "καθωσ", "επειδη", "καθοτι", "ειτε",
    "μηδε", "ουτε", "καν", "καιπερ",
}
STARTERS_X = {"δε", "γαρ", "ουν", "μεν", "δη", "αρα", "τοινυν", "οπου"}

def strip_accents(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s or "")
                if unicodedata.category(c) != "Mn").lower()
    return s.replace("ς", "σ")   # final sigma -> plain, so set-membership matches

SENTFINAL_PUNCT = {".", ";", "!", chr(0x37E), ";", "…"}   # Swete sentence-end marks

def verb_mood(code):
    """finite / None for a V code like 'V.AAI3S' (mood char = index 4)."""
    if not code or not code.startswith("V") or len(code) < 5:
        return None
    m = code[4]
    return "finite" if m in "IDSO" else ("inf" if m == "N" else
           ("part" if m == "P" else None))

def segment(rows, verbose_rules=None):
    """rows: (WordID, Book, Chapter, Verse, Word, Lexeme, MorphologyCode, Source, Punctuation).
    Returns clause_of per word, boundaries Counter, clause_hist Counter."""
    clause_of = []
    boundaries = Counter()
    clause_hist = Counter()
    cid = 0
    verb_in_cur = False
    cur_len = 0
    rel_in_cur = False
    prev = None    # (bcv, source)
    prev_fam = None
    for i, (wid, b, c, v, word, lex, code, src, punct) in enumerate(rows):
        bcv = (b, c, v)
        why = None
        fam = (code or "").split("+")[0].split(".")[0]
        lex_s = strip_accents(lex.split("+")[0] if "+" in (lex or "") else lex)
        punct = punct or ""
        # ---- punctuation anchor layer (v2) ----
        # a sentence-final mark on the previous word ends the clause there,
        # unless the "sentence" that follows is really a phrase continuation
        # (transcription quirks: 'ἐν; τῷ', 'σου; ὁ') or a editorial διάψαλμα.
        if cur_len and prev == (bcv, src) and rows[i - 1][8] in SENTFINAL_PUNCT:
            allow = True
            if lex_s == "διαψαλμα":
                allow = False                     # psalm interjection attaches back
            elif fam == "P":
                allow = False                     # preposition attaches forward
            elif fam == "RA":
                nw = rows[i + 1] if i + 1 < len(rows) else None
                if nw and (nw[1], nw[2], nw[3]) == bcv and nw[7] == src:
                    l2 = strip_accents(nw[5] or "")
                    allow = l2 in STARTERS_X or l2 in STARTERS_C or verb_mood(nw[6]) == "finite"
                else:
                    allow = False                 # verse ended next to the mark anyway
            elif fam == "RR" or fam == "RX":
                allow = False                     # relative cannot open after a stop
            if allow:
                cid += 1
                clause_hist[cur_len] += 1
                boundaries["PUNCT:sentence"] += 1
                if verbose_rules is not None:
                    verbose_rules.append((bcv, "PUNCT:sentence"))
                verb_in_cur = False
                rel_in_cur = False
                cur_len = 0
        if cur_len and prev == (bcv, src):
            rel_hit = rel_in_cur or lex_s == "οιοσ"
            if prev_fam == "P":
                why = None                      # preposition attaches to what follows
            elif (fam == "C" and lex_s in STARTERS_C) or \
                 (fam == "X" and lex_s in STARTERS_X and prev_fam not in ("C", "X")):
                # a C/X starter only starts a clause if a finite verb turns up
                # within the next 5 words (same verse/stream) — otherwise it
                # coordinates inside the current clause (καὶ τὴν γῆν after its verb)
                why = None
                for w2 in rows[i + 1:i + 6]:
                    if (w2[1], w2[2], w2[3]) != bcv or w2[7] != src:
                        break                       # clause never spans verses/streams
                    if verb_mood(w2[6]) == "finite":
                        why = ("C:" if fam == "C" else "X:") + lex_s
                        break
                if why:
                    boundaries[why] += 0  # (counted below when fired)
            elif fam in ("RR", "RX"):
                why = "RR:relative"
            elif fam == "RI":
                why = "RI:interrog"
            elif verb_mood(code) == "finite" and verb_in_cur and cur_len >= 4 and not rel_hit:
                why = "FIN:asyndetic"           # second finite verb: new unit (Hebrew quote-clauses)
            if why:
                if (verb_in_cur and cur_len >= 2) or (not verb_in_cur and cur_len >= 3):
                    cid += 1
                    clause_hist[cur_len] += 1
                    boundaries[why] += 1
                    if verbose_rules is not None:
                        verbose_rules.append((bcv, why))
                    verb_in_cur = False
                    rel_in_cur = False
                    cur_len = 0
                else:
                    boundaries["held:" + why] += 1
        # boundaries: verse clip (Hebrew semantics) and Source-stream restart
        if cur_len and prev and (prev[0] != bcv or prev[1] != src):
            clause_hist[cur_len] += 1
            cid += 1
            verb_in_cur = False
            rel_in_cur = False
            cur_len = 0
        clause_of.append(cid)
        cur_len += 1
        if verb_mood(code) == "finite":
            verb_in_cur = True
        if fam in ("RR", "RX") or lex_s == "οιοσ":
            rel_in_cur = True
        prev = (bcv, src)
        prev_fam = fam
    if cur_len:
        clause_hist[cur_len] += 1
    return clause_of, boundaries, clause_hist

def main():
    g = sqlite3.connect(G_DB)
    h = sqlite3.connect(H_DB)

    print("== Hebrew reference ==")
    he_c = h.execute("select count(distinct ClauseID) from morphology where Book<=39").fetchone()[0]
    he_w = h.execute("select count(*) from morphology where Book<=39").fetchone()[0]
    print(f"Hebrew books 1-39: {he_c} clauses / {he_w} words -> {he_w/he_c:.2f} words/clause")
    print("Hebrew clauses spanning >1 verse:",
          h.execute("""select count(*) from (
            select ClauseID from morphology group by ClauseID
            having count(distinct Book||':'||Chapter||':'||Verse) > 1)""").fetchone()[0])

    rows = g.execute("""SELECT WordID, Book, Chapter, Verse, Word, Lexeme, MorphologyCode, Source, Punctuation
                        FROM morphology ORDER BY WordID""").fetchall()
    events = []
    clause_of, boundaries, clause_hist = segment(rows, verbose_rules=events)

    total_clauses = clause_of[-1] + 1
    print(f"\n== Greek segmentation result ==")
    print(f"clauses: {total_clauses} | words: {len(rows)} | avg words/clause: {len(rows)/total_clauses:.2f}")
    # per-book clause counts
    book_first = {}
    for row, cl in zip(rows, clause_of):
        b = row[1]
        key = (b, cl)
        book_first.setdefault(b, set()).add(cl)
    print("\n== per-book clause granularity ==")
    print(f"  {'book':>4} {'clauses':>7} {'words':>7} {'avg len':>7}")
    for b in range(1, 92):
        if b in book_first:
            nb = len(book_first[b])
            nw = sum(1 for r in rows if r[1] == b)
            print(f"  {b:>4} {nb:>7} {nw:>7} {nw/nb:>7.2f}")
    import statistics
    lens = sorted(clause_hist.elements())
    print("\n== clause-length distribution ==")
    print("  median:", statistics.median(lens), "| p90:", lens[int(0.9*len(lens))],
          "| p99:", lens[int(0.99*len(lens))], "| max:", lens[-1])
    for k in sorted(clause_hist)[:10]:
        print(f"   len {k}: {clause_hist[k]}")
    print("\n== boundaries fired (top 30) ==")
    for k, n in boundaries.most_common(30):
        print(f"   {k:>30}: {n}")

    # sample verses for manual check
    print("\n== sample verses ==")
    want = {(1,1,1), (1,1,2), (18,1,1), (17,1,17), (27,12,1), (22,23,1), (24,29,11)}
    cur_sample, acc = None, []
    for row, cl in zip(rows, clause_of):
        bcv = row[1], row[2], row[3]
        if bcv in want:
            if cl != cur_sample and acc:
                print(f"   {' / '.join(a[4] for a in acc)}")
                acc = []
            acc.append(row)
            cur_sample = cl
    print()

if __name__ == "__main__":
    main()
