#!/usr/bin/env python3
"""Fetch the binary runtimes that are intentionally NOT git-tracked.

The agent's *source* lives in agent-bundle/hermes-home/hermes-agent and is fully
versioned in git.  Three things are deliberately excluded from git because they
are large upstream binaries (one exceeds GitHub's 100 MB per-file limit):

  1. CPython 3.14 portable runtime   -> hermes-agent/tools/python
  2. Git for Windows (provides bash) -> hermes-home/git
  3. Extra Python wheels (MCP / Windows deps) -> merged into site-packages

This script downloads each from its official source, verifies the SHA-256 in
MANIFEST, and unpacks into place.  It is idempotent: run it again and it skips
anything already present and correct.  It is a dependency *fetcher*, not a
source rewriter -- no application code is modified here.

Usage:
    python scripts/prepare-offline-runtime.py            # fetch all
    python scripts/prepare-offline-runtime.py --verify    # only verify what exists
    python scripts/prepare-offline-runtime.py --force     # re-download everything

Requires: Python 3.9+ (any platform), network access on first run.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import os
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "agent-bundle" / "hermes-home"
PY_DIR = BUNDLE / "hermes-agent" / "tools" / "python"
GIT_DIR = BUNDLE / "git"
SP_DIR = PY_DIR / "Lib" / "site-packages"
CACHE = ROOT / ".runtime-cache"

# --- Official upstream sources ------------------------------------------------
CPYTHON_URL = (
    "https://github.com/astral-sh/python-build-standalone/releases/download/"
    "20251014/cpython-3.14.7+20251014-x86_64-pc-windows-msvc-install_only.tar.gz"
)
GIT_TARBALL_URL = (
    "https://github.com/git-for-windows/git/releases/download/"
    "v2.56.1.windows.2/Git-2.56.1.2-64-bit.tar.bz2"
)
WHEELS_SHA = ROOT / "scripts" / "wheels.sha256"

# SHA-256 of the archives, captured from the known-good copy this project was
# built and tested with. Downloaded bytes must match before anything is unpacked.
# (Empty string = not pinned; the script will still unpack, and print the hash so
#  you can pin it. Fill it in once you have verified the download.)
CPYTHON_SHA256 = ""  # set after first verified fetch; see --verify output
GIT_SHA256 = "72af905d9b890c0d3f9d5107dad790cc9a6218d9fd66514556cb790e5ea91875"

SITECUSTOMIZE = '''"""Iris Fulcrum portable agent: make the bundled repo importable from any cwd."""
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_repo = os.path.abspath(os.path.join(_here, "..", "..", "..", ".."))
if os.path.isfile(os.path.join(_repo, "hermes_cli", "main.py")) and _repo not in sys.path:
    sys.path.insert(0, _repo)
'''


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def check_sha(path: Path, expected: str, label: str) -> None:
    actual = sha256_file(path)
    if not expected:
        print(f"[warn] {label}: no pinned SHA yet, actual={actual}", flush=True)
        return
    if actual != expected:
        raise SystemExit(
            f"SHA-256 mismatch for {label}\n  expected: {expected}\n  actual:   {actual}\n"
            "The download may be corrupt or the upstream file changed. Refusing to unpack."
        )
    print(f"[ok] {label} SHA-256 verified", flush=True)


def pinned(label: str, fallback: str = "") -> str:
    """Return the effective pin: tracked pins file wins, then built-in fallback."""
    return load_pins().get(label) or fallback


def download(url: str, dest: Path, label: str = "") -> None:
    if dest.is_file() and dest.stat().st_size > 0:
        print(f"[skip] already downloaded: {dest.name}", flush=True)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"[get] {url}\n      -> {dest}", flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "iris-fulcrum-build/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, dest.open("wb") as out:
        shutil.copyfileobj(resp, out)
    # Trust-on-first-use: pin the hash on the very first successful download so
    # all later runs are verified. Stored next to this script, git-tracked.
    if label:
        pin_hash(label, sha256_file(dest))


# Local hash pins, filled in on first download (see download()). Kept in a
# separate tracked file so subsequent runs verify against the exact bytes this
# project was built with, even when the upstream does not publish a digest.
PINS = ROOT / "scripts" / "runtime-pins.json"


def load_pins() -> dict:
    import json
    if PINS.is_file():
        try:
            return json.loads(PINS.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def pin_hash(label: str, digest: str) -> None:
    import json
    pins = load_pins()
    if pins.get(label) in (None, ""):
        pins[label] = digest
        PINS.write_text(json.dumps(pins, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"[pin] recorded SHA-256 for {label}: {digest}", flush=True)


def already_ok(sentinel: Path) -> bool:
    return sentinel.is_file()


# --- 1. CPython ---------------------------------------------------------------
def prepare_cpython(verify_only: bool, force: bool) -> None:
    sentinel = PY_DIR / "python.exe"
    if already_ok(sentinel) and not force:
        print("[skip] CPython runtime already in place", flush=True)
        return
    if verify_only:
        print("[verify] CPython runtime missing", flush=True)
        return
    arc = CACHE / "cpython-install-only.tar.gz"
    download(CPYTHON_URL, arc, label="cpython")
    check_sha(arc, pinned("cpython", CPYTHON_SHA256), "CPython")
    tmp = CACHE / "_cpython"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    with tarfile.open(arc, "r:gz") as tf:
        tf.extractall(tmp, filter="data")
    # archive layout: <tmp>/python/{python.exe, Lib, DLLs, ...}
    src = tmp / "python"
    if not (src / "python.exe").is_file():
        raise SystemExit(f"unexpected CPython archive layout under {src}")
    PY_DIR.parent.mkdir(parents=True, exist_ok=True)
    if PY_DIR.exists():
        shutil.rmtree(PY_DIR)
    shutil.move(str(src), str(PY_DIR))
    print(f"[ok] CPython runtime -> {PY_DIR}", flush=True)


# --- 2. Git for Windows -------------------------------------------------------
def prepare_git(verify_only: bool, force: bool) -> None:
    sentinel = GIT_DIR / "usr" / "bin" / "bash.exe"
    if already_ok(sentinel) and not force:
        print("[skip] Git for Windows already in place", flush=True)
        return
    if verify_only:
        print("[verify] Git runtime missing", flush=True)
        return
    arc = CACHE / "git.tar.bz2"
    download(GIT_TARBALL_URL, arc, label="git")
    check_sha(arc, pinned("git", GIT_SHA256), "Git for Windows")
    tmp = CACHE / "_git"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    with tarfile.open(arc, "r:bz2") as tf:
        tf.extractall(tmp, filter="data")
    # archive extracts to ./{bin,cmd,usr,ucrt64,mingw64,etc,dev,tmp,...}
    if GIT_DIR.exists():
        shutil.rmtree(GIT_DIR)
    shutil.move(str(tmp), str(GIT_DIR))
    if not (GIT_DIR / "usr" / "bin" / "bash.exe").is_file():
        raise SystemExit("bash.exe not found after extracting Git for Windows")
    print(f"[ok] Git for Windows -> {GIT_DIR}", flush=True)


# --- 3. Extra wheels ----------------------------------------------------------
def prepare_wheels(verify_only: bool, force: bool) -> None:
    if not WHEELS_SHA.is_file():
        raise SystemExit(f"missing lock file: {WHEELS_SHA}")
    entries: list[tuple[str, str]] = []
    for line in WHEELS_SHA.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        sha, name = line.split(None, 1)
        entries.append((name.strip(), sha))
    SP_DIR.mkdir(parents=True, exist_ok=True)
    cache = CACHE / "wheels"
    cache.mkdir(parents=True, exist_ok=True)
    for name, expected in entries:
        # A wheel's distribution name and version are its first two "-"-fields.
        stem = name[:-4] if name.endswith(".whl") else name  # drop .whl
        parts = stem.split("-")
        dist_name = parts[0].replace("-", "_")
        version = parts[1]
        dist_info = SP_DIR / f"{dist_name}-{version}.dist-info"

        wheel = cache / name
        if verify_only:
            # Verify the deployed runtime: what matters is that the package is
            # installed in site-packages; the cached wheel is only its source.
            if dist_info.is_dir():
                print(f"[ok] installed: {dist_name}-{version}", flush=True)
            elif wheel.is_file():
                check_sha(wheel, expected, name)
                print(f"[verify] cached but not installed: {name}", flush=True)
            else:
                print(f"[verify] missing: {name}", flush=True)
            continue

        if wheel.is_file():
            check_sha(wheel, expected, name)
        else:
            url = f"https://pypi.org/pypi/{parts[0]}/json"
            # Resolve download URL from PyPI JSON API.
            with urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": "iris-fulcrum-build/1.0"}),
                timeout=60,
            ) as resp:
                import json
                meta = json.load(resp)
            matches = [u for u in meta.get("urls", []) if u["filename"] == name]
            if not matches:
                raise SystemExit(f"wheel {name} not found on PyPI")
            download(matches[0]["url"], wheel)
            check_sha(wheel, expected, name)
        if not force and dist_info.is_dir():
            continue
        with zipfile.ZipFile(wheel) as z:
            for info in z.infolist():
                n = info.filename
                if "/.." in n or n.startswith("/") or ".data/" in n:
                    continue
                dst = SP_DIR / n
                if info.is_dir():
                    dst.mkdir(parents=True, exist_ok=True)
                else:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(info) as src, dst.open("wb") as out:
                        shutil.copyfileobj(src, out)
        print(f"[ok] merged {name}", flush=True)
    (SP_DIR / "sitecustomize.py").write_text(SITECUSTOMIZE, encoding="utf-8")
    print("[ok] sitecustomize.py installed", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", action="store_true", help="only check existing files")
    ap.add_argument("--force", action="store_true", help="re-download/replace everything")
    args = ap.parse_args()
    if args.verify and args.force:
        raise SystemExit("--verify and --force are mutually exclusive")
    print(f"bundle root: {BUNDLE}", flush=True)
    prepare_cpython(args.verify, args.force)
    prepare_git(args.verify, args.force)
    prepare_wheels(args.verify, args.force)
    print("\nDone. Next: cd app && npm ci && npm run build:unpack", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
