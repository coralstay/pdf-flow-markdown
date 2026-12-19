---
title: README
description: 'coralstay/pdf-flow-markdown — 이미지 기반 PDF에서 사람 기준 문맥의 흐름을 보존해 포터블 마크다운으로 변환하기 위한 표준 메타데이터 규격·통제 평가·변환 도구'
authors: [coralstay]
license: Apache-2.0
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# pdf-flow-markdown

> **[현재 상태: 1·2단계 확정 · 3단계(`통제 비교 실험 설계 · 채점 하네스`) 초안 완료 · 라이브 엔진 실측 대기]**
> 학습·코딩 에이전트 문맥용으로 **이미지로 된 PDF**(기술 서적·공식 문서·코드 포함)를 **사람이 이해하는 문맥의 흐름(`Reading Flow`)을 보존한 포터블 마크다운(`.pmd.md`)**으로 변환하기 위한 표준 기반 설계·평가·도구 저장소입니다.

기존 `doctree` 전사 모듈의 실패(표준 흐름 메타데이터 부재, 정규식·다단계 프롬프트 땜질, 통제 실험 설계 부재)를 되풀이하지 않기 위해, 코드를 작성하기 전에 `settlebook` 방식의 단계별 설계 문서와 국제·실무 표준 근거를 먼저 확정합니다.

---

## 1. 핵심 설계 방향

- **이중 정본 구조 (`Dual-SSOT`)**:
  1. **1차 정본 (`document.flow.json`)**: `ISO 14289-2 (PDF/UA-2)`, `PAGE XML (ReadingOrder)`, `W3C DPUB-ARIA 1.1`, `DocLayNet`, `IBM DoclingDocument` 표준 개념에 맞춘 흐름 중간 표현(`body`/`furniture`/`groups`/`ReadingOrder`/`provenance`)
  2. **2차 표현 (`document.pmd.md`)**: 1차 정본에서 결정론적으로 렌더링한 포터블 마크다운(`CommonMark` + `Dublin Core` YAML + 섹션 경로·보조 블록 경계·페이지 앵커)
- **통제 평가 우선**: 기존 `doctree` 코드를 이식하지 않고, `OmniDocBench (CVPR 2025)` 4대 표준 지표(읽기 순서·편집 거리·표 `TEDS`·수식 `CDM`)로 대안 엔진을 비교 검증한 뒤 엔진을 확정합니다.
- **2개 저장소 분리 경계 (`1안` 확정)**: 본 저장소는 표준 규격·순수 변환 코어 라이브러리·통제 평가 하네스·로컬 명령줄 인터페이스(`CLI`)를 전담하며, 3단계 통제 비교(`ADR-0002`)를 통과한 이후에만 `coralstay/pdf-flow-server`(구 `media-orchestrator`)에 버전 고정 라이브러리 의존성으로 주입합니다.
- **저작권·보안 경계**: 개인 보유 원서 PDF(`doctree` 목록 참조)는 로컬 평가 입력으로만 사용하며 `.gitignore`·`pre-commit`·`pre-push` 3중 가드로 Git 커밋·푸시를 원천 차단합니다.

---

## 2. 문서 로드맵 (`settlebook` 방식 순차 작성)

| 단계 | 문서 | 상태 | 내용 |
| :---: | :--- | :---: | :--- |
| **1단계** | **[00. 문제 정의 · 프로젝트 목적 · 요구사항 명세](docs/00-problem-and-requirements.md)** | **확정 (2026-12-19)** | 문제 정의, `doctree` 실패 회고, 5계층 국제·실무 표준 근거, `EARS` `P0~P2` 요구사항, 2개 저장소 분리 경계 |
| **2단계** | **[ADR-0001: 읽기 흐름 국제 표준 매핑 · `flow.ir.v1` JSON Schema · `pmd.v2` 규격](docs/adr/0001-reading-flow-standards-and-ir-schema.md)** | **확정 (2026-12-19)** | 5계층 표준 1:1 매핑, [`spec/flow.ir.v1.schema.json`](spec/flow.ir.v1.schema.json), `pmd.v2` 결정론적 렌더링 규칙, 검증 단위 테스트 |
| **3단계** | **[ADR-0002: 통제 비교 실험 설계 · `OmniDocBench` 평가 기준 · 대안 엔진 후보](docs/adr/0002-evaluation-benchmark-and-engine-comparison.md)** | **설계 완료 (실측 대기)** | 사전 등록 가설(`H1~H4`), `Apple M1 8 GiB` 게이트(`G1~G4`), 5개 층화 표본 설계, [`scripts/eval_flow_benchmark.py`](scripts/eval_flow_benchmark.py) |
| **4단계** | `docs/adr/0003-architecture-and-adapter-boundaries.md` | 예정 | 선정 엔진 기반 파이프라인 아키텍처 및 어댑터 경계 |
| **5단계** | `docs/adr/0004-cli-security-copyright-and-cost-boundaries.md` | 예정 | `CLI` 계약, 저작권·기밀 격리, `$0` 로컬 비용 경계 |
| **6단계** | `docs/reports/` · `docs/ops-reports/` · `docs/operations/` | 예정 | `coralstay` 3대 표준 검증·운영·파이프라인 리포트 |

---

## 3. 로컬 가드 활성화 및 검증

```bash
make hooks   # .githooks/pre-commit 및 pre-push 활성화 (저작권 PDF·비밀·HTTPS/main 푸시 차단)
make check   # source-header --strict + 가드 단위 테스트 + Gitleaks 비밀 스캔
```
