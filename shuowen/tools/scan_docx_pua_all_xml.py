#!/usr/bin/env python3
"""Whole-package PUA and replacement-character scan for Shuowen DOCX files."""
from __future__ import annotations
import collections, csv, json, re, sys, zipfile
from pathlib import Path
from lxml import etree

ROOT=Path(sys.argv[1]); OUT=Path(sys.argv[2]); OUT.mkdir(parents=True,exist_ok=True)
DOCS=["A说文解字可编辑版.docx","A说文解字_段注自改白文本.docx","A说文解字可编辑版（笔记版）.docx"]
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS={"w":W}
def is_pua(cp):
    return 0xE000<=cp<=0xF8FF or 0xF0000<=cp<=0xFFFFD or 0x100000<=cp<=0x10FFFD
def qname(tag):
    return etree.QName(tag).localname if isinstance(tag,str) else ""
def text_of(el):
    return "".join(el.xpath(".//w:t/text() | .//w:instrText/text() | .//w:delText/text()",namespaces=NS))
rows=[]; summaries=[]
for filename in DOCS:
    path=ROOT/filename
    counts=collections.Counter(); part_counts=collections.Counter(); hits=0; parts=0
    if not path.exists():
        summaries.append({"file":filename,"error":"missing"}); continue
    with zipfile.ZipFile(path) as z:
        for part in z.namelist():
            if not part.endswith(".xml") or "/_rels/" in part: continue
            try: root=etree.fromstring(z.read(part))
            except Exception: continue
            parts+=1
            paras=root.xpath(".//w:p",namespaces=NS)
            if not paras and root.tag.endswith("}p"): paras=[root]
            for pidx,p in enumerate(paras,1):
                ptxt=text_of(p)
                if not ptxt: continue
                runs=p.xpath(".//w:r | self::w:r",namespaces=NS)
                for ridx,run in enumerate(runs,1):
                    rtxt=text_of(run)
                    if not rtxt: continue
                    rpr=run.find("{%s}rPr"%W)
                    rf=rpr.find("{%s}rFonts"%W) if rpr is not None else None
                    fonts={k:rf.get("{%s}%s"%(W,k)) for k in ("ascii","hAnsi","eastAsia","cs")} if rf is not None else {}
                    for ch in rtxt:
                        cp=ord(ch)
                        kind="PUA" if is_pua(cp) else ("REPLACEMENT" if cp==0xFFFD else None)
                        if kind:
                            key=f"U+{cp:04X}"; counts[(kind,key)]+=1; part_counts[part]+=1; hits+=1
                            before=ptxt[max(0,ptxt.find(ch)-60):ptxt.find(ch)]
                            pos=ptxt.find(ch)
                            context=ptxt[max(0,pos-100):min(len(ptxt),pos+101)]
                            rows.append({"file":filename,"part":part,"paragraph_index":pidx,"run_index":ridx,
                                "kind":kind,"codepoint":key,"character":ch,"context":context,
                                "run_font_ascii":fonts.get("ascii"),"run_font_hAnsi":fonts.get("hAnsi"),
                                "run_font_eastAsia":fonts.get("eastAsia"),"run_font_cs":fonts.get("cs")})
    summaries.append({"file":filename,"xml_parts_scanned":parts,"anomaly_occurrences":hits,
        "codepoint_counts":{f"{k[0]}:{k[1]}":v for k,v in sorted(counts.items())},
        "parts_with_anomalies":dict(part_counts)})
with (OUT/"pua-full-scan.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else ["file"]); w.writeheader(); w.writerows(rows)
(OUT/"pua-full-scan.json").write_text(json.dumps({"documents":summaries,"hits":rows},ensure_ascii=False,indent=2),encoding="utf-8")
lines=["# 《说文解字》DOCX 全包 PUA 与替换字符扫描","","扫描范围：三份 DOCX 包内所有可解析 XML 部件（正文、批注、脚注、尾注、页眉页脚及其他 XML 部件）；逐段逐 run 检查 PUA 与 U+FFFD。",""]
for s in summaries:
    lines += [f"## {s['file']}","",f"- XML 部件扫描数：{s.get('xml_parts_scanned',0)}",f"- 异常字符出现次数：{s.get('anomaly_occurrences',0)}","- 编码计数："]
    lines += [f"  - {k}: {v}" for k,v in s.get("codepoint_counts",{}).items()] or ["  - 无"]
    lines += ["- 异常所在 XML 部件："]
    lines += [f"  - {k}: {v}" for k,v in s.get("parts_with_anomalies",{}).items()] or ["  - 无"]
    lines += [""]
lines += ["## 解释边界","","- PUA 码位本身不能说明应替换成哪个汉字。","- 字体属性为空可能表示继承；需结合样式、主题字体、字体表及嵌入字体继续核验。","- 同一码位在不同 XML 部件或版本中可能承担不同用途；必须结合上下文判断。","- 本报告是异常定位清单，不自动修改原文。"]
(OUT/"pua-full-scan.md").write_text("\n".join(lines),encoding="utf-8")
print(f"Scanned {len(summaries)} DOCX files; {len(rows)} anomaly occurrences")
