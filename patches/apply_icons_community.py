#!/usr/bin/env python3
"""Iris Fulcrum — 社区版图标替换 + 启动动画视频生成.

把用户上传图标的全套资产覆盖进社区版源码树，并生成新的启动视频
（徽章淡入 + 轻微放大 0.72->1.0）。所有替换保持原文件格式/尺寸，
不改变任何代码引用路径。
"""
import base64
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ASSETS = Path(r"D:\work\worksapce\Iris Fulcrum\iris-brand\assets")
ROOT = Path(r"D:\work\worksapce\Iris Fulcrum\hermes-community")
FFMPEG = Path(r"C:\Users\特朗普一拍大腿激动的说\AppData\Roaming\Python\Python313\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe")
MASTER = ASSETS / "icon-master-1024.png"

report = []

# 1) 主图标集（electron-builder + 窗口）
copies = [
    (ASSETS / "icon.ico", ROOT / "build/icon.ico"),
    (ASSETS / "icon.png", ROOT / "build/icon.png"),
    (ASSETS / "icon.icns", ROOT / "build/icon.icns"),
    (ASSETS / "icon-512.png", ROOT / "resources/icon.png"),
]
for src, dst in copies:
    if not src.exists():
        raise SystemExit(f"missing asset {src}")
    shutil.copy2(src, dst)
    report.append(f"copied {src.name} -> {dst.relative_to(ROOT)}")

# 2) 渲染层头像 iconv2.png（1080x1080 方形，透明底）
img = Image.open(MASTER).convert("RGBA")
target = Image.new("RGBA", (1080, 1080), (0, 0, 0, 0))
scale = min(1080 / img.width, 1080 / img.height)
newsize = (round(img.width * scale), round(img.height * scale))
resized = img.resize(newsize, Image.LANCZOS)
target.paste(resized, ((1080 - newsize[0]) // 2, (1080 - newsize[1]) // 2), resized)
target.save(ROOT / "src/renderer/src/assets/iconv2.png", "PNG")
report.append("regenerated iconv2.png (1080x1080)")

# 3) SVG logos：把 PNG 内嵌为 base64，保留原 viewBox 尺寸，居中缩放
def png_data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


# 生成正方形 SVG（viewBox 按原图比例，内容居中）
def make_svg(viewbox_w, viewbox_h, png_path, out_path):
    uri = png_data_uri(png_path)
    # 缩放到 viewBox，保持比例居中
    ratio = min(viewbox_w / 1024, viewbox_h / 1024)
    w = 1024 * ratio
    h = 1024 * ratio
    x = (viewbox_w - w) / 2
    y = (viewbox_h - h) / 2
    svg = (
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
        f'<svg width="100%" height="100%" viewBox="0 0 {viewbox_w} {viewbox_h}" '
        'version="1.1" xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" xml:space="preserve">\n'
        f'  <image x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
        f'xlink:href="{uri}" />\n'
        '</svg>\n'
    )
    out_path.write_text(svg, encoding="utf-8")


# hermes-icon.svg 原 viewBox 1033x846（品牌图标，用于模型 brand 圆角小图）
make_svg(1033, 846, MASTER, ROOT / "src/renderer/src/assets/hermes-icon.svg")
report.append("rewrote hermes-icon.svg (embedded new icon)")

# hermes-one.svg 原 viewBox 711x131（启动屏 splash-logo 宽幅文字logo）→ 换成方形徽章
# 因为启动屏 CSS 里 splash-logo width:600px max-width:60%，用方形徽章更合适
make_svg(711, 711, MASTER, ROOT / "src/renderer/src/assets/hermes-one.svg")
report.append("rewrote hermes-one.svg (square badge, viewBox 711x711)")

# 4) 启动视频 startvid.mp4：1024x1024 徽章淡入+轻微放大，3 秒 30fps
TMP = Path(tempfile.mkdtemp(prefix="iris_splash_"))
frames_dir = TMP / "frames"
frames_dir.mkdir()
NFRAMES = 90
fps = 30
base = Image.open(MASTER).convert("RGBA")
CANVAS = 1024
for i in range(NFRAMES):
    t = i / (NFRAMES - 1)
    # ease-out cubic
    ease = 1 - (1 - t) ** 3
    scale = 0.72 + 0.28 * ease
    opacity = min(1.0, t / 0.45)  # 前 45% 时间淡入
    size = max(1, round(CANVAS * scale))
    layer = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    im = base.resize((size, size), Image.LANCZOS)
    off = (CANVAS - size) // 2
    layer.paste(im, (off, off), im)
    # 应用透明度
    if opacity < 1.0:
        r, g, b, a = layer.split()
        a = a.point(lambda v: int(v * opacity))
        layer = Image.merge("RGBA", (r, g, b, a))
    # 黑底合成
    bg = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 255))
    bg.alpha_composite(layer)
    bg.convert("RGB").save(frames_dir / f"f{i:04d}.png", "PNG")

cmd = [
    str(FFMPEG), "-y",
    "-framerate", str(fps),
    "-i", str(frames_dir / "f%04d.png"),
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-crf", "20",
    "-movflags", "+faststart",
    str(ROOT / "src/renderer/src/assets/startvid.mp4"),
]
res = subprocess.run(cmd, capture_output=True, text=True)
if res.returncode != 0:
    raise SystemExit("ffmpeg failed:\n" + res.stderr[-2000:])
report.append("generated startvid.mp4 (90 frames, fade+scale, 1024x1024)")

shutil.rmtree(TMP, ignore_errors=True)

print("=== ICON REPLACEMENT REPORT ===")
for r in report:
    print("  " + r)
print("OK")
