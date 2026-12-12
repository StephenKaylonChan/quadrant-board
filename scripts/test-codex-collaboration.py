"""离线验证仓库迁移后 Codex Hook 的实际 shell 入口。"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]


class CodexCollaborationTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="quadrant-hook-test-")
        self.addCleanup(temporary.cleanup)
        location = Path(temporary.name)
        checkout = location / "原检出"
        checkout.mkdir()
        shutil.copytree(REPO / ".codex/hooks", checkout / ".codex/hooks")
        shutil.copyfile(REPO / ".codex/hooks.json", checkout / ".codex/hooks.json")
        shutil.copyfile(REPO / ".gitignore", checkout / ".gitignore")

        self.env = {
            **os.environ,
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        subprocess.run(["git", "init", "-q"], cwd=checkout, env=self.env, check=True)
        self.checkout = checkout.rename(location / "迁移副本 有空格")
        self.nested = self.checkout / "docs" / "roadmap"
        self.nested.mkdir(parents=True)
        self.settings = json.loads((self.checkout / ".codex/hooks.json").read_text())["hooks"]

    def invoke(self, event, cwd=None):
        group, = self.settings[event]
        handler, = group["hooks"]
        return subprocess.run(
            ["bash", "-c", handler["command"]],
            input=json.dumps({"hook_event_name": event}),
            cwd=cwd or self.nested,
            env=self.env,
            text=True,
            capture_output=True,
            check=True,
        ).stdout

    def test_new_checkout_can_start_and_compact_without_notes(self):
        self.assertEqual(set(self.settings), {"SessionStart", "PreCompact"})
        self.assertIn("docs/roadmap/README.md", self.invoke("SessionStart"))
        notice = json.loads(self.invoke("PreCompact"))
        self.assertIn("docs/roadmap/README.md", notice["systemMessage"])
        self.assertIsNot(notice.get("continue"), False)
        self.assertFalse(list(self.checkout.glob(".*/*session-notes.md")))

    def test_existing_notes_are_not_read_into_hook_output_or_changed(self):
        notes = [self.checkout / ".codex/session-notes.md", self.checkout / ".claude/session-notes.md"]
        sentinel = "本地测试备忘不应自动进入上下文"
        for note in notes:
            note.parent.mkdir(exist_ok=True)
            note.write_text(sentinel, encoding="utf-8")

        for event in self.settings:
            self.assertNotIn(sentinel, self.invoke(event))
        for note in notes:
            self.assertEqual(note.read_text(encoding="utf-8"), sentinel)


if __name__ == "__main__":
    unittest.main()
