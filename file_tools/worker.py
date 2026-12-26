"""תהליך הבן של runner.py: קורא בקשה אחת כ-JSON מ-stdin, מריץ אותה וכותב תשובה כ-JSON ל-stdout."""
import json
import sys
from typing import Any, Callable

from . import services as svc

TOOLS: dict[str, Callable[..., dict[str, Any]]] = {
    "convert_file": svc.convert_file,
    "convert_folder": svc.convert_folder,
    "resize_image": svc.resize_image,
    "compress_image": svc.compress_image,
}


def main() -> None:
    request: dict[str, Any] = json.loads(sys.stdin.buffer.read())
    result = TOOLS[request["tool"]](**request["params"])
    sys.stdout.buffer.write(json.dumps(result).encode("utf-8"))


if __name__ == "__main__":
    main()
