#!/usr/bin/env python3
"""Round 11/12 source-document evidence audit; deliberately avoids unsupported scholarly decisions."""
import argparse, csv, json, re, sys, hashlib
from pathlib import Path
from docx import Document
from lxml import etree

def norm(s):
    s = str(s or "")
    s = re.sub(r"[\s\u3000，。；：、！？「」『』（）()《》〈〉【】\[\]“”‘’—…·]", "", s)
    return s.replace("部", "")

def read_csv(path):
    if not path.exists(): return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def rgb(run):
    try:
        c = run.font.color
        if c and c.rgb: return str(c.rgb).upper()
    except Exception: pass
    return ""

def has_pua(s):
    return any(0xE000 <= ord(c) <= 0xF8FF or 0xF0000 <= ord(c) <= 0xFFFFD or 0x100000 <= ord(c) <= 0x10FFFD for c in s)

def inspect_docx(path, entries):
    doc = Document(str(path))
    radicals = {norm(e.get("radical","")) for e in entries}
    current = ""
    by_id = {}
    for pi, p in enumerate(doc.paragraphs, 1):
        txt = p.text or ""
        style = p.style.name if p.style else ""
        if style.startswith("Heading 2") or (txt.strip().endswith("部") and norm(txt) in radicals):
            current = txt.strip()
            continue
        if not txt.strip() or style.startswith("Heading"): continue
        n = norm(txt)
        for e in entries:
            head = norm(e.get("wordhead",""))
            rad = norm(e.get("radical",""))
            if rad == norm(current) and head and n.startswith(head):
                item = by_id.setdefault(str(e["id"]), [])
                colors = [rgb(r) for r in p.runs if r.text]
                bold_runs = sum(1 for r in p.runs if r.text and r.bold is True)
                red_bold = "".join(r.text or "" for r in p.runs if r.text and rgb(r) in ("660000","990000","C00000","FF0000") and r.bold is True)
                xml = p._p.xml
                item.append({
                    "paragraph_index": pi, "heading": current, "paragraph_text": txt,
                    "run_count": len([r for r in p.runs if r.text]),
                    "red_bold_text": red_bold,
                    "red_bold_chars": len(red_bold),
                    "bold_run_count": bold_runs,
                    "colors": ";".join(sorted(set(x for x in colors if x))),
                    "has_drawing": str("w:drawing" in xml or "w:pict" in xml),
                    "has_pua": str(has_pua(txt)),
                    "pua_codepoints": ";".join(sorted({f"U+{ord(c):04X}" for c in txt if has_pua(c)})),
                })
    return by_id

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--layers", required=True)
    ap.add_argument("--word-root", required=True)
    ap.add_argument("--effective-dir", required=True)
    ap.add_argument("--recovery-dir", required=True)
    ap.add_argument("--out", required=True)
    a=ap.parse_args()
    entries=[]
    with Path(a.layers).open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                x=json.loads(line); ident=int(x["id"])
                if 2950 <= ident <= 3932 or 8848 <= ident <= 9833:
                    entries.append({"id":str(ident),"wordhead":x.get("wordhead",""),"radical":x.get("radical",""),"source_text":" | ".join(z.get("source_text","") for z in x.get("text_layers",[]) if z.get("source_text"))})
    if len(entries)!=1969 or len({x["id"] for x in entries})!=1969:
        raise SystemExit(f"round coverage invalid: {len(entries)}")
    root=Path(a.word_root)
    docs=[
      ("editable","A说文解字可编辑版.docx"),
      ("white_text","A说文解字_段注自改白文本.docx"),
      ("notes","A说文解字可编辑版（笔记版）.docx"),
    ]
    maps={}
    for label,fn in docs:
        p=root/fn
        if not p.is_file(): raise SystemExit(f"missing source docx: {p}")
        maps[label]=inspect_docx(p,entries)
    effective=read_csv(Path(a.effective_dir)/"effective-format-source-review-text.csv")
    recovery=read_csv(Path(a.recovery_dir)/"source-extraction-consolidated-review-queue.csv")
    p1=read_csv(Path(a.effective_dir).parent/"integrated-review-index"/"manual-review-batch-P1.csv")
    eff={str(x.get("id","")):x for x in effective}
    rec={str(x.get("json_id","")):x for x in recovery}
    p1ids={str(x.get("json_id","")) for x in p1}
    out=[]
    counts={}
    for e in entries:
        ident=e["id"]; source=e["source_text"]
        ev=eff.get(ident,{})
        recrow=rec.get(ident,{})
        matches={k:v.get(ident,[]) for k,v in maps.items()}
        main=matches["editable"]
        alln=sum(len(v) for v in matches.values())
        marked=ev.get("marked_text","")
        ns,nm=norm(source),norm(marked)
        pua=any(x.get("has_pua")=="True" for vv in matches.values() for x in vv)
        drawing=any(x.get("has_drawing")=="True" for vv in matches.values() for x in vv)
        if not source and not marked and alln==0:
            status="pending_source_mapping"
        elif source and marked and ns==nm:
            status="candidate_format_only_needs_context_check"
        elif alln==0:
            status="pending_unmatched_in_original_docx"
        elif pua:
            status="pending_image_glyph"
        elif drawing:
            status="pending_drawing_context"
        elif len(main)>1:
            status="pending_ambiguous_paragraph_match"
        elif not main:
            status="pending_radical_alias_or_heading_match"
        else:
            status="pending_textual_difference_review"
        counts[status]=counts.get(status,0)+1
        def pack(label):
            vals=matches[label]
            if not vals:return {"paragraph":"","heading":"","red_bold_chars":0,"drawing":"","pua":"","colors":""}
            v=vals[0]
            return {"paragraph":v["paragraph_index"],"heading":v["heading"],"red_bold_chars":v["red_bold_chars"],"drawing":v["has_drawing"],"pua":v["has_pua"],"colors":v["colors"]}
        out.append({
          "round":11 if 2950<=int(ident)<=3932 else 12,"json_id":ident,"wordhead":e["wordhead"],"json_radical":e["radical"],
          "in_p1_queue":str(ident in p1ids),"in_recovery_queue":str(ident in rec),
          "effective_format_status":ev.get("status",""),"similarity":ev.get("similarity",""),
          "source_text":source,"marked_text":marked,
          "editable_match_count":len(main),"white_text_match_count":len(matches["white_text"]),"notes_match_count":len(matches["notes"]),
          "editable_heading":pack("editable")["heading"],"editable_paragraph":pack("editable")["paragraph"],
          "editable_red_bold_chars":pack("editable")["red_bold_chars"],"editable_colors":pack("editable")["colors"],
          "editable_drawing":pack("editable")["drawing"],"editable_pua":pack("editable")["pua"],
          "white_text_heading":pack("white_text")["heading"],"white_text_paragraph":pack("white_text")["paragraph"],
          "notes_heading":pack("notes")["heading"],"notes_paragraph":pack("notes")["paragraph"],
          "status":status,"decision":"not_adjudicated_no_source_text_mutation",
          "evidence_basis":"三份固定版本DOCX的段落、run格式、drawing/PUA结构检查；结合JSON分层及既有格式抽取CSV",
          "rationale":"自动定位和结构证据只用于缩小人工复核范围；不等同于逐页图像核验或学术校勘。",
          "unresolved_reason":"需要对照Word页面/图像、批注、字体映射及版本上下文后才能定字。",
          "original_page_verified":"False",
          "next_action":"逐项查看命中段落在Word中的页面呈现及其图像/批注/字体证据；有明确校勘依据后再裁定。"
        })
    outdir=Path(a.out); outdir.mkdir(parents=True,exist_ok=True)
    write_csv(outdir/"round11-12-original-docx-evidence-audit.csv",out)
    for rnd in (11,12):
        write_csv(outdir/f"round{rnd}-original-docx-evidence-audit.csv",[x for x in out if x["round"]==rnd])
    summary={"round_records":len(out),"unique_ids":len({x["json_id"] for x in out}),"status_counts":counts,
      "p1_candidates":sum(x["in_p1_queue"]=="True" for x in out),"recovery_candidates":sum(x["in_recovery_queue"]=="True" for x in out),
      "records_with_any_docx_match":sum(int(x["editable_match_count"])+int(x["white_text_match_count"])+int(x["notes_match_count"])>0 for x in out),
      "records_with_drawing":sum(x["editable_drawing"]=="True" for x in out),"records_with_pua":sum(x["editable_pua"]=="True" for x in out),
      "academic_adjudications":0,"source_mutations":0,"original_page_verified":0,
      "source_word_commit":"4ca525017d7e5559115fb3134cee2e7d1883f17d",
      "scope_note":"原始DOCX已恢复并完成三版本段落/格式/OOXML结构定位；本报告不宣称页面图像已逐项目视核验，不作无证据学术裁定。"}
    (outdir/"round11-12-original-docx-evidence-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (outdir/"round11-12-original-docx-evidence-report.md").write_text("# 第十一、十二轮原始DOCX证据定位报告\n\n"+"\n".join(f"- {k}: {v}" for k,v in summary.items())+"\n",encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__": main()
