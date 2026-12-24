# P1 three-version DOCX cross-check: insertion and glyph queues

Date: 2026-12-24  
Branch: `shuowen-review`

## Scope

Cross-checked all 97 marked-only insertion records and all 54 same-length glyph/character substitution records against the paragraph-level evidence extracted from the three original Word files. The check joins by JSON entry ID and retains paragraph text, paragraph index, red/bold runs, image references and the original source/marked strings in local companion CSVs.

## 97 insertion cases

| Version | Paragraph evidence available | Inserted segment found as literal substring |
|---|---:|---:|
| Editable version | 97/97 | 63/97 |
| Duanzhu self-edited white-text version | 95/97 | 58/97 |
| Notes version | 95/97 | 59/97 |

Across the editable version, 43/97 records have one or more embedded images (64 image instances in total). Exact inserted strings were not found in extracted red/bold runs for any of the three versions. This does not mean the additions are absent: paragraph-level text extraction, image-only glyphs, structural layout and text-layer differences can prevent literal matching.

The 97 insertions include 27 radical-series headings, 29 records containing ancient-script/variant labels, 4 pronunciation glosses, 11 variant/omission forms, 2 geographic glosses and other short additions. These signature groups overlap and must not be summed as mutually exclusive categories.

## 54 glyph substitution cases

| Version | Paragraph evidence available |
|---|---:|
| Editable version | 54/54 |
| Duanzhu self-edited white-text version | 53/54 |
| Notes version | 53/54 |

The editable version has 27 embedded-image instances across 24 records. This confirms a useful image locator for 24 cases, not a reading of the glyphs. No reading was accepted solely from image appearance.

## Key implications

1. A marked-only addition can be present in the structured marked string but absent from literal paragraph text; this is a layer/extraction issue to resolve, not proof of omission.
2. The inserted segments do not appear in the extracted red/bold runs, so red/bold styling is not a useful positive detector for these insertions.
3. Cross-version paragraph coverage is high but not complete: two insertion records and one glyph-substitution record lack a matched paragraph in each of the latter two versions.
4. The image evidence is a locator only. It cannot independently identify a character or establish whether it belongs to Xu Shen's text, Xu Xuan material, Duan commentary or editorial annotation.

## Companion files

- `p1-97-insertion-docx-crosscheck.csv` — 97 records joined to all three Word paragraph records, including full paragraph text, red/bold runs and image fields. SHA-256: `7232240391f95e9c50e0a24d685ce3bc9193c2da9c2420fb10eaf7c662a3c2a3`.
- `p1-54-glyph-docx-crosscheck.csv` — 54 records joined to all three Word paragraph records. SHA-256: `6b25f6dd2aee9e1f5bb0b9d2b057b9beb8cc46fb27c4bb6e1772f980584b646e`.

## Editorial status

No text was changed and no case was marked as finally corrected. The next step is to resolve the high-value source-page readings and distinguish structural headings/ancient-form labels from the main text layer.
