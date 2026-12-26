"""חמש בדיקות, אחת לכל תרחיש מרכזי. מערכת הקבצים ותהליך הבן מדומים."""
import json
import subprocess
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from file_tools import runner, services as svc
from file_tools.converters.images import prepare_image


def test_convert_table_keeps_hebrew_and_never_overwrites_by_default(root: Path) -> None:
    (root / "students.csv").write_text("שם,עיר\nרחל,ירושלים\n", encoding="utf-8-sig")

    result = svc.convert_file("students.csv", ".JSON")

    assert result["ok"], result
    assert json.loads((root / "students.json").read_text(encoding="utf-8")) == [{"שם": "רחל", "עיר": "ירושלים"}]
    assert svc.convert_file("students.csv", "json")["code"] == "FILE_EXISTS"
    assert svc.convert_file("students.csv", "json", overwrite=True)["ok"]
    assert not list(root.glob("*.part"))


def test_image_tools_resize_compress_and_convert(root: Path) -> None:
    Image.new("RGBA", (200, 100), (0, 0, 0, 0)).save(root / "logo.png")

    resized = svc.resize_image("logo.png", width=50, height=50)
    assert resized["ok"], resized
    assert resized["new"] == {"width": 50, "height": 25}

    assert svc.compress_image("logo.png")["ok"]

    assert svc.convert_file("logo.png", "webp")["ok"]
    with Image.open(root / "logo.webp") as img:
        assert (img.format, img.size) == ("WEBP", (200, 100))

    # ל-JPG אין שקיפות, ולכן היא הופכת לרקע לבן. נבדק בזיכרון, כי מקודד ה-JPG עוקף את מערכת הקבצים המדומה
    flat = prepare_image(Image.new("RGBA", (2, 2), (0, 0, 0, 0)), "jpg")
    assert (flat.mode, flat.getpixel((0, 0))) == ("RGB", (255, 255, 255))


def test_folder_tools_report_failures_and_truncation(root: Path) -> None:
    (root / "a.json").write_text('[{"x": 1}]', encoding="utf-8")
    (root / "b.json").write_text("{not json", encoding="utf-8")
    (root / "c.json").write_text('[{"x": 3}]', encoding="utf-8")

    batch = svc.convert_folder("json", "csv", limit=2)
    assert (batch["matched"], batch["converted"], batch["truncated"]) == (3, 1, True)
    assert batch["failed"] == [{"name": "b.json", "code": "INVALID_DATA"}]

    listing = svc.list_files(pattern="*.json", limit=2)
    assert (listing["count"], listing["truncated"]) == (2, True)


def test_bad_input_returns_structured_errors(root: Path) -> None:
    (root / "a.csv").write_text("x\n1\n", encoding="utf-8")
    (root / "hebrew.csv").write_bytes("שם\n".encode("cp1255"))
    (root / "fake.png").write_text("not an image", encoding="utf-8")
    (root / "evil.xml").write_text("<!DOCTYPE x><rows/>", encoding="utf-8")

    cases = [
        (svc.convert_file("", "json"), "INVALID_INPUT"),
        (svc.convert_file("a\0.csv", "json"), "INVALID_INPUT"),
        (svc.convert_file("a.csv", "json", quality=101), "INVALID_INPUT"),
        (svc.convert_file("a.csv", "json", delimiter=""), "INVALID_INPUT"),
        (svc.convert_file("a.csv", "json", encoding="no-such"), "INVALID_INPUT"),
        (svc.convert_file("a.csv", "json", output_path="a.txt"), "INVALID_INPUT"),
        (svc.list_files(limit=0), "INVALID_INPUT"),
        (svc.list_files(directory="missing"), "DIR_NOT_FOUND"),
        (svc.resize_image("fake.png"), "INVALID_INPUT"),
        (svc.resize_image("fake.png", width=10), "CORRUPT_FILE"),
        (svc.get_file_info("../secret.txt"), "OUTSIDE_ROOT"),
        (svc.convert_file("a.csv", "json", output_path="../a.json"), "OUTSIDE_ROOT"),
        (svc.convert_file("missing.csv", "json"), "FILE_NOT_FOUND"),
        (svc.convert_file("a.csv", "png"), "UNSUPPORTED_FORMAT"),
        (svc.convert_file("hebrew.csv", "json"), "BAD_ENCODING"),
        (svc.convert_file("evil.xml", "json"), "UNSAFE_XML"),
    ]
    for i, (result, code) in enumerate(cases):
        assert result["ok"] is False and result["code"] == code, (i, result)
        assert result["message"] and result["hint"], (i, result)


def test_runner_uses_a_safe_command_and_reports_timeout_and_crash(root: Path) -> None:
    params = {"source_path": "a.csv; whoami", "target_format": "json"}

    answer = subprocess.CompletedProcess([], 0, stdout=b'{"ok": true}')
    with patch.object(runner.subprocess, "run", return_value=answer) as run:
        assert runner.run_isolated("convert_file", params) == {"ok": True}
    command = run.call_args.args[0]
    assert isinstance(command, list) and "whoami" not in " ".join(command)
    assert run.call_args.kwargs["shell"] is False

    def hang(*args: object, **kwargs: dict) -> None:
        job_id = kwargs["env"]["FILE_TOOLS_JOB_ID"]
        (root / f"a.json.{job_id}.part").write_text("half", encoding="utf-8")
        raise subprocess.TimeoutExpired("worker", 1)

    with patch.object(runner.subprocess, "run", side_effect=hang):
        assert runner.run_isolated("convert_file", params, timeout=1)["code"] == "TIMEOUT"
    assert not list(root.glob("*.part"))  # הקובץ החלקי נוקה

    crash = subprocess.CompletedProcess([], 1, stdout=b"")
    with patch.object(runner.subprocess, "run", return_value=crash):
        assert runner.run_isolated("convert_file", params)["code"] == "INTERNAL_ERROR"
