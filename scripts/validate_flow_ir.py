#!/usr/bin/env python3
# ---
# title: scripts/validate_flow_ir
# description: 'flow.ir.v1 JSON 문서의 스키마 구조 및 12대 의미 불변식(INV-01~INV-12)을 Python 표준 라이브러리로 엄격 검증하는 도구'
# authors: [coralstay]
# license: Apache-2.0
# status: draft
# created_date: '2026-12-19'
# updated_date: '2026-12-19'
# ---
# [왜] JSON Schema 문법만으로는 furniture의 reading_order 혼입, body 고아/중복, 교차 페이지 양방향 대칭, section_tree 순환 등 12대 흐름 불변식을 모두 차단할 수 없다.
# [동작] flow.ir.v1 JSON 문서의 필수 키·허용 키·열거형·패턴과 12대 의미 불변식(INV-01~INV-12)을 검증하고, jsonschema 패키지가 설치된 환경에서는 Draft202012Validator 교차 검증을 병행한다.
# [확인] python3 scripts/validate_flow_ir.py spec/examples/sample-two-column-crosspage.flow.v1.json 및 scripts/test_flow_schema.py로 검증한다.
# [한계] pmd.v2 마크다운 렌더링 결과 자체의 결정론·위생 불변식은 4단계 렌더러 구현 시 별도 검증 모듈에서 확인한다.
"""flow.ir.v1 스키마 구조 및 12대 흐름 불변식(INV-01~INV-12) 검증기."""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA_PATH = REPO_ROOT / "spec" / "flow.ir.v1.schema.json"

CONTENT_LAYERS = frozenset({"body", "furniture", "background", "notes", "invisible"})
NON_FLOW_LAYERS = frozenset({"furniture", "background", "invisible"})
LAYOUT_CLASSES = frozenset(
    {
        "title",
        "section_header",
        "text",
        "list_item",
        "table",
        "formula",
        "picture",
        "caption",
        "footnote",
        "page_header",
        "page_footer",
        "code",
    }
)
SEMANTIC_ROLES = frozenset(
    {
        "document_title",
        "doc-part",
        "doc-chapter",
        "section_heading",
        "paragraph",
        "list_item",
        "code_block",
        "table",
        "formula",
        "figure",
        "caption",
        "complementary",
        "doc-tip",
        "doc-notice",
        "doc-example",
        "doc-pullquote",
        "doc-footnote",
        "doc-endnote",
        "doc-pagebreak",
        "artifact",
    }
)
HEADING_ROLES = frozenset({"doc-part", "doc-chapter", "section_heading"})
CONTENT_FORMATS = frozenset({"plain", "markdown_fragment", "code", "latex", "table_grid", "image_ref"})
REF_TYPES = frozenset({"footnote", "caption_of", "figure_ref", "table_ref", "aside_anchor", "section_ref"})
INPUT_MODES = frozenset({"image_only", "hybrid_text_and_image", "synthetic"})
PAGE_STATUSES = frozenset({"ok", "partial_low_confidence", "failed"})
GROUP_TYPES = frozenset({"ordered", "unordered"})
GROUP_ROLES = frozenset({"main_flow", "column", "aside_group", "footnote_group", "figure_group", "section_flow"})
REF_KINDS = frozenset({"block", "group"})

RE_DOCUMENT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
RE_LANGUAGE = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
RE_SHA256 = re.compile(r"^[0-9a-f]{64}$")
RE_BLOCK_ID = re.compile(r"^b_[0-9]{4,8}$")
RE_GROUP_ID = re.compile(r"^g_[a-z0-9_]{2,48}$")
RE_SECTION_ID = re.compile(r"^sec_[0-9]{3,6}$")
RE_HOST_PATH = re.compile(r"(/Users/|/home/|/private/var/|file://|[A-Za-z]:\\)")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool))


def _check_exact_keys(
    obj: Any, required_keys: set[str], path: str, errors: list[str]
) -> bool:
    if not isinstance(obj, dict):
        errors.append(f"{path}: 객체(dict)여야 함")
        return False
    actual = set(obj.keys())
    missing = sorted(required_keys - actual)
    extra = sorted(actual - required_keys)
    if missing:
        errors.append(f"{path}: 필수 키 누락 {missing}")
    if extra:
        errors.append(f"{path}: 허용되지 않은 추가 속성 {extra}")
    return not missing and not extra


def _check_text_hygiene(text: str, path: str, errors: list[str]) -> None:
    if "\r" in text:
        errors.append(f"INV-04 {path}: 캐리지 리턴(\\r) 금지")
    if unicodedata.normalize("NFC", text) != text:
        errors.append(f"INV-04 {path}: Unicode NFC 정규화 위반")
    if RE_HOST_PATH.search(text):
        errors.append(f"INV-03 {path}: 호스트 파일 경로 노출 감지")


def _validate_optional_jsonschema(doc: dict[str, Any], schema_path: Path, errors: list[str]) -> None:
    try:
        import jsonschema  # type: ignore[import-not-found]
    except ImportError:
        return
    if not schema_path.exists():
        errors.append(f"SCHEMA: 스키마 파일 없음 ({schema_path})")
        return
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    for err in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path)):
        loc = ".".join(str(p) for p in err.absolute_path) or "$"
        errors.append(f"JSONSCHEMA {loc}: {err.message}")


def validate_flow_ir(doc: Any, schema_path: Path = DEFAULT_SCHEMA_PATH) -> list[str]:
    """flow.ir.v1 문서를 검증하고 위반 목록을 반환한다(빈 목록이면 통과)."""
    errors: list[str] = []
    top_keys = {"schema_version", "document_meta", "pages", "blocks", "reading_order", "section_tree"}
    if not _check_exact_keys(doc, top_keys, "$", errors):
        if not isinstance(doc, dict):
            return errors
    if isinstance(doc, dict):
        _validate_optional_jsonschema(doc, schema_path, errors)

    if doc.get("schema_version") != "flow.ir.v1":
        errors.append("$.schema_version: 'flow.ir.v1'이어야 함")

    page_count = _validate_document_meta(doc.get("document_meta"), errors)
    valid_pages = _validate_pages(doc.get("pages"), page_count, errors)
    blocks_by_id = _validate_blocks(doc.get("blocks"), valid_pages, errors)
    _validate_continuations(blocks_by_id, errors)
    _validate_references(blocks_by_id, errors)
    _validate_reading_order(doc.get("reading_order"), blocks_by_id, errors)
    _validate_section_tree(doc.get("section_tree"), blocks_by_id, errors)
    return errors


def _validate_document_meta(meta: Any, errors: list[str]) -> int | None:
    keys = {"document_id", "title", "creator", "language", "source_sha256", "page_count", "engine"}
    if not _check_exact_keys(meta, keys, "$.document_meta", errors):
        if not isinstance(meta, dict):
            return None
    doc_id = meta.get("document_id")
    if not isinstance(doc_id, str) or not RE_DOCUMENT_ID.match(doc_id):
        errors.append("$.document_meta.document_id: 허용 슬러그 패턴 위반")
    title = meta.get("title")
    if not isinstance(title, str) or not title:
        errors.append("$.document_meta.title: 비어 있지 않은 문자열이어야 함")
    else:
        _check_text_hygiene(title, "$.document_meta.title", errors)
    creator = meta.get("creator")
    if not isinstance(creator, list) or not all(isinstance(c, str) and c for c in creator):
        errors.append("$.document_meta.creator: 비어 있지 않은 문자열 배열이어야 함")
    else:
        for idx, item in enumerate(creator):
            _check_text_hygiene(item, f"$.document_meta.creator[{idx}]", errors)
    language = meta.get("language")
    if not isinstance(language, str) or not RE_LANGUAGE.match(language):
        errors.append("$.document_meta.language: BCP 47 언어 태그 형식 위반")
    sha = meta.get("source_sha256")
    if not isinstance(sha, str) or not RE_SHA256.match(sha):
        errors.append("$.document_meta.source_sha256: 64자리 소문자 16진수 SHA-256이어야 함")
    page_count = meta.get("page_count")
    if not _is_int(page_count) or page_count < 1:
        errors.append("$.document_meta.page_count: 1 이상의 정수여야 함")
        page_count = None

    engine = meta.get("engine")
    if _check_exact_keys(engine, {"name", "version", "model_id", "llm_postprocess"}, "$.document_meta.engine", errors):
        if not isinstance(engine.get("name"), str) or not engine["name"]:
            errors.append("$.document_meta.engine.name: 비어 있지 않은 문자열이어야 함")
        if not isinstance(engine.get("version"), str) or not engine["version"]:
            errors.append("$.document_meta.engine.version: 비어 있지 않은 문자열이어야 함")
        model_id = engine.get("model_id")
        if model_id is not None and (not isinstance(model_id, str) or not model_id):
            errors.append("$.document_meta.engine.model_id: null 또는 비어 있지 않은 문자열이어야 함")
        if not isinstance(engine.get("llm_postprocess"), bool):
            errors.append("$.document_meta.engine.llm_postprocess: 불리언이어야 함")
    return page_count


def _validate_pages(pages: Any, page_count: int | None, errors: list[str]) -> set[int]:
    if not isinstance(pages, list) or not pages:
        errors.append("$.pages: 최소 1개 이상의 페이지 배열이어야 함")
        return set()
    page_keys = {"page_no", "width_pt", "height_pt", "dpi", "input_mode", "status", "failure_reason"}
    seen_page_nos: list[int] = []
    for idx, page in enumerate(pages):
        path = f"$.pages[{idx}]"
        if not _check_exact_keys(page, page_keys, path, errors):
            if not isinstance(page, dict):
                continue
        page_no = page.get("page_no")
        if not _is_int(page_no) or page_no < 1:
            errors.append(f"{path}.page_no: 1 이상의 정수여야 함")
        else:
            seen_page_nos.append(page_no)
        for dim in ("width_pt", "height_pt"):
            val = page.get(dim)
            if not _is_number(val) or val <= 0:
                errors.append(f"{path}.{dim}: 0보다 큰 숫자여야 함")
        dpi = page.get("dpi")
        if not _is_int(dpi) or dpi < 72:
            errors.append(f"{path}.dpi: 72 이상의 정수여야 함")
        if page.get("input_mode") not in INPUT_MODES:
            errors.append(f"{path}.input_mode: 허용되지 않은 값 {page.get('input_mode')!r}")
        status = page.get("status")
        if status not in PAGE_STATUSES:
            errors.append(f"{path}.status: 허용되지 않은 값 {status!r}")
        reason = page.get("failure_reason")
        if reason is not None and not isinstance(reason, str):
            errors.append(f"{path}.failure_reason: null 또는 문자열이어야 함")
        if status == "failed" and (not isinstance(reason, str) or not reason.strip()):
            errors.append(f"INV-02 {path}: status='failed'일 때 failure_reason 필수")

    if page_count is not None:
        expected = list(range(1, page_count + 1))
        if seen_page_nos != expected:
            errors.append(f"INV-01 $.pages: page_no는 1..{page_count} 연속 정수여야 함 (실제: {seen_page_nos})")
    return set(seen_page_nos)


def _validate_blocks(blocks: Any, valid_pages: set[int], errors: list[str]) -> dict[str, dict[str, Any]]:
    if not isinstance(blocks, list) or not blocks:
        errors.append("$.blocks: 최소 1개 이상의 블록 배열이어야 함")
        return {}
    block_keys = {
        "block_id",
        "content_layer",
        "layout_class",
        "semantic_role",
        "heading_level",
        "section_id",
        "content",
        "provenance",
        "needs_human_review",
        "review_reason",
        "continues_from",
        "continues_to",
        "references",
    }
    blocks_by_id: dict[str, dict[str, Any]] = {}
    for idx, block in enumerate(blocks):
        path = f"$.blocks[{idx}]"
        if not _check_exact_keys(block, block_keys, path, errors):
            if not isinstance(block, dict):
                continue
        bid = block.get("block_id")
        if not isinstance(bid, str) or not RE_BLOCK_ID.match(bid):
            errors.append(f"{path}.block_id: 패턴 ^b_[0-9]{{4,8}}$ 위반")
        elif bid in blocks_by_id:
            errors.append(f"{path}.block_id: 중복 block_id {bid!r}")
        else:
            blocks_by_id[bid] = block

        if block.get("content_layer") not in CONTENT_LAYERS:
            errors.append(f"{path}.content_layer: 허용되지 않은 값 {block.get('content_layer')!r}")
        if block.get("layout_class") not in LAYOUT_CLASSES:
            errors.append(f"{path}.layout_class: 허용되지 않은 값 {block.get('layout_class')!r}")
        role = block.get("semantic_role")
        if role not in SEMANTIC_ROLES:
            errors.append(f"{path}.semantic_role: 표준 외 값 거부 {role!r}")

        heading_level = block.get("heading_level")
        if heading_level is not None and (not _is_int(heading_level) or not 1 <= heading_level <= 6):
            errors.append(f"{path}.heading_level: null 또는 1..6 정수여야 함")
        if (role in HEADING_ROLES or block.get("layout_class") == "section_header") and heading_level is None:
            errors.append(f"{path}.heading_level: 제목 블록에는 1..6 heading_level 필수")

        sec_id = block.get("section_id")
        if sec_id is not None and (not isinstance(sec_id, str) or not RE_SECTION_ID.match(sec_id)):
            errors.append(f"{path}.section_id: 패턴 ^sec_[0-9]{{3,6}}$ 위반")

        _validate_block_content(block.get("content"), f"{path}.content", errors)
        _validate_provenance(block.get("provenance"), valid_pages, f"{path}.provenance", errors)

        needs_review = block.get("needs_human_review")
        review_reason = block.get("review_reason")
        if not isinstance(needs_review, bool):
            errors.append(f"{path}.needs_human_review: 불리언이어야 함")
        if review_reason is not None and not isinstance(review_reason, str):
            errors.append(f"{path}.review_reason: null 또는 문자열이어야 함")
        if needs_review is True and (not isinstance(review_reason, str) or not review_reason.strip()):
            errors.append(f"INV-10 {path}: needs_human_review=true일 때 review_reason 필수")

        for link_key in ("continues_from", "continues_to"):
            val = block.get(link_key)
            if val is not None and (not isinstance(val, str) or not RE_BLOCK_ID.match(val)):
                errors.append(f"{path}.{link_key}: block_id 패턴 위반")

    return blocks_by_id


def _validate_block_content(content: Any, path: str, errors: list[str]) -> None:
    if not _check_exact_keys(content, {"format", "text", "language", "table_cells"}, path, errors):
        if not isinstance(content, dict):
            return
    if content.get("format") not in CONTENT_FORMATS:
        errors.append(f"{path}.format: 허용되지 않은 값 {content.get('format')!r}")
    text = content.get("text")
    if not isinstance(text, str):
        errors.append(f"{path}.text: 문자열이어야 함")
    else:
        _check_text_hygiene(text, f"{path}.text", errors)
    lang = content.get("language")
    if lang is not None and (not isinstance(lang, str) or not lang):
        errors.append(f"{path}.language: null 또는 비어 있지 않은 문자열이어야 함")
    cells = content.get("table_cells")
    if cells is not None:
        if not isinstance(cells, list):
            errors.append(f"{path}.table_cells: null 또는 배열이어야 함")
        else:
            cell_keys = {"row", "col", "row_span", "col_span", "is_header", "text"}
            for cidx, cell in enumerate(cells):
                cpath = f"{path}.table_cells[{cidx}]"
                if not _check_exact_keys(cell, cell_keys, cpath, errors):
                    if not isinstance(cell, dict):
                        continue
                if not _is_int(cell.get("row")) or cell["row"] < 0:
                    errors.append(f"{cpath}.row: 0 이상 정수여야 함")
                if not _is_int(cell.get("col")) or cell["col"] < 0:
                    errors.append(f"{cpath}.col: 0 이상 정수여야 함")
                if not _is_int(cell.get("row_span")) or cell["row_span"] < 1:
                    errors.append(f"{cpath}.row_span: 1 이상 정수여야 함")
                if not _is_int(cell.get("col_span")) or cell["col_span"] < 1:
                    errors.append(f"{cpath}.col_span: 1 이상 정수여야 함")
                if not isinstance(cell.get("is_header"), bool):
                    errors.append(f"{cpath}.is_header: 불리언이어야 함")
                ctext = cell.get("text")
                if not isinstance(ctext, str):
                    errors.append(f"{cpath}.text: 문자열이어야 함")
                else:
                    _check_text_hygiene(ctext, f"{cpath}.text", errors)


def _validate_provenance(prov_list: Any, valid_pages: set[int], path: str, errors: list[str]) -> None:
    if not isinstance(prov_list, list) or not prov_list:
        errors.append(f"{path}: 최소 1개 이상의 provenance 배열이어야 함")
        return
    prov_keys = {"page_no", "bbox", "charspan", "confidence"}
    bbox_keys = {"l", "t", "r", "b", "coord_origin"}
    for idx, prov in enumerate(prov_list):
        ppath = f"{path}[{idx}]"
        if not _check_exact_keys(prov, prov_keys, ppath, errors):
            if not isinstance(prov, dict):
                continue
        page_no = prov.get("page_no")
        if not _is_int(page_no) or (valid_pages and page_no not in valid_pages):
            errors.append(f"INV-05 {ppath}.page_no: pages에 없는 페이지 번호 {page_no!r}")
        bbox = prov.get("bbox")
        if _check_exact_keys(bbox, bbox_keys, f"{ppath}.bbox", errors):
            if bbox.get("coord_origin") != "TOPLEFT":
                errors.append(f"INV-05 {ppath}.bbox.coord_origin: 'TOPLEFT'여야 함")
            coords = [bbox.get(k) for k in ("l", "t", "r", "b")]
            if not all(_is_number(v) and 0.0 <= v <= 1.0 for v in coords):
                errors.append(f"INV-05 {ppath}.bbox: 모든 좌표는 0.0..1.0 범위여야 함")
            elif not (coords[0] < coords[2] and coords[1] < coords[3]):
                errors.append(f"INV-05 {ppath}.bbox: l < r 및 t < b 불변식 위반")
        charspan = prov.get("charspan")
        if charspan is not None:
            if (
                not isinstance(charspan, list)
                or len(charspan) != 2
                or not all(_is_int(v) and v >= 0 for v in charspan)
                or charspan[0] > charspan[1]
            ):
                errors.append(f"INV-05 {ppath}.charspan: [start, end] (0 <= start <= end) 위반")
        conf = prov.get("confidence")
        if not _is_number(conf) or not (0.0 <= conf <= 1.0):
            errors.append(f"{ppath}.confidence: 0.0..1.0 숫자여야 함")


def _min_page_of(block: dict[str, Any]) -> int:
    pages = [
        p["page_no"]
        for p in block.get("provenance", [])
        if isinstance(p, dict) and _is_int(p.get("page_no"))
    ]
    return min(pages) if pages else 0


def _validate_continuations(blocks_by_id: dict[str, dict[str, Any]], errors: list[str]) -> None:
    for bid, block in blocks_by_id.items():
        nxt = block.get("continues_to")
        prv = block.get("continues_from")
        if nxt is not None:
            if nxt == bid:
                errors.append(f"INV-09 {bid}: continues_to 자기 참조 금지")
            elif nxt not in blocks_by_id:
                errors.append(f"INV-09 {bid}: continues_to 대상 {nxt!r} 없음")
            else:
                target = blocks_by_id[nxt]
                if block.get("content_layer") != "body" or target.get("content_layer") != "body":
                    errors.append(f"INV-09 {bid}->{nxt}: 교차 페이지 연속 링크는 body 계층만 허용")
                if target.get("continues_from") != bid:
                    errors.append(f"INV-09 {bid}->{nxt}: 대칭 continues_from 불일치")
                if _min_page_of(block) > _min_page_of(target):
                    errors.append(f"INV-09 {bid}->{nxt}: 연속 블록 페이지 번호 역행")
        if prv is not None:
            if prv == bid:
                errors.append(f"INV-09 {bid}: continues_from 자기 참조 금지")
            elif prv not in blocks_by_id:
                errors.append(f"INV-09 {bid}: continues_from 대상 {prv!r} 없음")
            elif blocks_by_id[prv].get("continues_to") != bid:
                errors.append(f"INV-09 {prv}->{bid}: 대칭 continues_to 불일치")

    # 순환 탐지
    visited: set[str] = set()
    for start in blocks_by_id:
        if start in visited:
            continue
        chain: set[str] = set()
        cur: str | None = start
        while cur is not None and cur in blocks_by_id:
            if cur in chain:
                errors.append(f"INV-09 {cur}: continues_to 순환 감지")
                break
            if cur in visited:
                break
            chain.add(cur)
            cur = blocks_by_id[cur].get("continues_to")
        visited.update(chain)


def _validate_references(blocks_by_id: dict[str, dict[str, Any]], errors: list[str]) -> None:
    for bid, block in blocks_by_id.items():
        refs = block.get("references")
        if not isinstance(refs, list):
            errors.append(f"$.blocks[{bid}].references: 배열이어야 함")
            continue
        for ridx, ref in enumerate(refs):
            rpath = f"$.blocks[{bid}].references[{ridx}]"
            if not _check_exact_keys(ref, {"ref_type", "target_block_id"}, rpath, errors):
                if not isinstance(ref, dict):
                    continue
            if ref.get("ref_type") not in REF_TYPES:
                errors.append(f"{rpath}.ref_type: 허용되지 않은 값 {ref.get('ref_type')!r}")
            target = ref.get("target_block_id")
            if not isinstance(target, str) or target not in blocks_by_id:
                errors.append(f"INV-12 {rpath}: 대상 block_id {target!r} 없음")
            elif target == bid:
                errors.append(f"INV-12 {rpath}: 자기 자신 참조 금지")


def _validate_reading_order(
    ro: Any, blocks_by_id: dict[str, dict[str, Any]], errors: list[str]
) -> None:
    if not _check_exact_keys(ro, {"root_group_id", "groups"}, "$.reading_order", errors):
        if not isinstance(ro, dict):
            return
    root_id = ro.get("root_group_id")
    groups = ro.get("groups")
    if not isinstance(groups, list) or not groups:
        errors.append("$.reading_order.groups: 최소 1개 이상의 그룹 배열이어야 함")
        return

    group_keys = {"group_id", "group_type", "semantic_role", "caption", "anchor_after_block_id", "items"}
    item_keys = {"index", "ref_kind", "ref_id"}
    groups_by_id: dict[str, dict[str, Any]] = {}
    for gidx, group in enumerate(groups):
        gpath = f"$.reading_order.groups[{gidx}]"
        if not _check_exact_keys(group, group_keys, gpath, errors):
            if not isinstance(group, dict):
                continue
        gid = group.get("group_id")
        if not isinstance(gid, str) or not RE_GROUP_ID.match(gid):
            errors.append(f"{gpath}.group_id: 패턴 위반")
        elif gid in groups_by_id:
            errors.append(f"{gpath}.group_id: 중복 group_id {gid!r}")
        else:
            groups_by_id[gid] = group

        gtype = group.get("group_type")
        if gtype not in GROUP_TYPES:
            errors.append(f"{gpath}.group_type: 허용되지 않은 값 {gtype!r}")
        if group.get("semantic_role") not in GROUP_ROLES:
            errors.append(f"{gpath}.semantic_role: 허용되지 않은 값 {group.get('semantic_role')!r}")
        anchor = group.get("anchor_after_block_id")
        if anchor is not None and anchor not in blocks_by_id:
            errors.append(f"INV-12 {gpath}.anchor_after_block_id: 대상 block_id {anchor!r} 없음")

        items = group.get("items")
        if not isinstance(items, list) or not items:
            errors.append(f"{gpath}.items: 최소 1개 이상의 항목 필요")
            continue
        indices: list[int] = []
        for iidx, item in enumerate(items):
            ipath = f"{gpath}.items[{iidx}]"
            if not _check_exact_keys(item, item_keys, ipath, errors):
                if not isinstance(item, dict):
                    continue
            if item.get("ref_kind") not in REF_KINDS:
                errors.append(f"{ipath}.ref_kind: 허용되지 않은 값 {item.get('ref_kind')!r}")
            idx_val = item.get("index")
            if gtype == "ordered":
                if not _is_int(idx_val) or idx_val < 0:
                    errors.append(f"INV-08 {ipath}.index: ordered 그룹은 0 이상 정수 index 필수")
                else:
                    indices.append(idx_val)
            elif idx_val is not None and (not _is_int(idx_val) or idx_val < 0):
                errors.append(f"{ipath}.index: null 또는 0 이상 정수여야 함")
        if gtype == "ordered" and sorted(indices) != list(range(len(items))):
            errors.append(f"INV-08 {gpath}: ordered 그룹 index는 0..{len(items) - 1} 연속이어야 함")

    if not isinstance(root_id, str) or root_id not in groups_by_id:
        errors.append(f"$.reading_order.root_group_id: 존재하지 않는 그룹 {root_id!r}")
        return

    block_visits: dict[str, int] = {}
    visiting_groups: set[str] = set()
    visited_groups: set[str] = set()

    def dfs(gid: str) -> None:
        if gid in visiting_groups:
            errors.append(f"INV-07 $.reading_order: 그룹 순환 감지 ({gid})")
            return
        if gid in visited_groups:
            errors.append(f"INV-07 $.reading_order: 그룹 중복 참조 감지 ({gid})")
            return
        visiting_groups.add(gid)
        group = groups_by_id[gid]
        for item in group.get("items", []):
            if not isinstance(item, dict):
                continue
            kind = item.get("ref_kind")
            ref_id = item.get("ref_id")
            if kind == "group":
                if ref_id not in groups_by_id:
                    errors.append(f"INV-07 {gid}: 존재하지 않는 하위 그룹 {ref_id!r}")
                else:
                    dfs(ref_id)
            elif kind == "block":
                if ref_id not in blocks_by_id:
                    errors.append(f"INV-07 {gid}: 존재하지 않는 block_id {ref_id!r}")
                else:
                    layer = blocks_by_id[ref_id].get("content_layer")
                    if layer in NON_FLOW_LAYERS:
                        errors.append(f"INV-06 {gid}: 비흐름 계층({layer}) 블록 {ref_id!r} 혼입 금지")
                    block_visits[ref_id] = block_visits.get(ref_id, 0) + 1
        visiting_groups.remove(gid)
        visited_groups.add(gid)

    dfs(root_id)

    for bid, block in blocks_by_id.items():
        if block.get("content_layer") == "body":
            count = block_visits.get(bid, 0)
            if count == 0:
                errors.append(f"INV-07 $.reading_order: body 블록 {bid!r} 누락(고아 블록)")
            elif count > 1:
                errors.append(f"INV-07 $.reading_order: body 블록 {bid!r} 중복 참조({count}회)")


def _validate_section_tree(
    sections: Any, blocks_by_id: dict[str, dict[str, Any]], errors: list[str]
) -> None:
    if not isinstance(sections, list):
        errors.append("$.section_tree: 배열이어야 함")
        return
    sec_keys = {"section_id", "parent_section_id", "level", "title", "heading_block_id", "breadcrumb"}
    sec_by_id: dict[str, dict[str, Any]] = {}
    for idx, sec in enumerate(sections):
        spath = f"$.section_tree[{idx}]"
        if not _check_exact_keys(sec, sec_keys, spath, errors):
            if not isinstance(sec, dict):
                continue
        sid = sec.get("section_id")
        if not isinstance(sid, str) or not RE_SECTION_ID.match(sid):
            errors.append(f"{spath}.section_id: 패턴 위반")
        elif sid in sec_by_id:
            errors.append(f"{spath}.section_id: 중복 section_id {sid!r}")
        else:
            sec_by_id[sid] = sec
        title = sec.get("title")
        if not isinstance(title, str) or not title:
            errors.append(f"{spath}.title: 비어 있지 않은 문자열이어야 함")
        else:
            _check_text_hygiene(title, f"{spath}.title", errors)
        level = sec.get("level")
        if not _is_int(level) or not (1 <= level <= 6):
            errors.append(f"{spath}.level: 1..6 정수여야 함")
        hbid = sec.get("heading_block_id")
        if not isinstance(hbid, str) or hbid not in blocks_by_id:
            errors.append(f"INV-11 {spath}.heading_block_id: 대상 block_id {hbid!r} 없음")
        crumb = sec.get("breadcrumb")
        if not isinstance(crumb, list) or not crumb or not all(isinstance(c, str) and c for c in crumb):
            errors.append(f"{spath}.breadcrumb: 비어 있지 않은 문자열 배열이어야 함")

    for sid, sec in sec_by_id.items():
        parent_id = sec.get("parent_section_id")
        if parent_id is not None:
            if parent_id not in sec_by_id:
                errors.append(f"INV-11 {sid}: parent_section_id {parent_id!r} 없음")
                continue
            parent_level = sec_by_id[parent_id].get("level")
            cur_level = sec.get("level")
            if _is_int(parent_level) and _is_int(cur_level) and cur_level <= parent_level:
                errors.append(f"INV-11 {sid}: 자식 level({cur_level})이 부모 level({parent_level}) 이하")

        # 순환 탐지 및 breadcrumb 정확성 검증
        seen: set[str] = set()
        expected_titles: list[str] = []
        cur_id: str | None = sid
        cyclic = False
        while cur_id is not None and cur_id in sec_by_id:
            if cur_id in seen:
                errors.append(f"INV-11 {sid}: section_tree 순환 감지")
                cyclic = True
                break
            seen.add(cur_id)
            t = sec_by_id[cur_id].get("title")
            if isinstance(t, str):
                expected_titles.append(t)
            cur_id = sec_by_id[cur_id].get("parent_section_id")
        if not cyclic:
            expected_titles.reverse()
            if sec.get("breadcrumb") != expected_titles:
                errors.append(f"INV-11 {sid}: breadcrumb 불일치 (기대: {expected_titles}, 실제: {sec.get('breadcrumb')})")

    for bid, block in blocks_by_id.items():
        bsid = block.get("section_id")
        if bsid is not None and bsid not in sec_by_id:
            errors.append(f"INV-11 $.blocks[{bid}].section_id: 존재하지 않는 section_id {bsid!r}")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: validate_flow_ir.py <flow.json>", file=sys.stderr)
        return 2
    target = Path(argv[1])
    if not target.exists():
        print(f"file not found: {target}", file=sys.stderr)
        return 2
    doc = json.loads(target.read_text(encoding="utf-8"))
    errors = validate_flow_ir(doc)
    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1
    print(f"[PASS] {target} (flow.ir.v1 schema + 12 invariants verified)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
