"""ייבוא של ספריות אופציונליות. ספרייה שלא מותקנת היא None, והפורמטים שתלויים בה פשוט לא נרשמים."""
import importlib
from typing import Any


def _optional(module: str) -> Any:
    try:
        return importlib.import_module(module)
    except ImportError:
        return None


Image = _optional("PIL.Image")      # תמונות          (pip install Pillow)
yaml = _optional("yaml")            # YAML            (pip install PyYAML)
docx = _optional("docx")            # DOCX            (pip install python-docx)
pypdf = _optional("pypdf")          # PDF             (pip install pypdf)
markdown = _optional("markdown")    # MD -> HTML מלא  (pip install markdown), אופציונלי

OPTIONAL_LIBS: dict[str, tuple[str, Any]] = {
    "images (png, jpg, webp, bmp, gif, tiff, ico)": ("Pillow", Image),
    "yaml": ("PyYAML", yaml),
    "docx": ("python-docx", docx),
    "pdf": ("pypdf", pypdf),
}
