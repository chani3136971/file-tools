"""תשובות אחידות ושגיאות מובנות.

הצלחה: {"ok": True, ...}   כישלון: {"ok": False, "code": "...", "hint": "..."}
ה-code מיועד לקוד, וה-hint מיועד למודל: הוא אומר לו מה לתקן.
"""
from .config import log
from .deps import Image


def ok(**data) -> dict:
    return {"ok": True, **data}


def fail(code: str, hint: str) -> dict:
    return {"ok": False, "code": code, "hint": hint}


class ToolError(Exception):
    """חריגה פנימית שמתורגמת לתשובת fail() בקצה של כל כלי."""

    def __init__(self, code: str, hint: str):
        super().__init__(code)
        self.code = code
        self.hint = hint


def handle_error(tool: str, e: Exception) -> dict:
    """נקודה אחת שמתרגמת כל חריגה לתשובה מובנית. כך אף כלי לא זורק חריגה גולמית."""
    if isinstance(e, ToolError):
        return fail(e.code, e.hint)
    if isinstance(e, UnicodeDecodeError):
        return fail("BAD_ENCODING", "Could not decode the file. Try encoding='cp1255' or 'utf-8'")
    if Image is not None and isinstance(e, Image.DecompressionBombError):
        return fail("IMAGE_TOO_LARGE", "The image has too many pixels to process safely")
    if Image is not None and isinstance(e, Image.UnidentifiedImageError):
        return fail("CORRUPT_FILE", "The file is not a valid image (wrong extension or damaged file)")
    if isinstance(e, OSError):
        # כולל קובץ נעול וחוסר הרשאות
        log.warning("%s: %s: %s", tool, type(e).__name__, e)
        return fail("IO_ERROR", f"{type(e).__name__}: could not read or write the file")
    log.exception("%s failed", tool)
    return fail("INTERNAL_ERROR", "Unexpected error, see server log (stderr)")
