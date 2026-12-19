#!/usr/bin/env python3
# ---
# title: scripts/test_eval_benchmark
# description: 'scripts/eval_flow_benchmark의 완벽 일치, 2단 읽기 순서 역전, 머리글 혼입, 표 셀 변조, 교차 페이지 연결 누락 감지 단위 테스트'
# authors: [coralstay]
# license: Apache-2.0
# status: draft
# created_date: '2026-12-19'
# updated_date: '2026-12-19'
# ---
# [왜] 3단계 통제 비교 실험에서 사용할 채점 하네스가 실제 결함(2단 뒤섞임, 머리글 혼입, 표 손상, 교차 페이지 단절)을 정량적으로 민감하게 감지하는지 검증해야 한다.
# [동작] sample-two-column-crosspage.flow.v1.json을 정답 기준으로 삼아 무결함 예측(100점)과 4종의 의도적 결함 변이 예측을 채점해 지표 하락을 확인한다.
# [확인] python3 -m unittest discover -s scripts -p "test_*.py" -v 로 실행한다.
# [한계] 실제 PDF 추출 엔진별 점수는 로컬 실전 층화 세트 구축 후 별도 실험 실행으로 산출한다.
"""eval_flow_benchmark 채점 하네스 단위 테스트."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import eval_flow_benchmark as bench  # noqa: E402

SAMPLE_FIXTURE_PATH = REPO_ROOT / "spec" / "examples" / "sample-two-column-crosspage.flow.v1.json"


class EvalFlowBenchmarkTest(unittest.TestCase):
    def setUp(self) -> None:
        self.gold = json.loads(SAMPLE_FIXTURE_PATH.read_text(encoding="utf-8"))

    def test_identical_prediction_scores_perfect(self) -> None:
        pred = copy.deepcopy(self.gold)
        result = bench.evaluate_pair(self.gold, pred)
        self.assertTrue(result["pred_schema_valid"])
        self.assertEqual(result["text_ned"], 0.0)
        self.assertEqual(result["text_score"], 100.0)
        self.assertEqual(result["reading_order_ned"], 0.0)
        self.assertEqual(result["reading_order_score"], 100.0)
        self.assertEqual(result["adjacency_match_rate"], 1.0)
        self.assertEqual(result["furniture_leak_rate"], 0.0)
        self.assertEqual(result["table_score"], 100.0)
        self.assertIsNone(result["formula_score"])
        self.assertEqual(result["cross_page_stitch_f1"], 1.0)
        self.assertEqual(result["composite_score"], 100.0)

    def test_detects_swapped_two_column_reading_order(self) -> None:
        pred = copy.deepcopy(self.gold)
        # 1페이지 좌단(index 1)과 우단(index 3) 순서를 뒤바꿈
        root_items = pred["reading_order"]["groups"][0]["items"]
        root_items[1]["index"], root_items[3]["index"] = 3, 1
        result = bench.evaluate_pair(self.gold, pred)
        self.assertTrue(result["pred_schema_valid"])
        self.assertLess(result["reading_order_score"], 75.0)
        self.assertLess(result["adjacency_match_rate"], 0.85)
        self.assertLess(result["text_score"], 90.0)

    def test_detects_leaked_furniture_header_in_body(self) -> None:
        pred = copy.deepcopy(self.gold)
        # b_0001(page_header)이 body 계층으로 잘못 분류되어 본문에 혼입된 결함 재현
        pred["blocks"][0]["content_layer"] = "body"
        pred["reading_order"]["groups"][0]["items"].append(
            {"index": 6, "ref_kind": "block", "ref_id": "b_0001"}
        )
        result = bench.evaluate_pair(self.gold, pred)
        self.assertTrue(result["pred_schema_valid"])
        self.assertGreater(result["furniture_leak_rate"], 0.0)

    def test_detects_broken_cross_page_stitch_and_corrupted_table(self) -> None:
        pred = copy.deepcopy(self.gold)
        # 교차 페이지 코드 연결(b_0006 -> b_0010) 누락 및 표 셀 병합/텍스트 손상
        for blk in pred["blocks"]:
            if blk["block_id"] == "b_0006":
                blk["continues_to"] = None
            elif blk["block_id"] == "b_0010":
                blk["continues_from"] = None
            elif blk["block_id"] == "b_0011":
                blk["content"]["table_cells"][0]["is_header"] = False
                blk["content"]["table_cells"][3]["text"] = "손상된 셀"
        result = bench.evaluate_pair(self.gold, pred)
        self.assertTrue(result["pred_schema_valid"])
        self.assertLess(result["cross_page_stitch_f1"], 1.0)
        self.assertLess(result["table_score"], 90.0)

    def test_formula_score_works_when_formula_blocks_exist(self) -> None:
        gold = copy.deepcopy(self.gold)
        formula_blk = copy.deepcopy(gold["blocks"][3])
        formula_blk["block_id"] = "b_0014"
        formula_blk["layout_class"] = "formula"
        formula_blk["semantic_role"] = "formula"
        formula_blk["references"] = []
        formula_blk["content"] = {
            "format": "latex",
            "text": r"\sum_{i=1}^{n} x_i = \mu \cdot n",
            "language": None,
            "table_cells": None,
        }
        gold["blocks"].append(formula_blk)
        gold["reading_order"]["groups"][4]["items"].append(
            {"index": 4, "ref_kind": "block", "ref_id": "b_0014"}
        )
        pred = copy.deepcopy(gold)
        pred["blocks"][-1]["content"]["text"] = r"\sum_{i=1}^{n} y_i = \mu \cdot n"
        result = bench.evaluate_pair(gold, pred)
        self.assertIsNotNone(result["formula_score"])
        self.assertGreater(result["formula_score"], 80.0)
        self.assertLess(result["formula_score"], 100.0)


if __name__ == "__main__":
    unittest.main()
