# 11 — BDAG / LSJ Context-Specific Lexicon Mapping

This document describes how the `BDAGContextSpecific`, `LSJContextSpecific`, and `eStrongContextSpecific` columns were added and populated in the `morphology` table of [`morphologyLXX.sqlite`](../morphologyLXX.sqlite).

---

## 1. Schema, Scope & Design Constraint

- **Database**: [`../morphologyLXX.sqlite`](../morphologyLXX.sqlite) (`morphology` table, **623,693** rows across **54** OT + Deuterocanonical books, **14,175** distinct `Lexeme` values).
- **Columns added** (at the end of `morphology`, columns 30–32 of 32):
  - `BDAGContextSpecific TEXT DEFAULT ""`
  - `LSJContextSpecific TEXT DEFAULT ""`
  - `eStrongContextSpecific TEXT DEFAULT ""`
- **Zero `LexicalEntry` dependency**: The existing `LexicalEntry` column in `morphologyLXX.sqlite` relies on older Strong's mappings and was **never read** during this pipeline. All mappings were derived purely from `Lexeme`, `MorphologyCode`, `Interlinear`, `Translation`, and `Book`/`Chapter`/`Verse`.


---

## 2. Authoritative Mapping Sources

All sources were read from `lexicons/lexicon_mapping_working/`:
1. `BDAG_original.tsv` (`8,256` entries)
2. `LSJ_original.tsv` (`140,969` entries)
3. `000-TBESG - Translators Brief lexicon of Extended Strongs for Greek - STEPBible.org CC BY.txt`

---

## 3. Multi-Stage Candidate Generation Pipeline

For each of the `14,175` distinct `Lexeme` values (with headword expansion on `,`, `/`, optional `(...)`, and numeric disambiguator stripping such as `(2)`):

1. **3-Tier Direct Greek Normalization**:
   - Exact `NFKC` (unifying polytonic oxia/tonos).
   - Lowercase `NFKC`.
   - Diacritic-stripped lowercase (`NFD` drop `Mn` combining marks → `NFC` lowercase).
2. **LXX Pronoun & Suppletive Stem Normalization** (`SPECIAL_LEMMAS`):
   - Maps inflected LXX pronoun lemmas (`μου`, `μοι`, `με`, `ἐμοῦ`, `ἐμοί`, `ἐμέ`, `ἡμεῖς`, `ἡμῶν`, `ἡμῖν`, `ἡμᾶς`, `σοῦ`, `σοί`, `σέ`, `ὑμεῖς`, `ὑμῶν`, `ὑμῖν`, `ὑμᾶς`) to their lexicon headwords (`ἐγώ`, `ἡμεῖς`, `σύ`, `ὑμεῖς`, and TBESG inflected entries where present).
   - Maps suppletive/variant LXX stems (`ἔπω` → `εἶπον`/`λέγω`, `ἀντέπω` → `ἀντεῖπον`/`ἀντιλέγω`, `φάγω` → `ἐσθίω`/`φαγεῖν`, `παρεῖδον` → `παροράω`, `οἴσω` → `φέρω`, `χερούβ` → `χερουβίμ`, `σαβαώθ` → `σαβαώθ`, `ἀλληλούϊα` → `ἀλληλουΐα`, `μεγιστᾶνες` → `μεγιστάν`, `κρεῖσσον` → `κρείσσων`, `ἥττον` → `ἥττων`, `ἑλκύω` → `ἕλκω`, `κρεμάννυμι` → `κρεμάω`, etc.).
3. **Morphological & Orthographic Variants**:
   - Voice alternations: `-ομαι` ↔ `-ω`, `-εομαι` ↔ `-εω`, `-αομαι` ↔ `-αω`, `-οομαι` ↔ `-οω`, `-εμαι`/`-αμαι` ↔ `-ημι`, `-ομαι` ↔ `-ωμι`, `-μαι` ↔ `-ω`.
   - `-υω` ↔ `-υμι`.
   - Nominal/adjectival endings: `-ον`/`-ος`/`-η`/`-α`/`-ης`/`-ες`/`-ους` ↔ `-οος`/`-εος`/`-ος`, `-ως` ↔ `-ος`.
   - Comparatives/superlatives (`-έστερος`/`-έστατος`/`-ότερος`/`-ότατος`/`-ώτερος`/`-ώτατος`).
   - Koine/Attic spelling alternations: `ληψ` ↔ `λημψ`, `γιν` ↔ `γιγν`, `σσ` ↔ `ττ`, `ρσ` ↔ `ρρ`, `ολοθρ` ↔ `ολεθρ`, `πιπλ` ↔ `πιμπλ`, `πιπρ` ↔ `πιμπρ`, `ζ` ↔ `δδ`, `ευρ` ↔ `ηυρ`, and double-consonant normalization (`νν`→`ν`, `λλ`→`λ`, `μμ`→`μ`).
4. **Guarded 1-Edit Fuzzy Matching (`del1` Index)**:
   - Disabled for capitalized proper nouns (`lex[0].isupper()`) and words `< 6` characters to avoid false-positive name collisions.
   - Applied only to lowercase lemmas `>= 6` characters when earlier stages find no match, and verified per row against `Interlinear`/`Translation` token overlap or `MorphologyCode` compatibility.
5. **Cross-Source Bridging**:
   - If `000-TBESG` misses a lemma, `eStrong` candidates are collected from matched `BDAG`/`LSJ` rows.
   - If `BDAG` or `LSJ` misses a lemma, candidates are bridged from resolved `eStrong` entries via `es_to_ids`.

---

## 4. Context-Specific Disambiguation

### `eStrongContextSpecific`
1. **Exact `NFKC` headword match** in `000-TBESG` (e.g., distinguishing `πως` vs. `πῶς`, `τίς` vs. `τις`).
2. **POS / `MorphologyCode` compatibility** between LXX `MorphologyCode` (`N.*`, `V.*`, `A.*`, `RA`, `P`, `C`, `D`, `I`, `X`, `RP`/`RD`/`RR`/`RI`/`RX`) and TBESG `Morph` (`:N`, `:V`, `:A`, `:T`, `PREP`, `CONJ`, `ADV`, `INJ`, `PRT`, pronoun tags).
3. **`Interlinear` + `Translation` token overlap** against TBESG `Gloss` + `Meaning`.
4. **Standard Strong's preference** (`G1`–`G5999` over `G6000+`) when tied.

### `BDAGContextSpecific` & `LSJContextSpecific`
1. **Intersect with resolved `eStrongContextSpecific`** (when non-empty and intersection is non-empty).
2. **Verse reference (`B:` link) match** against `(Book, Chapter, Verse)` (covering OT `1–39` and Deuterocanonical `70–90`).
3. **Non-stub preference** (deprioritizing short cross-reference stubs like `s. `, `v. `, `s.v. `, `〔...〕`).
4. **Exact `NFKC` / exact normalized / loose `Lexeme` match**.
5. **`Interlinear` + `Translation` token overlap** against the lexicon entry's English definition.

---

## 5. Final Verified Coverage (`623,693` rows)

| Column | Single ID (`1`) | Multi-ID (`2+`) | Empty (`0`) | Total Filled | Nulls |
| --- | ---: | ---: | ---: | ---: | ---: |
| `BDAGContextSpecific` | 592,078 | 56 | 31,559 | **592,134 (94.94%)** | 0 |
| `LSJContextSpecific` | 594,547 | 621 | 28,525 | **595,168 (95.43%)** | 0 |
| `eStrongContextSpecific` | 605,820 | 0 | 17,873 | **605,820 (97.13%)** | 0 |

*(Remaining unmapped entries are predominantly LXX-only Hebrew/Aramaic transliterations and proper names absent from `BDAG`, `LSJ`, and `000-TBESG`.)*
