#!/usr/bin/env python3
"""Audit every relationship-backed media reference in all Word XML parts.

Unlike the earlier a:blip-only pass, this scans r:id/r:embed/r:link attributes
in every XML part, including document.xml, VML, text boxes and AlternateContent.
"""
import csv, hashlib, json, sys, zipfile
from pathlib import Path, PurePosixPath
from lxml import etree

R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
DOCS = [
    ("editable", "A说文解字可编辑版.docx"),
    ("duanzhu", "A说文解字_段注自改白文本.docx"),
    ("notes", "A说文解字可编辑版（笔记版）.docx"),
]
MEDIA_ATTRS = {f"{{{R}}}id", f"{{{R}}}embed", f"{{{R}}}link"}

def resolve(base, target):
    if target.startswith("/"):
        parts = list(PurePosixPath(target.lstrip("/")).parts)
    else:
        parts = list((PurePosixPath(base) / target).parts)
    out = []
    for part in parts:
        if part == "..":
            if out: out.pop()
        elif part not in ("", "."):
            out.append(part)
    return "/".join(out)

def main():
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    refs, inventories = [], []
    for version, filename in DOCS:
        with zipfile.ZipFile(root / filename) as z:
            names = set(z.namelist())
            media = {n: hashlib.sha256(z.read(n)).hexdigest()
                     for n in names if n.startswith("word/media/")}
            used = set()
            for part in sorted(n for n in names if n.endswith(".xml") and "/_rels/" not in n):
                relpart = str(PurePosixPath(part).parent / "_rels" / (PurePosixPath(part).name + ".rels"))
                if relpart not in names:
                    continue
                try:
                    xml = etree.fromstring(z.read(part))
                    relxml = etree.fromstring(z.read(relpart))
                except Exception:
                    continue
                rels = {}
                for rel in relxml:
                    target = resolve(str(PurePosixPath(part).parent), rel.get("Target", ""))
                    if target in media:
                        rels[rel.get("Id")] = target
                if not rels:
                    continue
                for node in xml.iter():
                    for attr, rid in node.attrib.items():
                        if attr not in MEDIA_ATTRS or rid not in rels:
                            continue
                        target = rels[rid]
                        used.add(target)
                        p = node
                        while p is not None and p.tag != f"{{{W}}}p":
                            p = p.getparent()
                        context = "".join(p.xpath(".//w:t/text()", namespaces={"w": W}))[:1200] if p is not None else ""
                        refs.append({
                            "version": version, "xml_part": part, "relationship_id": rid,
                            "media_path": target, "sha256": media[target],
                            "element": etree.QName(node).localname,
                            "attribute": etree.QName(attr).localname,
                            "context": context,
                        })
            for path, digest in media.items():
                inventories.append({
                    "version": version, "media_path": path, "sha256": digest,
                    "referenced_by_any_xml_relationship": path in used,
                })
    fields = ["version", "xml_part", "relationship_id", "media_path", "sha256", "element", "attribute", "context"]
    with (out / "all-xml-media-relationship-references.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(refs)
    with (out / "all-xml-media-inventory.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["version", "media_path", "sha256", "referenced_by_any_xml_relationship"]); w.writeheader(); w.writerows(inventories)
    orphan = [x for x in inventories if not x["referenced_by_any_xml_relationship"]]
    summary = {
        "relationship_reference_rows": len(refs),
        "media_files": len(inventories),
        "referenced_media_files": len(inventories) - len(orphan),
        "unreferenced_media_files": len(orphan),
        "unreferenced_by_version": {v: sum(x["version"] == v for x in orphan) for v, _ in DOCS},
        "unreferenced_files": orphan,
        "element_attribute_counts": {},
    }
    for x in refs:
        k = x["element"] + "@" + x["attribute"]
        summary["element_attribute_counts"][k] = summary["element_attribute_counts"].get(k, 0) + 1
    (out / "all-xml-media-relationship-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "all-xml-media-relationship-summary.md").write_text(
        "# All-XML media relationship audit\n\n"
        f"- Relationship references: {len(refs)}\n- Media files: {len(inventories)}\n"
        f"- Referenced media files: {len(inventories)-len(orphan)}\n- Unreferenced media files: {len(orphan)}\n\n"
        "## Unreferenced media\n\n" +
        "".join(f"- {x['version']}: `{x['media_path']}` — SHA-256 `{x['sha256']}`\n" for x in orphan) +
        "\n## Element/attribute counts\n\n" +
        "".join(f"- `{k}`: {v}\n" for k, v in sorted(summary["element_attribute_counts"].items())),
        encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "unreferenced_files"}, ensure_ascii=False))

if __name__ == "__main__":
    main()

# Audit entry point: this module is invoked by the shuowen-image-crosswalk workflow.
