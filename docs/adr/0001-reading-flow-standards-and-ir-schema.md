---
title: ADR-0001 읽기 흐름 국제 표준 매핑 · flow.ir.v1 JSON Schema · pmd.v2 렌더링 규격
description: '2단계 아키텍처 결정 기록: 5계층 국제·실무 표준을 flow.ir.v1 중간 표현 스키마에 1:1 매핑하고 결정론적 pmd.v2 포터블 마크다운 렌더링 규칙을 확정한다'
authors: [coralstay]
license: Apache-2.0
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# ADR-0001: 읽기 흐름 국제 표준 매핑 · `flow.ir.v1` 중간 표현 스키마 · `pmd.v2` 규격 (`Stage 2`)

- **상태**: 확정 (`Accepted`, 2026-12-19 — 2단계 규격 고정, 3단계 통제 평가 기준선으로 사용)
- **일자**: 2026-12-19
- **선행 정본**: [00. 문제 정의 · 프로젝트 목적 · 요구사항 명세](../00-problem-and-requirements.md)
- **기계 검증 스키마**: [`spec/flow.ir.v1.schema.json`](../../spec/flow.ir.v1.schema.json)
- **표준 픽스처 예시**: [`spec/examples/sample-two-column-crosspage.flow.v1.json`](../../spec/examples/sample-two-column-crosspage.flow.v1.json)

---

## 1. 왜 필요한가 (`Why` · 문제와 배경)

### 1.1 기존 `pmd.v1`과 `doctree` 접근법의 한계
기존 `pdf-flow-server`(구 `media-orchestrator`)의 `pmd.v1`(`PORTABLE_MARKDOWN_SPEC.md`)은 파일 위생 불변식 6종(줄바꿈 `LF`, `Unicode NFC` 정규화, `YAML` 머리말, 호스트 경로 비노출, 코드 펜스 짝수 균형, 단조 페이지 주석 `<!-- page:N -->`)만 규정했습니다. 이 규격에는 아래 핵심 흐름 정보가 전혀 존재하지 않습니다.
1. **읽기 순서 그래프 부재**: 2단 본문, 상자 글(사이드바·팁·주의), 각주, 그림·표 캡션이 어떤 논리 순서로 이어지는지 표현할 필드가 없습니다.
2. **본문과 비흐름 장식 분리 불가**: 페이지 머리글(`page_header`), 바닥글(`page_footer`), 쪽번호, 워터마크가 본문 문장 사이에 섞여 들어와도 스키마 수준에서 검출할 수 없습니다.
3. **교차 페이지 봉합 근거 부재**: `N`페이지 끝과 `N+1`페이지 시작에 걸친 문단·코드 블록·표가 하나의 연속 객체인지 두 개의 독립 블록인지 기록하지 못합니다.
4. **원문 좌표(`bbox`) 및 불확실성 역추적 부재**: 마크다운 텍스트만 남기면 추출 오류가 발생했을 때 원문 이미지 어느 영역에서 왔는지 기계적으로 재검증하거나 사람 검토 대상으로 격리할 수 없습니다.

### 1.2 마크다운 단일 파일 확장 대신 이중 정본(`Dual-SSOT`)을 선택한 이유
마크다운 한 파일에 `HTML` 주석으로 2차원 좌표(`bbox`), 신뢰도, 읽기 순서 트리, 교차 페이지 포인터, 표 병합 셀(`row_span`/`col_span`)까지 모두 삽입하면 사람과 대형 언어 모델(`Large Language Model`) 에이전트의 가독성과 토큰 효율이 동시에 떨어집니다. 반대로 `JSON`만 산출하면 학습·코딩 에이전트가 바로 소비하기 어렵습니다.

따라서 본 결정 기록은 **1차 정본(`document.flow.json`, `flow.ir.v1`)**과 **2차 결정론적 표현(`document.pmd.md`, `pmd.v2`)**을 분리하되, 모든 필드를 자작 규칙이 아닌 널리 쓰이는 5계층 국제·실무 표준에 1:1 대응시킵니다.

---

## 2. 어떻게 동작하는가 (`How` · 표준 매핑 · `flow.ir.v1` 스키마 · `pmd.v2` 규격)

### 2.1 전체 데이터 흐름 (`In` → `flow.ir.v1` → `pmd.v2`)

```text
[이미지 PDF 페이지 묶음 (로컬 입력)]
        │
        ▼  (3단계 ADR-0002 통제 비교로 선정할 추출 엔진 + 어댑터)
[1차 정본: document.flow.json (schema_version: "flow.ir.v1")]
  ├── document_meta   (Dublin Core ISO 15836 + SHA-256 + 엔진/LLM 보정 여부)
  ├── pages[]         (페이지 포인트 크기, DPI, image_only/hybrid, 실패 격리 상태)
  ├── blocks[]        (ContentLayer, DocLayNet+code, W3C DPUB-ARIA/PDF 2.0 역할,
  │                    provenance[page_no, TOPLEFT 정규화 bbox, confidence],
  │                    continues_from/continues_to, references)
  ├── reading_order   (PAGE XML 기반 OrderedGroup / UnorderedGroup 그래프)
  └── section_tree[]  (StructTreeRoot / BITS <sec> 계층 및 Contextual Retrieval 경로)
        │
        ▼  (결정론적 순수 렌더러: 동일 flow.ir.v1 -> 바이트 단위 동일 SHA-256 출력)
[2차 표현 정본: document.pmd.md (pmd.v2)]
  • Dublin Core YAML + flow_ir_sha256 역연결
  • furniture/background/invisible 완전 배제
  • OrderedGroup/UnorderedGroup 순회 및 교차 페이지 문단·코드·표 봉합
  • GFM Alert(팁·주의·사이드바) · 각주 · 섹션 브레드크럼 · 블록/페이지 앵커
  • pmd.v1 6대 위생 불변식 100% 상위 호환 유지
```

### 2.2 5계층 국제·실무 표준 1:1 필드 매핑 (1차 근거 표)

아래 표는 `flow.ir.v1`의 각 필드가 어떤 국제·실무 표준의 어느 개념에서 유래했는지를 기록합니다. 표준에 존재하지 않는 명칭(예: `W3C DPUB-ARIA 1.1`에 존재하지 않는 `doc-callout`)은 배제하고 실제 표준 어휘만 채택합니다.

| `flow.ir.v1` 경로 | 채택 표준 (버전 · 기관) | 원 표준 개념 · 요소 | 본 스키마 적용 규칙 |
| :--- | :--- | :--- | :--- |
| `document_meta.{title, creator, language}` | **ISO 15836** (`Dublin Core Metadata Element Set`) | `dc:title`, `dc:creator`, `dc:language` | 서지 최소 메타데이터 고정. 호스트 로컬 경로 대신 `source_sha256`만 기록 |
| `blocks[].content_layer` | **ISO 32000-2 (PDF 2.0)** & **ISO 14289-2 (`PDF/UA-2`, 2024)** · **IBM `DoclingDocument` (`docling-core`)** | `Content` 대 `Artifact` 분리 · `ContentLayer` (`body`, `furniture`, `background`, `notes`, `invisible`) | 본문 흐름은 `body`로만 제한. `furniture`/`background`/`invisible`은 `reading_order` 진입 금지 |
| `blocks[].layout_class` | **DocLayNet** (`IBM Research`, KDD 2022) + **IBM `Docling` `DocItemLabel`** | `DocLayNet` 11종(`title`, `section_header`, `text`, `list_item`, `table`, `formula`, `picture`, `caption`, `footnote`, `page_header`, `page_footer`) + 기술 서적 필수 확장 `code` (`DocItemLabel.CODE` · `PDF 2.0 Code` · `NISO BITS <code>`) | 레이아웃 탐지 모델과 `OmniDocBench` 평가 간 분류 축 통일 |
| `blocks[].semantic_role` | **W3C DPUB-ARIA 1.1** · **W3C WAI-ARIA 1.2** · **ISO 32000-2 (PDF 2.0)** · **NISO Z39.96 (`BITS`)** | `doc-chapter`, `doc-part`, `doc-tip`, `doc-notice`, `doc-example`, `doc-pullquote`, `doc-footnote`, `doc-endnote`, `doc-pagebreak` (`DPUB-ARIA 1.1`); 일반 사이드바·콜아웃은 `complementary` (`WAI-ARIA 1.2` / `HTML <aside>` / `PDF 2.0 Aside` / `BITS <boxed-text>`); 각주·미주는 `PDF 2.0 FENote` / `BITS <fn>` | 본문 서사(`paragraph`)와 보조 박스(`complementary`, `doc-tip`, `doc-notice`, `doc-example`)·각주(`doc-footnote`)를 기계 판별 가능하게 분리 |
| `blocks[].provenance[]` | **IBM `DoclingDocument`** (`prov`, `bbox`, `coord_origin`, `charspan`) | `page_no` (1부터 시작), `bbox(l, t, r, b)`, `coord_origin`, `charspan[start, end]` | 엔진별 상이한 좌표계(`BOTTOMLEFT` 포인트, 픽셀)를 모두 **`TOPLEFT` 기준 `0.0..1.0` 정규화 비율**로 통일해 해상도(`DPI`) 변경과 무관하게 원문 위치 복원(`x_pt = l * width_pt`) 보장 |
| `blocks[].continues_from` / `continues_to` | **NISO Z39.96 (`BITS`)** 연속 구조 개념 + **ReadingBank** (`Microsoft Research`, EMNLP 2021) | 교차 페이지·교차 단 분할 객체 연결 | 양방향 대칭 포인터(`A.continues_to == B` 필요충분조건 `B.continues_from == A`), 순환 금지(단방향 비순환 그래프), 페이지 번호 단조 비감소 강제 |
| `blocks[].references[]` | **NISO Z39.96 (`BITS`)** `<xref>` · **W3C DPUB-ARIA 1.1** `doc-noteref` | 본문-각주(`footnote`), 캡션-그림/표(`caption_of`), 본문-그림/표(`figure_ref`, `table_ref`), 보조 박스 부착점(`aside_anchor`) | 그림·표와 캡션, 본문과 각주의 의미적 결합을 좌표 근접성 추측 대신 명시적 간선으로 보존 |
| `reading_order` | **PAGE XML** (`PRImA` / `ICDAR` / `OCR-D`) | `<ReadingOrder>`, `<OrderedGroup>`, `<UnorderedGroup>`, `<RegionRefIndexed>` | 순차 읽기가 필수인 단·절은 `ordered` 그룹(`0..n-1` 연속 인덱스), 상대 순서가 비고정인 독립 보조 영역은 `unordered` 그룹으로 표현하고 `anchor_after_block_id`로 직렬화 삽입 지점 명시 |
| `section_tree[]` | **ISO 32000-2** `StructTreeRoot` · **NISO Z39.96 (`BITS`)** `<sec>` · **Contextual Retrieval** (Anthropic, 2024) | 계층적 섹션 트리 및 상위 장·절 경로(`breadcrumb`) | 에이전트 청킹·검색 시 조각 문단이 속한 장·절 맥락을 잃지 않도록 `section_id`와 `breadcrumb[]` 제공 |

### 2.3 `flow.ir.v1` 핵심 구조 및 의미 불변식 (12대 검증 규칙)

기계 검증 스키마는 [`spec/flow.ir.v1.schema.json`](../../spec/flow.ir.v1.schema.json) (`JSON Schema Draft 2020-12`, 전 객체 `additionalProperties: false`)에 정의하며, `JSON Schema` 문법만으로 표현할 수 없는 교차 필드 관계는 검증기([`scripts/validate_flow_ir.py`](../../scripts/validate_flow_ir.py))가 아래 **12대 불변식**으로 강제합니다.

| 규칙 ID | 대상 | 불변식 내용 | 대응 요구사항 |
| :--- | :--- | :--- | :---: |
| **`INV-01`** | `pages[]` | `len(pages) == document_meta.page_count`이며 `page_no`는 `1..page_count` 연속 정수여야 한다. | `REQ-P0-05` |
| **`INV-02`** | `pages[]` | `status == "failed"`인 페이지는 비어 있지 않은 `failure_reason`을 반드시 기록해야 한다. | `REQ-P1-03` |
| **`INV-03`** | 전 텍스트 | `document_meta`, `blocks[].content.text`, `section_tree[].title`에는 호스트 절대 경로(`/Users/`, `/home/`, `C:\`, `file://`)가 포함되지 않아야 한다. | `REQ-P0-06` |
| **`INV-04`** | 전 텍스트 | 모든 텍스트 문자열은 `Unicode NFC` 정규화 및 `LF` 전용(캐리지 리턴 `\r` `0건`)이어야 한다. | `REQ-P0-06` |
| **`INV-05`** | `provenance[]` | 모든 `page_no`는 `1..page_count` 범위 안이어야 하고, `bbox`는 `0.0 <= l < r <= 1.0`, `0.0 <= t < b <= 1.0`, `coord_origin == "TOPLEFT"`를 만족해야 하며, `charspan`이 `null`이 아니면 `0 <= start <= end`여야 한다. | `REQ-P0-05` |
| **`INV-06`** | `content_layer` × `reading_order` | `furniture`, `background`, `invisible` 계층 블록은 `reading_order` 어느 그룹에도 포함될 수 없다. | `REQ-P0-01` |
| **`INV-07`** | `reading_order` 완전성 | `content_layer == "body"`인 모든 블록은 `root_group_id`에서 도달 가능하며 정확히 1회만 참조되어야 한다(고아 블록 `0건`, 중복 방출 `0건`, 그룹 순환 `0건`). | `REQ-P0-02` |
| **`INV-08`** | `ordered` 그룹 인덱스 | `group_type == "ordered"`인 그룹의 `items[].index`는 `0, 1, ..., len(items)-1`을 빠짐없이 1회씩 가져야 한다. | `REQ-P0-02` |
| **`INV-09`** | 교차 페이지 연속성 | `A.continues_to == B`이면 반드시 `B.continues_from == A`여야 하며, 두 블록 모두 `body` 계층이고 순환이 없으며 `A`의 시작 페이지가 `B`의 시작 페이지 이하(`<=`)여야 한다. | `REQ-P0-04` |
| **`INV-10`** | 저신뢰 검토 표시 | `needs_human_review == true`인 블록은 비어 있지 않은 `review_reason`을 기록해야 한다. | `REQ-P1-03` |
| **`INV-11`** | `section_tree[]` | `parent_section_id`와 `heading_block_id`가 실제 존재해야 하고, 순환 없이 부모보다 자식 `level`이 엄격히 커야 하며(`child.level > parent.level`), `breadcrumb`이 루트부터 자신까지의 `title` 경로와 정확히 일치해야 한다. | `REQ-P0-03` |
| **`INV-12`** | `references[]` · `anchor_after_block_id` | 모든 참조 대상 `block_id`는 `blocks[]`에 실존해야 하며 자기 자신(`self-loop`)을 가리킬 수 없다. | `REQ-P0-03` |

### 2.4 `pmd.v2` 결정론적 렌더링 규격 (`document.flow.json` → `document.pmd.md`)

`pmd.v2`는 `pdf-flow-server`(구 `media-orchestrator`)의 `pmd.v1` 6대 위생 불변식을 모두 유지하면서 아래 규칙을 결정론적으로 적용합니다(동일 `document.flow.json` 입력 시 항상 동일한 `SHA-256` 바이트열 출력).

1. **머리말 (`Dublin Core ISO 15836` `YAML` Frontmatter)**
   - 필수 키: `pmd_version: "pmd.v2"`, `flow_schema_version: "flow.ir.v1"`, `document_id`, `title`, `creator`, `language`, `source_sha256`, `page_count`, `engine_name`, `engine_version`, `engine_model_id`, `llm_postprocess`, `flow_ir_sha256`.
   - `flow_ir_sha256`은 입력 `document.flow.json`의 정준화 `JSON` 바이트열 `SHA-256` 해시로, 2차 마크다운에서 1차 정본 `JSON` 무결성을 즉시 교차 확인할 수 있습니다.
2. **계층 필터링 (`REQ-P0-01`)**
   - `content_layer == "body"`이면서 `reading_order`에 포함된 블록만 본문으로 출력합니다.
   - `furniture`(머리글·바닥글·쪽번호), `background`, `invisible` 블록은 마크다운 본문에 일절 출력하지 않습니다.
   - `notes` 계층은 기본 출력에서 제외하며, 명시적 옵션(`--include-notes`)이 켜진 경우에만 문서 말미 별도 부록 절로 분리 출력합니다.
3. **읽기 순서 순회 및 보조 블록 부착 (`REQ-P0-02`, `REQ-P0-03`)**
   - `reading_order.root_group_id`부터 깊이 우선 순회합니다.
   - `ordered` 그룹은 `index` 오름차순(`0..n-1`)으로 순회합니다.
   - `unordered` 그룹은 비결정성을 제거하기 위해 `(최소 page_no, bbox.t, bbox.l, block_id)` 사전순으로 정렬해 순회합니다.
   - `aside_group`(사이드바·팁·주의)에 `anchor_after_block_id`가 지정되어 있으면, 해당 본문 블록(교차 페이지 봉합 체인 포함)의 출력이 완전히 끝난 직후에 출력해 본문 문장이 중간에 절단되지 않도록 보장합니다.
   - `doc-footnote` / `doc-endnote`는 `GitHub Flavored Markdown` 각주 정의(`[^b_xxxx]: ...`)로 절 말미 또는 문서 말미에 모으고, 본문 내 `references[ref_type == "footnote"]` 지점에 `[^b_xxxx]` 표식을 둡니다.
4. **교차 페이지 연속 블록 봉합 (`REQ-P0-04`)**
   - 순회 중 `continues_to`가 `null`이 아닌 선두 블록 `A`를 만나면 `A -> B -> ...` 연쇄 전체를 한 번에 소비해 단일 논리 블록으로 출력하고, 후속 블록 `B`는 소비 집합(`consumed`)에 등록해 중복 출력을 차단합니다.
   - **문단(`paragraph`) 봉합**: 선행 조각 끝과 후행 조각 시작 사이에 페이지 경계 주석 `<!-- page:N+1 -->`을 보존하되, 영문 하이픈 줄바꿈(`word-\nnext`에서 후행 첫 글자가 소문자인 경우)은 하이픈을 제거해 결합하고, 영문·공백 언어는 단일 공백, 한·중·일 무공백 연속 문자는 언어 규칙에 따라 결합합니다.
   - **코드 블록(`code_block`) 봉합**: 2개 이상의 페이지에 걸친 코드를 하나의 코드 펜스(`` ```lang ... ``` ``)로 합치며, 페이지 전환 지점에 원본 주석 메타데이터를 깨지 않도록 블록 상단 앵커에 범위(`<!-- block:b_0004..b_0007 page:12..13 -->`)를 기록합니다.
   - **표(`table`) 봉합**: 후행 표 블록의 선두 행(`is_header == true`)이 선행 표의 머리행 텍스트와 동일하면 반복 머리행을 1회만 남기고 본문 행을 이어 붙입니다.
5. **의미 역할별 표준 마크다운 표현 (`REQ-P0-03`, `REQ-P0-07`)**

| `semantic_role` / `layout_class` | `pmd.v2` 출력 형식 |
| :--- | :--- |
| `document_title` | `# 제목` |
| `doc-part` / `doc-chapter` / `section_heading` | `<!-- section: 장 > 절 -->` 주석 + `##`~`######` (`heading_level` 대응) |
| `paragraph` | 일반 `CommonMark` 문단 |
| `list_item` | `- 항목` 또는 번호 목록 |
| `code_block` | 내부 최장 백틱 길이 + 1(최소 3개)의 펜스 코드 블록 + `content.language` 태그 |
| `formula` | 블록 수식 `$$` ... `$$` (`LaTeX` 원문 보존) |
| `table` | 병합 셀(`row_span > 1` 또는 `col_span > 1`)이 없으면 `GitHub Flavored Markdown` 파이프 표, 병합 셀이 있으면 구조 손실 없는 `HTML` `<table>` 폴백 |
| `doc-tip` | `GitHub Flavored Markdown` Alert 블록(`> [!TIP]`) |
| `doc-notice` | `GitHub Flavored Markdown` Alert 블록(`> [!WARNING]`) |
| `complementary` (일반 사이드바·상자 글) | `<!-- role:complementary -->` + `GitHub Flavored Markdown` Alert 블록(`> [!NOTE]`) |
| `doc-example` | `<!-- role:doc-example -->` + 인용 또는 예제 블록 |
| `doc-pullquote` | `<!-- role:doc-pullquote -->` + 표준 인용 블록(`> ...`) |
| `doc-footnote` / `doc-endnote` | `[^b_xxxx]: ...` 각주 정의 |
| `picture` + `caption_of` 연결 `caption` | 그림 대체 텍스트·참조와 캡션을 인접 출력 |

6. **역추적 앵커 · 저신뢰 표식 · 위생 불변식 (`REQ-P0-05`, `REQ-P0-06`, `REQ-P1-03`)**
   - 페이지 번호가 증가할 때마다 단조 증가 `<!-- page:N -->` 주석을 삽입합니다.
   - 각 최상위 방출 블록 직전에 `<!-- block:b_0001 page:1 -->` (봉합 시 `<!-- block:b_0004..b_0007 page:1..2 -->`) 주석을 삽입해 `document.flow.json`의 원문 `bbox`로 1:1 역추적할 수 있게 합니다.
   - `needs_human_review == true` 블록에는 `<!-- review_required: <사유> -->`를 부착해 학습자와 AI 에이전트가 저신뢰 영역을 식별하게 합니다.
   - 최종 출력은 반드시 `UTF-8`, `Unicode NFC`, `LF` 전용, 호스트 경로 `0건`, 짝수 코드 펜스, 단조 `<!-- page:N -->` 6대 위생 불변식을 통과해야 합니다.

---

## 3. 무엇으로 확인하는가 (`Verify` · 판정 기준)

본 2단계 산출물의 정확성은 다음 자동화 검증으로 확인합니다.

1. **스키마 구조·메타 검증 (`scripts/test_flow_schema.py`)**:
   - [`spec/flow.ir.v1.schema.json`](../../spec/flow.ir.v1.schema.json)이 유효한 `JSON Schema Draft 2020-12` 문서이며 모든 객체 정의가 `additionalProperties: false`를 선언하고, `DocLayNet` 11종 + `code`, `W3C DPUB-ARIA 1.1` / `WAI-ARIA 1.2` / `PDF 2.0` 유효 역할 열거형만 포함하는지 자동 검사합니다.
2. **복합 레이아웃 정상 픽스처 검증 (`spec/examples/sample-two-column-crosspage.flow.v1.json`)**:
   - 2페이지 · 2단 본문 · 머리글/바닥글(`furniture`) 분리 · 사이드바(`complementary`) · 팁(`doc-tip`) · 각주(`doc-footnote`) · 교차 페이지 분할 문단 및 분할 코드 블록(`continues_from`/`continues_to`) · `section_tree` 브레드크럼 · 저신뢰 검토 블록(`needs_human_review`)을 모두 포함한 합성 픽스처가 12대 불변식(`INV-01`~`INV-12`)을 위반 `0건`으로 통과하는지 검증합니다.
3. **부정(Negative) 회귀 단위 테스트 (`scripts/test_flow_schema.py`)**:
   - 아래 결함 주입 시 검증기가 반드시 오류를 반환해야 합니다.
     - `furniture` 블록이 `reading_order`에 혼입된 경우(`INV-06`)
     - `body` 블록이 `reading_order`에서 누락되거나 중복 참조된 경우(`INV-07`)
     - `ordered` 그룹 `index`가 비연속이거나 중복된 경우(`INV-08`)
     - `continues_to`만 있고 `continues_from` 대칭 링크가 없거나 역방향/순환인 경우(`INV-09`)
     - `bbox` 범위 초과(`r <= l` 또는 `> 1.0`)·미등록 `page_no`(`INV-05`)
     - `content.text`에 호스트 경로(`/Users/...`) 또는 `\r` 개행이 혼입된 경우(`INV-03`, `INV-04`)
     - `needs_human_review: true`인데 `review_reason`이 `null`인 경우(`INV-10`)
     - 알 수 없는 추가 속성(`additionalProperties: false` 위반) 및 비표준 역할(예: `doc-callout`) 주입 시 거부
4. **미검증 항목 명시**:
   - 실제 `pmd.v2` 렌더러 코드 구현과 2회 연속 렌더링 `SHA-256` 일치 테스트(`REQ-P0-06`), 그리고 실제 이미지 PDF 대상 `OmniDocBench` 4대 지표 실측(`REQ-P0-08`)은 3~4단계 구현 시점에 검증합니다(현재 상태: **미검증**).

---

## 4. 어디까지이고 대가·한계는 무엇인가 (`Limit & Trade-off`)

1. **적용 경계 (의도적으로 하지 않는 것)**
   - `flow.ir.v1`은 **문자·글리프 단위 바운딩 박스**나 글꼴 크기·자간·색상 같은 인쇄 조판 재현(원본 PDF 시각 복제)을 목표로 하지 않습니다. 블록·행·셀 수준의 문맥 흐름 보존에 집중합니다.
   - `table_cells`가 비어 있는 단순 표 추출 엔진 결과도 수용할 수 있도록 `table_cells`는 선택(`null` 허용)으로 두되, 병합 셀 정확도(`TEDS`) 평가가 필요한 경우에는 `table_cells` 채움을 권장합니다.
2. **대가와 남는 한계**
   - **어댑터 정규화 비용**: 각 후보 엔진(`Docling`, `MinerU 2.5`, `PaddleOCR-VL`, 멀티모달 API)은 자체 좌표계(`BOTTOMLEFT` 포인트, 픽셀, 0~1000 정수 등)와 독자 라벨을 출력하므로, 4단계에서 엔진별 얇은 어댑터가 `flow.ir.v1`으로 정규화하는 매핑 코드가 필요합니다.
   - **한·영 혼재 하이픈/공백 봉합 한계**: 교차 페이지 문단 봉합 시 영문 합성어(`read-only`가 줄 끝에 걸린 경우)와 순수 줄바꿈 하이픈을 100% 규칙만으로 구별할 수 없으므로, 사전 기반 또는 선택적 언어 모델 보정 계층(`llm_postprocess: true`)에서 개선하되 결정론적 기본 계층과 분리 측정합니다.
   - **로컬 검증기 범위**: 현재 기본 Python 표준 라이브러리 검증기(`scripts/validate_flow_ir.py`)는 `flow.ir.v1` 규격과 12대 의미 불변식을 직접 검사하며, 향후 가상 환경·지속적 통합(`CI`)에 `jsonschema` 패키지가 추가되면 `Draft202012Validator` 교차 검증도 함께 실행합니다.
