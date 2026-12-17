# 13 — Headings, Paragraphs & Line Breaks

The layout layer of the Accord Rahlfs Septuagint: section titles, paragraph gaps and
poetic line indents for the whole text. The Greek wording, chapter numbers and verse
numbers are never touched — this folder is about how the text is **presented** on the page.

The layout lives in `morphologyLXX.sqlite` as per-word columns and is rendered into the
reader editions by the builders in [`16_formatted_bible_files`](../16_formatted_bible_files).

## The layout columns

| Column | Content |
| --- | --- |
| `Heading` | Section title shown at this word's position (e.g. "The Making of the Sky and the Earth" before Genesis 1:1) |
| `Linebreak` | `0`/`1` — a poetic line starts (or continues) at this word |
| `Paragraph` | `0`/`1` — a new prose paragraph starts at this word |
| `HeadingEN`, `LinebreakEN`, `ParagraphEN` | Layout of the English counterpart (ABT-LXX) on the same verses |
| `HeadingEN_refined`, `LinebreakEN_refined`, `ParagraphEN_refined` | Refined English-lane layout |
| `HeadingTC`, `LinebreakTC`, `ParagraphTC` | Layout of the traditional-Chinese counterpart (ABT-LXX-TC) |

## Where the titles come from

The section titles are the titles of the
[Ark Bible Translation](https://github.com/accordbible/ABT-LXX) of this same text, placed
on the same verses. In the reader editions the main text carries **1,608** titles and the
alternate text **94**. A psalm title that fills a whole verse (such as Psalm 3:1) stays
one line.

## Paragraphs and poetic lines

The layout follows the English lane's structure, and marks appear at the same verses:

- A prose paragraph that begins at a verse: a blank line before that verse.
- A poetic line that begins at a verse: an indented line.
- A poetry verse continued inside the verse: further indented lines.

Poetry follows the English assignment: Job outside chapters 1, 2 and 42, Psalms,
Proverbs, the Song of Songs, Lamentations, Sirach, Wisdom, the Psalms of Solomon, and
the Odes.

## Mid-verse breaks: read from the Greek

The English lane breaks a verse in the middle after `.` `?` `!` or `;`. The Greek base
text in this project carries **no sentence punctuation** in the `Word` column, so its
breaks cannot be copied by word position — Greek word order is not English word order,
and a break placed before "the English word that starts the next line" cuts Greek phrases
in half. Two copy-by-position methods were tried and rejected for exactly that reason.

The result instead keeps the **English count** but places each break by the **Greek
clause structure**, using each word's lexeme and morphology code from
`morphologyLXX.sqlite`:

- **Before a clause opener** — ἀλλά, ὅτι, διότι, ἵνα, ὅπως, μηδέ, οὐδέ, ἤ, ὡς, εἰ, ἐάν,
  καί and their class (καί counts as a weaker boundary than δέ or ὅτι).
- **Postpositives never open a line.** δέ, γάρ, οὖν, ἄρα, μέν, τε mark the clause but
  must lean on the word in front of them, so the break moves to that word: `αὐτὸς γάρ`
  stays together; `πολλὰ δέ` opens its line on `πολλά`. No line in the shipped files
  opens on a postpositive.
- **Before the subject of a further finite verb** — even when an object stands between,
  as in Psalm 16:9, where the break falls before `οἱ ἐχθροί` and `τὴν ψυχήν μου
  περιέσχον` stays with its subject.
- **Before the prepositional phrase that opens a clause**, when that phrase fronts the
  verb; a title in front of the phrase stays on the line above (Psalm 10:1 breaks after
  `ψαλμὸς τῷ Δαυιδ`, at `ἐπί`, not inside `ἐπὶ τῷ κυρίῳ`).
- **Verbal titles** are split by phrase — Psalm 5:1 becomes `εἰς τὸ τέλος` /
  `ὑπὲρ τῆς κληρονομούσης` / `ψαλμὸς τῷ Δαυιδ`.
- **Guard rails**: never between an article and its noun, nor between a preposition and
  its object (`εἰς τὸ τέλος` is never split); an enclitic pronoun (`μου`, `σου`, …) never
  opens a line.

Where a verse needs more breaks than Greek structure supplies, the extra cut is the most
even division of the remaining words — the residue, not the rule.

Two worked examples, from the shipped files:

- Psalm 3:2, split once:

  ```text
  κύριε τί ἐπληθύνθησαν οἱ θλίβοντές με
  πολλοὶ ἐπανίστανται ἐπ᾿ ἐμέ
  ```

- Psalm 2:9, split twice, following the phrase and then the comparison:

  ```text
  ποιμανεῖς αὐτοὺς
  ἐν ῥάβδῳ σιδηρᾷ
  ὡς σκεῦος κεραμέως συντρίψεις αὐτούς
  ```

## Where to see it

Open [`ARLXX.bible`](../ARLXX.bible) or [`ARLXX-a.bible`](../ARLXX-a.bible) — the `Bible`
table renders one HTML chapter per row with the titles, paragraph gaps and indented
poetic lines in place. The clause-based line breaks that presentational markup rests on
are also exposed word-by-word in the `ClauseID` column (see
[`14_clause_segmentation`](../14_clause_segmentation)).
