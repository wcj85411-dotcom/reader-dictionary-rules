#!/usr/bin/env python3
"""Read-only paragraph/run inventory for editorial-layer separation in three DOCX files."""
import collections, hashlib, json, re, sys, zipfile
from pathlib import Path
from docx import Document
from lxml import etree

root=Path(sys.argv[1]); out=Path(sys.argv[2])
docs=["A说文解字可编辑版.docx","A说文解字_段注自改白文本.docx","A说文解字可编辑版（笔记版）.docx"]
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
A="http://schemas.openxmlformats.org/drawingml/2006/main"
WP="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
NS={"w":W,"r":R,"a":A,"wp":WP}
def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def short(s,n=100): return re.sub(r"\s+"," ",s).strip()[:n]
all_reports=[]
for filename in docs:
    path=root/filename
    doc=Document(str(path))
    with zipfile.ZipFile(path) as z:
        xml=etree.fromstring(z.read("word/document.xml"))
        rels={}
        rp="word/_rels/document.xml.rels"
        if rp in z.namelist():
            rr=etree.fromstring(z.read(rp))
            rels={x.get("Id"):x.get("Target") for x in rr}
        body=xml.find(".//{%s}body"%W)
        xml_paras=body.findall("./{%s}p"%W)
        nested_xml_paragraph_count=len(body.xpath(".//w:p",namespaces=NS))-len(xml_paras)
        records=[]; style_counts=collections.Counter(); heading_counts=collections.Counter()
        previous_heading1=""; previous_heading2=""
        for idx,p in enumerate(doc.paragraphs,1):
            text=p.text or ""
            style=p.style.name if p.style else "(none)"
            pxml=xml_paras[idx-1] if idx-1<len(xml_paras) else None
            pstyle=""
            if pxml is not None:
                ps=pxml.find("./{%s}pPr/{%s}pStyle"%(W,W))
                pstyle=ps.get("{%s}val"%W) if ps is not None else ""
            runs=[]
            for ri,r in enumerate(p.runs):
                if not r.text and not (r._r.xpath(".//w:drawing") or r._r.xpath(".//w:pict")): continue
                rf=r.font
                rpr=r._r.find("{%s}rPr"%W)
                def rattr(tag,attr):
                    el=rpr.find("{%s}%s"%(W,tag)) if rpr is not None else None
                    return el.get("{%s}%s"%(W,attr)) if el is not None else None
                fonts=rpr.find("{%s}rFonts"%W) if rpr is not None else None
                runs.append({"i":ri,"text":short(r.text,100),"text_len":len(r.text or ""),
                             "font":rf.name,"ascii_font":fonts.get("{%s}ascii"%W) if fonts is not None else None,
                             "eastAsia_font":fonts.get("{%s}eastAsia"%W) if fonts is not None else None,
                             "bold":rf.bold,"italic":rf.italic,"underline":str(rf.underline) if rf.underline is not None else None,
                             "strike":rf.strike,"all_caps":rf.all_caps,"small_caps":rf.small_caps,
                             "size_pt":round(rf.size.pt,2) if rf.size else None,
                             "color":rattr("color","val"),"highlight":rattr("highlight","val"),
                             "lang":rattr("lang","val"),"eastAsia_lang":rattr("lang","eastAsia"),
                             "vertical_align":str(rf.subscript) if rf.subscript else ("superscript" if rf.superscript else None),
                             "style":r.style.name if r.style else None,
                             "pua":[f"U+{ord(ch):X}" for ch in r.text if 0xE000<=ord(ch)<=0xF8FF or 0xF0000<=ord(ch)<=0xFFFFD or 0x100000<=ord(ch)<=0x10FFFD]})
            imgs=[]
            if pxml is not None:
                for b in pxml.xpath(".//a:blip",namespaces=NS):
                    rid=b.get("{%s}embed"%R)
                    imgs.append({"rid":rid,"target":rels.get(rid)})
            if style.startswith("Heading 1") and text.strip(): previous_heading1=text.strip(); previous_heading2=""
            elif style.startswith("Heading 2") and text.strip(): previous_heading2=text.strip()
            style_counts[style]+=1
            if style.startswith("Heading"): heading_counts[style]+=1
            records.append({"paragraph":idx,"style":style,"style_id":pstyle,"heading1":previous_heading1,
                            "heading2":previous_heading2,"text_len":len(text),"text_sha256":sha(text),
                            "preview":short(text,100),"run_count":len(runs),"runs":runs,
                            "images":imgs,"has_pua":any(x["pua"] for x in runs),
                            "has_drawing":bool(imgs)})
        # Aggregate run-level editorial signals without inferring their meaning from color alone.
        run_counts=collections.Counter()
        run_samples=collections.defaultdict(list)
        for para in records:
            for run in para["runs"]:
                for key in ("color","highlight","font","ascii_font","eastAsia_font","bold","italic","underline","strike","size_pt","style"):
                    value=run.get(key)
                    if value not in (None,False,"False"):
                        token=json.dumps(value,ensure_ascii=False,sort_keys=True)
                        run_counts[(key,token)]+=1
                        if len(run_samples[(key,token)])<5:
                            run_samples[(key,token)].append({"paragraph":para["paragraph"],"heading2":para["heading2"],"text":run["text"][:50]})
        run_summary=[{"attribute":k,"value":v,"count":n,"samples":run_samples[(k,v)]}
                     for (k,v),n in sorted(run_counts.items(),key=lambda x:(x[0][0],-x[1]))]
        report={"file":filename,"paragraph_count":len(records),"style_counts":dict(style_counts),
                "heading_counts":dict(heading_counts),"paragraphs":records,"run_summary":run_summary,
                "xml_paragraph_count":len(xml_paras),"nested_xml_paragraph_count":nested_xml_paragraph_count,"paragraph_count_delta":len(xml_paras)-len(records)}
        all_reports.append(report)
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(all_reports,ensure_ascii=False,indent=2),encoding="utf-8")
# Compact summary, not the full text, for the repository.
lines=["# DOCX 编辑层段落清单（只读抽取）","","本报告输出段落编号、样式、所属卷/部标题、文本长度与哈希、短预览、run 格式和图片关系；不复制全文，也不修改上游 DOCX。",""]
for r in all_reports:
    lines += [f"## {r['file']}","",f"- python-docx 段落：{r['paragraph_count']}；XML 段落：{r['xml_paragraph_count']}；差值：{r['paragraph_count_delta']}",
              f"- 标题样式：{r['heading_counts']}","- 段落样式分布："+json.dumps(r["style_counts"],ensure_ascii=False),"",
              "### 疑似分层段落（含图片、PUA、斜体/粗体/不同字体 run 或非正文样式）",""]
    n=0
    for p in r["paragraphs"]:
        flags=[]
        if p["has_pua"]: flags.append("PUA")
        if p["has_drawing"]: flags.append("图片")
        if p["style"] not in ("Normal","正文","(none)") and not p["style"].startswith("Heading"): flags.append("样式:"+p["style"])
        if any(x["italic"] or x["bold"] or x["font"] for x in p["runs"]): flags.append("特殊run格式")
        if flags:
            lines.append(f"- ¶{p['paragraph']} [{p['heading1']} / {p['heading2']}] {'、'.join(flags)}；len={p['text_len']}；{p['preview']}")
            n+=1
            if n>=250: lines.append("- （本节最多展示前 250 条；完整索引在 artifact JSON 中。）"); break
    lines.append("")
for r in all_reports:
    lines += ["### Run 格式属性频次（仅为可观察标记，不直接等同于文本层语义）",""]
    for item in r["run_summary"]:
        if item["attribute"] in ("color","highlight","font","ascii_font","eastAsia_font","bold","italic","underline","strike","size_pt"):
            samples="；".join(f"¶{s['paragraph']} {s['text']}" for s in item["samples"][:3])
            lines.append(f"- {item['attribute']}={item['value']}：{item['count']} 次；样本：{samples}")
    lines.append("")
out.with_suffix(".md").write_text("\n".join(lines),encoding="utf-8")
print("Editorial layer inventory created:",len(all_reports),"documents")
