#!/usr/bin/env python3
"""Compare JSON source-text layer against explicitly marked vermilion-bold runs in editable DOCX.
Only hashes, lengths, similarity scores and IDs are exported; no full source text is redistributed.
"""
import collections,csv,difflib,hashlib,json,re,sys
from pathlib import Path
from docx import Document
src=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
Wdoc=src/"A说文解字可编辑版.docx"; data=src/"Codes/data"
def norm(s):
 s=str(s or "")
 s=re.sub(r"[\s\u3000，。；：、！？「」『』（）()《》〈〉【】\[\]“”‘’—…·]", "", s)
 return s.replace("部", "")
def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
entries=[]
for fp in sorted(data.glob("*.json"),key=lambda p:int(p.stem) if p.stem.isdigit() else 10**12):
 if fp.stem.isdigit():
  o=json.loads(fp.read_text(encoding="utf-8"))
  notes=o.get("duan_notes") or []
  src_text="".join(n.get("explanation","") for n in notes) if notes else o.get("explanation","")
  entries.append({"id":o.get("id"),"wordhead":o.get("wordhead",""),"volume":o.get("volume",""),
   "radical":o.get("radical",""),"source_text":src_text})
radicals={norm(e["radical"]) for e in entries if norm(e["radical"])}
doc=Document(str(Wdoc)); paragraphs=[]; h1=h2=""
for i,p in enumerate(doc.paragraphs,1):
 text=p.text or ""; style=p.style.name if p.style else ""
 if style.startswith("Heading 1") and text.strip(): h1=text.strip(); h2=""
 elif style.startswith("Heading 2") and text.strip(): h2=text.strip()
 elif text.strip().endswith("部") and norm(text) in radicals: h2=text.strip()
 # collect marked runs; color and bold are observed direct run properties only
 verm=[]; other_colors=collections.Counter(); run_text=[]
 for r in p.runs:
  t=r.text or ""
  if not t: continue
  c=str(r.font.color.rgb).upper() if r.font.color and r.font.color.rgb else ""
  b=r.bold
  if c: other_colors[c]+=len(t)
  if c=="660000" and b is True: verm.append(t)
  run_text.append((t,c,b,r.italic))
 paragraphs.append({"paragraph":i,"heading1":h1,"heading2":h2,"style":style,"text":text,
  "text_norm":norm(text),"vermilion_bold":"".join(verm),"other_colors":dict(other_colors),
  "runs":run_text})
# Match only by exact wordhead prefix within the expected radical heading; retain ambiguous IDs separately.
by_id=collections.defaultdict(list)
paragraphs_by_radical=collections.defaultdict(list)
for p in paragraphs:
 paragraphs_by_radical[norm(p["heading2"])].append(p)
for e in entries:
 head=norm(e["wordhead"]); rad=norm(e["radical"])
 if not head: continue
 for p in paragraphs_by_radical.get(rad,[]):
  if not p["style"].startswith("Heading") and p["text_norm"].startswith(head):
   by_id[e["id"]].append((e,p))
rows=[]; statuses=collections.Counter(); color_counts=collections.Counter()
for e in entries:
 candidates=by_id.get(e["id"],[])
 if len(candidates)!=1:
  status="unmatched" if not candidates else "ambiguous"
  statuses[status]+=1
  rows.append({"id":e["id"],"wordhead":e["wordhead"],"volume":e["volume"],"radical":e["radical"],
   "paragraph":"","candidate_count":len(candidates),"json_source_chars":len(e["source_text"]),
   "word_source_chars":0,"similarity":"","json_source_sha256":sha(e["source_text"]),
   "word_source_sha256":"","status":status})
  continue
 _,p=candidates[0]
 a=norm(e["source_text"]); b=norm(p["vermilion_bold"])
 if not a and not b: ratio=1.0
 elif a==b: ratio=1.0
 elif a in b or b in a: ratio=min(len(a),len(b))/max(len(a),len(b))
 else: ratio=difflib.SequenceMatcher(None,a,b).ratio()
 if not b: status="no_vermilion_bold_run"
 elif not a: status="no_json_source_text"
 elif ratio>=0.90: status="high_similarity"
 elif ratio>=0.70: status="substantial_similarity"
 elif ratio>=0.40: status="partial_similarity"
 else: status="low_similarity"
 statuses[status]+=1
 for t,c,bo,it in p["runs"]:
  if c: color_counts[c]+=len(t)
 rows.append({"id":e["id"],"wordhead":e["wordhead"],"volume":e["volume"],"radical":e["radical"],
  "paragraph":p["paragraph"],"candidate_count":1,"json_source_chars":len(e["source_text"]),
  "word_source_chars":len(p["vermilion_bold"]),"similarity":round(ratio,4),
  "json_source_sha256":sha(e["source_text"]),"word_source_sha256":sha(p["vermilion_bold"]),
  "status":status})
fields=list(rows[0])
with (out/"json-vs-word-source-layer.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
summary={"json_entries":len(entries),"word_paragraphs":len(paragraphs),"unique_candidate_ids":sum(len(v)==1 for v in by_id.values()),
 "ambiguous_ids":sum(len(v)>1 for v in by_id.values()),"unmatched_ids":sum(len(v)==0 for v in by_id.values()),
 "statuses":dict(statuses),"observed_direct_run_color_char_counts":dict(color_counts),
 "method":["JSON source layer is concatenated from duan_notes[].explanation; records without duan_notes use explanation.",
 "Word source text is extracted only from direct runs whose explicit color is #660000 and explicit bold property is true, following the upstream README's description of vermilion-bold source text.",
 "Comparison removes whitespace and common punctuation, then uses character sequence similarity. Scores are screening signals, not scholarly verification.",
 "Inherited styles, theme colors, images, PUA glyphs, and text outside ordinary paragraph runs are not resolved by this pass."]}
(out/"source-layer-comparison-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
lines=["# JSON 原文层与可编辑版朱红粗体 run 对照","",f"- JSON 字头记录：{len(entries)}",
 f"- Word 段落：{len(paragraphs)}",f"- 唯一候选匹配字头：{summary['unique_candidate_ids']}",
 f"- 多候选：{summary['ambiguous_ids']}；未匹配：{summary['unmatched_ids']}",
 f"- 对照分类：{json.dumps(dict(statuses),ensure_ascii=False)}","",
 "## 方法边界","",*[f"- {x}" for x in summary["method"]],"",
 "完整逐字头指标见 artifact 中的 `json-vs-word-source-layer.csv`。不输出 Word 或 JSON 的完整正文。",""]
(out/"source-layer-comparison-report.md").write_text("\n".join(lines),encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False))
