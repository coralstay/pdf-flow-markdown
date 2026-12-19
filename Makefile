# ---
# title: Makefile
# description: 'pdf-flow-markdown 로컬 훅 등록, source-header 엄격 린트, 가드 단위 테스트, Gitleaks 스캔 진입점'
# authors: [coralstay]
# license: Apache-2.0
# status: draft
# created_date: '2026-12-19'
# updated_date: '2026-12-19'
# ---

.PHONY: hooks lint test security check

hooks:
	git config core.hooksPath .githooks
	chmod +x .githooks/pre-commit .githooks/pre-push

lint:
	~/githubs/bin/source-header lint --strict

test:
	python3 -m unittest discover -s scripts -p "test_*.py" -v

security:
	~/githubs/bin/gitleaks detect --source . --no-git --redact --no-banner --config .gitleaks.toml

check: lint test security
