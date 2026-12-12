#!/usr/bin/env python3
"""Iris Fulcrum — 社区版 Hermes Desktop 精确品牌改名脚本.

只改用户可见的显示文案，绝不动内部标识符/API/IPC/存储key/环境变量/包名。
采用逐文件精确字符串替换，任何一处 old 找不到就报错退出（fail-closed）。
"""
import sys
from pathlib import Path

ROOT = Path(r"D:\work\worksapce\Iris Fulcrum\hermes-community")

# (相对路径, [(old, new), ...])
EDITS = {
    # ---- 窗口/文档标题（显示名 fallback）----
    "src/renderer/index.html": [
        ("<title>Hermes One</title>", "<title>Iris Fulcrum</title>"),
    ],
    "src/renderer/src/main.tsx": [
        ('appName || "Hermes One"', 'appName || "Iris Fulcrum"'),
    ],
    "src/main/app/start.ts": [
        ('|| "Hermes One";', '|| "Iris Fulcrum";'),
    ],
    "src/main/ipc/register.ts": [
        ('|| "Hermes One";', '|| "Iris Fulcrum";'),
    ],
    # ---- 欢迎页 eyebrow / 启动屏 alt ----
    "src/renderer/src/screens/Welcome/Welcome.tsx": [
        ('eyebrow="HERMES ONE"', 'eyebrow="IRIS FULCRUM"'),
    ],
    "src/renderer/src/screens/SplashScreen/SplashScreen.tsx": [
        ('alt="Hermes One"', 'alt="Iris Fulcrum"'),
    ],
    # ---- 空对话 aria-label / 输入区 tab 标题 ----
    "src/renderer/src/screens/Chat/ChatEmptyState.tsx": [
        ('aria-label="Hermes"', 'aria-label="Iris Fulcrum"'),
    ],
    "src/renderer/src/screens/Chat/ChatInput.tsx": [
        ('return "Hermes Agent";', 'return "Iris Fulcrum";'),
    ],
    # ---- 应用菜单（GitHub 链接文案；URL 保持不变）----
    "src/main/app/menu.ts": [
        ('label: "Hermes Agent on GitHub"', 'label: "Iris Fulcrum on GitHub"'),
    ],
    # ---- i18n locale 值（只改 value，不动 key）----
    "src/shared/i18n/locales/en/common.ts": [
        ('appName: "Hermes One"', 'appName: "Iris Fulcrum"'),
    ],
    "src/shared/i18n/locales/en/welcome.ts": [
        ('title: "Welcome to Hermes One"', 'title: "Welcome to Iris Fulcrum"'),
    ],
}

# 非英文 locale 的 appName 值：把 "Hermes One" -> "Iris Fulcrum"，
# 仅作用于 appName 这一行的值。
I18N_DIRS = sorted((ROOT / "src/shared/i18n/locales").glob("*"))
APPNAME_LINE = 'appName: "Hermes One"'

errors = []
changed = []

for rel, pairs in EDITS.items():
    p = ROOT / rel
    if not p.exists():
        errors.append(f"MISSING FILE: {rel}")
        continue
    text = p.read_text(encoding="utf-8")
    orig = text
    for old, new in pairs:
        if old not in text:
            errors.append(f"NOT FOUND in {rel}: {old!r}")
            continue
        text = text.replace(old, new)
    if text != orig:
        p.write_text(text, encoding="utf-8")
        changed.append(rel)

# 其他语言 common.ts 的 appName
for d in I18N_DIRS:
    if not d.is_dir():
        continue
    common = d / "common.ts"
    if not common.exists():
        continue
    text = common.read_text(encoding="utf-8")
    if APPNAME_LINE in text:
        text = text.replace(APPNAME_LINE, 'appName: "Iris Fulcrum"')
        common.write_text(text, encoding="utf-8")
        changed.append(str(common.relative_to(ROOT)))

print("CHANGED FILES:", len(changed))
for c in changed:
    print("  ", c)
if errors:
    print("ERRORS:")
    for e in errors:
        print("  ", e)
    sys.exit(1)
print("OK")
