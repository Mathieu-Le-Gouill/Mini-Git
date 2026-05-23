import json
from pathlib import Path


def read_index(mgit_dir: Path) -> dict | None:
    index_file = mgit_dir / "index.json"
    if not index_file.exists():
        return None
    content = index_file.read_text(encoding="utf-8")
    if not content.strip() or content.strip() == "{}":
        return None
    return json.loads(content)


def write_index(mgit_dir: Path, index: dict) -> None:
    index_file = mgit_dir / "index.json"
    index_file.write_text(json.dumps(index, indent=2), encoding="utf-8")
