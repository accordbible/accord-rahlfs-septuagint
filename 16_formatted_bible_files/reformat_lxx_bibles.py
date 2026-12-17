#!/usr/bin/env python3
"""Re-format ARLXX.bible and ARLXX-a.bible in the AHGB.bible word-tag style.

Each Greek word becomes

    <grk id="wlWORDID" class="clCLAUSE GSTRONG">Word<pm>mark</pm></grk>

mirroring the Greek New Testament edition `AHGB.bible`
(`/home/eliran/biblemate/data/original/AHGB.bible`):

- `class="cN G…"` in AHGB becomes `class="clN G…"` here — the `cl` prefix
  namespaces the Septuagint's clause numbers (the global ClauseID column of
  `morphologyLXX.sqlite`, 0..83,519, same continuous-counter style as the
  AHGB NT classes) against a possible NT counterpart.
- The Strong's number is the first `G\\d+` inside the DB `LexicalEntry`
  column; the 16,502 LXX-only words that carry only an L-number get a
  clause class with no `G` part.
- The mark held in the DB `Punctuation` column rides the word inside
  `<pm>…</pm>` in **both** the `Bible` and `Verses` tables; `VersesPlain`
  carries the same punctuation inline as plain characters right after
  each word, without the `<pm>` wrapper.
- Word text is the current DB `FormattedWord`, so the files also pick up
  the adopted punctuation, capitalisation fixes and every later repair.

The word ids (`wl…`) and all layout markup (`<verse>`, `<vid>`, headings,
`<br>` runs) are taken from the existing files untouched, so verse keys,
clause placement and English-lane alignment survive untouched.

Run:    python3 -I reformat_lxx_bibles.py
Idempotent: safe to re-run; each target is backed up to *.pre-reformat*
(first run only).
"""

import re
import shutil
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "morphologyLXX.sqlite"
TARGETS = [
    ("main", HERE / "ARLXX.bible",
     "Accord Rahlfs Septuagint", "ARLXX"),
    ("alternate", HERE / "ARLXX-a.bible",
     "Accord Rahlfs Septuagint [alternate]", "ARLXX-a"),
]
G_RE = re.compile(r"G\d+")
GRK_RE = re.compile(
    r'<grk id="wl(\d+)"(?: class="[^"]*")?>((?:[^<]|<pm>[^<]*</pm>)*)</grk>')
PM_RE = re.compile(r'<pm>([^<]*)</pm>')
PLAIN_RE = re.compile(r"<grk[^>]*>|<[^>]+>")

ACCORD_TEXT = (
    "This edition is created for use with the **AccordBible** project: "
    "<https://accordbible.org> · <https://github.com/accordbible>.")


def load_words(source):
    """WordID -> (word text, punctuation, clause id, strong) for one stream."""
    con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    words = {}
    for wid, fw, word, mark, clause, entry in con.execute(
        "SELECT WordID, FormattedWord, Word, Punctuation, ClauseID, LexicalEntry"
        " FROM morphology WHERE Source=?",
        (source,),
    ):
        text = (fw or word or "").strip()
        entry = entry or ""
        gm = G_RE.search(entry)
        words[wid] = (text, mark or "", int(clause), gm.group(0) if gm else "")
    con.close()
    return words


def retag(text, words, with_pm):
    """Rewrite every <grk id="wlN">…</grk> in one Scripture string."""

    def repl(match):
        wid = int(match.group(1))
        if wid not in words:
            raise SystemExit("unresolved WordID %d:\n%s" % (wid, match.group(0)))
        fw, mark, clause, strong = words[wid]
        cls = "cl%d" % clause
        if strong:
            cls += " G" + strong[len("G"):]
        text = fw + ("<pm>%s</pm>" % mark if with_pm and mark else "")
        return '<grk id="wl%d" class="%s">%s</grk>' % (wid, cls, text)

    return GRK_RE.sub(repl, text)


def build():
    for source, path, title, abbr in TARGETS:
        words = load_words(source)
        if not path.exists():
            raise SystemExit("%s is missing" % path)
        backup = HERE / (path.name + ".pre-reformat")
        if not backup.exists():
            shutil.copy2(path, backup)

        con = sqlite3.connect(path)
        tables = {name for (name,) in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        for needed in ("Details", "Verses", "VersesPlain", "Bible"):
            if needed not in tables:
                raise SystemExit("%s lacks table %s" % (path, needed))

        known = {w for w in words}
        seen = set()
        row_counts = {}
        tag_counts = {}
        for table in ("Bible", "Verses"):
            col = "Scripture"
            rows = con.execute(
                "SELECT rowid, %s FROM %s ORDER BY rowid" % (col, table)
            ).fetchall()
            row_counts[table] = len(rows)
            n_tags = 0
            n_changes_before = con.total_changes
            cur = con.cursor()
            for rid, scripture in rows:
                ids = {int(m.group(1)) for m in GRK_RE.finditer(scripture or "")}
                seen |= ids
                if ids - known:
                    raise SystemExit(
                        "%s %s word not in %s stream: wl{%s}"
                        % (table, rid, source, sorted(ids - known)[:5])
                    )
                new = retag(scripture or "", words, True)
                n_tags += len(GRK_RE.findall(new))
                # first ? = SET Scripture, second ? = WHERE rowid
                cur.execute(
                    "UPDATE %s SET Scripture=? WHERE rowid=?" % table,
                    (new, rid))
            # guard: every row must have matched by rowid
            if con.total_changes - n_changes_before != len(rows):
                raise SystemExit(
                    "%s: %d of %d %s rows silently not written"
                    % (path.name, len(rows) - (con.total_changes - n_changes_before),
                       len(rows), table))
            tag_counts[table] = n_tags
        n_plain = con.execute("SELECT COUNT(*) FROM VersesPlain").fetchone()[0]
        plain_rows = []
        vp_changes_before = con.total_changes
        for rid, scripture in con.execute(
            "SELECT rowid, Scripture FROM Verses ORDER BY rowid"
        ).fetchall():
            words_ = re.findall(GRK_RE, scripture or "")
            text = " ".join(PM_RE.sub(r"\1", w or "") for (_, w) in words_)
            plain_rows.append((rid, " " + text if text else text))
            cur.execute("UPDATE VersesPlain SET Scripture=? WHERE rowid=?",
                        (" " + text if text else text, rid))
        if con.total_changes - vp_changes_before != n_plain:
            raise SystemExit(
                "%s: VersesPlain rows silently not written" % path.name)
        del plain_rows

        # Details: Strong's flag on + updated information text
        old = con.execute(
            "SELECT Title, Abbreviation, Information, Version, OldTestament,"
            " NewTestament, Apocrypha, Strongs FROM Details").fetchone()
        info = (old[2] or "")
        info = re.sub(
            r"Each word is tagged.*?"
            r"(AHGB New Testament\.|morphology_LXX_revised\.sqlite`\.)",
            'Each word is tagged `<grk id="wlWORDID" '
            'class="clCLAUSE GSTRONG">Word&lt;pm&gt;punctuation&lt;/pm&gt;</grk>`. '
            "The numbers are the WordID, ClauseID and the first Strong's "
            "number of the word in `morphologyLXX.sqlite`; words whose "
            "lemma has no Strong's number carry only the clause class. "
            "Punctuation is the edition's adopted set; `Bible` and "
            "`Verses` carry it inside the word tags and `VersesPlain` as "
            "plain characters right after each word. The clause numbers "
            "run continuously through the whole edition (0..83,519), as in "
            "the AHGB New Testament.",
            info,
            flags=re.S,
        )
        if ACCORD_TEXT not in info:
            info = info.rstrip("\n") + "\n\n" + ACCORD_TEXT + "\n"
        con.execute(
            "UPDATE Details SET Information=?, Strongs=1, Title=?,"
            " Abbreviation=?", (info, title, abbr))
        con.commit()

        # post-checks
        n_v = con.execute("SELECT COUNT(*) FROM Verses").fetchone()[0]
        n_p = con.execute("SELECT COUNT(*) FROM VersesPlain").fetchone()[0]
        if (n_v, n_p) != (row_counts["Verses"], n_plain):
            raise SystemExit("row count changed in %s" % path)
        print("%s: bible_rows=%d verses=%d bible_tags=%d verses_tags=%d"
              % (path.name, row_counts["Bible"], n_v,
                 tag_counts["Bible"], tag_counts["Verses"]))
        print("  distinct wl ids in file: %d of %d in DB (%s); missing: %d"
              % (len(seen), len(known), source,
                 len(known - seen)))
        con.close()


if __name__ == "__main__":
    sys.exit(build())
