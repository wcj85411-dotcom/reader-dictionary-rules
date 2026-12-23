# All-XML media relationship audit — run 1

## Scope and status

This report records the exact 15 media files left unreferenced after the existing body-image and non-body a:blip scan. An expanded audit script has been added at shuowen/tools/audit_all_xml_media_relationships.py and wired into .github/workflows/shuowen-image-crosswalk.yml. The expanded workflow has not yet produced a verified run artifact, so the 15 files remain provisionally unreferenced, not confirmed orphaned.

## Exact inventory from the previous crosswalk artifact

| Version | SVG files | WDP files | Total |
|---|---:|---:|---:|
| Editable | 7 | 1 | 8 |
| Notes | 6 | 1 | 7 |
| Total | 13 | 2 | 15 |

### Editable package

| Media path | SHA-256 |
|---|---|
| word/media/image51.svg | 7b846f028f9e9d0f5c63fb454ea81805305653931115b85ce7680687fb62bc83 |
| word/media/image98.svg | ebf41743054dc006ddb24474b20bb220e429ccb2cd7ea8cf96cafe553b8d6768 |
| word/media/image181.svg | 5a378ecf4d25587ae9475cbd5d9ccad40e607dc22cedb1a3810dd01e5f7ef4db |
| word/media/image242.svg | 9800c2418aa3b9f9dba39cecafa852875ff718d67ffe8507aba19cf1c86a0abc |
| word/media/image244.svg | 5002a2d7e90439ad462ab066074d964fa228b5afd6374a0ddffe51796ccdc4b2 |
| word/media/image249.svg | 4cec67142a1f7c02e75f85e3a08d18d6ff47108156ef79314c8257afd55c2fd6 |
| word/media/image273.svg | 15602e58a07c606b9dd64ef6a9bc010e073905e50d2a43491095dfe3cb50782b |
| word/media/hdphoto1.wdp | 8182fd9f18d263c9623897e8775d7949f88e814030402cf60a8dabdc6e0dab10 |

### Notes package

| Media path | SHA-256 |
|---|---|
| word/media/image50.svg | 7b846f028f9e9d0f5c63fb454ea81805305653931115b85ce7680687fb62bc83 |
| word/media/image100.svg | ebf41743054dc006ddb24474b20bb220e429ccb2cd7ea8cf96cafe553b8d6768 |
| word/media/image185.svg | 5a378ecf4d25587ae9475cbd5d9ccad40e607dc22cedb1a3810dd01e5f7ef4db |
| word/media/image245.svg | 9800c2418aa3b9f9dba39cecafa852875ff718d67ffe8507aba19cf1c86a0abc |
| word/media/image247.svg | 5002a2d7e90439ad462ab066074d964fa228b5afd6374a0ddffe51796ccdc4b2 |
| word/media/image277.svg | 15602e58a07c606b9dd64ef6a9bc010e073905e50d2a43491095dfe3cb50782b |
| word/media/hdphoto1.wdp | 0965f1765f9d55a9d36cf7a9432edbc80b73a00474cb7c0247fd195840d0ada7 |

## Evidence and interpretation

- Six SVG byte hashes match exactly between the editable and notes packages; one SVG exists only in the editable package.
- The WDP files have different hashes and must be treated as distinct resources.
- The prior scan searched DrawingML a:blip references in the main document and non-body XML parts. It did not exhaustively inspect every relationship-bearing XML attribute.
- The 15 files are therefore not yet confirmed orphaned. The expanded audit scans r:id, r:embed, and r:link attributes across all XML parts, including main document, VML, text boxes and AlternateContent.
- No source media is deleted. Until the expanded audit returns, these resources are excluded from any EPUB build decision.

## Next action

Run the expanded workflow, inspect its CSV/JSON output for all 15 paths, then classify any still-unreferenced assets by format and visual content. Only after that should the PUA glyph evidence chain continue.