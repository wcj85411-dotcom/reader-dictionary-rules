#!/usr/bin/env python3
"""Inspect DOCX font declarations, theme inheritance, embedded-font relationships, and PUA cmap subtables."""
from __future__ import annotations
import json, sys, zipfile
from pathlib import Path
from lxml import etree
from fontTools.ttLib import TTFont

ROOT=Path(sys.argv[1]); OUT=Path(sys.argv[2]); OUT.mkdir(parents=True,exist_ok=True)
DOCS=["A说文解字可编辑版.docx","A说文解字_段注自改白文本.docx","A说文解字可编辑版（笔记版）.docx"]
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL="http://schemas.openxmlformats.org/package/2006/relationships"
A="http://schemas.openxmlformats.org/drawingml/2006/main"
NS={"w":W,"r":R,"a":A}
TARGETS={0xF7E4,0xF582,0xF1A4,0xEE90,0xF0353,0xF5300,0x1019B9,0xF94A4,0x105A7E,0xF071F,0xF2D58,0x101DD1,0xF0375,0xF04EF,0xF8B7A}
def parse(z,name):
    try:return etree.fromstring(z.read(name))
    except Exception:return None
def attrs(el):
    if el is None:return {}
    return {etree.QName(k).localname:v for k,v in el.attrib.items()}
def fonts(el):
    if el is None:return {}
    return attrs(el)
def pua_runs(root):
    out=[]
    for pidx,p in enumerate(root.xpath(".//w:p",namespaces=NS),1):
        ptxt="".join(p.xpath(".//w:t/text() | .//w:instrText/text()",namespaces=NS))
        for run in p.xpath(".//w:r",namespaces=NS):
            txt="".join(run.xpath(".//w:t/text() | .//w:instrText/text()",namespaces=NS))
            cps=[f"U+{ord(ch):04X}" for ch in txt if ord(ch) in TARGETS]
            if cps:
                rpr=run.find("{%s}rPr"%W); rf=rpr.find("{%s}rFonts"%W) if rpr is not None else None
                out.append({"paragraph":pidx,"codepoints":cps,"context":ptxt[:240],"rFonts":fonts(rf)})
    return out
reports=[]
for filename in DOCS:
    path=ROOT/filename
    if not path.exists():reports.append({"file":filename,"error":"missing"});continue
    with zipfile.ZipFile(path) as z:
        names=set(z.namelist())
        ft=parse(z,"word/fontTable.xml")
        font_entries=[]
        if ft is not None:
            for f in ft.xpath(".//w:font",namespaces=NS):
                item={"name":f.get("{%s}name"%W),"altName":None,"family":None,"charset":None,"pitch":None,"embeddings":{}}
                for child in f:
                    local=etree.QName(child).localname
                    if local=="altName":item["altName"]=child.get("{%s}val"%W)
                    elif local=="family":item["family"]=child.get("{%s}val"%W)
                    elif local=="charset":item["charset"]=child.get("{%s}val"%W)
                    elif local=="pitch":item["pitch"]=child.get("{%s}val"%W)
                    elif local.startswith("embed"):
                        item["embeddings"][local]=attrs(child)
                font_entries.append(item)
        st=parse(z,"word/styles.xml")
        defaults={}
        styles=[]
        if st is not None:
            dd=st.find(".//{%s}docDefaults"%W)
            if dd is not None:
                rp=dd.find(".//{%s}rPr"%W); defaults=fonts(rp.find("{%s}rFonts"%W) if rp is not None else None)
            for s in st.xpath(".//w:style",namespaces=NS):
                rp=s.find("{%s}rPr"%W); rf=rp.find("{%s}rFonts"%W) if rp is not None else None
                styles.append({"styleId":s.get("{%s}styleId"%W),"type":s.get("{%s}type"%W),
                    "name":(s.find("{%s}name"%W).get("{%s}val"%W) if s.find("{%s}name"%W) is not None else None),
                    "rFonts":fonts(rf)})
        theme=parse(z,"word/theme/theme1.xml")
        theme_fonts={}
        if theme is not None:
            for el in theme.xpath(".//a:themeElements/a:fontScheme/*",namespaces=NS):
                theme_fonts[etree.QName(el).localname]={"latin":attrs(el.find("{%s}latin"%A)),
                    "ea":attrs(el.find("{%s}ea"%A)),"cs":attrs(el.find("{%s}cs"%A))}
        settings=parse(z,"word/settings.xml")
        setting_info={}
        if settings is not None:
            for local in ("themeFontLang","embedTrueTypeFonts","doNotEmbedSystemFonts","saveSubsetFonts","defaultTabStop"):
                els=settings.xpath(f".//w:{local}",namespaces=NS)
                if els:setting_info[local]=[attrs(x) for x in els]
        relroot=parse(z,"word/_rels/fontTable.xml.rels")
        rels={}
        if relroot is not None:
            for rel in relroot:
                rels[rel.get("Id")]={"type":rel.get("Type"),"target":rel.get("Target"),"mode":rel.get("TargetMode")}
        embedded=[n for n in z.namelist() if n.startswith("word/fonts/")]
        doc=parse(z,"word/document.xml")
        reports.append({"file":filename,"font_table_entries":font_entries,"doc_defaults_rFonts":defaults,
            "styles_with_rFonts":[x for x in styles if x["rFonts"]],"theme_fonts":theme_fonts,
            "settings":setting_info,"font_relationships":rels,"embedded_font_parts":[{"name":n,"bytes":len(z.read(n))} for n in embedded],
            "pua_runs":pua_runs(doc) if doc is not None else []})
font_results=[]
font_dir=ROOT/"Fonts"
for fp in sorted(font_dir.glob("*")):
    if fp.suffix.lower() not in (".ttf",".otf",".ttc"):continue
    try:
        ft=TTFont(str(fp),fontNumber=0,lazy=False)
        rows=[]
        for sub in ft["cmap"].tables:
            matches={f"U+{cp:04X}":sub.cmap[cp] for cp in TARGETS if cp in sub.cmap}
            if matches:rows.append({"platform":sub.platformID,"encoding":sub.platEncID,"format":sub.format,
                "isUnicode":sub.isUnicode(),"matches":matches})
        font_results.append({"file":fp.name,"all_subtable_target_matches":rows})
        ft.close()
    except Exception as e:font_results.append({"file":fp.name,"error":repr(e)})
data={"documents":reports,"font_subtable_matches":font_results}
(OUT/"docx-font-inheritance.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
lines=["# DOCX 字体继承、嵌入字体与全 cmap 子表检查","","本报告检查字体表、样式默认值、主题字体、settings、字体关系及所有 cmap 子表中的目标 PUA 直接码位映射。",""]
for d in reports:
    lines += [f"## {d['file']}","",f"- 字体表条目：{len(d.get('font_table_entries',[]))}",f"- 文档默认 rFonts：{d.get('doc_defaults_rFonts',{})}",f"- 带直接 rFonts 的样式：{len(d.get('styles_with_rFonts',[]))}",f"- 主题字体：{d.get('theme_fonts',{})}",f"- 嵌入字体部件：{d.get('embedded_font_parts',[])}",f"- 字体关系：{d.get('font_relationships',{})}",f"- 目标 PUA run：{len(d.get('pua_runs',[]))}",""]
lines += ["## 字体文件的全 cmap 子表目标码位匹配",""]
for f in font_results:lines += [f"### {f['file']}",json.dumps(f.get("all_subtable_target_matches",[]),ensure_ascii=False),""]
(OUT/"docx-font-inheritance.md").write_text("\n".join(lines),encoding="utf-8")
print(f"Inspected {len(reports)} DOCX files and {len(font_results)} fonts")
