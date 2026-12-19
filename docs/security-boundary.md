---
title: docs/security-boundary
description: 'pdf-flow-markdown 저작권 문서 유입 차단, 비밀 스캔, 푸시 권한 통제, 로컬 무비용 실행 경계'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# 보안 · 저작권 · 권한 경계

`coralstay/pdf-flow-markdown`은 공개 GitHub 저장소이므로, 로컬 평가에 사용하는 개인 보유 원서 PDF와 비밀 정보가 원격 저장소에 유입되지 않도록 3중 경계를 강제합니다.

## 1. 저작권 원서 및 격리 파일 3중 차단

| 방어 계층 | 구현 경로 | 차단 대상 |
| :--- | :--- | :--- |
| 1차 (추적 제외) | [`.gitignore`](../.gitignore) | `*.pdf`, `*.epub`, `*.djvu`, `local-corpus/`, `data/private/`, `references/books/`, `references/official-docs/`, `references/oss-src/`, `*.bak`, `*.pem`, `*.key`, `.env*` |
| 2차 (로컬 훅) | [`.githooks/pre-commit`](../.githooks/pre-commit), [`.githooks/pre-push`](../.githooks/pre-push) | 스테이징 및 발신 커밋 트리의 금지 경로·확장자 fail-closed 차단 + `gitleaks` 비밀 스캔 |
| 3차 (원격 CI) | [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) | 전체 커밋 이력 `gitleaks` 스캔 및 `git ls-files` 금지 경로 검증 |

## 2. 전송 · 브랜치 · 에이전트 가드

- **SSH 전용 푸시**: `http://` 및 `https://` 원격 푸시를 차단해 `enclave-ssh-queue` 승인 절차를 우회할 수 없도록 강제합니다.
- **보호 브랜치**: `refs/heads/main` 직접 푸시를 로컬 훅에서 차단하고, 단기 작업 브랜치(`docs/*`, `feat/*`)와 Pull Request (병합 요청)를 통해서만 병합합니다.
- **에이전트 훅 가드**: [`.agents/hooks.json`](../.agents/hooks.json)과 [`scripts/guard_source_header_edit.py`](../scripts/guard_source_header_edit.py)로 `--no-verify` 우회, `main` 직접 푸시, 헤더 훼손을 차단합니다.
- **호스트 경로 비노출**: `flow.ir.v1` 불변식(`INV-04`)에서 절대 호스트 경로 유입을 차단합니다.

## 3. 비용 및 라이선스 경계

- 기본 실행·검증 경로는 로컬 `macOS` (`Apple Silicon`) 기준 상시 클라우드 과금 `$0.00/월`을 전제로 합니다.
- 저장소 라이선스는 `Apache-2.0`이며, 강한 카피레프트(`GPL-3.0`) 또는 상용 제한 가중치 모델은 기본 내장 코어 의존성으로 채택하지 않습니다.
