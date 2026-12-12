#!/usr/bin/env python3
"""Iris Fulcrum 第二轮改名 — i18n 用户可见文案（应用自身品牌）.

原则：
- "Hermes One"（应用品牌）→ "Iris Fulcrum"（所有语言、所有文案值）
- "Hermes One Desktop" → "Iris Fulcrum Desktop"
- "Hermes Agent"（Python 引擎）/ 单独 "Hermes API"/"Remote Hermes"（后端）保留不动
- 云服务专有名词 "Hermes One Inference" / "Hermes One account" 保留（是真实云服务名）

只改 locales/*/*.ts 里的字符串值，不动 key，不动任何 .ts 逻辑文件。
"""
import re
import sys
from pathlib import Path

ROOT = Path(r"D:\work\worksapce\Iris Fulcrum\hermes-community")
LOCALES = ROOT / "src/shared/i18n/locales"

# 保护：这些短语里的 "Hermes One" 是云服务，保留
PROTECT_PHRASES = [
    "Hermes One Inference",
    "Hermes One API Key",
    "Hermes One account",
    "Hermes One console",
    "Hermes One community",
]

changed = []
for f in LOCALES.rglob("*.ts"):
    text = f.read_text(encoding="utf-8")
    orig = text

    # 先替换更长的、具体的应用名
    text = text.replace("Hermes One Desktop", "Iris Fulcrum Desktop")

    # 保护云服务短语：临时占位
    holds = {}
    for i, ph in enumerate(PROTECT_PHRASES):
        token = f"__HOLD_{i}__"
        if ph in text:
            holds[token] = ph
            text = text.replace(ph, token)

    # 剩余 Hermes One -> Iris Fulcrum
    text = text.replace("Hermes One", "Iris Fulcrum")

    # 还原保护短语
    for token, ph in holds.items():
        text = text.replace(token, ph)

    if text != orig:
        f.write_text(text, encoding="utf-8")
        changed.append(str(f.relative_to(ROOT)))

print("CHANGED:", len(changed))
for c in changed:
    print("  ", c)
print("DONE")
