#!/usr/bin/env python3
"""Read-only structural audit for upstream Shuowen JSON records.

The source dataset is cloned by the workflow into a temporary directory.
This script emits aggregate statistics and issue lists only; it does not copy
upstream source records into this repository.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import unicodedata
from pathlib import Path

REQUIRED = {
    "id": int,
    "wordhead": str,
    "explanation": str,
    "volume": str,
    "radical": str,
    "variants": list,
    "duan_notes": list,
    "indexes": list,
}
LIST_STRING_FIELDS = ("components", "indexes")
TEXT_FIELDS = ("wordhead", "explanation", "pronunciation", "pinyin",
               "pinyin_full", "xuan_note", "kai_note", "seal_character")
HTML_RE = re.compile(r"</?[A-Za-z][^>]*>")
REPLACEMENT = "\ufffd"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="upstream repository root")
    ap.add_argument("--out", required=True, help="Markdown report path")
    args = ap.parse_args()

    data_dir = Path(args.source) / "Codes" / "data"
    files = sorted(data_dir.glob("*.json"), key=lambda p: int(p.stem) if p.stem.isdigit() else 10**18)
    errors: list[str] = []
    warnings: list[str] = []
    ids = collections.Counter()
    heads = collections.defaultdict(list)
    volumes = collections.Counter()
    radicals = collections.Counter()
    field_counts = collections.Counter()
    unicode_counts = collections.Counter()
    html_counts = collections.Counter()
    record_count = 0
    variant_count = 0
    note_count = 0
    empty_note_lists = 0
    empty_note_records: list[tuple[str, str, str]] = []
    empty_notes_by_volume = collections.Counter()
    html_samples: list[str] = []
    unicode_samples: list[str] = []
    duplicate_heads: list[tuple[str, list[str]]] = []

    for path in files:
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{path.name}: JSON 解析失败：{type(exc).__name__}: {exc}")
            continue
        if not isinstance(obj, dict):
            errors.append(f"{path.name}: 顶层不是 JSON object")
            continue

        record_count += 1
        for key, typ in REQUIRED.items():
            if key not in obj:
                errors.append(f"{path.name}: 缺少字段 {key}")
            elif not isinstance(obj[key], typ):
                errors.append(f"{path.name}: 字段 {key} 类型错误，期望 {typ.__name__}")

        stem = path.stem
        if stem.isdigit():
            expected = int(stem)
            if obj.get("id") != expected:
                errors.append(f"{path.name}: 文件编号与 id 不一致（id={obj.get('id')}）")
        else:
            warnings.append(f"{path.name}: 文件名不是纯数字")

        rid = obj.get("id")
        if isinstance(rid, int):
            ids[rid] += 1
        head = obj.get("wordhead")
        if isinstance(head, str):
            heads[head].append(path.name)
            if not head:
                warnings.append(f"{path.name}: 字头为空")
        vol = obj.get("volume")
        if isinstance(vol, str):
            volumes[vol] += 1
            if not vol.strip():
                warnings.append(f"{path.name}: volume 卷次为空")
        rad = obj.get("radical")
        if isinstance(rad, str):
            radicals[rad] += 1

        for key in LIST_STRING_FIELDS:
            value = obj.get(key)
            if value is not None and (not isinstance(value, list) or any(not isinstance(x, str) for x in value)):
                errors.append(f"{path.name}: {key} 应为字符串数组")

        variants = obj.get("variants")
        if isinstance(variants, list):
            variant_count += len(variants)
            for i, v in enumerate(variants):
                if not isinstance(v, dict):
                    errors.append(f"{path.name}: variants[{i}] 不是 object")
        notes = obj.get("duan_notes")
        if isinstance(notes, list):
            note_count += len(notes)
            if not notes:
                empty_note_lists += 1
                empty_note_records.append((path.name, str(head or ""), str(vol or "")))
                empty_notes_by_volume[str(vol or "(空卷次)")] += 1
            for i, n in enumerate(notes):
                if not isinstance(n, dict):
                    errors.append(f"{path.name}: duan_notes[{i}] 不是 object")
                elif not isinstance(n.get("explanation", ""), str) or not isinstance(n.get("note", ""), str):
                    errors.append(f"{path.name}: duan_notes[{i}] explanation/note 类型异常")

        for key in TEXT_FIELDS:
            value = obj.get(key)
            if isinstance(value, str):
                if value == "":
                    field_counts[f"empty:{key}"] += 1
                if HTML_RE.search(value):
                    html_counts[key] += 1
                    if len(html_samples) < 20:
                        html_samples.append(f"{path.name} / {key}")
                for ch in value:
                    cat = unicodedata.category(ch)
                    if ch == REPLACEMENT:
                        unicode_counts["U+FFFD replacement"] += 1
                        if len(unicode_samples) < 30:
                            unicode_samples.append(f"{path.name} / {key}: U+FFFD")
                        warnings.append(f"{path.name} / {key}: 含 U+FFFD 替换字符")
                    elif cat in ("Co", "Cs", "Cc") and ch not in "\n\r\t":
                        label = "private-use" if cat == "Co" else ("surrogate" if cat == "Cs" else "control")
                        unicode_counts[label] += 1
                        if len(unicode_samples) < 30:
                            unicode_samples.append(f"{path.name} / {key}: U+{ord(ch):04X} ({label})")
                        warnings.append(f"{path.name} / {key}: 含 U+{ord(ch):04X} {label} 字符")
                    elif ch == "?":
                        unicode_counts["question-mark"] += 1

    for rid, count in ids.items():
        if count > 1:
            errors.append(f"重复 id：{rid}（{count} 条）")
    for head, names in heads.items():
        if len(names) > 1:
            duplicate_heads.append((head, names))
    duplicate_heads.sort(key=lambda x: (-len(x[1]), x[0]))

    numbered = [int(p.stem) for p in files if p.stem.isdigit()]
    missing = []
    if numbered:
        have = set(numbered)
        missing = [n for n in range(min(numbered), max(numbered) + 1) if n not in have]

    report = [
        "# 《说文解字》结构化 JSON 全量自动检查",
        "",
        f"- 检查文件：{len(files):,}",
        f"- 成功解析记录：{record_count:,}",
        f"- 编号范围：{min(numbered) if numbered else '无'}–{max(numbered) if numbered else '无'}",
        f"- 缺失文件编号：{len(missing):,}",
        f"- 异体字记录总数：{variant_count:,}",
        f"- 段注分段总数：{note_count:,}",
        f"- duan_notes 为空的记录：{empty_note_lists:,}",
        f"- 卷次种类：{len(volumes):,}",
        f"- 部首种类：{len(radicals):,}",
        f"- 唯一字头数：{len(heads):,}",
        f"- 重复字头组数：{len(duplicate_heads):,}",
        f"- 结构/解析错误：{len(errors):,}",
        f"- 可疑项/提醒：{len(warnings):,}",
        "",
        "## 卷次分布",
        "",
        "| 卷次 | 记录数 |",
        "|---|---:|",
    ]
    report.extend(f"| {k} | {v} |" for k, v in sorted(volumes.items()))
    report += ["", "## 重复字头（前 100 组；可能是异体、重出或数据设计，需人工判定）", ""]
    report += [f"- {head!r}: {', '.join(names)}" for head, names in duplicate_heads[:100]] or ["- 未发现重复字头。"]
    report += ["", "## 无段注记录分布", ""]
    report += ["| 卷次 | 条数 |", "|---|---:|"]
    report += [f"| {k} | {v} |" for k, v in sorted(empty_notes_by_volume.items())]
    report += ["", "记录清单（前 500 条；完整数量见统计）：", ""]
    report += [f"- {name} / 字头 {head!r} / 卷次 {vol}" for name, head, vol in empty_note_records[:500]] or ["- 未发现无段注记录。"]
    report += ["", "## Unicode / HTML 扫描", ""]
    report += [f"- {k}: {v:,}" for k, v in unicode_counts.most_common()] or ["- 未发现扫描项。"]
    report += ["", "HTML 标签出现字段统计：", ""]
    report += [f"- {k}: {v:,} 条" for k, v in html_counts.items()] or ["- 未发现 HTML 标签。"]
    report += ["", "## 错误（前 500 条）", ""]
    report += [f"- {x}" for x in errors[:500]] or ["- 未发现结构错误。"]
    report += ["", "## 提醒（前 200 条）", ""]
    report += [f"- {x}" for x in warnings[:200]] or ["- 未发现一般提醒。"]
    report += ["", "## Unicode 可疑样例", ""]
    report += [f"- {x}" for x in unicode_samples] or ["- 无样例。"]
    report += ["", "> 本报告仅检查结构和字符层面的异常，不证明训诂内容正确，也不等同于与权威版本完成校勘。", ""]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(report), encoding="utf-8")
    print(f"Wrote {out}; parsed {record_count}/{len(files)} records; errors={len(errors)} warnings={len(warnings)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
