# 09 — Morphology Corrections

Complete, corrected morphology dataset for the whole Septuagint:
[`morphologyLXX_update.tsv`](morphologyLXX_update.tsv) — **623,693 words**, one row per word
of the Rahlfs 1935 text (main + alternate streams).

This is the morphology that ships in [`morphologyLXX.sqlite`](../morphologyLXX.sqlite): the
values in this file and in the database's `MorphologyCode`, `Morphology` and `Lexeme`
columns are identical row for row. Build the corrections into the database, and this file
is the plain-text copy of the result.

## What it is

The base morphology comes from the CCAT/CATSS analysed text, already carrying the
correction patches from James Tauber's work (see
[`03a_morphology_with_JTauber_patches`](../03a_morphology_with_JTauber_patches)). This step
finishes the job and delivers the **fully corrected** morphology used by every edition of
the Accord Rahlfs Septuagint.

## Columns

| Column | Content |
| --- | --- |
| `WordID` | Global sequential word number (1–623,693), unique across main and alternate texts |
| `Book`, `Chapter`, `Verse` | Marvel book number (Genesis = 1, Odes = 91) + chapter and verse |
| `Word` | The Greek word form as it stands in the text |
| `MorphologyCode` | Packard-style morphology code, e.g. `N.DSF` (noun, dative, singular, feminine), `V.AAI3S` (verb, aorist active indicative, 3rd person, singular) |
| `Morphology` | The same analysis spelled out in plain English |
| `Lexeme` | The dictionary headword the form belongs to |

## Using it

Load it into any spreadsheet, script or database:

```python
import csv
with open("morphologyLXX_update.tsv", encoding="utf-8") as f:
    for row in csv.DictReader(f, delimiter="\t"):
        ...
```

For the full feature set (clause numbers, punctuation, transliteration, glosses, BDAG/LSJ
mappings, layout columns), use [`morphologyLXX.sqlite`](../morphologyLXX.sqlite) — this TSV
is the morphology core of it, in Tab-Separated-Values form.
