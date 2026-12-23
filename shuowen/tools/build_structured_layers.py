#!/usr/bin/env python3
"""Normalize upstream Shuowen JSON into explicit, loss-aware editorial layers."""
import json, sys, collections
from pathlib import Path

src=Path(sys.argv[1]); out=Path(sys.argv[2])
files=sorted(src.glob("*.json"),key=lambda p:int(p.stem) if p.stem.isdigit() else 10**12)
seen=set(); counts=collections.Counter(); missing=[]; duplicates=[]; records=[]
for path in files:
    if not path.stem.isdigit():
        continue
    obj=json.loads(path.read_text(encoding="utf-8"))
    ident=obj.get("id")
    if ident in seen: duplicates.append(ident)
    seen.add(ident)
    notes=obj.get("duan_notes") or []
    if notes:
        counts["entries_with_duan_notes"]+=1
        layers=[]
        for i,n in enumerate(notes,1):
            layers.append({"sequence":i,"source_text":n.get("explanation",""),"duan_commentary":n.get("note","")})
    else:
        counts["entries_without_duan_notes"]+=1
        layers=[{"sequence":1,"source_text":obj.get("explanation",""),"duan_commentary":""}]
    variants=obj.get("variants") or []
    counts["variant_records"]+=len(variants)
    counts["duan_note_segments"]+=len(notes)
    counts["normalized_text_segments"]+=len(layers)
    if not obj.get("wordhead"): missing.append({"id":ident,"file":path.name,"field":"wordhead"})
    record={
      "id":ident,"source_file":path.name,"wordhead":obj.get("wordhead",""),
      "volume":obj.get("volume",""),"radical":obj.get("radical",""),
      "pronunciation":obj.get("pronunciation",""),"pinyin":obj.get("pinyin",""),
      "pinyin_full":obj.get("pinyin_full",""),"seal_character":obj.get("seal_character",""),
      "components":obj.get("components",[]),"indexes":obj.get("indexes",[]),
      "text_layers":layers,"variants":variants,
      "xuan_note":obj.get("xuan_note",""),"kai_note":obj.get("kai_note",""),
      "export_status":"upstream_marks_new" if not notes else "has_duan_note_segments",
      "legacy_merged_explanation":obj.get("explanation","")
    }
    records.append(record)
out.mkdir(parents=True,exist_ok=True)
with (out/"shuowen-layered.jsonl").open("w",encoding="utf-8") as f:
    for r in records: f.write(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n")
summary={"source_json_files":len(records),"unique_ids":len(seen),"duplicate_ids":duplicates,
         "missing_required_fields":missing,"counts":dict(counts),
         "volume_counts":dict(collections.Counter(r["volume"] for r in records)),
         "radical_count":len(set(r["radical"] for r in records))}
(out/"shuowen-layered-validation.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
lines=["# 结构化分层数据验证报告","","本次只从上游 JSON 结构化数据生成中间文件，不读取或复制 DOCX 字体/图片。","",
       f"- JSON 文件记录数：{summary['source_json_files']}",
       f"- 唯一 ID 数：{summary['unique_ids']}",
       f"- 重复 ID：{len(duplicates)}",
       f"- 缺失字头字段：{len(missing)}",
       f"- 有段注分段记录：{counts['entries_with_duan_notes']}",
       f"- 无段注分段记录：{counts['entries_without_duan_notes']}",
       f"- 段玉裁注文分段数：{counts['duan_note_segments']}",
       f"- 规范化正文片段数（含无段注记录的正文）：{counts['normalized_text_segments']}",
       f"- 异体记录数：{counts['variant_records']}","",
       "## 分层规则","",
       "1. 每条 duan_notes[].explanation 单独存为 source_text（许书原文层）。",
       "2. 对应 duan_notes[].note 单独存为 duan_commentary（段玉裁注文层）。",
       "3. duan_notes 为空时，使用 words.explanation 作为 source_text；export_status 仅记录上游导出程序的“新”标记，不将其提升为已独立校勘确认的结论。",
       "4. variants、xuan_note、kai_note 独立保留，不并入正文。",
       "5. legacy_merged_explanation 仅作追溯字段，不用于再次显示，以免重复正文。",
       "6. 整理者 Word 按语、批注、颜色系联和字体图片不进入本数据层，须在后续独立附录层处理。","",
       "## 验证结果","",
       "完整记录保存在 shuowen-layered.jsonl；本报告与 validation JSON 一同作为工作流 artifact。"]
(out/"shuowen-layered-validation.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False))
