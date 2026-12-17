#!/usr/bin/env python3
r"""Build ARLXX-Par.bible / ARLXX-Par-a.bible from ARLXX.bible / ARLXX-a.bible
in the AHGB-Par.bible parallel style.

Modeled on the Greek New Testament parallel edition
`/home/eliran/biblemate/data/original/AHGB-Par.bible`, whose `Bible`
rows show, per verse, the tagged Greek word sequence and then the
clause panels:

    <verse><vid …>n</vid> <grk … class="cCLAUSE GSTRONG">Word</grk> …
    <br><br><div class="cltrans"><cit>
    <grk … class="cCLAUSE GSTRONG">Word</grk><gntint>gloss</gntint> …
    </cit><trans1></trans1><trans2></trans2></div> …
    <br></verse>

LXX conventions (modelled on the AHGB-Par Greek, with the `cl` class
prefix from the LXX editions; as in AHGB-Par, whose `<cl id="cN">`
wrappers were removed too, the clause `<div>` is used directly as the
panel element):

- Every `<grk>` word tag in `Bible` carries
  `class="cl<ClauseID> G<Strong>"` (ClauseID = the global clause
  number from `morphologyLXX.sqlite`, 0..83,519; Strong's = the first
  `G\d+` of the word's LexicalEntry) and the word's punctuation mark
  wrapped in `<pm>` right after the word text, as in
  `ARLXX.bible`/`ARLXX-Int.bible`: `<grk …>γῆν<pm>.</pm></grk>`.
- One plain `<div class="cltrans">` panel per clause per verse, in
  verse order (no id; the clause shows in the word-tag classes):
  inside `<cit>` each word repeats exactly as in the model edition —
  bare word text (no `<pm>`) keeping its clause class — followed by
  `<gntint>` with the word's `Interlinear` gloss, whose text carries
  the punctuation mark (as in AHGB-Par, e.g. "crowds,");
  `<trans1>`/`<trans2>` stay empty.
- `Verses` stores the same words but without clause classes, with
  `<pm>` punctuation: `<grk id="wlN">γῆν<pm>.</pm></grk>`.
- `VersesPlain` stores bare words without punctuation and without
  clause classes, as in AHGB-Par.
- All layout markup (`<verse>`, `<vid>`, headings, `<br>` runs, the
  `Notes` table) is taken from the source editions untouched; word
  forms, punctuation, clause numbers, Strong's numbers and glosses are
  re-read from `morphologyLXX.sqlite` on every run, so this edition
  always matches `ARLXX.bible`/`ARLXX-a.bible`.

The targets are pure derivatives of the sources: every run
re-copies the source and rebuilds all rows.

Run:    python3 -I reformat_lxx_par_bibles.py
"""

import os
import re
import shutil
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "morphologyLXX.sqlite")
TARGETS = [
    ("main", os.path.join(HERE, "ARLXX.bible"), os.path.join(HERE, "ARLXX-Par.bible"),
     "Accord Rahlfs Septuagint (Parallel Edition)", "ARLXX-Par"),
    ("alternate", os.path.join(HERE, "ARLXX-a.bible"), os.path.join(HERE, "ARLXX-Par-a.bible"),
     "Accord Rahlfs Septuagint [alternate] (Parallel Edition)", "ARLXX-Par-a"),
]
G_RE = re.compile(r"G\d+")
GRK_RE = re.compile(
    r'<grk id="wl(\d+)"(?: class="[^"]*")?>((?:[^<]|<pm>[^<]*</pm>)*)</grk>')
PM_RE = re.compile(r"<pm>([^<]*)</pm>")
PM_INNER_RE = re.compile(r"<pm>([^<]*)</pm>\Z")
VERSE_RE = re.compile(r"<verse>.*?</verse>", re.S)
CLOSERS = set(".,;:!?··—–)]}。”…")  # do not append a mark twice

INFO_TEXT = (
    "Septuagint (Rahlfs 1935) parallel edition, built for AccordBible "
    "in the AHGB-Par word-tag style from `ARLXX.bible`/`ARLXX-a.bible` "
    "and `morphologyLXX.sqlite`. Each `Bible` verse shows the Greek word "
    "sequence with `class=\"clCLAUSE GSTRONG\"` word tags (ClauseIDs are "
    "the global clause numbers 0..83,519 from `morphologyLXX.sqlite`, "
    "Strong's numbers the first `G` number of each word) — the AHGB Par "
    "classes use a `c` prefix, this Septuagint edition `cl` — followed "
    "by one plain `<div class=\"cltrans\">` panel per clause (no id; the "
    "clause numbers show in the word-tag classes), whose `<cit>` section "
    "repeats each clause word with its class and its `<gntint>` "
    "Interlinear gloss and empty `<trans1>`/`<trans2>` slots. The word's "
    "punctuation mark is "
    "written as a `<pm>` tag right after the word in the verse word "
    "sequence (as in `ARLXX.bible`) and rides at the end of the `<gntint>` "
    "gloss inside the clause panel; `Verses` carries the same `<pm>` "
    "punctuation without clause classes, and `VersesPlain` carries bare "
    "words without punctuation. `reformat_lxx_par_bibles.py` re-reads word forms, "
    "punctuation, clause numbers, Strong's numbers and glosses from "
    "`morphologyLXX.sqlite` on every run.")

ACCORD_TEXT = (
    "\n\nThis edition is created for use with the **AccordBible** "
    "project: <https://accordbible.org> · "
    "<https://github.com/accordbible>.")


def load_words(source):
    """WordID -> (word text, punctuation, clause id, strong, interlinear)."""
    con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    words = {}
    for wid, fw, word, mark, clause, entry, inter in con.execute(
        "SELECT WordID, FormattedWord, Word, Punctuation, ClauseID, "
        "LexicalEntry, Interlinear FROM morphology WHERE Source=?",
        (source,),
    ):
        entry = entry or ""
        gm = G_RE.search(entry)
        words[wid] = (
            (fw or word or "").strip(),
            mark or "",
            int(clause),
            gm.group(0) if gm else "",
            (inter or "").strip(),
        )
    con.close()
    return words


def par_tag(wid, words, bare=False):
    """A Par `<grk>` element: clause class on both the verse word sequence
    and the `<cit>` repetition; `<pm>` punctuation only on the former."""
    fw, mark, clause, strong, _ = words[wid]
    cls = "cl%d" % clause
    if strong:
        cls += " G" + strong[len("G"):]
    text = fw if bare else (fw + "<pm>" + mark + "</pm>" if mark else fw)
    return '<grk id="wl%d" class="%s">%s</grk>' % (wid, cls, text)


def gntint(wid, words):
    """<gntint> gloss: Interlinear, with the word's mark appended (never
    doubled)."""
    _, mark, _, _, inter = words[wid]
    if mark and inter and inter[-1] not in CLOSERS:
        return inter + mark
    return inter or mark


def build_verse(verse, words):
    """Rewrite one <verse>…</verse> element into AHGB-Par layout."""
    inner = verse[len("<verse>"):-len("</verse>")]

    ids = [int(m.group(1)) for m in GRK_RE.finditer(inner)]
    if not ids:
        return verse

    unknown = [wid for wid in ids if wid not in words]
    if unknown:
        raise SystemExit(
            "unresolved WordIDs %s in verse %r"
            % (unknown[:5], verse[:80]))

    def word_repl(m):
        return par_tag(int(m.group(1)), words)

    inner = GRK_RE.sub(word_repl, inner)

    # clause panels in order of first occurrence; clause word lists in
    # verse order
    panels = []
    order = []
    spans = {}
    for wid in ids:
        clause = words[wid][2]
        if clause not in spans:
            spans[clause] = []
            order.append(clause)
        spans[clause].append(wid)
    for clause in order:
        cit = " ".join(
            '%s<gntint>%s</gntint>' % (par_tag(wid, words, bare=True),
                                       gntint(wid, words))
            for wid in spans[clause])
        panels.append(
            '<div class="cltrans"><cit>%s</cit>'
            "<trans1></trans1><trans2></trans2></div>" % (cit,))
    block = ("<br><br>" + "".join(panels) + "<br>") if panels else ""
    return "<verse>" + inner + block + "</verse>"


def build():
    for source, src_path, tgt_path, title, abbr in TARGETS:
        words = load_words(source)
        if not os.path.exists(src_path):
            raise SystemExit("%s is missing" % src_path)
        shutil.copy2(src_path, tgt_path)
        print("%s: fresh copy from %s" % (os.path.basename(tgt_path),
                                          os.path.basename(src_path)))

        con = sqlite3.connect(tgt_path)
        tables = {name for (name,) in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        for needed in ("Details", "Verses", "VersesPlain", "Bible"):
            if needed not in tables:
                raise SystemExit("%s lacks table %s" % (tgt_path, needed))

        known = set(words)
        seen = set()
        row_counts = {}
        panels_count = 0
        for table in ("Bible", "Verses"):
            rows = con.execute(
                "SELECT rowid, Scripture FROM %s ORDER BY rowid" % table
            ).fetchall()
            row_counts[table] = len(rows)
            n_changes_before = con.total_changes
            cur = con.cursor()
            for rid, scripture in rows:
                ids = {int(m.group(1)) for m in GRK_RE.finditer(scripture or "")}
                seen |= ids
                if ids - known:
                    raise SystemExit(
                        "%s %s word not in %s stream: wl{%s}"
                        % (table, rid, source, sorted(ids - known)[:5]))
                if table == "Bible":
                    def verse_repl(m):
                        nonlocal panels_count
                        out = build_verse(m.group(0), words)
                        panels_count += out.count('<div class="cltrans">')
                        return out
                    new = VERSE_RE.sub(verse_repl, scripture or "")
                else:
                    # Verses: no clause classes, pm punctuation kept
                    def repl(m):
                        wid = int(m.group(1))
                        fw, mark = words[wid][0], words[wid][1]
                        return '<grk id="wl%d">%s</grk>' % (
                            wid, fw + "<pm>" + mark + "</pm>" if mark else fw)

                    new = GRK_RE.sub(repl, scripture or "")
                cur.execute(
                    "UPDATE %s SET Scripture=? WHERE rowid=?" % table,
                    (new, rid))
            if con.total_changes - n_changes_before != len(rows):
                raise SystemExit(
                    "%s: %d of %d %s rows not written"
                    % (os.path.basename(tgt_path),
                       len(rows) - (con.total_changes - n_changes_before),
                       len(rows), table))

        # VersesPlain: bare words, no punctuation
        n_plain = con.execute("SELECT COUNT(*) FROM VersesPlain").fetchone()[0]
        if n_plain != row_counts["Verses"]:
            raise SystemExit("%s: VersesPlain/Verses row mismatch" % tgt_path)
        vp_changes_before = con.total_changes
        cur = con.cursor()
        for rid, scripture in con.execute(
            "SELECT rowid, Scripture FROM Verses ORDER BY rowid"
        ).fetchall():
            text = " ".join(
                words[int(i)][0] for (i, _) in GRK_RE.findall(scripture or ""))
            cur.execute(
                "UPDATE VersesPlain SET Scripture=? WHERE rowid=?",
                (text, rid))
        if con.total_changes - vp_changes_before != n_plain:
            raise SystemExit(
                "%s: VersesPlain rows not written" % os.path.basename(tgt_path))

        # Details: Strong's flag on + updated information
        con.execute(
            "UPDATE Details SET Information=?, Strongs=1, Title=?,"
            " Abbreviation=?", (INFO_TEXT + ACCORD_TEXT + "\n",
                                title, abbr))
        con.commit()

        # post-checks
        n_b = con.execute("SELECT COUNT(*) FROM Bible").fetchone()[0]
        n_v = con.execute("SELECT COUNT(*) FROM Verses").fetchone()[0]
        n_p = con.execute("SELECT COUNT(*) FROM VersesPlain").fetchone()[0]
        if (n_b, n_v, n_p) != (row_counts["Bible"], row_counts["Verses"],
                               n_plain):
            raise SystemExit("row count changed in %s" % tgt_path)
        n_cl = con.execute(
            "SELECT COUNT(*) FROM Bible WHERE Scripture LIKE '%<div class=\"cltrans\">%'"
        ).fetchone()[0]
        print("%s: bible_rows=%d verses=%d versesplain=%d cl_panels=%d"
              % (os.path.basename(tgt_path), n_b, n_v, n_p, panels_count))
        print("  distinct wl ids in file: %d of %d in DB (%s); missing: %d"
              % (len(seen), len(known), source, len(known - seen)))
        con.close()


if __name__ == "__main__":
    sys.exit(build())
