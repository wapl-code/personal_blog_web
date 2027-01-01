"""由 cloud-600.webp 生成侧栏插画：上方补一段云，让鸭子坐在菜单下面。

在项目根目录运行：

    backend/.venv/Scripts/python.exe tools/build_sidebar_art.py
"""

from pathlib import Path

from PIL import Image, ImageFilter

PUBLIC = Path(__file__).resolve().parents[1] / "frontend" / "public"
# 上方补出的高度、两段云交叠过渡的高度、成品总高。
EXTRA = 560
BLEND = 170
HEIGHT = 1500
# 原图中鸭子上方、只有云的区域。
SKY = (330, 0, 600, 330)


def main() -> None:
    art = Image.open(PUBLIC / "cloud-600.webp").convert("RGB")
    width = art.width
    sky = art.crop(SKY).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    sky = sky.resize((width, EXTRA + BLEND), Image.Resampling.LANCZOS)
    sky = sky.filter(ImageFilter.GaussianBlur(1.2))
    result = Image.new("RGB", (width, HEIGHT))
    result.paste(art, (0, EXTRA))
    fade = Image.linear_gradient("L").rotate(180).resize((width, BLEND))
    mask = Image.new("L", sky.size, 255)
    mask.paste(fade, (0, EXTRA))
    result.paste(sky, (0, 0), mask)
    target = PUBLIC / "sidebar-sky.webp"
    result.save(target, quality=82, method=6)
    print(f"{target.name}: {result.width}x{result.height}, {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
