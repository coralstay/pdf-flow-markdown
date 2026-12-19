#!/usr/bin/env python3
# ---
# title: scripts/test_guards
# description: 'pdf-flow-markdown 모델 C 푸시 잠금, 저작권 PDF 유입 차단, 에이전트 훅 계약 단위 테스트'
# authors: [coralstay]
# license: Apache-2.0
# status: draft
# created_date: '2026-12-19'
# updated_date: '2026-12-19'
# ---
# [왜] 공개 저장소에서 저작권 원서 PDF·백업 파일·비밀 유출과 HTTPS/main 우회 푸시를 차단하는 로컬 훅 계약이 회귀하지 않도록 자동 검증해야 한다.
# [동작] .githooks/pre-push와 scripts/guard_source_header_edit의 차단·허용 경계를 단위 테스트한다.
# [확인] python3 -m unittest discover -s scripts -p "test_*.py" -v 로 실행한다.
# [한계] 실제 원격 브랜치 보호 및 GitHub Actions 실행은 원격 저장소 연동 후 추가 검증한다.
"""pdf-flow-markdown 모델 C 푸시 잠금 및 저작권 PDF 차단 계약 단위 테스트."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import guard_source_header_edit as guard  # noqa: E402


def _load_pre_push_module():
    path = REPO_ROOT / ".githooks" / "pre-push"
    loader = importlib.machinery.SourceFileLoader("pdf_flow_pre_push", str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class GuardContractTest(unittest.TestCase):
    def test_pre_push_blocks_https_main_and_copyrighted_pdfs(self) -> None:
        pre_push = _load_pre_push_module()
        self.assertTrue(pre_push.is_ssh_remote_url("git@github.com:coralstay/pdf-flow-markdown.git"))
        self.assertFalse(pre_push.is_ssh_remote_url("https://github.com/coralstay/pdf-flow-markdown.git"))
        errs = pre_push.validate_push_entries(
            "https://github.com/coralstay/pdf-flow-markdown.git",
            [("refs/heads/main", "a" * 40, "refs/heads/main", "0" * 40)],
        )
        self.assertEqual(len(errs), 2)
        blocked = pre_push.find_forbidden_paths(
            [
                "README.md",
                "docs/00-problem-and-requirements.md",
                "local-corpus/book.pdf",
                "sample.pdf",
                "manual.epub",
                "old.md.bak",
                "secret.key",
            ]
        )
        self.assertEqual(
            blocked,
            ["local-corpus/book.pdf", "sample.pdf", "manual.epub", "old.md.bak", "secret.key"],
        )

    def test_agent_guard_blocks_no_verify_https_and_main_push(self) -> None:
        self.assertIsNotNone(guard.check_command("git commit --no-verify -m x"))
        self.assertIsNotNone(guard.check_command("git push --no-verify origin docs/stage1"))
        self.assertIsNotNone(guard.check_command("git push https://github.com/coralstay/pdf-flow-markdown.git docs/stage1"))
        self.assertIsNotNone(guard.check_command("git push origin HEAD:main"))
        self.assertIsNone(guard.check_command("git push -u origin docs/stage1-problem-and-requirements"))


if __name__ == "__main__":
    unittest.main()
