#!/usr/bin/env python3
"""Evidence-bounded AI triage for Shuowen editorial discrepancies.

This module never edits source JSON/DOCX and never accepts an AI suggestion as a
final scholarly reading. It creates a resumable, auditable proposal ledger.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ALLOWED_CLASSES = {
    "extraction_or_ocr_error",
    "layer_scope_mismatch",
    "possible_source_omission",
    "possible_source_addition",
    "variant_layer_issue",
    "duan_commentary_issue",
    "punctuation_or_normalization",
    "possible_glyph_or_version_variant",
    "no_material_issue_detected",
    "insufficient_evidence",
}
ALLOWED_EVIDENCE = {
    "upstream_json_main_text",
    "duan_commentary",
    "variants",
    "word_marked_text",
    "word_paragraph_text",
    "structural_diff_metrics",
}
SYSTEM_PROMPT = """你是《说文解字》及段玉裁《说文解字注》的严谨校勘助理。你的任务是对给定字头的文字差异作证据受限的初审，不是凭常识改写古籍。
必须遵守：
1. 严格区分许慎正文、段玉裁注文、异体/古文/籀文记录、整理者标记文本。不得把注文或异体说明并入许慎正文。
2. Word 的颜色、粗体、相似度和差异长度只是检索线索，不是版本权威性证明。
3. 不得补造古文字、篆形、声符、构件或版本来源。没有图像/底本页证据时，不得断言具体字形。
4. 上游 JSON 是待审数据，不自动等于最终正确文本；Word 标记文本也不自动等于底本原文。
5. 只可引用输入材料中明确提供的内容。对不确定处明确说缺什么证据。
6. 不得输出“已定稿”“已修复”等结论。所有结果都是建议，必须待人工复核；不得授权修改源数据。
7. 如果只是提取错误、编码丢失、标点规范化或字段层错配，应指出，不要把它升级成古籍正文异文。
8. 必须逐项返回输入的每个 id，不得遗漏、重复或添加 id。
返回严格 JSON 对象：{"reviews":[...]}，不要 Markdown。每项字段：
id, classification, confidence (0到1), issue_summary, layer_analysis, evidence_refs (仅可用允许的证据标签), candidate_reading (没有建议则空字符串), candidate_change (说明建议变动或“不建议改动”), rationale, missing_evidence, next_action, human_review_required (必须为 true), source_mutation_authorized (必须为 false)。
classification 只能取以下值：
extraction_or_ocr_error, layer_scope_mismatch, possible_source_omission, possible_source_addition, variant_layer_issue, duan_commentary_issue, punctuation_or_normalization, possible_glyph_or_version_variant, no_material_issue_detected, insufficient_evidence。
"""

def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def load_layers(path: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                out[str(row.get("id"))] = row
    return out

def build_candidates(rows: list[dict[str, str]], layers: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    candidates = []
    for row in rows:
        ident = str(row.get("json_id") or row.get("id") or "")
        layer = layers.get(ident)
        if not ident or layer is None:
            candidates.append({
                "id": ident, "wordhead": row.get("wordhead", ""),
                "input_row": row, "layer_record": None,
                "preflight_error": "missing_structured_layer_record",
            })
            continue
        text_layers = layer.get("text_layers") or []
        candidates.append({
            "id": ident,
            "wordhead": layer.get("wordhead", row.get("wordhead", "")),
            "volume": layer.get("volume", row.get("volume", "")),
            "radical": layer.get("radical", row.get("radical", "")),
            "input_row": {
                k: row.get(k, "") for k in (
                    "effective_format_status", "review_tier", "retrieval_priority",
                    "similarity", "json_chars", "marked_chars", "diff_replace_ops",
                    "diff_delete_ops", "diff_insert_ops", "diff_changed_source_chars",
                    "diff_changed_marked_chars", "diff_first_change_offset",
                    "source_text", "marked_text", "paragraph_text",
                )
            },
            "layers": [
                {"sequence": x.get("sequence"), "source_text": x.get("source_text", ""),
                 "duan_commentary": x.get("duan_commentary", "")}
                for x in text_layers
            ],
            "variants": layer.get("variants", []),
            "xuan_note": layer.get("xuan_note", ""),
            "kai_note": layer.get("kai_note", ""),
            "export_status": layer.get("export_status", ""),
            "legacy_merged_explanation": layer.get("legacy_merged_explanation", ""),
            "evidence_scope_note": (
                "本批主要是结构化 JSON 与 Word 标记文本的文字对照；未向模型提供原始页面扫描图，"
                "因此不得对具体篆形、古文字构件或版本底本作最终判断。"
            ),
        })
    return candidates

def digest(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def call_model(batch: list[dict[str, Any]], api_key: str, base_url: str, model: str,
               timeout: int, max_tokens: int) -> list[dict[str, Any]]:
    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": (
                "请审查以下字头。只依据提供证据，特别注意正文/段注/异体分层。"
                "必须为每个输入 id 返回一条 review。输入数据：\n" +
                json.dumps({"records": batch}, ensure_ascii=False)
            )},
        ],
    }
    url = base_url.rstrip("/") + "/chat/completions"
    req = urllib.request.Request(
        url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": "Bearer " + api_key,
                 "Content-Type": "application/json"},
        method="POST",
    )
    last_error = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
            text = result["choices"][0]["message"]["content"]
            parsed = json.loads(text)
            reviews = parsed.get("reviews")
            if not isinstance(reviews, list):
                raise ValueError("model response has no reviews array")
            return reviews
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:2000]
            last_error = RuntimeError(f"HTTP {exc.code}: {body}")
            if exc.code not in (408, 409, 429, 500, 502, 503, 504):
                raise last_error
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, ValueError) as exc:
            last_error = exc
        if attempt < 4:
            time.sleep(min(60, (2 ** attempt) + random.random()))
    raise RuntimeError(f"model request failed after retries: {last_error}")

def validate_reviews(batch: list[dict[str, Any]], reviews: list[dict[str, Any]]) -> list[dict[str, Any]]:
    expected = [str(x["id"]) for x in batch]
    by_id: dict[str, dict[str, Any]] = {}
    for item in reviews:
        ident = str(item.get("id", ""))
        if ident in by_id:
            raise ValueError(f"duplicate model result id: {ident}")
        if ident not in expected:
            raise ValueError(f"unexpected model result id: {ident}")
        if item.get("classification") not in ALLOWED_CLASSES:
            raise ValueError(f"invalid classification for {ident}: {item.get('classification')}")
        refs = item.get("evidence_refs", [])
        if not isinstance(refs, list) or any(x not in ALLOWED_EVIDENCE for x in refs):
            raise ValueError(f"invalid evidence_refs for {ident}")
        confidence = float(item.get("confidence", -1))
        if not 0 <= confidence <= 1:
            raise ValueError(f"invalid confidence for {ident}")
        item["confidence"] = confidence
        item["human_review_required"] = True
        item["source_mutation_authorized"] = False
        by_id[ident] = item
    missing = sorted(set(expected) - set(by_id))
    if missing:
        raise ValueError("model omitted ids: " + ",".join(missing))
    return [by_id[x] for x in expected]

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-csv", required=True)
    ap.add_argument("--layers-jsonl", required=True)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--batch-size", type=int, default=5)
    ap.add_argument("--model", default=os.getenv("AI_REVIEW_MODEL", "gpt-4.1-mini"))
    ap.add_argument("--base-url", default=os.getenv("AI_REVIEW_BASE_URL", "https://api.openai.com/v1"))
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--max-tokens", type=int, default=7000)
    args = ap.parse_args()

    if args.limit < 1 or args.batch_size < 1 or args.batch_size > 10:
        ap.error("--limit must be positive; --batch-size must be 1..10")
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = read_csv(Path(args.input_csv))
    layers = load_layers(Path(args.layers_jsonl))
    candidates = build_candidates(rows, layers)[:args.limit]
    candidate_path = out / "ai-review-candidates.jsonl"
    with candidate_path.open("w", encoding="utf-8") as f:
        for item in candidates:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    manifest = {
        "input_rows": len(rows), "selected_candidates": len(candidates),
        "limit": args.limit, "batch_size": args.batch_size,
        "candidate_sha256": digest(candidates),
        "input_csv": str(args.input_csv), "layers_jsonl": str(args.layers_jsonl),
        "model": args.model, "api_base_url": args.base_url,
        "policy": "AI outputs are advisory only; human adjudication required; no source mutation.",
    }
    (out / "ai-review-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    api_key = os.getenv(args.api_key_env, "").strip()
    results_path = out / "ai-review-results.jsonl"
    errors_path = out / "ai-review-errors.jsonl"
    completed: set[str] = set()
    if results_path.exists():
        with results_path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    completed.add(str(json.loads(line)["id"]))

    pending = [x for x in candidates if str(x["id"]) not in completed and not x.get("preflight_error")]
    errors = []
    if not api_key:
        status = "awaiting_api_key"
        detail = f"未检测到环境变量 {args.api_key_env}；已生成候选队列和输入清单，尚未调用模型。"
    else:
        status = "completed"
        detail = "模型审校已运行；所有结果仍须人工复核，未授权修改原文。"
        with results_path.open("a", encoding="utf-8") as result_file:
            for start in range(0, len(pending), args.batch_size):
                batch = pending[start:start + args.batch_size]
                try:
                    raw = call_model(batch, api_key, args.base_url, args.model,
                                     args.timeout, args.max_tokens)
                    validated = validate_reviews(batch, raw)
                    for candidate, review in zip(batch, validated):
                        record = {
                            "id": str(candidate["id"]),
                            "wordhead": candidate.get("wordhead", ""),
                            "input_sha256": digest(candidate),
                            "model": args.model,
                            "review": review,
                            "review_status": "ai_advisory_pending_human",
                        }
                        result_file.write(json.dumps(record, ensure_ascii=False) + "\n")
                        result_file.flush()
                        completed.add(record["id"])
                except Exception as exc:
                    status = "partial_failure"
                    errors.append({
                        "ids": [str(x["id"]) for x in batch],
                        "error": f"{type(exc).__name__}: {exc}",
                    })
                    with errors_path.open("a", encoding="utf-8") as ef:
                        ef.write(json.dumps(errors[-1], ensure_ascii=False) + "\n")

    preflight_errors = [x for x in candidates if x.get("preflight_error")]
    summary = {
        **manifest, "status": status, "completed_ai_reviews": len(completed),
        "pending_ai_reviews": len(candidates) - len(completed) - len(preflight_errors),
        "preflight_errors": len(preflight_errors), "failed_batches": len(errors),
        "api_key_configured": bool(api_key), "detail": detail,
        "human_adjudication_required": True, "source_mutations": 0,
    }
    (out / "ai-review-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = [
        "# 智能审校初审报告", "",
        f"- 选入候选：{len(candidates)}",
        f"- 模型已审：{len(completed)}",
        f"- 待模型审查：{summary['pending_ai_reviews']}",
        f"- 预检缺层：{len(preflight_errors)}",
        f"- 失败批次：{len(errors)}",
        f"- 模型：{args.model}",
        f"- 状态：{status}",
        f"- 原文修改：0",
        "", detail,
        "", "## 审校边界",
        "",
        "模型只提出问题分类、证据分析和候选读法。模型输出不等于学术定稿；所有项目均要求人工复核。没有底本页面或字形图像时，不得把具体古文字读法判为确定。",
    ]
    (out / "AI-REVIEW-REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if status == "partial_failure":
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
