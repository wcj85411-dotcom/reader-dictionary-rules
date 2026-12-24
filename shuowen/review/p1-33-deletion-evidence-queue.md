# P1 deletion-only batch: 33-entry evidence queue

Date: 2026-12-24  
Branch: `shuowen-review`

## Scope and method

Reprocessed the 324-entry P1 comparison queue using character-level SequenceMatcher alignment after excluding punctuation, whitespace, and the retrieval marker `〾`. Exactly 33 records contain source-only deletion operations (no insertions or replacements in the normalized comparison).

For every record, the companion CSV preserves the source and marked strings, exact removed sequence, paragraph index and SHA-256, red/bold text locator, embedded-image count and image hashes for the editable DOCX, and corresponding version locators where available.

## Triage

| Preliminary class | Count |
|---|---:|
| Content or glyph candidates | 14 |
| Bracketed variant or placeholder candidates | 7 |
| Punctuation or editorial annotation | 7 |
| Needs contextual review | 5 |
| **Total** | **33** |

These are retrieval classes, not accepted editorial decisions. All 33 remain pending source-page and layer verification.

## Highest-priority potential content/glyph omissions

- 6993 沇: source string contains `泲`; marked string omits it. The editable paragraph has two embedded images. Image reading and exact anchoring remain unverified.
- 2483 𨤝: source string contains `𠬞`; marked string omits it. Editable paragraph has two images; the Duanzhu and Notes versions do not contain a matched paragraph for this headword.
- 3310 央: source contains `介`; marked string omits it. The Duan annotation itself discusses the phrase `从介在冂之内`, so text-layer provenance must be resolved before correction.
- 3101 𧇽: source contains `𢌿`; marked extraction has an empty position around the structural description. Four editable images are attached; do not infer that the glyph is `𢌿` without reading the image in context.
- 3085 𢍪: source contains `𠬞`; marked string omits it. The relevant explanation concerns the structure of the ritual vessel glyph.
- 238 𡴆: source contains `蕈` in a parenthetical gloss; marked string omits it. The paragraph and images need layer review.
- 8906 𧍸: source repeats `𠂂` in two structural positions; marked extraction omits both, and the paragraph has four images.

## Likely non-lexical or editorial-layer candidates

Examples include `逗`/`句` punctuation labels, `重三`/`重四` repetition markers, parenthetical phonetic/variant notation such as `(𢎘)`, and bracketed appearance annotation `｛皃｝`. These should not be treated as missing Xu Shen wording without evidence of their function in the source edition.

## Limitations

- The JSON structured text and Word drafts are not substitutes for direct comparison with the printed source edition.
- Red/bold run text is a locator, not a definitive layer label.
- Image count and SHA-256 prove the presence and identity of image payloads, not their semantic reading.
- No text was changed. All 33 editorial decisions remain pending.

Companion CSV: `p1-33-deletion-evidence-queue.csv`  
CSV SHA-256: `987e215a9155c9370c94167227bdc1ed7a0041ce72bd9b4b385fdf0680794e8d`.
