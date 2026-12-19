"""הגדרות, קבועים ולוגים. אין כאן שום לוגיקה."""
import logging
import os
import sys
from pathlib import Path

# לוגים: stdout הוא ערוץ הפרוטוקול, ולכן הכול הולך ל-stderr.
# אסור להשתמש ב-print() רגיל בשום מקום בפרויקט.
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("file-tools")

# תיקיית השורש המותרת. השרת לא נוגע בשום דבר מחוצה לה.
ROOT = Path(os.environ.get("FILE_TOOLS_ROOT", Path.home() / "mcp_files")).expanduser().resolve()
ROOT.mkdir(parents=True, exist_ok=True)

MAX_INPUT_BYTES = 50 * 1024 * 1024   # קובץ קלט גדול מזה נדחה
MAX_LIST_ITEMS = 100                 # תקרה לכמות הפריטים ב-list_files
MAX_BATCH_ITEMS = 100                # תקרה לכמות הקבצים בהמרת תיקייה אחת
MAX_REPORT_ITEMS = 20                # כמה פרטים מחזירים מדוח של convert_folder
MAX_IMAGE_PIXELS = 100_000_000       # תקרה לגודל תמונת פלט ב-resize_image
