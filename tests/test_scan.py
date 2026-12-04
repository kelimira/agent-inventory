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

    def test_activity_from_transcripts_and_state(self):
        d = self.home / ".claude" / "projects" / "p"
        d.mkdir(parents=True)
        lines = [{"type": "assistant", "timestamp": "2026-01-02T00:00:00Z", "cwd": "/w", "gitBranch": "main", "version": "2.0",
                  "message": {"role": "assistant", "model": "m1", "usage": {"input_tokens": 3, "output_tokens": 4},
                              "content": [{"type": "tool_use", "name": "Bash", "input": {"command": "secret"}}]}},
                 {"type": "user", "timestamp": "2026-01-03T00:00:00Z", "message": {"role": "user", "content": "hi"}}]
        (d / "s.jsonl").write_text("\n".join(json.dumps(x) for x in lines) + "\nnot json\n")
        (self.home / ".claude.json").write_text(json.dumps({"numStartups": 7, "projects": {"/w": {"lastCost": 1.5}}}))
        a = {r.name: r for r in scan.scan(probe=False, project_roots=[])}["Claude Code"].activity
        self.assertEqual(a["models"], {"m1": 1})
        self.assertEqual(a["tools"], {"Bash": 1})
        self.assertEqual(a["messages"], {"assistant": 1, "user": 1})
        self.assertEqual(a["tokens"]["output_tokens"], 4)
        self.assertEqual((a["earliest_message"], a["latest_message"]), ("2026-01-02T00:00:00Z", "2026-01-03T00:00:00Z"))
        self.assertEqual((a["numStartups"], a["last_session_cost_usd_total"]), (7, 1.5))
        self.assertNotIn("secret", json.dumps(a))

    def test_codex_activity(self):
        d = self.home / ".codex" / "sessions"
        d.mkdir(parents=True)
        ev = [{"timestamp": "2026-02-01T00:00:00Z", "payload": {"type": "function_call", "name": "shell", "cwd": "/c"}},
              {"timestamp": "2026-02-01T00:01:00Z", "payload": {"type": "token_count", "info": {"total_token_usage": {"input_tokens": 9, "output_tokens": 2}}}}]
        (d / "r.jsonl").write_text("\n".join(json.dumps(x) for x in ev))
        a = {r.name: r for r in scan.scan(probe=False, project_roots=[])}["OpenAI Codex CLI"].activity
        self.assertEqual(a["tools"], {"shell": 1})
        self.assertEqual(a["tokens"], {"input_tokens": 9, "output_tokens": 2, "cached_input_tokens": 0})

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
