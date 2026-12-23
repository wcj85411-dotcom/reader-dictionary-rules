#!/usr/bin/env python3
"""Read-only DOCX structural and editorial-layer audit."""
import collections, hashlib, json, sys, zipfile, io
from pathlib import Path
from docx import Document
from lxml import etree
from PIL import Image

root=Path(sys.argv[1]); out=Path(sys.argv[2])
docs=["A说文解字可编辑版.docx","A说文解字_段注自改白文本.docx","A说文解字可编辑版（笔记版）.docx"]
def is_pua(cp):
    return 0xE000<=cp<=0xF8FF or 0xF0000<=cp<=0xFFFFD or 0x100000<=cp<=0x10FFFD
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A="http://schemas.openxmlformats.org/drawingml/2006/main"
NS={"w":W,"r":R,"wp":WP,"a":A}
reports=[]; md=["# 《说文解字》Word 第二轮结构与编辑层审阅","","只输出结构、标题样例、PUA 上下文、批注/修订文本和媒体索引，不复制全文。",""]
for name in docs:
    path=root/name; doc=Document(str(path))
    headings=[]; pua_context=[]; style_counts=collections.Counter(); run_font_counts=collections.Counter()
    for i,p in enumerate(doc.paragraphs,1):
        txt=p.text or ""; sty=p.style.name if p.style else ""; style_counts[sty]+=1
        if sty.startswith("Heading") and txt.strip(): headings.append({"paragraph":i,"style":sty,"text":txt[:160]})
        for pos,ch in enumerate(txt):
            if is_pua(ord(ch)): pua_context.append({"paragraph":i,"codepoint":f"U+{ord(ch):X}","context":txt[max(0,pos-30):pos+31]})
        for r in p.runs:
            if r.text: run_font_counts[r.font.name or "(inherited/unspecified)"]+=len(r.text)
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        media=[n for n in names if n.startswith("word/media/")]
        comment_files=[n for n in names if n.startswith("word/") and "comment" in n.lower()]
        custom=[n for n in names if n.startswith("customXml/")]
        xml=etree.fromstring(z.read("word/document.xml"))
        relmap={}
        relpath="word/_rels/document.xml.rels"
        if relpath in names:
            relroot=etree.fromstring(z.read(relpath))
            relmap={e.get("Id"):e.get("Target") for e in relroot}
        revision_tags=("ins","del","moveFrom","moveTo","moveFromRangeStart","moveFromRangeEnd",
            "moveToRangeStart","moveToRangeEnd","customXmlInsRangeStart","customXmlInsRangeEnd",
            "customXmlDelRangeStart","customXmlDelRangeEnd","pPrChange","rPrChange","sectPrChange",
            "tblPrChange","tblGridChange","trPrChange","tcPrChange","cellIns","cellDel","cellMerge")
        revision_counts={}
        revision_like_counts=collections.Counter()
        for node in xml.iter():
            local=etree.QName(node).localname
            if local.startswith(("ins","del","move","customXml")):
                revision_like_counts[local]+=1
        revisions=[]
        for tag in revision_tags:
            nodes=xml.xpath(f".//w:{tag}",namespaces=NS)
            if nodes: revision_counts[tag]=len(nodes)
            for el in nodes:
                text="".join(el.xpath(".//w:t/text() | .//w:delText/text()",namespaces=NS))
                para=el
                while para is not None and para.tag != f"{{{W}}}p":
                    para=para.getparent()
                context="".join(para.xpath(".//w:t/text() | .//w:delText/text()",namespaces=NS)) if para is not None else ""
                revisions.append({"type":tag,"author":el.get(f"{{{W}}}author"),
                    "date":el.get(f"{{{W}}}date"),"id":el.get(f"{{{W}}}id"),
                    "text":text[:500],"paragraph_context":context[:500]})
        comment_range_counts={tag:len(xml.xpath(f".//w:{tag}",namespaces=NS))
            for tag in ("commentRangeStart","commentRangeEnd","commentReference")}
        comment_range_counts={k:v for k,v in comment_range_counts.items() if v}
        comments=[]
        if "word/comments.xml" in names:
            cr=etree.fromstring(z.read("word/comments.xml"))
            for el in cr.xpath(".//w:comment",namespaces=NS):
                comments.append({"id":el.get(f"{{{W}}}id"),"author":el.get(f"{{{W}}}author"),"date":el.get(f"{{{W}}}date"),"text":"".join(el.xpath(".//w:t/text()",namespaces=NS))[:1200]})
        image_refs=[]
        for el in xml.xpath(".//wp:inline | .//wp:anchor",namespaces=NS):
            dp=el.find(".//{%s}docPr"%WP)
            blips=el.xpath(".//a:blip",namespaces=NS)
            ext=el.find(".//{%s}extent"%WP)
            for blip in blips:
                rid=blip.get("{%s}embed"%R); target=relmap.get(rid)
                image_refs.append({"relationship_id":rid,"target":target,"name":dp.get("name") if dp is not None else None,
                    "descr":dp.get("descr") if dp is not None else None,
                    "cx":ext.get("cx") if ext is not None else None,"cy":ext.get("cy") if ext is not None else None})
        image_inventory=[]
        for m in media:
            data=z.read(m); entry={"path":m,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
            try:
                im=Image.open(io.BytesIO(data)); entry.update({"format":im.format,"width":im.width,"height":im.height,"mode":im.mode})
            except Exception: entry.update({"format":"unknown"})
            image_inventory.append(entry)
        font_table=[]
        if "word/fontTable.xml" in names:
            ft=etree.fromstring(z.read("word/fontTable.xml"))
            font_table=[e.get(f"{{{W}}}name") for e in ft]
    hash_groups=collections.defaultdict(list)
    for item in image_inventory: hash_groups[item["sha256"]].append(item["path"])
    duplicate_hashes={h:ps for h,ps in hash_groups.items() if len(ps)>1}
    rep={"file":name,"heading_count":len(headings),"heading_samples":headings[:60],"pua_context":pua_context,
         "style_counts":dict(style_counts),"run_font_counts":dict(run_font_counts.most_common(25)),
         "media_files":len(media),"image_inventory":image_inventory,"duplicate_image_hash_groups":duplicate_hashes,
         "image_relationship_references":image_refs,"comment_parts":comment_files,"comments":comments,
         "revisions":revisions,"revision_tag_counts":revision_counts,"revision_like_tag_counts":dict(revision_like_counts),"comment_range_tag_counts":comment_range_counts,"custom_xml_parts":custom,"font_table_names":font_table}
    reports.append(rep)
    md += [f"## {name}","","- Heading 标题段落："+str(len(headings)),
           f"- 媒体文件：{len(media)}；正文图片引用：{len(image_refs)}；SHA-256 重复组：{len(duplicate_hashes)}",
           f"- 批注部件：{comment_files or '无'}；批注文本条数：{len(comments)}",
           f"- 实际修订标签：{revision_counts or '无'}；修订候选前缀标签：{dict(revision_like_counts) or '无'}；可提取修订文本记录：{len(revisions)}；自定义 XML 部件：{custom or '无'}",
           f"- 字体表：{', '.join(font_table) or '无'}",
           "- PUA 上下文："+(json.dumps(pua_context,ensure_ascii=False) if pua_context else "无"),
           "- 批注文本："+(json.dumps(comments,ensure_ascii=False) if comments else "无"),
           "- 修订文本样例："+(json.dumps(revisions[:80],ensure_ascii=False) if revisions else "无"),
           "- 标题样例："]
    md += [f"  - ¶{h['paragraph']} [{h['style']}] {h['text']}" for h in headings[:60]]
    md += ["- 图片引用样例："+json.dumps(image_refs[:30],ensure_ascii=False),""]

out.parent.mkdir(parents=True,exist_ok=True)
out.write_text("\n".join(md),encoding="utf-8")
out.with_suffix(".json").write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding="utf-8")
print(f"Enhanced DOCX audit completed for {len(reports)} documents")
