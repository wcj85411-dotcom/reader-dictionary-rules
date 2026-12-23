#!/usr/bin/env python3
"""Crosswalk structured JSON entries to DOCX headings/paragraphs and inventory editorial comments.
Outputs identifiers, hashes, short previews and counts only; never exports full private/editorial notes.
"""
import csv, json, re, sys, zipfile, hashlib, collections
from pathlib import Path
from lxml import etree
from docx import Document

up=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
data=up/"Codes/data"
docs=[
 ("editable","A说文解字可编辑版.docx"),
 ("duanzhu","A说文解字_段注自改白文本.docx"),
 ("notes","A说文解字可编辑版（笔记版）.docx")]
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS={"w":W}
def norm(s):
 return re.sub(r"[\s\u3000·•．。:：、（）()\[\]【】]+","",str(s or "")).replace("部","")
def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
entries=[]
for fp in sorted(data.glob("*.json"),key=lambda p:int(p.stem) if p.stem.isdigit() else 10**12):
 if fp.stem.isdigit():
  o=json.loads(fp.read_text(encoding="utf-8"))
  entries.append({"id":o.get("id"),"wordhead":o.get("wordhead",""),"volume":o.get("volume",""),"radical":o.get("radical",""),"explanation":o.get("explanation","")})
# Parse docs once. Paragraph text and heading context only; comments kept as metadata.
doc_paras={}; comments=[]; comments_anchors=[]
radical_norms={norm(x.get("radical","")) for x in entries if norm(x.get("radical",""))}
for label,filename in docs:
 path=up/filename; doc=Document(str(path)); rows=[]; h1=h2=""
 for i,p in enumerate(doc.paragraphs,1):
  t=p.text or ""; style=p.style.name if p.style else ""
  if style.startswith("Heading 1") and t.strip(): h1=t.strip(); h2=""
  elif style.startswith("Heading 2") and t.strip(): h2=t.strip()
  elif t.strip().endswith("部") and norm(t) in radical_norms:
   # Some radical titles are visually formatted but incorrectly stored as Normal paragraphs.
   h2=t.strip()
  rows.append({"paragraph":i,"heading1":h1,"heading2":h2,"text":t,"text_norm":norm(t),"style":style})
 doc_paras[label]=rows
 if label=="notes":
  with zipfile.ZipFile(path) as z:
   names=set(z.namelist())
   if "word/comments.xml" in names:
    root=etree.fromstring(z.read("word/comments.xml"))
    for c in root.xpath(".//w:comment",namespaces=NS):
     cid=c.get("{%s}id"%W); author=c.get("{%s}author"%W,""); date=c.get("{%s}date"%W,"")
     txt="".join(c.xpath(".//w:t/text()",namespaces=NS))
     comments.append({"comment_id":cid,"author":author,"date":date,"text":txt})
   if "word/document.xml" in names:
    root=etree.fromstring(z.read("word/document.xml"))
    body=root.find(".//{%s}body"%W)
    for pi,p in enumerate(body.xpath("./w:p",namespaces=NS),1):
     ids=[]
     for el in p.xpath(".//w:commentRangeStart | .//w:commentRangeEnd | .//w:commentReference",namespaces=NS):
      v=el.get("{%s}id"%W)
      if v is not None and v not in ids: ids.append(v)
     if ids:
      txt="".join(p.xpath(".//w:t/text()",namespaces=NS))
      comments_anchors.append({"paragraph_xml":pi,"comment_ids":";".join(ids),"text_preview":re.sub(r"\s+"," ",txt)[:100]})
# Build radical buckets by document heading context.
cross=[]
for label,rows in doc_paras.items():
 buckets=collections.defaultdict(list)
 for p in rows:
  key=norm(p["heading2"])
  if key: buckets[key].append(p)
 for e in entries:
  head=norm(e["wordhead"]); rad=norm(e["radical"])
  if not head: continue
  candidates=[]
  # Compare only the same radical heading where possible; allow headings that contain radical label.
  selected=[]
  for hk,ps in buckets.items():
   if rad and (hk==rad or hk.startswith(rad) or rad in hk): selected.extend(ps)
  # Never fall back to the whole document: an absent radical heading is an unmatched case.
  for p in selected:
   textn=p["text_norm"]
   # Require the entry headword at the beginning of a non-heading paragraph.
   # Incidental occurrences elsewhere in commentary are not alignment evidence.
   if head and not p["style"].startswith("Heading") and textn.startswith(head):
    exp=norm(e["explanation"])
    exp_hit=bool(exp and len(exp)>=8 and exp[:min(24,len(exp))] in textn)
    candidates.append((p,exp_hit))
  for p,exp_hit in candidates[:12]:
   cross.append({"doc":label,"id":e["id"],"wordhead":e["wordhead"],"volume":e["volume"],"radical":e["radical"],
    "paragraph":p["paragraph"],"heading1":p["heading1"],"heading2":p["heading2"],
    "wordhead_hit":"literal","explanation_prefix_hit":exp_hit,"paragraph_sha256":sha(p["text"]),
    "paragraph_preview":re.sub(r"\s+"," ",p["text"])[:120]})
with (out/"json-docx-crosswalk.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=list(cross[0]) if cross else ["doc","id","wordhead"]); w.writeheader(); w.writerows(cross)
# Preserve the complete Heading 1/2 inventory, including headings with no strict wordhead match.
heading_rows=[]
for label,rows in doc_paras.items():
 for p in rows:
  if p["style"].startswith("Heading") or (p["text"].strip().endswith("部") and norm(p["text"]) in radical_norms):
   heading_rows.append({"doc":label,"paragraph":p["paragraph"],"style":p["style"],
    "heading_detection":"style" if p["style"].startswith("Heading") else "text_pattern",
    "heading1":p["heading1"],"heading2":p["heading2"],"text":p["text"]})
with (out/"docx-heading-inventory.csv").open("w",encoding="utf-8-sig",newline="") as f:
 fields=["doc","paragraph","style","heading_detection","heading1","heading2","text"]
 w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(heading_rows)
# For unmatched entries, retain a separate low-confidence queue of prefix hits in other radical sections.
unmatched=[]
for label,rows in doc_paras.items():
 matched_ids={x["id"] for x in cross if x["doc"]==label}
 first_char=collections.defaultdict(list)
 for p in rows:
  if not p["style"].startswith("Heading") and p["text_norm"]:
   first_char[p["text_norm"][0]].append(p)
 for e in entries:
  if e["id"] in matched_ids: continue
  head=norm(e["wordhead"]); rad=norm(e["radical"])
  if not head: continue
  hits=[]
  for p in first_char.get(head[0],[]):
   if p["text_norm"].startswith(head):
    hits.append(p)
  same=[p for p in hits if norm(p["heading2"])==rad]
  other=[p for p in hits if norm(p["heading2"])!=rad]
  for p in (same+other)[:5]:
   unmatched.append({"doc":label,"id":e["id"],"wordhead":e["wordhead"],"volume":e["volume"],
    "radical":e["radical"],"candidate_paragraph":p["paragraph"],"candidate_heading2":p["heading2"],
    "candidate_type":"same_radical_prefix_but_not_in_strict_crosswalk" if p in same else "prefix_hit_under_different_heading",
    "preview":re.sub(r"\\s+"," ",p["text"])[:100]})
with (out/"unmatched-review-queue.csv").open("w",encoding="utf-8-sig",newline="") as f:
 fields=["doc","id","wordhead","volume","radical","candidate_paragraph","candidate_heading2","candidate_type","preview"]
 w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(unmatched)
# Comment inventory is metadata-only; do not copy full comment bodies.
with (out/"editorial-comments-inventory.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=["comment_id","author","date","text_length","text_sha256","preview"]); w.writeheader()
 for c in comments:
  w.writerow({"comment_id":c["comment_id"],"author":c["author"],"date":c["date"],"text_length":len(c["text"]),"text_sha256":sha(c["text"]),"preview":re.sub(r"\s+"," ",c["text"])[:100]})
with (out/"editorial-comments-anchors.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=["paragraph_xml","comment_ids","text_preview"]); w.writeheader(); w.writerows(comments_anchors)
# Summary and unmatched counts.
summary={"json_entries":len(entries),"docx_paragraphs":{k:len(v) for k,v in doc_paras.items()},
 "crosswalk_rows":len(cross),"heading_rows":len(heading_rows),"unmatched_review_rows":len(unmatched),"matched_entry_ids_by_doc":{k:len({x["id"] for x in cross if x["doc"]==k}) for k,_ in docs},
 "comment_count":len(comments),"comment_anchor_paragraphs":len(comments_anchors),
 "comment_authors":dict(collections.Counter(c["author"] for c in comments)),
 "comment_anchor_ids":len({i for a in comments_anchors for i in a["comment_ids"].split(";") if i}),
 "limitations":["A match requires the normalized DOCX paragraph to begin with the JSON headword and to fall under a matching radical heading; it remains a candidate alignment, not proof of textual equivalence.",
 "Only up to 12 candidate paragraphs per entry/document are retained.",
 "Comment bodies are not exported; only length, hash, author/date and a short preview are recorded.",
 "DOCX paragraph text excludes drawing-only content and may not represent text boxes or image glyphs."]}
(out/"crosswalk-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
lines=["# JSON—DOCX 交叉对齐与整理者批注索引","",
 f"- JSON 字头记录：{len(entries)}",
 f"- DOCX 段落：{json.dumps(summary['docx_paragraphs'],ensure_ascii=False)}",
 f"- 候选对齐行：{len(cross)}",
 f"- 各版本命中字头数：{json.dumps(summary['matched_entry_ids_by_doc'],ensure_ascii=False)}",
 f"- 笔记版批注：{len(comments)} 条；锚定段落：{len(comments_anchors)}",
 f"- 批注作者统计：{json.dumps(summary['comment_authors'],ensure_ascii=False)}","",
 "## 解释边界","",
 *[f"- {x}" for x in summary["limitations"]],
 "",
 "## 文件",
 "- json-docx-crosswalk.csv：按版本、字头、候选段落给出命中结果及哈希。",
 "- editorial-comments-inventory.csv：批注元数据、短预览和哈希，不导出完整批注正文。",
 "- editorial-comments-anchors.csv：批注锚点所在段落和短预览。",
 "- crosswalk-summary.json：机器统计。",""]
(out/"crosswalk-report.md").write_text("\n".join(lines),encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False))
