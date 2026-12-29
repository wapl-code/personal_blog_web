"""图片校验与处理：媒体库和头像共用。

原则：
- 必须能真正解码，且像素数有上限，防止伪造文件和“解压炸弹”；
- 去掉 EXIF、XMP、注释等拍摄信息（可能含定位），保留 ICC 色彩配置；
- 能直接删除元数据块时不重新编码，画质和动图都不受影响；
  只有需要按 EXIF 方向旋转像素，或文件结构不规范时才重新编码。
"""

import re
import threading
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps
from PIL.JpegImagePlugin import get_sampling

# 覆盖手机 4800 万像素照片；解码一张大约占用 200MB 内存。
MAX_IMAGE_PIXELS = 50_000_000
AVATAR_SIZE = 512
# WebP 格式单边的上限。
_WEBP_MAX_SIDE = 16383

_FORMATS = ("JPEG", "PNG", "GIF", "WEBP")
_SIGNATURES = (
    (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", "image/png", ".png"),
    (b"GIF87a", "image/gif", ".gif"),
    (b"GIF89a", "image/gif", ".gif"),
)
_EXIF_ORIENTATION = 0x0112
_TRANSPOSE = {
    2: Image.Transpose.FLIP_LEFT_RIGHT,
    3: Image.Transpose.ROTATE_180,
    4: Image.Transpose.FLIP_TOP_BOTTOM,
    5: Image.Transpose.TRANSPOSE,
    6: Image.Transpose.ROTATE_270,
    7: Image.Transpose.TRANSVERSE,
    8: Image.Transpose.ROTATE_90,
}
# PNG 只保留影响显示的数据块，其余（eXIf、tEXt、zTXt、iTXt、tIME 等）全部去掉。
_PNG_KEEP = frozenset(
    b"IHDR PLTE IDAT IEND tRNS bKGD pHYs sBIT iCCP sRGB gAMA cHRM cICP acTL fcTL fdAT".split()
)
_WEBP_METADATA = frozenset((b"EXIF", b"XMP "))
_WEBP_METADATA_FLAGS = 0x08 | 0x04
# GIF 只保留循环播放和色彩配置这两类应用扩展，其余可能是 XMP 等信息。
_GIF_KEEP_APPLICATIONS = (b"NETSCAPE2.0", b"ANIMEXTS1.0", b"ICCRGBG1012")
# 压缩数据中的 FF00 是转义、FFD0-FFD7 是重启标记，其余才是下一个段。
_JPEG_NEXT_MARKER = re.compile(rb"\xff[^\x00\xff\xd0-\xd7]")

# 上传处理会完整解码原图，逐个进行，避免多张大图同时占满内存。
_decode_lock = threading.Lock()


class ImageInvalid(Exception):
    """不是受支持的图片，或者文件已损坏。"""


class ImageTooLarge(Exception):
    """像素数超过上限。"""


@dataclass(frozen=True)
class PreparedImage:
    data: bytes
    content_type: str
    extension: str


def detect_image_type(data: bytes) -> tuple[str, str] | None:
    for signature, content_type, extension in _SIGNATURES:
        if data.startswith(signature):
            return content_type, extension
    if len(data) >= 12 and data[0:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", ".webp"
    return None


def prepare_upload(data: bytes) -> PreparedImage:
    """校验图片并去掉拍摄信息；对处理过的结果再次调用会得到相同的内容。"""
    detected = detect_image_type(data)
    if detected is None:
        raise ImageInvalid()
    content_type, extension = detected
    with _decode_lock:
        try:
            cleaned = _clean(data, content_type)
        except (ImageInvalid, ImageTooLarge, MemoryError):
            raise
        except Exception as exc:
            # Pillow 对损坏的文件会抛出多种异常，统一视为无效图片。
            raise ImageInvalid() from exc
    return PreparedImage(cleaned, content_type, extension)


def _clean(data: bytes, content_type: str) -> bytes:
    with _open(data) as image:
        image.load()
        orientation = _orientation(image)
        if is_animated(image):
            # 重新编码会丢帧，所以动图只做无损清理。
            cleaned = _strip_metadata(data, content_type)
            if cleaned is None:
                raise ImageInvalid()
        else:
            cleaned = _strip_metadata(data, content_type) if orientation == 1 else None
            if cleaned is None:
                cleaned = _reencode(image, content_type, orientation, data)
    if cleaned != data:
        # 再解码一次，确保存下来的文件一定能打开。
        with _open(cleaned) as image:
            image.load()
    return cleaned


def prepare_avatar(data: bytes) -> PreparedImage:
    """头像统一为不超过 512px 的正方形静态 WebP；动图取第一帧。"""
    if detect_image_type(data) is None:
        raise ImageInvalid()
    with _decode_lock:
        try:
            with _open(data) as image:
                orientation = _orientation(image)
                side = min(AVATAR_SIZE, *image.size)
                # JPEG 可以按缩小后的尺寸解码，节省内存。
                image.draft(None, (side, side))
                square = ImageOps.fit(_to_rgb(image), (side, side), Image.Resampling.LANCZOS)
                output = _save_webp(_upright(square, orientation), quality=88)
        except (ImageInvalid, ImageTooLarge, MemoryError):
            raise
        except Exception as exc:
            raise ImageInvalid() from exc
    return PreparedImage(output, "image/webp", ".webp")


def avatar_needs_cleaning(data: bytes) -> bool:
    """旧头像是否需要重新生成。动图不需要，否则会变成静态图；无法识别时抛出 ImageInvalid。"""
    detected = detect_image_type(data)
    if detected is None:
        raise ImageInvalid()
    try:
        with _open(data) as image:
            image.load()
            if is_animated(image):
                return False
            oversized = max(image.size) > AVATAR_SIZE
    except (ImageTooLarge, MemoryError):
        raise
    except Exception as exc:
        raise ImageInvalid() from exc
    return oversized or _strip_metadata(data, detected[0]) != data


def displayed_width(path: Path) -> int | None:
    """旋转后的显示宽度，只读取文件头；动图返回 None，表示不能缩放。"""
    with Image.open(path, formats=_FORMATS) as image:
        if is_animated(image):
            return None
        return image.height if _orientation(image) >= 5 else image.width


def render_thumbnail(path: Path, width: int) -> bytes:
    """生成指定宽度的 WebP，不会放大；特别长的图会更窄，以符合格式的边长上限。"""
    with Image.open(path, formats=_FORMATS) as source:
        _check_pixels(source)
        orientation = _orientation(source)
        # JPEG 由 thumbnail 按缩小后的尺寸解码；其他格式先转换，避免调色板图片缩放失真。
        image = source if source.format in ("JPEG", "MPO") else _to_rgb(source)
        # 需要旋转 90 度的照片，显示宽度对应像素数据的高度。
        unlimited = min(max(image.size), _WEBP_MAX_SIDE)
        box = (unlimited, width) if orientation >= 5 else (width, unlimited)
        image.thumbnail(box, Image.Resampling.LANCZOS)
        return _save_webp(_upright(_to_rgb(image), orientation), quality=82)


def is_animated(image: Image.Image) -> bool:
    # 手机照片里附带的预览图会让 JPEG 显示为多帧（MPO），它不是动图。
    return image.format in ("PNG", "GIF", "WEBP") and bool(getattr(image, "is_animated", False))


def _open(data: bytes) -> Image.Image:
    try:
        image = Image.open(BytesIO(data), formats=_FORMATS)
    except Image.DecompressionBombError as exc:
        raise ImageTooLarge() from exc
    _check_pixels(image)
    return image


def _check_pixels(image: Image.Image) -> None:
    if image.width * image.height > MAX_IMAGE_PIXELS:
        raise ImageTooLarge()


def _orientation(image: Image.Image) -> int:
    try:
        value = image.getexif().get(_EXIF_ORIENTATION, 1)
    except Exception:
        # EXIF 损坏不影响图片本身。
        return 1
    return value if value in _TRANSPOSE else 1


def _upright(image: Image.Image, orientation: int) -> Image.Image:
    method = _TRANSPOSE.get(orientation)
    return image if method is None else image.transpose(method)


def _to_rgb(image: Image.Image) -> Image.Image:
    if image.mode in ("RGB", "RGBA"):
        return image
    # 灰度和 CMYK 的色彩配置不能用于转换后的 RGB 图片。
    keep_profile = image.mode in ("P", "PA")
    has_alpha = image.has_transparency_data
    if image.mode.startswith("I;16"):
        # 16 位灰度直接转换会全部变成白色，先缩放到 8 位。
        image = image.point(lambda value: value * (1 / 256)).convert("L")
        has_alpha = False
    converted = image.convert("RGBA" if has_alpha else "RGB")
    if not keep_profile:
        converted.info.pop("icc_profile", None)
    return converted


def _save_webp(image: Image.Image, *, quality: int) -> bytes:
    output = BytesIO()
    image.save(
        output,
        "WEBP",
        quality=quality,
        method=4,
        icc_profile=image.info.get("icc_profile"),
        exif=b"",
        xmp=b"",
    )
    return output.getvalue()


def _reencode(image: Image.Image, content_type: str, orientation: int, data: bytes) -> bytes:
    """按原格式重新编码，尽量保持原有画质。"""
    options: dict = {"icc_profile": image.info.get("icc_profile")}
    if content_type == "image/jpeg":
        file_format = "JPEG"
        # 沿用原图的量化表和采样方式，画质和体积都与原图接近。
        options |= {"qtables": image.quantization, "subsampling": get_sampling(image)}
    elif content_type == "image/webp":
        file_format = "WEBP"
        options |= {"lossless": b"VP8L" in data, "quality": 90, "method": 4}
    else:
        file_format = "PNG"
    output = BytesIO()
    _upright(image, orientation).save(output, file_format, **options)
    cleaned = _strip_metadata(output.getvalue(), content_type)
    if cleaned is None:
        raise ImageInvalid()
    return cleaned


def _strip_metadata(data: bytes, content_type: str) -> bytes | None:
    """无损去掉元数据；结构不规范时返回 None，由调用方重新编码。"""
    if content_type == "image/jpeg":
        return _strip_jpeg(data)
    if content_type == "image/png":
        return _strip_png(data)
    if content_type == "image/webp":
        return _strip_webp(data)
    return _strip_gif(data)


def _keep_jpeg_segment(marker: int, payload: bytes) -> bool:
    if marker == 0xE0:
        return payload.startswith(b"JFIF\x00")
    if marker == 0xE2:
        return payload.startswith(b"ICC_PROFILE\x00")
    if marker == 0xEE:
        # Adobe 段记录颜色转换方式，去掉会让部分图片变色。
        return payload.startswith(b"Adobe")
    # 其余 APPn 和注释段都是元数据。
    return not (0xE1 <= marker <= 0xEF or marker == 0xFE)


def _strip_jpeg(data: bytes) -> bytes | None:
    output = bytearray(data[:2])
    position = 2
    while True:
        if data[position : position + 1] != b"\xff":
            return None
        while data[position + 1 : position + 2] == b"\xff":
            position += 1
        header = data[position + 1 : position + 4]
        if header[:1] == b"\xd9":
            # 结束标记之后可能附带视频或第二张带定位的照片，一并去掉。
            return bytes(output + b"\xff\xd9")
        if len(header) < 3:
            return None
        marker = header[0]
        length = int.from_bytes(header[1:], "big")
        end = position + 2 + length
        if marker < 0xC0 or marker == 0xD8 or length < 2 or end > len(data):
            return None
        if _keep_jpeg_segment(marker, data[position + 4 : end]):
            output += data[position:end]
        position = end
        if marker == 0xDA:
            following = _JPEG_NEXT_MARKER.search(data, position)
            if following is None:
                return None
            output += data[position : following.start()]
            position = following.start()


def _strip_png(data: bytes) -> bytes | None:
    output = bytearray(data[:8])
    position = 8
    while position + 12 <= len(data):
        length = int.from_bytes(data[position : position + 4], "big")
        end = position + 12 + length
        if end > len(data):
            return None
        kind = data[position + 4 : position + 8]
        if kind in _PNG_KEEP:
            output += data[position:end]
        position = end
        if kind == b"IEND":
            return bytes(output)
    return None


def _color_table_size(flags: int) -> int:
    return 3 << ((flags & 0x07) + 1) if flags & 0x80 else 0


def _gif_sub_blocks_end(data: bytes, position: int) -> int:
    while position < len(data) and data[position]:
        position += data[position] + 1
    return position + 1


def _strip_gif(data: bytes) -> bytes:
    """去掉注释和无关的应用扩展；帧数据不变，所以动图不受影响。"""
    if len(data) < 13:
        raise ImageInvalid()
    position = 13 + _color_table_size(data[10])
    output = bytearray(data[:position])
    while position < len(data) and data[position] != 0x3B:
        start = position
        kind = data[position : position + 2]
        keep = True
        if kind[0] == 0x2C and position + 10 <= len(data):
            # 图像块：10 字节描述、可选的局部调色板、1 字节编码长度，然后是像素数据。
            table = _color_table_size(data[position + 9])
            position = _gif_sub_blocks_end(data, position + 11 + table)
        elif kind[0] == 0x21:
            application = data[position + 3 : position + 14]
            keep = kind[1:] != b"\xfe" and (
                kind[1:] != b"\xff" or application in _GIF_KEEP_APPLICATIONS
            )
            position = _gif_sub_blocks_end(data, position + 2)
        else:
            # 块之间的多余字节，浏览器同样会跳过。
            position += 1
            keep = False
        if keep:
            output += data[start:position]
    if position > len(data):
        # 最后一块不完整时不补结束标记，否则它会被当成像素数据。
        return bytes(output)
    # 结束标记之后的内容不属于图片。
    return bytes(output) + b"\x3b"


def _strip_webp(data: bytes) -> bytes | None:
    size = int.from_bytes(data[4:8], "little") + 8
    if size > len(data):
        return None
    body = bytearray()
    position = 12
    while position + 8 <= size:
        kind = data[position : position + 4]
        length = int.from_bytes(data[position + 4 : position + 8], "little")
        end = position + 8 + length
        if end > size:
            return None
        if kind not in _WEBP_METADATA:
            chunk = bytearray(data[position:end])
            if kind == b"VP8X" and length:
                chunk[8] &= ~_WEBP_METADATA_FLAGS & 0xFF
            body += chunk
            if length % 2:
                # 数据块按偶数长度对齐。
                body.append(0)
        position = end + length % 2
    if not body:
        return None
    return b"RIFF" + (len(body) + 4).to_bytes(4, "little") + b"WEBP" + bytes(body)
