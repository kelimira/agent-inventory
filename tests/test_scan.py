import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aiinv import scan


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        patch = mock.patch.object(Path, "home", return_value=self.home)
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"PATH": "", "ANTHROPIC_API_KEY": "", "OPENAI_API_KEY": "x"})
        env.start()
        self.addCleanup(env.stop)

    def test_detects_codex_with_credentials_and_usage(self):
        d = self.home / ".codex"
        (d / "sessions").mkdir(parents=True)
        (d / "sessions" / "a.jsonl").write_text("{}")
        (d / "auth.json").write_text(json.dumps({"OPENAI_API_KEY": "sk-secret", "x": 1}))
        res = {r.name: r for r in scan.scan(probe=False, project_roots=[])}
        codex = res["OpenAI Codex CLI"]
        self.assertEqual(codex.installs[0]["type"], "config-dir")
        self.assertTrue(codex.credentials["has_access"])
        self.assertEqual(codex.credentials["files"][0]["secret_like_keys"], ["OPENAI_API_KEY"])
        self.assertNotIn("sk-secret", json.dumps(codex.__dict__))
        self.assertIsNotNone(codex.usage["first_used"])

    def test_mcp_and_project_markers(self):
        (self.home / ".claude").mkdir()
        (self.home / ".claude.json").write_text(json.dumps({"mcpServers": {"fs": {}, "git": {}}}))
        proj = self.home / "code" / "app"
        proj.mkdir(parents=True)
        (proj / "CLAUDE.md").write_text("hi")
        res = {r.name: r for r in scan.scan(probe=False, project_roots=[self.home])}
        self.assertEqual(res["Claude Code"].mcp_servers, ["fs", "git"])
        self.assertEqual(res["Claude Code"].projects, [str(proj)])

    def test_timeline_sorted(self):
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "auth.json").write_text("{}")
        tl = scan.timeline(scan.scan(probe=False, project_roots=[]))
        times = [e["time"] for e in tl]
        self.assertEqual(times, sorted(times))

    def test_root_sees_other_users_homes(self):
        user = self.home / "home" / "greg"
        (user / ".claude" / "projects").mkdir(parents=True)
        (user / ".claude" / "projects" / "s.jsonl").write_text("{}")
        proj = user / "a" / "b" / "c" / "d"
        proj.mkdir(parents=True)
        (proj / ".claude").mkdir()
        with mock.patch.object(scan.os, "geteuid", create=True, return_value=0):
            homes = scan.user_homes()
        self.assertIn(self.home, homes)
        res = {r.name: r for r in scan.scan(probe=False, homes=[self.home, user], project_roots=[self.home], depth=6)}
        self.assertIn("first_used", res["Claude Code"].usage)
        self.assertEqual(res["Claude Code"].projects, [str(proj)])


if __name__ == "__main__":
    unittest.main()
