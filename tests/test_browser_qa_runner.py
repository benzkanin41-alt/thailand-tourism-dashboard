from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.request import urlopen

import run_browser_qa


class BrowserQaRunnerTests(unittest.TestCase):
    def run_candidate(self, returncode: int, timed_out: bool = False) -> int:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "outputs").mkdir()
            (root / "outputs/index.html").write_text("candidate-only", encoding="utf-8")

            def child(command, *, cwd, env, timeout, check):
                self.assertEqual(command[0], "test-node")
                self.assertEqual(cwd, root)
                self.assertEqual(env["QA_FAILURE_PROBE"], "none")
                self.assertNotEqual(env["DASHBOARD_URL"], "http://127.0.0.1:12009/")
                with urlopen(env["DASHBOARD_URL"], timeout=2) as response:
                    self.assertEqual(response.read(), b"candidate-only")
                if timed_out:
                    raise subprocess.TimeoutExpired(command, timeout)
                return SimpleNamespace(returncode=returncode)

            with patch.object(run_browser_qa, "ROOT", root), patch.dict(os.environ, {"NODE_BINARY": "test-node"}), patch(
                "sys.argv", ["run_browser_qa.py"]
            ), patch.object(run_browser_qa.subprocess, "run", side_effect=child):
                return run_browser_qa.main()

    def test_browser_failure_returns_nonzero(self):
        self.assertEqual(self.run_candidate(1), 1)

    def test_browser_success_returns_zero(self):
        self.assertEqual(self.run_candidate(0), 0)

    def test_browser_timeout_blocks_release(self):
        self.assertEqual(self.run_candidate(0, timed_out=True), 1)
