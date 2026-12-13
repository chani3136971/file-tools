"""יוצר קבצי דוגמה בתיקיית השורש, כדי שיהיה מה להמיר בהדגמה."""
import csv
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw

root = Path(os.environ.get("FILE_TOOLS_ROOT", Path.home() / "mcp_files")).expanduser()
root.mkdir(parents=True, exist_ok=True)

# תמונת PNG עם שקיפות (בודקת את הטיפול ברקע בהמרה ל-JPG)
img = Image.new("RGBA", (200, 120), (0, 0, 0, 0))
ImageDraw.Draw(img).ellipse((20, 10, 180, 110), fill=(30, 144, 255, 255))
img.save(root / "logo.png")

# CSV בעברית
with open(root / "students.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["שם", "גיל", "עיר"])
    w.writerow(["רחל", 22, "בני ברק"])
    w.writerow(["שרה", 24, "ירושלים"])

# JSON: רשימת אובייקטים
with open(root / "items.json", "w", encoding="utf-8") as f:
    json.dump([{"id": 1, "name": "א"}, {"id": 2, "name": "ב", "extra": True}], f, ensure_ascii=False)

# טקסט ו-HTML (לבדיקת המרות טקסט)
(root / "note.md").write_text("# כותרת\n\nפסקה ראשונה בעברית.\n\n- פריט א\n- פריט ב\n", encoding="utf-8")
(root / "page.html").write_text(
    "<html><body><h1>שלום</h1><p>טקסט <b>מודגש</b></p></body></html>", encoding="utf-8"
)

print("Samples created in", root)
