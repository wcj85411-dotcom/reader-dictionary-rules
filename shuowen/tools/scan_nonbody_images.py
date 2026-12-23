#!/usr/bin/env python3
"""Find image relationships outside word/document.xml (comments, headers, notes, etc.)."""
import csv,hashlib,json,sys,zipfile
from pathlib import Path,PurePosixPath
from lxml import etree
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
A="http://schemas.openxmlformats.org/drawingml/2006/main"
NS={"w":W,"r":R,"a":A}
DOCS=[("editable","A说文解字可编辑版.docx"),("duanzhu","A说文解字_段注自改白文本.docx"),("notes","A说文解字可编辑版（笔记版）.docx")]
def resolve(base,target):
 if target.startswith("/"): parts=list(PurePosixPath(target.lstrip("/")).parts)
 else: parts=list((PurePosixPath(base)/target).parts)
 out=[]
 for p in parts:
  if p=="..":
   if out: out.pop()
  elif p not in (".",""): out.append(p)
 return "/".join(out)
def main():
 root=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
 refs=[]; inv=[]
 for label,fn in DOCS:
  with zipfile.ZipFile(root/fn) as z:
   hashes={}
   for name in z.namelist():
    if name.startswith("word/media/"):
     hashes[name]=hashlib.sha256(z.read(name)).hexdigest()
   used=set()
   for part in z.namelist():
    if not part.startswith("word/") or not part.endswith(".xml") or part=="word/document.xml": continue
    relpart=str(PurePosixPath(part).parent/"_rels"/(PurePosixPath(part).name+".rels"))
    if relpart not in z.namelist(): continue
    try:
     xml=etree.fromstring(z.read(part)); relxml=etree.fromstring(z.read(relpart))
    except Exception: continue
    rels={x.get("Id"):resolve(str(PurePosixPath(part).parent),x.get("Target","")) for x in relxml}
    for blip in xml.xpath(".//a:blip",namespaces=NS):
     rid=blip.get("{%s}embed"%R); target=rels.get(rid)
     if not target or target not in hashes: continue
     used.add(target); p=blip
     while p is not None and p.tag!="{%s}p"%W: p=p.getparent()
     context="".join(p.xpath(".//w:t/text()",namespaces=NS))[:1200] if p is not None else ""
     refs.append({"version":label,"xml_part":part,"relationship_id":rid,"media_path":target,"sha256":hashes[target],"context":context})
   for path,digest in hashes.items():
    if path not in used: inv.append({"version":label,"media_path":path,"sha256":digest,"referenced_outside_main_document":False})
 with (out/"nonbody-image-references.csv").open("w",newline="",encoding="utf-8-sig") as f:
  w=csv.DictWriter(f,fieldnames=["version","xml_part","relationship_id","media_path","sha256","context"]);w.writeheader();w.writerows(refs)
 summary={"nonbody_image_reference_rows":len(refs),"distinct_media_referenced_outside_main_document":len(set(x["sha256"] for x in refs)),"by_version":{v:sum(x["version"]==v for x in refs) for v,_ in DOCS},"parts":{}}
 for x in refs: summary["parts"][x["xml_part"]]=summary["parts"].get(x["xml_part"],0)+1
 (out/"nonbody-image-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
 print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__": main()
