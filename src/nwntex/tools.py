from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any


def tool_report(project: dict[str, Any]) -> list[dict[str, str | bool]]:
    report: list[dict[str, str | bool]] = []
    for name, executable in project.get("tools", {}).items():
        configured_path = Path(executable)
        found = str(configured_path.resolve()) if configured_path.exists() else shutil.which(executable)
        report.append(
            {
                "name": name,
                "executable": executable,
                "available": found is not None,
                "resolved_path": found or "",
            }
        )
    return report
