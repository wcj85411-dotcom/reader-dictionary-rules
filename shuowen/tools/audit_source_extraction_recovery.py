#!/usr/bin/env python3
"""Recover strict radical misses across three DOCX versions; export metadata, not source prose."""
import collections,csv,hashlib,json,re,sys,zipfile,posixpath
from lxml import etree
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
assert norm("一 部")=="一" and norm("一\t部")=="一" and norm("𠄞\t部")=="𠄞"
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
 strict=bool(r) and any((p["hn"]==r or p["hn"].startswith(r) or r in p["hn"]) and not p["style"].startswith("Heading") for p in prefix_hits("editable",h))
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
# Deep OOXML pass: includes nested table/text-box paragraphs and non-body XML parts.
ooxml_candidates=[];part_inventory=[]
WNS={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
RNS={"r":"http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
unmatched_ids={q["json_id"] for q in queue}
unmatched_entries=[e for e in entries if e["id"] in unmatched_ids]
for label,filename in docs:
 fp=up/filename
 with zipfile.ZipFile(fp) as zf:
  for part in sorted(n for n in zf.namelist() if n.endswith(".xml") and (n.startswith("word/") or n=="word/document.xml")):
   try:root=etree.fromstring(zf.read(part))
   except Exception as ex:
    part_inventory.append({"doc_version":label,"part":part,"paragraphs":0,"textbox_paragraphs":0,"table_paragraphs":0,"pua_chars":0,"parse_error":str(ex)})
    continue
   ps=root.xpath(".//w:p",namespaces=WNS);tb_count=table_count=pua_count=0;pua_counter=collections.Counter()
   for ix,p in enumerate(ps,1):
    txt="".join(p.xpath(".//w:t/text()",namespaces=WNS))
    if not txt:continue
    in_tb=bool(p.xpath("ancestor::w:txbxContent",namespaces=WNS))
    in_table=bool(p.xpath("ancestor::w:tbl",namespaces=WNS))
    tb_count+=int(in_tb);table_count+=int(in_table)
    puas=pua(txt);pua_count+=sum(1 for ch in txt if any(a<=ord(ch)<=b for a,b in ranges));pua_counter.update(f"U+{ord(ch):04X}" for ch in txt if any(a<=ord(ch)<=b for a,b in ranges))
    drawings=len(p.xpath(".//w:drawing",namespaces=WNS))+len(p.xpath(".//w:pict",namespaces=WNS))
    objects=len(p.xpath(".//w:object",namespaces=WNS))
    embeds=p.xpath(".//a:blip/@r:embed",namespaces={"a":"http://schemas.openxmlformats.org/drawingml/2006/main",**RNS})
    normalized_text=norm(txt)
    for e in unmatched_entries:
     h=norm(e["head"])
     if not h or not normalized_text.startswith(h):continue
     ooxml_candidates.append({"json_id":e["id"],"wordhead":e["head"],"json_radical":e["rad"],"doc_version":label,"part":part,"paragraph_index":ix,"paragraph_text":txt,"is_textbox":in_tb,"is_table":in_table,"drawing_count":drawings,"object_count":objects,"embedded_image_relationships":";".join(embeds),"has_pua":bool(puas),"pua_codepoints":";".join(puas),"paragraph_sha256":sha(txt),"evidence":"raw OOXML w:p text; includes nested paragraphs and non-body parts","conclusion":"ooxml_candidate_needs_review"})
   part_inventory.append({"doc_version":label,"part":part,"paragraphs":len(ps),"textbox_paragraphs":tb_count,"table_paragraphs":table_count,"pua_character_count":pua_count,"pua_codepoint_character_frequencies":";".join(f"{k}:{v}" for k,v in sorted(pua_counter.items())),"parse_error":""})
write_csv(out/"source-extraction-ooxml-candidates.csv",ooxml_candidates)
write_csv(out/"source-extraction-ooxml-part-inventory.csv",part_inventory)
# Inventory all embedded media and relationship targets in each DOCX package.
media_inventory=[];relationship_inventory=[]
for label,filename in docs:
 with zipfile.ZipFile(up/filename) as zf:
  media_names={n for n in zf.namelist() if n.startswith("word/media/") and not n.endswith("/")}
  targets=collections.defaultdict(list)
  for relpart in (n for n in zf.namelist() if n.endswith(".rels")):
   try: relroot=etree.fromstring(zf.read(relpart))
   except Exception: continue
   source_part=relpart.replace("/_rels/","/")[:-5]
   for rel in relroot:
    rid=rel.get("Id","");target=rel.get("Target","");mode=rel.get("TargetMode","")
    resolved=target if mode=="External" else posixpath.normpath(posixpath.join(posixpath.dirname(source_part),target))
    relationship_inventory.append({"doc_version":label,"source_part":source_part,"relationship_id":rid,"target":target,"resolved_target":resolved,"target_mode":mode})
    if resolved in media_names: targets[resolved].append(f"{source_part}#{rid}")
  for name in sorted(media_names):
   blob=zf.read(name)
   media_inventory.append({"doc_version":label,"media_part":name,"extension":Path(name).suffix.lower(),"bytes":len(blob),"sha256":hashlib.sha256(blob).hexdigest(),"relationship_references":";".join(targets.get(name,[])),"reference_count":len(targets.get(name,[]))})
write_csv(out/"source-extraction-media-inventory.csv",media_inventory)
write_csv(out/"source-extraction-relationships.csv",relationship_inventory)
# Hash-level cross-version media groups and a consolidated 258-ID human review queue.
hash_groups=collections.defaultdict(list)
for item in media_inventory: hash_groups[item["sha256"]].append(item)
media_hash_rows=[]
for digest,items in sorted(hash_groups.items()):
 media_hash_rows.append({"sha256":digest,"occurrences":len(items),"doc_versions":";".join(sorted({x["doc_version"] for x in items})),"media_parts":";".join(f'{x["doc_version"]}:{x["media_part"]}' for x in items),"bytes":items[0]["bytes"]})
write_csv(out/"source-extraction-media-hash-groups.csv",media_hash_rows)
ooxml_by_id=collections.defaultdict(list)
for item in ooxml_candidates:ooxml_by_id[item["json_id"]].append(item)
review_rows=[]
for q in queue:
 hits=ooxml_by_id.get(q["json_id"],[])
 review_rows.append({"json_id":q["json_id"],"wordhead":q["wordhead"],"json_radical":q["json_radical"],"paragraph_candidate_count":q["candidate_count"],"ooxml_candidate_count":len(hits),"ooxml_candidate_versions":";".join(sorted({x["doc_version"] for x in hits})),"ooxml_parts":";".join(sorted({x["part"] for x in hits})),"ooxml_has_drawing":any(int(x["drawing_count"])>0 for x in hits),"ooxml_has_pua":any(bool(x["has_pua"]) for x in hits),"review_status":"pending_manual_review","review_rule":"No automatic restoration or radical reassignment"})
write_csv(out/"source-extraction-consolidated-review-queue.csv",review_rows)
summary["ooxml_paragraph_candidates"]=len(ooxml_candidates)
summary["ooxml_distinct_json_ids"]=len({x["json_id"] for x in ooxml_candidates})
summary["ooxml_media_files"]=len(media_inventory)
summary["ooxml_media_referenced_files"]=sum(bool(x["reference_count"]) for x in media_inventory)
summary["ooxml_media_unreferenced_files"]=sum(not x["reference_count"] for x in media_inventory)
summary["ooxml_media_total_bytes"]=sum(x["bytes"] for x in media_inventory)
summary["ooxml_media_unique_hashes"]=len(hash_groups)
summary["ooxml_media_hashes_shared_across_versions"]=sum(len({x["doc_version"] for x in items})>1 for items in hash_groups.values())
summary["ooxml_media_hash_group_rows"]=len(media_hash_rows)
summary["consolidated_review_queue_rows"]=len(review_rows)
summary["unmatched_with_ooxml_candidates"]=sum(bool(ooxml_by_id.get(q["json_id"])) for q in queue)
summary["unmatched_without_ooxml_candidates"]=sum(not ooxml_by_id.get(q["json_id"]) for q in queue)
summary["ooxml_relationship_rows"]=len(relationship_inventory)
summary["pua_character_count"]=sum(int(x["pua_character_count"]) for x in part_inventory)
summary["pua_distinct_codepoints"]=len({p.split(":")[0] for x in part_inventory for p in x.get("pua_codepoint_character_frequencies","").split(";") if p})
summary["pua_codepoint_character_frequencies"]={}
for x in part_inventory:
 for item in x.get("pua_codepoint_character_frequencies","").split(";"):
  if item:
   k,v=item.split(":");summary["pua_codepoint_character_frequencies"][k]=summary["pua_codepoint_character_frequencies"].get(k,0)+int(v)
assert sum(summary["pua_codepoint_character_frequencies"].values())==summary["pua_character_count"]
summary["ooxml_textbox_candidates"]=sum(bool(x["is_textbox"]) for x in ooxml_candidates)
summary["ooxml_table_candidates"]=sum(bool(x["is_table"]) for x in ooxml_candidates)
summary["ooxml_candidates_with_pua"]=sum(bool(x["has_pua"]) for x in ooxml_candidates)
summary["ooxml_parts_scanned"]=len(part_inventory)
summary["ooxml_parts_with_parse_errors"]=sum(bool(x["parse_error"]) for x in part_inventory)
(out/"source-extraction-recovery-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")

report=["# 原文提取恢复审计（跨版本、跨标题）","",*[f"- {k}: {v}" for k,v in summary.items()],"","## 输出文件","- source-extraction-recovery-queue.csv：严格未匹配 JSON 记录，一条一行。","- source-extraction-candidates.csv：所有候选段落及格式、图片、PUA、哈希证据。","- word-heading-inventory.csv：三版部首标题清单。","- source-extraction-media-hash-groups.csv：跨版本媒体哈希分组。","- source-extraction-consolidated-review-queue.csv：258 条严格未匹配记录与 OOXML 证据汇总，全部保持人工待审。","- source-extraction-recovery-summary.json：机器统计。",""]
(out/"source-extraction-recovery-report.md").write_text("\n".join(report),encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False))
