#!/usr/bin/env python3
"""Recover strict radical misses across three DOCX versions; export metadata, not source prose."""
import collections,csv,hashlib,json,re,sys
from pathlib import Path
from docx import Document
up,out,alias_path=Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3])
out.mkdir(parents=True,exist_ok=True)
docs=[("editable","A说文解字可编辑版.docx"),("duanzhu","A说文解字_段注自改白文本.docx"),("notes","A说文解字可编辑版（笔记版）.docx")]
ranges=((0xE000,0xF8FF),(0xF0000,0xFFFFD),(0x100000,0x10FFFD))
def norm(s):
 s=str(s or "")
 s=re.sub(r"[\s\u3000·•．。:：、（）()\[\]【】「」『』“”‘’《》〈〉，；！？—…]+","",s)
 return s.replace("部","")
def sha(s):return hashlib.sha256(s.encode("utf-8")).hexdigest()
def pua(s):return sorted({f"U+{ord(c):04X}" for c in s if any(a<=ord(c)<=b for a,b in ranges)})
def chain(st):
 seen=set()
 while st is not None and getattr(st,"style_id",None) not in seen:
  seen.add(getattr(st,"style_id",None));yield st;st=getattr(st,"base_style",None)
def rgb(f):
 try:
  c=f.color
  if c and c.rgb:return str(c.rgb).upper()
  if c and c.theme_color:return "THEME:"+str(c.theme_color)
 except Exception:pass
 return ""
def evidence(r,p):
 c=rgb(r.font);b=r.bold;cs="direct" if c else "";bs="direct" if b is not None else ""
 if r.style:
  for s in chain(r.style):
   if not c and rgb(s.font):c=rgb(s.font);cs="character-style:"+s.name
   if b is None and s.font.bold is not None:b=s.font.bold;bs="character-style:"+s.name
 for s in chain(p.style):
  if not c and rgb(s.font):c=rgb(s.font);cs="paragraph-style:"+s.name
  if b is None and s.font.bold is not None:b=s.font.bold;bs="paragraph-style:"+s.name
 return c,b,cs,bs
entries=[]
for fp in sorted((up/"Codes/data").glob("*.json"),key=lambda p:int(p.stem) if p.stem.isdigit() else 10**12):
 if fp.stem.isdigit():
  o=json.loads(fp.read_text(encoding="utf-8"))
  entries.append({"id":str(o.get("id",fp.stem)),"head":str(o.get("wordhead","")),"rad":str(o.get("radical",""))})
alias=json.loads(alias_path.read_text(encoding="utf-8")).get("aliases",[])
by_alias=collections.defaultdict(list)
for a in alias:by_alias[norm(a["canonical_radical"])].append(a)
rads={norm(e["rad"]) for e in entries}; alias_heads={norm(a["word_heading"]) for a in alias}
parsed={};heading_rows=[]
for label,filename in docs:
 d=Document(str(up/filename)); heading="";rows=[]
 for i,p in enumerate(d.paragraphs,1):
  t=p.text or "";style=p.style.name if p.style else ""
  h2=style.startswith("Heading 2") or (t.strip().endswith("部") and norm(t) in rads|alias_heads)
  if style.startswith("Heading 1"):heading=""
  if h2 and t.strip():
   heading=t.strip();heading_rows.append({"doc":label,"paragraph":i,"heading":heading,"style":style});continue
  if not t.strip():continue
  colors=collections.Counter();formats=collections.Counter();boldchars=0;marked=[]
  for r in p.runs:
   if not r.text:continue
   c,b,cs,bs=evidence(r,p)
   if c:colors[c]+=len(r.text)
   if b is True:boldchars+=len(r.text)
   if c=="660000" and b is True:marked.append(r.text)
   formats[(cs or "none",bs or "none")]+=len(r.text)
  xml=p._p;draw=len(xml.xpath(".//w:drawing"))+len(xml.xpath(".//w:pict"));obj=len(xml.xpath(".//w:object"))
  rows.append({"para":i,"heading":heading,"hn":norm(heading),"text":t,"tn":norm(t),"style":style,"colors":colors,"formats":formats,"bold":boldchars,"marked":"".join(marked),"draw":draw,"obj":obj,"pua":pua(t)})
 parsed[label]=rows
# Reproduce strict editable exact-radical prefix lookup, then search all headings and all versions.
queue=[];candidates=[];relcounts=collections.Counter()
from bisect import bisect_left
prefix_index={}
for lb,rows in parsed.items():
 prefix_index[lb]=sorted((p["tn"],p["para"],p) for p in rows if p["tn"])
def prefix_hits(label,prefix):
 index=prefix_index[label]
 pos=bisect_left(index,(prefix,0))
 while pos<len(index):
  text_value,_,paragraph=index[pos]
  if not text_value.startswith(prefix):break
  yield paragraph
  pos+=1
for e in entries:
 h,r=norm(e["head"]),norm(e["rad"])
 if not h:continue
 strict=any((p["hn"]==r or p["hn"].startswith(r) or r in p["hn"]) and not p["style"].startswith("Heading") for p in prefix_hits("editable",h))
 if strict:continue
 found=[]
 for label,_ in docs:
  for p in prefix_hits(label,h):
   a=next((x for x in by_alias.get(r,[]) if norm(x["word_heading"])==p["hn"]),None)
   relation="same_radical_heading" if (p["hn"]==r or p["hn"].startswith(r) or r in p["hn"]) else "alias_candidate" if a else "different_heading_unclassified"
   marked=p["marked"]
   item={"json_id":e["id"],"wordhead":e["head"],"json_radical":e["rad"],"doc_version":label,"word_heading":p["heading"],"word_paragraph":p["para"],"relation":relation,"alias_type":a.get("alias_type","") if a else "","alias_review_status":a.get("review_status","") if a else "","color_counts":json.dumps(dict(p["colors"]),ensure_ascii=False),"bold_char_count":p["bold"],"format_inheritance_sources":";".join(f"{k[0]}|{k[1]}:{v}" for k,v in p["formats"].most_common(8)),"has_image":bool(p["draw"] or p["obj"]),"drawing_count":p["draw"],"object_count":p["obj"],"has_pua":bool(p["pua"]),"pua_codepoints":";".join(p["pua"]),"paragraph_chars":len(p["text"]),"paragraph_sha256":sha(p["text"]),"marked_text_chars":len(marked),"marked_text_sha256":sha(marked),"evidence":"paragraph prefix hit; heading context and formatting metadata retained","conclusion":"candidate_needs_review","next_action":"compare text, raw OOXML and facsimile"}
   candidates.append(item);found.append(item);relcounts[relation]+=1
 queue.append({"json_id":e["id"],"wordhead":e["head"],"json_radical":e["rad"],"strict_editable_candidate_found":False,"candidate_count":len(found),"candidate_versions":";".join(sorted({x["doc_version"] for x in found})),"candidate_relations":";".join(sorted({x["relation"] for x in found})),"candidate_details":json.dumps(found,ensure_ascii=False),"current_conclusion":"unmatched_by_strict_rule" if not found else "cross_heading_or_other_version_candidates_found","next_action":"inspect XML/image/PUA" if not found else "compare all candidates and verify heading relation"})
def write_csv(path,rows,fields=None):
 with path.open("w",encoding="utf-8-sig",newline="") as f:
  fields=fields or (list(rows[0]) if rows else ["json_id"]);w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
write_csv(out/"source-extraction-recovery-queue.csv",queue)
write_csv(out/"source-extraction-candidates.csv",candidates)
write_csv(out/"word-heading-inventory.csv",heading_rows,["doc","paragraph","heading","style"])
summary={"json_entries":len(entries),"strict_editable_matched":len(entries)-len(queue),"strict_editable_unmatched":len(queue),"recovery_queue_rows":len(queue),"candidate_rows":len(candidates),"candidate_relation_counts":dict(relcounts),"candidate_versions":{lb:sum(x["doc_version"]==lb for x in candidates) for lb,_ in docs},"unmatched_without_any_candidate":sum(x["candidate_count"]==0 for x in queue),"limitations":["Paragraph-level python-docx extraction does not fully expose text boxes or drawing-only glyphs.","Formatting inheritance resolves direct and style-chain color/bold; theme transforms/document defaults require OOXML review.","Red/bold is a retrieval signal, not a textual authority judgment.","Aliases are provisional retrieval mappings and never overwrite source values."]}
(out/"source-extraction-recovery-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
report=["# 原文提取恢复审计（跨版本、跨标题）","",*[f"- {k}: {v}" for k,v in summary.items()],"","## 输出文件","- source-extraction-recovery-queue.csv：严格未匹配 JSON 记录，一条一行。","- source-extraction-candidates.csv：所有候选段落及格式、图片、PUA、哈希证据。","- word-heading-inventory.csv：三版部首标题清单。","- source-extraction-recovery-summary.json：机器统计。",""]
(out/"source-extraction-recovery-report.md").write_text("\n".join(report),encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False))
