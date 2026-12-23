#!/usr/bin/env python3
"""Read-only inspection of upstream Shuowen fonts and DOCX structure."""
from __future__ import annotations
import collections, json, sys, zipfile
from pathlib import Path
from fontTools.ttLib import TTFont
from docx import Document

ROOT=Path(sys.argv[1])
OUT=Path(sys.argv[2])
FONT_DIR=ROOT/"Fonts"
DOCS=[
    "A说文解字可编辑版.docx",
    "A说文解字_段注自改白文本.docx",
    "A说文解字可编辑版（笔记版）.docx",
]
PUA_RANGES=[(0xE000,0xF8FF),(0xF0000,0xFFFFD),(0x100000,0x10FFFD)]

def is_pua(cp):
    return any(a<=cp<=b for a,b in PUA_RANGES)

lines=["# 《说文解字》字体与 Word 文档只读检查","",
       "> 本报告只检查公开上游文件的字体字符映射和 DOCX 结构，不复制字体或文档内容。", ""]
font_reports=[]
def outline_summary(font, glyph_name):
    """Return a compact, non-rendering outline description where supported."""
    result={"glyph_name":glyph_name}
    try:
        if "glyf" in font:
            glyf=font["glyf"]
            if glyph_name not in glyf:
                return result
            g=glyf[glyph_name]
            result.update({"outline_table":"glyf",
                           "number_of_contours":getattr(g,"numberOfContours",None),
                           "xMin":getattr(g,"xMin",None),"yMin":getattr(g,"yMin",None),
                           "xMax":getattr(g,"xMax",None),"yMax":getattr(g,"yMax",None)})
            if getattr(g,"numberOfContours",0) >= 0:
                try:
                    g.expand(glyf)
                    result["points"]=len(getattr(g,"coordinates",[]))
                except Exception:
                    result["points"]=None
            return result
        from fontTools.pens.boundsPen import BoundsPen
        glyph_set=font.getGlyphSet()
        pen=BoundsPen(glyph_set)
        glyph_set[glyph_name].draw(pen)
        result.update({"outline_table":"CFF-or-other-glyphset","bounds":pen.bounds})
    except Exception as e:
        result["outline_error"]=repr(e)
    return result

for fp in sorted(FONT_DIR.glob("*")):
    if fp.suffix.lower() not in (".ttf",".otf",".ttc"): continue
    try:
        font=TTFont(str(fp), fontNumber=0, lazy=False)
        cmap={}
        subtables=[]
        for table in font["cmap"].tables:
            entry={"platform_id":table.platformID,"encoding_id":table.platEncID,
                   "format":table.format,"language":getattr(table,"language",None),
                   "is_unicode":bool(table.isUnicode()),"character_count":len(table.cmap),
                   "U+E843":table.cmap.get(0xE843)}
            subtables.append(entry)
            if table.isUnicode():
                cmap.update(table.cmap)
        pua={cp:name for cp,name in cmap.items() if is_pua(cp)}
        e843_name=cmap.get(0xE843)
        e843_outline=outline_summary(font,e843_name) if e843_name else None
        report={"file":fp.name,"bytes":fp.stat().st_size,
                "glyph_count":font["maxp"].numGlyphs if "maxp" in font else None,
                "unicode_cmap_entries":len(cmap),"pua_entries":len(pua),
                "cmap_subtables":subtables,
                "U+E843":e843_name,"glyph_for_U+E843":e843_name,
                "U+E843_outline":e843_outline,
                "pua_mappings":{f"U+{cp:04X}":gn for cp,gn in sorted(pua.items())}}
        font_reports.append(report)
        lines += [f"## 字体：{fp.name}","",
                  f"- 文件大小：{fp.stat().st_size:,} bytes",
                  f"- Glyph 总数：{report['glyph_count']}",
                  f"- Unicode cmap 字符数：{len(cmap):,}",
                  f"- 私用区映射数：{len(pua):,}",
                  f"- U+E843 映射：{e843_name or '未映射'}",
                  f"- U+E843 轮廓摘要：{json.dumps(e843_outline,ensure_ascii=False) if e843_outline else '无映射'}",
                  "- cmap 子表："]
        lines += [f"  - platform={t['platform_id']} encoding={t['encoding_id']} format={t['format']} unicode={t['is_unicode']} chars={t['character_count']} U+E843={t['U+E843']}" for t in subtables]
        lines += ["- 私用区映射（完整清单见 JSON）：",
                  ", ".join(f"U+{cp:04X}→{gn}" for cp,gn in sorted(pua.items()) if cp in (0xE843,)) or ("无" if not pua else f"共 {len(pua)} 项，详见 JSON"),""]
        font.close()
    except Exception as e:
        lines += [f"## 字体：{fp.name}","","- 解析失败："+repr(e),""]
doc_reports=[]
for name in DOCS:
    path=ROOT/name
    if not path.exists():
        lines += [f"## Word：{name}","","- 文件缺失",""]
        continue
    doc=Document(str(path))
    style_counts=collections.Counter()
    font_counts=collections.Counter()
    pua_chars=collections.Counter()
    replacement=[]
    e843_runs=[]
    char_count=0
    para_texts=[]
    for pidx,p in enumerate(doc.paragraphs,1):
        txt=p.text or ""
        char_count += len(txt)
        if txt: style_counts[p.style.name if p.style else "(no style)"] += 1
        para_texts.append(txt)
        for ch in txt:
            if is_pua(ord(ch)): pua_chars[f"U+{ord(ch):04X}"] += 1
            if ord(ch)==0xFFFD: replacement.append(pidx)
        for run in p.runs:
            if run.text:
                fn=run.font.name or "(inherited/unspecified)"
                font_counts[fn]+=len(run.text)
                if "\uE843" in run.text:
                    e843_runs.append({"paragraph":pidx,"font":fn,"text":run.text[:80]})
    table_count=len(doc.tables)
    alltext="\n".join(para_texts)
    try:
        with zipfile.ZipFile(path) as z:
            media=[x for x in z.namelist() if x.startswith("word/media/")]
            comments=[x for x in z.namelist() if "comments" in x.lower()]
            footnotes=[x for x in z.namelist() if "footnotes" in x.lower()]
            endnotes=[x for x in z.namelist() if "endnotes" in x.lower()]
            document_xml=z.read("word/document.xml").decode("utf-8","replace")
            tracked=document_xml.count("<w:ins") + document_xml.count("<w:del")
    except Exception:
        media=[]; comments=[]; footnotes=[]; endnotes=[]; tracked=0
    rep={"file":name,"bytes":path.stat().st_size,"paragraphs":len(doc.paragraphs),
         "tables":table_count,"sections":len(doc.sections),"characters_paragraph_text":char_count,
         "nonempty_paragraphs":sum(bool(x.strip()) for x in para_texts),
         "styles":dict(style_counts.most_common(30)),"run_font_character_counts":dict(font_counts.most_common(30)),
         "pua_counts":dict(pua_chars),"U+FFFD_paragraphs":replacement[:100],
         "U+E843_runs":e843_runs[:100],"embedded_media_files":len(media),
         "comments_parts":len(comments),"footnotes_parts":len(footnotes),"endnotes_parts":len(endnotes),
         "tracked_change_tags":tracked}
    doc_reports.append(rep)
    lines += [f"## Word：{name}","",
              f"- 文件大小：{rep['bytes']:,} bytes",
              f"- 段落：{rep['paragraphs']:,}；非空段落：{rep['nonempty_paragraphs']:,}",
              f"- 表格：{table_count}；节：{len(doc.sections)}；段落文本字符数：{char_count:,}",
              f"- 嵌入媒体：{len(media)}；批注部件：{len(comments)}；脚注部件：{len(footnotes)}；尾注部件：{len(endnotes)}",
              f"- 修订标记（插入/删除）数量：{tracked}",
              "- 段落样式（前30）：",
              *[f"  - {k}: {v}" for k,v in style_counts.most_common(30)],
              "- 字体使用（按字符数前30）：",
              *[f"  - {k}: {v}" for k,v in font_counts.most_common(30)],
              f"- 私用区字符：{dict(pua_chars) or '无'}",
              f"- U+FFFD 所在段落：{replacement[:50] or '无'}",
              f"- U+E843 所在 run：{e843_runs[:20] or '无'}",""]

OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text("\n".join(lines),encoding="utf-8")
(OUT.with_suffix(".json")).write_text(json.dumps({"fonts":font_reports,"documents":doc_reports},ensure_ascii=False,indent=2),encoding="utf-8")
print(f"Font/DOCX inspection completed: {len(font_reports)} fonts, {len(doc_reports)} documents")
