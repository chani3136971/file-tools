# file-tools: שרת MCP להמרת קבצים

שרת MCP שנותן למודל לעבוד עם קבצים שכבר נמצאים במחשב, בתוך תיקייה מותרת אחת: להציג רשימת קבצים,
להמיר בין פורמטים (תמונות, טבלאות, טקסט ומסמכים), לשנות גודל תמונות ולדחוס אותן.
אין צורך להעלות קבצים לשיחה, והמקור לעולם לא נמחק.

## דמו
[צפייה בסרטון הדמו (1:22 דקות)](DEMO.mp4): המרת תיקיית תמונות, דחיסה, כמה פעולות בבקשה אחת והגנה מפני דריסת קבצים.

**דרישות:** Python 3.10 ומעלה.

## מבנה הפרויקט
```
file-tools/
├── main.py                  שכבת הכלים: FastMCP, ה-description של כל כלי, קריאה לשירות
├── pyproject.toml           פרטי החבילה, תלויות והגדרות pytest
├── requirements.txt         רשימת התלויות להתקנה
├── mcp.example.json         דוגמת חיבור ל-Host
├── .env.example             דוגמת הגדרות
├── .gitignore               קבצים שלא נכנסים ל-git
├── make_samples.py          יוצר קבצי דוגמה
├── DEMO.mp4                 סרטון הדמו
├── tests/
│   ├── conftest.py          מערכת קבצים מדומה לבדיקות
│   └── test_file_tools.py   חמש בדיקות, אחת לכל תרחיש מרכזי
└── file_tools/              כל הלוגיקה, בלי תלות ב-MCP
    ├── config.py            ROOT, timeout, מגבלות, לוגים
    ├── deps.py              ספריות אופציונליות (Pillow, PyYAML, ...)
    ├── errors.py            ErrorCode, ok / fail / ToolError / handle_error
    ├── registry.py          מילון CONVERTERS, register, normalize_format
    ├── security.py          resolve_in_root, write_via_temp, בדיקות פלט
    ├── models.py            מודלי Pydantic
    ├── services.py          הלוגיקה של כל כלי (list_files, convert_file, ...)
    ├── runner.py            הרצת כלי כבד בתהליך נפרד עם timeout
    ├── worker.py            תהליך הבן ש-runner מפעיל
    └── converters/
        ├── tables.py        CSV, TSV, JSON, XML, YAML
        ├── text.py          TXT, MD, HTML
        ├── documents.py     DOCX, PDF
        └── images.py        PNG, JPG, WEBP, BMP, GIF, TIFF, ICO
```
**זרימה:** `main.py` (כלי) -> `runner.py` -> תהליך `worker.py` -> `services.py` (לוגיקה) -> `registry.CONVERTERS` -> פונקציית ההמרה ב-`converters/`.
הכלים המהירים (`list_files`, `get_file_info`, `list_formats`) קוראים ל-`services.py` ישירות.

**חשוב:** התיקייה `file_tools` חייבת להימצא ליד `main.py`.

### קבצים מקומיים
אלה נוצרים במחשב ולא נכנסים ל-git:
- `venv/`: הסביבה שממנה השרת רץ. אם נמחקה, יוצרים אותה מחדש לפי הוראות ההתקנה.
- `.env`: ההגדרות האישיות.
- `__pycache__/`, `.pytest_cache/`: קבצים זמניים. אפשר למחוק, הם נוצרים מחדש.

### איך מוסיפים פורמט חדש
1. בקובץ המתאים ב-`converters/` כותבים פונקציה `(src, dst, opts) -> None` ומוסיפים לה `@register("מקור", "יעד")`.
2. זהו. הוא יופיע אוטומטית ב-`list_formats`, ב-`can_convert_to` ובהודעת `UNSUPPORTED_FORMAT`.
3. משפחה חדשה לגמרי: קובץ חדש ב-`converters/` ושורת ייבוא ב-`converters/__init__.py`.

## התקנה
```
git clone https://github.com/chani3136971/file-tools.git
cd file-tools
python -m venv venv
venv\Scripts\activate          (Windows)   |   source venv/bin/activate   (macOS/Linux)
pip install -r requirements.txt
python make_samples.py         (אופציונלי: יוצר קבצי דוגמה ב-~/mcp_files)
```
`make_samples.py` כותב לתיקייה המותרת (`FILE_TOOLS_ROOT`), ודורס בה קבצים באותם שמות: `logo.png`, `students.csv`, `items.json`, `note.md`, `page.html`.

אפשר גם להתקין כחבילה: `pip install .` (ואז הפקודה `file-tools` מפעילה את השרת).

### הגדרות
מוגדרות כמשתני סביבה, או בקובץ `.env` ליד `main.py` (מעתיקים את `.env.example`). `.env` לא נכנס ל-git.

| משתנה | ברירת מחדל | תפקיד |
|---|---|---|
| `FILE_TOOLS_ROOT` | `~/mcp_files` | התיקייה היחידה שהשרת רשאי לגשת אליה |
| `FILE_TOOLS_TIMEOUT` | `120` | זמן מרבי בשניות לקריאה אחת של המרה, שינוי גודל או דחיסה |

`requirements.txt` מצמיד ל-`mcp` גרסה 1.x (`mcp[cli]<2`), כי הקוד משתמש ב-`FastMCP`.
ספריות הפורמטים (Pillow, PyYAML, python-docx, pypdf, markdown) אופציונליות: אם אחת מהן חסרה, רק הפורמטים שתלויים בה מושבתים
(הכלי `list_formats` מציג מה חסר).

## כלים
נתיבים הם יחסיים ל-`FILE_TOOLS_ROOT`. פרמטר עם `=` הוא אופציונלי, וזה ערך ברירת המחדל שלו.

| כלי | תפקיד | פרמטרים | בקשה לדוגמה |
|---|---|---|---|
| `list_files` | רשימת קבצים בתיקייה | `directory="."`, `pattern="*"`, `limit=50` (עד 100) | "אילו קובצי png יש לי?" |
| `get_file_info` | גודל, פורמט, מידות תמונה ולאילו פורמטים אפשר להמיר | `path` | "מה הגודל של logo.png?" |
| `convert_file` | המרת קובץ אחד לקובץ חדש | `source_path`, `target_format`, `output_path=None`, `overwrite=false`, `quality=90`, `delimiter=","`, `encoding="utf-8-sig"` | "תמיר את students.csv ל-json" |
| `convert_folder` | המרת כל הקבצים מפורמט מסוים בתיקייה | `source_format`, `target_format`, `directory="."`, `overwrite=false`, `quality=90`, `encoding="utf-8-sig"`, `limit=50` (עד 100) | "תמיר את כל ה-png ל-jpg" |
| `resize_image` | שינוי גודל תמונה תוך שמירה על יחס | `source_path`, `width` ו/או `height`, `output_path=None`, `overwrite=false`, `quality=90` | "תקטין את logo.png לרוחב 100" |
| `compress_image` | הקטנת משקל תמונה (jpg, webp, png) | `source_path`, `quality=70`, `output_path=None`, `overwrite=false` | "תדחוס את photo.jpg" |
| `list_formats` | כל ההמרות הנתמכות והספריות החסרות | אין | "לאילו פורמטים אפשר להמיר?" |

### מבנה התשובות
הצלחה: `ok` ולצידו שדות הכלי.
```json
{"ok": true, "output_path": "...", "size_bytes": 120, "source_format": "csv", "target_format": "json"}
```
כישלון: תמיד אותם ארבעה שדות. כל הקודים מוגדרים ב-`ErrorCode` שבקובץ `errors.py`.
```json
{"ok": false, "code": "FILE_EXISTS", "message": "The output file already exists", "hint": "students.json already exists. Pass overwrite=true or choose another output_path"}
```
רשימות שנחתכו מסומנות ב-`truncated` (לא כל הקבצים נכללו) או ב-`report_truncated` (הדוח קוצר).

## פורמטים
| קטגוריה | פורמטים | ספרייה |
|---|---|---|
| תמונות | PNG, JPG, WEBP, BMP, GIF, TIFF, ICO (כל זוג) | Pillow |
| נתונים | CSV, TSV, JSON, XML, YAML (כל זוג) | מובנות; PyYAML ל-YAML |
| טקסט | TXT<->MD, TXT->HTML, MD->HTML, HTML->TXT | מובנות; markdown (אופציונלי) |
| מסמכים | DOCX->TXT, PDF->TXT | python-docx, pypdf |

הערות:
- JSON/YAML/XML חייבים להיות רשימה של אובייקטים (שורות), למשל `[{"a": 1}, {"a": 2}]`.
- PDF שהוא סריקה (תמונה) בלי טקסט מחזיר שגיאה `NO_TEXT`. אין OCR.
- בחילוץ טקסט עברי מ-PDF ייתכן סדר אותיות הפוך, בהתאם לאופן שבו ה-PDF נוצר.
- קובץ CSV בעברית מ-Excel ישן (Windows-1255): להוסיף `encoding='cp1255'`.

## בדיקות
```
pip install -e ".[dev]"
pytest
```
הבדיקות רצות על מערכת קבצים מדומה בזיכרון, בלי קבצים אמיתיים, בלי רשת ובלי הגדרה מוקדמת.

## בדיקה עם MCP Inspector
```
mcp dev main.py
```

## חיבור ל-Claude Desktop
עורכים את `claude_desktop_config.json` (Settings > Extensions > Edit config) לפי הדוגמה שב-`mcp.example.json`, ומחליפים את הנתיבים:
```json
{
  "mcpServers": {
    "file-tools": {
      "command": "C:\\Users\\me\\file-tools\\venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\me\\file-tools\\main.py"],
      "env": { "FILE_TOOLS_ROOT": "C:\\Users\\me\\mcp_files", "FILE_TOOLS_TIMEOUT": "120" }
    }
  }
}
```
חובה לסגור את Claude Desktop לגמרי (Quit מה-tray) ולפתוח מחדש. אחרי שינוי בכלים Claude Desktop
מבקש אישור מחדש לכל כלי ששונה, ולכלים חדשים.

## אבטחה
- כל נתיב נבדק מול `FILE_TOOLS_ROOT` (`resolve()` + `is_relative_to`), גם נתיבי פלט ותיקיות.
- הפקודה היחידה שהשרת מריץ היא תהליך ה-worker שלו: רשימת ארגומנטים קבועה עם `shell=False`. קלט המשתמש עובר ב-stdin בלבד.
- פעולה שחורגת מ-`FILE_TOOLS_TIMEOUT` נעצרת, הקובץ החלקי נמחק ומוחזרת שגיאת `TIMEOUT`.
- קלט נבדק עם Pydantic לפני העבודה: ערכים ריקים, תווי בקרה, טווחים וקידוד.
- אין מחיקה, אין דריסה בלי `overwrite=true`.
- כתיבה דרך קובץ זמני (`.part`): המרה שנכשלה לא משאירה קובץ חצי-כתוב ולא הורסת קובץ קיים.
- קובץ קלט מעל 50MB נדחה. תמונת פלט מעל 100 מיליון פיקסלים נדחית.
- XML עם `DOCTYPE`/`ENTITY` נדחה (הגנה מפני entity expansion).
- תשובות מוגבלות בגודל ולא מכילות תוכן קבצים.
