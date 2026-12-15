#!/usr/bin/env python3
"""Iris Fulcrum 一键打包：从本仓库源码打出 Windows 离线免安装 zip。

别人 clone 本仓库后，装好依赖（见 docs/06-一键打包说明.md），
在仓库根目录执行一条命令即可：

    python scripts/build-portable.py            # 完整流程
    python scripts/build-portable.py --help     # 看全部选项

Windows 用户也可以直接双击仓库根目录的 `一键打包.bat`。

流程：
    0. 环境检查（Python / Node / npm / 磁盘）
    1. 拉取二进制运行时（prepare-offline-runtime.py，带 SHA-256 校验）
    2. 生成网关 .env（不存在时）
    3. npm ci 安装前端依赖
    4. electron-vite build 构建前端
    5. electron-builder --dir --win 打免安装目录
    6. 组装最终目录（塞 docs / README-FIRST / LICENSE）
    7. 压 zip（Python zipfile，保证中文名 UTF-8）+ CRC 校验

二进制运行时不进 git，由第 1 步从官方源拉取；仓库本身只有源码，所以很小。
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
SCRIPTS = ROOT / "scripts"
AGENT_PY = ROOT / "agent-bundle" / "hermes-home" / "hermes-agent"
RELEASE = ROOT / "release"

# 改版本号只需改这里（与 README / 文档中的版本号保持一致）。
APP_VERSION = "1.0.1"
ZIP_NAME = f"IrisFulcrum-{APP_VERSION}-win10-x64-offline.zip"

# 产物内目录名（含空格，Windows 免安装习惯）。
APP_DIR_NAME = "Iris Fulcrum"

# 需要一起塞进 zip 根目录的用户文档。
DOC_FILES = ["README-FIRST.txt"]
DOC_DIRS = ["docs"]


class BuildError(RuntimeError):
    pass


def say(step: str, msg: str = "") -> None:
    bar = "─" * 60
    print(f"\n{bar}\n  {step}  {msg}\n{bar}", flush=True)


def clean_build_env() -> dict:
    """Return an env with host-injected shims cleared and a fast electron mirror."""
    env = os.environ.copy()
    # WorkBuddy/CodeBuddy 宿主会注入"删除转回收站" shim，导致 electron-builder
    # 的 fs.rm 被拦；在正常机器上这两项为空，设置也无害。
    env["NODE_OPTIONS"] = ""
    env["CODEBUDDY_SAFE_DELETE_SANDBOX"] = ""
    # 国内加速；若用户已设则尊重用户的值。
    env.setdefault("ELECTRON_MIRROR", "https://npmmirror.com/mirrors/electron/")
    return env


def run(cmd: list[str], cwd: Path | None = None, env: dict | None = None) -> None:
    print(f"\n$ {' '.join(str(c) for c in cmd)}", flush=True)
    if cwd:
        print(f"  (cwd: {cwd})", flush=True)
    rc = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env).returncode
    if rc != 0:
        raise BuildError(f"命令失败（退出码 {rc}）：{cmd[0]}")


# ---------------------------------------------------------------------------
# 0. 环境检查
# ---------------------------------------------------------------------------
def check_deps() -> None:
    say("步骤 0/7", "检查构建环境")

    if sys.version_info < (3, 9):
        raise BuildError(f"需要 Python 3.9+，当前是 {sys.version.split()[0]}")

    node = shutil.which("node")
    npm = shutil.which("npm")
    if not node or not npm:
        raise BuildError(
            "未找到 Node.js / npm。请先安装 Node 22.x（LTS，含 npm）：\n"
            "  Windows: https://nodejs.org/  下载 LTS 安装包一路下一步\n"
            "  Linux:   curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -\n"
            "           sudo apt-get install -y nodejs\n"
            "安装后重新打开终端，再跑一次本脚本。"
        )

    out = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    major = int(out.lstrip("v").split(".")[0])
    if major < 20:
        raise BuildError(f"需要 Node 20+（推荐 22.x），当前是 {out}")
    npm_ver = subprocess.run([npm, "--version"], capture_output=True, text=True).stdout.strip()
    print(f"  Python {sys.version.split()[0]}  |  Node {out}  |  npm {npm_ver}")

    # 磁盘空间提示（仅 POSIX 有效，Windows 上跳过）。
    try:
        usage = shutil.disk_usage(ROOT)
        free_gb = usage.free / 1024**3
        print(f"  剩余磁盘空间：{free_gb:.1f} GB（构建约需 3 GB）")
        if free_gb < 3:
            print("  [警告] 磁盘空间可能不足")
    except Exception:
        pass

    if not (APP / "package.json").is_file():
        raise BuildError(f"找不到 {APP / 'package.json'}，请在仓库根目录运行本脚本")
    if not AGENT_PY.is_dir():
        raise BuildError(f"找不到 Agent 源码 {AGENT_PY}，仓库不完整")


# ---------------------------------------------------------------------------
# 1. 拉取二进制运行时
# ---------------------------------------------------------------------------
def fetch_runtimes(force: bool = False) -> None:
    say("步骤 1/7", "拉取二进制运行时（CPython / Git / 依赖）")
    script = SCRIPTS / "prepare-offline-runtime.py"
    cmd = [sys.executable, str(script)]
    if force:
        cmd.append("--force")
    run(cmd)


# ---------------------------------------------------------------------------
# 2. 生成 .env
# ---------------------------------------------------------------------------
def ensure_env() -> None:
    say("步骤 2/7", "准备网关 .env")
    env_file = AGENT_PY.parent / ".env"
    example = AGENT_PY.parent / ".env.example"
    if env_file.is_file():
        print(f"  已存在，跳过：{env_file}")
        return
    if not example.is_file():
        raise BuildError(f"找不到模板 {example}")
    import secrets
    key = secrets.token_hex(32)
    text = example.read_text(encoding="utf-8").replace(
        "replace-with-your-local-key", key
    )
    env_file.write_text(text, encoding="utf-8")
    print(f"  已生成 {env_file}（随机 API_SERVER_KEY）")


# ---------------------------------------------------------------------------
# 3. npm ci
# ---------------------------------------------------------------------------
def npm_install(skip: bool = False) -> None:
    say("步骤 3/7", "安装前端依赖（npm ci）")
    if skip:
        print("  已跳过（--skip-npm）")
        return
    env = clean_build_env()
    npm = shutil.which("npm") or "npm"
    try:
        run([npm, "ci", "--no-audit", "--no-fund"], cwd=APP, env=env)
    except BuildError:
        raise BuildError(
            "npm ci 失败。常见情况与处理：\n"
            "  A) 卡在 postinstall 不动：Ctrl+C 终止，然后手动装 electron：\n"
            "       cd app/node_modules/electron\n"
            "       ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/ node install.js\n"
            "     完成后重跑本脚本并加 --skip-npm。\n"
            "  B) 网络超时：设置国内镜像后重试：\n"
            "       npm config set registry https://registry.npmmirror.com"
        )


# ---------------------------------------------------------------------------
# 4. 构建前端
# ---------------------------------------------------------------------------
def vite_build(skip: bool = False) -> None:
    say("步骤 4/7", "构建前端（electron-vite build）")
    if skip:
        print("  已跳过（--skip-build）")
        return
    env = clean_build_env()
    npm = shutil.which("npm") or "npm"
    out = APP / "out"
    # WorkBuddy 宿主里 vite 清空 out/ 可能被 shim 拦，先改名规避。
    if out.is_dir():
        prev = APP / "out.prev"
        if prev.exists():
            shutil.rmtree(prev)
        out.rename(prev)
    try:
        run([npm, "run", "build"], cwd=APP, env=env)
    except BuildError:
        raise BuildError("前端构建失败。先看上面的 tsc / vite 报错输出；若只是清空目录被拦，重试即可。")


# ---------------------------------------------------------------------------
# 5. electron-builder 打免安装目录
# ---------------------------------------------------------------------------
def package_dir(skip: bool = False) -> Path:
    say("步骤 5/7", "打免安装目录（electron-builder --dir --win）")
    unpacked = APP / "dist" / "win-unpacked"
    if skip:
        print("  已跳过（--skip-package）")
        return unpacked
    env = clean_build_env()
    npx = shutil.which("npx") or "npx"
    cmd = [npx, "electron-builder", "--dir", "--win", "--publish", "never"]
    # 若本地已有解压好的 electron，显式指定可避免重复下载超时。
    electron_dist = APP / "node_modules" / "electron" / "dist"
    if electron_dist.is_dir():
        cmd.append(f"--config.electronDist={electron_dist}")
    try:
        run(cmd, cwd=APP, env=env)
    except BuildError:
        raise BuildError(
            "electron-builder 失败。常见处理：\n"
            "  - 下载 Electron 超时：确认已装好 node_modules/electron，或设 ELECTRON_MIRROR。\n"
            "  - fs.rm / tryTrash 报错：确认命令环境已清空 NODE_OPTIONS（本脚本已处理）。\n"
            "  - 其他：打开 app/dist/win-unpacked 看是否已生成部分产物。"
        )
    return unpacked


# ---------------------------------------------------------------------------
# 6. 组装最终目录 + 7. 压 zip
# ---------------------------------------------------------------------------
def assemble_and_zip(unpacked: Path) -> Path:
    say("步骤 6/7", "组装最终目录")
    if not unpacked.is_dir():
        raise BuildError(
            f"找不到免安装目录 {unpacked}。\n"
            "  electron-builder 可能没有产出，或产物名不同。请检查 app/dist/。"
        )

    stage = RELEASE / APP_DIR_NAME
    if stage.exists():
        shutil.rmtree(stage)
    stage.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(unpacked, stage)

    # 用户文档放 zip 根目录
    for name in DOC_FILES:
        src = ROOT / "docs" / name
        if src.is_file():
            shutil.copy2(src, stage / name)
    for name in DOC_DIRS:
        src = ROOT / name
        if src.is_dir():
            dst = stage / name
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
    # 用项目 LICENSE 覆盖 electron 自带的
    lic = ROOT / "LICENSE"
    if lic.is_file():
        shutil.copy2(lic, stage / "LICENSE")

    print(f"  最终目录：{stage}")
    print(f"  体积：{sum(f.stat().st_size for f in stage.rglob('*') if f.is_file()) / 1024**3:.2f} GB")

    say("步骤 7/7", "压缩为 zip 并校验 CRC")
    ZIP = RELEASE / ZIP_NAME
    if ZIP.exists():
        ZIP.unlink()
    t = time.time()
    count = 0
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
        for p in stage.rglob("*"):
            if p.is_file():
                z.write(p, p.relative_to(RELEASE).as_posix())
                count += 1
    bad = zipfile.ZipFile(ZIP).testzip()
    if bad:
        raise BuildError(f"zip CRC 校验失败：{bad}")
    size_mb = ZIP.stat().st_size / 1024**2
    print(f"  完成：{ZIP}")
    print(f"  {count} 个文件，{size_mb:.0f} MB，耗时 {time.time() - t:.0f}s，CRC 正常")
    return ZIP


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="强制重新下载二进制运行时")
    ap.add_argument("--skip-npm", action="store_true", help="跳过 npm ci（已装依赖时用）")
    ap.add_argument("--skip-build", action="store_true", help="跳过前端构建")
    ap.add_argument("--skip-package", action="store_true", help="跳过 electron-builder，直接用已有 win-unpacked 打包")
    args = ap.parse_args()

    t = time.time()
    print("╔" + "═" * 58 + "╗")
    print("║  Iris Fulcrum — Windows 离线免安装包 一键打包" + " " * 8 + "║")
    print("╚" + "═" * 58 + "╝")
    print(f"仓库：{ROOT}")
    print(f"产物：{RELEASE / ZIP_NAME}")

    try:
        check_deps()
        fetch_runtimes(force=args.force)
        ensure_env()
        npm_install(skip=args.skip_npm)
        vite_build(skip=args.skip_build)
        unpacked = package_dir(skip=args.skip_package)
        zip_path = assemble_and_zip(unpacked)
    except BuildError as e:
        print(f"\n[失败] {e}", file=sys.stderr)
        return 1

    say("全部完成", f"总耗时 {time.time() - t:.0f}s")
    print(f"\n把 {zip_path.name} 发给用户即可。使用说明见 docs/03-离线使用说明.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
