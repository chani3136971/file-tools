# file-tools: שרת MCP להמרת קבצים (גרסה 2, מפוצלת)

## מבנה הפרויקט
```
files/
├── main.py                  שכבת הכלים: FastMCP, ה-description של כל כלי, קריאה לשירות
├── requirements.txt
├── make_samples.py          יוצר קבצי דוגמה
├── backup/                  גרסאות קודמות (קובץ בודד)
└── file_tools/              כל הלוגיקה, בלי תלות ב-MCP
    ├── config.py            ROOT, מגבלות, לוגים
    ├── deps.py              ספריות אופציונליות (Pillow, PyYAML, ...)
    ├── errors.py            ok / fail / ToolError / handle_error
    ├── registry.py          מילון CONVERTERS, register, normalize_format
    ├── security.py          resolve_in_root, write_via_temp, בדיקות פלט
    ├── models.py            מודלי Pydantic
    ├── services.py          הלוגיקה של כל כלי (list_files, convert_file, ...)
    └── converters/
        ├── tables.py        CSV, TSV, JSON, XML, YAML
        ├── text.py          TXT, MD, HTML
        ├── documents.py     DOCX, PDF
        └── images.py        PNG, JPG, WEBP, BMP, GIF, TIFF, ICO
```
**זרימה:** `main.py` (כלי) -> `services.py` (לוגיקה) -> `registry.CONVERTERS` -> פונקציית ההמרה ב-`converters/`.
**חשוב:** התיקייה `file_tools` חייבת להימצא ליד `main.py`.

### איך מוסיפים פורמט חדש
1. בקובץ המתאים ב-`converters/` כותבים פונקציה `(src, dst, opts) -> None` ומוסיפים לה `@register("מקור", "יעד")`.
2. זהו. הוא יופיע אוטומטית ב-`list_formats`, ב-`can_convert_to` ובהודעת `UNSUPPORTED_FORMAT`.
3. משפחה חדשה לגמרי: קובץ חדש ב-`converters/` ושורת ייבוא ב-`converters/__init__.py`.

## התקנה
```
python -m venv venv
venv\Scripts\activate          (Windows)   |   source venv/bin/activate   (macOS/Linux)
pip install -r requirements.txt
python make_samples.py         (אופציונלי: יוצר קבצי דוגמה ב-~/mcp_files)
```
`requirements.txt` מצמיד ל-`mcp` גרסה 1.x (`mcp[cli]<2`), כי הקוד משתמש ב-`FastMCP`.
כל הספריות מלבד `mcp` אופציונליות: אם ספרייה חסרה, רק הפורמטים שתלויים בה מושבתים
(הכלי `list_formats` מציג מה חסר).

## כלים
| כלי | תפקיד |
|---|---|
| `list_files` | רשימת קבצים בתיקייה (עד 100) |
| `get_file_info` | גודל, פורמט, מידות תמונה, ולאילו פורמטים אפשר להמיר |
| `convert_file` | המרת קובץ אחד לקובץ חדש |
| `convert_folder` | המרה של כל הקבצים מפורמט מסוים בתיקייה (עד 100 בקריאה) |
| `resize_image` | שינוי גודל תמונה תוך שמירה על יחס |
| `compress_image` | הקטנת משקל תמונה (jpg, webp, png) |
| `list_formats` | כל ההמרות הנתמכות והספריות החסרות |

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

## בדיקה עם MCP Inspector
```
mcp dev main.py
```

## חיבור ל-Claude Desktop
עורכים את `claude_desktop_config.json` (Settings > Extensions > Edit config):
```json
{
  "mcpServers": {
    "file-tools": {
      "command": "C:\\Users\\me\\file-tools\\venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\me\\file-tools\\main.py"],
      "env": { "FILE_TOOLS_ROOT": "C:\\Users\\me\\mcp_files" }
    }
  }
}
```
חובה לסגור את Claude Desktop לגמרי (Quit מה-tray) ולפתוח מחדש. אחרי שינוי בכלים Claude Desktop
מבקש אישור מחדש לכל כלי ששונה, ולכלים חדשים.

## אבטחה
- כל נתיב נבדק מול `FILE_TOOLS_ROOT` (`resolve()` + `is_relative_to`), גם נתיבי פלט ותיקיות.
- אין `shell=True`, אין מחיקה, אין דריסה בלי `overwrite=true`.
- כתיבה דרך קובץ זמני (`.part`): המרה שנכשלה לא משאירה קובץ חצי-כתוב ולא הורסת קובץ קיים.
- קובץ קלט מעל 50MB נדחה. תמונת פלט מעל 100 מיליון פיקסלים נדחית.
- XML עם `DOCTYPE`/`ENTITY` נדחה (הגנה מפני entity expansion).
- תשובות מוגבלות בגודל ולא מכילות תוכן קבצים.
