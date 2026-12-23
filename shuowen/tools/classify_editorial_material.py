#!/usr/bin/env python3
"""Classify editorial notes and locate author-added markers in the notes DOCX.
Privacy-conscious output: metadata, counts, hashes and short excerpts only.
"""
import collections,csv,hashlib,json,re,sys,zipfile
from pathlib import Path
from docx import Document
from lxml import etree
src=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"; NS={"w":W}
path=src/"A说文解字可编辑版（笔记版）.docx"
doc=Document(str(path))
paras=[]; h1=h2=""
for i,p in enumerate(doc.paragraphs,1):
 t=p.text or ""; style=p.style.name if p.style else ""
 if style.startswith("Heading 1") and t.strip(): h1=t.strip(); h2=""
 elif style.startswith("Heading 2") and t.strip(): h2=t.strip()
 paras.append({"paragraph":i,"heading1":h1,"heading2":h2,"style":style,"text":t})
comments=[]; anchors=[]
with zipfile.ZipFile(path) as z:
 names=set(z.namelist())
 root=etree.fromstring(z.read("word/comments.xml"))
 for c in root.xpath(".//w:comment",namespaces=NS):
  cid=c.get("{%s}id"%W); author=c.get("{%s}author"%W,""); date=c.get("{%s}date"%W,"")
  txt="".join(c.xpath(".//w:t/text()",namespaces=NS))
  markers=re.findall(r"(发|疏|笺|赞)\s*[:：]",txt)
  first=re.match(r"\s*(发|疏|笺|赞)\s*[:：]",txt)
  comments.append({"comment_id":cid,"author":author,"date":date,"text":txt,
   "first_label":first.group(1) if first else "无显式标签","all_labels":";".join(markers),
   "text_length":len(txt),"text_sha256":hashlib.sha256(txt.encode()).hexdigest()})
 xml=etree.fromstring(z.read("word/document.xml"))
 body=xml.find(".//{%s}body"%W)
 for pi,p in enumerate(body.xpath("./w:p",namespaces=NS),1):
  ids=[]
  for el in p.xpath(".//w:commentRangeStart | .//w:commentRangeEnd | .//w:commentReference",namespaces=NS):
   v=el.get("{%s}id"%W)
   if v is not None and v not in ids: ids.append(v)
  if ids:
   t="".join(p.xpath(".//w:t/text()",namespaces=NS))
   anchors.append({"paragraph_xml":pi,"comment_ids":";".join(ids),"text_preview":re.sub(r"\s+"," ",t)[:120]})
# Comment inventory
with (out/"editorial-comments-classified.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=["comment_id","author","date","first_label","all_labels","text_length","text_sha256","preview"]); w.writeheader()
 for c in comments:
  w.writerow({k:c[k] for k in ["comment_id","author","date","first_label","all_labels","text_length","text_sha256"]}|{"preview":re.sub(r"\s+"," ",c["text"])[:120]})
# Find authorial labels in main body; preserve full paragraph hashes, only short previews.
terms=["政宇按","章记","按语","系联","夷词说","师说","玉篇系"]
hits=[]
for p in paras:
 found=[term for term in terms if term in p["text"]]
 if found:
  hits.append({"paragraph":p["paragraph"],"heading1":p["heading1"],"heading2":p["heading2"],
   "markers":";".join(found),"text_length":len(p["text"]),
   "text_sha256":hashlib.sha256(p["text"].encode()).hexdigest(),
   "preview":re.sub(r"\s+"," ",p["text"])[:180]})
with (out/"editorial-marker-paragraphs.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=["paragraph","heading1","heading2","markers","text_length","text_sha256","preview"]); w.writeheader(); w.writerows(hits)
with (out/"editorial-comment-anchors.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=["paragraph_xml","comment_ids","text_preview"]); w.writeheader(); w.writerows(anchors)
counts=collections.Counter(c["first_label"] for c in comments)
all_counts=collections.Counter(x for c in comments for x in c["all_labels"].split(";") if x)
authors=collections.Counter(c["author"] for c in comments)
summary={"comments":len(comments),"anchors":len(anchors),"unique_anchored_comment_ids":len({x for a in anchors for x in a["comment_ids"].split(";") if x}),
 "first_label_counts":dict(counts),"all_label_counts":dict(all_counts),"authors":dict(authors),
 "marker_paragraphs":len(hits),"marker_counts":dict(collections.Counter(t for h in hits for t in h["markers"].split(";"))),
 "date_min":min((c["date"] for c in comments if c["date"]),default=""),"date_max":max((c["date"] for c in comments if c["date"]),default=""),
 "short_comments_le20":sum(c["text_length"]<=20 for c in comments),"long_comments_gt200":sum(c["text_length"]>200 for c in comments),
 "total_comment_characters":sum(c["text_length"] for c in comments)}
(out/"editorial-layer-classification-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
lines=["# 笔记版整理者材料分类索引","",f"- 批注总数：{len(comments)}；批注锚点段落：{len(anchors)}；锚定批注 ID：{summary['unique_anchored_comment_ids']}",
 f"- 首标签分类：{json.dumps(dict(counts),ensure_ascii=False)}",
 f"- 批注内全部标签出现次数：{json.dumps(dict(all_counts),ensure_ascii=False)}",
 f"- 作者字段：{json.dumps(dict(authors),ensure_ascii=False)}（不同写法不合并）",
 f"- 正文中含整理者标记的段落：{len(hits)}；标记计数：{json.dumps(summary['marker_counts'],ensure_ascii=False)}",
 f"- 日期范围：{summary['date_min']} 至 {summary['date_max']}",
 f"- 批注总字符数：{summary['total_comment_characters']}；不超过20字：{summary['short_comments_le20']}；超过200字：{summary['long_comments_gt200']}","",
 "## 分类规则","",
 "- 仅按批注开头的“发：/疏：/笺：/赞：”做首标签分类；这不是学术内容判定。",
 "- 一条批注可含多个标签，all_labels 统计全部出现的标签。",
 "- 无显式标签的批注单列，不强行归类。",
 "- 正文标记只输出段落位置、哈希和短预览；完整内容不混入古籍正文。",
 "- 作者“尚 政宇”和“尚政宇”保持两个原始字段，不合并身份。","",
 "## 输出文件","",
 "- editorial-comments-classified.csv：批注标签、作者、日期、长度、哈希和短预览。",
 "- editorial-marker-paragraphs.csv：含整理者标记的正文段落索引。",
 "- editorial-comment-anchors.csv：批注锚点及所在段落。",
 "- editorial-layer-classification-summary.json：汇总统计。",""]
(out/"editorial-layer-classification-report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False))
