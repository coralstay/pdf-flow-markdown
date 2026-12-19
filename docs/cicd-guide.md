---
title: docs/cicd-guide
description: 'pdf-flow-markdown 로컬 make check, Git 훅, GitHub Actions 원격 지속적 통합 파이프라인 검증 절차'
authors: [coralstay, ai-antigravity]
license: Apache-2.0
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# CI/CD 및 검증 가이드

본 문서는 `coralstay/pdf-flow-markdown`의 로컬 검증 절차와 원격 GitHub Actions 지속적 통합 게이트 구성을 설명합니다.

## 1. 로컬 검증 명령 (`Makefile`)

```bash
make hooks     # .githooks/pre-commit 및 pre-push 활성화
make lint      # ~/githubs/bin/source-header lint --strict
make test      # python3 -m unittest discover -s scripts -p "test_*.py" -v (16개 테스트)
make security  # ~/githubs/bin/gitleaks detect --source . --no-git --redact --no-banner --config .gitleaks.toml
make check     # lint + test + security 일괄 실행
~/githubs/bin/docsync check . --strict
```

## 2. 로컬 Git 훅 게이트

- [`.githooks/pre-commit`](../.githooks/pre-commit): 금지 확장자(`.pdf`, `.epub`, `.djvu`, `.bak`, `.pem`, `.key`, `.env`) 스테이징을 fail-closed로 차단하고, `source-header fix --staged` 및 `source-header lint --staged --strict`를 강제합니다.
- [`.githooks/pre-push`](../.githooks/pre-push): SSH 원격 주소(`git@github.com:...`) 강제, `refs/heads/main` 직접 푸시 차단, 금지 경로·확장자 검사, 발신 커밋 범위 `gitleaks` 스캔을 강제합니다.

## 3. 원격 지속적 통합 워크플로

- 워크플로 파일: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)
- 실행 조건: `pull_request`, `push` (`main`), `workflow_dispatch`
- 검증 단계:
  1. `gitleaks/gitleaks-action` 전체 커밋 이력 비밀 스캔(커밋 해시 고정)
  2. `actionlint` v1.7.12 (`SHA-256` 해시 검증 후 워크플로 정적 검사)
  3. `.githooks/pre-push` `find_forbidden_paths` 기반 추적 파일 저작권·백업 경로 전수 검사
  4. `unittest` 단위 테스트 16건 + `validate_flow_ir.py` 픽스처 검증 + `eval_flow_benchmark.py` 스모크 검증
  5. `coralstay/docsync/actions/check` (`v2.1.0`, 커밋 해시 고정) 오프라인 문서 일관성 검사
