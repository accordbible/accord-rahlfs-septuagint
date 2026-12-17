# LXX Greek clause segmentation — full analysis & applied result

## What was done

A `ClauseID` column (same column position 2, same semantics as the Hebrew
`morphology.sqlite` one) was added to [`morphologyLXX.sqlite`](../morphologyLXX.sqlite):

- **83,520 clause units over 623,693 words** (ids exactly 0..83,519; avg
  7.35 words/clause)
- global sequential integers in WordID order, exactly like the Hebrew column
- verification (after the v3 refresh): `PRAGMA integrity_check` ok; 623,693
  rows; 0 NULL ClauseID; no clause crosses a verse boundary or a
  main↔alternate stream boundary (0 violations)

Values were last rewritten **in place** by the v2 pass, then refreshed again
by the v3 pass (below). Word, FormattedWord and Punctuation columns are
untouched by the clustering.

## Why heuristics, and what they are

The Greek database carries no punctuation in the `Word` column and no clause
annotation, so segmentation is deterministic morphological/connective rules.
The Hebrew column was used as the calibration target: Hebrew books 1–39 have
90,562 clauses over 426,581 words (4.71 words/clause), clauses begin at
waw-class connectives, and within books 1–39 no clause spans a verse (verified).
Greek LXX syntax genuinely runs longer units (relative chains, genitive
absolutes, single-verb quote framing), hence 6.31 words/clause — the rules were
tuned until sample verses matched the Hebrew structure where the syntax allows.

Final rule set (`analyze_clauses.py:segment`, shared by all tooling):

1. **C-connective starters** (normalized lexeme): και, οτι, ωσ, εαν, ει, ινα,
   ουδε, αλλα, διοτι, εωσ, οπωσ, ωστε, επει, διο, καθωσ, επειδη, καθοτι,
   ειτε, μηδε, ουτε, καν, καιπερ — fire only if a **finite verb appears within
   the next 5 words** (same verse & stream); otherwise the connective
   coordinates inside the current clause (e.g. `καὶ τὴν γῆν` stays in
   "ἐν ἀρχῇ ἐποίησεν …", mirroring Hebrew clause 1 of Gen 1:1).
2. **X-particle starters**: δε, γαρ, ουν, μεν, δη, αρα, τοινυν, οπου — same
   verb-lookahead rule, plus never after another C/X word (**fused
   connectives** καὶ γάρ, ὡς οὖν, καὶ δέ stay together).
3. **RR/RX relative** (ὅς, οὗ, ὅστις class) and **RI interrogative** (τίς, τί)
   always start a clause (guarded by the completeness requirements below).
4. **Asyndetic second finite verb** — a finite verb in a clause that already
   contains one (mirrors Hebrew's quote-attribution clause split: `καὶ εἶπεν
   ὁ θεός | Γενηθήτω φῶς`).
5. Guard rails: never split directly after a preposition (P attaches
   forward); never split inside a clause that still contains an unresolved
   relative (οἷος class included); a starter is held if its clause is too
   short to be complete (verb present: ≥2 words; verb absent: ≥3).
6. Hard boundaries: verse end and main↔alternate `Source` switch always end
   a clause.

## v2: Swete punctuation as an anchor layer

[`12_punctuation_capitalization`](../12_punctuation_capitalization) added a
`Punctuation` column (Swete 1930 sentence marks aligned per word, plus
verse-end fallbacks).
v2 exploits it: when the **previous** word in the same verse and stream ends a
clause with a sentence-final mark (`.`, `;`, `!`, Greek `;` U+037E, `…`), a
new clause starts at the current word — a hard, evidence-based boundary that
the purely morphological rules had no access to. Weak separators (`·` ano
teleia = clause-internal in Swete only 61% of the time; `,` 41%) are
deliberately **not** used as anchors — measured on the corpus itself.

Guards (a punctuation anchor is skipped when it would mis-split):

- `διάψαλμα` (Psalms interjection; its own clause steering exists)
- the current word is a preposition (P family — attaches forward, e.g.
  `…; ἐν τῷ…`)
- the current word is an article (RA family) **unless** the next word is a
  C/X starter or a finite verb (recovers `…; ὁ δὲ εἶπεν` sentence starts)
- the current word is an RR/RX relative

Results (v1 → v2):

| metric | v1 | v2 |
|---|---|---|
| clauses | 81,241 | **82,325** |
| avg words/clause | 7.68 | **7.58** |
| PUNCT:sentence anchors fired | — | 2,957 |
| Swete sentence-final marks not at a clause end | 2,085 / 27,633 (7.5%) | **449 / 27,633 (1.6%)** |

The 449 residuals are exactly the guarded cases: prepositions/articles after
Swete stops (transcription quirks like `ἐν;` and `σου; ὁ —`) plus `διάψαλμα`.



## Method notes from the analysis (traps found)

- Greek words contain **no punctuation** (0 `, . : ; ·` across the 623,693
  words) — segmentation had to be purely lexical/morphological.
- `δέ/γάρ/οὖν` are **X-category**, not C — a C-only starter list misses them.
- Normalization traps: σ/ς (final sigma) and omicron/omega — the segmenter
  normalizes NFD-strip → lowercase → `ς→σ`, and starter strings are the exact
  normalized forms verified against the database's own lexeme inventory.
- `Source='alternate'` rows interleave throughout WordID order (first at
  WordID 139,410, Joshua 6:15 A-text) — without the stream boundary rule,
  alternate text would glue onto the preceding main clause.
- Hebrew clauses **do** span verses across the whole morphology.sqlite
  (26,612 cases globally, incl. book boundaries), but **not within books
  1–39** (0 cases) — the Greek rule therefore clips at verses only.

## Sample results

- Gen 1:1 → 1 clause (`ἐν ἀρχῇ ἐποίησεν ὁ θεὸς τὸν οὐρανὸν καὶ τὴν γῆν`)
  = Hebrew clause 1 (11 words) ✓
- Gen 1:2 → `ἡ δὲ γῆ ἦν ἀόρατος …` / `καὶ πνεῦμα θεοῦ ἐπεφέρετο …` ✓
- Job 1:1 → `ἄνθρωπός τις ἦν … Αυσίτιδι` / `ᾧ ὄνομα Ιωβ` / `καὶ ἦν ὁ ἄνθρωπος …`
- Daniel 12:1 → clause boundaries isolate `κατὰ τὴν ὥραν ἐκείνην
  παρελεύσεται Μιχαηλ …`, `ὃς ἂν εὑρεθῇ ἐγγεγραμμένος …` — the exact relative
  clause that the v1 word-mapper chain-shifted; the clause-level column now
  gives the aligner a clause anchor for it.
- Esther 1:17 → `καὶ γὰρ διηγήσατο …` / `καὶ ὡς ἀντεῖπεν τῷ βασιλεῖ` /
  `ὡς οὖν ἀντεῖπεν τῷ βασιλεῖ Ἀρταξέρξῃ` ✓

## Long-term research uses

- clause-level MT↔LXX comparison (the column is parallel in semantics and
  position to the Hebrew one, so joins like `Greek.ClauseID` ↔ `Hebrew.ClauseID`
  counts per verse work immediately)
- clause-length / clause-density statistics per book and per translator
- input for clause-anchored word alignment
- corpus query layer: "clauses beginning with καί after a finite verb",
  subordinate-clause density, and similar studies — all deterministic now

## Reproduction

```bash
cd 14_clause_segmentation
python3 -I analyze_clauses.py        # report only (no writes)
python3 -I add_greek_clauseid.py     # applies the column (backs up first; in-place UPDATE if ClauseID already exists)
```

Run order matters: the v2 anchors read the `Punctuation` column, so
[`12_punctuation_capitalization`](../12_punctuation_capitalization) (which
fills Punctuation) must be run **before** `add_greek_clauseid.py` on a fresh
database.

Files: `analyze_clauses.py` (rules + report, single source of truth) and
`add_greek_clauseid.py` (DB write using those rules; it keeps an automatic
snapshot of the pre-refresh state).

## v3: final refresh under the adopted punctuation + mark-overshoot repairs (2026-12-16)

After the punctuation adoption (v2 layer source), the capitalisation pass,
and the mark-overshoot repair program (tail-1 mechanical repairs, 188
individually reviewed tail-2/3 cases, the chain/bespoke/spurious-tail
repairs below), ClauseID was refreshed once more in place by
`add_greek_clauseid.py`.

Result: **83,520 clauses** (v2 stored 82,325; the first fresh estimate
under adopted raw punctuation was 83,744 — the repairs removed 225
anchors by clearing misplaced sentence-final marks and relocating
corroborated dots to their true phrase-final words). The pre-refresh
snapshot is kept by `add_greek_clauseid.py` itself and refreshed
automatically on every in-place refresh.

Verification after the v3 refresh:
- `PRAGMA integrity_check` ok; 623,693 rows; 0 NULL ClauseID; ids exactly 0..83,519;
  0 clauses spanning a verse or stream boundary.
- Diff vs the pre-refresh snapshot: Word/FormattedWord/Punctuation identical in all
  rows; only ClauseID changed (621,776 rows).
- Adjacency audit against the post-adoption, pre-repair baseline:
  final+final adjacent mark pairs 470 → 292. The remainder are the
  documented legitimate family (διάψαλμα labels, verse-opening vocatives,
  one-word apposition sentences such as "Χρυσᾶ." and "Τέμνε.").

Repairs that changed sentence-final marks after the v2 refresh (all recorded
in [`12_punctuation_capitalization/punct_review/`](../12_punctuation_capitalization/punct_review/)):
- `mark_move_repairs_tail1.tsv` — 678 strict contradictions (mark moved onto
  the phrase-final word, or cleared when the existing final mark was kept).
- `mark_move_repairs_reviewed.tsv` — 188 tail-2/3 cases reviewed individually
  against EN word-id evidence (106 KEEP / 76 MOVE / 6 UNCERTAIN).
- `mark_move_repairs_bespoke.tsv` — 49 further word-level fixes: the 2:38:12
  chain repair, 5 reviewer-flagged verse repairs (Gen 32:30, Exo 25:9,
  Hab 2:19, 4Mac 10:19, Tob 10:7 main+alt), and 30 spurious pre-existing
  marks (article/preposition/possessive splits, a `καὶ.` in Tob 10:6 and
  12:17, the numeral 6,720 split in Neh 7:69, the τὸν/θεόν split in Tob
  12:17, the τὴν/ὅρασιν comma in Dan 4:9 alt, 'Πῶς…πόλιν ἐμήν; Κώμην
  ἠγάπησαν.' in Jer 30:31).

Known residuals (documented, not repaired): 10:6:2 (translator re-split),
the "Sober up! / Rise up!" interior split in Hab 2:19 (Greek keeps one
clause; EN splits), and the pre-existing lowercase/capital quirks listed
in the capitalisation section of [`12_punctuation_capitalization/README.md`](../12_punctuation_capitalization/README.md).
