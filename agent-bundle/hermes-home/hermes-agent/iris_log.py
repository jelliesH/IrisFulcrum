"""Iris Fulcrum Agent 轻量日志。

离线包双击运行没有控制台，出问题只能靠文件日志。日志写到 HERMES_HOME/logs/iris-agent.log，
单文件超过 2MB 轮转，最多 3 份。任何写入失败都被吞掉，绝不影响 Agent 启动。
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

_MAX_BYTES = 2 * 1024 * 1024
_KEEP = 3


def _log_file() -> Path:
    home = os.environ.get("HERMES_HOME") or str(Path(__file__).resolve().parent.parent)
    return Path(home) / "logs" / "iris-agent.log"


def _rotate(path: Path) -> None:
    try:
        if not path.is_file() or path.stat().st_size < _MAX_BYTES:
            return
        for i in range(_KEEP - 1, 1, -1):
            src = Path(str(path) + f".{i - 1}")
            if src.is_file():
                src.replace(Path(str(path) + f".{i}"))
        path.replace(Path(str(path) + ".1"))
    except Exception:
        pass


def log(level: str, scope: str, message: str, detail: object = None) -> None:
    ts = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    suffix = "" if detail is None else f" {detail!r}"[:1000]
    line = f"{ts} [{level}] [{scope}] {message}{suffix}\n"
    try:
        path = _log_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        _rotate(path)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(line)
    except Exception:
        pass


def info(scope: str, message: str, detail: object = None) -> None:
    log("INFO", scope, message, detail)


def warn(scope: str, message: str, detail: object = None) -> None:
    log("WARN", scope, message, detail)


def error(scope: str, message: str, detail: object = None) -> None:
    log("ERROR", scope, message, detail)
