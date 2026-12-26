"""רישום מרכזי של ממירים (Registry).

מילון: (פורמט מקור, פורמט יעד) -> פונקציה שמבצעת את ההמרה.
להוסיף פורמט חדש = לכתוב פונקציה אחת ולרשום אותה. אין if/elif ענק.
המודול הזה לא תלוי באף מודול אחר בפרויקט, ולכן כולם יכולים לייבא אותו בלי מעגלים.
"""
from pathlib import Path
from typing import Callable

Converter = Callable[[Path, Path, dict], None]
CONVERTERS: dict[tuple[str, str], Converter] = {}
ALIASES: dict[str, str] = {"jpeg": "jpg", "tif": "tiff", "htm": "html", "yml": "yaml", "markdown": "md", "text": "txt"}


def register(src: str, dst: str) -> Callable[[Converter], Converter]:
    def decorator(func: Converter) -> Converter:
        CONVERTERS[(src, dst)] = func
        return func
    return decorator


def normalize_format(value: str) -> str:
    v = value.lower().strip().lstrip(".")
    return ALIASES.get(v, v)


def formats_from(src: str) -> list[str]:
    return sorted(d for (s, d) in CONVERTERS if s == src)
