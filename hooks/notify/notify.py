#!/usr/bin/env python3
"""Show a macOS notification for a Copilot CLI hook event. Usage: notify.py <done|subagent|attention>"""
import json
import os
import re
import subprocess
import sys
import time

TITLES = {"done": "Task done", "subagent": "Subagent finished", "attention": "Copilot needs information"}
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "notify.log")
NOTIFIER = os.path.join(HERE, "Copilot Notifier.app/Contents/MacOS/terminal-notifier")
SOUND = os.path.join(HERE, "horn-notification.wav")


def tab_name(guid):
    try:
        out = subprocess.run(["osascript", os.path.join(HERE, "name-iterm.applescript"), guid],
                             capture_output=True, text=True, timeout=3)
        return re.sub(r"\s*-\s*GitHub Copilot.*$", "", out.stdout.strip())
    except (OSError, subprocess.TimeoutExpired):
        return ""


def watching(guid, terminal):
    """True when the session that fired the hook is the one on screen."""
    try:
        out = subprocess.run(["osascript", os.path.join(HERE, "frontmost.applescript")],
                             capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return False
    if guid:
        return out.lower() == f"com.googlecode.iterm2:{guid}".lower()
    return bool(terminal) and out == terminal


def build(kind, event):
    repo = os.path.basename(str(event.get("cwd") or "").rstrip("/")) or "session"
    iterm = re.fullmatch(r"w\d+t\d+p\d+:([0-9A-Fa-f-]+)", os.environ.get("ITERM_SESSION_ID", ""))
    guid = iterm.group(1) if iterm else None
    # The tab name tells parallel sessions apart; the repo folder is only the fallback.
    title = (tab_name(guid) if guid else "")[:60] or repo
    cmd = [NOTIFIER, "-title", title, "-subtitle", TITLES[kind], "-message", "Click to return"]
    # Clicking focuses the exact iTerm session; other terminals just come to the front.
    terminal = os.environ.get("__CFBundleIdentifier")
    if guid:
        cmd += ["-execute", f'osascript "{HERE}/focus-iterm.applescript" {guid}']
    elif terminal:
        cmd += ["-activate", terminal]
    return cmd, guid, terminal


def log(kind, watched, result):
    """One line per run, so a horn with no popup can be traced afterwards."""
    try:
        with open(LOG, "a") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {kind} watched={watched} {result}\n")
    except OSError:
        pass


def main(argv, stdin):
    if len(argv) != 2 or argv[1] not in TITLES:
        return 2
    try:
        event = json.load(stdin)
    except ValueError:
        event = {}
    try:
        cmd, guid, terminal = build(argv[1], event if isinstance(event, dict) else {})
        if watching(guid, terminal):
            log(argv[1], True, "skipped")
            return 0
        result = "notifier=timeout"
        try:
            result = f"notifier={subprocess.run(cmd, check=False, timeout=5).returncode}"
        finally:
            # Play after the popup is posted so the sound does not lead it; the notifier only plays system sounds.
            if os.path.isfile(SOUND):
                subprocess.Popen(["afplay", SOUND], start_new_session=True)
            log(argv[1], False, result)
    except (OSError, subprocess.TimeoutExpired):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv, sys.stdin))
