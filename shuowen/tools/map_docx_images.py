#!/usr/bin/env python3
"""Map DOCX image relationships to paragraph text, headings, and PUA context."""
import csv, hashlib, json, re, sys, zipfile
from pathlib import PurePosixPath
from pathlib import Path
from lxml import etree

W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
A="http://schemas.openxmlformats.org/drawingml/2006/main"
NS={"w":W,"r":R,"a":A}
DOCS=[
 ("editable","A说文解字可编辑版.docx"),
 ("duanzhu","A说文解字_段注自改白文本.docx"),
 ("notes","A说文解字可编辑版（笔记版）.docx"),
]
PUA=re.compile(r"[\uE000-\uF8FF]")
def txt(el):
 return "".join(el.xpath(".//w:t/text()",namespaces=NS))
def norm_target(target):
 p=PurePosixPath("word")/target
 parts=[]
 for x in p.parts:
  if x=="..":
   if parts: parts.pop()
  elif x!=".": parts.append(x)
 return "/".join(parts)
def run_doc(root,label,filename,outrows,media):
 path=root/filename
 with zipfile.ZipFile(path) as z:
  doc=etree.fromstring(z.read("word/document.xml"))
  relroot=etree.fromstring(z.read("word/_rels/document.xml.rels"))
  rels={x.get("Id"):norm_target(x.get("Target")) for x in relroot}
  body=doc.find(".//{%s}body"%W)
  h1=h2=""
  para_no=0; image_refs=0
  for child in body:
   if child.tag!="{%s}p"%W: continue
   para_no+=1
   text=txt(child).strip()
   style=child.find("./{%s}pPr/{%s}pStyle"%(W,W))
   sty=style.get("{%s}val"%W,"") if style is not None else ""
   if sty=="Heading1":
    h1=text; h2=""
   elif sty=="Heading2": h2=text
   ids=child.xpath(".//a:blip/@r:embed",namespaces=NS)
   ids += child.xpath(".//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr/../a:blip/@r:embed",namespaces=NS)
   seen=set()
   for rid in ids:
    if rid in seen: continue
    seen.add(rid)
    target=rels.get(rid)
    if not target or target not in z.namelist(): continue
    data=z.read(target); digest=hashlib.sha256(data).hexdigest()
    image_refs+=1
    media.setdefault(digest,[]).append({"version":label,"media_path":target,"relationship_id":rid,"paragraph":para_no,"heading1":h1,"heading2":h2,"text":text[:1200]})
    outrows.append({"version":label,"docx":filename,"paragraph":para_no,"heading1":h1,"heading2":h2,"relationship_id":rid,"media_path":target,"sha256":digest,"pua_in_paragraph":" ".join(f"U+{ord(c):04X}" for c in PUA.findall(text)),"paragraph_text":text[:1200]})
 return {"version":label,"paragraphs":para_no,"image_relationship_refs":image_refs}
def main():
 root=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
 rows=[]; media={}; stats=[]
 for label,fn in DOCS: stats.append(run_doc(root,label,fn,rows,media))
 with (out/"image-paragraph-crosswalk.csv").open("w",newline="",encoding="utf-8-sig") as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
 # focused list for version-unique sampled hashes, if sample manifest is provided
 manifest=Path(sys.argv[3]) if len(sys.argv)>3 else None
 focus=[]
 if manifest and manifest.exists():
  with manifest.open(encoding="utf-8-sig") as f:
   for item in csv.DictReader(f):
    digest=item["sha256"]
    for match in media.get(digest,[]):
     focus.append({"sample":item["sample"],"bucket":item["bucket"],**match})
 with (out/"sample-image-context.csv").open("w",newline="",encoding="utf-8-sig") as f:
  fields=list(focus[0]) if focus else ["sample","bucket","version","media_path"]
  w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(focus)
 summary={"documents":stats,"paragraph_image_reference_rows":len(rows),"unique_media_hashes_mapped":len(media),"pua_paragraph_rows":sum(bool(x["pua_in_paragraph"]) for x in rows),"sample_context_rows":len(focus),"sample_context_rows_with_text":sum(bool(x.get("text")) for x in focus)}
 (out/"image-crosswalk-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
 (out/"image-crosswalk-summary.md").write_text("# DOCX 图片—段落—部首关联\\n\\n"+json.dumps(summary,ensure_ascii=False,indent=2)+"\\n\\n本报告只建立文档内部的图片引用位置与邻接文字映射；段落文字不自动判定为古籍原文。批注锚点、浮动图形及文本框仍需单独检查。\\n",encoding="utf-8")
 print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__": main()
