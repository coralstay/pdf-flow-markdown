---
title: docs/README
description: 'pdf-flow-markdown 전체 문서 지도(1~6단계 설계 로드맵, 스키마·계약, 보안·지속적 통합, 검증 리포트)'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# pdf-flow-markdown 문서 지도

본 문서는 `coralstay/pdf-flow-markdown` 저장소의 단계별 설계 정본, 스키마 계약, 운영·보안 경계, 검증 리포트 경로를 한 곳에 모아 정리합니다.

## 1. 단계별 설계 정본 (`Stage 1` ~ `Stage 6`)

| 단계 | 문서 | 상태 | 핵심 내용 |
| :---: | :--- | :---: | :--- |
| 1단계 | [00. 문제 정의 · 프로젝트 목적 · 요구사항 명세](00-problem-and-requirements.md) | 확정 (2026-12-19) | 문제 정의, `doctree` 회고, 5계층 표준 근거, `EARS` `P0~P2` 요구사항, 2개 저장소 분리 경계 |
| 2단계 | [ADR-0001: 읽기 흐름 국제 표준 매핑 · `flow.ir.v1` · `pmd.v2`](adr/0001-reading-flow-standards-and-ir-schema.md) | 확정 (2026-12-19) | 5계층 표준 1:1 매핑, [`spec/flow.ir.v1.schema.json`](../spec/flow.ir.v1.schema.json), `pmd.v2` 결정론적 렌더링 규격 |
| 3단계 | [ADR-0002: 통제 비교 실험 설계 · `OmniDocBench` · 대안 엔진 후보](adr/0002-evaluation-benchmark-and-engine-comparison.md) | 설계 완료 (실측 대기) | 사전 등록 가설(`H1~H4`), `Apple M1 8 GiB` 게이트, 5개 층화 표본, [`scripts/eval_flow_benchmark.py`](../scripts/eval_flow_benchmark.py) |
| 4단계 | `docs/adr/0003-architecture-and-adapter-boundaries.md` | 예정 | 선정 엔진 기반 변환 파이프라인 아키텍처 및 어댑터 경계 |
| 5단계 | `docs/adr/0004-cli-security-copyright-and-cost-boundaries.md` | 예정 | 명령줄 인터페이스 상세 계약, 저작권·기밀 격리, 로컬 `$0` 비용 경계 |
| 6단계 | `docs/reports/` · `docs/ops-reports/` · `docs/operations/` | 예정 | `coralstay` 표준 검증·운영·파이프라인 리포트 연동 |

## 2. 계약 · 보안 · 지속적 통합 · 검증 문서

| 역할 | 문서 | 요약 |
| :--- | :--- | :--- |
| CLI 계약 · 스키마 | [docs/cli-contract.md](cli-contract.md) | `flow.ir.v1` 스키마 검증기와 `OmniDocBench` 채점 하네스 입출력·종료 코드 계약 |
| CI/CD · 검증 가이드 | [docs/cicd-guide.md](cicd-guide.md) | `Makefile`, 로컬 Git 훅(`.githooks/`), GitHub Actions 지속적 통합 게이트 |
| 보안 · 권한 경계 | [docs/security-boundary.md](security-boundary.md) | 저작권 PDF/EPUB 유입 3중 차단, SSH 전용 푸시, `main` 직접 푸시 차단, 비밀 스캔 |
| 실측 리포트 | [docs/docsync/VERIFICATION.md](docsync/VERIFICATION.md) | `docsync` v2.1 자동 생성 검증 요약 |
| 참고 자료 | [references/README.md](../references/README.md) | 5계층 국제·실무 표준 및 문헌 출처 목록 |
