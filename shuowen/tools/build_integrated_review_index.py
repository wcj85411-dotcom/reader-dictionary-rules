#!/usr/bin/env python3
"""Join effective-format and cross-version recovery evidence without making editorial decisions."""
import collections,csv,json,sys
from pathlib import Path

effective=Path(sys.argv[1]); recovery=Path(sys.argv[2]); out=Path(sys.argv[3])
out.mkdir(parents=True,exist_ok=True)
def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
fmt=read_csv(effective/"effective-format-source-audit.csv")
review_text=read_csv(effective/"effective-format-source-review-text.csv")
review_text_by_id={r["id"]:r for r in review_text}
rec=read_csv(recovery/"source-extraction-consolidated-review-queue.csv")
by_id={r["json_id"]:r for r in rec}
assert len(fmt)==9833, len(fmt)
assert len({r["id"] for r in fmt})==len(fmt)
assert len(rec)==len(by_id), (len(rec), len(by_id))
rows=[]
counts=collections.Counter()
with_ooxml=0
for r in fmt:
    rid=r["id"]
    q=by_id.get(rid,{})
    status=r["status"]
    if status=="exact_normalized":
        tier="normalized_exact_match_spotcheck"
    elif status=="containment":
        tier="boundary_and_scope_review"
    elif status=="sequence_comparison_needed":
        tier="sequence_difference_review"
    elif status=="ambiguous":
        tier="multiple_paragraph_candidates_review"
    elif status=="unmatched":
        tier="cross_version_recovery_review"
    else:
        tier="unclassified_review"
    if q and int(q.get("ooxml_candidate_count") or 0)>0:
        with_ooxml+=1
    row={
      "json_id":rid,"wordhead":r["wordhead"],"volume":r["volume"],"radical":r["radical"],
      "effective_format_status":status,"review_tier":tier,"paragraph":r["paragraph"],
      "candidate_count":r["candidate_count"],"json_chars":r["json_chars"],
      "marked_chars":r["direct_or_inherited_marked_chars"],"near_marked_chars":r["near_marked_chars"],
      "similarity":r["similarity"],"source_sha256":r["source_sha256"],"word_sha256":r["word_sha256"],
      "recovery_paragraph_candidates":q.get("paragraph_candidate_count",""),
      "recovery_ooxml_candidates":q.get("ooxml_candidate_count",""),
      "ooxml_candidate_versions":q.get("ooxml_candidate_versions",""),
      "ooxml_parts":q.get("ooxml_parts",""),"ooxml_has_drawing":q.get("ooxml_has_drawing",""),
      "ooxml_has_pua":q.get("ooxml_has_pua",""),
      "editorial_decision":"pending_manual_review" if status!="exact_normalized" else "not_adjudicated"
    }
    for key in ("diff_normalized_source_chars","diff_normalized_marked_chars","diff_common_prefix","diff_common_suffix","diff_equal_blocks","diff_replace_ops","diff_delete_ops","diff_insert_ops","diff_changed_source_chars","diff_changed_marked_chars","diff_longest_equal_block","diff_first_change_offset"):
        row[key]=r.get(key,"")
    rows.append(row); counts[status]+=1
fields=list(dict.fromkeys(k for row in rows for k in row))
# Retrieval-priority queue for the two large comparison classes. Similarity is
# used only to order inspection, never to accept a reading or mark a row solved.
priority=[]
for row in rows:
    if row["effective_format_status"] not in ("containment","sequence_comparison_needed"):
        continue
    sim=float(row["similarity"] or 0)
    delta=abs(int(row["json_chars"] or 0)-int(row["marked_chars"] or 0))
    band="P1_high_similarity" if sim>=0.90 else ("P2_mid_similarity" if sim>=0.75 else "P3_low_similarity")
    priority.append({**row,"retrieval_priority":band,"length_delta":delta,
                     "priority_rule":"Similarity and length delta only order review; no editorial decision."})
priority.sort(key=lambda x:(-float(x["similarity"] or 0),int(x["length_delta"]),int(x["json_id"])))
p1=[{**r,**review_text_by_id[r["json_id"]]} for r in priority if r["retrieval_priority"]=="P1_high_similarity" and r["json_id"] in review_text_by_id]
with (out/"manual-review-batch-P1.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(p1[0]));w.writeheader();w.writerows(p1)
assert len({r['json_id'] for r in p1}) == len(p1), 'duplicate IDs in P1 queue'
with (out/"shuowen-comparison-priority-queue.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(priority[0]));w.writeheader();w.writerows(priority)
priority_counts=collections.Counter(r["retrieval_priority"] for r in priority)
with (out/"shuowen-integrated-review-index.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
summary={
 "json_entries":len(rows),"effective_format_status_counts":dict(counts),
 "strict_unmatched_rows":counts["unmatched"],"unmatched_with_ooxml_candidates":with_ooxml,
 "unmatched_without_ooxml_candidates":counts["unmatched"]-with_ooxml,
 "recovery_rows_joined":len(rec),"unique_json_ids":len({r["json_id"] for r in rows}),
 "comparison_priority_rows":len(priority),"comparison_priority_bands":dict(priority_counts),
 "policy":"No automatic source restoration, glyph substitution, radical reassignment, or editorial acceptance. Similarity and formatting are retrieval evidence only."
}
assert summary["strict_unmatched_rows"] == counts["unmatched"]
assert summary["unmatched_with_ooxml_candidates"] + summary["unmatched_without_ooxml_candidates"] == summary["strict_unmatched_rows"]
assert sum(counts.values()) == len(rows) == 9833
assert len(priority) == sum(counts[k] for k in ("containment", "sequence_comparison_needed"))
assert sum(priority_counts.values()) == len(priority)
assert len({r["json_id"] for r in rows}) == len(rows)
assert len({r["json_id"] for r in priority}) == len(priority)
(out/"shuowen-integrated-review-index-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
(out/"shuowen-integrated-review-index-report.md").write_text(
 "# 《说文解字》跨审计层总复核索引\n\n"+
 "\n".join(f"- {k}: {v}" for k,v in summary.items())+
 "\n\n本索引只合并证据，不自动恢复原文、不替换字形、不重分部首，也不把相似度或格式标记视为校勘结论。\n",encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False,indent=2))
