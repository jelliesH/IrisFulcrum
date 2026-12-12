#!/usr/bin/env python3
"""Package the community build for delivery.

1. IrisFulcrum-1.0.0-win10-x64-offline.zip
   hermes-community/dist/win-unpacked  ->  "Iris Fulcrum/" inside the zip
   plus docs/ and README-FIRST.txt
2. iris-fulcrum-community-src.zip
   patched source tree (no node_modules / out / dist / caches)
"""
from __future__ import annotations

import os
import sys
import zipfile
from pathlib import Path

BASE = Path("D:/work/worksapce/Iris Fulcrum")
APP = BASE / "hermes-community/dist/win-unpacked"
DOCS = BASE / "iris-brand/docs-community"
SRC = BASE / "hermes-community"
OUT = BASE / "dist-packages"

SRC_EXCLUDE_DIRS = {
    "node_modules", "dist", "out", ".git", ".vscode", "coverage",
    ".claude", ".workbuddy", ".idea", ".cache", "__pycache__",
}
SRC_EXCLUDE_PREFIX = ("dist.prev", "out.prev")

# Inside the shipped agent home only these entries belong in the package;
# anything else (sessions, logs, state.db, gateway.lock, kanban, ...) is runtime
# state produced by launch tests and must not ship.
HOME_KEEP = {".env", "config.yaml", "hermes-agent", "skills"}
HOME_ARC = "Iris Fulcrum/resources/agent-bundle/hermes-home"


def home_allowed(arc: str) -> bool:
    prefix = HOME_ARC + "/"
    if not arc.startswith(prefix):
        return True
    first = arc[len(prefix):].split("/")[0]
    return first in HOME_KEEP


def add_tree(zf: zipfile.ZipFile, root: Path, arc_root: str, skip_pycache=True) -> int:
    n = 0
    for dirpath, dirnames, filenames in os.walk(root):
        if skip_pycache:
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        rel = Path(dirpath).relative_to(root)
        for name in filenames:
            if skip_pycache and name.endswith(".pyc"):
                continue
            full = Path(dirpath) / name
            arc = f"{arc_root}/{rel.as_posix()}/{name}" if str(rel) != "." else f"{arc_root}/{name}"
            if not home_allowed(arc):
                continue
            zf.write(full, arc)
            n += 1
    return n


def pack_app() -> Path:
    target = OUT / "IrisFulcrum-1.0.0-win10-x64-offline.zip"
    print("packing app ->", target, flush=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        n = add_tree(zf, APP, "Iris Fulcrum")
        print("  app files:", n, flush=True)
        n2 = add_tree(zf, DOCS, "Iris Fulcrum/docs")
        print("  docs files:", n2, flush=True)
    return target


def pack_src() -> Path:
    target = OUT / "iris-fulcrum-community-src.zip"
    print("packing src ->", target, flush=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for dirpath, dirnames, filenames in os.walk(SRC):
            dirnames[:] = [
                d for d in dirnames
                if d not in SRC_EXCLUDE_DIRS and not d.startswith(SRC_EXCLUDE_PREFIX)
            ]
            rel = Path(dirpath).relative_to(SRC)
            for name in filenames:
                full = Path(dirpath) / name
                arc = f"hermes-desktop-0.7.9-iris/{rel.as_posix()}/{name}" if str(rel) != "." else f"hermes-desktop-0.7.9-iris/{name}"
                try:
                    zf.write(full, arc)
                except (PermissionError, OSError) as exc:
                    print("  skip:", arc, exc, flush=True)
    return target


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if not APP.is_dir():
        print("missing app dir:", APP)
        sys.exit(1)
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "app"):
        p = pack_app()
        print("  size MB:", round(p.stat().st_size / 1e6, 1), flush=True)
    if which in ("all", "src"):
        p = pack_src()
        print("  size MB:", round(p.stat().st_size / 1e6, 1), flush=True)
    print("DONE", flush=True)
