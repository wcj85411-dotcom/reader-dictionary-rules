#!/usr/bin/env python3
"""Map DOCX image relationships to paragraph text, headings, and PUA context."""
import csv, hashlib, json, re, sys, zipfile
from pathlib import Path, PurePosixPath
from lxml import etree

W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS={"w":W,"r":"http://schemas.openxmlformats.org/officeDocument/2006/relationships","a":"http://schemas.openxmlformats.org/drawingml/2006/main"}
DOCS=[("editable","A说文解字可编辑版.docx"),("duanzhu","A说文解字_段注自改白文本.docx"),("notes","A说文解字可编辑版（笔记版）.docx")]
PUA=re.compile(r"[\uE000-\uF8FF]")
def text_of(el): return "".join(el.xpath(".//w:t/text()",namespaces=NS)).strip()
def target_path(target):
 parts=[]
 for p in (PurePosixPath("word")/target).parts:
  if p=="..":
   if parts: parts.pop()
  elif p!=".": parts.append(p)
 return "/".join(parts)
def write_csv(path,rows,fields=None):
 if fields is None: fields=list(rows[0]) if rows else ["version"]
 with path.open("w",newline="",encoding="utf-8-sig") as f:
  w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
def inspect_doc(root,label,filename,image_rows,paragraph_rows,pua_rows,inventory):
 with zipfile.ZipFile(root/filename) as z:
  doc=etree.fromstring(z.read("word/document.xml"))
  relroot=etree.fromstring(z.read("word/_rels/document.xml.rels"))
  rels={x.get("Id"):target_path(x.get("Target")) for x in relroot}
  style_names={}
  if "word/styles.xml" in z.namelist():
   styles=etree.fromstring(z.read("word/styles.xml"))
   for st in styles.findall(".//{%s}style"%W):
    sid=st.get("{%s}styleId"%W,"")
    nm=st.find("./{%s}name"%W)
    style_names[sid]=nm.get("{%s}val"%W,"") if nm is not None else sid
  h1=h2=""; para_no=0; ref_count=0
  body=doc.find(".//{%s}body"%W)
  for p in body:
   if p.tag!="{%s}p"%W: continue
   para_no+=1; txt=text_of(p)
   st=p.find("./{%s}pPr/{%s}pStyle"%(W,W))
   sid=st.get("{%s}val"%W,"") if st is not None else ""
   sname=style_names.get(sid,sid)
   norm=(sid+" "+sname).lower().replace("_"," ").replace("-"," ")
   if "heading 1" in norm or "标题 1" in norm or sid.lower()=="heading1":
    h1=txt; h2=""
   elif "heading 2" in norm or "标题 2" in norm or sid.lower()=="heading2":
    h2=txt
   paragraph_rows.append({"version":label,"paragraph":para_no,"style_id":sid,"style_name":sname,"heading1":h1,"heading2":h2,"text":txt[:1500]})
   puas=" ".join(f"U+{ord(c):04X}={c}" for c in PUA.findall(txt))
   if puas: pua_rows.append({"version":label,"paragraph":para_no,"style_id":sid,"heading1":h1,"heading2":h2,"pua":puas,"text":txt[:1500]})
   for rid in dict.fromkeys(p.xpath(".//a:blip/@r:embed",namespaces=NS)):
    target=rels.get(rid)
    if not target or target not in z.namelist(): continue
    data=z.read(target); digest=hashlib.sha256(data).hexdigest(); ref_count+=1
    image_rows.append({"version":label,"docx":filename,"paragraph":para_no,"heading1":h1,"heading2":h2,"style_id":sid,"relationship_id":rid,"media_path":target,"sha256":digest,"pua_in_paragraph":puas,"paragraph_text":txt[:1500]})
  ref_hashes={}
  for row in image_rows:
   if row["version"]==label: ref_hashes[row["sha256"]]=ref_hashes.get(row["sha256"],0)+1
  for name in z.namelist():
   if name.startswith("word/media/"):
    data=z.read(name); digest=hashlib.sha256(data).hexdigest()
    inventory.append({"version":label,"media_path":name,"sha256":digest,"main_document_reference_count":ref_hashes.get(digest,0)})
  return {"version":label,"paragraphs":para_no,"image_relationship_refs":ref_count,"heading1_paragraphs":sum(1 for x in paragraph_rows if x["version"]==label and x["heading1"] and x["style_id"]),"heading2_paragraphs":sum(1 for x in paragraph_rows if x["version"]==label and x["heading2"] and x["style_id"]),"pua_paragraphs":sum(1 for x in pua_rows if x["version"]==label)}
def main():
 root=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
 images=[]; paragraphs=[]; puas=[]; inventory=[]; stats=[]
 for label,fn in DOCS: stats.append(inspect_doc(root,label,fn,images,paragraphs,puas,inventory))
 write_csv(out/"image-paragraph-crosswalk.csv",images)
 write_csv(out/"paragraph-inventory.csv",paragraphs)
 write_csv(out/"pua-context.csv",puas,["version","paragraph","style_id","heading1","heading2","pua","text"])
 write_csv(out/"media-inventory.csv",inventory)
 summary={"documents":stats,"paragraph_image_reference_rows":len(images),"unique_media_hashes_mapped":len(set(x["sha256"] for x in images)),"pua_paragraph_rows":len(puas),"media_files_in_packages":len(inventory),"media_files_without_main_document_reference":sum(x["main_document_reference_count"]==0 for x in inventory)}
 (out/"image-crosswalk-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
 (out/"image-crosswalk-summary.md").write_text("# DOCX 图片—段落—部首关联\\n\\n"+json.dumps(summary,ensure_ascii=False,indent=2)+"\\n\\n本报告只建立文档内部图片引用位置与相邻文字映射；段落文字不自动判定为古籍原文。批注锚点、浮动图形、文本框及非正文部件仍需另行检查。\\n",encoding="utf-8")
 print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__": main()
