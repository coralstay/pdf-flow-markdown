#!/usr/bin/env python3
# ---
# title: scripts/eval_flow_benchmark
# description: 'OmniDocBench 정렬 및 문맥 흐름 전용 정량 평가 지표(text_score, reading_order_score, furniture_leak_rate, table_score, formula_score, cross_page_stitch_f1)를 계산하는 무의존 채점 하네스'
# authors: [coralstay]
# license: Apache-2.0
# status: draft
# created_date: '2026-12-19'
# updated_date: '2026-12-19'
# ---
# [왜] 3단계 ADR-0002의 후보 엔진 통제 비교가 주관적 육안 판정에 빠지지 않도록 동일 flow.ir.v1 출력에 대해 재현 가능한 정량 점수를 자동 산출해야 한다.
# [동작] 정답(gold)과 예측(pred) flow.ir.v1 문서를 검증한 뒤 읽기 순서대로 블록을 순회해 텍스트 편집 거리, 블록 읽기 순서 거리·인접 일치율, 비흐름 장식 혼입률, 표 셀 유사도, 수식 토큰 유사도, 교차 페이지 봉합 F1, 종합 점수를 JSON으로 출력한다.
# [확인] python3 scripts/eval_flow_benchmark.py <gold.json> <pred.json> 및 scripts/test_eval_benchmark.py로 검증한다.
# [한계] table_score와 formula_score는 Python 표준 라이브러리 기반 결정론적 프록시 지표이며, 공식 HTML TEDS 및 LaTeX 시각 렌더링 기반 CDM은 별도 벤치마크 가상 환경에서 교차 검증한다.
"""OmniDocBench 정렬 + 문맥 흐름 전용 무의존 채점 하네스."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_flow_ir as validator  # noqa: E402

RE_WS = re.compile(r"\s+")
RE_LATEX_TOKEN = re.compile(r"\\[A-Za-z]+|[0-9]+|[A-Za-z]|[^\s]")


def _norm_text(text: str) -> str:
    return RE_WS.sub(" ", text).strip()


def levenshtein_distance(seq_a: Sequence[Any], seq_b: Sequence[Any]) -> int:
    """두 시퀀스(문자열 또는 토큰/블록 목록) 간 Levenshtein 편집 거리를 계산한다."""
    if len(seq_a) < len(seq_b):
        seq_a, seq_b = seq_b, seq_a
    if not seq_b:
        return len(seq_a)
    prev = list(range(len(seq_b) + 1))
    for i, elem_a in enumerate(seq_a, start=1):
        curr = [i]
        for j, elem_b in enumerate(seq_b, start=1):
            cost = 0 if elem_a == elem_b else 1
            curr.append(min(curr[-1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def normalized_edit_distance(seq_a: Sequence[Any], seq_b: Sequence[Any]) -> float:
    """정규화 편집 거리(0.0..1.0, 낮을수록 일치)를 반환한다."""
    denom = max(len(seq_a), len(seq_b))
    if denom == 0:
        return 0.0
    return levenshtein_distance(seq_a, seq_b) / denom


def _block_sort_key(block: dict[str, Any]) -> tuple[int, float, float, str]:
    provs = block.get("provenance") or []
    if not provs:
        return (0, 0.0, 0.0, str(block.get("block_id", "")))
    first = min(provs, key=lambda p: (p["page_no"], p["bbox"]["t"], p["bbox"]["l"]))
    return (first["page_no"], first["bbox"]["t"], first["bbox"]["l"], str(block["block_id"]))


def ordered_body_blocks(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """ADR-0001 읽기 순서 순회 규칙대로 body 계층 블록 목록을 반환한다."""
    blocks_by_id = {b["block_id"]: b for b in doc["blocks"]}
    groups_by_id = {g["group_id"]: g for g in doc["reading_order"]["groups"]}
    result: list[dict[str, Any]] = []
    seen_groups: set[str] = set()

    def group_sort_key(gid: str) -> tuple[int, float, float, str]:
        sub = collect_blocks(gid, set())
        if not sub:
            return (0, 0.0, 0.0, gid)
        return min(_block_sort_key(b) for b in sub)

    def collect_blocks(gid: str, visited: set[str]) -> list[dict[str, Any]]:
        if gid in visited or gid not in groups_by_id:
            return []
        visited.add(gid)
        acc: list[dict[str, Any]] = []
        for item in groups_by_id[gid]["items"]:
            if item["ref_kind"] == "block" and item["ref_id"] in blocks_by_id:
                acc.append(blocks_by_id[item["ref_id"]])
            elif item["ref_kind"] == "group":
                acc.extend(collect_blocks(item["ref_id"], visited))
        return acc

    def walk(gid: str) -> None:
        if gid in seen_groups or gid not in groups_by_id:
            return
        seen_groups.add(gid)
        group = groups_by_id[gid]
        items = list(group["items"])
        if group["group_type"] == "ordered":
            items.sort(key=lambda it: it["index"])
        else:
            def item_key(it: dict[str, Any]) -> tuple[int, float, float, str]:
                if it["ref_kind"] == "block" and it["ref_id"] in blocks_by_id:
                    return _block_sort_key(blocks_by_id[it["ref_id"]])
                return group_sort_key(it["ref_id"])

            items.sort(key=item_key)
        for item in items:
            if item["ref_kind"] == "block":
                blk = blocks_by_id.get(item["ref_id"])
                if blk is not None and blk.get("content_layer") == "body":
                    result.append(blk)
            elif item["ref_kind"] == "group":
                walk(item["ref_id"])

    walk(doc["reading_order"]["root_group_id"])
    return result


def match_blocks_by_text(
    gold_blocks: list[dict[str, Any]],
    pred_blocks: list[dict[str, Any]],
    min_similarity: float = 0.5,
) -> dict[int, int]:
    """예측 블록 인덱스 -> 정답 블록 인덱스 1:1 탐욕 최대 유사도 매칭을 반환한다."""
    candidates: list[tuple[float, int, int]] = []
    gold_texts = [_norm_text(b["content"]["text"]) for b in gold_blocks]
    pred_texts = [_norm_text(b["content"]["text"]) for b in pred_blocks]
    for p_idx, p_txt in enumerate(pred_texts):
        for g_idx, g_txt in enumerate(gold_texts):
            sim = 1.0 - normalized_edit_distance(g_txt, p_txt)
            if sim >= min_similarity:
                candidates.append((sim, p_idx, g_idx))
    candidates.sort(key=lambda item: (-item[0], item[2], item[1]))
    used_gold: set[int] = set()
    used_pred: set[int] = set()
    mapping: dict[int, int] = {}
    for _sim, p_idx, g_idx in candidates:
        if p_idx in used_pred or g_idx in used_gold:
            continue
        mapping[p_idx] = g_idx
        used_pred.add(p_idx)
        used_gold.add(g_idx)
    return mapping


def compute_furniture_leak_rate(gold_doc: dict[str, Any], pred_body: list[dict[str, Any]]) -> float:
    """정답 furniture 블록이 예측 body에 혼입된 비율(0.0..1.0)을 계산한다."""
    furniture_texts = [
        _norm_text(b["content"]["text"])
        for b in gold_doc["blocks"]
        if b.get("content_layer") == "furniture" and _norm_text(b["content"]["text"])
    ]
    if not furniture_texts:
        return 0.0
    pred_block_norms = [_norm_text(b["content"]["text"]) for b in pred_body]
    pred_joined = "\n".join(pred_block_norms)
    leaked = 0
    for ftxt in furniture_texts:
        if len(ftxt) >= 3:
            if ftxt in pred_joined:
                leaked += 1
        elif ftxt in pred_block_norms:
            leaked += 1
    return round(leaked / len(furniture_texts), 4)


def _score_single_table(gold_blk: dict[str, Any], pred_blk: dict[str, Any]) -> float:
    g_cells = gold_blk["content"].get("table_cells")
    p_cells = pred_blk["content"].get("table_cells")
    if g_cells and p_cells:
        g_map = {(c["row"], c["col"]): c for c in g_cells}
        p_map = {(c["row"], c["col"]): c for c in p_cells}
        denom = max(len(g_map), len(p_map))
        if denom == 0:
            return 100.0
        total = 0.0
        for pos, gc in g_map.items():
            pc = p_map.get(pos)
            if pc is None:
                continue
            struct_match = 1.0 if (
                gc["row_span"] == pc["row_span"]
                and gc["col_span"] == pc["col_span"]
                and gc["is_header"] == pc["is_header"]
            ) else 0.0
            text_sim = 1.0 - normalized_edit_distance(_norm_text(gc["text"]), _norm_text(pc["text"]))
            total += 0.4 * struct_match + 0.6 * text_sim
        return round((total / denom) * 100.0, 2)
    g_txt = _norm_text(gold_blk["content"]["text"])
    p_txt = _norm_text(pred_blk["content"]["text"])
    return round((1.0 - normalized_edit_distance(g_txt, p_txt)) * 100.0, 2)


def compute_table_score(gold_body: list[dict[str, Any]], pred_body: list[dict[str, Any]]) -> float | None:
    """표 블록의 구조·셀 텍스트 유사도(0..100, TEDS 프록시)를 계산한다."""
    g_tables = [b for b in gold_body if b["layout_class"] == "table" or b["semantic_role"] == "table"]
    if not g_tables:
        return None
    p_tables = [b for b in pred_body if b["layout_class"] == "table" or b["semantic_role"] == "table"]
    if not p_tables:
        return 0.0
    scores: list[float] = []
    used_p: set[int] = set()
    for gt in g_tables:
        best_score = 0.0
        best_idx: int | None = None
        for idx, pt in enumerate(p_tables):
            if idx in used_p:
                continue
            sc = _score_single_table(gt, pt)
            if sc > best_score or best_idx is None:
                best_score = sc
                best_idx = idx
        if best_idx is not None:
            used_p.add(best_idx)
        scores.append(best_score)
    return round(sum(scores) / len(scores), 2)


def compute_formula_score(gold_body: list[dict[str, Any]], pred_body: list[dict[str, Any]]) -> float | None:
    """수식 블록의 LaTeX 토큰 편집 유사도(0..100, CDM 프록시)를 계산한다."""
    g_forms = [b for b in gold_body if b["layout_class"] == "formula" or b["semantic_role"] == "formula"]
    if not g_forms:
        return None
    p_forms = [b for b in pred_body if b["layout_class"] == "formula" or b["semantic_role"] == "formula"]
    if not p_forms:
        return 0.0
    scores: list[float] = []
    used_p: set[int] = set()
    for gf in g_forms:
        g_toks = RE_LATEX_TOKEN.findall(gf["content"]["text"])
        best_score = 0.0
        best_idx: int | None = None
        for idx, pf in enumerate(p_forms):
            if idx in used_p:
                continue
            p_toks = RE_LATEX_TOKEN.findall(pf["content"]["text"])
            sc = (1.0 - normalized_edit_distance(g_toks, p_toks)) * 100.0
            if sc > best_score or best_idx is None:
                best_score = sc
                best_idx = idx
        if best_idx is not None:
            used_p.add(best_idx)
        scores.append(best_score)
    return round(sum(scores) / len(scores), 2)


def compute_cross_page_stitch_f1(
    gold_body: list[dict[str, Any]],
    pred_body: list[dict[str, Any]],
    pred_to_gold: dict[int, int],
) -> float | None:
    """교차 페이지 continues_to 연결 쌍의 F1(0.0..1.0)을 계산한다."""
    gold_id_to_idx = {b["block_id"]: idx for idx, b in enumerate(gold_body)}
    pred_id_to_idx = {b["block_id"]: idx for idx, b in enumerate(pred_body)}

    gold_edges: set[tuple[int, int]] = set()
    for idx, blk in enumerate(gold_body):
        nxt = blk.get("continues_to")
        if nxt is not None and nxt in gold_id_to_idx:
            gold_edges.add((idx, gold_id_to_idx[nxt]))
    if not gold_edges:
        return None

    pred_edges: set[tuple[int, int]] = set()
    for p_idx, blk in enumerate(pred_body):
        nxt = blk.get("continues_to")
        if nxt is not None and nxt in pred_id_to_idx:
            p_nxt = pred_id_to_idx[nxt]
            if p_idx in pred_to_gold and p_nxt in pred_to_gold:
                pred_edges.add((pred_to_gold[p_idx], pred_to_gold[p_nxt]))

    if not pred_edges:
        return 0.0
    tp = len(gold_edges & pred_edges)
    precision = tp / len(pred_edges)
    recall = tp / len(gold_edges)
    if precision + recall == 0.0:
        return 0.0
    return round(2.0 * precision * recall / (precision + recall), 4)


def evaluate_pair(gold_doc: dict[str, Any], pred_doc: dict[str, Any]) -> dict[str, Any]:
    """정답(gold)과 예측(pred) flow.ir.v1 문서를 비교해 전체 평가 지표 딕셔너리를 반환한다."""
    gold_errors = validator.validate_flow_ir(gold_doc)
    pred_errors = validator.validate_flow_ir(pred_doc)
    if gold_errors:
        raise ValueError(f"정답(gold) 문서가 flow.ir.v1 규격 위반: {gold_errors[:3]}")

    gold_body = ordered_body_blocks(gold_doc)
    pred_body = ordered_body_blocks(pred_doc)

    gold_text = "\n".join(_norm_text(b["content"]["text"]) for b in gold_body)
    pred_text = "\n".join(_norm_text(b["content"]["text"]) for b in pred_body)
    text_ned = round(normalized_edit_distance(gold_text, pred_text), 4)
    text_score = round((1.0 - text_ned) * 100.0, 2)

    pred_to_gold = match_blocks_by_text(gold_body, pred_body)
    gold_seq: list[Any] = list(range(len(gold_body)))
    pred_seq: list[Any] = [
        pred_to_gold[i] if i in pred_to_gold else f"unmatched_{i}"
        for i in range(len(pred_body))
    ]
    ro_ned = round(normalized_edit_distance(gold_seq, pred_seq), 4)
    ro_score = round((1.0 - ro_ned) * 100.0, 2)

    if len(gold_seq) >= 2:
        gold_adj = {(gold_seq[i], gold_seq[i + 1]) for i in range(len(gold_seq) - 1)}
        pred_adj = {(pred_seq[i], pred_seq[i + 1]) for i in range(len(pred_seq) - 1)}
        adj_match = round(len(gold_adj & pred_adj) / len(gold_adj), 4)
    else:
        adj_match = 1.0 if gold_seq == pred_seq else 0.0

    furniture_leak = compute_furniture_leak_rate(gold_doc, pred_body)
    table_score = compute_table_score(gold_body, pred_body)
    formula_score = compute_formula_score(gold_body, pred_body)
    stitch_f1 = compute_cross_page_stitch_f1(gold_body, pred_body, pred_to_gold)

    parts = [text_score]
    if table_score is not None:
        parts.append(table_score)
    if formula_score is not None:
        parts.append(formula_score)
    composite = round(sum(parts) / len(parts), 2)

    return {
        "document_id": gold_doc["document_meta"]["document_id"],
        "engine_name": pred_doc["document_meta"]["engine"]["name"],
        "pred_schema_valid": len(pred_errors) == 0,
        "pred_schema_error_count": len(pred_errors),
        "text_ned": text_ned,
        "text_score": text_score,
        "reading_order_ned": ro_ned,
        "reading_order_score": ro_score,
        "adjacency_match_rate": adj_match,
        "furniture_leak_rate": furniture_leak,
        "table_score": table_score,
        "formula_score": formula_score,
        "cross_page_stitch_f1": stitch_f1,
        "composite_score": composite,
    }


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: eval_flow_benchmark.py <gold.flow.json> <pred.flow.json>", file=sys.stderr)
        return 2
    gold = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    pred = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
    result = evaluate_pair(gold, pred)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
