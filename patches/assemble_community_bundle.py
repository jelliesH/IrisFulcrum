#!/usr/bin/env python3
"""Assemble the offline agent bundle for the community (Hermes One) build.

Target layout understood by the patched community main process:

  agent-bundle/hermes-home/
    hermes-agent/
      <agent source snapshot>            -> HERMES_REPO
      tools/python/python.exe            -> HERMES_PYTHON (self-contained CPython)
      tools/python/Lib/site-packages     -> all runtime dependencies (merged)

Why merge site-packages into tools/python instead of shipping a venv:
the venv's python.exe in the official payload is a forwarder that resolves a
relative `home` against the process cwd, so any spawn from another directory
dies with "did not find executable at '../tools/python\\python.exe'". A plain
interpreter with its own site-packages has no such dependency.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path("D:/work/worksapce/Iris Fulcrum")
SRC = BASE / "hermes-agent-main"
PYBASE = BASE / ".tmp/py314/cpython-3.14.7-windows-x86_64-none"
SITE = (
    BASE
    / "dist-packages/staging3/Iris Fulcrum Agent/resources/agent-payload/venv/Lib/site-packages"
)
OUT = BASE / "iris-brand/bundle/hermes-home/hermes-agent"

EXCLUDE = {
    "node_modules", ".git", "tests", "tests-js", "evals", "website",
    "docs", ".github", "nix", "docker", "apps", "ui-tui", "web",
    "contributors", "__pycache__", ".pytest_cache", ".venv", ".cache",
}

SITECUSTOMIZE = '''"""Iris Fulcrum portable agent: make the bundled repo importable from any cwd."""
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_repo = os.path.abspath(os.path.join(_here, "..", "..", "..", ".."))
if os.path.isfile(os.path.join(_repo, "hermes_cli", "main.py")) and _repo not in sys.path:
    sys.path.insert(0, _repo)
'''


def main() -> int:
    if not (SRC / "hermes_cli/main.py").is_file():
        print("missing source tree:", SRC, flush=True)
        return 1
    if not (PYBASE / "python.exe").is_file():
        print("missing portable python:", PYBASE, flush=True)
        return 1
    if not SITE.is_dir():
        print("missing prepared site-packages:", SITE, flush=True)
        return 1

    print("assembling ->", OUT, flush=True)
    if OUT.exists():
        shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True, exist_ok=True)

    # 1) source snapshot
    for item in SRC.iterdir():
        if item.name in EXCLUDE:
            continue
        dst = OUT / item.name
        if item.is_dir():
            shutil.copytree(
                item,
                dst,
                dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "node_modules", "*.so.*"),
            )
        elif item.is_file():
            shutil.copy2(item, dst)
    print("  source ok", flush=True)

    # 2) base interpreter -> tools/python
    tools_py = OUT / "tools" / "python"
    tools_py.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(PYBASE, tools_py, dirs_exist_ok=True)
    print("  python ok", flush=True)

    # 3) dependencies merged straight into the interpreter's site-packages
    site_dst = tools_py / "Lib" / "site-packages"
    site_dst.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SITE, site_dst, dirs_exist_ok=True)
    (site_dst / "sitecustomize.py").write_text(SITECUSTOMIZE, encoding="utf-8")
    print("  deps ok", flush=True)

    # 4) smoke test as the Electron app would launch it
    env = {**os.environ, "HERMES_HOME": str(BASE / ".tmp/hermes-home-smoke")}
    for k in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        env.pop(k, None)
    exe = tools_py / "python.exe"
    r = subprocess.run(
        [str(exe), "-m", "hermes_cli.main", "--version"],
        cwd=str(OUT), env=env, capture_output=True, text=True, timeout=180,
    )
    print("  --version rc=", r.returncode, flush=True)
    print("  ", (r.stdout or r.stderr).strip().replace("\n", " | ")[:300], flush=True)
    return 0 if r.returncode == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
