---
title: docs/00-problem-and-requirements
description: '1단계 문서: 이미지 기반 PDF에서 사람 기준 문맥의 흐름을 보존해 포터블 마크다운으로 변환하기 위한 문제 정의, 표준 근거, 요구사항 명세(P0·P1·P2) 및 제외 범위'
authors: [coralstay]
license: Apache-2.0
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# 00. 문제 정의 · 프로젝트 목적 · 요구사항 명세 (`Stage 1`)

> **[현재 단계 고지]**
> 이 문서는 `coralstay/pdf-flow-markdown`의 **1단계(문제 정의 및 요구사항 정본)** 문서입니다. 사용자 검토를 거쳐 **이중 정본 구조(`A안`)**와 **2개 저장소 분리 구조(`1안`: `pdf-flow-markdown` 독립 코어 완성 및 검증 후 `pdf-flow-server` 주입)**가 확정되었으며, 현재 2단계([`docs/adr/0001-reading-flow-standards-and-ir-schema.md`](./adr/0001-reading-flow-standards-and-ir-schema.md)) 작성을 병행하고 있습니다.

---

## 1. 왜 이 프로젝트가 필요한가 (`Why` · 문제와 배경)

### 1.1 해결하려는 핵심 문제
학습자 본인과 코딩·리서치 AI 에이전트가 활용할 **이미지로 된 PDF(스캔·래스터 페이지 중심의 기술 서적, 공식 문서, 코드 포함 문서)**를 **포터블 마크다운(`Portable Markdown`, `.pmd.md`)**으로 구조화 변환할 때, 단순 문자열 인식을 넘어 **사람이 읽고 이해하는 문맥의 흐름(`Reading Flow`)을 손실 없이 보존하는 것**이 본 프로젝트의 핵심 과제입니다.

이미지 기반 기술 서적은 본질적으로 2차원 페이지 위에 인쇄된 시각 배치물입니다. 이를 단순 광학 문자 인식(`Optical Character Recognition`)이나 평면 텍스트 추출기로 읽으면 다음과 같은 문맥 파괴가 발생합니다.
1. **읽기 순서 파괴**: 2단·다단 본문이 가로로 섞이거나, 상자 글(사이드바·콜아웃·팁)과 각주·머리글·바닥글이 본문 문장 한가운데 끼어들어 문맥이 끊깁니다.
2. **페이지 경계 단절**: 한 문단·표·코드 블록이 `N`페이지 끝에서 `N+1`페이지 시작으로 넘어갈 때 쪽번호·머리글에 의해 문장이 잘립니다.
3. **시각 요소와 본문의 참조 단절**: 그림(`Figure`), 표(`Table`), 수식(`Formula`), 코드 리스팅(`Code Listing`)과 그 캡션·본문 설명의 연결 관계가 사라집니다.
4. **이식성·역추적 부재**: 변환된 마크다운만으로는 원문 몇 페이지 어느 영역(`bbox`)에서 왔는지, 해당 블록이 본문인지 보조 각주인지 기계가 판별할 수 없습니다.

### 1.2 기존 `doctree` 모듈의 실패 원인 (선행 실험 회고)
기존 `doctree` 전사 파이프라인(및 이를 이식한 `pdf-flow-server` 구 `media-orchestrator/document-core`)이 실전에서 실패한 구조적 원인은 다음 세 가지입니다.
1. **실험 설계 부재**: "문맥의 흐름이 보존되었는가"를 판정할 정량 기준과 기준선(Ground Truth) 없이 구현부터 시작했습니다.
2. **표준 흐름 메타데이터 부재**: 기존 `pmd.v1` 규격은 인코딩·개행·호스트 경로 정화·코드 펜스 짝수·페이지 앵커(`<!-- page:N -->`) 등 파일 위생 불변식 6종만 정의했고, **읽기 순서·본문/장식 분리·의미 역할·원문 좌표(`bbox`)·교차 페이지 연속성 메타데이터가 `0건`**이었습니다.
3. **정규식 + 다단계 범용 프롬프트 땜질의 한계**: 깨진 1차 추출 텍스트를 수작업 정규식과 페이지당 2~4회 범용 시각 언어 모델 호출(`전사 → 구조화 → 자기교정 → 역추적`)로 복구하려 했으나, 문서 양식마다 규칙이 무너지고 비용·지연이 폭증했습니다.

---

## 2. 어떻게 접근하는가 (`How` · 입출력 경계와 이중 정본 구조)

### 2.1 입력 데이터와 저작권 경계 (`In`)
- **주 입력 유형**: **이미지로 된 PDF** (텍스트 레이어가 없거나 신뢰할 수 없는 스캔·래스터 페이지 기반 기술 서적, 공식 문서, 코드·수식·표 포함 문서).
- **로컬 평가 데이터 원천**: `doctree` 스냅샷(`.local_contents_cache.json`, `367건` 목록)이 추적하는 개인 보유 기술 서적 PDF 및 관련 공식 문서·소스 코드 링크에서 **문맥 흐름이 까다로운 대표 페이지**(다단 본문, 사이드바/콜아웃, 페이지 걸침 문단/코드/표, 수식, 한글·영문 혼재)를 선별해 로컬 전용 평가 입력으로 사용합니다.
- **저작권·공개 저장소 경계**: 저작권이 있는 원서 PDF 원본과 전체 발췌본은 **절대 Git 저장소에 커밋하지 않습니다**(`.gitignore`, `.githooks/pre-commit`, `.githooks/pre-push` 3중 차단). 공개 저장소에는 표준 규격, 스키마, 코드, 합성/오픈 라이선스 테스트 픽스처, 익명화된 정량 평가 점수만 보관합니다.

### 2.2 이중 정본 출력 구조 (`Out` · `A안` 확정)
마크다운 1개 파일에 2D 좌표와 읽기 순서 그래프를 모두 우겨 넣으면 가독성과 이식성이 무너지므로, **이중 정본(Dual-SSOT)** 구조를 채택합니다.

```text
[이미지 PDF 페이지 묶음]
        │
        ▼  (3단계 ADR-0002에서 통제 비교 후 엔진 선정)
[1차 정본: 표준 흐름 중간 표현 JSON — document.flow.json]
  • body (핵심 읽기 흐름 트리) vs furniture (머리글·바닥글·쪽번호 분리)
  • ReadingOrder (OrderedGroup 순차 흐름 + UnorderedGroup 사이드바·각주)
  • Semantic Role (W3C DPUB-ARIA / DocLayNet 표준 역할)
  • Cross-page continuity (continues_from / continues_to 문단·표·코드 봉합)
  • Provenance (page_no, 2D bbox, charspan, engine/model 버전)
        │
        ▼  (결정론적 순수 렌더러 — 동일 JSON => 바이트 동일 마크다운)
[2차 표현 정본: 포터블 마크다운 — document.pmd.md]
  • CommonMark / GitHub Flavored Markdown + Dublin Core(ISO 15836) YAML
  • 섹션 계층 브레드크럼 · 보조 블록(callout/footnote) 경계 · 페이지 앵커
  • 사람과 학습·코딩 에이전트(LLM)가 바로 소비 가능한 이식 포맷
```

---

## 3. 채택 기준이 되는 5계층 국제·실무 표준 및 1차 근거

본 프로젝트는 자작 규칙 대신 아래 5계층의 널리 쓰이는 표준을 직접 참조·매핑합니다(상세 스키마 매핑은 2단계 `ADR-0001`에서 확정).

| 계층 | 다루는 영역 | 표준 · 규격 (1차 근거) | 본 프로젝트 채택 요소 |
| :---: | :--- | :--- | :--- |
| **1** | 논리 구조 · 읽기 순서 · 장식 분리 | • **ISO 32000-2** (PDF 2.0) & **ISO 14289-2** (`PDF/UA-2`, 2024)<br>• **PAGE XML** (`PRImA` / `ICDAR` / `OCR-D`) | 시각 좌표와 분리된 논리 구조 트리(`StructTreeRoot`), 본문(`Content`) 대 비흐름 장식(`Artifact`), 보조 영역(`Aside`)·각주(`FENote`), `<ReadingOrder>` (`<OrderedGroup>` / `<UnorderedGroup>` / `<RegionRefIndexed>`) |
| **2** | 기술 서적 의미 역할 어휘 | • **W3C DPUB-ARIA 1.1** & **W3C WAI-ARIA 1.2** & **W3C EPUB 3.3 Structural Semantics**<br>• **NISO Z39.96** (`JATS` / `BITS` Book Interchange Tag Suite) | `doc-chapter`, `doc-tip`, `doc-notice`, `doc-example`, `doc-pullquote`, `doc-footnote`, `doc-endnote`, `doc-noteref`, `doc-pagebreak`, 일반 사이드바 `complementary`(`WAI-ARIA 1.2` / `HTML <aside>`), `<boxed-text>`·`<code>`·`<xref>`·`<fn>` 상호 참조 개념 |
| **3** | 문서 인공지능 레이아웃 · 중간 표현 | • **DocLayNet** (`IBM Research`, KDD 2022, 80,863페이지)<br>• **DoclingDocument** (`IBM Docling v2`, `MIT`, Pydantic/JSON Schema)<br>• **ReadingBank** (`Microsoft Research`, EMNLP 2021, 50만 페이지) | `DocLayNet` 11개 레이아웃 클래스 + `Docling DocItemLabel`의 `code` 확장, `ContentLayer`(`body`/`furniture`/`background`/`notes`/`invisible`), `groups`, `provenance`(`page_no`/`bbox`/`coord_origin`/`charspan`) 구조 |
| **4** | 포터블 마크다운 · 에이전트 문맥 | • **CommonMark** / **GitHub Flavored Markdown** + **Dublin Core (`ISO 15836`)** `YAML`<br>• **Contextual Retrieval** (Anthropic, 2024) | 이식성 불변식(`LF`, `Unicode NFC`, 경로 비노출, 코드 펜스 균형) + 섹션 계층 브레드크럼 + 블록 식별자 역추적 |
| **5** | 문맥 흐름 보존 정량 평가 | • **OmniDocBench** (`OpenDataLab`, CVPR 2025) | ① 읽기 순서(`Reading Order` + `Adjacency Search Match`), ② 본문(`Normalized Edit Distance`), ③ 표(**`TEDS`**), ④ 수식(**`CDM`**) |

---

## 4. 요구사항 명세 (`ISO/IEC/IEEE 29148` · `EARS` 형식 · `P0 / P1 / P2`)

### 4.1 필수 요구사항 (`P0` — 미충족 시 완료 불가)

| ID | 요구사항 (`EARS` 문장) | 확인 방법 (`Verify`) |
| :--- | :--- | :--- |
| **`REQ-P0-01`** | **언제나** 시스템은 머리글·바닥글·쪽번호 등 비흐름 장식(`furniture` / `Artifact`)을 핵심 본문 읽기 흐름(`body`)에서 분리하여 출력해야 한다. | `document.flow.json` 스키마 검증 및 `furniture` 혼입률 측정 단위 테스트 |
| **`REQ-P0-02`** | **다단 레이아웃 또는 복합 박스가 포함된 이미지 PDF 페이지가 주어졌을 때**, 시스템은 시각적 좌→우 스캔 순서가 아니라 사람 기준 논리 읽기 순서(`ReadingOrder` / `OrderedGroup`)를 명시적으로 기록하고 보존해야 한다. | 다단·복합 레이아웃 평가 세트 대상 `OmniDocBench` 읽기 순서 지표 검증 |
| **`REQ-P0-03`** | **사이드바·콜아웃·팁·예제·각주·캡션이 본문 주변에 배치되어 있을 때**, 시스템은 `W3C DPUB-ARIA` / `DocLayNet` 표준 역할로 분류하고 본문 문장을 끊지 않는 독립 블록(또는 참조 링크)으로 분리해야 한다. | 역할 분류 일치율 및 본문 문장 절단 0건 회귀 테스트 |
| **`REQ-P0-04`** | **문단·표·코드 블록이 `N`페이지에서 `N+1`페이지로 이어질 때**, 시스템은 연속성 메타데이터(`continues_from` / `continues_to`)를 기록하고 렌더링된 포터블 마크다운에서 문맥 단절 없이 봉합해야 한다. | 교차 페이지 문단·코드·표 봉합 테스트 케이스 검증 |
| **`REQ-P0-05`** | **모든 추출 블록에 대해**, 시스템은 `document.flow.json`의 `provenance` 필드에 원문 페이지 번호(`page_no`)와 정규화 2D 경계 상자(`bbox`), 처리 엔진·모델 버전을 빠짐없이 기록해야 한다. | `JSON Schema` 엄격 검증(`additionalProperties: false`) |
| **`REQ-P0-06`** | **동일한 `document.flow.json`이 입력되었을 때**, 마크다운 렌더러는 항상 바이트 단위 동일한 `document.pmd.md`(`LF`, `Unicode NFC`, 호스트 경로 비노출, 짝수 코드 펜스, 단조 페이지 앵커)를 결정론적으로 생성해야 한다. | 2회 연속 렌더링 `SHA-256` 해시 일치 및 `Hypothesis` 속성 테스트 |
| **`REQ-P0-07`** | **코드 블록·표·수식이 포함된 기술 문서가 주어졌을 때**, 시스템은 코드 들여쓰기와 언어 태그, 표 행·열 구조(`Markdown`/`HTML`), `LaTeX` 수식 구문을 보존해야 한다. | 표 `TEDS`, 수식 `CDM`, 코드 구문 유효성(`AST`/파서) 평가 |
| **`REQ-P0-08`** | **엔진 채택 결정 이전에**, 시스템은 동일한 이미지 PDF 평가 세트에서 독트리를 제외한 대안 후보(`Docling`, `MinerU 2.5`/`PaddleOCR-VL`, 상용 멀티모달/OCR API 등)를 `OmniDocBench` 4대 지표와 시간·비용으로 통제 비교해 근거를 남겨야 한다. | 3단계 `ADR-0002` 비교 실험 리포트 및 원시 점수 JSON 산출 |

### 4.2 중요 요구사항 (`P1` — 실사용 편의 및 비용 통제)

| ID | 요구사항 | 확인 방법 (`Verify`) |
| :--- | :--- | :--- |
| **`REQ-P1-01`** | 기본 실행 경로는 로컬 `macOS` (`Apple Silicon`) 환경에서 클라우드 상시 과금 `$0.00/월`로 동작해야 한다. | 로컬 오프라인 실행 테스트 및 클라우드 의존 0건 확인 |
| **`REQ-P1-02`** | 명령줄 인터페이스(`CLI`)는 표준 입력·인자·종료 코드·구조화 `JSON` 요약을 출력해 학습·코딩 에이전트 및 유닉스 파이프에서 직접 호출 가능해야 한다. | `CLI` 블랙박스 계약 테스트 |
| **`REQ-P1-03`** | 변환 실패 또는 저신뢰 페이지가 발생하면 전체 문서를 침묵 실패시키지 않고, 해당 페이지 번호·실패 사유·신뢰도를 리포트에 격리 기록해야 한다. | 결함·저화질 페이지 주입 단위 테스트 |
| **`REQ-P1-04`** | 모든 소스·문서는 `source-header lint --strict`와 모델 C 푸시 잠금(SSH 전용 · `main` 직접 푸시 차단 · 저작권 `.pdf`/`.epub` 차단 · `Gitleaks`)을 통과해야 한다. | `make check` 및 원격 지속적 통합 게이트 |

### 4.3 확장 요구사항 (`P2` — 핵심 품질 검증 이후 검토)

| ID | 요구사항 | 착수 조건 |
| :--- | :--- | :--- |
| **`REQ-P2-01`** | 코딩·리서치 에이전트가 직접 호출하는 로컬 `Model Context Protocol (모델 컨텍스트 프로토콜)` `stdio` 어댑터 제공 | `P0` 전 항목 및 평가 기준선 통과 후 |
| **`REQ-P2-02`** | `PDF` 외 비-PDF 원천(`EPUB`, 공식 `HTML`, `DOCX`)을 동일 `document.flow.json`으로 흡수하는 보조 어댑터 추가 | 이미지 PDF 파이프라인 확정 후 |

---

## 5. 무엇으로 확인하는가 (`Verify` · 단계별 완료 기준)

본 프로젝트는 코드를 먼저 쓰지 않고, 아래 6단계 문서를 `settlebook` 방식으로 순차 확정한 뒤 구현·평가에 진입합니다.

| 단계 | 문서 경로 | 상태 | 핵심 산출물 |
| :---: | :--- | :---: | :--- |
| **1단계** | [`docs/00-problem-and-requirements.md`](./00-problem-and-requirements.md) | **확정 (2026-12-19)** | 문제 정의, 표준 5계층, `EARS` `P0~P2` 요구사항, 2개 저장소 분리 경계, 제외 범위 |
| **2단계** | [`docs/adr/0001-reading-flow-standards-and-ir-schema.md`](./adr/0001-reading-flow-standards-and-ir-schema.md) | **확정 (2026-12-19)** | `spec/flow.ir.v1.schema.json` + `pmd.v2` 결정론적 렌더링 규격 + 표준 1:1 매핑 |
| **3단계** | [`docs/adr/0002-evaluation-benchmark-and-engine-comparison.md`](./adr/0002-evaluation-benchmark-and-engine-comparison.md) | **설계 완료 (실측 대기)** | `OmniDocBench` 통제 실험 설계 + `Apple M1 8 GiB` 게이트 + 채점 하네스 (`eval_flow_benchmark.py`) |
| **4단계** | `docs/adr/0003-architecture-and-adapter-boundaries.md` | 예정 | 최종 선정 엔진 기반 모듈 구조(`ExtractorPort` · `FlowNormalizer` · `PmdRenderer`) |
| **5단계** | `docs/adr/0004-cli-security-copyright-and-cost-boundaries.md` | 예정 | `CLI` 계약, 저작권·기밀 격리(`STRIDE`), `$0` 로컬 비용 경계 |
| **6단계** | `docs/reports/VERIFICATION_REPORT.md` · `docs/ops-reports/OPS_REPORT.md` · `docs/operations/CICD_GUIDE.md` | 예정 | `coralstay` 3대 표준 검증·운영·파이프라인 문서 및 기계 실측 연동 |

---

## 6. 어디까지이고 대가·한계는 무엇인가 (`Limit & Out of Scope`)

### 6.1 `pdf-flow-server`와의 2개 저장소 분리 경계 (`1안` 확정)
- **역할 분리**: `coralstay/pdf-flow-markdown`(본 저장소)은 **표준 흐름 규격(`flow.ir.v1`) · 검증된 순수 변환 라이브러리 · 통제 평가 하네스 · 로컬 명령줄 인터페이스(`CLI`)**를 전담하는 무인프라 코어 저장소로 유지합니다.
- **후속 서비스 연계 조건**: 외부 사용자 대상 비동기 문서 변환 서버인 `coralstay/pdf-flow-server`(구 `coralstay/media-orchestrator`)는 본 저장소의 3단계 통제 비교(`ADR-0002`)와 핵심 평가 기준선을 통과한 이후에만, 기존 실패한 `doctree` 기반 `document-core` 15개 모듈을 제거하고 본 저장소를 버전 고정 라이브러리 의존성으로 주입합니다(`canary-rollout-lab` → `settlebook`/`pdf-flow-server` 분리 주입 패턴과 동일).
- **분리에 따르는 대가**: 향후 `pdf-flow-server`에 통합한 뒤에는 스키마 변경 시 코어 저장소 릴리스와 서비스 저장소 의존성 갱신 2단계 동기화 비용이 발생하며, 이는 시맨틱 버전(`flow.ir.v1`)과 계약 스냅샷 테스트로 통제합니다.

### 6.2 의도적 제외 범위 및 남는 기술적 한계
- **의도적 제외 범위 (초기 단계)**:
  - 웹 서버(`FastAPI`), 분산 메시지 큐(`RabbitMQ`/`Celery`), 상시 클라우드 데이터베이스(`Cloud SQL`), 쿠버네티스 배포, 음성·영상 멀티미디어 처리는 본 프로젝트 초기 범위에서 완전히 제외합니다.
  - 기존 `doctree`의 정규식·2단 시각 언어 모델 전사 모듈 코드는 이식하지 않습니다.
- **남는 기술적 한계 (사전 인지)**:
  - 극도로 손상된 저해상도 스캔, 필기 낙서가 덮인 페이지, 복잡한 도표·회로도 내부의 암묵적 의미 추론은 어떤 자동 엔진에서도 100% 무오류를 보장할 수 없으므로, 저신뢰 블록 표시(`confidence` / `needs_human_review`)와 원문 좌표(`bbox`) 역추적 가능성을 필수 안전망으로 둡니다.
  - 대형 언어 모델 보조(흐름 교정·컨텍스트 요약)를 일부 결합할 경우 비결정성과 비용이 유입되므로, **표준 흐름 중간 표현 생성(결정론적 레이아웃/전용 모델)과 선택적 언어 모델 보정 계층을 물리적으로 분리**해 측정합니다.
