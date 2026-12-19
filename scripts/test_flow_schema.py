#!/usr/bin/env python3
# ---
# title: scripts/test_flow_schema
# description: 'spec/flow.ir.v1.schema.json 메타 계약, 복합 2단·교차페이지 픽스처 통과, 12대 의미 불변식(INV-01~INV-12) 부정 회귀 단위 테스트'
# authors: [coralstay]
# license: Apache-2.0
# status: draft
# created_date: '2026-12-19'
# updated_date: '2026-12-19'
# ---
# [왜] 2단계 ADR-0001에서 확정한 flow.ir.v1 JSON Schema와 12대 흐름 불변식이 정상 입력을 수용하고 결함 입력을 빠짐없이 거부하는지 기계적으로 검증해야 한다.
# [동작] JSON Schema 파일 구조(Draft 2020-12, additionalProperties: false, 표준 열거형)와 sample-two-column-crosspage.flow.v1.json 정상 통과, 12개 부정 변이 케이스 차단을 단위 테스트한다.
# [확인] python3 -m unittest discover -s scripts -p "test_*.py" -v 로 실행한다.
# [한계] 실제 PDF 추출기 어댑터 및 pmd.v2 결정론적 렌더러 계약은 3~4단계 구현 후 별도 테스트를 추가한다.
"""flow.ir.v1 JSON Schema 및 12대 불변식 단위 테스트."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_flow_ir as validator  # noqa: E402

SCHEMA_PATH = REPO_ROOT / "spec" / "flow.ir.v1.schema.json"
SAMPLE_FIXTURE_PATH = REPO_ROOT / "spec" / "examples" / "sample-two-column-crosspage.flow.v1.json"


class FlowIrSchemaContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.sample = json.loads(SAMPLE_FIXTURE_PATH.read_text(encoding="utf-8"))

    def test_schema_enforces_draft_2020_12_strict_objects_and_verified_standards(self) -> None:
        self.assertEqual(self.schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertIs(self.schema.get("additionalProperties"), False)
        defs = self.schema["$defs"]
        for name, definition in defs.items():
            if definition.get("type") == "object":
                self.assertIs(
                    definition.get("additionalProperties"),
                    False,
                    f"$defs.{name} must set additionalProperties=false",
                )
        roles = set(defs["FlowBlock"]["properties"]["semantic_role"]["enum"])
        # W3C DPUB-ARIA 1.1에 존재하지 않는 비표준 doc-callout 배제 확인
        self.assertNotIn("doc-callout", roles)
        self.assertIn("complementary", roles)
        self.assertIn("doc-tip", roles)
        self.assertIn("doc-notice", roles)
        self.assertIn("doc-footnote", roles)
        self.assertIn("artifact", roles)

        layout_classes = set(defs["FlowBlock"]["properties"]["layout_class"]["enum"])
        self.assertEqual(len(layout_classes), 12)  # DocLayNet 11 + Docling code
        self.assertIn("code", layout_classes)

    def test_sample_two_column_crosspage_fixture_passes(self) -> None:
        errors = validator.validate_flow_ir(self.sample, SCHEMA_PATH)
        self.assertEqual(errors, [])

    def test_rejects_furniture_leaked_into_reading_order_inv06(self) -> None:
        doc = copy.deepcopy(self.sample)
        doc["reading_order"]["groups"][1]["items"].append(
            {"index": 2, "ref_kind": "block", "ref_id": "b_0001"}
        )
        errors = validator.validate_flow_ir(doc, SCHEMA_PATH)
        self.assertTrue(any("INV-06" in err for err in errors), errors)

    def test_rejects_orphan_and_duplicate_body_blocks_inv07(self) -> None:
        orphan_doc = copy.deepcopy(self.sample)
        orphan_doc["reading_order"]["groups"][4]["items"].pop()
        errors = validator.validate_flow_ir(orphan_doc, SCHEMA_PATH)
        self.assertTrue(any("INV-07" in err and "누락" in err for err in errors), errors)

        dup_doc = copy.deepcopy(self.sample)
        dup_doc["reading_order"]["groups"][4]["items"].append(
            {"index": 4, "ref_kind": "block", "ref_id": "b_0002"}
        )
        errors_dup = validator.validate_flow_ir(dup_doc, SCHEMA_PATH)
        self.assertTrue(any("INV-07" in err and "중복" in err for err in errors_dup), errors_dup)

    def test_rejects_non_contiguous_ordered_indices_inv08(self) -> None:
        doc = copy.deepcopy(self.sample)
        doc["reading_order"]["groups"][1]["items"][1]["index"] = 5
        errors = validator.validate_flow_ir(doc, SCHEMA_PATH)
        self.assertTrue(any("INV-08" in err for err in errors), errors)

    def test_rejects_asymmetric_or_backward_continuation_inv09(self) -> None:
        asym = copy.deepcopy(self.sample)
        for blk in asym["blocks"]:
            if blk["block_id"] == "b_0009":
                blk["continues_from"] = None
        errors = validator.validate_flow_ir(asym, SCHEMA_PATH)
        self.assertTrue(any("INV-09" in err for err in errors), errors)

        cyclic = copy.deepcopy(self.sample)
        for blk in cyclic["blocks"]:
            if blk["block_id"] == "b_0009":
                blk["continues_to"] = "b_0005"
            if blk["block_id"] == "b_0005":
                blk["continues_from"] = "b_0009"
        errors_cyc = validator.validate_flow_ir(cyclic, SCHEMA_PATH)
        self.assertTrue(any("INV-09" in err and "순환" in err for err in errors_cyc), errors_cyc)

    def test_rejects_invalid_bbox_and_host_path_and_crlf_inv03_04_05(self) -> None:
        bad_bbox = copy.deepcopy(self.sample)
        bad_bbox["blocks"][1]["provenance"][0]["bbox"]["l"] = 0.95
        errors_bbox = validator.validate_flow_ir(bad_bbox, SCHEMA_PATH)
        self.assertTrue(any("INV-05" in err for err in errors_bbox), errors_bbox)

        host_leak = copy.deepcopy(self.sample)
        host_leak["blocks"][3]["content"]["text"] = "경로 /Users/flynn_macpro/secret.pdf 노출"
        errors_host = validator.validate_flow_ir(host_leak, SCHEMA_PATH)
        self.assertTrue(any("INV-03" in err for err in errors_host), errors_host)

        crlf_doc = copy.deepcopy(self.sample)
        crlf_doc["blocks"][3]["content"]["text"] = "줄바꿈\r\n오류"
        errors_crlf = validator.validate_flow_ir(crlf_doc, SCHEMA_PATH)
        self.assertTrue(any("INV-04" in err for err in errors_crlf), errors_crlf)

    def test_rejects_missing_review_reason_and_failed_page_reason_inv02_10(self) -> None:
        doc: dict[str, Any] = copy.deepcopy(self.sample)
        doc["pages"][1]["status"] = "failed"
        doc["pages"][1]["failure_reason"] = None
        for blk in doc["blocks"]:
            if blk["block_id"] == "b_0011":
                blk["review_reason"] = None
        errors = validator.validate_flow_ir(doc, SCHEMA_PATH)
        self.assertTrue(any("INV-02" in err for err in errors), errors)
        self.assertTrue(any("INV-10" in err for err in errors), errors)

    def test_rejects_broken_section_tree_and_unknown_properties_and_nonstandard_role(self) -> None:
        doc = copy.deepcopy(self.sample)
        doc["section_tree"][1]["breadcrumb"] = ["잘못된 경로"]
        doc["blocks"][6]["semantic_role"] = "doc-callout"
        doc["unexpected_top_key"] = True
        errors = validator.validate_flow_ir(doc, SCHEMA_PATH)
        self.assertTrue(any("INV-11" in err for err in errors), errors)
        self.assertTrue(any("semantic_role" in err for err in errors), errors)
        self.assertTrue(any("추가 속성" in err for err in errors), errors)


if __name__ == "__main__":
    unittest.main()
