# P1 upstream JSON layer verification: 30 insertion cases

Date: 2026-12-24  
Upstream repository: `shuowenjiezi/shuowen`  
Upstream branch: `master`  
Pinned upstream commit: `6553a350763ce4feca2c5d1cc2cad7e594dc2975`

## Result

Compared 30 selected P1 marked-only insertion cases directly with their upstream `data/{id}.json` records, inspecting `explanation`, `variants`, `xuan_note`, `kai_note`, and Duan-note structure.

### A. Ancient-form labels belong to the variant layer: 10/10 verified

| ID | Headword | Upstream variant evidence |
|---:|---|---|
| 81 | 玉 | 𤣪 — 古文玉 |
| 3296 | 矦 | 𥎦 — 古文矦 |
| 78 | 王 | 𠙻 — 古文王 |
| 6477 | 光 | 𤎫、炗 — 古文 |
| 6105 | 豫 | 𢄮 — 古文 |
| 5986 | 碣 | 𡂶 — 古文 |
| 3356 | 夏 | 𨂮 — 古文夏 |
| 8473 | 糸 | 𢆯 — 古文糸 |
| 2722 | 肎 | 𠕔 — 古文肎 |
| 6677 | 悳 | 㥁 — 古文 |

**Layer decision:** these are not ordinary additions to the main `explanation`. They are variant records in the upstream schema. The final EPUB should preserve them as structured variant entries and not concatenate their labels into Xu Shen's main explanation. This resolves the layer classification for these ten cases, while the exact seal-glyph rendering still requires separate font/image validation.

### B. Radical-series formulae are present in upstream main explanations: 20/20 verified

| ID | Headword | Formula present in upstream `explanation` |
|---:|---|---|
| 4347 | 鼎 | 凡鼎之屬皆从鼎 |
| 7440 | 𡿨 | 凡𡿨之屬皆从𡿨 |
| 5748 | 卩 | 凡卪之屬皆从卪 |
| 6047 | 豕 | 凡豕之屬皆从豕 |
| 5400 | 尺 | 凡尺之屬皆从尺 |
| 9715 | 壬 | 凡壬之屬皆从壬 |
| 4663 | 㝱 | 凡㝱之屬皆从㝱 |
| 8436 | 弓 | 凡弓之屬皆从弓 |
| 9213 | 金 | 凡金之屬皆从金 |
| 4903 | 巿 | 凡巿之屬皆从巿 |
| 3307 | 冂 | 凡冂之屬皆从冂 |
| 4353 | 禾 | 凡禾之屬皆从禾 |
| 8741 | 虫 | 凡虫之屬皆从虫 |
| 3325 | 㐭 | 凡㐭之屬皆从㐭 |
| 9717 | 子 | 凡子之屬皆从子 |
| 3020 | 巫 | 凡巫之屬皆从巫 |
| 3331 | 來 | 凡來之屬皆从來 |
| 1731 | 音 | 凡音之屬皆从音 |
| 3184 | 鬯 | 凡鬯之屬皆从鬯 |
| 9716 | 癸 | 凡癸之屬皆从癸 |

**Layer decision:** these formulae are part of the upstream main `explanation` field, not merely editorial headings. Where the current comparison's structured source string omits them but the marked string includes them, the evidence points to an incomplete source-text extraction/transfer or an upstream-version mismatch. They should be restored to the main explanation only after checking the exact pinned source revision and the corresponding source edition; they must not be discarded as editorial headings.

## Important distinction

These 30 checks establish schema-layer provenance in the upstream JSON, not final textual authority against a printed Song/Ming edition. The upstream repository itself is a searchable transcription dataset, not a substitute for independent source-page collation. No production text was modified in this audit.

## Reproducibility

The pinned upstream commit is recorded above. Example direct records:

- `https://github.com/shuowenjiezi/shuowen/blob/6553a350763ce4feca2c5d1cc2cad7e594dc2975/data/81.json`
- `https://github.com/shuowenjiezi/shuowen/blob/6553a350763ce4feca2c5d1cc2cad7e594dc2975/data/4347.json`
- `https://github.com/shuowenjiezi/shuowen/blob/6553a350763ce4feca2c5d1cc2cad7e594dc2975/data/9716.json`

## Remaining insertion queue

The remaining 67 insertion cases in the P1 queue have not been individually compared against upstream JSON in this pass. The 30 completed checks are direct field-level source comparisons, not a completion claim for the whole 97-case queue.
