#!/usr/bin/env python3
"""Re-format ARLXX-Int.bible / ARLXX-Int-a.bible in place, in the
AHGB-Int.bible interlinear tag style.

Modeled on the Greek New Testament interlinear edition
`AHGB-Int.bible` (`/home/eliran/biblemate/data/original/AHGB-Int.bible`),
where each word form inside `<wform>` carries
`class="cCLAUSE GSTRONG"`. Here the clause classes use the `cl` prefix
(namespacing the Septuagint's clause numbers — the global ClauseID
column of `morphologyLXX.sqlite`, 0..83,519 — against a possible NT
counterpart), so every Greek word becomes

    <grk id="wlWORDID" class="clCLAUSE GSTRONG">Word</grk>

- This replaces the `L`-lemma class currently stored on the interlinear
  word forms (`class="L704639 G1722"`); the Strong's `G` part is kept,
  re-read from the first `G\\d+` in the DB `LexicalEntry` column, and
  the 16,502 LXX-only words that carry only an `L`-number get the
  clause class with no `G` part.
- English lines are re-read from the DB translation columns: the
  interlinear `wgloss` line shows **LiteralTranslation** (falling
  back to **Interlinear** when the literal line is empty) and the
  `wtrans` line shows **RefinedTranslation** (`-` when empty); the
  `<gloss>` after each `Verses` word — and the gloss inside
  `VersesPlain` — shows **RefinedTranslation** (`-` when empty).
- The `Verses` table word tags get the same class. The `<gloss>` tags
  and the interlinear layout markup (`<div class='int'>`, `<wform>`,
  `<wsbl>`, `<wphono>`, `<ref>`, `<wmorph>`, `<vid>`, headings,
  `<br>` runs) are preserved.
- `VersesPlain` keeps the AHGB-Int interleaved "word gloss" layout and
  is rebuilt from the retagged `Verses` rows.
- Word text is the current DB `FormattedWord`, so the files pick up
  the adopted punctuation, capitalisation fixes and every later
  repair, exactly like the re-formatted `ARLXX.bible`/`ARLXX-a.bible`.
- The edition's adopted punctuation rides the word exactly as in
  `ARLXX.bible`/`ARLXX-a.bible`: inside `<pm>…</pm>` in `Bible` and
  `Verses`, and as plain characters (before the gloss) in
  `VersesPlain`. Set ADD_PUNCTUATION = False to reproduce the
  punctuation-free AHGB-Int display instead.

The edition files are edited in place: interlinear layout markup
(`<div class='int'>`, `<wsbl>`, `<wphono>`, `<ref>`, `<wmorph>`, `<br>`
runs) is preserved, while word forms, clause classes, punctuation,
classes and English lines are re-read from `morphologyLXX.sqlite` on
every run, so the suite always matches `ARLXX.bible`/`ARLXX-a.bible`
(idempotent).

Run:    python3 -I reformat_lxx_int_bibles.py
"""

import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "morphologyLXX.sqlite"
ADD_PUNCTUATION = True  # punctuation parity with ARLXX.bible / ARLXX-a.bible

ACCORD_TEXT = (
    "This edition is created for use with the **AccordBible** project: "
    "<https://accordbible.org> · <https://github.com/accordbible>.")

TARGETS = [
    ("main", HERE / "ARLXX-Int.bible",
     "Accord Rahlfs Septuagint (Interlinear Edition)", "ARLXX-Int"),
    ("alternate", HERE / "ARLXX-Int-a.bible",
     "Accord Rahlfs Septuagint [alternate] (Interlinear Edition)",
     "ARLXX-Int-a"),
]
G_RE = re.compile(r"G\d+")
PM_RE = re.compile(r"<pm>([^<]*)</pm>")
GRK_RE = re.compile(
    r'<grk id="wl(\d+)"(?: class="[^"]*")?>((?:[^<]|<pm>[^<]*</pm>)*)</grk>')
GLOSS_RE = re.compile(
    r'<grk id="wl(\d+)"(?: class="[^"]*")?>'
    r'((?:[^<]|<pm>[^<]*</pm>)*)</grk><gloss>([^<]*)</gloss>')
DIV_RE = re.compile(
    r"<div class='int'><wform><grk id=\"wl(\d+)\"(?: class=\"[^\"]*\")?>"
    r"((?:[^<]|<pm>[^<]*</pm>)*)</grk></wform><br><wsbl>([^<]*)</wsbl><br>"
    r"<wphono>([^<]*)</wphono><br><ref><wlex><grk>([^<]*)</grk></wlex></ref>"
    r"<br><ref><wmorph>([^<]*)</wmorph></ref><br>"
    r"<wgloss>([^<]*)</wgloss><br><wtrans>([^<]*)</wtrans></div>")

OLD_INFO_TEXT = (  # paragraph superseded by INFO_TEXT (dropped on re-run)
    "Every Greek word form carries "
    '`class="clCLAUSE GSTRONG"` — modelled on the AHGB-Int New '
    "Testament classes, with the `cl` prefix namespacing the "
    "Septuagint's clause numbers, which are the global ClauseID column "
    "of `morphologyLXX.sqlite` (0..83,519). The `G` part is the first "
    "Strong's number of the word; words whose lemma has no Strong's "
    "number carry only the clause class. Every Greek word form, clause "
    "number, Strong's number, transliteration, phonetic spelling, "
    "lexeme, morphology code and English line is re-read from "
    "`morphologyLXX.sqlite` on every run of "
    "`reformat_lxx_int_bibles.py`, so this edition always matches the "
    "Greek text of `LXX.bible`/`LXX-a.bible`. The English lines come "
    "from that database's translation columns: `wgloss` shows "
    "**LiteralTranslation** (falling back to **Interlinear** when the "
    "literal line is empty) and `wtrans` shows **RefinedTranslation** "
    "(`-` when empty); in `Verses` and `VersesPlain` the gloss after "
    "each word is **RefinedTranslation** (`-` when empty). The "
    "punctuation is the same adopted set as in `LXX.bible`/"
    "`LXX-a.bible`: the mark rides inside the word tag in "
    "`Bible`/`Verses` as `<pm>…</pm>` and appears in `VersesPlain` as "
    "plain characters right after the word, before the gloss.")
# earlier superseded paragraph (kept until every deployed copy carries
# INFO_TEXT)
PREV_INFO_TEXTS = (OLD_INFO_TEXT,)

INFO_TEXT = (
    "Every Greek word form carries "
    '`class="clCLAUSE GSTRONG"` — modelled on the AHGB-Int New '
    "Testament classes, with the `cl` prefix namespacing the "
    "Septuagint's clause numbers, which are the global ClauseID column "
    "of `morphologyLXX.sqlite` (0..83,519). The `G` part is the first "
    "Strong's number of the word; words whose lemma has no Strong's "
    "number carry only the clause class. Every Greek word form, clause "
    "number, Strong's number, transliteration, phonetic spelling, "
    "lexeme, morphology code and English line is re-read from "
    "`morphologyLXX.sqlite` on every run of "
    "`reformat_lxx_int_bibles.py`, so this edition always matches the "
    "Greek text of `ARLXX.bible`/`ARLXX-a.bible`. The English lines "
    "come from that database's translation columns: `wgloss` shows "
    "**LiteralTranslation** (falling back to **Interlinear** when the "
    "literal line is empty) and `wtrans` shows **RefinedTranslation** "
    "(`-` when empty); in `Verses` and `VersesPlain` the gloss after "
    "each word is **RefinedTranslation** (`-` when empty). The "
    "punctuation is the same adopted set as in `ARLXX.bible`/"
    "`ARLXX-a.bible`: the mark rides inside the word tag in "
    "`Bible`/`Verses` as `<pm>…</pm>` and appears in `VersesPlain` as "
    "plain characters right after the word, before the gloss.")


def load_words(source):
    """WordID -> (word text, mark, clause id, strong, literal, refined,
    interlinear) for one stream."""
    con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    words = {}
    for wid, fw, word, mark, clause, entry, inter, lit, ref in con.execute(
        "SELECT WordID, FormattedWord, Word, Punctuation, ClauseID, "
        "LexicalEntry, Interlinear, LiteralTranslation, RefinedTranslation"
        " FROM morphology WHERE Source=?",
        (source,),
    ):
        entry = entry or ""
        gm = G_RE.search(entry)
        words[wid] = dict(
            word=(fw or word or "").strip(),
            mark=mark or "",
            clause=int(clause),
            strong=gm.group(0) if gm else "",
            inter=(inter or "").strip(),
            lit=(lit or "").strip(),
            refined=(ref or "").strip())
    con.close()
    return words


def display_gloss(wid, words):
    """English line for `wglass`: LiteralTranslation, else Interlinear."""
    return words[wid]["lit"] or words[wid]["inter"]


def verse_gloss(wid, words):
    """English gloss for `Verses`/`VersesPlain`: RefinedTranslation, '-'
    when empty."""
    return words[wid]["refined"] or "-"


def word_html(wid, words):
    """One retagged `<grk>` element for WordID *wid*."""
    w = words[wid]
    cls = "cl%d" % w["clause"]
    if w["strong"]:
        cls += " G" + w["strong"][len("G"):]
    pm = ("<pm>%s</pm>" % w["mark"]) if ADD_PUNCTUATION and w["mark"] else ""
    return '<grk id="wl%d" class="%s">%s%s</grk>' % (wid, cls, w["word"], pm)


def retag_bible(text, words):
    """Rewrite every interlinear div in one Bible Scripture string:
    retagged word form + LiteralTranslation/RefinedTranslation English."""
    def repl(m):
        wid = int(m.group(1))
        if wid not in words:
            raise SystemExit("unresolved WordID %d" % wid)
        return ("<div class='int'><wform>%s</wform><br><wsbl>%s</wsbl><br>"
                "<wphono>%s</wphono><br><ref><wlex><grk>%s</grk></wlex></ref>"
                "<br><ref><wmorph>%s</wmorph></ref><br><wgloss>%s</wgloss><br>"
                "<wtrans>%s</wtrans></div>") % (
            word_html(wid, words),
            m.group(3), m.group(4), m.group(5), m.group(6),
            display_gloss(wid, words), words[wid]["refined"] or "-")

    return DIV_RE.sub(repl, text)


def retag_verses(text, words):
    """Rewrite word tags and RefinedTranslation glosses in a Verses row."""

    VER_RE = re.compile(
        r'<grk id="wl(\d+)"(?: class="[^"]*")?>'
        r'((?:[^<]|<pm>[^<]*</pm>)*)</grk><gloss>([^<]*)</gloss>')

    def repl(m):
        wid = int(m.group(1))
        if wid not in words:
            raise SystemExit("unresolved WordID %d" % wid)
        return '%s<gloss>%s</gloss>' % (word_html(wid, words),
                                        verse_gloss(wid, words))

    return VER_RE.sub(repl, text)


def build():
    for source, tgt_path, title, abbr in TARGETS:
        words = load_words(source)
        if not tgt_path.exists():
            raise SystemExit("%s is missing" % tgt_path)
        print("%s: retagging in place" % tgt_path.name)

        con = sqlite3.connect(tgt_path)
        tables = {name for (name,) in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        for needed in ("Details", "Verses", "VersesPlain", "Bible"):
            if needed not in tables:
                raise SystemExit("%s lacks table %s" % (tgt_path, needed))

        known = set(words)
        seen = set()
        row_counts = {}
        for table in ("Bible", "Verses"):
            rows = con.execute(
                "SELECT rowid, Scripture FROM %s ORDER BY rowid" % table
            ).fetchall()
            row_counts[table] = len(rows)
            n_changes_before = con.total_changes
            cur = con.cursor()
            rewrite = retag_bible if table == "Bible" else retag_verses
            for rid, scripture in rows:
                ids = {int(m.group(1)) for m in GRK_RE.finditer(scripture or "")}
                seen |= ids
                if ids - known:
                    raise SystemExit(
                        "%s %s word not in %s stream: wl{%s}"
                        % (table, rid, source, sorted(ids - known)[:5]))
                cur.execute(
                    "UPDATE %s SET Scripture=? WHERE rowid=?" % table,
                    (rewrite(scripture or "", words), rid))
            # guard: every row must have matched by rowid
            if con.total_changes - n_changes_before != len(rows):
                raise SystemExit(
                    "%s: %d of %d %s rows not written"
                    % (tgt_path.name,
                       len(rows) - (con.total_changes - n_changes_before),
                       len(rows), table))

        # VersesPlain: interleaved "word gloss", built from retagged Verses
        # (the gloss is RefinedTranslation; the mark rides inline as plain
        # characters right after the word)
        n_plain = con.execute("SELECT COUNT(*) FROM VersesPlain").fetchone()[0]
        if n_plain != row_counts["Verses"]:
            raise SystemExit("%s: VersesPlain/Verses row mismatch" % tgt_path)
        vp_changes_before = con.total_changes
        cur = con.cursor()
        for rid, scripture in con.execute(
            "SELECT rowid, Scripture FROM Verses ORDER BY rowid"
        ).fetchall():
            ids = GRK_RE.findall(scripture or "")
            text = " ".join(
                "%s%s %s" % (words[int(i)]["word"], words[int(i)]["mark"],
                             verse_gloss(int(i), words))
                for (i, _) in ids)
            cur.execute(
                "UPDATE VersesPlain SET Scripture=? WHERE rowid=?",
                (" " + text if text else text, rid))
        if con.total_changes - vp_changes_before != n_plain:
            raise SystemExit(
                "%s: VersesPlain rows not written" % tgt_path.name)

        # Details: Strong's flag on + tag-scheme information
        info = con.execute("SELECT Information FROM Details").fetchone()[0]
        if INFO_TEXT not in info:
            # drop any superseded version of this paragraph, then append
            for prev in PREV_INFO_TEXTS:
                info = info.replace(prev, "")
            info = info.rstrip("\n") + "\n\n" + INFO_TEXT + "\n"
        if ACCORD_TEXT not in info:
            info = info.rstrip("\n") + "\n\n" + ACCORD_TEXT + "\n"
        con.execute(
            "UPDATE Details SET Information=?, Strongs=1, Title=?,"
            " Abbreviation=?", (info, title, abbr))
        con.commit()

        # post-checks
        n_b = con.execute("SELECT COUNT(*) FROM Bible").fetchone()[0]
        n_v = con.execute("SELECT COUNT(*) FROM Verses").fetchone()[0]
        n_p = con.execute("SELECT COUNT(*) FROM VersesPlain").fetchone()[0]
        if (n_b, n_v, n_p) != (row_counts["Bible"], row_counts["Verses"], n_plain):
            raise SystemExit("row count changed in %s" % tgt_path)
        print("%s: bible_rows=%d verses=%d versesplain=%d"
              % (tgt_path.name, n_b, n_v, n_p))
        print("  distinct wl ids in file: %d of %d in DB (%s); missing: %d"
              % (len(seen), len(known), source, len(known - seen)))
        con.close()


if __name__ == "__main__":
    sys.exit(build())
