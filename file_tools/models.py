"""ולידציה של הקלט של כל הכלים, עם Pydantic.

FastMCP כבר בודק טיפוסים לפי ה-type hints. כאן מוסיפים טווחים, נתיבים תקינים, נרמול פורמט וקידוד.
"""
from typing import Annotated, Any, Optional

from pydantic import AfterValidator, BaseModel, Field, ValidationError, model_validator

from .config import MAX_BATCH_ITEMS, MAX_LIST_ITEMS
from .errors import ErrorCode, fail
from .registry import normalize_format


def _clean_text(v: str) -> str:
    if not v.strip():
        raise ValueError("must not be empty")
    if any(ord(c) < 32 for c in v):
        raise ValueError("must not contain control characters")
    return v


def _known_encoding(v: str) -> str:
    try:
        "".encode(v)
    except (LookupError, ValueError):
        raise ValueError("unknown text encoding, use for example 'utf-8' or 'cp1255'") from None
    return v


def _valid_delimiter(v: str) -> str:
    if v in '\r\n"\0':
        raise ValueError("must not be a quote, a line break or a null character")
    return v


SafeText = Annotated[str, AfterValidator(_clean_text)]
FormatName = Annotated[str, AfterValidator(_clean_text), AfterValidator(normalize_format)]
Quality = Annotated[int, Field(ge=1, le=100)]
Pixels = Annotated[int, Field(ge=1, le=20000)]
Encoding = Annotated[str, AfterValidator(_known_encoding)]
Delimiter = Annotated[str, Field(min_length=1, max_length=1), AfterValidator(_valid_delimiter)]


class ListRequest(BaseModel):
    directory: SafeText = "."
    pattern: SafeText = "*"
    limit: int = Field(default=50, ge=1, le=MAX_LIST_ITEMS)


class FileInfoRequest(BaseModel):
    path: SafeText


class ConvertRequest(BaseModel):
    source_path: SafeText
    target_format: FormatName
    output_path: Optional[SafeText] = None
    overwrite: bool = False
    quality: Quality = 90
    delimiter: Delimiter = ","
    encoding: Encoding = "utf-8-sig"


class ConvertFolderRequest(BaseModel):
    source_format: FormatName
    target_format: FormatName
    directory: SafeText = "."
    overwrite: bool = False
    quality: Quality = 90
    encoding: Encoding = "utf-8-sig"
    limit: int = Field(default=50, ge=1, le=MAX_BATCH_ITEMS)


class ResizeRequest(BaseModel):
    source_path: SafeText
    width: Optional[Pixels] = None
    height: Optional[Pixels] = None
    output_path: Optional[SafeText] = None
    overwrite: bool = False
    quality: Quality = 90

    @model_validator(mode="after")
    def _needs_a_size(self) -> "ResizeRequest":
        if self.width is None and self.height is None:
            raise ValueError("give width, height, or both")
        return self


class CompressRequest(BaseModel):
    source_path: SafeText
    quality: Quality = 70
    output_path: Optional[SafeText] = None
    overwrite: bool = False


def validation_failure(e: ValidationError) -> dict[str, Any]:
    first = e.errors()[0]
    field = ".".join(str(x) for x in first["loc"])
    return fail(ErrorCode.INVALID_INPUT, f"{field}: {first['msg']}" if field else first["msg"])
