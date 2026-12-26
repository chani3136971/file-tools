"""טקסט: TXT, MD, HTML."""
import html
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional

from ..deps import markdown
from ..registry import register


def wrap_html(body: str) -> str:
    # dir="auto" כדי שעברית תוצג מימין לשמאל באופן אוטומטי
    return f'<!DOCTYPE html>\n<html>\n<head><meta charset="utf-8"></head>\n<body dir="auto">\n{body}\n</body>\n</html>\n'


def simple_markdown(text: str) -> str:
    """גיבוי מינימלי (כותרות ופסקאות) כשהספרייה markdown לא מותקנת."""
    out: list[str] = []
    para: list[str] = []

    def flush() -> None:
        if para:
            out.append("<p>" + html.escape(" ".join(para)) + "</p>")
            para.clear()

    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            flush()
            n = len(m.group(1))
            out.append(f"<h{n}>{html.escape(m.group(2))}</h{n}>")
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
    flush()
    return "\n".join(out)


class _TextExtractor(HTMLParser):
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)


def read_text(src: Path, opts: dict) -> str:
    return src.read_text(encoding=opts["encoding"])


@register("txt", "md")
@register("md", "txt")
def copy_text(src: Path, dst: Path, opts: dict) -> None:
    dst.write_text(read_text(src, opts), encoding="utf-8")


@register("txt", "html")
def txt_to_html(src: Path, dst: Path, opts: dict) -> None:
    paras = [p for p in re.split(r"\n\s*\n", read_text(src, opts).strip()) if p.strip()]
    body = "\n".join('<p dir="auto">' + html.escape(p).replace("\n", "<br>\n") + "</p>" for p in paras)
    dst.write_text(wrap_html(body), encoding="utf-8")


@register("md", "html")
def md_to_html(src: Path, dst: Path, opts: dict) -> None:
    text = read_text(src, opts)
    body = markdown.markdown(text, extensions=["tables", "fenced_code"]) if markdown else simple_markdown(text)
    dst.write_text(wrap_html(body), encoding="utf-8")


@register("html", "txt")
def html_to_txt(src: Path, dst: Path, opts: dict) -> None:
    parser = _TextExtractor()
    parser.feed(read_text(src, opts))
    text = re.sub(r"\n{3,}", "\n\n", "".join(parser.parts)).strip() + "\n"
    dst.write_text(text, encoding="utf-8")
