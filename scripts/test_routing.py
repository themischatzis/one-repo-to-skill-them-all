"""Run with: python3 scripts/test_routing.py"""
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOOK = REPO / "hooks/routing"
install = runpy.run_path(str(REPO / "scripts/install-hooks.py"))["install"]
set_enabled = runpy.run_path(str(REPO / "scripts/install-hooks.py"))["set_enabled"]


class RoutingTest(unittest.TestCase):
    def test_prints_one_short_context_line(self):
        out = subprocess.run([sys.executable, str(HOOK / "routing.py")], input='{"prompt": "x"}',
                             capture_output=True, text=True, check=True).stdout
        context = json.loads(out)["additionalContext"]
        self.assertLess(len(context), 200)
        self.assertNotIn("\n", context)
        self.assertIn("no skill, because", context)

    def test_ignores_bad_stdin(self):
        run = subprocess.run([sys.executable, str(HOOK / "routing.py")], input="not json", capture_output=True, text=True)
        self.assertEqual(run.returncode, 0)
        self.assertIn("additionalContext", json.loads(run.stdout))

    def test_hook_file_uses_user_prompt_submitted(self):
        hooks = json.loads((HOOK / "routing.json").read_text())
        self.assertEqual(hooks["version"], 1)
        self.assertEqual(set(hooks["hooks"]), {"userPromptSubmitted"})
        entry = hooks["hooks"]["userPromptSubmitted"][0]
        self.assertEqual(entry["type"], "command")
        self.assertIn('python3 "$HOME/.copilot/hooks/routing.py"', entry["bash"])

    def test_install_always_copies_routing_and_notify_toggle_leaves_it(self):
        with tempfile.TemporaryDirectory() as home:
            install(REPO, home)
            hooks = Path(home) / "hooks"
            self.assertTrue((hooks / "routing.py").is_file())
            self.assertTrue((hooks / "routing.json").is_file())
            set_enabled(REPO, home, True)
            set_enabled(REPO, home, False)
            self.assertTrue((hooks / "routing.json").is_file())
            self.assertFalse((hooks / "notify.json").exists())


if __name__ == "__main__":
    unittest.main()
