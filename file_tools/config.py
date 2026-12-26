"""הגדרות, קבועים ולוגים. ההגדרות נקראות ממשתני סביבה או מקובץ .env (ראו .env.example)."""
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# לוגים: stdout הוא ערוץ הפרוטוקול, ולכן הכול הולך ל-stderr.
# אסור להשתמש ב-print() רגיל בשום מקום בשרת.
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log: logging.Logger = logging.getLogger("file-tools")

PROJECT_DIR: Path = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_DIR / ".env")  # משתנה סביבה שכבר הוגדר גובר על הקובץ


def _positive_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "")
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        value = 0.0
    if not 0 < value <= 3600:
        log.warning("%s=%r is not a number between 0 and 3600, using %s", name, raw, default)
        return default
    return value


# תיקיית השורש המותרת. השרת לא נוגע בשום דבר מחוצה לה.
ROOT: Path = Path(os.environ.get("FILE_TOOLS_ROOT") or Path.home() / "mcp_files").expanduser().resolve()
# זמן מרבי, בשניות, לקריאה אחת של כלי שמעבד קבצים
TIMEOUT_SECONDS: float = _positive_float("FILE_TOOLS_TIMEOUT", 120.0)

MAX_INPUT_BYTES: int = 50 * 1024 * 1024   # קובץ קלט גדול מזה נדחה
MAX_LIST_ITEMS: int = 100                 # תקרה לכמות הפריטים ב-list_files
MAX_BATCH_ITEMS: int = 100                # תקרה לכמות הקבצים בהמרת תיקייה אחת
MAX_REPORT_ITEMS: int = 20                # כמה פרטים מחזירים מדוח של convert_folder
MAX_IMAGE_PIXELS: int = 100_000_000       # תקרה לגודל תמונת פלט ב-resize_image
