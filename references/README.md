---
title: references/README
description: 'pdf-flow-markdown이 채택·참조하는 5계층 국제·실무 표준 및 문헌 출처 색인'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# 참고 자료 및 국제·실무 표준 색인

`coralstay/pdf-flow-markdown`은 자작 규칙 대신 아래 5계층의 국제·실무 표준을 직접 매핑합니다. 상세 매핑 근거는 [docs/00-problem-and-requirements.md](../docs/00-problem-and-requirements.md)와 [docs/adr/0001-reading-flow-standards-and-ir-schema.md](../docs/adr/0001-reading-flow-standards-and-ir-schema.md)에 기록되어 있습니다.

| 계층 | 영역 | 표준 · 문헌 (1차 출처) | 채택 요소 |
| :---: | :--- | :--- | :--- |
| 1 | 논리 구조 · 읽기 순서 · 장식 분리 | ISO 32000-2 (PDF 2.0), ISO 14289-2 (`PDF/UA-2`, 2024), `PAGE XML` (`PRImA` / `ICDAR` / `OCR-D`) | `StructTreeRoot`, `Content` 대 `Artifact`, `OrderedGroup` / `UnorderedGroup` / `RegionRefIndexed` |
| 2 | 기술 서적 의미 역할 어휘 | `W3C DPUB-ARIA 1.1`, `W3C WAI-ARIA 1.2`, `W3C EPUB 3.3 Structural Semantics`, `NISO Z39.96` (`JATS`/`BITS`) | `doc-chapter`, `doc-tip`, `doc-notice`, `doc-example`, `doc-footnote`, `complementary`, 상호 참조 개념 |
| 3 | 문서 레이아웃 · 중간 표현 | `DocLayNet` (IBM Research, KDD 2022), `DoclingDocument` (IBM Docling v2, MIT), `ReadingBank` (Microsoft Research, EMNLP 2021) | 11종 레이아웃 클래스 + `code` 확장, `ContentLayer`, `groups`, `provenance` (`page_no`/`bbox`/`charspan`) |
| 4 | 포터블 마크다운 · 에이전트 문맥 | `CommonMark`, `GitHub Flavored Markdown`, `Dublin Core (ISO 15836)`, `Contextual Retrieval` (Anthropic, 2024) | 이식성 불변식(`LF`, `Unicode NFC`, 호스트 경로 비노출, 코드 펜스 균형), 섹션 경로 브레드크럼 |
| 5 | 문맥 흐름 정량 평가 | `OmniDocBench` (OpenDataLab, CVPR 2025) | 읽기 순서, 정규화 편집 거리, 표 `TEDS`, 수식 `CDM` 4대 평가 축 |

> 저작권이 있는 개인 보유 PDF 원서나 외부 소스 코드 복제본(`references/books/`, `references/official-docs/`, `references/oss-src/`)은 `.gitignore`와 `.githooks/pre-push`에 의해 Git 커밋·푸시가 원천 차단됩니다.
