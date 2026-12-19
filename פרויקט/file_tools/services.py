"""שכבת השירות: כל הלוגיקה של הכלים, בלי שום תלות ב-MCP.

אפשר לייבא את הקובץ הזה ולהריץ את הפונקציות ישירות (למשל בבדיקות), בלי להפעיל שרת.
כל פונקציה מחזירה מילון {"ok": ...} ולעולם לא זורקת חריגה: handle_error מתרגם כל חריגה לשגיאה מובנית.
"""
import fnmatch
from pathlib import Path
from typing import Optional

from pydantic import ValidationError

from . import converters  # noqa: F401  (הייבוא רושם את כל הממירים)
from .config import (
    MAX_BATCH_ITEMS, MAX_IMAGE_PIXELS, MAX_INPUT_BYTES, MAX_LIST_ITEMS, MAX_REPORT_ITEMS, ROOT, log,
)
from .converters.images import IMAGE_FORMATS, image_save_args, prepare_image
from .deps import OPTIONAL_LIBS, Image
from .errors import ToolError, fail, handle_error, ok
from .models import CompressRequest, ConvertOptions, ConvertRequest, ResizeRequest, validation_failure
from .registry import CONVERTERS, formats_from, normalize_format
from .security import prepare_output, require_file, resolve_in_root, write_via_temp

# ---------------------------------------------------------------------------
# ליבת ההמרה (משותפת ל-convert_file ול-convert_folder)
# ---------------------------------------------------------------------------
def do_convert(src: Path, target_format: str, dst: Optional[Path], opts: dict, overwrite: bool) -> dict:
    src_fmt = normalize_format(src.suffix)
    converter = CONVERTERS.get((src_fmt, target_format))  # חיפוש אחד במילון במקום שרשרת if/elif
    if converter is None:
        options = formats_from(src_fmt)
        hint = (
            f"{src_fmt} can be converted to: {', '.join(options)}"
            if options else f"No conversions available for '{src_fmt or 'files without extension'}'. Use list_formats."
        )
        return fail("UNSUPPORTED_FORMAT", hint)

    dst = dst or src.with_suffix("." + target_format)
    prepare_output(dst, target_format, overwrite, src)
    write_via_temp(dst, lambda tmp: converter(src, tmp, opts))
    log.info("converted %s -> %s", src.name, dst.name)
    return ok(output_path=str(dst), size_bytes=dst.stat().st_size, source_format=src_fmt, target_format=target_format)


# ---------------------------------------------------------------------------
# הכלים
# ---------------------------------------------------------------------------
def list_files(directory: str = ".", pattern: str = "*", limit: int = 50) -> dict:
    try:
        if not 1 <= limit <= MAX_LIST_ITEMS:
            return fail("INVALID_INPUT", f"limit must be between 1 and {MAX_LIST_ITEMS}")
        folder = resolve_in_root(directory)
        if not folder.is_dir():
            return fail("DIR_NOT_FOUND", f"No such directory under {ROOT}: {directory}")

        # fnmatch על שם הקובץ בלבד, ולא glob על נתיב, כדי שלא יהיה אפשר לברוח עם ../
        matches = sorted(
            p for p in folder.iterdir()
            if p.is_file() and fnmatch.fnmatch(p.name, pattern) and not p.name.endswith(".part")
        )
        shown = matches[:limit]  # הגבלת גודל התשובה: לא מציפים את ההקשר של המודל
        return ok(
            directory=str(folder),
            count=len(shown),
            truncated=len(matches) > limit,
            files=[
                {"name": p.name, "size_bytes": p.stat().st_size, "format": normalize_format(p.suffix)}
                for p in shown
            ],
        )
    except Exception as e:
        return handle_error("list_files", e)


def get_file_info(path: str) -> dict:
    try:
        p = resolve_in_root(path)
        if not p.is_file():
            return fail("FILE_NOT_FOUND", f"No such file under {ROOT}: {path}")
        fmt = normalize_format(p.suffix)
        info = {
            "path": str(p),
            "size_bytes": p.stat().st_size,
            "format": fmt,
            "can_convert_to": formats_from(fmt),
        }
        if Image and fmt in IMAGE_FORMATS:
            try:
                with Image.open(p) as img:  # קורא רק את הכותרת, לא את כל התמונה
                    info["width"], info["height"] = img.size
            except Exception:
                pass  # תמונה פגומה: עדיין מחזירים את שאר המידע
        return ok(**info)
    except Exception as e:
        return handle_error("get_file_info", e)


def convert_file(
    source_path: str,
    target_format: str,
    output_path: Optional[str] = None,
    overwrite: bool = False,
    quality: int = 90,
    delimiter: str = ",",
    encoding: str = "utf-8-sig",
) -> dict:
    try:
        try:
            req = ConvertRequest(
                source_path=source_path, target_format=target_format, output_path=output_path,
                overwrite=overwrite, quality=quality, delimiter=delimiter, encoding=encoding,
            )
        except ValidationError as e:
            return validation_failure(e)

        src = require_file(req.source_path)
        dst = resolve_in_root(req.output_path) if req.output_path else None
        opts = req.model_dump(include={"quality", "delimiter", "encoding"})
        return do_convert(src, req.target_format, dst, opts, req.overwrite)
    except Exception as e:
        return handle_error("convert_file", e)


def convert_folder(
    source_format: str,
    target_format: str,
    directory: str = ".",
    overwrite: bool = False,
    quality: int = 90,
    encoding: str = "utf-8-sig",
    limit: int = 50,
) -> dict:
    try:
        src_fmt = normalize_format(source_format)
        dst_fmt = normalize_format(target_format)
        if not 1 <= limit <= MAX_BATCH_ITEMS:
            return fail("INVALID_INPUT", f"limit must be between 1 and {MAX_BATCH_ITEMS}")
        try:
            opts = ConvertOptions(quality=quality, encoding=encoding).model_dump()
        except ValidationError as e:
            return validation_failure(e)
        if (src_fmt, dst_fmt) not in CONVERTERS:
            options = formats_from(src_fmt)
            hint = (
                f"{src_fmt} can be converted to: {', '.join(options)}"
                if options else f"No conversions from '{src_fmt}'. Use list_formats."
            )
            return fail("UNSUPPORTED_FORMAT", hint)

        folder = resolve_in_root(directory)
        if not folder.is_dir():
            return fail("DIR_NOT_FOUND", f"No such directory under {ROOT}: {directory}")

        files = sorted(p for p in folder.iterdir() if p.is_file() and normalize_format(p.suffix) == src_fmt)
        batch = files[:limit]
        converted = 0
        skipped: list[dict] = []
        failed: list[dict] = []
        for p in batch:
            try:
                if p.stat().st_size > MAX_INPUT_BYTES:
                    raise ToolError("FILE_TOO_LARGE", "too large")
                result = do_convert(p, dst_fmt, None, opts, overwrite)
            except Exception as e:
                result = handle_error("convert_folder", e)
            if result["ok"]:
                converted += 1
            elif result["code"] == "FILE_EXISTS":
                skipped.append({"name": p.name, "reason": "output exists"})
            else:
                failed.append({"name": p.name, "code": result["code"]})
        return ok(
            directory=str(folder),
            matched=len(files),
            processed=len(batch),
            converted=converted,
            skipped=skipped[:MAX_REPORT_ITEMS],
            skipped_count=len(skipped),
            failed=failed[:MAX_REPORT_ITEMS],
            failed_count=len(failed),
            truncated=len(files) > limit,
        )
    except Exception as e:
        return handle_error("convert_folder", e)


def resize_image(
    source_path: str,
    width: Optional[int] = None,
    height: Optional[int] = None,
    output_path: Optional[str] = None,
    overwrite: bool = False,
    quality: int = 90,
) -> dict:
    try:
        if Image is None:
            return fail("MISSING_DEPENDENCY", "Image tools need Pillow: pip install Pillow")
        try:
            req = ResizeRequest(
                source_path=source_path, width=width, height=height,
                output_path=output_path, overwrite=overwrite, quality=quality,
            )
        except ValidationError as e:
            return validation_failure(e)
        if req.width is None and req.height is None:
            return fail("INVALID_INPUT", "Give width, height, or both")

        src = require_file(req.source_path)
        src_fmt = normalize_format(src.suffix)
        if src_fmt not in IMAGE_FORMATS:
            return fail("UNSUPPORTED_FORMAT", f"Not an image format. Supported: {', '.join(IMAGE_FORMATS)}")

        with Image.open(src) as img:
            img.load()
            ow, oh = img.size
            # יחס קנה מידה אחד לשני הצירים כדי לשמור על יחס הגובה-רוחב
            scales = []
            if req.width:
                scales.append(req.width / ow)
            if req.height:
                scales.append(req.height / oh)
            scale = min(scales)
            nw, nh = max(1, round(ow * scale)), max(1, round(oh * scale))
            if nw * nh > MAX_IMAGE_PIXELS:
                return fail("IMAGE_TOO_LARGE", f"Result would exceed {MAX_IMAGE_PIXELS:,} pixels")

            dst = (
                resolve_in_root(req.output_path) if req.output_path
                else src.with_name(f"{src.stem}_{nw}x{nh}{src.suffix}")
            )
            out_fmt = normalize_format(dst.suffix)
            if out_fmt not in IMAGE_FORMATS:
                return fail("UNSUPPORTED_FORMAT", f"Output must be an image. Supported: {', '.join(IMAGE_FORMATS)}")
            prepare_output(dst, None, req.overwrite, src)

            resized = img.resize((nw, nh), Image.LANCZOS)
            out = prepare_image(resized, out_fmt)
            write_via_temp(
                dst, lambda tmp: out.save(tmp, IMAGE_FORMATS[out_fmt], **image_save_args(out_fmt, req.quality))
            )

        log.info("resized %s -> %s (%dx%d)", src.name, dst.name, nw, nh)
        return ok(
            output_path=str(dst), size_bytes=dst.stat().st_size,
            original={"width": ow, "height": oh}, new={"width": nw, "height": nh},
        )
    except Exception as e:
        return handle_error("resize_image", e)


def compress_image(
    source_path: str,
    quality: int = 70,
    output_path: Optional[str] = None,
    overwrite: bool = False,
) -> dict:
    try:
        if Image is None:
            return fail("MISSING_DEPENDENCY", "Image tools need Pillow: pip install Pillow")
        try:
            req = CompressRequest(source_path=source_path, quality=quality, output_path=output_path, overwrite=overwrite)
        except ValidationError as e:
            return validation_failure(e)

        src = require_file(req.source_path)
        fmt = normalize_format(src.suffix)
        if fmt not in ("jpg", "webp", "png"):
            return fail("UNSUPPORTED_FORMAT", "Compression supports jpg, webp and png. Use convert_file to change format first")

        dst = (
            resolve_in_root(req.output_path) if req.output_path
            else src.with_name(f"{src.stem}_compressed{src.suffix}")
        )
        prepare_output(dst, fmt, req.overwrite, src)

        extra = {"optimize": True} if fmt == "png" else {"quality": req.quality, "optimize": fmt == "jpg"}
        with Image.open(src) as img:
            img.load()
            write_via_temp(dst, lambda tmp: prepare_image(img, fmt).save(tmp, IMAGE_FORMATS[fmt], **extra))

        before, after = src.stat().st_size, dst.stat().st_size
        log.info("compressed %s: %d -> %d bytes", src.name, before, after)
        return ok(
            output_path=str(dst), original_bytes=before, new_bytes=after,
            saved_percent=round((1 - after / before) * 100, 1) if before else 0.0,
        )
    except Exception as e:
        return handle_error("compress_image", e)


def list_formats() -> dict:
    grouped: dict[str, list[str]] = {}
    for (s, d) in sorted(CONVERTERS):
        grouped.setdefault(s, []).append(d)
    missing = {name: f"pip install {pkg}" for name, (pkg, mod) in OPTIONAL_LIBS.items() if mod is None}
    return ok(conversions=grouped, missing_optional=missing)
