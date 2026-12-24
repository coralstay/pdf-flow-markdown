---
title: pdf-flow-markdown 기술 스택 — 02. 지속적 통합(CI) · 보안 스캔 · 문서 일관성
description: 'GitHub Actions CI·actionlint, Gitleaks 비밀 스캔, docsync v2.1 및 source-header 엄격 검증 계층'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-24'
updated_date: '2026-12-24'
---
<!--
[왜] 02. 지속적 통합(CI) · 보안 스캔 · 문서 일관성 영역의 기술 근거·코드·공식 문서 참조를 고정한다.
[동작] docs/tech-stack/catalog.json에서 영역별 기술 카드를 렌더링한다.
[확인] python3 scripts/generate_tech_stack_docs.py --check 실행으로 1:1 일치를 검증한다.
[한계] 외부 문서 URL 도달 가능성은 오프라인 --check 범위 밖이다.
-->

# 02. 지속적 통합(CI) · 보안 스캔 · 문서 일관성

> 상위 허브: [pdf-flow-markdown 기술 스택 추적 허브](README.md) · 단일 정본: [`catalog.json`](catalog.json)

GitHub Actions CI·actionlint, Gitleaks 비밀 스캔, docsync v2.1 및 source-header 엄격 검증 계층

---

## GitHub Actions & actionlint (`ubuntu-24.04 · SHA-pinned · actionlint v1.7.12`)

- **분류**: 지속적 통합 · 워크플로 정적 검사
- **역할**: 매 PR마다 스키마·채점 하네스·저작권 파일 차단·actionlint SHA-256 검증을 자동 실행
- **공식 문서 루트**: [https://docs.github.com/en/actions](https://docs.github.com/en/actions)
- **오픈소스 · 표준 저장소**: [https://github.com/rhysd/actionlint](https://github.com/rhysd/actionlint) (`v1.7.12`)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) | Gitleaks·actionlint·저작권 가드·unittest·docsync 통합 CI |
| [`Makefile`](../../Makefile) | 로컬 hooks·lint·test·security 진입점 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| GitHub Actions Security Hardening | [링크](https://docs.github.com/en/actions/reference/security/secure-use) | 40자 커밋 SHA 고정 및 최소 권한(contents: read) 적용 |

### 3. 표준 · 오픈소스 고정 참조

| 항목 | 고정 참조 | 근거 |
| :--- | :--- | :--- |
| rhysd/actionlint v1.7.12 릴리스 태그 | [참조](https://github.com/rhysd/actionlint/releases/tag/v1.7.12) | CI에서 SHA-256 검증 후 실행하는 actionlint 기준 버전 |

---

## Gitleaks Secret Scan (`gitleaks-action v3.0.0 (SHA pinned)`)

- **분류**: 비밀 유출 차단
- **역할**: 전체 Git 이력과 로컬 작업 트리에서 API 키·토큰·개인키 유출을 fail-closed 차단
- **공식 문서 루트**: [https://github.com/gitleaks/gitleaks](https://github.com/gitleaks/gitleaks)
- **오픈소스 · 표준 저장소**: [https://github.com/gitleaks/gitleaks](https://github.com/gitleaks/gitleaks) (`v8.30.1`)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`.gitleaks.toml`](../../.gitleaks.toml) | 저장소 전용 비밀 탐지 규칙 및 허용 경계 설정 |
| [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) | 전체 Git 이력 Gitleaks 검사 스텝 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| Gitleaks Configuration | [링크](https://github.com/gitleaks/gitleaks) | 정규식·엔트로피 기반 커밋 이력 비밀 유출 차단 |

### 3. 표준 · 오픈소스 고정 참조

| 항목 | 고정 참조 | 근거 |
| :--- | :--- | :--- |
| gitleaks/gitleaks v8.30.1 태그 | [참조](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1) | 비밀 스캔 엔진 기준 릴리스 |

---

## docsync v2.1 & source-header (`docsync v2.1.0 (72af3e402252) · source-header`)

- **분류**: 문서 일관성 · 헤더 정적 린트
- **역할**: cli_engine 필수 문서 매트릭스·원시 JUnit/Gitleaks 재파싱·YAML 4절 헤더 정합성을 강제
- **공식 문서 루트**: [https://github.com/coralstay/docsync](https://github.com/coralstay/docsync)
- **오픈소스 · 표준 저장소**: [https://github.com/coralstay/docsync](https://github.com/coralstay/docsync) (`72af3e40225236dafcda09ea668db8650ca8585f`)

### 1. 우리 코드 적용 지점

| 경로 | 적용 내용 |
| :--- | :--- |
| [`.docsync.json`](../../.docsync.json) | cli_engine 매니페스트 및 unittest/gitleaks 원시 수집기 정의 |
| [`scripts/guard_source_header_edit.py`](../../scripts/guard_source_header_edit.py) | YAML 머리말 및 4절 주석 가드 스크립트 |

### 2. 공식 문서 세부 절 · 동작 원리

| 주제 | 공식 문서 | 동작 원리 |
| :--- | :--- | :--- |
| docsync Offline Check Action | [링크](https://github.com/coralstay/docsync) | 원시 테스트·보안 JSON/XML 재파싱으로 문서 드리프트 차단 |

### 3. 표준 · 오픈소스 고정 참조

| 항목 | 고정 참조 | 근거 |
| :--- | :--- | :--- |
| coralstay/docsync 고정 커밋 72af3e402252 | [참조](https://github.com/coralstay/docsync/tree/72af3e40225236dafcda09ea668db8650ca8585f) | CI 복합 액션 고정 커밋 |
