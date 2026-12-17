# Formatted Greek: `FormattedWord` + `Punctuation` columns

`build_formatted_columns.py` adds two columns **directly after `Word`** to the
Greek morphology tables. The `Word` column is never modified (md5 checksums
verified before/after; backups at `../morphologyLXX.sqlite.bak-formatted` and
`../morphology.sqlite.bak-formatted`).

## Background

The project's LXX Greek (Rahlfs/CATSS lineage) and the GNT `Word` column carry
**no punctuation and no sentence capitals** — punctuation existed only in the
GNT `original` verse text, and nowhere at all for the LXX. These columns make
the Greek text readable the way the GNT data is (see the punctuation audit in
[accordbible/greek-new-testament](https://github.com/accordbible/greek-new-testament),
`GNT_punctuation_and_critical_signs.md`).

## The two columns

| Column | Content |
|---|---|
| `FormattedWord` | capitalised word text (spelling and accents unchanged); proper-noun capitals already present in `Word` are kept byte-for-byte |
| `Punctuation` | editorial punctuation that **follows** the word (`,` `.` `·` `;` `—` …); empty when none. Elision apostrophes (`᾽`) count as word spelling, not punctuation |

Scope:

| Table | Rows | Punctuation coverage | Newly capitalised |
|---|---|---|---|
| `morphologyLXX.sqlite` main (LXX, books 1–91) | 586,991 | 78,858 (13.4%) | 35,332 (6.0%) |
| `morphologyLXX.sqlite` alternate (Joshua A / Judges A / Daniel Th / Bel / Susanna / Tobit S) | 36,702 | 4,119 (11.2%) | — |
| `morphology.sqlite` Greek NT (books 40–66) | 138,013 | 18,695 (13.5%) | all copied from `original` |
| `morphology.sqlite` Hebrew (books 1–39) | 426,581 | `NULL` (not applicable) | `NULL` |

## Sources and method

### 1. Swete alignment (the primary punctuation source)

The public-domain **Swete Septuagint (1930 printing)** provides real editorial
punctuation. The word/verse file `swete_verses.tsv` here derives from
[chadmonahan/septuagint-swete](https://github.com/chadmonahan/septuagint-swete)
(`swete-greek.tsv`), an edition cross-checked from:

- Amicarelli's transcription of the 1930 Swete printing,
  [eliranwong/LXX-Swete-1930](https://github.com/eliranwong/LXX-Swete-1930)
  (word-level, punctuation included), GPL-3.0;
- the Open Greek and Latin / First1KGreek TEI transcription of Swete,
  [OpenGreekAndLatin/septuagint-dev](https://github.com/OpenGreekAndLatin/septuagint-dev),
  CC BY-SA 4.0.

Swete 1930 prints the **Protestant canon in Swete's own edition** (Genesis–
Malachi = Marvel books 1–39). Per verse, its tokens are aligned to our
`WordID` order with a two-pointer `SequenceMatcher` after case-folding and
accent-stripping (punctuation ignored in comparison); every matched word
inherits the trailing punctuation of its Swete token. Note that the
transcription itself occasionally drops a mark (e.g. the ano teleia after
ὁ θεός in Gen 1:3 is missing in the source file) — such gaps are gaps in the
source, not in this pipeline.

### 2. Fallbacks (when Swete does not cover the verse)

Recorded per row in `punct_fallback_log.tsv`:

| Rows | Rule |
|---|---|
| 10,650 | **etnachta**: a Greek word linked (via word_mapping) to a Hebrew word carrying the etnachta accent gets `,` if it has no punctuation yet |
| 6,701 | **verse-end**: a verse with no Swete coverage at all (apocrypha, alternates) ends with `.` |
| 1,673 | **swete-tail**: our verse has extra trailing words; the last one takes the Swete verse-final mark when present |

### 3. Capitalisation rules (`FormattedWord`, GNT-aligned)

1. Words already capitalised in `Word` (31,672 proper-noun tokens) are kept
   unchanged.
2. **Capitals mark sentences, not verses** (GNT convention): a word is
   capitalised when the preceding word — or the last word of the previous
   verse — carries sentence-final punctuation (`. ; ! ?`). 22,842 of 28,861
   main-stream verses start capitalised; the rest continue the previous
   verse's sentence.
3. **Referent-driven divine capitals**:
   - singular `θεός` (all inflections; plural `θεοί` 'false gods' stays
     lowercase) — via Strong G2316,
   - `κύριος` **only where its Hebrew counterpart is the Tetragrammaton**
     (via word_mapping HeWordID ⇄ GrWordID pairs, 6,428 Greek tokens; human
     lords like τοῦ κυρίου αὐτοῦ, Gen 39:4, stay lowercase),
   - `πνεῦμα` only in `Πνεῦμα Κυρίου / θεοῦ / ἁγίου` phrases.
   - `υἱός` is deliberately left lowercase (too ambiguous).
4. Accents/breathings survive uppercasing (`ἐν` → `Ἐν`, `θεὸς` → `Θεός`).

### 4. GNT part (books 40–66 of `morphology.sqlite`)

Copied from the `original` table, which already carries OGNT punctuation and
capitals: word tokens matched in verse order (0 mismatches), trailing
punctuation into `Punctuation`, capitalisation into `FormattedWord`. The
stray footnote digits of Mk 3:3 / Lk 18:4 / Acts 16:28 are stripped;
the `[[ ]]` editorial brackets are dropped from word text (they remain in
`original`).

## Rerun

```
cd 12_punctuation_capitalization
python3 build_formatted_columns.py
```
(idempotent from the `-bak-formatted` backups; `python3 -I` recommended)

## Revised punctuation dataset: `punctuation_revised.tsv` (2026-12-15)

`punctuation_revised.tsv` rebuilds the punctuation dataset as a standalone file **without
touching the database**. Columns: `Book, Chapter, Verse, WordID, Stream, CurrentPunct,
RevisedPunct, Provenance, Change` — 82,977 rows (the exact set of words carrying punctuation in
`morphologyLXX.sqlite`, main + alternate).

Difference from the DB: rows carrying the **etnachta fallback commas are marked removed**
(`Change=removed`, `RevisedPunct` empty). Those 10,650 commas were attached by the accent cue
(not by Swete) to Greek words whose `word_mapping` pair landed on a Hebrew word with an athnach —
the MT's major disjunctive accent. They encode MT accentual structure into the Greek text (the
Gen 1:1 case: word 5 `θεὸς` — Swete prints no comma there; nor does Rahlfs), which is out of
register for a scholarly LXX punctuation dataset.

Everything else is kept byte-for-byte and labelled by provenance:

| Provenance | Rows |
|---|---|
| `swete-equal` (Swete-aligned token punctuation) | 63,953 |
| `verse-end` (fallback `.` for verses outside Swete coverage) | 6,701 |
| `swete-tail` (trailing-punctuation fix) | 1,673 |
| `removed` (etnachta commas) | 10,650 |

Notes:
- Capitalisation (`FormattedWord`) is unaffected: `SENTFINAL` excludes `,`, so no capital
  decision ever depended on the removed marks.
- The database remains the authoritative shipped data until the owner adopts the revision; the
  documented apply step would be a `Punctuation=''+` update for the `removed` rows only.

## Sentence-boundary hints from the ABT-LXX English: `punctuation_hints_from_abt.tsv` (2026-12-15)

The 6,701 `verse-end` rows in `punctuation_revised.tsv` carry a known caveat: for every verse
Swete never printed (apocrypha books mostly), the `.` on the last Greek word is an editorial
assumption resting only on the fact the verse ends. A much better cue was already on hand: the
**ABT-LXX English translation, word-mapped to the Greek** (`<en id="wlWID">` anchors in the
shipped editions). Where an English sentence ends, the mapped segment tells us where the Greek
clause boundary belongs — per Greek word, not per verse.

`punctuation_hints_from_abt.tsv` (9,160 rows) is that cue, extracted by
`build_punct_hints_from_abt.py` from the verse-end-fallback scope of `punct_fallback_log.tsv`
only. It is **advisory**; nothing in the DB was touched. Columns: `Book, Chapter, Verse, WordID,
Word, Stream, CurrentPunct, Hint, Case, Reason`.

What it produced over the 6,701 fallback targets (6,391 unique verses; 310 of them — e.g. Daniel
LXX beside Theodotion — have a fallback in both the main and the alternate stream):

| Case | Rows | Meaning |
|---|---|---|
| `verse-end-confirmed` | 5,981 | English text closes a sentence at the verse end (`.` 5,915, `?` 36 with no Greek interrogative → `.`, `!` 30) — the fallback `.` is safe |
| `verse-end-question` | 135 | English verse ends with `?` and the verse contains an interrogative lexeme → Greek `;` (Greek question mark) expected instead of a bare `.` |
| `verse-end-semicolon` | 16 | English verse ends with `;` → Greek `·` |
| `open-across-verse` | 569 | English sentence/speech continues into the next verse (verse ends on `,` `:` or an open quote; quote parity tracked in verse order across the chapter) — the fallback `.` is a review flag, likely to be removed or moved |
| `intra-*-fill` (2,063 + 117 + 218 + 61) | 2,459 | English mid-verse sentence/question/semicolon/exclamation ends → fills for currently empty punctuation, provenance-labelled |

### Word-order safety (why the fills are trustworthy hints)

English word order often differs from Greek, so a hint is **not** dropped on the word owned by
the English-final span. For each fill, the builder:

1. segments the English spans between consecutive sentence-end events;
2. takes the **latest Greek word in Greek text order** (morphology rowid order) among the words
   owned by that segment;
3. then clings up to 3 unowned Greek words (postpositive particles — γάρ, δέ, οὖν, τέ — own no
   English span but follow the clause core), stopping before the next segment's first Greek word.

633 of the 2,459 fills moved to a different word under this order-aware rule than a naive
English-anchored placement would have chosen; 49 fills were skipped because the target word
already carries punctuation (never overridden). The verse-end verdicts need no such rule — the
fallback `.` sits on the last Greek word of the verse by construction, and the English evidence
only decides whether a sentence really ends at the boundary.

### Provenance and policy notes

- EN→GR mark mapping: `.`→`.`; `?`→`;` only when the verse's `Lexeme` list contains an
  interrogative (τίς/τί/πῶς/ποῦ/πόθεν/ἆρα/μήτι …, accent-stripped match — τίς vs indefinite τις
  collide, acceptable for an advisory hint), else `.`; `;`→`·`; `!`→`!`; `…`→`…`.
- Quote-parity is tracked per chapter in verse order, because speeches open in one verse and
  close in another ("he said, …" spanning verse ends is exactly what makes a verse-final `.`
  wrong inside an open quotation).
- Scope is closed in (`out-of-scope`, `cur-mismatch`, `word-mismatch`, `dup` checks all pass at
  0 errors against `morphologyLXX.sqlite`); all 6,701 fallback wids are confirmed to be their
  verse's last Greek word.
- Swete-first policy unchanged: hints say what the English evidence implies; they never replace
  Swete's punctuation. Adoption — if wanted — happens together with (or after)
  `punctuation_revised.tsv`, as a separate owner-gated update keyed on `Case`.

## Consolidated adoption delta: `punctuation_consolidated.tsv` (2026-12-15, v2, fully reviewed)

Single decision-ready file merging `punctuation_revised.tsv` (etnachta removal),
`punctuation_hints_from_abt.tsv` (ABT-LXX English hints), the verse-by-verse review of the
`punct_review/` folder, the quote-introduction pass, and the etnachta English-corroboration pass.
Rows = decisions relative to `morphologyLXX.sqlite` as shipped (everything not listed stays
byte-for-byte): 13,806 rows, built by `build_punctuation_consolidated_v2.py`. The 569 former
`review-open` rows were each read individually (six reviewer passes over `punct_review/packet*.tsv`,
verdicts archived in `punct_review/verdicts.tsv` with a per-verse basis, cross-validated 569/569):
96 `ends` (54 = quote introductions → comma), 473 `continues` (431 removals + 42 quote
introductions → comma), 0 unresolved.

The etnachta fallback commas were also **re-examined against the English** rather than blindly
removed (`punct_review/etnachta_english_corroboration.tsv` — for each of the 10,650 positions the
English character coming directly after the mapped span, via the word's own `<en>` span or the
previous owned span when the word renders nothing):

| Change | SuggestedPunct | Rows | Basis |
|---|---|---|---|
| `remove-etnachta` | *(empty)* | 6,907 | No English punctuation at the boundary — the comma was MT-accent-driven; removed |
| `keep-english-corroborated` | `,` | 2,567 | English comma at the same word boundary — the comma is valid with better provenance (English cue, not MT accent) |
| `dot-english-corroborated` | `.` | 1,016 | English sentence end at the same boundary (997 `.` + 19 `?` with no Greek interrogative) |
| `question-english-corroborated` | `;` | 51 | English `?` + Greek interrogative at the same boundary |
| `ano-teleia-english-corroborated` | `·` | 87 | English `;` at the same boundary |
| `exclaim-english-corroborated` | `!` | 22 | English `!` at the same boundary |
| `dot-to-question` | `;` | 135 | EN verse-final `?` + Greek interrogative |
| `dot-to-ano-teleia` | `·` | 16 | EN verse-final `;` |
| `remove-open-reviewed` | *(empty)* | 431 | Reviewed: Greek sentence runs past the verse end |
| `dot-to-comma-intro` | `,` | 115 | Quote introductions — Swete's comma-before-speech convention (19 verse-end + 54 review-`ends` + 42 review-`continues`) |
| `fill-hint` | `. ; , ! …` | 2,459 | Order-aware ABT-English placement onto empty words only |

Net effect on the 10,650 etnachta commas: **3,744 are validated by the English** (2,567 commas,
1,016 sentence ends, 51 questions, 87 ano teleiai, 22 exclamations), 6,906 fall where the English
has no punctuation and are removed, 1 (empty `ENAfter`) is removed conservatively.

Cross-checked against the DB: `CurrentPunct` byte-matches every row's shipped punctuation, streams
verified, fills only on empty cells, `keep-english-corroborated` rows exactly ``,`/`,``
(idempotent on adoption) — 0 errors. Column format: `Book, Chapter, Verse, WordID, Stream,
CurrentPunct, SuggestedPunct, Change, Provenance`.

## How `SuggestedPunct` was finalised — pipeline and precedence

All artifacts below sit in this folder unless noted. Every stage is reproducible from the previous
one; every count reconciles.

| # | Stage | Script | Artifact |
|---|---|---|---|
| 0 | Shipped base — Swete 1930 alignment + 3 fallbacks (etnachta / verse-end / swete-tail) | `build_formatted_columns.py` | `morphologyLXX.sqlite` `Punctuation` (untouched throughout) |
| 1 | Swete-based standalone snapshot; etnachta comma **flagged for removal** on MT-register grounds | *builder not retained on disk (earlier session); column format and counts below* | `punctuation_revised.tsv` |
| 2 | English sentence-boundary cues via the `<en id="wlWID">` anchors over the 6,701 Swete-less verse-end targets (6,391 unique verses) | `build_punct_hints_from_abt.py` | `punctuation_hints_from_abt.tsv` |
| 3 | The 569 `open-across-verse` rows — evidence packets, then individual reads (superseded by #6) | `build_punct_review_packet.py`; merge was `merge_punct_review.py` | `punct_review/packet*.tsv`, `punct_review/verdicts.tsv`, `punctuation_consolidated.tsv` v1 |
| 3b | Etnachta positions re-checked against the English (own span, else previous owned span) | `build_punctuation_consolidated_v2.py` (inline pass) | `punct_review/etnachta_english_corroboration.tsv` |
| 4 | Quote-introduction convention — Swete's comma-before-speech (dataset has no colon) | `build_punctuation_consolidated_v2.py` (inline rule) | (rule below) |
| 5 | **Final merge (all of the above in one deterministic build)** | `build_punctuation_consolidated_v2.py` | **`punctuation_consolidated.tsv` → `SuggestedPunct`** |

### Merge rules (one decision per word, in this order)

The three origin classes are disjoint by construction, so precedence rarely collides — and where
it can, the rules below resolve it:

1. **Swete data is never overridden.** Words holding Swete-aligned or swete-tail marks are absent
   from the consolidated file.
2. **Et nachta-placed words** (`Punctuation=',', accent-derived`) are decided by English
   corroboration (#3b): comma/`.`/`;`/`?`/`!` at the same boundary → keep or convert
   (`keep-english-corroborated` / `*-english-corroborated`); no English punctuation → remove.
   The `?` rows pass the same interrogative gate as the hint pass.
3. **Verse-end fallback words** (last Greek word of a Swete-less verse) are decided by the English
   terminal char (#2) and the individual reads (#3): confirmed `.` stands; `?`→`;` (`dot-to-question`);
   `;`→`·` (`dot-to-ano-teleia`); reviewed `continues` → removed; **and any of these whose
   neighbouring English opens a quotation at even parity → `,`** (#4, `dot-to-comma-intro` — this
   wins over keep and over plain removal: 19 confirmed + 54 review-`ends` + 42 review-`continues`).
4. **Empty words** (no punctuation anywhere) may receive fills (`fill-hint`) if an English
   sentence/semicolon/question/exclamation boundary maps to them (order-aware segment rule,
   postpositive cling ≤ 3; a fill immediately followed by an opening quote becomes `,`).
   Words already carrying marks (incl. etnachta commas) are never fill targets — that is why the
   fill class never competes with #2/#3.
5. Nothing else changes: a word absent from the file keeps its shipped `Punctuation` byte-for-byte.

### Adapting the merge

Adoption is one keyed update: for every consolidated row set `Punctuation = SuggestedPunct`
on `(Book, Chapter, Verse, WordID, Stream)`. The `keep-english-corroborated` rows are idempotent
(`SuggestedPunct = CurrentPunct`), so a blanket apply is safe. Take a DB copy first; the DB stays
the shipped authority until the owner runs the adoption.

### Column glossary (`punctuation_consolidated.tsv`)

| Column | Content |
|---|---|
| `CurrentPunct` | shipped `Punctuation` byte-for-byte (validation anchor) |
| `SuggestedPunct` | **the best-to-use value** — apply this |
| `Change` | decision class (see table above; filterable) |
| `Provenance` | one-line reason for that specific row (English char, review basis, Swete convention) |
Adopted (2026-12-15): `SuggestedPunct` has been written into `../morphologyLXX.sqlite`
(`morphology` table, `Punctuation` column) for all 13,806 rows. Pre-check: every
`CurrentPunct` byte-matched the shipped value; post-check: 0 bad rows; transition audit against
`../morphologyLXX.sqlite.bak-punctadopt` (the pre-adoption backup) reconciles exactly with the
Change table above: `,→∅` 6,907 · `∅→.` 2,061 · `,→.` 1,016 · `.→∅` 431 · `∅→·` 218 · `.→;` 135 ·
`∅→;` 117 · `.→,` 115 · `,→·` 87 · `∅→!` 61 · `,→;` 51 · `,→!` 22 · `.→·` 16 · `∅→,` 2 (the 2,567
`keep-english-corroborated` rows are value-identical no-ops). Final distribution: `,` 35,807 ·
`.` 27,847 · `·` 11,689 · `;` 2,470 · `!` 83 (main+alternate). One build bug was caught and fixed
during adoption: the first write had inherited a leaked hint variable, turning the 218
intra-verse semicolon fills and 61 exclamation fills into `.` — detected in the before→after
transition audit against the backup, the builder was fixed (explicit per-target mark map), the
pristine backup was restored, and the DB re-adopted from the corrected file.

Sync note: the copies of this table under `11_end-users_files/MyBible`, `12-Marvel.Bible` and
`13_morphology_table` still carry the pre-adoption punctuation **and** the pre-capital-fix
`FormattedWord` values; neither change has been propagated to them.

## Capitalisation consistency pass after the punctuation adoption (2026-12-16)

The punctuation adoption changed sentence-finality at 3,890 positions (`∅→.!;`
and `,→.!;` promotions needing a capital on the following word; `.→∅`, `.→,`,
`.→·` demotions that may have left an unjustified capital). `FormattedWord`
capitals were computed under the old punctuation, so only the words following
those changed positions need re-deciding — a full re-derivation of all 35k+
capital decisions is not needed (and would risk dragging in every other
convention of the original build).

### Method (`fix_capitalisation_consistency.py`)

1. **Candidates:** every changed mark whose sentence-finality (finality set
   `{. ; ! ?}` — comma and `·` excluded) changed; the candidate is the NEXT
   word in the same per-stream word sequence (`main`/`alternate` rowid order).
   3,890 unique candidates.
2. **Hard keeps:**
   - 62 words already capitalised in `Word` (proper-noun capitals are kept
     byte-for-byte by the build's charter) — skipped by design and counted.
   - Divine-class lemmas are NOT treated by the plain rule. Instead the pass
     mirrors the original build's own capitalisation rate for that lemma:
     `θεοϲ` 16/16 after-final (cap-rate 1.000), `κυριοϲ` 203/203, `πνευμα`
     8/8, `υιοϲ` 168/168 → any divine-class word under a newly-final mark is
     promoted; mid-flow demotion is decided by the lemma's own empirical
     mid-flow cap-rate (`θεοϲ` 0.93, `κυριοϲ` 0.71 → hold the capital;
     `υιοϲ` 0.00 → demote).
3. **Regular lemmas** follow the punctuation: capital after a final mark,
   lowercase otherwise.

### Result on `../morphologyLXX.sqlite`

| Outcome | Rows |
|---|---|
| promotions applied (`FormattedWord` capitalised) | 3,262 |
| demotions applied (lowercased) | 542 |
| already consistent (incl. the 62 Word-source caps) | 79 |
| individually read and decided | 7 |
| **total** | **3,890 (reconciles exactly)** |

The 7 individually read rows (recorded with basis in
`punct_review/capital_fix_uncertain_verdicts.tsv`) are all divine vocatives
opening an address — `Κύριε`/`Θεὲ` at prayer/speech starts — and all keep
their capital: κύριε after `,` is capitalised at ~61% in the source build and
θεὲ after no-mark at 5/5, plus the divine-referent rule itself.

### Two build bugs found and repaired during this pass

1. **Word-order off-by-one (first run):** the first run wrote every
   `FormattedWord` flip with `UPDATE … WHERE rowid=?` fed the list index —
   but rowid = list index + 1 — so all 3,773 flips landed on the preceding
   word's row (e.g. `γένος` receiving `Αὐτῶν`). Detected by a per-stream
   audit of the flipped rows; the `FormattedWord` column was restored
   byte-for-byte from `../morphologyLXX.sqlite.bak-capfix` (the pre-pass
   snapshot) and the corrected target rowids re-applied.
2. **Empirical-mirror starvation:** the pass's after-final statistics applied
   `first_alpha()` to a punctuation string, so no token ever counted as
   after-final; all divine-class promotions were parked as "thin evidence"
   (54 rows). Both defects are fixed in the script as kept on disk.

### Verification

- Post-check per flipped row: 0 mismatches.
- Full column audit vs `bak-capfix`: 0 unintended changes, 0 intended-but-
  unchanged, 0 wrong values; `Punctuation` column untouched (0 diffs).
- All 3,804 flips are clean single-character case pairs with accents and
  breathing preserved (`ἐν→Ἐν`, `ἄφρονες→Ἄφρονες`, `ὁ→Ὁ`, `Καὶ→καὶ`).
- SQLite `integrity_check` ok; 623,693 rows intact.
- Global consistency scan under the adopted punctuation: **0 remaining
  adoption-caused inconsistencies.** Residual deviations are pre-existing
  quirks of the original build at marks the adoption never touched
  (47 mid-flow capitals — e.g. Gen 1:1 `Ἐν`, paragraph/section-initial words
  after `·`/`,` — and 59 kept-lowercase words after unchanged final marks);
  they are outside this pass's charter (only punctuation-changed positions
  were re-decided) and are documented here rather than silently rewritten.

Decision record: `punct_review/capital_fix_decisions.tsv` (one row per
candidate: promoted / demoted / kept with reason); the 7 read rows:
`punct_review/capital_fix_uncertain.tsv` + `…_verdicts.tsv`. Backups:
`../morphologyLXX.sqlite.bak-capfix` (post-adoption, pre-capfix — the flip
baseline), `../morphologyLXX.sqlite.bak-punctadopt` (pre-punctuation).
## Mark-overshoot repairs after adoption, and ClauseID v3 (2026-12-16)

The adoption (and, before that, the SHIPPED text) placed or carried some
sentence-final marks at positions the EN lane (and the Greek syntax on
inspection) proves to be mid-phrase — mostly the EN→Greek word-order
problem: possessives and postpositives (μου / αὐτῆς / αὐτοῖς), numerals
(ἔτη τριακόσια τριάκοντα), prepositions and articles. Repair program:

1. **tail-1 mechanical repair** — 678 strict contradictions (a final mark
   immediately before another marked word): mark moved onto the
   phrase-final word (501) or cleared where the existing final was kept
   (177). Record: `punct_review/mark_move_repairs_tail1.tsv`.
2. **tail-2/3 reviewed repair** — 188 cases reviewed one-by-one against EN
   word-id evidence by six parallel reviewers (106 KEEP / 76 MOVE /
   6 UNCERTAIN), then applied. Record:
   `punct_review/mark_move_repairs_reviewed.tsv`.
3. **chain repair** — Exo 38:12: the tail-1 move had dotted αὐτοῖς while
   χρυσᾶ kept its own final — EN "…with which he will pour. He made them
   of gold." shows the corroborated dot belongs at ἐν (restored), the
   etnachta pause returned to Αὐτοῖς, χρυσᾶ lowercase. Three sibling
   verse-end pairs (Ps 5:6, Isa 66:5, Ezek 19:12) checked and kept.
4. **bespoke verse repairs** — five reviewer-flagged verses read and fixed
   word-by-word (Gen 32:30, Exo 25:9, Hab 2:19 exclamation, 4Mac 10:19,
   Tob 10:7 main+alternate, including the spurious `καὶ.` and the
   article-split `τὸ.` on both streams).
5. **spurious pre-existing tail marks** — 30 shipped marks that only
   split articles ("αἱ·", "τὰ;", "τὸν."), prepositions ("εἰς.", "πρός,",
   "κατὰ·"), a verb from its subject ("ὑμῖν·", "προσκρούσει;"), a numeral
   (Neh 7:69 "6,720"), postpositives ("μου", "ἐμήν"), or a conjunction
   (`καὶ.` Tob 10:6/12:17) — cleared, with the true boundary placed per EN
   where one was missing (e.g. Jer 30:31 now reads "Πῶς οὐχὶ
   ἐγκατέλιπεν πόλιν ἐμήν; Κώμην ἠγάπησαν."). Every word-level change is
   in `punct_review/mark_move_repairs_bespoke.tsv` (61 rows).

Cap adjustments followed every mark change (lemma-level decisions, same
empirical method as the capitalisation pass).

**ClauseID v3 refresh** (see `clause_segmentation/CLAUSE_SEGMENTATION.md`
v3 section): final state **83,520 clauses**, ids 0..83,519, verified
(integrity ok, 0 spanning clauses, word-identical diff). Backup chain:
`../morphologyLXX.sqlite.bak-punctadopt` (pre-punctuation) →
`.bak-capfix` (post-adoption) → `.bak-clauseids-prev` (pre-v3-refresh,
rotated on every refresh).

Note: rows repaired here diverge from `SuggestedPunct` in
`punctuation_consolidated.tsv`; the DB is authoritative.

Known residuals (not repaired, documented): Tob 10:6 (translator
re-split), the "Sober up! / Rise up!" interior split in Hab 2:19, and the
pre-existing capitalisation quirks listed at the end of the previous
section.

### Layout columns `Heading` / `Linebreak` / `Paragraph` — audit (2026-12-16)

Checked for staleness after the punctuation program. Semantics: `Heading`
(text, plus per-lane variants `HeadingEN`, `HeadingEN_refined`,
`HeadingTC` = Traditional Chinese) rides the **verse-initial** word (all
1,702 heading rows verified verse-initial); `Linebreak=1` (9,232 rows)
and `Paragraph=1` (1,109 rows) ride the **verse-final** word (break after
it), with ~2,585 Linebreak flags mid-verse by design (stichometric poetry
layout in Psalms, Job, Proverbs, Sirach, Wisdom, Odes, PsSol). The
`*_EN_refined` / `*_TC` flag variants legitimately differ from the Greek
lane because each translation lane carries its own line layout
(e.g. `ParagraphTC`=514 vs `Paragraph`=1109).

The flags themselves needed no repair (they are word-anchored and our
repairs never moved words between verses), but the audit surfaced two
real defects nearby, both fixed:

1. **8 corrupted capitalisations** — `'ᾠ'.upper()` expands to `'ὨΙ'`, so
   the cap pass wrote Forms like `ὨΙκοδόμησε` for ᾠκοδόμησε
   (WordIDs 23613, 217599, 326113, 344074, 349520, 353732, 386666,
   529935). Corpus convention: iota-subscript-initial words are never
   capitalised (481 in-corpus occurrences, all lowercase) — restored to
   shipped forms.
2. **90:7:0** title: `Τῷ Σαλωμων. Ἐπιστροφῆς.` restored (see
   `punct_review/mark_move_repairs_bespoke.tsv`), and **20:4:21**
   `αἱ πηγαί` mid-sentence demotion after the reviewed MOVE.

Letter-multiset scan of FormattedWord vs Word (case-insensitive) now
reports zero mismatches.
