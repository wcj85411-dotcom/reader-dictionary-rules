#!/usr/bin/env python3
"""Second-pass structural review: heading map, private-use context, images, notes."""
import collections, json, sys, zipfile
from pathlib import Path
from docx import Document
from lxml import etree

root=Path(sys.argv[1]); out=Path(sys.argv[2])
docs=["A说文解字可编辑版.docx","A说文解字_段注自改白文本.docx","A说文解字可编辑版（笔记版）.docx"]
PUA=lambda cp: 0xE000<=cp<=0xF8FF or 0xF0000<=cp<=0xFFFFD or 0x100000<=cp<=0x10FFFD
reports=[]; md=["# 《说文解字》Word 第二轮结构审阅","","只输出结构、标题样例、私用区字符上下文和媒体/批注统计，不复制全文。",""]
for name in docs:
    path=root/name; doc=Document(str(path))
    headings=[]; pua_context=[]; style_counts=collections.Counter(); run_font_counts=collections.Counter()
    for i,p in enumerate(doc.paragraphs,1):
        txt=p.text or ""; sty=p.style.name if p.style else ""
        style_counts[sty]+=1
        if sty.startswith("Heading") and txt.strip(): headings.append({"paragraph":i,"style":sty,"text":txt[:160]})
        for ch in txt:
            if PUA(ord(ch)):
                pua_context.append({"paragraph":i,"codepoint":f"U+{ord(ch):X}","context":txt[max(0,txt.find(ch)-30):txt.find(ch)+31]})
        for r in p.runs:
            if r.text: run_font_counts[r.font.name or "(inherited/unspecified)"]+=len(r.text)
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        media=[n for n in names if n.startswith("word/media/")]
        comment_files=[n for n in names if n.startswith("word/") and "comment" in n.lower()]
        custom=[n for n in names if n.startswith("customXml/")]
        xml=etree.fromstring(z.read("word/document.xml"))
        ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main","wp":"http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing","a":"http://schemas.openxmlformats.org/drawingml/2006/main"}
        drawing_count=len(xml.xpath(".//w:drawing",namespaces=ns))
        pict_count=len(xml.xpath(".//w:pict",namespaces=ns))
        alt_text=[]
        for el in xml.xpath(".//wp:docPr",namespaces=ns):
            alt_text.append({"name":el.get("name"),"descr":el.get("descr"),"title":el.get("title")})
        font_table=None
        if "word/fontTable.xml" in names:
            ft=etree.fromstring(z.read("word/fontTable.xml"))
            font_table=[e.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}name") for e in ft]
    rep={"file":name,"heading_count":len(headings),"heading_samples":headings[:60],
         "pua_context":pua_context,"style_counts":dict(style_counts),
         "run_font_counts":dict(run_font_counts.most_common(25)),
         "media_files":len(media),"drawing_elements":drawing_count,"legacy_picture_elements":pict_count,
         "comment_parts":comment_files,"custom_xml_parts":custom,"font_table_names":font_table or [],
         "image_alt_text_samples":alt_text[:40]}
    reports.append(rep)
    md += [f"## {name}","",f"- Heading 标题段落：{len(headings)}",
           f"- 图片媒体文件：{len(media)}；Drawing 元素：{drawing_count}；旧式图片元素：{pict_count}",
           f"- 批注部件：{comment_files or '无'}",
           f"- 自定义 XML 部件：{custom or '无'}",
           f"- 字体表：{', '.join(font_table or []) or '无'}",
           f"- 私用区字符上下文：{json.dumps(pua_context,ensure_ascii=False) if pua_context else '无'}",
           "- 标题样例："]
    md += [f"  - ¶{h['paragraph']} [{h['style']}] {h['text']}" for h in headings[:60]]
    md += ["- 图片替代文字样例：",f"  - {json.dumps(alt_text[:20],ensure_ascii=False)}",""]
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text("\n".join(md),encoding="utf-8")
out.with_suffix(".json").write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding="utf-8")
print(f"Second-pass DOCX review completed for {len(reports)} documents")
