# Accord Rahlfs Septuagint (ARLXX)

**Accord Rahlfs Septuagint** — the Greek Old Testament (Septuagint) according to
Rahlfs' 1935 revised edition, enriched with a full set of enhancements: word-level
morphology, clause segmentation, punctuation, headings, verse layouts, interlinear
glosses, transliteration, pronunciation, English gloss, Strong's numbers and
context-specific BDAG / LSJ lexicography — in read-ready editions for
[BibleMate](https://app.biblemate.ai) and the
[AccordBible](https://accordbible.org) project
([GitHub](https://github.com/accordbible)).

This is an extended project of the original repository
[eliranwong/LXX-Rahlfs-1935](https://github.com/eliranwong/LXX-Rahlfs-1935),
which offers the Rahlfs 1935 Greek text with numerous features and integrations
built around it, including:

- word lists of the LXX (Rahlfs 1935) in unicode characters (accented,
  unaccented &amp; koine)
- integration of data from the
  [Open Scriptures Septuagint Project](https://github.com/openscriptures/GreekResources),
  including Strong's numbers
- corrections on morphology from
  [James Tauber's work](https://github.com/jtauber/greek-inflexion), with short
  descriptions of morphology codes generated for the whole text
- datasets on [SBL](https://www.sbl-site.org) transliteration, modern Greek
  pronunciation and English gloss for the whole text
- differences between LXX and KJV versifications
- an LXX analytical lexicon compiled from all data in that repository
- bridging lexeme data between the Septuagint (LXX-Rahlfs-1935) and the Greek
  New Testament (SBLGNT)
- end-users files for use in bible software(s) / application(s)
- CCAT data related with ETCBC data on the Hebrew bible, and a sqlite database

This extended project carries that work further — **623,693 words across 54 books
(plus the alternate texts), each one fully analysed, labelled and formatted** —
built for **academic study** and for use with the AccordBible project. The fruits
of these projects are integrated at [app.biblemate.ai](https://app.biblemate.ai).

## 📊 The work in numbers

Every figure below is taken from the shipped files themselves — this is what
already exists in this repository, not a plan:

| |  |
| --- | --- |
| **623,693** | Greek words, every one individually analysed and tagged (586,991 in the 54-book main text + 36,702 in the 6-book alternate text) |
| **30,336** | verses (28,861 main + 1,475 alternate) |
| **83,520** | clause units — every word of the LXX assigned to its Greek clause (`ClauseID`) |
| **77,329** | words currently carrying editorial punctuation in the shipped database — every mark word-aligned from the public-domain Swete Septuagint (1930 printing), with verse-end fallbacks and a fully logged fallback audit trail |
| **39** | data columns in `morphologyLXX.sqlite` — from word position to layout to context-specific lexicography |
| **14,175** | distinct lexemes, each mapped to its context-specific **BDAG** entry, **LSJ** entry and extended **Strong's** entry — covering 95–97% of all 623,693 word occurrences |
| **605,820** | words (97%) carrying a Strong's number; LXX-only lemmas carry `L` reference numbers instead |
| **1,702** | section titles (1,608 in the main text + 94 in the alternate), verse-aligned, with paragraph and poetic-line layout matching the English lane |
| **2-stage** | morphology refinement: corrections integrated from James Tauber's LXX work ([`03a`](03a_morphology_with_JTauber_patches)), then a further project-level correction pass ([`09`](09_morphology_corrections)) |
| **7** | coordinated deliverables (the files below): 3 presentation editions × 2 text streams + 1 research database, all regenerated from a single source (`morphologyLXX.sqlite`) |

And beyond the columns, the hard part was making the raw data **readable**: the
CATSS Greek carries no punctuation, no sentence capitals and no layout at all.
Every period, comma and capital in the editions above had to be brought back —
punctuation word-aligned from the public-domain Swete text with reviewed
fallbacks, capitalisation decided sentence by sentence (with referent-driven
divine-name capitals: `Θεός` and Tetragrammaton-linked `Κύριος`), every verse
segmented into Greek clauses by deterministic morphological rules, and every
line break placed by Greek structure rather than English word order. Each stage
was checksummed against the base text and documented in the folders below.

## 📖 The main files

Seven files give you everything, from a beautiful reading edition to a fully
tagged research database:

| File | Description |
| --- | --- |
| `ARLXX.bible` | **Accord Rahlfs Septuagint (Reader Edition)** — the main Greek text with punctuation, capitalisation, section titles, paragraph breaks and poetic line breaks |
| `ARLXX-a.bible` | **Accord Rahlfs Septuagint — alternate text (Reader Edition)** — the alternate readings: Joshua A, Judges A, Tobit S, Daniel / Bel / Susanna in Theodotion |
| `ARLXX-Int.bible` | **Interlinear Edition** — every Greek word form keyed with clause number, Strong's number, transliteration, pronunciation, lexeme, morphology code and an English interlinear line (RefinedTranslation, with LiteralTranslation glosses) |
| `ARLXX-Int-a.bible` | **Interlinear Edition — alternate text** |
| `ARLXX-Par.bible` | **Parallel Edition** — the AHGB-Par word-tag layout: the clause-by-clause Greek sequence with an interlinear gloss panel per clause |
| `ARLXX-Par-a.bible` | **Parallel Edition — alternate text** |
| `morphologyLXX.sqlite` | **Everything in a single SQLite database** — one `morphology` table with all 623,693 words and 39 columns covering the complete ARLXX feature set |

The `-a` (alternate) files cover the six book streams where Rahlfs 1935 offers a
second Greek text. Their WordIDs are unique across the main and alternate texts.

All `.bible` files follow the BibleMate / AccordBible format (tables: `Details`,
`VersesPlain`, `Verses`, `Notes`, `Bible`), with word tags in the AHGB style:

```html
<grk id="wl1" class="cl0 G1722">Ἐν</grk> <grk id="wl2" class="cl0 G746">ἀρχῇ</grk> <grk id="wl3" class="cl0 G4160">ἐποίησεν</grk> … <grk id="wl10" class="cl0 G1093">γῆν<pm>.</pm></grk>
```

In the interlinear edition, each word is followed by its gloss:

```html
<grk id="wl2" class="cl0 G746">ἀρχῇ</grk><gloss>the beginning</gloss> …
```

Each tag carries the word's **WordID** (`wl…`), its **clause class** (`cl…`)
and its **Strong's number** (`G…`), so a reader or study app can jump from any
word to its clause, its lexeme and its full morphological analysis.

## 🗂️ Repository contents

### Carried over from [LXX-Rahlfs-1935](https://github.com/eliranwong/LXX-Rahlfs-1935)

| Folder | Contents |
| --- | --- |
| `01_wordlist_unicode` | Word lists of the whole LXX in unicode (accented, unaccented &amp; koine) |
| `02_lexemes` | Lexeme datasets for the whole text |
| `03a_morphology_with_JTauber_patches` | Morphological analysis with James Tauber's correction patches |
| `03b_descriptions_on_morphology_codes` | Short descriptions of morphology codes for the whole text |
| `04_SBL_transliteration` | SBL transliteration for every word |
| `05_pronunciation` | Modern Greek pronunciation for every word |
| `06_English_gloss` | English gloss for every word |
| `07_StrongNumber` | Strong's numbers integrated from the Open Scriptures Septuagint Project |
| `08_versification` | Versification data, incl. differences between LXX and KJV versification |

### New work in this project

| Folder | Contents |
| --- | --- |
| `09_morphology_corrections` | Further morphology corrections for the whole text, applied on top of the Tauber patches (`morphologyLXX_update.tsv`) |
| `10_morphology_lexicon` | `MorphologyLXX.lexicon` — an analytical lexicon generated from the morphology data, searchable by inflected form |
| `11_mapping_BDAG_LSJ` | **Context-specific lexicon mapping** for all 14,175 distinct lexemes: which BDAG entry, LSJ entry and extended Strong's entry fits each occurrence *in its context*, derived purely from lexeme + morphology + interlinear + translation data (`BDAGContextSpecific`, `LSJContextSpecific`, `eStrongContextSpecific` columns) |
| `12_punctuation_capitalization` | **Editorial punctuation and capitalisation for the whole text**: `FormattedWord` and `Punctuation` columns, primary punctuation aligned from the public-domain Swete Septuagint (1930 printing) with documented fallbacks; `Word` column untouched and checksum-verified |
| `13_headings_paragraphs_linebreaks` | Section titles, paragraph gaps and poetic line indents for the whole text, matching the Ark Bible Translation layout on the same verses; mid-verse line breaks are placed by **Greek clause structure** (postpositives kept with the preceding word, articles never split from nouns, and so on) |
| `14_clause_segmentation` | A global `ClauseID` column segmenting all 623,693 words into clause units, built from deterministic morphological/connective rules and anchored to the Swete punctuation layer |
| `15_translation_and_interlinear` | Interlinear and translation data; companion editions at [ABT-LXX](https://github.com/accordbible/ABT-LXX) (English), [ABT-LXX-TC](https://github.com/accordbible/ABT-LXX-TC) (traditional Chinese) and [ABT-LXX-SC](https://github.com/accordbible/ABT-LXX-SC) (simplified Chinese) |
| `16_formatted_bible_files` | Builders for the seven main files above, re-reading word forms, punctuation, clause numbers, Strong's numbers and glosses from `morphologyLXX.sqlite` on every run |

### What `morphologyLXX.sqlite` gives you

One table, 623,693 rows, 39 columns — the single source behind all ARLXX editions:

- **Positioning**: `WordID`, `ClauseID`, `Book`, `Chapter`, `Verse`, `BookCode`, `BookName`, `Source` (main / alternate), plus `VerseBibleMate` and `VerseRahlfs` versification keys
- **The text**: `Word` (the unaltered Rahlfs/CATSS Greek), `FormattedWord` (capitalised) and `Punctuation` (the editorial mark that follows the word)
- **Analysis**: `Lexeme`, `MorphologyCode` and `Morphology` (plain description), all refined with the Tauber and project corrections
- **Sound & transliteration**: `Transliteration` (SBL) and `Pronunciation`
- **Reference**: `LexicalEntry` and Strong's numbers
- **Meaning**: `Interlinear`, `LiteralTranslation`, `RefinedTranslation` (English), and `InterlinearChinese` / `TranslationChinese`
- **Presentation**: `Heading`, `Linebreak`, `Paragraph` (Greek layout), plus the English and Chinese layout columns
- **Lexicography**: `BDAGContextSpecific`, `LSJContextSpecific`, `eStrongContextSpecific`

## 🚀 Getting started

1. **Read it**: drop `ARLXX.bible` (and `ARLXX-a.bible`) into AccordBible or any BibleMate-compatible app and read a cleanly punctuated, paragraphed Rahlfs 1935 Greek Old Testament.
2. **Study it**: open `ARLXX-Int.bible` or `ARLXX-Par.bible` to work word by word — clause by clause, with glosses, transliteration and morphology at hand.
3. **Query it**: open `morphologyLXX.sqlite` and search on any column — every inflected form is linked to lexeme, morphology, Strong's, gloss and context-specific BDAG / LSJ entries.

---

## License

The base project [LXX-Rahlfs-1935](https://github.com/eliranwong/LXX-Rahlfs-1935)
is released under the following license, which applies to the datasets in this
extended project as well:

<span property="dct:title">LXX-Rahlfs-1935</span> (a Dataset) by
[Copyright 2017 Eliran Wong](https://github.com/eliranwong/LXX-Rahlfs-1935) is
licensed under a
[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License](http://creativecommons.org/licenses/by-nc-sa/4.0/).
Based on a work at
[http://ccat.sas.upenn.edu/gopher/text/religion/biblical/lxxmorph/](http://ccat.sas.upenn.edu/gopher/text/religion/biblical/lxxmorph/).
Permissions beyond the scope of this license may be available at
[https://github.com/eliranwong/LXX-Rahlfs-1935](https://github.com/eliranwong/LXX-Rahlfs-1935).

**AccordBible compatibility:** the
[AccordBible](https://accordbible.org) project
([GitHub](https://github.com/accordbible)), for which this extended project is
built, is definitely free and non-commercial — consistent with the
Attribution-NonCommercial-ShareAlike licensing above.

---

## A derivative work based on CCAT data

The main text used in this project is a derivative work sourced from the
website below:

http://ccat.sas.upenn.edu/gopher/text/religion/biblical/lxxmorph/

Due to the restrictive nature of the CCAT license, the original text of the
Septuagint (in betacode format) may be downloaded from the CCAT website
[here](http://ccat.sas.upenn.edu/gopher/text/religion/biblical/lxxmorph/).

As a measure to control access of data related to CCAT materials, readers have
to agree sending CCAT user declaration before downloading any data from this
repository. **Please do not download if you do not agree.**

Please read below for descriptions on original materials:

**CATSS LXX** — The computer form prepared by the TLG (Thesaurus Linguae
Graecae) Project directed by T. Brunner at the University of California,
Irvine, with further verification and adaptation (in process) by CATSS towards
conformity with the individual Göttingen editions that have appeared since
1935.

**LXXM** — The morphologically analyzed text of CATSS LXX prepared by CATSS
under the direction of R. Kraft (Philadelphia team).

## Requirement for use of original CATSS data

Users or recipients of original CATSS data have to fill in the user
declaration available in the CATSS website listed below and send it to CATSS:

http://ccat.sas.upenn.edu/gopher/text/religion/biblical/lxxmorph/0-user-declaration.txt

## Acknowledgments

The datasets and editions in this repository were developed with the assistance
of multiple AI models, under continuous human review, with every automated
change verified against the base text and documented in the folders above.

Special thanks to
[Robert Kraft](http://ccat.sas.upenn.edu/gopher/text/religion/biblical/lxxmorph/)
and his associate, who spent time to take a look at this website and advise on
acknowledgements.

Quoted words of Robert Kraft: "... much of the CCAT material is also
derivative (from TLG, e.g.) and with various permissions (from UBS, e.g.),
which deserve to be acknowledged ..."

- TLG — [THESAURUS LINGUAE GRAECAE](http://stephanus.tlg.uci.edu/)
- UBS — [United Bible Societies](https://www.unitedbiblesocieties.org/)

Special thanks to [James Tauber](http://jktauber.com), who is working on
[corrections of LXX morphology](https://github.com/jtauber/greek-inflexion/tree/lxx).

Special thanks to David Troidl, who shares data on the Septuagint at
[Open Scriptures Septuagint Project](https://github.com/openscriptures/GreekResources).

Special thanks to Jonathan Robie, who advised on licensing.

Special thanks to
[chadmonahan/septuagint-swete](https://github.com/chadmonahan/septuagint-swete),
whose word-level transcription of the public-domain Swete Septuagint (1930
printing) provides the primary punctuation source for this edition, and to the
[Open Scriptures](https://github.com/openscriptures) and
[OpenGreekAndLatin](https://github.com/OpenGreekAndLatin) communities whose
transcriptions it builds on.
