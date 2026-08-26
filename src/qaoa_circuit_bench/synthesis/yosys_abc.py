"""Optional Yosys/ABC capability reporting; no synthetic measurements."""

import shutil


def availability() -> dict[str, str]:
    missing = [tool for tool in ("yosys", "abc") if shutil.which(tool) is None]
    if missing:
        return {
            "status": "unavailable",
            "reason": f"{', '.join(missing)} executable not found",
        }
    return {"status": "available", "reason": "executables found; synthesis not run"}
