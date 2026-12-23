#!/usr/bin/env python3
"""Render selected PUA glyph outlines to SVG for private visual comparison."""
import sys,json
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen

ROOT=Path(sys.argv[1]); OUT=Path(sys.argv[2]); OUT.mkdir(parents=True,exist_ok=True)
jobs=[
 ("beishida-symbol","北师大说文小篆.ttf","glyph18753","U+F7E4"),
 ("beishida-symbol","北师大说文小篆.ttf","glyph17747","U+F1A4"),
 ("beishida-mac","北师大说文小篆_mac（无法正常显示的，试试这个）.ttf","uniEE90","U+EE90"),
]
manifest=[]
for label,filename,glyph,cp in jobs:
    path=ROOT/"Fonts"/filename
    if not path.exists():
        manifest.append({"font":filename,"glyph":glyph,"codepoint":cp,"error":"font file missing"});continue
    font=TTFont(str(path)); order=font.getGlyphOrder()
    if glyph not in order:
        manifest.append({"font":filename,"glyph":glyph,"codepoint":cp,"error":"glyph missing"});font.close();continue
    glyphset=font.getGlyphSet()
    bounds=BoundsPen(glyphset); glyphset[glyph].draw(bounds)
    pen=SVGPathPen(glyphset); glyphset[glyph].draw(pen)
    if bounds.bounds is None:
        manifest.append({"font":filename,"glyph":glyph,"codepoint":cp,"error":"mapped glyph has no outline","glyph_index":order.index(glyph),"commands":pen.getCommands(),"unitsPerEm":font["head"].unitsPerEm})
        font.close();continue
    x0,y0,x1,y1=bounds.bounds
    width=max(1,x1-x0);height=max(1,y1-y0);pad=max(width,height)*0.12
    vb=f"0 0 {width+2*pad} {height+2*pad}"
    transform=f"translate({pad-x0} {y1+pad}) scale(1,-1)"
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="900" viewBox="{vb}"><rect x="0" y="0" width="{width+2*pad}" height="{height+2*pad}" fill="white"/><path d="{pen.getCommands()}" transform="{transform}" fill="black" fill-rule="evenodd"/></svg>'''
    dest=OUT/f"{cp[2:]}-{glyph}.svg";dest.write_text(svg,encoding="utf-8")
    manifest.append({"font":filename,"glyph":glyph,"codepoint":cp,"svg":dest.name,"bbox":[x0,y0,x1,y1],"unitsPerEm":font["head"].unitsPerEm,"glyph_index":order.index(glyph),"outline_commands":len(pen.getCommands())})
    font.close()
(OUT/"glyph-render-manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(manifest,ensure_ascii=False))
