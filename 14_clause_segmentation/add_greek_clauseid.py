#!/usr/bin/env python3
"""Add a `ClauseID` column to morphologyLXX.sqlite, mirroring the semantics of
the `ClauseID` column in morphology.sqlite (Hebrew).

Semantics (identical to the Hebrew column):
  - global sequential integers assigned in WordID order
  - a clause unit begins at a clause-initial connective (C/X lexeme), a
    relative pronoun (RR/RX), an interrogative (RI), or an asyndetic second
    finite verb (the Greek counterpart of Hebrew quote-clauses)
  - clauses never span verse boundaries, nor the main<->alternate stream
    boundaries of the LXX database
  - C/X starters require a finite verb within the next 5 words; prepositions
    and fused connective pairs (καὶ γάρ, ὡς οὖν) never start a clause

SQLite cannot ALTER-insert a column mid-table, so the `morphology` table is
rebuilt with the column order  WordID, ClauseID, Book, ...  (the Hebrew table
layout). A backup copy of the database is made first.
"""
import sqlite3, os, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
G_DB = os.path.join(BASE, "morphologyLXX.sqlite")
sys.path.insert(0, HERE)
from analyze_clauses import segment  # shared rule set (single source of truth)

def main():
    t0 = time.time()
    bak = G_DB + ".bak-clauseids"          # original (pre-v1) state, kept forever
    refresh_bak = G_DB + ".bak-clauseids-prev"  # pre-refresh state, refreshed each run
    if not os.path.exists(bak):
        shutil.copy2(G_DB, bak)
        print("backup written:", bak)

    g = sqlite3.connect(G_DB)
    rows = g.execute("""SELECT WordID, Book, Chapter, Verse, Word, Lexeme,
                        MorphologyCode, Source, Punctuation FROM morphology ORDER BY WordID""").fetchall()
    clause_of, _, _ = segment(rows)
    print(f"segmented {len(rows)} rows -> {clause_of[-1] + 1} clauses ({time.time()-t0:.0f}s)")

    col_names = [r[1] for r in g.execute("PRAGMA table_info(morphology)")]
    if "ClauseID" in col_names:
        # v2+ update: refresh the existing column in place (values only)
        shutil.copy2(G_DB, refresh_bak)       # always snapshot the pre-refresh state
        print("pre-refresh snapshot:", refresh_bak)
        g.execute("PRAGMA journal_mode=OFF")
        g.execute("PRAGMA synchronous=OFF")
        g.execute("BEGIN")
        g.execute("CREATE TABLE tmp_clause (WordID INTEGER PRIMARY KEY, ClauseID INTEGER)")
        g.executemany("INSERT INTO tmp_clause VALUES (?, ?)",
                      [(r[0], cl) for r, cl in zip(rows, clause_of)])
        old = g.execute(
            "SELECT COUNT(*) FROM morphology m JOIN tmp_clause t ON t.WordID=m.WordID "
            "WHERE m.ClauseID<>t.ClauseID").fetchone()[0]
        g.execute("""UPDATE morphology SET ClauseID =
                     (SELECT ClauseID FROM tmp_clause WHERE tmp_clause.WordID = morphology.WordID)""")
        g.execute("DROP TABLE tmp_clause")
        g.execute("COMMIT")
        print(f"updated in place; {old} rows changed")
        print("words:", g.execute("select count(*) from morphology").fetchone()[0])
        print("clauses:", g.execute("select count(distinct ClauseID) from morphology").fetchone()[0])
        g.close()
        print(f"done ({time.time()-t0:.0f}s)")
        return

    create_sql = g.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='morphology'").fetchone()[0]
    assert col_names[0] == "WordID" and "ClauseID" not in col_names
    new_cols = ["WordID", "ClauseID"] + col_names[1:]
    new_ddl = create_sql.replace('"morphology"', '"morphology_new"', 1)
    new_ddl = new_ddl.replace("WordID INTEGER PRIMARY KEY,", "WordID INTEGER PRIMARY KEY,\n            ClauseID INTEGER,", 1)

    g.execute("PRAGMA journal_mode=OFF")
    g.execute("PRAGMA synchronous=OFF")
    g.execute("BEGIN")
    g.execute(new_ddl)
    # copy all columns, ClauseID placeholder 0 first, then set real values
    first5 = ["WordID", "Book", "Chapter", "Verse"]
    cur = g.cursor()
    cur.execute(f"""INSERT INTO morphology_new ({', '.join(new_cols)})
                    SELECT WordID, 0, {', '.join(col_names[1:])}
                    FROM morphology ORDER BY WordID""")
    # pair up (WordID, ClauseID) in a temp table, then update from it
    g.execute("CREATE TABLE tmp_clause (WordID INTEGER PRIMARY KEY, ClauseID INTEGER)")
    cur.executemany("INSERT INTO tmp_clause VALUES (?, ?)",
                    [(r[0], cl) for r, cl in zip(rows, clause_of)])
    g.execute("""UPDATE morphology_new SET ClauseID =
                 (SELECT ClauseID FROM tmp_clause WHERE tmp_clause.WordID = morphology_new.WordID)""")
    g.execute("DROP TABLE morphology")
    g.execute("ALTER TABLE morphology_new RENAME TO morphology")
    g.execute("CREATE INDEX idx_bcv ON morphology (Book, Chapter, Verse)")
    g.execute("CREATE INDEX idx_lexical ON morphology (LexicalEntry)")
    g.execute("DROP TABLE tmp_clause")
    g.execute("COMMIT")
    # sanity
    print("words:", g.execute("select count(*) from morphology").fetchone()[0])
    print("clauses:", g.execute("select count(distinct ClauseID) from morphology").fetchone()[0])
    print("table_info:", [r[1] for r in g.execute("PRAGMA table_info(morphology)")][:5])
    g.close()
    print(f"done ({time.time()-t0:.0f}s)")

if __name__ == "__main__":
    main()
