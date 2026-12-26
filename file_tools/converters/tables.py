"""נתונים טבלאיים: CSV, TSV, JSON, XML, YAML.

במקום לכתוב ממיר לכל זוג (20 זוגות), כל פורמט יודע לקרוא ל"רשימת שורות" ולכתוב ממנה.
כל זוג הוא קריאה + כתיבה.
"""
import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from ..deps import yaml
from ..errors import ErrorCode, ToolError
from ..registry import CONVERTERS, Converter

TABLE_FORMATS = ["csv", "tsv", "json", "xml"] + (["yaml"] if yaml else [])


def ensure_rows(data: Any) -> list[dict]:
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise ToolError(ErrorCode.BAD_DATA_SHAPE, 'Data must be a list of objects, e.g. [{"a": 1}, {"a": 2}]')
    return data


def read_xml(path: Path) -> list[dict]:
    raw = path.read_bytes()
    # ספריית XML של פייתון פגיעה להתקפות "entity expansion", ולכן דוחים DOCTYPE/ENTITY
    upper = raw.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ToolError(ErrorCode.UNSAFE_XML, "XML with DOCTYPE or ENTITY declarations is not supported")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        raise ToolError(ErrorCode.BAD_XML, f"Invalid XML: {e}")
    rows = []
    for row_el in root:
        # תומך בפורמט שלנו (<field name="..">) וגם ב-<שם>ערך</שם> פשוט
        rows.append({(f.get("name") or f.tag): (f.text or "") for f in row_el})
    return rows


def write_xml(rows: list[dict], path: Path) -> None:
    root = ET.Element("rows")
    for r in rows:
        row_el = ET.SubElement(root, "row")
        for k, v in r.items():
            field = ET.SubElement(row_el, "field", name=str(k))
            field.text = "" if v is None else str(v)
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def read_table(src: Path, fmt: str, opts: dict) -> list[dict]:
    enc = opts["encoding"]
    if fmt in ("csv", "tsv"):
        delimiter = "\t" if fmt == "tsv" else opts["delimiter"]
        with open(src, newline="", encoding=enc) as f:
            return list(csv.DictReader(f, delimiter=delimiter))
    if fmt == "json":
        with open(src, encoding=enc) as f:
            return ensure_rows(json.load(f))
    if fmt == "yaml":
        with open(src, encoding=enc) as f:
            try:
                return ensure_rows(yaml.safe_load(f))
            except yaml.YAMLError as e:
                raise ToolError(ErrorCode.INVALID_DATA, f"Invalid YAML: {e}")
    if fmt == "xml":
        return read_xml(src)
    raise ToolError(ErrorCode.UNSUPPORTED_FORMAT, f"Cannot read '{fmt}'")


def write_table(rows: list[dict], dst: Path, fmt: str, opts: dict) -> None:
    if fmt in ("csv", "tsv"):
        delimiter = "\t" if fmt == "tsv" else opts["delimiter"]
        # איחוד כל המפתחות לפי סדר הופעתם, כדי ששורות עם שדות שונים לא יישברו
        columns: list[str] = []
        for row in rows:
            for key in row:
                if key not in columns:
                    columns.append(key)
        # utf-8-sig בכתיבה כדי שאקסל יציג עברית נכון
        with open(dst, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=columns, delimiter=delimiter)
            writer.writeheader()
            writer.writerows(rows)
    elif fmt == "json":
        with open(dst, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)  # ensure_ascii=False שומר עברית קריאה
    elif fmt == "yaml":
        with open(dst, "w", encoding="utf-8") as f:
            yaml.safe_dump(rows, f, allow_unicode=True, sort_keys=False)
    elif fmt == "xml":
        write_xml(rows, dst)


def make_table_converter(src_fmt: str, dst_fmt: str) -> Converter:
    def convert(src: Path, dst: Path, opts: dict) -> None:
        write_table(read_table(src, src_fmt, opts), dst, dst_fmt, opts)
    return convert


for _s in TABLE_FORMATS:
    for _d in TABLE_FORMATS:
        if _s != _d:
            CONVERTERS[(_s, _d)] = make_table_converter(_s, _d)
