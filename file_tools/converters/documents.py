"""מסמכים: DOCX -> TXT, PDF -> TXT. כל ממיר נרשם רק אם הספרייה שלו מותקנת."""
from pathlib import Path

from ..deps import docx, pypdf
from ..errors import ErrorCode, ToolError
from ..registry import register

if docx:
    @register("docx", "txt")
    def docx_to_txt(src: Path, dst: Path, opts: dict) -> None:
        try:
            document = docx.Document(str(src))
        except Exception:
            raise ToolError(ErrorCode.CORRUPT_FILE, "Could not open the file as a DOCX document")
        lines = [p.text for p in document.paragraphs]
        # טבלאות מצורפות בסוף, כל שורה עם tab בין תאים (סדר ההופעה במסמך לא נשמר)
        for table in document.tables:
            for row in table.rows:
                lines.append("\t".join(cell.text for cell in row.cells))
        dst.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")

if pypdf:
    @register("pdf", "txt")
    def pdf_to_txt(src: Path, dst: Path, opts: dict) -> None:
        try:
            reader = pypdf.PdfReader(str(src))
        except Exception:
            raise ToolError(ErrorCode.CORRUPT_FILE, "Could not open the file as a PDF document")
        if reader.is_encrypted:
            raise ToolError(ErrorCode.ENCRYPTED_FILE, "The PDF is password protected")
        pages = [(page.extract_text() or "") for page in reader.pages]
        if not any(p.strip() for p in pages):
            raise ToolError(ErrorCode.NO_TEXT, "No extractable text (probably a scanned PDF). OCR is not supported")
        dst.write_text("\n\n".join(pages).strip() + "\n", encoding="utf-8")
