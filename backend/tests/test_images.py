"""图片处理：去掉拍摄信息、保持方向和画质、拒绝无效文件。"""

import struct
import zlib
from io import BytesIO

import pytest
from PIL import Image, ImageChops, ImageCms, ImageStat, PngImagePlugin

from app.services.images import (
    AVATAR_SIZE,
    ImageInvalid,
    ImageTooLarge,
    avatar_needs_cleaning,
    displayed_width,
    prepare_avatar,
    prepare_upload,
    render_thumbnail,
)

SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
XMP = b"<x:xmpmeta>SECRET-XMP</x:xmpmeta>"


def picture(size=(120, 80)):
    """四角颜色不同，方向错误时能看出来。"""
    image = Image.new("RGB", size, "white")
    width, height = size
    half = (width // 2, height // 2)
    image.paste("red", (0, 0, *half))
    image.paste("green", (half[0], 0, width, half[1]))
    image.paste("blue", (0, half[1], half[0], height))
    return image


def exif_data(orientation=1):
    exif = Image.Exif()
    exif[0x0110] = "SECRET-PHONE"
    exif[0x0112] = orientation
    gps = exif.get_ifd(0x8825)
    gps[1] = "N"
    gps[2] = (31.0, 14.0, 5.0)
    return exif


def encode(image, image_format, **options):
    buffer = BytesIO()
    image.save(buffer, image_format, **options)
    return buffer.getvalue()


def opened(data):
    image = Image.open(BytesIO(data))
    image.load()
    return image


def difference(first, second):
    extrema = ImageChops.difference(first.convert("RGB"), second.convert("RGB")).getextrema()
    return max(high for _low, high in extrema)


@pytest.mark.parametrize("image_format", ["JPEG", "PNG", "WEBP"])
def test_metadata_is_removed_without_changing_pixels(image_format):
    options = {"exif": exif_data(), "icc_profile": SRGB}
    if image_format == "PNG":
        info = PngImagePlugin.PngInfo()
        info.add_text("Comment", "SECRET-TEXT")
        info.add_itxt("XML:com.adobe.xmp", XMP.decode())
        options["pnginfo"] = info
    else:
        options["xmp"] = XMP
    if image_format == "JPEG":
        options["comment"] = "SECRET-TEXT"
    original = encode(picture(), image_format, **options)
    assert b"SECRET" in original

    prepared = prepare_upload(original)
    assert b"SECRET" not in prepared.data
    before, after = opened(original), opened(prepared.data)
    assert not after.getexif()
    assert after.info["icc_profile"] == SRGB
    # 直接删除元数据块，像素必须完全一致。
    assert difference(before, after) == 0
    assert after.format == image_format
    assert prepare_upload(prepared.data) == prepared


@pytest.mark.parametrize("image_format", ["JPEG", "PNG", "WEBP"])
@pytest.mark.parametrize("orientation", range(2, 9))
def test_orientation_is_applied_to_pixels(image_format, orientation):
    options = {"exif": exif_data(orientation), "icc_profile": SRGB}
    if image_format != "PNG":
        options["quality"] = 95
    original = encode(picture(), image_format, **options)
    prepared = prepare_upload(original)

    expected = picture().transpose(
        {
            2: Image.Transpose.FLIP_LEFT_RIGHT,
            3: Image.Transpose.ROTATE_180,
            4: Image.Transpose.FLIP_TOP_BOTTOM,
            5: Image.Transpose.TRANSPOSE,
            6: Image.Transpose.ROTATE_270,
            7: Image.Transpose.TRANSVERSE,
            8: Image.Transpose.ROTATE_90,
        }[orientation]
    )
    after = opened(prepared.data)
    assert after.size == expected.size
    assert not after.getexif()
    assert after.info["icc_profile"] == SRGB
    for x in (0.25, 0.75):
        for y in (0.25, 0.75):
            point = (int(after.width * x), int(after.height * y))
            pairs = zip(
                after.convert("RGB").getpixel(point), expected.getpixel(point), strict=True
            )
            assert max(abs(a - b) for a, b in pairs) < 12
    assert prepare_upload(prepared.data) == prepared


def test_cmyk_and_progressive_jpeg_keep_their_colours():
    for options in ({"mode": "CMYK"}, {"mode": "RGB", "progressive": True}):
        image = picture().convert(options.pop("mode"))
        original = encode(image, "JPEG", quality=95, exif=exif_data(3), **options)
        after = opened(prepare_upload(original).data)
        assert after.mode == image.mode
        expected = opened(original).transpose(Image.Transpose.ROTATE_180)
        # 重新编码只会让色块边缘有细微变化，平均差异应接近 0。
        change = ImageChops.difference(after.convert("RGB"), expected.convert("RGB"))
        assert max(ImageStat.Stat(change).mean) < 2


def test_data_after_the_end_of_the_image_is_dropped():
    # 动态照片会在 JPEG 后面附带视频，其中也可能有定位。
    clean = encode(picture(), "JPEG")
    assert prepare_upload(clean + b"SECRET-VIDEO").data == clean


def test_multi_picture_jpeg_keeps_only_the_main_picture():
    data = encode(
        picture(), "MPO", save_all=True, append_images=[picture((60, 40))], exif=exif_data()
    )
    prepared = prepare_upload(data)
    assert prepared.content_type == "image/jpeg"
    assert b"SECRET" not in prepared.data
    assert opened(prepared.data).size == (120, 80)


@pytest.mark.parametrize("image_format", ["GIF", "WEBP", "PNG"])
def test_animation_keeps_all_frames(image_format):
    frames = [Image.new("RGB", (40, 30), color) for color in ("red", "blue", "green")]
    options = {} if image_format == "GIF" else {"exif": exif_data()}
    original = encode(
        frames[0], image_format, save_all=True, append_images=frames[1:], duration=80, **options
    )
    prepared = prepare_upload(original)
    assert opened(prepared.data).n_frames == 3
    assert b"SECRET" not in prepared.data


def gif_extension(label, *blocks):
    body = b"".join(bytes([len(block)]) + block for block in blocks)
    return b"\x21" + bytes([label]) + body + b"\x00"


@pytest.mark.parametrize("frame_count", [1, 3])
def test_gif_comments_and_xmp_are_removed(frame_count):
    # 每帧图案不同，会带上局部调色板。
    frames = [picture((40, 30)).rotate(90 * index) for index in range(frame_count)]
    original = encode(
        frames[0], "GIF", save_all=True, append_images=frames[1:], duration=80, loop=0
    )
    assert prepare_upload(original).data == original

    header = 13 + 3 * 2 ** ((original[10] & 7) + 1)
    assert original[10] & 0x80
    # XMP 的内容直接写在块里，结尾用一段“滑梯”保证能找到终止符。
    slide = b"\x01" + bytes(range(255, -1, -1))
    dirty = (
        original[:header]
        + gif_extension(0xFE, b"SECRET-TEXT")
        + b"\x21\xff\x0bXMP DataXMP" + XMP + slide + b"\x00"
        + original[header:]
        + b"SECRET-TRAILER"
    )
    prepared = prepare_upload(dirty)
    assert prepared.data == original
    if frame_count > 1:
        assert opened(prepared.data).info["loop"] == 0


def test_gif_without_an_end_marker_is_accepted():
    original = encode(picture(), "GIF")
    assert original.endswith(b"\x00\x3b")
    assert prepare_upload(original[:-1]).data == original
    # 连最后一块的终止符也缺失时，重复处理的结果不变。
    cut = prepare_upload(original[:-2]).data
    assert opened(cut).size == (120, 80)
    assert prepare_upload(cut).data == cut


def test_transparent_images_stay_transparent():
    image = Image.new("RGBA", (40, 40), (10, 20, 30, 0))
    after = opened(prepare_upload(encode(image, "PNG", exif=exif_data(6))).data)
    assert after.mode == "RGBA"
    assert after.getpixel((5, 5))[3] == 0

    palette = Image.new("P", (40, 40), 0)
    palette.putpalette([255, 0, 0] + [0] * 765)
    data = encode(palette, "PNG", transparency=0, exif=exif_data(6))
    assert opened(prepare_upload(data).data).convert("RGBA").getpixel((5, 5))[3] == 0


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"plain text",
        b"\xff\xd8\xffhello",
        b"GIF89a" + b"\x00" * 20,
        b"RIFF\x00\x00\x00\x00WEBP",
        encode(picture(), "JPEG")[:400],
        encode(picture(), "PNG")[:120],
        encode(picture(), "WEBP")[:80],
        b"BM" + encode(picture(), "BMP")[2:],
    ],
)
def test_broken_and_unsupported_files_are_rejected(data):
    with pytest.raises(ImageInvalid):
        prepare_upload(data)
    with pytest.raises(ImageInvalid):
        prepare_avatar(data)


def test_decompression_bomb_is_rejected_without_decoding():
    def chunk(kind, body):
        return (
            struct.pack(">I", len(body))
            + kind
            + body
            + struct.pack(">I", zlib.crc32(kind + body))
        )

    for side in (8_000, 30_000):
        header = struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0)
        bomb = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(b"\x00" * 1000))
            + chunk(b"IEND", b"")
        )
        with pytest.raises(ImageTooLarge):
            prepare_upload(bomb)
        with pytest.raises(ImageTooLarge):
            prepare_avatar(bomb)


def test_avatar_becomes_small_square_webp():
    data = encode(picture((1600, 900)), "JPEG", exif=exif_data(6), icc_profile=SRGB)
    avatar = prepare_avatar(data)
    image = opened(avatar.data)
    assert (avatar.content_type, avatar.extension) == ("image/webp", ".webp")
    assert image.size == (AVATAR_SIZE, AVATAR_SIZE)
    assert b"SECRET" not in avatar.data
    # 顺时针旋转 90 度后，原来的左下角（蓝）在左上角。
    red, _green, blue = image.convert("RGB").getpixel((100, 100))
    assert blue > 200 and red < 60
    assert avatar_needs_cleaning(data)
    assert not avatar_needs_cleaning(avatar.data)


def test_small_and_animated_avatars():
    assert opened(prepare_avatar(encode(picture((30, 20)), "PNG")).data).size == (20, 20)
    frames = [Image.new("RGB", (40, 40), color) for color in ("red", "blue")]
    animated = encode(frames[0], "GIF", save_all=True, append_images=frames[1:])
    result = opened(prepare_avatar(animated).data)
    assert not getattr(result, "is_animated", False)
    # 旧的动图头像保持原样，不会被命令改成静态图。
    assert not avatar_needs_cleaning(animated)


def test_thumbnail_uses_displayed_width_and_never_upscales(tmp_path):
    path = tmp_path / "photo.jpg"
    path.write_bytes(encode(picture((1200, 800)), "JPEG", exif=exif_data(6), icc_profile=SRGB))
    assert displayed_width(path) == 800
    small = opened(render_thumbnail(path, 400))
    assert small.size == (400, 600)
    assert small.info["icc_profile"] == SRGB
    assert not small.getexif()
    assert opened(render_thumbnail(path, 2400)).size == (800, 1200)


def test_thumbnail_of_a_very_tall_image_fits_the_format(tmp_path):
    path = tmp_path / "long.png"
    Image.new("RGB", (900, 18000), "white").save(path)
    assert opened(render_thumbnail(path, 600)).size == (600, 12000)
    width, height = opened(render_thumbnail(path, 1600)).size
    assert height == 16383
    assert 800 < width < 900


def test_thumbnail_handles_every_colour_mode(tmp_path):
    for mode in ("1", "L", "LA", "P", "RGB", "RGBA", "I;16"):
        path = tmp_path / "image.png"
        source = Image.new("L", (300, 200), 128)
        if mode == "I;16":
            source = Image.new("I;16", (300, 200), 128 * 256)
        else:
            source = source.convert(mode)
        source.save(path)
        image = opened(render_thumbnail(path, 160))
        assert image.size == (160, 107), mode
        if mode != "1":
            assert abs(image.convert("RGB").getpixel((80, 50))[0] - 128) < 8, mode
