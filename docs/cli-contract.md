---
title: docs/cli-contract
description: 'pdf-flow-markdown의 flow.ir.v1 JSON Schema 및 검증·채점 명령줄 스크립트 입출력 계약'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# CLI 계약 및 `flow.ir.v1` 스키마 규약

본 문서는 `coralstay/pdf-flow-markdown`의 기계 검증 스키마 정본과 현재 구현된 무의존 Python 명령줄 스크립트 2종의 입출력·종료 코드 계약을 정의합니다.

## 1. 기계 검증 스키마 정본

- 스키마 파일: [`spec/flow.ir.v1.schema.json`](../spec/flow.ir.v1.schema.json) (`JSON Schema Draft 2020-12`, `additionalProperties: false`)
- 표준 픽스처 예시: [`spec/examples/sample-two-column-crosspage.flow.v1.json`](../spec/examples/sample-two-column-crosspage.flow.v1.json)
- 핵심 의미 불변식(`INV-01` ~ `INV-12`): 비흐름 장식(`furniture`/`background`/`invisible`)의 `reading_order` 혼입 금지, `body` 고아·중복 블록 금지, 교차 페이지 `continues_from`/`continues_to` 양방향 대칭, `section_tree` 비순환, 정규화 `bbox` 범위 검증, 호스트 경로 비노출, `LF` 개행 고정.

## 2. 명령줄 스크립트 계약

| 명령 | 입력 (`In`) | 출력 (`Out`) | 종료 코드 |
| :--- | :--- | :--- | :--- |
| `python3 scripts/validate_flow_ir.py <flow.json>` | `flow.ir.v1` JSON 파일 경로 | 통과 여부 및 위반 불변식(`INV-xx`) 진단 메시지 | `0`: 스키마 및 12대 불변식 통과 / 비-`0`: 위반 또는 입력 오류 |
| `python3 scripts/eval_flow_benchmark.py <gold.json> <pred.json>` | 정답(`gold`)·예측(`pred`) `flow.ir.v1` JSON 파일 경로 | `text_score`, `reading_order_score`, `furniture_leak_rate`, `table_score`, `formula_score`, `cross_page_stitch_f1`, 종합 점수 JSON | `0`: 정상 채점 완료 / 비-`0`: 스키마 위반 또는 입력 오류 |

## 3. 후속 단계 확장 경계

- 3단계(`ADR-0002`) 통제 비교 실험 이후 4·5단계에서 변환 명령줄 인터페이스(`pdf-flow-markdown convert`)와 `pmd.v2` 결정론적 렌더러 계약을 본 문서와 `ADR-0004`에 추가합니다.
- 모든 명령줄 출력은 에이전트 파이프 소비를 위해 결정론적 JSON 요약과 명시적 비-`0` 오류 코드를 유지합니다.
