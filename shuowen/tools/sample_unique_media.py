#!/usr/bin/env python3
"""Deterministically sample media hashes unique to each of three upstream DOCX versions."""
import csv, hashlib, io, json, random, sys, zipfile
from collections import defaultdict, Counter
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root, out = Path(sys.argv[1]), Path(sys.argv[2])
docs = [
 "A说文解字可编辑版.docx",
 "A说文解字_段注自改白文本.docx",
 "A说文解字可编辑版（笔记版）.docx",
]
by_hash = defaultdict(list)
for doc in docs:
 with zipfile.ZipFile(root/doc) as z:
  for name in z.namelist():
   if name.startswith("word/media/"):
    data=z.read(name); digest=hashlib.sha256(data).hexdigest()
    try:
     im=Image.open(io.BytesIO(data)); fmt=im.format or "unknown"; w,h=im.size
    except Exception:
     fmt="unknown"; w=h=0
    by_hash[digest].append({"doc":doc,"path":name,"data":data,"format":fmt,"w":w,"h":h,"bytes":len(data)})
out.mkdir(parents=True,exist_ok=True)
rng=random.Random(20261224)
quotas={docs[0]:24, docs[1]:20, docs[2]:24}
selected=[]
for doc,quota in quotas.items():
 unique=[(d,items[0]) for d,items in by_hash.items() if len({x["doc"] for x in items})==1 and items[0]["doc"]==doc]
 # Stable hash ordering then seeded shuffle. The 20-item middle version is exhaustively reviewed.
 unique.sort(key=lambda x:x[0]); rng.shuffle(unique)
 chosen=unique if doc==docs[1] else unique[:quota]
 for digest,item in chosen:
  w,h=item["w"],item["h"]
  if item["format"] not in ("PNG","JPEG","GIF","WEBP"): bucket="non-raster-or-unknown"
  elif not w or not h: bucket="unreadable"
  elif max(w,h)>=500 or w*h>=150000: bucket="large"
  elif abs(w-h)>max(w,h)*0.18: bucket="non-square"
  elif max(w,h)>=120: bucket="square-medium"
  else: bucket="small-square"
  selected.append((doc,digest,item,bucket))
manifest=[]
for n,(doc,digest,item,bucket) in enumerate(selected,1):
 filename=""
 status="not-renderable"
 try:
  im=Image.open(io.BytesIO(item["data"])).convert("RGBA")
  filename=f"unique-{n:03d}-{digest[:12]}.png"; im.save(out/filename); status="rendered"
 except Exception: pass
 manifest.append({"sample":n,"version":doc,"sha256":digest,"bucket":bucket,"width":item["w"],"height":item["h"],"format":item["format"],"bytes":item["bytes"],"image_file":filename,"status":status,"source":item["path"]})
with (out/"unique-media-manifest.csv").open("w",newline="",encoding="utf-8-sig") as f:
 w=csv.DictWriter(f,fieldnames=list(manifest[0])); w.writeheader(); w.writerows(manifest)
font=ImageFont.load_default()
for start in range(0,len(manifest),18):
 page=manifest[start:start+18]; sheet=Image.new("RGB",(660,1140),"white"); draw=ImageDraw.Draw(sheet)
 for j,row in enumerate(page):
  x=(j%3)*220; y=(j//3)*190
  if row["image_file"]:
   im=Image.open(out/row["image_file"]).convert("RGBA"); im.thumbnail((190,130))
   bg=Image.new("RGBA",(190,130),"white"); bg.alpha_composite(im,((190-im.width)//2,(130-im.height)//2)); sheet.paste(bg.convert("RGB"),(x+15,y+4))
  short={"A说文解字可编辑版.docx":"editable","A说文解字_段注自改白文本.docx":"duanzhu","A说文解字可编辑版（笔记版）.docx":"notes"}[row["version"]]
  draw.text((x+5,y+140),f'#{row["sample"]} {short} {row["width"]}x{row["height"]}',fill="black",font=font)
  draw.text((x+5,y+157),f'{row["format"]} / {row["bucket"]}',fill="black",font=font)
  draw.text((x+5,y+174),row["sha256"][:16],fill="black",font=font)
 sheet.save(out/f"unique-contact-{start//18+1:02d}.jpg",quality=90)
counts=Counter(r["version"] for r in manifest)
summary={"unique_hashes_by_version":{d:sum(1 for items in by_hash.values() if len({x["doc"] for x in items})==1 and items[0]["doc"]==d) for d in docs},"sampled_by_version":dict(counts),"sample_count":len(manifest),"rendered":sum(r["status"]=="rendered" for r in manifest),"sampling_seed":20261224,"bucket_counts":dict(Counter(r["bucket"] for r in manifest))}
(out/"unique-media-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
(out/"unique-media-summary.md").write_text("# 三版独有媒体抽样\\n\\n"+f"- 独有哈希总数：{sum(summary['unique_hashes_by_version'].values())}\\n- 抽样总数：{len(manifest)}\\n- 成功渲染：{summary['rendered']}\\n"+"\\n".join(f"- {d}: 独有 {summary['unique_hashes_by_version'][d]}，抽样 {counts[d]}" for d in docs)+"\\n\\n段注自改白文本独有媒体共 20 项，全部纳入；另外两版按固定种子抽样。技术分层不等于语义分类。原始媒体仅随临时 artifact 提供，不写入仓库。\\n",encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False))
