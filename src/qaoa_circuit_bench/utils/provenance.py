"""Environment and Git provenance capture."""

import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def python_version() -> str:
    return f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"


def platform_info() -> str:
    return f"{platform.system()}-{platform.machine()}"


def git_commit(repo_root: Path | None = None) -> str | None:
    return _git(["rev-parse", "HEAD"], repo_root)


def git_dirty(repo_root: Path | None = None) -> bool | None:
    out = _git(["status", "--porcelain"], repo_root)
    return None if out is None else bool(out.strip())


def _git(args: list[str], cwd: Path | None) -> str | None:
    if shutil.which("git") is None:
        return None
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def tool_availability() -> dict[str, Any]:
    """Report availability of optional external tools without fabricating output."""
    out: dict[str, Any] = {}
    for tool, version_args in (
        ("yosys", ["-V"]),
        ("abc", []),
        ("git", ["--version"]),
    ):
        exe = shutil.which(tool)
        if exe is None:
            out[tool] = {"status": "unavailable", "reason": f"{tool} executable not found"}
        else:
            version = None
            if version_args:
                try:
                    r = subprocess.run(
                        [exe, *version_args], capture_output=True, text=True, timeout=10
                    )
                    output = r.stdout or r.stderr
                    version = output.strip().splitlines()[0] if output else None
                except (OSError, subprocess.TimeoutExpired):
                    version = None
            out[tool] = {"status": "available", "path": exe, "version": version}
    return out
