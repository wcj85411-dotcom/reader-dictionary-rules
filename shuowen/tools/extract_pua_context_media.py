#!/usr/bin/env python3
"""Extract image media directly associated with PUA-bearing DOCX paragraphs."""
import csv,hashlib,json,sys,zipfile
from pathlib import Path,PurePosixPath
from lxml import etree
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
A="http://schemas.openxmlformats.org/drawingml/2006/main"
NS={"w":W,"r":R,"a":A}
DOCS=[("editable","A说文解字可编辑版.docx"),("duanzhu","A说文解字_段注自改白文本.docx"),("notes","A说文解字可编辑版（笔记版）.docx")]
def resolve(target):
 parts=[]
 for p in (PurePosixPath("word")/target).parts:
  if p=="..":
   if parts: parts.pop()
  elif p!=".": parts.append(p)
 return "/".join(parts)
def main():
 root=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
 rows=[]
 for label,fn in DOCS:
  with zipfile.ZipFile(root/fn) as z:
   doc=etree.fromstring(z.read("word/document.xml"))
   relxml=etree.fromstring(z.read("word/_rels/document.xml.rels"))
   rels={x.get("Id"):resolve(x.get("Target","")) for x in relxml}
   paras=doc.xpath(".//w:body/w:p",namespaces=NS)
   for i,p in enumerate(paras):
    text="".join(p.xpath(".//w:t/text()",namespaces=NS)).strip()
    pua=[c for c in text if 0xE000<=ord(c)<=0xF8FF]
    if not pua: continue
    for j,rid in enumerate(dict.fromkeys(p.xpath(".//a:blip/@r:embed",namespaces=NS)),1):
     target=rels.get(rid)
     if not target or target not in z.namelist(): continue
     data=z.read(target); digest=hashlib.sha256(data).hexdigest()
     suffix=Path(target).suffix or ".bin"; name=f"{label}-p{i+1:05d}-img{j}-{digest[:12]}{suffix}"
     (out/name).write_bytes(data)
     rows.append({"version":label,"paragraph":i+1,"pua":" ".join(f"U+{ord(c):04X}={c}" for c in pua),"relationship_id":rid,"media_path":target,"sha256":digest,"exported_file":name,"paragraph_text":text[:1500]})
 with (out/"pua-paragraph-images.csv").open("w",newline="",encoding="utf-8-sig") as f:
  fields=list(rows[0]) if rows else ["version","paragraph","pua","media_path","sha256","exported_file","paragraph_text"]
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 summary={"pua_paragraph_image_rows":len(rows),"exported_images":len(rows),"by_version":{v:sum(x["version"]==v for x in rows) for v,_ in DOCS}}
 (out/"pua-image-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
 print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__": main()
