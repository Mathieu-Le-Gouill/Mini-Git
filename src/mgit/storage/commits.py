from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List
import json


@dataclass
class Commit:
    tree: str
    parents: List[str]
    timestamp: datetime
    message: str = ""


def serialize_commit(commit_obj: Commit) -> bytes:
    data = asdict(commit_obj)
    data["timestamp"] = commit_obj.timestamp.isoformat()
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")


def store_commit(mgit_dir, commit_hash: str, commit_obj: Commit) -> None:
    data = asdict(commit_obj)
    data["timestamp"] = commit_obj.timestamp.isoformat()
    commits_file = mgit_dir / f"objects/commits/{commit_hash}"
    commits_file.parent.mkdir(parents=True, exist_ok=True)
    commits_file.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_commit(mgit_dir, commit_hash: str) -> dict | None:
    commits_file = mgit_dir / f"objects/commits/{commit_hash}"
    if not commits_file.exists():
        return None
    return json.loads(commits_file.read_text(encoding="utf-8"))
