#!/usr/bin/env python3
"""Install the notify hook and build "Copilot Notifier.app", a terminal-notifier copy with our icon.

Usage: install-hooks.py [icon-name]   (a PNG in hooks/notify/, without the extension)
       install-hooks.py --enable | --disable   (notifications are off until enabled)"""
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile

FILES = ("notify.py", "focus-iterm.applescript", "name-iterm.applescript", "frontmost.applescript", "horn-notification.wav", "tin-whistle.wav")
HOOK_FILE = "notify.json"
ROUTING_FILES = ("routing.py", "routing.json")  # always installed, no --enable switch
DEFAULT_ICON = "gandalf_the_grey"
APP = "Copilot Notifier.app"
BUNDLE_ID = "local.copilot-notifier"
SIZES = (16, 32, 128, 256, 512)


def run(*cmd):
    subprocess.run(cmd, check=True, capture_output=True)


def build_icns(icon, target):
    with tempfile.TemporaryDirectory() as tmp:
        iconset = Path(tmp) / "icon.iconset"
        iconset.mkdir()
        for size in SIZES:
            for scale, suffix in ((1, ""), (2, "@2x")):
                run("sips", "-z", str(size * scale), str(size * scale), str(icon),
                    "--out", str(iconset / f"icon_{size}x{size}{suffix}.png"))
        run("iconutil", "-c", "icns", str(iconset), "-o", str(target))


def build_app(icon, source_app, target):
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(source_app, target, symlinks=True)
    shutil.rmtree(target / "Contents/_CodeSignature", ignore_errors=True)
    for old in (target / "Contents/Resources").glob("*.icns"):
        old.unlink()
    build_icns(icon, target / "Contents/Resources/Terminal.icns")
    info = target / "Contents/Info.plist"
    data = plistlib.loads(info.read_bytes())
    data.update(CFBundleIdentifier=BUNDLE_ID, CFBundleName="Copilot", CFBundleDisplayName="Copilot")
    info.write_bytes(plistlib.dumps(data))
    run("codesign", "--force", "--deep", "--sign", "-", str(target))


def install(repo, home, source_app=None, icon=DEFAULT_ICON):
    target = Path(home) / "hooks"
    target.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copyfile(Path(repo) / "hooks/notify" / name, target / name)
    for name in ROUTING_FILES:
        shutil.copyfile(Path(repo) / "hooks/routing" / name, target / name)
    if source_app:
        icon_path = Path(repo) / "hooks/notify" / f"{icon}.png"
        if not icon_path.is_file():
            raise ValueError(f"no such icon: {icon}")
        build_app(icon_path, Path(source_app), target / APP)
    return target


def set_enabled(repo, home, on):
    # Copilot loads every *.json in the hooks folder, so the file's presence is the switch.
    hook = Path(home) / "hooks" / HOOK_FILE
    if on:
        if not (Path(home) / "hooks/notify.py").is_file():
            raise ValueError("run scripts/install-hooks.py first")
        shutil.copyfile(Path(repo) / "hooks/notify" / HOOK_FILE, hook)
    else:
        hook.unlink(missing_ok=True)


def brew_app():
    try:
        prefix = subprocess.run(["brew", "--prefix", "terminal-notifier"], check=True,
                                capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        sys.exit("Install terminal-notifier first: brew install terminal-notifier")
    return Path(prefix) / "terminal-notifier.app"


if __name__ == "__main__":
    repo, home, arg = Path(__file__).resolve().parents[1], Path.home() / ".copilot", (sys.argv[1:] or [DEFAULT_ICON])[0]
    try:
        if arg in ("--enable", "--disable"):
            set_enabled(repo, home, arg == "--enable")
            print(f"Notifications {'enabled' if arg == '--enable' else 'disabled'}. Restart Copilot CLI.")
        else:
            where = install(repo, home, brew_app(), arg)
            print(f"Installed notifier files and {APP} into {where}. Notifications stay off until you run:")
            print("  python3 scripts/install-hooks.py --enable")
            print("First time only, register the app and click Allow when macOS asks:")
            print(f'  open -n "{where / APP}" --args -title Copilot -message "Allow notifications"')
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Installation refused: {error}")
