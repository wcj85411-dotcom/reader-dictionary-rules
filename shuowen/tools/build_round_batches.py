#!/usr/bin/env python3
"""Create auditable, ID-scoped recovery batches from the pinned full-book layers."""
import collections
import hashlib
import json
import sys
from pathlib import Path

source = Path(sys.argv[1])
out = Path(sys.argv[2])
upstream_sha = sys.argv[3]
ranges = [
    (11, 2950, 3932),
    (12, 8848, 9833),
]
rows = []
seen_all = set()
with source.open(encoding="utf-8") as f:
    for line_no, line in enumerate(f, 1):
        if not line.strip():
            continue
        obj = json.loads(line)
        ident = int(obj["id"])
        if ident in seen_all:
            raise SystemExit(f"duplicate ID in full layer source: {ident} at line {line_no}")
        seen_all.add(ident)
        rows.append(obj)

if len(rows) != 9833 or seen_all != set(range(1, 9834)):
    missing = sorted(set(range(1, 9834)) - seen_all)
    extra = sorted(seen_all - set(range(1, 9834)))
    raise SystemExit(f"full source coverage invalid: rows={len(rows)}, missing={missing[:20]}, extra={extra[:20]}")

out.mkdir(parents=True, exist_ok=True)
manifest = {
    "upstream_commit": upstream_sha,
    "input_file": source.name,
    "input_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
    "full_source_records": len(rows),
    "batches": [],
}
for round_no, start, end in ranges:
    selected = [r for r in rows if start <= int(r["id"]) <= end]
    ids = [int(r["id"]) for r in selected]
    expected = end - start + 1
    if len(selected) != expected or len(set(ids)) != expected or set(ids) != set(range(start, end + 1)):
        raise SystemExit(f"round {round_no} coverage invalid: expected={expected}, actual={len(selected)}, unique={len(set(ids))}")
    selected.sort(key=lambda r: int(r["id"]))
    batch_name = f"shuowen-round{round_no}-batch-{start:04d}-{end:04d}.jsonl"
    batch_path = out / batch_name
    with batch_path.open("w", encoding="utf-8", newline="\n") as f:
        for record in selected:
            f.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    layer_counts = collections.Counter()
    variant_count = 0
    pua_counts = collections.Counter()
    records_with_pua = 0
    for record in selected:
        layer_counts["source_text_segments"] += sum(bool(x.get("source_text")) for x in record.get("text_layers", []))
        layer_counts["duan_commentary_segments"] += sum(bool(x.get("duan_commentary")) for x in record.get("text_layers", []))
        layer_counts["text_layer_records"] += len(record.get("text_layers", []))
        variant_count += len(record.get("variants", []))
        serialized = json.dumps(record, ensure_ascii=False)
        found = [ch for ch in serialized if 0xE000 <= ord(ch) <= 0xF8FF or 0xF0000 <= ord(ch) <= 0xFFFFD or 0x100000 <= ord(ch) <= 0x10FFFD]
        if found:
            records_with_pua += 1
            pua_counts.update(f"U+{ord(ch):04X}" for ch in found)
    digest = hashlib.sha256(batch_path.read_bytes()).hexdigest()
    report = {
        "round": round_no,
        "id_start": start,
        "id_end": end,
        "expected_records": expected,
        "actual_records": len(selected),
        "unique_ids": len(set(ids)),
        "missing_ids": [],
        "duplicate_ids": [],
        "upstream_commit": upstream_sha,
        "source_layer_file": source.name,
        "source_layer_sha256": manifest["input_sha256"],
        "batch_file": batch_name,
        "batch_sha256": digest,
        "text_layer_counts": dict(layer_counts),
        "variant_records": variant_count,
        "records_with_private_use_characters": records_with_pua,
        "private_use_character_counts": dict(sorted(pua_counts.items())),
        "xuan_note_records": sum(bool(r.get("xuan_note")) for r in selected),
        "kai_note_records": sum(bool(r.get("kai_note")) for r in selected),
        "academic_adjudications": 0,
        "source_mutations": 0,
        "validation": "passed",
        "scope_note": "Structural recovery from the pinned upstream JSON-derived layer file; not an academic collation or adjudication."
    }
    report_path = out / f"shuowen-round{round_no}-batch-{start:04d}-{end:04d}-report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = [
        f"# 《说文解字》第{round_no}轮批次恢复报告",
        "",
        f"- ID范围：{start}–{end}",
        f"- 应有/实有记录：{expected}/{len(selected)}",
        f"- 唯一ID：{len(set(ids))}",
        f"- 上游固定版本：{upstream_sha}",
        f"- 完整分层源文件SHA256：{manifest['input_sha256']}",
        f"- 本批次JSONL：{batch_name}",
        f"- 本批次SHA256：{digest}",
        f"- 正文片段：{layer_counts['source_text_segments']}",
        f"- 段注片段：{layer_counts['duan_commentary_segments']}",
        f"- 异体记录：{variant_count}",
        f"- 含PUA记录：{records_with_pua}",
        f"- PUA字符统计：{json.dumps(dict(sorted(pua_counts.items())), ensure_ascii=False)}",
        f"- 徐铉按语记录：{report['xuan_note_records']}",
        f"- 徐鍇说解记录：{report['kai_note_records']}",
        "- 自动学术裁定：0",
        "- 正文改写：0",
        "- 结构验证：通过",
        "",
        "本报告证明指定ID范围的数据切分、记录完整性和哈希校验通过；不代表完成原始Word证据核查或学术校勘。",
    ]
    (out / f"shuowen-round{round_no}-batch-{start:04d}-{end:04d}-report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    manifest["batches"].append(report)

(out / "round-batch-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(manifest, ensure_ascii=False))
