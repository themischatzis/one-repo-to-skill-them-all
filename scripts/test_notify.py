"""Run with: python3 scripts/test_notify.py"""
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
notify = runpy.run_path(str(REPO / "hooks/notify/notify.py"))
install = runpy.run_path(str(REPO / "scripts/install-hooks.py"))["install"]
set_enabled = runpy.run_path(str(REPO / "scripts/install-hooks.py"))["set_enabled"]


class NotifyTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict("os.environ", {}, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.log = Path(tempfile.mkdtemp()) / "notify.log"
        logpatch = mock.patch.dict(notify["main"].__globals__, {"LOG": str(self.log)})
        logpatch.start()
        self.addCleanup(logpatch.stop)

    def test_every_run_is_logged_with_the_notifier_result(self):
        with mock.patch("subprocess.run") as run, mock.patch("subprocess.Popen"):
            run.return_value.stdout = ""
            run.return_value.returncode = 0
            notify["main"](["notify.py", "done"], io.StringIO("{}"))
        with mock.patch.dict("os.environ", {"__CFBundleIdentifier": "com.apple.Terminal"}, clear=True):
            self.run_hook(["subagent"], "{}", "com.apple.Terminal")
        lines = self.log.read_text().splitlines()
        self.assertRegex(lines[0], r"done watched=False notifier=0$")
        self.assertRegex(lines[1], r"subagent watched=True skipped$")

    def run_hook(self, args, payload, frontmost=""):
        with mock.patch("subprocess.run") as run, mock.patch("subprocess.Popen") as popen:
            run.return_value.stdout = frontmost
            code = notify["main"](["notify.py", *args], io.StringIO(payload))
        self.popen = popen
        return code, run

    def test_done_is_skipped_when_that_iterm_tab_is_in_front(self):
        env = {"ITERM_SESSION_ID": "w1t0p0:ABCD-1234"}
        with mock.patch.dict("os.environ", env, clear=True):
            _, run = self.run_hook(["done"], "{}", "com.googlecode.iterm2:abcd-1234")
            self.assertTrue(all(c.args[0][0] == "osascript" for c in run.call_args_list))
            _, run = self.run_hook(["done"], "{}", "com.googlecode.iterm2:OTHER")
            self.assertTrue(run.call_args.args[0][0].endswith("terminal-notifier"))

    def test_other_terminal_is_skipped_when_in_front_for_every_kind(self):
        with mock.patch.dict("os.environ", {"__CFBundleIdentifier": "com.apple.Terminal"}, clear=True):
            for kind in ("subagent", "attention"):
                _, run = self.run_hook([kind], "{}", "com.apple.Terminal")
                self.assertTrue(all(c.args[0][0] == "osascript" for c in run.call_args_list))
            _, run = self.run_hook(["attention"], "{}", "com.googlecode.iterm2")
            self.assertTrue(run.call_args.args[0][0].endswith("terminal-notifier"))

    def test_done_names_the_repo_and_stacks_instead_of_replacing(self):
        with mock.patch.dict("os.environ", {"__CFBundleIdentifier": "com.googlecode.iterm2"}, clear=True):
            code, run = self.run_hook(["done"], json.dumps({"cwd": "/work/my-repo"}))
        cmd = run.call_args.args[0]
        self.assertEqual(code, 0)
        self.assertEqual(cmd[1:7], ["-title", "my-repo", "-subtitle", "Task done", "-message", "Click to return"])
        self.assertNotIn("-group", cmd)
        self.assertNotIn("-sound", cmd)
        self.assertEqual(cmd[-2:], ["-activate", "com.googlecode.iterm2"])

    def test_iterm_click_focuses_the_exact_session(self):
        env = {"ITERM_SESSION_ID": "w1t0p0:4083E766-7336-4AED-8ECE-DD8828DC3169"}
        with mock.patch.dict("os.environ", env, clear=True):
            _, run = self.run_hook(["done"], "{}")
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[-2], "-execute")
        self.assertTrue(cmd[-1].endswith('focus-iterm.applescript" 4083E766-7336-4AED-8ECE-DD8828DC3169'))
        self.assertNotIn("-activate", cmd)

    def test_tab_name_is_the_title_without_the_copilot_suffix(self):
        env = {"ITERM_SESSION_ID": "w0t2p0:ABCD-1234"}
        with mock.patch.dict("os.environ", env, clear=True):
            with mock.patch("subprocess.run") as run:
                run.return_value.stdout = "api debugging - GitHub Copilot (copilot)\n"
                notify["main"](["notify.py", "done"], io.StringIO(json.dumps({"cwd": "/w/my-repo"})))
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[cmd.index("-title") + 1], "api debugging")
        self.assertEqual(cmd[cmd.index("-subtitle") + 1], "Task done")

    def test_attention_has_sound_and_survives_bad_json(self):
        _, run = self.run_hook(["attention"], json.dumps({"cwd": "/a/b", "message": "say hi"}))
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[cmd.index("-subtitle") + 1], "Copilot needs information")
        self.assertNotIn("-sound", cmd)
        self.assertEqual(self.popen.call_args.args[0], ["afplay", str(REPO / "hooks/notify/horn-notification.wav")])
        _, run = self.run_hook(["attention"], "not json")
        self.assertIn("Copilot needs information", run.call_args.args[0])

    def test_every_kind_plays_the_sound_unless_the_session_is_watched(self):
        for kind in ("done", "subagent", "attention"):
            self.run_hook([kind], "{}")
            self.popen.assert_called_once()
        with mock.patch.dict("os.environ", {"__CFBundleIdentifier": "com.apple.Terminal"}, clear=True):
            self.run_hook(["done"], "{}", "com.apple.Terminal")
        self.popen.assert_not_called()

    def test_sound_follows_the_popup_even_when_the_notifier_hangs(self):
        for hang in (False, True):
            calls = []

            def fake_run(cmd, **_):
                calls.append(os.path.basename(cmd[0]))
                if hang and cmd[0].endswith("terminal-notifier"):
                    raise subprocess.TimeoutExpired(cmd, 5)
                return mock.Mock(stdout="")

            with mock.patch("subprocess.run", side_effect=fake_run), \
                    mock.patch("subprocess.Popen", side_effect=lambda cmd, **_: calls.append(cmd[0])):
                notify["main"](["notify.py", "done"], io.StringIO("{}"))
            self.assertEqual(calls[-2:], ["terminal-notifier", "afplay"])

    def test_unknown_kind_is_rejected(self):
        code, run = self.run_hook(["bogus"], "{}")
        self.assertEqual(code, 2)
        run.assert_not_called()

    def test_hook_file_commands_point_at_installed_script_for_each_event(self):
        hooks = json.loads((REPO / "hooks/notify/notify.json").read_text())["hooks"]
        self.assertEqual(set(hooks), {"agentStop", "subagentStop", "notification"})
        for entries in hooks.values():
            self.assertIn("$HOME/.copilot/hooks/notify.py", entries[0]["bash"])

    def test_unknown_icon_is_rejected(self):
        with tempfile.TemporaryDirectory() as home:
            with self.assertRaises(ValueError):
                install(REPO, home, source_app=home, icon="nope")

    def test_install_copies_scripts_but_leaves_notifications_off_until_enabled(self):
        with tempfile.TemporaryDirectory() as home:
            install(REPO, home)
            hooks = Path(home) / "hooks"
            self.assertEqual(sorted(p.name for p in hooks.iterdir()), ["focus-iterm.applescript", "frontmost.applescript", "horn-notification.wav", "name-iterm.applescript", "notify.py", "routing.json", "routing.py", "tin-whistle.wav"])
            set_enabled(REPO, home, True)
            self.assertTrue((hooks / "notify.json").is_file())
            set_enabled(REPO, home, False)
            self.assertFalse((hooks / "notify.json").exists())

    def test_enable_refuses_before_install(self):
        with tempfile.TemporaryDirectory() as home:
            with self.assertRaises(ValueError):
                set_enabled(REPO, home, True)


if __name__ == "__main__":
    unittest.main()
