"""更换网站背景图：由一张原图生成电脑版、手机版和分享图。

在项目根目录运行（JPG、PNG、WebP 都可以）：

    backend/.venv/Scripts/python.exe tools/set_background.py 新图片的路径

不写路径时，用 frontend/public/home-bg-together.jpg 重新生成。
"""

import sys
from pathlib import Path

from PIL import Image, ImageOps

PUBLIC = Path(__file__).resolve().parents[1] / "frontend" / "public"
SOURCE = PUBLIC / "home-bg-together.jpg"
MAX_WIDTH = 2560
# 竖屏只看得到画面中间一条，单独裁出来：清晰度不变，体积小很多。
# 比例要和 SiteLayout.vue、index.html 里的 max-aspect-ratio 一致。
PHONE_RATIO = 3 / 4
SHARE_SIZE = (1200, 630)


def main() -> None:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE
    image = ImageOps.exif_transpose(Image.open(source)).convert("RGB")
    if image.width > MAX_WIDTH:
        size = (MAX_WIDTH, round(image.height * MAX_WIDTH / image.width))
        image = image.resize(size, Image.Resampling.LANCZOS)
    phone_width = min(image.width, round(image.height * PHONE_RATIO))
    left = (image.width - phone_width) // 2
    phone = image.crop((left, 0, left + phone_width, image.height))

    if source.resolve() != SOURCE.resolve():
        image.save(SOURCE, quality=88, optimize=True, progressive=True)
    image.save(PUBLIC / "home-bg.webp", quality=84, method=6)
    phone.save(PUBLIC / "home-bg-phone.webp", quality=84, method=6)
    ImageOps.fit(image, SHARE_SIZE, Image.Resampling.LANCZOS).save(
        PUBLIC / "og-image.jpg", quality=86, optimize=True, progressive=True
    )
    for name in ("home-bg.webp", "home-bg-phone.webp", "og-image.jpg"):
        path = PUBLIC / name
        with Image.open(path) as saved:
            print(f"{name}: {saved.width}x{saved.height}, {path.stat().st_size // 1024} KB")
    print("完成。刷新网页即可看到（浏览器有缓存时按 Ctrl+F5）。")


if __name__ == "__main__":
    main()
