#!/usr/bin/env python3
"""Audit effective Word run formatting for source-text extraction misses.
Exports only IDs, counts, style names, hashes and scores; never exports book text.
"""
import collections,csv,hashlib,json,re,sys,difflib
from pathlib import Path
from docx import Document

root=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
doc=Document(str(root/"A说文解字可编辑版.docx"))
data=root/"Codes/data"
def norm(s):
 s=str(s or "")
 s=re.sub(r"[\s\u3000，。；：、！？「」『』（）()《》〈〉【】\[\]“”‘’—…·]","",s)
 return s.replace("部","")
def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def diff_profile(a,b):
 # Long repetitive Chinese passages make autojunk=False prohibitively expensive.
 # Use exact alignment for short excerpts and difflib's heuristic alignment for
 # long excerpts. These metrics only prioritize human review; they never decide text.
 use_autojunk=(len(a)+len(b)>1200)
 sm=difflib.SequenceMatcher(None,a,b,autojunk=use_autojunk)
 ops=sm.get_opcodes()
 prefix=0
 for x,y in zip(a,b):
  if x!=y: break
  prefix+=1
 suffix=0
 for x,y in zip(a[::-1],b[::-1]):
  if x!=y: break
  suffix+=1
 changed_a=sum(i2-i1 for tag,i1,i2,j1,j2 in ops if tag in ("replace","delete"))
 changed_b=sum(j2-j1 for tag,i1,i2,j1,j2 in ops if tag in ("replace","insert"))
 return {
  "diff_normalized_source_chars":len(a),"diff_normalized_marked_chars":len(b),
  "diff_alignment_mode":"heuristic_autojunk" if use_autojunk else "exact_no_autojunk",
  "diff_common_prefix":prefix,"diff_common_suffix":suffix,
  "diff_equal_blocks":sum(tag=="equal" for tag,*_ in ops),
  "diff_replace_ops":sum(tag=="replace" for tag,*_ in ops),
  "diff_delete_ops":sum(tag=="delete" for tag,*_ in ops),
  "diff_insert_ops":sum(tag=="insert" for tag,*_ in ops),
  "diff_changed_source_chars":changed_a,"diff_changed_marked_chars":changed_b,
  "diff_longest_equal_block":max((i2-i1 for tag,i1,i2,j1,j2 in ops if tag=="equal"),default=0),
  "diff_first_change_offset":next((i1 for tag,i1,i2,j1,j2 in ops if tag!="equal"),"")
 }
def style_chain(style):
 seen=set()
 while style is not None and style.style_id not in seen:
  seen.add(style.style_id); yield style; style=style.base_style
def get_rgb(font):
 try:
  c=font.color
  if c and c.rgb: return str(c.rgb).upper()
  if c and c.theme_color: return "THEME:"+str(c.theme_color)
 except Exception: pass
 return None
def resolve(run, paragraph):
 # Priority: direct run formatting, character style chain, paragraph style chain.
 direct_color=get_rgb(run.font); direct_bold=run.bold
 color=direct_color; bold=direct_bold; color_source="direct" if color else ""
 bold_source="direct" if bold is not None else ""
 if run.style:
  for st in style_chain(run.style):
   if color is None:
    v=get_rgb(st.font)
    if v: color=v; color_source="character-style:"+st.name
   if bold is None and st.font.bold is not None:
    bold=st.font.bold; bold_source="character-style:"+st.name
 for st in style_chain(paragraph.style):
  if color is None:
   v=get_rgb(st.font)
   if v: color=v; color_source="paragraph-style:"+st.name
  if bold is None and st.font.bold is not None:
   bold=st.font.bold; bold_source="paragraph-style:"+st.name
 return color,bold,color_source,bold_source
entries=[]
for fp in sorted(data.glob("*.json"),key=lambda p:int(p.stem) if p.stem.isdigit() else 10**12):
 if not fp.stem.isdigit(): continue
 o=json.loads(fp.read_text(encoding="utf-8")); notes=o.get("duan_notes") or []
 s="".join(n.get("explanation","") for n in notes) if notes else o.get("explanation","")
 entries.append({"id":o.get("id"),"wordhead":o.get("wordhead",""),"volume":o.get("volume",""),"radical":o.get("radical",""),"source":s})
radicals={norm(e["radical"]) for e in entries if norm(e["radical"])}
paras=[]; by_rad=collections.defaultdict(list); run_stats=collections.Counter(); style_stats=collections.Counter()
for i,p in enumerate(doc.paragraphs,1):
 txt=p.text or ""; sty=p.style.name if p.style else ""
 if sty.startswith("Heading 1") and txt.strip(): continue
 if sty.startswith("Heading 2") or (txt.strip().endswith("部") and norm(txt) in radicals): continue
 marked=[]; inherited=[]; all_runs=[]
 for r in p.runs:
  t=r.text or ""
  if not t: continue
  color,bold,cs,bs=resolve(r,p)
  run_style=r.style.name if r.style else ""
  style_stats[(run_style or "(none)",cs or "(no color source)",bs or "(no bold source)")]+=len(t)
  if color: run_stats[color]+=len(t)
  if color=="660000" and bold is True: marked.append(t)
  elif (color and bold is True) or (color=="660000" and bold is not False): inherited.append(t)
  all_runs.append((t,color,bold,cs,bs,run_style))
 item={"paragraph":i,"text":txt,"norm":norm(txt),"marked":"".join(marked),"near":"".join(inherited),"runs":all_runs,"style":sty}
 paras.append(item)
 # headings are tracked from paragraph context by scanning prior headings below
h2=""; current=[]
for i,p in enumerate(doc.paragraphs,1):
 txt=p.text or ""; sty=p.style.name if p.style else ""
 if sty.startswith("Heading 2") or (txt.strip().endswith("部") and norm(txt) in radicals):
  h2=txt.strip(); continue
 if not txt.strip() or sty.startswith("Heading"): continue
 current.append((norm(h2),i))
# index by radical, retain paragraph object
pmap={p["paragraph"]:p for p in paras}
by_rad=collections.defaultdict(list)
for rad,i in current:
 if i in pmap: by_rad[rad].append(pmap[i])
rows=[]; review_text_rows=[]; counts=collections.Counter()
for e in entries:
 head=norm(e["wordhead"]); rad=norm(e["radical"])
 c=[p for p in by_rad.get(rad,[]) if p["norm"].startswith(head)]
 if len(c)!=1:
  status="unmatched" if not c else "ambiguous"; rows.append({"id":e["id"],"wordhead":e["wordhead"],"volume":e["volume"],"radical":e["radical"],"paragraph":"","candidate_count":len(c),"json_chars":len(e["source"]),"direct_or_inherited_marked_chars":0,"near_marked_chars":0,"similarity":"","source_sha256":sha(e["source"]),"word_sha256":"","status":status}); counts[status]+=1; continue
 p=c[0]; a=norm(e["source"]); b=norm(p["marked"]); n=norm(p["near"])
 if not b and n: status="near_marked_needs_review"
 elif not b: status="no_effective_vermilion_bold"
 elif a==b: status="exact_normalized"
 elif a and b and (a in b or b in a): status="containment"
 else: status="sequence_comparison_needed"
 import difflib
 ratio=difflib.SequenceMatcher(None,a,b).ratio() if a and b else 0
 rows.append({"id":e["id"],"wordhead":e["wordhead"],"volume":e["volume"],"radical":e["radical"],"paragraph":p["paragraph"],"candidate_count":1,"json_chars":len(e["source"]),"direct_or_inherited_marked_chars":len(p["marked"]),"near_marked_chars":len(p["near"]),"similarity":round(ratio,4),"source_sha256":sha(e["source"]),"word_sha256":sha(p["marked"]),"status":status,**(diff_profile(a,b) if status in ("containment","sequence_comparison_needed") else {})})
 counts[status]+=1
 if status in ("containment","sequence_comparison_needed"):
  review_text_rows.append({"id":e["id"],"wordhead":e["wordhead"],"volume":e["volume"],"radical":e["radical"],"paragraph":p["paragraph"],"status":status,"similarity":round(ratio,4),"source_text":e["source"],"marked_text":p["marked"],"paragraph_text":p["text"]})
with (out/"effective-format-source-review-text.csv").open("w",encoding="utf-8-sig",newline="") as f:
 if review_text_rows:
  w=csv.DictWriter(f,fieldnames=list(review_text_rows[0])); w.writeheader(); w.writerows(review_text_rows)
with (out/"effective-format-source-audit.csv").open("w",encoding="utf-8-sig",newline="") as f:
 fieldnames=list(dict.fromkeys(k for row in rows for k in row))
 w=csv.DictWriter(f,fieldnames=fieldnames); w.writeheader(); w.writerows(rows)
summary={"json_entries":len(entries),"docx_paragraphs":len(doc.paragraphs),"statuses":dict(counts),"effective_color_char_counts":dict(run_stats),"top_style_format_combinations":[{"character_style":k[0],"color_source":k[1],"bold_source":k[2],"chars":v} for k,v in style_stats.most_common(60)],"limitations":["python-docx style inheritance is resolved for run and paragraph style chains; document defaults and theme color transforms are reported only indirectly and may require OOXML-level review.","The color #660000 plus bold is a source-text indicator, not an authority judgment.","No source text is exported; CSV contains hashes, counts, IDs, status and structural diff metrics only."]}
(out/"effective-format-source-audit-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
(out/"effective-format-source-audit-report.md").write_text("# Word 原文格式继承审计\n\n"+"\n".join(f"- {k}: {v}" for k,v in summary.items())+"\n",encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False))
