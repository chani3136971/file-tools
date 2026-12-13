"""ולידציה עסקית עם Pydantic.

FastMCP כבר בודק טיפוסים לפי ה-type hints. כאן מוסיפים טווחים, נרמול פורמט ואורך תו המפריד.
"""
from typing import Optional

from pydantic import BaseModel, Field, ValidationError, field_validator

from .errors import fail
from .registry import normalize_format


class ConvertOptions(BaseModel):
    quality: int = Field(default=90, ge=1, le=100)
    delimiter: str = Field(default=",", min_length=1, max_length=1)
    encoding: str = "utf-8-sig"


class ConvertRequest(ConvertOptions):
    source_path: str = Field(min_length=1)
    target_format: str = Field(min_length=1)
    output_path: Optional[str] = None
    overwrite: bool = False

    @field_validator("target_format")
    @classmethod
    def _normalize(cls, v: str) -> str:
        return normalize_format(v)


class ResizeRequest(BaseModel):
    source_path: str = Field(min_length=1)
    width: Optional[int] = Field(default=None, ge=1, le=20000)
    height: Optional[int] = Field(default=None, ge=1, le=20000)
    output_path: Optional[str] = None
    overwrite: bool = False
    quality: int = Field(default=90, ge=1, le=100)


class CompressRequest(BaseModel):
    source_path: str = Field(min_length=1)
    quality: int = Field(default=70, ge=1, le=100)
    output_path: Optional[str] = None
    overwrite: bool = False


def validation_failure(e: ValidationError) -> dict:
    first = e.errors()[0]
    field = ".".join(str(x) for x in first["loc"])
    return fail("INVALID_INPUT", f"{field}: {first['msg']}")
