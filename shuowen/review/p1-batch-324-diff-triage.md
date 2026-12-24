# P1 324-entry discrepancy triage

Date: 2026-12-24  
Branch: `shuowen-review`  
Input: `p1-original-docx-evidence-324.csv` (324 unique JSON IDs; original-DOCX evidence indexed across three Word versions).

## Batch-level triage

All 324 P1 entries were compared after removing punctuation, whitespace, and the extraction marker `〾`. This is a retrieval/triage normalization only; it does not alter source text or establish a reading against the printed 1890 edition.

| Triage class | Count | Editorial status |
|---|---:|---|
| Punctuation, spacing, or marker only | 4 | Resolved as no lexical difference |
| `從` to `从` only | 134 | Pending global style-policy decision |
| Same-length character/glyph substitution | 54 | Pending source-glyph verification |
| Addition/deletion/length difference | 132 | Pending source and layer verification |
| **Total** | **324** | |

## Four resolved lexical-difference flags

The following entries are identical after the stated normalization; the observed differences are punctuation/spacing/marker presentation only:

- ID 8809 — 𧒘
- ID 2024 — 斁
- ID 521 — 蓻
- ID 2545 — 殬

These are resolved only as **no lexical difference between the compared text strings**. This does not assert that punctuation is final or that the underlying source edition has been independently verified.

## Systematic orthographic pattern

134 entries differ only by `從` versus `从` after normalization. They should be handled as one global editorial-style decision rather than 134 separate textual corrections. No automatic replacement was made.


## Further breakdown of the 132 length-changing entries

A second pass used character-level sequence alignment after the same punctuation/marker normalization:

| Pattern | Count |
|---|---:|
| Marked text has insertions only | 97 |
| Marked text has deletions only | 33 |
| Mixed insertion/deletion/replacement | 2 |
| **Total** | **132** |

Examples requiring special care:
- Deletion candidates: 沇 loses 泲; 𨤝 loses 𠬞; 央 loses 介; 𧇽 loses 𢌿. These are not accepted as errors until source image and text-layer provenance are checked.
- Insertion candidates: 玉/王 add 古文 labels; 示 adds 三𠂹; 眞 adds 八; 弱 adds 𢎥; 籚 adds 語. Such insertions may be restoration, variant-layer material, or editorial additions; they are not automatically valid.
- Mixed cases: 亥 and 酉 include both component substitutions and added formulaic text.

This breakdown narrows the next manual pass to 33 deletion-only cases first, because possible loss of source content is the most consequential class. It does not change any editorial decision.

## Remaining workload

- 54 same-length substitutions require character/glyph evidence.
- 132 length-changing cases require omission/addition review and layer separation.
- All source and marked text are retained in the companion row-level triage CSV; original DOCX evidence fields remain in the original evidence export.

## Companion data

The generated companion file is `p1-batch-324-diff-triage.csv` (324 rows). SHA-256: `daf09b27a52b43893456b88b2643d0c19d3edb2aa3b8934b177f1b0d4e5d22de`.

No source text was overwritten. No glyph was automatically substituted. The 320 remaining entries are not declared complete.
