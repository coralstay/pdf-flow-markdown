---
title: pdf-flow-markdown 기술 스택 — 01. flow.ir.v1 규격 · 포터블 마크다운 · Python 채점 하네스
description: 'Python 3.9+ 표준 라이브러리 검증기·벤치마크 채점 하네스, JSON Schema Draft 2020-12 flow.ir.v1 계약, CommonMark/pmd.v2 규격, unittest 스위트'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-24'
updated_date: '2026-12-24'
---
<!--
[왜] 01. flow.ir.v1 규격 · 포터블 마크다운 · Python 채점 하네스 영역의 기술 근거·코드·공식 문서 참조를 고정한다.
[동작] docs/tech-stack/catalog.json에서 영역별 기술 카드를 렌더링한다.
[확인] python3 scripts/generate_tech_stack_docs.py --check 실행으로 1:1 일치를 검증한다.
[한계] 외부 문서 URL 도달 가능성은 오프라인 --check 범위 밖이다.
-->

# 01. flow.ir.v1 규격 · 포터블 마크다운 · Python 채점 하네스

> 상위 허브: [pdf-flow-markdown 기술 스택 추적 허브](README.md) · 단일 정본: [`catalog.json`](catalog.json)

Python 3.9+ 표준 라이브러리 검증기·벤치마크 채점 하네스, JSON Schema Draft 2020-12 flow.ir.v1 계약, CommonMark/pmd.v2 규격, unittest 스위트

---

## Python 3.9+ Standard Library (IR Validator & Benchmark Harness) (`Python 3.9+ (외부 의존성 0개)`)

- **분류**: 규격 검증 · 채점 하네스
- **역할**: flow.ir.v1 12대 불변식(INV-01~INV-12) 검증기와 읽기 흐름 벤치마크 채점 하네스를 외부 패키지 없이 실행
- **공식 문서 루트**: [https://docs.python.org/3/library/index.html](https://docs.python.org/3/library/index.html)
- **오픈소스 · 표준 저장소**: [https://github.com/python/cpython](https://github.com/python/cpython) (`v3.12.8`)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`scripts/validate_flow_ir.py`](../../scripts/validate_flow_ir.py) | flow.ir.v1 스키마 및 12대 불변식 오프라인 검증기 |
| [`scripts/eval_flow_benchmark.py`](../../scripts/eval_flow_benchmark.py) | 읽기 흐름 보존 정확도 채점 하네스 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| Python Standard Library | [링크](https://docs.python.org/3/library/index.html) | 외부 패키지 의존 없이 스키마·불변식·채점 하네스를 결정론적으로 실행 |

### 3. 표준 · 오픈소스 고정 참조

| 항목 | 고정 참조 | 근거 |
| :--- | :--- | :--- |
| python/cpython v3.12.8 태그 | [참조](https://github.com/python/cpython/releases/tag/v3.12.8) | CI 기준 Python 런타임 태그 |

---

## JSON Schema Draft 2020-12 (flow.ir.v1) (`Draft 2020-12 · flow.ir.v1`)

- **분류**: 중간 표현 계약 스키마
- **역할**: 이미지 기반 PDF의 블록·다단·페이지 넘김 읽기 순서를 표현하는 flow.ir.v1 기계 판독 스키마 정본 정의
- **공식 문서 루트**: [https://json-schema.org/draft/2020-12/json-schema-core](https://json-schema.org/draft/2020-12/json-schema-core)
- **소스 공개 경계**: `standard` (공식 표준·규격 또는 플랫폼 내장 — 공식 문서 참조)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`spec/flow.ir.v1.schema.json`](../../spec/flow.ir.v1.schema.json) | flow.ir.v1 공식 JSON Schema 정본 |
| [`docs/adr/0001-reading-flow-standards-and-ir-schema.md`](../../docs/adr/0001-reading-flow-standards-and-ir-schema.md) | 국제·실무 표준과 flow.ir.v1 매핑 설계 결정 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| JSON Schema 2020-12 Core | [링크](https://json-schema.org/draft/2020-12/json-schema-core) | 명시적 타입·필수 필드·추가 속성 차단으로 중간 표현 계약 강제 |

---

## CommonMark & Portable Markdown (pmd.v2) (`CommonMark 0.31.2 · pmd.v2`)

- **분류**: 출력 문서 표준
- **역할**: flow.ir.v1에서 결정론적 포터블 마크다운(.pmd.md)으로 직렬화하기 위한 표준 문법·머리말 규약 정의
- **공식 문서 루트**: [https://spec.commonmark.org/0.31.2/](https://spec.commonmark.org/0.31.2/)
- **소스 공개 경계**: `standard` (공식 표준·규격 또는 플랫폼 내장 — 공식 문서 참조)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`docs/adr/0001-reading-flow-standards-and-ir-schema.md`](../../docs/adr/0001-reading-flow-standards-and-ir-schema.md) | pmd.v2 포터블 마크다운 규격 및 결정론적 렌더링 기준 |
| [`docs/cli-contract.md`](../../docs/cli-contract.md) | CLI 입출력 계약 및 오류 규격 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| CommonMark 0.31.2 Specification | [링크](https://spec.commonmark.org/0.31.2/) | 모호함 없는 마크다운 구문 규칙으로 도구 간 일관된 렌더링 보장 |

---

## Python unittest (Schema · Benchmark · Guard Suites) (`Python stdlib unittest`)

- **분류**: 단위 · 회귀 검증
- **역할**: flow.ir.v1 스키마·불변식, 채점 하네스, 저작권·헤더 보안 가드를 단위 테스트로 자동 검증
- **공식 문서 루트**: [https://docs.python.org/3/library/unittest.html](https://docs.python.org/3/library/unittest.html)
- **소스 공개 경계**: `standard` (공식 표준·규격 또는 플랫폼 내장 — 공식 문서 참조)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`scripts/test_flow_schema.py`](../../scripts/test_flow_schema.py) | flow.ir.v1 스키마·불변식 단위 테스트 |
| [`scripts/test_eval_benchmark.py`](../../scripts/test_eval_benchmark.py) | 채점 하네스 단위 테스트 |
| [`scripts/test_guards.py`](../../scripts/test_guards.py) | 저작권 바이너리·헤더 가드 테스트 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| unittest Test Discovery | [링크](https://docs.python.org/3/library/unittest.html) | 외부 러너 없이 scripts/test_*.py 전수 실행 |
