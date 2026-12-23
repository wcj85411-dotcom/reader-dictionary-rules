#!/usr/bin/env python3
"""Map inline drawing order and PUA run positions in selected DOCX paragraphs."""
import csv,json,sys,zipfile
from pathlib import Path,PurePosixPath
from lxml import etree
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
A="http://schemas.openxmlformats.org/drawingml/2006/main"
V="urn:schemas-microsoft-com:vml"
NS={"w":W,"r":R,"a":A,"v":V}
DOCS=[("editable","A说文解字可编辑版.docx",{3629,5819,9368,10994})]
def resolve(target):
    parts=[]
    for p in (PurePosixPath("word")/target).parts:
        if p=="..":
            if parts: parts.pop()
        elif p!=".": parts.append(p)
    return "/".join(parts)
def main():
    root=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
    records=[]
    for label,fn,wanted in DOCS:
        with zipfile.ZipFile(root/fn) as z:
            doc=etree.fromstring(z.read("word/document.xml"))
            relxml=etree.fromstring(z.read("word/_rels/document.xml.rels"))
            rels={x.get("Id"):resolve(x.get("Target","")) for x in relxml}
            paras=doc.xpath(".//w:body/w:p",namespaces=NS)
            for pnum in sorted(wanted):
                if pnum<1 or pnum>len(paras): continue
                p=paras[pnum-1]; sequence=0
                for child in p:
                    if child.tag!=f"{{{W}}}r":
                        continue
                    sequence+=1
                    txt="".join(child.xpath(".//w:t/text()",namespaces=NS))
                    pua=[f"U+{ord(c):04X}" for c in txt if 0xE000<=ord(c)<=0xF8FF]
                    ids=child.xpath(".//a:blip/@r:embed | .//v:imagedata/@r:id",namespaces=NS)
                    rf=child.find(f"{{{W}}}rPr/{{{W}}}rFonts")
                    fonts={} if rf is None else {k.split("}")[-1]:v for k,v in rf.attrib.items()}
                    if txt or ids:
                        records.append({"version":label,"paragraph":pnum,"run_order":sequence,"text":txt,"pua":pua,"image_relationships":ids,"image_targets":[rels.get(x,"") for x in ids],"run_fonts":fonts})
    with (out/"pua-run-order.csv").open("w",newline="",encoding="utf-8-sig") as f:
        fields=["version","paragraph","run_order","text","pua","image_relationships","image_targets","run_fonts"]
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for x in records:
            y=x.copy()
            for k in ("pua","image_relationships","image_targets","run_fonts"): y[k]=json.dumps(y[k],ensure_ascii=False)
            w.writerow(y)
    (out/"pua-run-order.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"paragraphs":sorted(wanted),"records":len(records),"pua_runs":sum(bool(x["pua"]) for x in records),"image_runs":sum(bool(x["image_relationships"]) for x in records)},ensure_ascii=False))
if __name__=="__main__": main()
