---
title: ADR-0002 통제 비교 실험 설계 · OmniDocBench 평가 기준 · 대안 엔진 후보 선정
description: '3단계 아키텍처 결정 기록: Apple M1 8 GiB 로컬 제약과 5개 난이도 층화 표본에서 독트리 제외 대안 엔진을 OmniDocBench 및 문맥 흐름 지표로 통제 비교하기 위한 사전 등록 실험 설계'
authors: [coralstay]
license: Apache-2.0
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# ADR-0002: 통제 비교 실험 설계 · `OmniDocBench` 평가 기준 · 대안 엔진 후보 선정 (`Stage 3`)

- **상태**: 초안 (`Draft` — 실험 설계 사전 등록 완료 · 라이브 엔진 실측 **미실행**)
- **일자**: 2026-12-19
- **선행 정본**:
  - [00. 문제 정의 · 프로젝트 목적 · 요구사항 명세](../00-problem-and-requirements.md) (`Stage 1` 확정)
  - [ADR-0001: 읽기 흐름 국제 표준 매핑 · `flow.ir.v1` · `pmd.v2`](0001-reading-flow-standards-and-ir-schema.md) (`Stage 2` 확정)
- **평가 채점 하네스**: [`scripts/eval_flow_benchmark.py`](../../scripts/eval_flow_benchmark.py) · 단위 테스트 [`scripts/test_eval_benchmark.py`](../../scripts/test_eval_benchmark.py)

> **[실험 무결성 고지 — 사전 등록 원칙]**
> 이 문서는 후보 엔진을 실제로 실행하기 **이전**에 가설, 통제 변인, 채점 수식, 합격 하한선(`Go / No-Go Gate`)을 고정하는 사전 등록 설계서입니다. 모든 라이브 엔진 실측 칸은 현재 `미측정`으로 비워 두며, 실험 실행 후 원시 출력 `JSON`과 함께 사실 수치만 채웁니다.

---

## 1. 왜 필요한가 (`Why` · 문제와 배경)

1. **선행 실패(`doctree`)의 재발 차단**: 기존 `doctree` 파이프라인은 정량 평가 기준선(`Ground Truth`)과 대안 비교 없이 정규식·다단계 시각 언어 모델 호출을 곧바로 구현해 품질 붕괴와 비용 폭증을 겪었습니다.
2. **문헌 점수와 실제 환경의 괴리**: 외부 벤치마크 리더보드(`OmniDocBench` 등)는 대부분 `NVIDIA GPU` 서버와 영·중 단일 페이지 기준으로 측정됩니다. 본 프로젝트의 실제 실행 환경과 데이터 조건은 다릅니다.
   - **실측 로컬 하드웨어 제약**: `Apple M1`, **통합 메모리 `8 GiB` (`8,589,934,592` 바이트)**, `macOS 27.0.1` — 운영체제와 편집기 점유를 제외하면 단일 프로세스 가용 메모리는 실질 `3~4 GiB` 이하입니다.
   - **실제 로컬 코퍼스 특성**: `doctree` 로컬 카탈로그(`.local_contents_cache.json`, 비커밋)에 추적된 개인 보유 PDF `367건`(`17개` 트랙: 법률·규정 `107`, 프로그래밍·시스템 `142`, 연구·수학 `40`, 비즈니스·부동산·학습·건축 `78`)은 **한국어·영어 혼재 스캔, 2단 학술/기술 레이아웃, 사이드바·팁 박스, 2페이지 걸침 코드/문단, 병합 셀 표, 수식**이 복합적으로 나타납니다.
   - **라이선스 제약**: 본 저장소는 `Apache-2.0`입니다. 강한 카피레프트(`GPL-3.0`) 또는 매출·상용 제한 가중치(`RAIL-M`) 모델은 기본 내장 코어 라이브러리 의존성으로 채택할 수 없습니다.

---

## 2. 어떻게 동작하는가 (`How` · 통제 실험 설계 · 후보 엔진 · 평가 수식)

### 2.1 사전 등록 연구 가설 (`H1` ~ `H4`)

| 가설 ID | 내용 (사전 등록) | 판정 근거 |
| :---: | :--- | :--- |
| **`H1`** | `Apache-2.0`/`MIT` 허용 라이선스 로컬 엔진(`Docling` 계열 또는 `PaddleOCR-VL`)은 `Apple M1 8 GiB` 환경에서 메모리 초과(`OOM`) 없이 `peak_rss <= 4,096 MiB`로 동작할 수 있다. | 실측 `peak_rss_mb` 및 프로세스 종료 코드 |
| **`H2`** | 경량 시각 언어 모델 기반(`Granite-Docling-258M MLX` 또는 `PaddleOCR-VL 0.9B`)은 전통 파이프라인(`Docling` 기본 파이프라인) 대비 다단 읽기 순서(`reading_order_ned`)와 복합 표/수식 점수가 유의미하게 높다. | 동일 5개 층화 표본에서의 쌍대 비교(`paired delta`) |
| **`H3`** | `Granite-Docling-258M` (`258M` 파라미터)은 한국어·영어 혼재 스캔 페이지에서 `PaddleOCR-VL` (`0.9B`) 또는 상용 API 대비 문자 편집 거리(`text_ned`) 열위가 발생할 수 있다. | `STRATUM-4`(한·영 혼재 스캔) 단독 `text_ned` 비교 |
| **`H4`** | 단일 페이지 추출 엔진은 교차 페이지 연속성(`continues_from`/`continues_to`)을 스스로 연결하지 못하므로, `flow.ir.v1` 후처리 봉합 규칙을 결합했을 때만 `cross_page_stitch_f1 >= 0.80`을 달성한다. | 엔진 원시 출력 대 봉합기 적용 후 `cross_page_stitch_f1` 비교 |

### 2.2 변인 통제 (`Controlled Variables`)

| 구분 | 항목 | 고정 규칙 |
| :--- | :--- | :--- |
| **독립 변인 (변경 대상)** | 추출 엔진 (`CAND-1` ~ `CAND-5`) | 아래 2.3절의 후보 5종만 교체 |
| **통제 변인 (고정)** | 입력 PDF 페이지 세트 | 동일한 5개 층화 표본(총 5~10페이지, `300 DPI` 동일 래스터화 또는 동일 원본 스캔 페이지) |
| **통제 변인 (고정)** | 로컬 하드웨어 | 동일 장비(`Apple M1`, `8 GiB` 통합 메모리, 타 대형 백그라운드 빌드 중지 후 단일 실행) |
| **통제 변인 (고정)** | 중간 표현 변환 규약 | 모든 엔진 출력을 동일 규격 `flow.ir.v1` (`spec/flow.ir.v1.schema.json`)로 정규화 후 검증 통과본만 채점 |
| **통제 변인 (고정)** | 채점 하네스 | 동일 스크립트([`scripts/eval_flow_benchmark.py`](../../scripts/eval_flow_benchmark.py)) 및 동일 정답 기준선(`gold.flow.v1.json`) |
| **종속 변인 (측정 지표)** | 정확도 6종 + 자원 3종 | `text_score`, `reading_order_score`, `furniture_leak_rate`, `table_score`, `formula_score`, `cross_page_stitch_f1` + `sec_per_page`, `peak_rss_mb`, `usd_per_1k_pages` |

### 2.3 후보 엔진 5종 및 사전 탈락 목록 (독트리 제외)

| 후보 ID | 엔진 (개발 주체) | 아키텍처 | 코드 / 가중치 라이선스 | `Apache-2.0` 코어 내장 자격 | `Apple M1 8 GiB` 예상 적합도 및 주요 리스크 |
| :---: | :--- | :--- | :--- | :---: | :--- |
| **`CAND-1`** | **IBM Docling (기본 파이프라인)** | 레이아웃 모델 + `TableFormer` + 플러그형 `OCR` | `MIT` / 허용 오픈 | **적격 (기본 후보)** | 높음(경량 모듈식). `DoclingDocument` → `flow.ir.v1` 매핑 거리 최단. 한국어 스캔·수식 정확도는 실측 필요 |
| **`CAND-2`** | **IBM Docling + `Granite-Docling-258M` (`MLX`)** | `258M` 경량 시각 언어 모델 (`SigLIP2` + `Granite 165M`, `DocTags`) | `Apache-2.0` / `Apache-2.0` | **적격 (기본 후보)** | 매우 높음(공식 `ibm-granite/granite-docling-258M-mlx` 가중치, `MLX` 통합 메모리 최적화). 한국어·다국어 스캔 정확도 미검증 |
| **`CAND-3`** | **PaddleOCR-VL (`0.9B`, Baidu)** | `0.9B` 경량 시각 언어 모델 (`OmniDocBench` 최상위권) | `Apache-2.0` / `Apache-2.0` | **적격 (기본 후보)** | 중간(`0.9B` 가중치 + 추론 버퍼가 `8 GiB`에서 스왑 유발하는지 실측 필수). 한·중·영 및 스캔 강점 보고됨 |
| **`CAND-4`** | **MinerU 2.5 (`~1.2B`, OpenDataLab)** | 하이브리드 파이프라인 + `1.2B` 시각 언어 모델 (`UniMERNet` 수식) | **`GPL-3.0`** / 연구·오픈레일 | **코어 내장 불가** (외부 서브프로세스·상한 기준선 전용) | 경계(`1.2B` + 파이프라인 메모리). 수식·다단 학술 문서 기준선 상한 측정용 |
| **`CAND-5`** | **단일 패스 상용 API (`Gemini Native PDF` / `Mistral OCR`)** | 클라우드 멀티모달 또는 전용 `OCR` (`$0.84~$4.00 / 1,000p`) | 상용 API | **기본값 불가** (선택 옵트인 · 상한 기준선) | 로컬 메모리 `~0 MiB`. 오프라인 `$0.00/월`(`REQ-P1-01`) 및 기밀 문서 비전송 원칙에 위배되므로 옵트인 비교군으로만 사용 |

- **사전 탈락(실험 제외)**:
  - **기존 `doctree` 2단계 시각 언어 모델 + 정규식 파이프라인**: 선행 실험 실패로 제외 확정.
  - **Marker / Surya (`Datalab`)**: `GPL-3.0` 코드 라이선스 + `RAIL-M` 상용 매출 제한 가중치 조건이 `Apache-2.0` 저장소 정책과 충돌하며, 공개 `OmniDocBench` 점수도 `Apache-2.0`인 `PaddleOCR-VL` 대비 열위이므로 기본 후보에서 제외합니다.

### 2.4 평가 데이터 5개 층화 표본 (`STRATUM-1` ~ `STRATUM-5`) 및 저작권 격리

저작권 원서 PDF를 Git에 올리지 않기 위해 평가 데이터는 **2중 트랙**으로 운영합니다.
1. **공개 합성 회귀 세트 (Git 커밋 허용)**: [`spec/examples/`](../../spec/examples/) 아래 직접 작성한 합성 `flow.ir.v1` 정답·변이 세트 — 누구나 `make check`로 채점 하네스의 수학적 정확성을 검증할 수 있습니다.
2. **로컬 실전 층화 세트 (비커밋, `local-corpus/eval-set/` — `.gitignore` · `pre-commit` · `pre-push` 3중 차단)**: 사용자 로컬 `doctree` 카탈로그 `367건` 중 아래 5개 난이도 층에서 각 **연속 2페이지(또는 1페이지)**, 총 **5~10페이지**를 추출해 로컬에서만 정답 기준선(`gold.flow.v1.json`)을 만들고 비교합니다. 공개 문서에는 **익명화된 층화 코드(`STRATUM-1`~`5`)와 정량 점수만** 기록합니다.

| 층화 코드 | 대표 레이아웃 난제 | 주요 로컬 출처 영역 (익명화) | 핵심 검증 지표 |
| :---: | :--- | :--- | :--- |
| **`STRATUM-1`** | 2단(다단) 학술·기술 본문 + 머리글/바닥글 + 각주 | 연구·네트워크·아키텍처 트랙 | `reading_order_score`, `furniture_leak_rate` |
| **`STRATUM-2`** | 사이드바(`complementary`) · 팁(`doc-tip`) · 주의(`doc-notice`) 박스 혼재 | 프로그래밍·리팩토링·데이터베이스 트랙 | 본문 절단 `0건`, `semantic_role` 분리 정확도 |
| **`STRATUM-3`** | `N` → `N+1` 페이지 걸침 문단 및 코드 블록 | `C++`/`Java`/`Python` 기술 서적 트랙 | `cross_page_stitch_f1`, 코드 들여쓰기 보존 |
| **`STRATUM-4`** | 한국어·영어 혼재 스캔 이미지 PDF (텍스트 레이어 없음 또는 손상) | 국내 기술서·법률·자격증 스캔 트랙 | `text_score` (`1 - text_ned`), 저신뢰 격리율 |
| **`STRATUM-5`** | 병합 셀 표(`row_span`/`col_span`) + `LaTeX` 수식 + 그림·캡션 참조 | 수학·금융규정·건축기준 트랙 | `table_score` (`TEDS`), `formula_score` (`CDM`) |

### 2.5 정량 채점 수식 (`OmniDocBench CVPR 2025` 정렬 + 흐름 전용 지표)

1. **본문 텍스트 정확도 (`text_score`, `0..100`, 높을수록 우수)**:
   - `text_ned = levenshtein(gold_body_text, pred_body_text) / max(len(gold_body_text), len(pred_body_text))`
   - `text_score = (1.0 - text_ned) * 100.0`
2. **읽기 순서 보존도 (`reading_order_score`, `0..100`, 높을수록 우수)**:
   - 정답 `body` 블록 열과 예측 `body` 블록 열을 텍스트 유사도로 1:1 정렬 매칭한 뒤, 블록 시퀀스 정규화 편집 거리(`reading_order_ned`)와 인접 쌍 일치율(`adjacency_match_rate`)을 함께 산출합니다.
   - `reading_order_score = (1.0 - reading_order_ned) * 100.0`
3. **비흐름 장식 혼입률 (`furniture_leak_rate`, `0.0..1.0`, 낮을수록 우수)**:
   - 정답 `furniture`(머리글·바닥글·쪽번호) 블록 텍스트 중 예측 `body` 텍스트에 그대로 혼입된 비율(`REQ-P0-01`).
4. **표 구조·내용 유사도 (`table_score`, `0..100`, 높을수록 우수)**:
   - `OmniDocBench`의 **`TEDS` (Tree Edit Distance-based Similarity)** 기준을 채택합니다. 로컬 무의존 하네스(`eval_flow_benchmark.py`)는 `table_cells`의 `(row, col, row_span, col_span, is_header, text)` 기반 `table_grid_similarity`를 계산하며, 벤치마크 전용 가상 환경에서 `HTML TEDS` 공식 구현과 교차 검증합니다.
5. **수식 정확도 (`formula_score`, `0..100`, 높을수록 우수)**:
   - `OmniDocBench`의 **`CDM` (Character Detection Matching)**을 정본 지표로 두고, 로컬 무의존 하네스에서는 정규화 `LaTeX` 토큰 편집 유사도(`formula_token_similarity`)를 결정론적 프록시로 산출합니다.
6. **교차 페이지 연속성 (`cross_page_stitch_f1`, `0.0..1.0`, 높을수록 우수)**:
   - 정답 `continues_to` 연결 쌍 집합과 예측 `continues_to` 연결 쌍 집합의 정밀도·재현율 조화 평균(`F1`)으로 `REQ-P0-04`를 직접 측정합니다.
7. **종합 점수 (`composite_score`, `OmniDocBench` 공식 준용)**:
   - 해당 문서에 존재하는 요소(`text`, `table`, `formula`)의 점수 산술 평균으로 계산합니다(표나 수식이 없는 페이지에서는 존재하는 항목만으로 평균해 왜곡을 방지).

---

## 3. 무엇으로 확인하는가 (`Verify` · 사전 등록 합격 게이트 및 결과표 양식)

### 3.1 엔진 채택 합격 하한선 (`Go / No-Go Gate`, 실험 전 고정)

| 게이트 | 측정 항목 | 합격 기준 | 미달 시 조치 |
| :---: | :--- | :--- | :--- |
| **`G1`** | 라이선스 호환성 | 기본 코어 내장 엔진은 `MIT` 또는 `Apache-2.0` | `GPL-3.0`/`RAIL-M`/상용 API는 기본값 탈락(서브프로세스·옵트인만 허용) |
| **`G2`** | `Apple M1 8 GiB` 실행성 | `peak_rss_mb <= 4,096 MiB`, `OOM 0건`, `sec_per_page <= 30.0s` | 로컬 기본 엔진 탈락 |
| **`G3`** | 문맥 흐름 품질 (5개 층화 평균) | `reading_order_score >= 90.0`, `furniture_leak_rate <= 0.02`, `text_score >= 92.0`, `table_score >= 80.0`(표 층), `cross_page_stitch_f1 >= 0.80`(교차 페이지 층) | 단독 채택 보류 또는 2단계 라우터 검토 |
| **`G4`** | 스키마 계약 | 어댑터 변환 출력 `100%`가 `validate_flow_ir.py` (`flow.ir.v1` + 12대 불변식) 통과 | 어댑터 결함 수정 전 채택 불가 |

- **하이브리드 라우터 조건**: 단일 엔진이 모든 층화 기준(`G3`)을 통과하지 못할 경우(예: `CAND-1/2`가 속도·메모리 우위, `CAND-3`이 한국어 스캔·수식 우위), **기본 고속 로컬 엔진 + 저신뢰 페이지(`confidence < 0.80`) 한정 2차 엔진 폴백** 조합이 모든 단일 엔진 대비 `composite_score` 우위이고 `G2` 메모리 상한을 넘지 않을 때만 채택합니다.

### 3.2 채점 하네스 단위 검증 (현재 완료)
- [`scripts/eval_flow_benchmark.py`](../../scripts/eval_flow_benchmark.py) 및 [`scripts/test_eval_benchmark.py`](../../scripts/test_eval_benchmark.py)로 완벽 일치(`100.0`), 2단 읽기 순서 역전(`reading_order_score` 하락), 머리글 혼입(`furniture_leak_rate > 0`), 교차 페이지 연결 누락(`cross_page_stitch_f1 < 1.0`), 표 셀 변조(`table_score` 하락) 감지 정확성을 단위 테스트로 검증합니다.

### 3.3 라이브 엔진 비교 실측 결과표 (현재 상태: **미측정 — 실험 실행 대기**)

| 후보 ID | 엔진 | `text_score` | `reading_order_score` | `furniture_leak_rate` | `table_score` | `formula_score` | `cross_page_stitch_f1` | `sec_per_page` | `peak_rss_mb` | `G1~G4` 판정 |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `CAND-1` | IBM Docling (기본) | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미검증 |
| `CAND-2` | Docling + Granite-258M (`MLX`) | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미검증 |
| `CAND-3` | PaddleOCR-VL (`0.9B`) | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미검증 |
| `CAND-4` | MinerU 2.5 (기준선) | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 참고 상한 |
| `CAND-5` | Gemini / Mistral OCR (기준선) | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 참고 상한 |

---

## 4. 어디까지이고 대가·한계는 무엇인가 (`Limit & Trade-off`)

1. **표본 크기 한계**: 5~10페이지 소규모 층화 표본은 "엔진 간 구조적 실패 유형(2단 섞임, 한국어 붕괴, 8 GiB 메모리 초과)"을 빠르게 판별하는 탐색·선정 실험이며, 전체 `367권` 코퍼스에 대한 통계적 전수 보증이 아닙니다. 선정 후 4~5단계에서 점진적 회귀 세트를 확장합니다.
2. **프록시 지표와 원 논문 지표의 경계**: Python 표준 라이브러리 채점기(`eval_flow_benchmark.py`)의 `table_grid_similarity`와 `formula_token_similarity`는 외부 의존성 없이 결정론적 회귀를 잡기 위한 프록시 지표입니다. `LaTeX` 시각 동치성(표현은 다르지만 렌더링 결과가 같은 수식)을 판정하는 공식 `OmniDocBench CDM`과 `HTML` 트리 편집 거리 `TEDS`는 별도 벤치마크 가상 환경 실행 시 보강합니다.
3. **정답 기준선(`Gold`) 수작업 비용**: 로컬 5~10페이지에 대한 `gold.flow.v1.json`은 사람이 직접 읽기 순서와 역할을 검수해야 하므로 초기 제작 시간이 듭니다. 그러나 기준선 없이 모델 출력만 눈으로 훑는 방식이 `doctree` 실패의 직접 원인이었으므로 이 비용은 의도적으로 감수합니다.
4. **8 GiB 통합 메모리 제약**: 본 장비(`Apple M1 8 GiB`)에서 `CAND-3`(`0.9B`)이나 `CAND-4`(`1.2B`)가 메모리 스왑을 일으킬 경우, 로컬 기본값은 `CAND-1`/`CAND-2`로 고정하고 고난도 스캔 페이지만 선택적 외부 API(`CAND-5`)로 넘기는 운영 분기가 불가피할 수 있습니다.
