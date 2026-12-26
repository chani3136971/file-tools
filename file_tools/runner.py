"""הרצת כלי כבד בתהליך נפרד, עם הגבלת זמן.

אי אפשר לעצור באמצע המרה שרצה בתוך התהליך של השרת, ולכן היא רצה בתהליך בן (worker.py)
שאפשר להרוג. הפקודה היא רשימת ארגומנטים קבועה עם shell=False, והפרמטרים של המשתמש
עוברים כ-JSON ב-stdin ולעולם לא כחלק מהפקודה.
"""
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any

from .config import PROJECT_DIR, ROOT, TIMEOUT_SECONDS, log
from .errors import ErrorCode, ToolError, fail, handle_error
from .security import JOB_ID_ENV, resolve_in_root


def _remove_partial_files(params: dict[str, Any], job_id: str) -> None:
    """תהליך שנהרג לא מספיק לנקות אחריו, ולכן מוחקים כאן את הקבצים הזמניים של העבודה הזו בלבד."""
    folders: set[Path] = set()
    try:
        if params.get("directory"):
            folders.add(resolve_in_root(params["directory"]))
        for key in ("source_path", "output_path"):
            if params.get(key):
                folders.add(resolve_in_root(params[key]).parent)
        for folder in folders:
            for leftover in folder.glob(f"*.{job_id}.part"):
                leftover.unlink(missing_ok=True)
    except (OSError, ValueError, ToolError) as e:
        log.warning("could not clean partial files: %s", e)


def run_isolated(tool: str, params: dict[str, Any], timeout: float = TIMEOUT_SECONDS) -> dict[str, Any]:
    """מריץ כלי מתוך worker.TOOLS ומחזיר את התשובה שלו, או שגיאת TIMEOUT."""
    job_id = uuid.uuid4().hex
    env = {**os.environ, "FILE_TOOLS_ROOT": str(ROOT), JOB_ID_ENV: job_id}
    try:
        done = subprocess.run(
            [sys.executable, "-m", "file_tools.worker"],
            input=json.dumps({"tool": tool, "params": params}).encode("utf-8"),
            stdout=subprocess.PIPE,  # stderr עובר בירושה, כך שהלוגים של הבן מופיעים בלוג של השרת
            cwd=PROJECT_DIR,
            env=env,
            timeout=timeout,
            shell=False,
            check=False,
        )
    except subprocess.TimeoutExpired:
        log.warning("%s stopped after %s seconds", tool, timeout)
        _remove_partial_files(params, job_id)
        hint = f"Stopped after {timeout:g} seconds. Use a smaller input, or raise FILE_TOOLS_TIMEOUT"
        if tool == "convert_folder":
            hint += ". Files that were already converted were kept, so calling again continues from there"
        return fail(ErrorCode.TIMEOUT, hint)
    except OSError as e:
        return handle_error(tool, e)

    try:
        return json.loads(done.stdout)
    except ValueError:
        log.error("%s: worker exited with code %s and no valid answer", tool, done.returncode)
        _remove_partial_files(params, job_id)
        return fail(ErrorCode.INTERNAL_ERROR, "The worker process crashed, see the server log (stderr)")
