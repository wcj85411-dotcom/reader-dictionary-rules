#!/usr/bin/env python3
"""Create a deterministic, stratified visual sample of media shared by all three DOCX files."""
import csv, hashlib, io, json, random, sys, zipfile
from collections import defaultdict, Counter
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root=Path(sys.argv[1]); out=Path(sys.argv[2])
docs=[
    "A说文解字可编辑版.docx",
    "A说文解字_段注自改白文本.docx",
    "A说文解字可编辑版（笔记版）.docx",
]
# Read media and create a hash-index across the three source documents.
by_hash=defaultdict(list)
for docname in docs:
    path=root/docname
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.startswith("word/media/"):
                continue
            data=z.read(name)
            digest=hashlib.sha256(data).hexdigest()
            try:
                im=Image.open(io.BytesIO(data))
                fmt=im.format or "unknown"; w,h=im.size
            except Exception:
                fmt="unknown"; w=h=0
            by_hash[digest].append({
                "doc":docname,"path":name,"bytes":len(data),
                "format":fmt,"width":w,"height":h,"data":data
            })

common=[(h,items) for h,items in by_hash.items()
        if {x["doc"] for x in items}==set(docs)]
# One sample per hash, representative item from editable version where possible.
records=[]
for digest,items in common:
    item=next((x for x in items if x["doc"]==docs[0]),items[0])
    w,h=item["width"],item["height"]
    area=w*h
    if item["format"] not in ("PNG","JPEG","GIF","WEBP"):
        bucket="non-raster/unknown"
    elif w==0 or h==0:
        bucket="unreadable"
    elif max(w,h)>=500 or area>=150000:
        bucket="large/scan-or-illustration"
    elif abs(w-h)>max(w,h)*0.18:
        bucket="non-square"
    elif max(w,h)>=120:
        bucket="square-large"
    else:
        bucket="small-square/glyph-candidate"
    records.append({"sha256":digest,"bucket":bucket,"width":w,"height":h,
                    "format":item["format"],"bytes":item["bytes"],"items":items})

# Stratified deterministic sample; retain coverage of all observed visual-size classes.
rng=random.Random(20261223)
quotas={
    "small-square/glyph-candidate":18,
    "square-large":8,
    "non-square":8,
    "large/scan-or-illustration":8,
    "non-raster/unknown":6,
    "unreadable":6,
}
selected=[]
for bucket,quota in quotas.items():
    pool=[r for r in records if r["bucket"]==bucket]
    pool.sort(key=lambda r:r["sha256"])
    rng.shuffle(pool)
    selected.extend(pool[:quota])
# If any class is under quota, top up from remaining common hashes.
seen={r["sha256"] for r in selected}
if len(selected)<54:
    pool=[r for r in records if r["sha256"] not in seen]
    pool.sort(key=lambda r:r["sha256"])
    rng.shuffle(pool)
    selected.extend(pool[:54-len(selected)])

out.mkdir(parents=True,exist_ok=True)
manifest=[]
for n,r in enumerate(selected,1):
    # Prefer source copy in editable version for stable extraction.
    item=next((x for x in r["items"] if x["doc"]==docs[0]),r["items"][0])
    filename=f"sample-{n:03d}-{r['sha256'][:12]}.png"
    try:
        im=Image.open(io.BytesIO(item["data"])).convert("RGBA")
        im.save(out/filename)
        image_status="rendered"
    except Exception:
        filename=""
        image_status="not-renderable"
    manifest.append({
        "sample":n,"sha256":r["sha256"],"bucket":r["bucket"],
        "width":r["width"],"height":r["height"],"format":r["format"],
        "bytes":r["bytes"],"image_file":filename,"status":image_status,
        "source_matches":"; ".join(f"{x['doc']}::{x['path']}" for x in r["items"])
    })

with (out/"sample-manifest.csv").open("w",newline="",encoding="utf-8-sig") as f:
    writer=csv.DictWriter(f,fieldnames=list(manifest[0].keys()) if manifest else
                          ["sample","sha256","bucket","width","height","format","bytes","image_file","status","source_matches"])
    writer.writeheader(); writer.writerows(manifest)

# Contact sheets of 18 thumbnails each; no semantic labels are inferred.
font=ImageFont.load_default()
for page_start in range(0,len(manifest),18):
    page=manifest[page_start:page_start+18]
    cell_w,cell_h=220,190
    sheet=Image.new("RGB",(cell_w*3,cell_h*6),"white")
    draw=ImageDraw.Draw(sheet)
    for j,row in enumerate(page):
        x=(j%3)*cell_w; y=(j//3)*cell_h
        if row["image_file"]:
            im=Image.open(out/row["image_file"]).convert("RGBA")
            im.thumbnail((190,135))
            bg=Image.new("RGBA",(190,135),"white")
            bg.alpha_composite(im,((190-im.width)//2,(135-im.height)//2))
            sheet.paste(bg.convert("RGB"),(x+15,y+5))
        label=f"#{row['sample']} {row['width']}x{row['height']} {row['format']}"
        draw.text((x+5,y+145),label,fill="black",font=font)
        draw.text((x+5,y+160),row["bucket"][:32],fill="black",font=font)
        draw.text((x+5,y+175),row["sha256"][:16],fill="black",font=font)
    sheet.save(out/f"contact-sheet-{page_start//18+1:02d}.jpg",quality=90)

summary={
    "documents":docs,
    "unique_hashes_all_versions":len(by_hash),
    "hashes_shared_by_all_three_versions":len(common),
    "sample_count":len(manifest),
    "bucket_counts":dict(Counter(r["bucket"] for r in records)),
    "sample_bucket_counts":dict(Counter(r["bucket"] for r in selected)),
    "sampling_seed":20261223,
}
(out/"sample-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
(out/"sample-summary.md").write_text(
    "# 三份 DOCX 共同媒体视觉抽样\n\n"+
    f"- 三版共同 SHA-256：{len(common)}\n- 本轮抽样：{len(manifest)} 张（确定性分层抽样）\n"+
    "- 抽样按图片尺寸、长宽比和可解码格式分层；这些类别仅是技术分层，不是语义分类。\n"+
    "- Contact sheet 仅供人工视觉分类，不能自动认定图像内容。\n\n"+
    "## 抽样分层\n"+
    "\n".join(f"- {k}: {v}" for k,v in Counter(r["bucket"] for r in selected).items())+
    "\n\n原始上游图片未写入用户 Git 仓库，仅随本次检查 artifact 提供临时审阅样本。\n",
    encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False))
