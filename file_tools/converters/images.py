"""תמונות: PNG, JPG, WEBP, BMP, GIF, TIFF, ICO (כל זוג)."""
from pathlib import Path
from typing import Any

from ..config import log
from ..deps import Image
from ..registry import CONVERTERS, Converter

IMAGE_FORMATS = {"png": "PNG", "jpg": "JPEG", "webp": "WEBP", "bmp": "BMP", "gif": "GIF", "tiff": "TIFF", "ico": "ICO"}
NO_ALPHA = {"jpg", "bmp"}  # פורמטים בלי שקיפות


def prepare_image(img: Any, fmt: str) -> Any:
    """מכין תמונה לשמירה בפורמט היעד (שקיפות, CMYK, גודל לאייקון)."""
    if img.mode == "CMYK":
        img = img.convert("RGB")
    if fmt in NO_ALPHA:
        # אין שקיפות ב-JPG/BMP. מדביקים על רקע לבן, אחרת מתקבל רקע שחור
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            rgba = img.convert("RGBA")
            background = Image.new("RGB", rgba.size, "white")
            background.paste(rgba, mask=rgba.split()[-1])
            return background
        return img.convert("RGB")
    if fmt == "ico":
        icon = img.convert("RGBA")
        icon.thumbnail((256, 256))  # הגודל המרבי של אייקון
        return icon
    return img


def image_save_args(fmt: str, quality: int) -> dict[str, int]:
    return {"quality": quality} if fmt in ("jpg", "webp") else {}


def make_image_converter(dst_fmt: str) -> Converter:
    def convert(src: Path, dst: Path, opts: dict) -> None:
        with Image.open(src) as img:
            img.load()
            prepare_image(img, dst_fmt).save(dst, IMAGE_FORMATS[dst_fmt], **image_save_args(dst_fmt, opts["quality"]))
    return convert


if Image:
    for _s in IMAGE_FORMATS:
        for _d in IMAGE_FORMATS:
            if _s != _d:
                CONVERTERS[(_s, _d)] = make_image_converter(_d)
else:
    log.warning("Pillow is not installed: image tools are disabled")
