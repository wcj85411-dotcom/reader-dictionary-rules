# P1 expanded evidence queues: 97 insertions and 54 glyph substitutions

Date: 2026-12-24  
Branch: `shuowen-review`

## Expanded batch

The 324-record P1 comparison batch has now been separated into evidence queues for all substantive difference classes:

| Difference class | Records | Current handling |
|---|---:|---|
| Marked-only insertions | 97 | Inserted segments extracted and preliminary function classified |
| Source-only deletions | 33 | Separate evidence queue; pending source/layer verification |
| Same-length character/glyph substitutions | 54 | Paragraph and image evidence queue; 24 have editable-DOCX image references |
| **Total substantive cases** | **184** | Evidence queues prepared; not yet source-adjudicated |

The remaining 134 records are the systematic `從` → `从` normalization group; 4 are punctuation/spacing/retrieval-marker-only differences after normalization.

## 97 marked-only insertions

| Preliminary insertion class | Count |
|---|---:|
| Ancient-script / variant labels (`古文`, `籒文`, etc.) | 27 |
| Radical-series structural headings (`凡…之屬皆从…`) | 27 |
| Short words or glyph additions requiring context | 24 |
| Variant / abbreviated-form explanations | 10 |
| Pronunciation glosses (`讀若`) | 4 |
| Geographic / water-name glosses | 2 |
| Other phrase additions | 3 |
| **Total** | **97** |

43 of these 97 cases have embedded-image references in the editable DOCX evidence. Several groups are likely to involve editorial/structural content rather than ordinary lexical additions. They must be assigned to the correct textual layer before any correction is made.

## 54 same-length substitutions

The queue preserves source/marked strings, wordhead IDs, paragraph positions, image counts and image hashes. 24 of 54 have embedded-image references in the editable DOCX. None is adjudicated solely by similarity score or visual resemblance.

## Evidence integrity

- 97-insertion CSV SHA-256: `2f2e93ffbcc3497ba153840f5937365341cad5d0d44fe9b40608bd7c1d6cff63`
- 54-substitution CSV SHA-256: `c98c5df5e77c8b100257a76a7504b7e2a52c542d63a6441f1e76704ecdfb48a3`
- 33-deletion CSV SHA-256: `987e215a9155c9370c94167227bdc1ed7a0041ce72bd9b4b385fdf0680794e8d`

## Status

This batch substantially expands the evidence preparation, but 184 is a queue size, not a count of completed corrections. No source text was changed. The decisive next stage is direct source-page verification and layer assignment among Xu Shen text, Xu Xuan material, Duan commentary, editorial additions, and extraction artifacts.
