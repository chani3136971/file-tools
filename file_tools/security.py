"""אבטחת נתיבים, כתיבה בטוחה ובדיקות קלט/פלט משותפות."""
import os
import uuid
from pathlib import Path
from typing import Callable, Optional

from .config import MAX_INPUT_BYTES, ROOT
from .errors import ErrorCode, ToolError
from .registry import normalize_format

JOB_ID_ENV = "FILE_TOOLS_JOB_ID"  # מזהה שה-runner נותן לכל עבודה, כדי לנקות אחריה אם נעצרה


def resolve_in_root(raw: str) -> Path:
    """מנרמל נתיב (פירוק .. וקישורים) ובודק שהוא בתוך ROOT."""
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = ROOT / p  # נתיב יחסי נחשב יחסית ל-ROOT
    p = p.resolve()
    if not p.is_relative_to(ROOT):
        raise ToolError(ErrorCode.OUTSIDE_ROOT, f"Path must be inside {ROOT}")
    return p


def write_via_temp(dst: Path, writer: Callable[[Path], None]) -> None:
    """כותב לקובץ זמני ורק בהצלחה מחליף את היעד.
    המשמעות: המרה שנכשלה באמצע לא משאירה קובץ חצי-כתוב ולא הורסת קובץ קיים."""
    tmp = dst.with_name(f"{dst.name}.{os.environ.get(JOB_ID_ENV) or uuid.uuid4().hex}.part")
    try:
        writer(tmp)
        tmp.replace(dst)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def require_file(raw: str) -> Path:
    p = resolve_in_root(raw)
    if not p.is_file():
        raise ToolError(ErrorCode.FILE_NOT_FOUND, f"No such file under {ROOT}: {raw}")
    if p.stat().st_size > MAX_INPUT_BYTES:
        raise ToolError(ErrorCode.FILE_TOO_LARGE, f"Max input size is {MAX_INPUT_BYTES // (1024 * 1024)} MB")
    return p


def prepare_output(dst: Path, expected_format: Optional[str], overwrite: bool, src: Path) -> None:
    """בדיקות משותפות לנתיב פלט: תיקייה קיימת, סיומת נכונה, בלי דריסה בטעות."""
    if not dst.parent.is_dir():
        raise ToolError(ErrorCode.DIR_NOT_FOUND, f"Output folder does not exist: {dst.parent}")
    if dst == src:
        raise ToolError(ErrorCode.INVALID_INPUT, "Output path must differ from source path")
    if expected_format and normalize_format(dst.suffix) != expected_format:
        raise ToolError(ErrorCode.INVALID_INPUT, f"Output path must end with .{expected_format}")
    if dst.exists() and not overwrite:
        raise ToolError(ErrorCode.FILE_EXISTS, f"{dst.name} already exists. Pass overwrite=true or choose another output_path")
