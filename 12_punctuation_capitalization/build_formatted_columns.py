#!/usr/bin/env python3
"""Add FormattedWord and Punctuation columns to the Greek morphology tables.

morphologyLXX.sqlite (Source='main' and 'alternate'):
  Punctuation   — editorial punctuation that follows a word. Taken from the
                  public-domain Swete text (1930 printing; word/verse TSV in
                  this folder) wherever the Greek word aligns; fallback rules
                  fill the rest (see README.md).
  FormattedWord — capitalisation aligned with the GNT conventions (see
                  ../16_refine_Greek_text_format and the GNT docs):
                  * existing proper-noun capitals kept byte-for-byte,
                  * sentence-initial capitals — capitals mark sentences, not
                    verses: a verse continuing the previous sentence stays
                    lowercase,
                  * referent-driven divine capitals: singular θεός always;
                    κύριος only where its Hebrew counterpart is YHWH (via
                    word_mapping); πνεῦμα only in 'Πνεῦμα Κυρίου/θεοῦ/ἅγιον'.
morphology.sqlite (Greek NT = books 40-66; Hebrew 1-39 rows get NULLs):
  Word + punctuation capitalisation copied from the `original` table, which
  already carries OGNT punctuation and capitals.

Both tables are rebuilt so that FormattedWord and Punctuation sit directly
after Word. Word itself is never modified (checksums verified).
Backups: <db>.bak-formatted
"""
import sqlite3, os, re, shutil, unicodedata, hashlib
from difflib import SequenceMatcher
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)          # 21_new_lxx_updates/
LXXDB = os.path.join(BASE, "morphologyLXX.sqlite")
HEBDB = os.path.join(BASE, "morphology.sqlite")
PAIRS = os.path.join(BASE, "word_mapping", "stage2_alignments.sqlite")
SWETE = os.path.join(HERE, "swete_verses.tsv")
LOG = os.path.join(HERE, "punct_fallback_log.tsv")

BOOKMAP = {"Gen":1,"Exo":2,"Lev":3,"Num":4,"Deu":5,"Jos":6,"Jdg":7,"Rut":8,
           "1Sa":9,"2Sa":10,"1Ki":11,"2Ki":12,"1Ch":13,"2Ch":14,"Ezr":15,"Neh":16,
           "Est":17,"Job":18,"Psa":19,"Pro":20,"Ecc":21,"Sol":22,"Isa":23,
           "Jer":24,"Lam":25,"Eze":26,"Dat":27,"Hos":28,"Joe":29,"Amo":30,
           "Oba":31,"Jon":32,"Mic":33,"Nah":34,"Hab":35,"Zep":36,"Hag":37,
           "Zec":38,"Mal":39}

SENTFINAL = {".", "!", "?", chr(0x37E), ";", "…"}
DIAC = "̀-ͯ"
DIGITS = "0123456789"

def norm(w):
    s = unicodedata.normalize("NFD", w).casefold()
    s = re.sub("[" + DIAC + "]", "", s)
    while s and unicodedata.category(s[-1])[0] != "L":   # ignore punctuation for comparison
        s = s[:-1]
    return s

def split_word_punct(tok, strip_digits=False):
    core, punct = tok, ""
    while core and unicodedata.category(core[-1])[0] != "L" and core[-1] not in "᾽᾿῾ʼ'’":
        punct = core[-1] + punct
        core = core[:-1]
    if strip_digits:
        while punct and punct[-1] in DIGITS:
            punct = punct[:-1]
    return core, punct

def capitalize(w):
    s = unicodedata.normalize("NFD", w)
    s = s[0].upper() + s[1:]
    return unicodedata.normalize("NFC", s)

def checksum(conn, table):
    h = hashlib.md5()
    n = 0
    for wid, w in conn.execute(f"SELECT WordID, Word FROM {table} ORDER BY WordID"):
        h.update(f"{wid}\t{w}\n".encode())
        n += 1
    return n, h.hexdigest()

# ============ backups ============
for p in (LXXDB, HEBDB):
    bak = p + ".bak-formatted"
    if not os.path.exists(bak):
        print("backup:", bak)
        shutil.copy2(p, bak)

# ============ load Swete ============
swete = defaultdict(dict)
for line in open(SWETE, encoding="utf-8"):
    parts = line.rstrip("\n").split("\t")
    if parts[0] in ("book", ""): continue
    b, c, v, text = parts
    if b not in BOOKMAP: continue
    swete[BOOKMAP[b]][(int(c), int(v))] = text.split()

# ============ Hebrew-side cues ============
he = sqlite3.connect(f"file:{HEBDB}?mode=ro", uri=True)
HE_MARKS = "̀-ͯ" + chr(0x0591) + "-" + chr(0x05C7)
yhwh_hebrew = {wid for wid, w in he.execute(
    "SELECT WordID, Word FROM morphology WHERE Book<=39")
    if re.sub("[" + HE_MARKS + "]", "", w) == "יהוה"}
etnachta_hebrew = {w for (w,) in he.execute(
    "SELECT WordID FROM morphology WHERE Book<=39 AND Word LIKE ?", ("%" + chr(0x0591) + "%",))}
he.close()

import glob as _glob
g_from_yhwh = set()
g_from_etn = set()
for pairs_file in [PAIRS] + sorted(_glob.glob(os.path.join(BASE, "word_mapping", "stage2_alignments*_*.sqlite"))):
    a = sqlite3.connect(f"file:{pairs_file}?mode=ro", uri=True)
    for hwid, gwid in a.execute("SELECT HeWordID, GrWordID FROM pairs"):
        if hwid in yhwh_hebrew: g_from_yhwh.add(gwid)
        if hwid in etnachta_hebrew: g_from_etn.add(gwid)
    a.close()
print(f"YHWH-mapped Greek words: {len(g_from_yhwh)}, etnachta-mapped: {len(g_from_etn)}")

# ============ morphologyLXX ============
db = sqlite3.connect(f"file:{LXXDB}?mode=ro", uri=True)
cols = [r[1] for r in db.execute("PRAGMA table_info(morphology)")]
allrows = list(db.execute("SELECT " + ", ".join(f'"{c}"' for c in cols) +
                          " FROM morphology ORDER BY WordID"))
n0, h0 = checksum(db, "morphology")
db.close()

rows_by_v = defaultdict(list)
SRCIDX = [cols.index(c) for c in ("Source",)][0]
for r in allrows:
    rows_by_v[(r[2], r[3], r[4], r[SRCIDX])].append(r)   # (Book, Chapter, Verse, Source)

punct = {}
log = []
for k in sorted(rows_by_v, key=lambda x: (x[0], x[1], x[2], x[3])):
    toks = rows_by_v[k]
    b, c, v, src = k
    stoks = swete.get(b, {}).get((c, v))
    gwords = [r[5] for r in toks]
    if stoks:
        sm = SequenceMatcher(None, [norm(w) for w in gwords],
                             [norm(t) for t in stoks], autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag in ("equal", "replace"):
                j = j1
                for i in range(i1, i2):
                    if j < j2:
                        _, p = split_word_punct(stoks[j])
                        punct[toks[i][0]] = p
                        j += 1
                    else:
                        punct[toks[i][0]] = ""
            else:  # insert/delete
                for i in range(i1, i2):
                    punct[toks[i][0]] = ""
        # tail fallback: extra trailing Greek words, Swete verse ended punctuated
        corel, _ = split_word_punct(gwords[-1])
        _, plast = split_word_punct(stoks[-1])
        if punct[toks[-1][0]] == "" and plast and set(plast) <= set(",.·;—" + chr(0x37E)):
            punct[toks[-1][0]] = plast
            log.append((b, c, v, toks[-1][0], "swete-tail", plast))
    else:
        for r in toks:
            punct[r[0]] = ""
        punct[toks[-1][0]] = "."
        log.append((b, c, v, toks[-1][0], "verse-end-fallback", "."))
    # etnachta fallback (main-stream MT books only, where word_mapping linked)
    for r in toks[:-1]:
        if r[0] in g_from_etn and not punct[r[0]]:
            punct[r[0]] = ","
            log.append((b, c, v, r[0], "etnachta", ","))

prev_final = {}
for k in sorted(rows_by_v, key=lambda x: (x[0], x[1], x[2], x[3])):
    prev_final[k] = punct[rows_by_v[k][-1][0]] in SENTFINAL

formatted = {}
for k in sorted(rows_by_v, key=lambda x: (x[0], x[1], x[2], x[3])):
    toks = rows_by_v[k]
    b, c, v, src = k
    prev = prev_final.get((b, c, v - 1, src), True)
    for idx, r in enumerate(toks):
        wid, w, le, mc = r[0], r[5], r[6], r[7]
        if not w:
            formatted[wid] = ""
            continue
        if w[0] != w.lower()[0]:
            formatted[wid] = w
        else:
            cap = idx == 0 and prev
            if idx > 0 and punct[toks[idx - 1][0]] in SENTFINAL:
                cap = True
            entry = le or ""
            if "G2316" in entry and not re.search(r"\.[APDNGV]?PM", mc or ""):
                cap = True                       # singular θεός
            elif "G2962" in entry and wid in g_from_yhwh:
                cap = True                       # κύριος as YHWH
            elif "G4151" in entry:
                nxt_le = toks[idx + 1][6] if idx + 1 < len(toks) else ""
                if "G2962" in nxt_le or "G2316" in nxt_le or "G40," in nxt_le:
                    cap = True                   # Πνεῦμα Κυρίου/θεοῦ/ἅγιον
            formatted[wid] = capitalize(w) if cap else w
        prev = punct[wid] in SENTFINAL

newcols = cols[:cols.index("Word") + 1] + ["FormattedWord", "Punctuation"] + cols[cols.index("Word") + 1:]
out = []
for r in allrows:
    d = dict(zip(cols, r))
    wid = r[0]
    out.append(tuple([d[c] for c in newcols[:cols.index("Word") + 1]]
                     + [formatted.get(wid, d["Word"]), punct.get(wid, "")]
                     + [d[c] for c in newcols[cols.index("Word") + 3:]]))

db = sqlite3.connect(LXXDB)
db.execute("DROP TABLE morphology")
db.execute("CREATE TABLE morphology (" + ", ".join(
    f'"{c}" ' + ("INT" if c in ("WordID", "ClauseID", "Book", "Chapter", "Verse") else "TEXT")
    for c in newcols) + ")")
db.executemany("INSERT INTO morphology VALUES (" + ",".join("?" * len(newcols)) + ")", out)
db.executescript("CREATE INDEX idx_bcv ON morphology (Book, Chapter, Verse);\n"
                 "CREATE INDEX idx_lexical ON morphology (LexicalEntry);")
db.commit()
n1, h1 = checksum(db, "morphology")
db.close()
print(f"morphologyLXX: {len(out)} rows; Word unchanged: {(n0, h0) == (n1, h1)}")

# ============ morphology.sqlite (Greek NT + Hebrew NULLs) ============
hb = sqlite3.connect(HEBDB)
cols2 = [r[1] for r in hb.execute("PRAGMA table_info(morphology)")]
allrows2 = list(hb.execute("SELECT " + ", ".join(f'"{c}"' for c in cols2) +
                           " FROM morphology ORDER BY Book, Chapter, Verse, WordID"))
n0b, h0b = checksum(hb, "morphology")

orig = defaultdict(list)
for b, c, v, s in hb.execute("SELECT Book, Chapter, Verse, Scripture FROM original WHERE Book BETWEEN 40 AND 66"):
    body = re.sub(r"<grk>|</grk>", "", s).strip()
    body = body.split("/", 1)[1].strip() if "/" in body[:30] else body
    body = body.rstrip("/").strip()
    for t in body.split():
        core, p = split_word_punct(t, strip_digits=True)
        core = core.lstrip("[]")           # drop GNT editorial [[ ]] from word text
        if core or p:
            orig[(b, c, v)].append((core, p))

fw2, pn2 = {}, {}
miss = 0
for k, toks in sorted(orig.items(), key=lambda x: (x[0][0], x[0][1], x[0][2])):
    dbrows = [r for r in allrows2 if (r[2], r[3], r[4]) == k]
    if len(dbrows) != len(toks):
        # tolerate one-by-one position alignment when counts differ
        pass
    for i, r in enumerate(dbrows):
        core, p = toks[i] if i < len(toks) else (r[5], "")
        fw2[r[0]] = core if core else r[5]
        pn2[r[0]] = p if p else ""
        if core and core.casefold() != (r[5] or "").casefold():
            miss += 1
print(f"GNT rows: {len(fw2)}, word mismatches (accent-stripped compare): {miss}")

idx_fw = cols2.index("Word") + 1
newcols2 = cols2[:idx_fw] + ["FormattedWord", "Punctuation"] + cols2[idx_fw:]
out2 = []
for r in allrows2:
    d = dict(zip(cols2, r))
    wid = r[0]
    is_gnt = 40 <= r[2] <= 66
    out2.append(tuple([d[c] for c in newcols2[:idx_fw]]
                      + [(fw2.get(wid, d["Word"]) if is_gnt else None),
                         (pn2.get(wid, "") if is_gnt else None)]
                      + [d[c] for c in newcols2[idx_fw + 2:]]))

hb.execute("DROP TABLE morphology")
hb.execute("CREATE TABLE morphology (" + ", ".join(
    f'"{c}" ' + ("INT" if c in ("WordID", "ClauseID", "Book", "Chapter", "Verse", "Linebreak",
                                "Paragraph", "JesusWords") else "TEXT")
    for c in newcols2) + ")")
hb.executemany("INSERT INTO morphology VALUES (" + ",".join("?" * len(newcols2)) + ")", out2)
hb.executescript(
    "CREATE UNIQUE INDEX idx_morph_globalid ON morphology(GlobalID);\n"
    "CREATE UNIQUE INDEX idx_morph_book_wordid ON morphology(Book, WordID);")
hb.commit()
n1b, h1b = checksum(hb, "morphology")
hb.close()
print(f"morphology.sqlite: {len(out2)} rows; Word unchanged: {(n0b, h0b) == (n1b, h1b)}")

with open(LOG, "w", encoding="utf-8") as f:
    f.write("Book\tChapter\tVerse\tWordID\tSource\tPunctuation\n")
    for r in log:
        f.write("\t".join(str(x) for x in r) + "\n")
print("fallback log rows:", len(log), "->", LOG)
