---
title: pdf-flow-markdown 기술 스택 · 공식 문서 · 표준·오픈소스 추적 허브
description: 'pdf-flow-markdown의 flow.ir.v1 JSON Schema, pmd.v2 포터블 마크다운 규격, 채점 하네스 및 보안·CI 정합성 전 기술 스택 추적 지도'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-24'
updated_date: '2026-12-24'
---
<!--
[왜] pdf-flow-markdown 기술 스택을 코드·공식 문서·표준/오픈소스로 1:1 추적한다.
[동작] catalog.json에서 영역별 문서와 전체 기술 표를 결정론적으로 렌더링한다.
[확인] python3 scripts/generate_tech_stack_docs.py --check 및 python3 -m unittest scripts/test_tech_stack_docs.py -v 실행으로 검증한다.
[한계] 오프라인 정합성만 검증하며 외부 URL 응답 코드는 별도 점검 대상이다.
-->

# pdf-flow-markdown 기술 스택 · 공식 문서 · 표준·오픈소스 추적 허브

이 디렉터리는 `pdf-flow-markdown` 저장소에 적용된 전체 기술 스택을 **우리 코드 → 공식 문서 루트 → 공식 문서 세부 절 → 표준·오픈소스 고정 참조** 4단계로 추적하는 단일 정본 허브입니다.

- **단일 정본 데이터**: [`catalog.json`](catalog.json) (총 **7종 기술** · 공식 문서 세부 절 **7건** · 표준/오픈소스 고정 참조 **4건**)
- **자동 무결성 검증**: `python3 scripts/generate_tech_stack_docs.py --check` (로컬 경로 실존 · 움직이는 브랜치 금지 · 워크플로 커버리지 · 마크다운 일치)
- **연계 문서**: [문제 정의 및 요구사항](../00-problem-and-requirements.md)
- **연계 문서**: [ADR-0001 읽기 흐름 표준 및 IR 스키마](../adr/0001-reading-flow-standards-and-ir-schema.md)
- **연계 문서**: [CLI 계약](../cli-contract.md)
- **연계 문서**: [보안 및 저작권 경계](../security-boundary.md)

---

## 1. 영역별 상세 추적 문서

| 영역 문서 | 포함 기술 수 | 다루는 범위 |
| :--- | ---: | :--- |
| [01. flow.ir.v1 규격 · 포터블 마크다운 · Python 채점 하네스](01-spec-and-harness.md) | 4 | Python 3.9+ 표준 라이브러리 검증기·벤치마크 채점 하네스, JSON Schema Draft 2020-12 flow.ir.v1 계약, CommonMark/pmd.v2 규격, unittest 스위트 |
| [02. 지속적 통합(CI) · 보안 스캔 · 문서 일관성](02-ci-security-and-governance.md) | 3 | GitHub Actions CI·actionlint, Gitleaks 비밀 스캔, docsync v2.1 및 source-header 엄격 검증 계층 |

---

## 2. 전체 기술 스택 한눈에 보기

| 영역 | 기술 | 버전 / 고정 기준 | 역할 요약 | 공식 문서 | 상세 추적 카드 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 01. flow.ir.v1 규격 · 포터블 마크다운 · Python 채점 하네스 | **Python 3.9+ Standard Library (IR Validator & Benchmark Harness)** | `Python 3.9+ (외부 의존성 0개)` | flow.ir.v1 12대 불변식(INV-01~INV-12) 검증기와 읽기 흐름 벤치마크 채점 하네스를 외부 패키지 없이 실행 | [공식 문서](https://docs.python.org/3/library/index.html) | [상세 추적](01-spec-and-harness.md#python-39-standard-library-ir-validator--benchmark-harness-python-39-외부-의존성-0개) |
| 01. flow.ir.v1 규격 · 포터블 마크다운 · Python 채점 하네스 | **JSON Schema Draft 2020-12 (flow.ir.v1)** | `Draft 2020-12 · flow.ir.v1` | 이미지 기반 PDF의 블록·다단·페이지 넘김 읽기 순서를 표현하는 flow.ir.v1 기계 판독 스키마 정본 정의 | [공식 문서](https://json-schema.org/draft/2020-12/json-schema-core) | [상세 추적](01-spec-and-harness.md#json-schema-draft-2020-12-flowirv1-draft-2020-12--flowirv1) |
| 01. flow.ir.v1 규격 · 포터블 마크다운 · Python 채점 하네스 | **CommonMark & Portable Markdown (pmd.v2)** | `CommonMark 0.31.2 · pmd.v2` | flow.ir.v1에서 결정론적 포터블 마크다운(.pmd.md)으로 직렬화하기 위한 표준 문법·머리말 규약 정의 | [공식 문서](https://spec.commonmark.org/0.31.2/) | [상세 추적](01-spec-and-harness.md#commonmark--portable-markdown-pmdv2-commonmark-0312--pmdv2) |
| 01. flow.ir.v1 규격 · 포터블 마크다운 · Python 채점 하네스 | **Python unittest (Schema · Benchmark · Guard Suites)** | `Python stdlib unittest` | flow.ir.v1 스키마·불변식, 채점 하네스, 저작권·헤더 보안 가드를 단위 테스트로 자동 검증 | [공식 문서](https://docs.python.org/3/library/unittest.html) | [상세 추적](01-spec-and-harness.md#python-unittest-schema--benchmark--guard-suites-python-stdlib-unittest) |
| 02. 지속적 통합(CI) · 보안 스캔 · 문서 일관성 | **GitHub Actions & actionlint** | `ubuntu-24.04 · SHA-pinned · actionlint v1.7.12` | 매 PR마다 스키마·채점 하네스·저작권 파일 차단·actionlint SHA-256 검증을 자동 실행 | [공식 문서](https://docs.github.com/en/actions) | [상세 추적](02-ci-security-and-governance.md#github-actions--actionlint-ubuntu-2404--sha-pinned--actionlint-v1712) |
| 02. 지속적 통합(CI) · 보안 스캔 · 문서 일관성 | **Gitleaks Secret Scan** | `gitleaks-action v3.0.0 (SHA pinned)` | 전체 Git 이력과 로컬 작업 트리에서 API 키·토큰·개인키 유출을 fail-closed 차단 | [공식 문서](https://github.com/gitleaks/gitleaks) | [상세 추적](02-ci-security-and-governance.md#gitleaks-secret-scan-gitleaks-action-v300-sha-pinned) |
| 02. 지속적 통합(CI) · 보안 스캔 · 문서 일관성 | **docsync v2.1 & source-header** | `docsync v2.1.0 (72af3e402252) · source-header` | cli_engine 필수 문서 매트릭스·원시 JUnit/Gitleaks 재파싱·YAML 4절 헤더 정합성을 강제 | [공식 문서](https://github.com/coralstay/docsync) | [상세 추적](02-ci-security-and-governance.md#docsync-v21--source-header-docsync-v210-72af3e402252--source-header) |
