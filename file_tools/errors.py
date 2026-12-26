"""תשובות אחידות ושגיאות מובנות.

הצלחה: {"ok": True, ...}
כישלון: {"ok": False, "code": "...", "message": "...", "hint": "..."}
ה-code מיועד לקוד, ה-message מתאר מה קרה, וה-hint אומר למודל מה לתקן.
"""
import csv
import json
from enum import Enum
from typing import Any

from .config import log
from .deps import Image


class ErrorCode(str, Enum):
    """כל קודי השגיאה של השרת, במקום אחד."""

    INVALID_INPUT = "INVALID_INPUT"
    OUTSIDE_ROOT = "OUTSIDE_ROOT"
    FILE_NOT_FOUND = "FILE_NOT_FOUND"
    DIR_NOT_FOUND = "DIR_NOT_FOUND"
    FILE_EXISTS = "FILE_EXISTS"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    IMAGE_TOO_LARGE = "IMAGE_TOO_LARGE"
    UNSUPPORTED_FORMAT = "UNSUPPORTED_FORMAT"
    MISSING_DEPENDENCY = "MISSING_DEPENDENCY"
    BAD_ENCODING = "BAD_ENCODING"
    BAD_DATA_SHAPE = "BAD_DATA_SHAPE"
    INVALID_DATA = "INVALID_DATA"
    BAD_XML = "BAD_XML"
    UNSAFE_XML = "UNSAFE_XML"
    CORRUPT_FILE = "CORRUPT_FILE"
    ENCRYPTED_FILE = "ENCRYPTED_FILE"
    NO_TEXT = "NO_TEXT"
    TIMEOUT = "TIMEOUT"
    IO_ERROR = "IO_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"


MESSAGES: dict[ErrorCode, str] = {
    ErrorCode.INVALID_INPUT: "One of the parameters is invalid",
    ErrorCode.OUTSIDE_ROOT: "The path is outside the allowed folder",
    ErrorCode.FILE_NOT_FOUND: "The file was not found",
    ErrorCode.DIR_NOT_FOUND: "The folder was not found",
    ErrorCode.FILE_EXISTS: "The output file already exists",
    ErrorCode.FILE_TOO_LARGE: "The input file is too large",
    ErrorCode.IMAGE_TOO_LARGE: "The image has too many pixels",
    ErrorCode.UNSUPPORTED_FORMAT: "The format or conversion is not supported",
    ErrorCode.MISSING_DEPENDENCY: "A required library is not installed",
    ErrorCode.BAD_ENCODING: "The file could not be decoded",
    ErrorCode.BAD_DATA_SHAPE: "The data does not have a table structure",
    ErrorCode.INVALID_DATA: "The file content is not valid for its format",
    ErrorCode.BAD_XML: "The XML is not valid",
    ErrorCode.UNSAFE_XML: "The XML contains unsafe declarations",
    ErrorCode.CORRUPT_FILE: "The file is damaged or has the wrong extension",
    ErrorCode.ENCRYPTED_FILE: "The file is password protected",
    ErrorCode.NO_TEXT: "The document contains no extractable text",
    ErrorCode.TIMEOUT: "The operation took too long and was stopped",
    ErrorCode.IO_ERROR: "The file could not be read or written",
    ErrorCode.INTERNAL_ERROR: "An unexpected error occurred",
}


def ok(**data: Any) -> dict[str, Any]:
    return {"ok": True, **data}


def fail(code: ErrorCode, hint: str) -> dict[str, Any]:
    return {"ok": False, "code": code.value, "message": MESSAGES[code], "hint": hint}


class ToolError(Exception):
    """חריגה פנימית שמתורגמת לתשובת fail() בקצה של כל כלי."""

    def __init__(self, code: ErrorCode, hint: str) -> None:
        super().__init__(code.value)
        self.code = code
        self.hint = hint


def handle_error(tool: str, e: Exception) -> dict[str, Any]:
    """נקודה אחת שמתרגמת כל חריגה לתשובה מובנית. כך אף כלי לא זורק חריגה גולמית."""
    if isinstance(e, ToolError):
        return fail(e.code, e.hint)
    if isinstance(e, UnicodeError):
        return fail(ErrorCode.BAD_ENCODING, "Try encoding='cp1255' or 'utf-8'")
    if isinstance(e, (json.JSONDecodeError, csv.Error)):
        return fail(ErrorCode.INVALID_DATA, f"Fix the source file and try again: {e}")
    if Image is not None and isinstance(e, Image.DecompressionBombError):
        return fail(ErrorCode.IMAGE_TOO_LARGE, "Use a smaller source image")
    if Image is not None and isinstance(e, Image.UnidentifiedImageError):
        return fail(ErrorCode.CORRUPT_FILE, "The file is not a valid image. Check its extension")
    if isinstance(e, OSError):
        # כולל קובץ נעול וחוסר הרשאות
        log.warning("%s: %s: %s", tool, type(e).__name__, e)
        return fail(ErrorCode.IO_ERROR, f"{type(e).__name__}: check that the file is not locked and is accessible")
    log.exception("%s failed", tool)
    return fail(ErrorCode.INTERNAL_ERROR, "See the server log (stderr)")
