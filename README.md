---
title: README
description: 'coralstay/pdf-flow-markdown — 이미지 기반 PDF에서 사람 기준 문맥의 흐름을 보존해 포터블 마크다운으로 변환하기 위한 표준 메타데이터 규격·통제 평가·변환 도구'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-24'
---

# pdf-flow-markdown

- **소개**: 이미지 기반 PDF(스캔·래스터 기술 서적 및 공식 문서)에서 사람 기준 읽기 흐름(`Reading Flow`)을 보존해 표준 중간 표현(`flow.ir.v1`)과 결정론적 포터블 마크다운(`pmd.v2`, `.pmd.md`)으로 변환하기 위한 표준 규격·통제 평가·변환 엔진 저장소입니다.
- **실측 · 특징**: 1·2단계 규격 확정 및 3단계 통제 실험 설계 완료(라이브 엔진 실측 대기), `flow.ir.v1` JSON Schema (`Draft 2020-12`, 12대 불변식 `INV-01`~`INV-12`), 무의존 Python 단위 테스트 16건 통과, `source-header --strict`·`gitleaks`·저작권 PDF 3중 차단 가드 적용.
- **설치 · CLI**: [CLI 계약 · 스키마](docs/cli-contract.md) · [`spec/flow.ir.v1.schema.json`](spec/flow.ir.v1.schema.json) · [`scripts/validate_flow_ir.py`](scripts/validate_flow_ir.py) · [`scripts/eval_flow_benchmark.py`](scripts/eval_flow_benchmark.py)
- **설계 · 운영 문서**: [문제 정의·요구사항](docs/00-problem-and-requirements.md) · [아키텍처 (ADR-0001)](docs/adr/0001-reading-flow-standards-and-ir-schema.md) · [CI/CD·검증 가이드](docs/cicd-guide.md) · [보안·저작권 경계](docs/security-boundary.md) · [전체 문서](docs/README.md) · [기술 스택 7종 추적 허브](docs/tech-stack/README.md)
- **실측 · 근거**: [통제 비교 실험 설계 (ADR-0002)](docs/adr/0002-evaluation-benchmark-and-engine-comparison.md) · [실측 리포트](docs/docsync/VERIFICATION.md) · [참고 자료](references/README.md)

## 1. 핵심 구조

기존 `doctree` 전사 파이프라인의 구조적 실패(표준 흐름 메타데이터 부재, 정규식·다단계 프롬프트 땜질, 통제 실험 부재)를 반복하지 않기 위해 코드 구현 전에 이중 정본 규격과 정량 평가 기준을 먼저 고정했습니다.

- **이중 정본 구조 (`Dual-SSOT`)**:
  - **1차 정본 (`document.flow.json`, `flow.ir.v1`)**: `ISO 14289-2 (PDF/UA-2)`, `PAGE XML (ReadingOrder)`, `W3C DPUB-ARIA 1.1`, `DocLayNet`, `IBM DoclingDocument` 표준 개념에 1:1 매핑한 흐름 중간 표현(`body`/`furniture`/`groups`/`ReadingOrder`/`provenance`/`continues_from`/`continues_to`).
  - **2차 표현 (`document.pmd.md`, `pmd.v2`)**: 1차 정본에서 결정론적으로 렌더링한 포터블 마크다운(`CommonMark` + `Dublin Core` YAML + 섹션 경로·보조 블록 경계·페이지 앵커).
- **통제 평가 우선**: `OmniDocBench (CVPR 2025)` 4대 지표(읽기 순서·편집 거리·표 `TEDS`·수식 `CDM`)와 `Apple M1 8 GiB` 메모리 게이트로 대안 엔진 5종을 비교 검증한 뒤 코어 엔진을 확정합니다.

## 2. 저장소 구조

| 경로 | 역할 |
| :--- | :--- |
| `spec/flow.ir.v1.schema.json` | 1차 정본 `flow.ir.v1` JSON Schema (`Draft 2020-12`, 엄격 객체 검증) |
| `spec/examples/` | 2단·교차 페이지 표준 픽스처(`sample-two-column-crosspage.flow.v1.json`) |
| `scripts/validate_flow_ir.py` | 스키마 구조 및 12대 의미 불변식(`INV-01`~`INV-12`) 검증기 |
| `scripts/eval_flow_benchmark.py` | `OmniDocBench` 정렬·문맥 흐름 전용 무의존 채점 하네스 |
| `scripts/test_*.py` | 스키마·채점 하네스·보안 가드 단위 테스트 16건 |
| `docs/` | 단계별 설계 정본(`00-problem-and-requirements`, `ADR-0001`, `ADR-0002`), 계약·보안·검증 문서 |
| `.githooks/` · `.github/workflows/ci.yml` | 저작권 PDF·비밀·`main` 직접 푸시 차단 로컬 훅 및 원격 지속적 통합 워크플로 |

## 3. 빠른 시작

```bash
# 1. 로컬 Git 훅 활성화 (저작권 PDF·비밀·HTTPS/main 직접 푸시 차단)
make hooks

# 2. 전체 로컬 게이트 실행 (source-header --strict + unittest 16건 + Gitleaks)
make check

# 3. 표준 픽스처 스키마 검증 및 채점 하네스 스모크 실행
python3 scripts/validate_flow_ir.py spec/examples/sample-two-column-crosspage.flow.v1.json
python3 scripts/eval_flow_benchmark.py \
  spec/examples/sample-two-column-crosspage.flow.v1.json \
  spec/examples/sample-two-column-crosspage.flow.v1.json

# 4. docsync v2.1 오프라인 문서 일관성 검사
~/githubs/bin/docsync check . --strict
```

## 4. 문서 지도

| 단계 · 역할 | 문서 | 상태 | 요약 |
| :---: | :--- | :---: | :--- |
| 1단계 | [문제 정의 · 요구사항 명세](docs/00-problem-and-requirements.md) | 확정 (2026-12-19) | 문제 정의, 5계층 표준 근거, `EARS` `P0~P2` 요구사항, 2개 저장소 분리 경계 |
| 2단계 | [ADR-0001: `flow.ir.v1` · `pmd.v2` 규격](docs/adr/0001-reading-flow-standards-and-ir-schema.md) | 확정 (2026-12-19) | 국제·실무 표준 1:1 매핑, JSON Schema, 결정론적 렌더링 규칙 |
| 3단계 | [ADR-0002: 통제 비교 실험 설계](docs/adr/0002-evaluation-benchmark-and-engine-comparison.md) | 설계 완료 (실측 대기) | 사전 등록 가설(`H1~H4`), `Apple M1 8 GiB` 게이트, 후보 5종 비교 설계 |
| 계약 · 운영 | [CLI 계약](docs/cli-contract.md) · [CI/CD 가이드](docs/cicd-guide.md) · [보안 경계](docs/security-boundary.md) | 활성 | 스크립트 입출력 계약, 로컬·원격 검증 게이트, 저작권 3중 차단 정책 |
| 색인 · 근거 | [전체 문서 지도](docs/README.md) · [실측 리포트](docs/docsync/VERIFICATION.md) · [참고 자료](references/README.md) | 활성 | 1~6단계 전체 문서 목록, `docsync` 검증 요약, 5계층 표준 출처 |
| 기술 추적 | [기술 스택 7종 추적 허브](docs/tech-stack/README.md) | 활성 | 7종 기술 스택·공식 문서·표준/오픈소스 추적 지도 |

## 5. 적용 경계 및 라이선스

- **2개 저장소 분리 경계**: 본 저장소는 표준 규격·순수 변환 코어 라이브러리·통제 평가 하네스·로컬 명령줄 인터페이스만 전담하며, 3단계 통제 비교(`ADR-0002`)를 통과한 이후에만 `coralstay/pdf-flow-server`에 버전 고정 라이브러리 의존성으로 주입합니다. 웹 서버·분산 큐·클라우드 데이터베이스는 초기 범위에서 제외합니다.
- **저작권·보안 경계**: 개인 보유 원서 PDF는 로컬 평가 입력으로만 사용하며 `.gitignore`·`.githooks/pre-commit`·`.githooks/pre-push`·원격 지속적 통합 4중 경계로 Git 커밋·푸시를 차단합니다.
- **라이선스**: [`Apache-2.0`](LICENSE)
