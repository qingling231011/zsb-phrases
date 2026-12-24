#!/usr/bin/env python3
"""从仓库根目录的 app-icon.webp.b64 生成 Android launcher icon。

用法：
    python3 tools/generate-icons.py            # 在 android/ 目录下运行，或任意目录（脚本自己找仓库根目录）

来源：30 天日历图标（泰英选定，与700词日历同系：蓝顶栏 + 白页 + 大数字 30，深蓝满幅底，主体放大撑满圆形（泰英选定预览图左边效果）），
仓库里以 base64 文本形式存在 app-icon.webp.b64
（push-files 传不了二进制，所以图标不直接以 .webp/.png 进仓库，构建时现解现转）。

生成物（构建产物，不进仓库，见 android/.gitignore）：
    app/src/main/res/mipmap-{mdpi,hdpi,xhdpi,xxhdpi,xxxhdpi}/ic_launcher.png
    app/src/main/res/mipmap-{mdpi,hdpi,xhdpi,xxhdpi,xxxhdpi}/ic_launcher_round.png
    app/src/main/res/drawable-nodpi/ic_launcher_foreground.png   # 自适应图标前景，432x432，日历图整幅铺满，可见圆内白页宽约占圆直径 84%
自适应图标壳（mipmap-anydpi-v26/ic_launcher.xml）已在仓库里，背景色见 res/values/colors.xml。

依赖：Pillow（pip install pillow），支持 webp 解码。
"""

import base64
import os
import sys
from pathlib import Path

from PIL import Image

# 仓库根目录 = android/ 的上一级
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if not (REPO_ROOT / "app-icon.webp.b64").exists() and (REPO_ROOT / "repo" / "app-icon.webp.b64").exists():
    REPO_ROOT = REPO_ROOT / "repo"
B64_PATH = REPO_ROOT / "app-icon.webp.b64"
RES_DIR = Path(__file__).resolve().parent.parent / "app" / "src" / "main" / "res"

DENSITIES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
FOREGROUND_SIZE = 432   # 自适应图标前景画布
FOREGROUND_ART = 432    # 前景图整幅铺满：自适应图标只露中心 72/108，
                        # 日历主体（源图 56% 宽）在可见圆内约占直径 84%，
                        # 撑满圆形（泰英选定预览图左边效果），蓝栏贴近圆顶


def load_icon() -> Image.Image:
    raw = base64.b64decode(B64_PATH.read_bytes())
    from io import BytesIO

    icon = Image.open(BytesIO(raw)).convert("RGBA")
    return icon


def circle_crop(img: Image.Image) -> Image.Image:
    """把一张正方形图裁成圆形（用于 ic_launcher_round）。"""
    from PIL import ImageDraw

    size = img.size[0]
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def main() -> int:
    if not B64_PATH.exists():
        print(f"找不到图标来源：{B64_PATH}", file=sys.stderr)
        return 1
    icon = load_icon()
    if icon.size[0] != icon.size[1]:
        print(f"图标不是正方形：{icon.size}，先居中裁成正方形", file=sys.stderr)
        side = min(icon.size)
        left = (icon.size[0] - side) // 2
        top = (icon.size[1] - side) // 2
        icon = icon.crop((left, top, left + side, top + side))
    print(f"图标来源：{B64_PATH}（{icon.size[0]}x{icon.size[1]} {icon.mode}）")

    # legacy/round 图标与自适应可见区同构图：取源图中心 72/108 放大，
    # 否则 vivo 等取 ic_launcher_round 的桌面上日历小一圈（v1.2 实测）
    side = icon.size[0]; m = side * 18 // 108
    zoomed = icon.crop((m, m, side - m, side - m))
    for density, size in DENSITIES.items():
        d = RES_DIR / f"mipmap-{density}"
        d.mkdir(parents=True, exist_ok=True)
        resized = zoomed.resize((size, size), Image.LANCZOS)
        resized.save(d / "ic_launcher.png")
        circle_crop(resized).save(d / "ic_launcher_round.png")
        print(f"  mipmap-{density}/ic_launcher.png + ic_launcher_round.png（{size}px）")

    # 自适应图标前景：源图整幅铺满，主体撑满可见圆
    fg_dir = RES_DIR / "drawable-nodpi"
    fg_dir.mkdir(parents=True, exist_ok=True)
    fg = Image.new("RGBA", (FOREGROUND_SIZE, FOREGROUND_SIZE), (30, 58, 138, 255))
    art = icon.resize((FOREGROUND_ART, FOREGROUND_ART), Image.LANCZOS)
    offset = (FOREGROUND_SIZE - FOREGROUND_ART) // 2
    fg.paste(art, (offset, offset), art)
    fg.save(fg_dir / "ic_launcher_foreground.png")
    print(f"  drawable-nodpi/ic_launcher_foreground.png（{FOREGROUND_SIZE}px 画布，图 {FOREGROUND_ART}px 居中）")
    print("图标生成完毕。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
