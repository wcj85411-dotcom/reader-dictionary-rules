# P1 batch: direct original-DOCX evidence coverage

Date: 2026-12-24  
Branch: `shuowen-review`

## Scope

This pass processed all **324 unique entries** in `manual-review-batch-P1.csv` against the three staged original Word files. Each DOCX was indexed across all paragraphs by exact headword-at-paragraph-start matching. For each target and version, the audit recorded paragraph index, paragraph-text SHA-256, red/bold run text, embedded image count, and embedded image SHA-256 values. The full row-level evidence export `p1-original-docx-evidence-324.csv` was generated and checked in this work session; it is supplied as a companion download, but is not yet committed to the repository.

The staged source package SHA256 manifest was checked successfully for all three DOCX files.

## Coverage

| Version | Headwords located | Missing | Paragraphs containing images | Image references | Targets with red/bold runs |
|---|---:|---:|---:|---:|---:|
| Editable | 324/324 | 0 | 125 | 166 | 284 |
| Duanzhu white-text | 318/324 | 6 | 118 | 143 | 280 |
| Notes | 318/324 | 6 | 119 | 160 | 280 |

The same six headwords are absent from both the Duanzhu white-text and Notes versions: `2483 𨤝`, `2765 剝`, `5748 卩`, `3567 朶`, `3067 鼓`, and `3683 槩`. This is a version-coverage discrepancy, not proof by itself that content was deleted or is erroneous.

Across the three versions, the 469 embedded-image references resolve to 437 distinct image payload SHA-256 values. The editable version alone contains image references in 125 of the 324 target paragraphs.

## Source file identities

| File | SHA-256 |
|---|---|
| `A说文解字可编辑版.docx` | `d536723a4b050b7ac99b6f67acc055f2b258f0383eed8cdacae295cfbb3fcf60` |
| `A说文解字_段注自改白文本.docx` | `a52fcb3881105a756ea960a21e6375e3b808868fe982d2b3c8c6718e32f90cec` |
| `A说文解字可编辑版（笔记版）.docx` | `008336f6a2d18a246cef745f448c138fcc939f73e2632fc6f5fe800cc6a4db8e` |

## Important corrections and limits

- This pass establishes document-level evidence coverage and traceable image relationships; it does **not** automatically settle the 324 textual discrepancies.
- An embedded image is not automatically identified as the missing character. It must be visually read in context and compared with the source edition.
- Red/bold formatting is a retrieval cue, not sufficient proof that every marked run is Xu Shen's original text.
- All 324 rows remain pending editorial decision; no source text or glyph was automatically replaced.
- In particular, the previous provisional identification of the image attached to entry 6993 沇 as the character 泲 is **not accepted as a verified conclusion** in this audit. The image relationship is confirmed; its reading remains to be checked against the source page and surrounding structure.

## Next work

Use this indexed 324-entry batch to resolve the image-bearing and layer-conflict cases first, then process the remaining P2/P3 discrepancy queues in larger batches. Preserve the source DOCX files and all existing draft layers unchanged.
