"""file-tools: שרת MCP להמרת קבצים.

הקובץ הזה הוא שכבת הכלים בלבד: הגדרת השרת וה-description של כל כלי (מה שהמודל קורא).
כל הלוגיקה נמצאת בחבילה file_tools (ראו services.py), והכלים כאן רק קוראים לה.

הרצה:  python main.py   (stdio, בדרך כלל ה-Host מריץ אותו בשבילנו)
בדיקה: mcp dev main.py
"""
from functools import partial
from typing import Any, Callable, Optional

from anyio import to_thread
from mcp.server.fastmcp import FastMCP

from file_tools import services as svc
from file_tools.config import MAX_BATCH_ITEMS, MAX_LIST_ITEMS, ROOT, log
from file_tools.registry import CONVERTERS
from file_tools.runner import run_isolated

mcp = FastMCP(
    "file-tools",
    instructions=(
        "This server works on files that already exist on the user's own computer, "
        "inside one allowed folder. When the user names a file (e.g. 'logo.png') or asks to "
        "convert, resize, compress, list or inspect files, use these tools. "
        "Do not ask the user to upload the file. "
        "Every tool returns {ok: true, ...} on success, or {ok: false, code, message, hint} on failure: "
        "follow the hint to recover."
    ),
)


async def _in_thread(func: Callable[..., dict[str, Any]], *args: Any) -> dict[str, Any]:
    """מריץ פונקציה חוסמת ב-thread, כדי שהשרת ימשיך לענות לבקשות אחרות בזמן ההמתנה."""
    return await to_thread.run_sync(partial(func, *args))


# הדקורטור @mcp.tool הופך פונקציה רגילה לכלי:
#   שם הפונקציה -> name, ה-description -> מה שהמודל קורא,
#   type hints -> inputSchema, ערך ברירת מחדל -> אופציונלי.
@mcp.tool(
    description=(
        "List the files in a folder on the user's computer (inside the allowed root). "
        "Use when: the user asks what files they have, or you need to check that a file exists before converting it. "
        "Params: directory (default '.', relative to root), pattern (glob on file names, default '*'), "
        f"limit (1-{MAX_LIST_ITEMS}, default 50). "
        "Returns: {ok, directory, count, truncated, files: [{name, size_bytes, format}]}. "
        "Errors: OUTSIDE_ROOT, DIR_NOT_FOUND, INVALID_INPUT."
    )
)
async def list_files(directory: str = ".", pattern: str = "*", limit: int = 50) -> dict[str, Any]:
    return await _in_thread(svc.list_files, directory, pattern, limit)


@mcp.tool(
    description=(
        "Get details about one file on the user's computer: size, detected format, the formats it can be converted to, "
        "and pixel dimensions for images. "
        "Use when: the user asks about a named file, or you need to know whether it can be converted and to what. "
        "Params: path (relative to root or absolute inside root). "
        "Returns: {ok, path, size_bytes, format, can_convert_to: [formats], width?, height?}. "
        "Errors: OUTSIDE_ROOT, FILE_NOT_FOUND, INVALID_INPUT."
    )
)
async def get_file_info(path: str) -> dict[str, Any]:
    return await _in_thread(svc.get_file_info, path)


@mcp.tool(
    description=(
        "Convert a file that is stored on the user's computer (in the allowed folder) to another format "
        "and save the result as a new file next to it. "
        "Use when: the user asks to convert or change the type of a file by name (e.g. 'convert logo.png to jpg', "
        "'turn students.csv into json'), even if no file is attached to the chat. "
        "Do not use to edit file content, resize or compress images (use resize_image / compress_image), "
        "or to convert many files (use convert_folder). "
        "Params: source_path; target_format (e.g. 'jpg'); output_path (optional, default: same name "
        "with new extension next to the source, must end with the target extension); overwrite (default false); "
        "quality (1-100, jpg/webp only); delimiter (CSV only, default ','); "
        "encoding (input text/CSV/JSON, default 'utf-8-sig', use 'cp1255' for old Hebrew files). "
        "Returns: {ok, output_path, size_bytes, source_format, target_format}. Never returns file contents. "
        "Errors: OUTSIDE_ROOT, FILE_NOT_FOUND, FILE_TOO_LARGE, UNSUPPORTED_FORMAT, FILE_EXISTS, DIR_NOT_FOUND, "
        "BAD_DATA_SHAPE, INVALID_DATA, BAD_ENCODING, CORRUPT_FILE, NO_TEXT, TIMEOUT, INVALID_INPUT."
    )
)
async def convert_file(
    source_path: str,
    target_format: str,
    output_path: Optional[str] = None,
    overwrite: bool = False,
    quality: int = 90,
    delimiter: str = ",",
    encoding: str = "utf-8-sig",
) -> dict[str, Any]:
    return await _in_thread(run_isolated, "convert_file", {
        "source_path": source_path,
        "target_format": target_format,
        "output_path": output_path,
        "overwrite": overwrite,
        "quality": quality,
        "delimiter": delimiter,
        "encoding": encoding,
    })


@mcp.tool(
    description=(
        "Convert ALL files of one format in a folder on the user's computer to another format (batch). "
        "Use when: the user asks to convert every/all files of a type in a folder (e.g. 'convert all png files to jpg'). "
        "Do not use for a single file (use convert_file). "
        "Params: source_format (e.g. 'png'); target_format (e.g. 'jpg'); directory (default '.', not recursive); "
        "overwrite (default false: existing outputs are skipped and reported); quality (1-100); "
        "encoding (for text/CSV inputs); "
        f"limit (1-{MAX_BATCH_ITEMS}, default 50 files per call). "
        "Returns a summary: {ok, directory, matched, processed, converted, skipped: [{name, reason}], skipped_count, "
        "failed: [{name, code}], failed_count, truncated, report_truncated}. Lists are capped; file contents are never returned. "
        "Errors: OUTSIDE_ROOT, DIR_NOT_FOUND, UNSUPPORTED_FORMAT, TIMEOUT, INVALID_INPUT."
    )
)
async def convert_folder(
    source_format: str,
    target_format: str,
    directory: str = ".",
    overwrite: bool = False,
    quality: int = 90,
    encoding: str = "utf-8-sig",
    limit: int = 50,
) -> dict[str, Any]:
    return await _in_thread(run_isolated, "convert_folder", {
        "source_format": source_format,
        "target_format": target_format,
        "directory": directory,
        "overwrite": overwrite,
        "quality": quality,
        "encoding": encoding,
        "limit": limit,
    })


@mcp.tool(
    description=(
        "Resize an image on the user's computer, keeping its aspect ratio, and save it as a new file. "
        "Use when: the user asks to make an image smaller/larger or to set a width/height. "
        "Params: source_path; width and/or height in pixels (at least one; if both are given the image is scaled "
        "to fit inside that box); output_path (optional, default 'name_WxH.ext'; its extension also selects the "
        "output image format); overwrite (default false); quality (1-100, jpg/webp). "
        "Returns: {ok, output_path, size_bytes, original: {width, height}, new: {width, height}}. "
        "Errors: OUTSIDE_ROOT, FILE_NOT_FOUND, UNSUPPORTED_FORMAT, FILE_EXISTS, IMAGE_TOO_LARGE, "
        "MISSING_DEPENDENCY, TIMEOUT, INVALID_INPUT."
    )
)
async def resize_image(
    source_path: str,
    width: Optional[int] = None,
    height: Optional[int] = None,
    output_path: Optional[str] = None,
    overwrite: bool = False,
    quality: int = 90,
) -> dict[str, Any]:
    return await _in_thread(run_isolated, "resize_image", {
        "source_path": source_path,
        "width": width,
        "height": height,
        "output_path": output_path,
        "overwrite": overwrite,
        "quality": quality,
    })


@mcp.tool(
    description=(
        "Reduce the file size of an image (jpg, webp or png) on the user's computer and save it as a new file. "
        "Use when: the user asks to compress, shrink the file size, or optimize an image without changing its dimensions. "
        "Params: source_path; quality (1-100, default 70; affects jpg/webp only, png is optimized losslessly); "
        "output_path (optional, default 'name_compressed.ext'); overwrite (default false). "
        "Returns: {ok, output_path, original_bytes, new_bytes, saved_percent}. "
        "Errors: OUTSIDE_ROOT, FILE_NOT_FOUND, UNSUPPORTED_FORMAT, FILE_EXISTS, MISSING_DEPENDENCY, TIMEOUT, INVALID_INPUT."
    )
)
async def compress_image(
    source_path: str,
    quality: int = 70,
    output_path: Optional[str] = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    return await _in_thread(run_isolated, "compress_image", {
        "source_path": source_path,
        "quality": quality,
        "output_path": output_path,
        "overwrite": overwrite,
    })


@mcp.tool(
    description=(
        "List every supported conversion, and which optional libraries are missing. "
        "Use when: the user asks what the server can convert, or before choosing a target format. "
        "No params. Returns: {ok, conversions: {source_format: [target_formats]}, missing_optional: {feature: install_command}}."
    )
)
async def list_formats() -> dict[str, Any]:
    return await _in_thread(svc.list_formats)


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    log.info("file-tools starting, root=%s, conversions=%d", ROOT, len(CONVERTERS))
    mcp.run()  # stdio כברירת מחדל


if __name__ == "__main__":
    main()
