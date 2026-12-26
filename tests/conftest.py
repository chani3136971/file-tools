"""סביבת הבדיקות: מערכת קבצים מדומה בזיכרון (pyfakefs). שום בדיקה לא נוגעת בדיסק או ברשת."""
import os
from pathlib import Path

import pytest

# חייב לקרות לפני הייבוא של file_tools, כי ROOT נקבע בזמן הייבוא
os.environ["FILE_TOOLS_ROOT"] = os.path.abspath(os.sep + "fake_mcp_root")

from file_tools import runner, security, services  # noqa: E402


@pytest.fixture
def root(fs, monkeypatch: pytest.MonkeyPatch) -> Path:
    fake_root = Path(os.environ["FILE_TOOLS_ROOT"])
    fs.create_dir(fake_root)
    for module in (runner, security, services):
        monkeypatch.setattr(module, "ROOT", fake_root)
    return fake_root
