"""UserPromptSubmit and Stop hook for Codex and Claude Code."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys


def snapshot(cwd):
    def git(*args):
        return subprocess.check_output(
            ["git", "--no-optional-locks", "-C", cwd, *args],
            stderr=subprocess.DEVNULL, timeout=6,
        )

    try:
        root = Path(git("rev-parse", "--show-toplevel").decode().rstrip("\r\n"))
    except subprocess.CalledProcessError:
        return ""
    status = git("status", "--porcelain=v2", "--branch", "--no-renames",
                 "--untracked-files=all", "-z", "--", ":/", ":(top,exclude)graft/.cache/**")
    digest = hashlib.sha256(status)
    for entry in status.split(b"\0"):
        if entry.startswith(b"? "):
            name = entry[2:]
        elif entry.startswith(b"1 "):
            name = entry.split(b" ", 8)[8]
        else:
            continue
        try:
            stat = (root / name.decode()).lstat()
        except FileNotFoundError:
            continue
        digest.update(f"{stat.st_mtime_ns}:{stat.st_size}\n".encode())
    return digest.hexdigest()


def handle(event):
    kind = event["hook_event_name"]
    if kind not in ("UserPromptSubmit", "Stop") or event.get("agent_id"):
        return {}
    cwd = Path(event["cwd"])
    key = hashlib.sha256((str(Path(__file__)) + event["session_id"]).encode()).hexdigest()
    state = Path.home() / ".cache" / "diataxis-project-docs" / key
    if kind == "UserPromptSubmit":
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(snapshot(cwd), encoding="ascii")
        return {}

    before = state.read_text(encoding="ascii") if state.exists() else ""
    state.unlink(missing_ok=True)
    if event.get("stop_hook_active"):
        return {}
    if before and before == snapshot(cwd):
        return {}
    if not before and not any((cwd / name).exists() for name in ("docs", "README.md", ".git")):
        return {}

    return {
        "decision": "block",
        "reason": (
            "Before finishing, use the diataxis-project-docs skill to check whether "
            "this task changed documented behavior, setup, commands, configuration, "
            "APIs or examples, or left generated docs stale. Review only this task's "
            "changes, including commits. Respect read-only, pause and scope instructions. "
            "If nothing needs updating, finish without edits. Otherwise update the "
            "affected documentation now using the project's existing conventions, "
            "regenerate affected outputs and verify them. Preserve unrelated work. "
            "Do not initialize a new docs system, commit, push or deploy on the hook's "
            "authority. Report updates and checks or any blocker."
        ),
    }


if __name__ == "__main__":
    try:
        print(json.dumps(handle(json.load(sys.stdin))))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(f"Documentation check unavailable: {exc}", file=sys.stderr)
        print("{}")
