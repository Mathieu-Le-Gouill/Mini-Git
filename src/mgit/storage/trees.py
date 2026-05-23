import hashlib
import json


def compute_tree_hash(indexed_files) -> str:
    lines = [f"{path} {file_hash}" for path, file_hash in sorted(indexed_files)]
    return hashlib.sha1("\n".join(lines).encode()).hexdigest()


def store_tree(mgit_dir, tree_hash: str, index: dict) -> None:
    file_tree_path = mgit_dir / "objects" / "trees" / tree_hash
    file_tree_path.parent.mkdir(parents=True, exist_ok=True)
    file_tree_path.write_text(json.dumps(index), encoding="utf-8")


def load_tree(mgit_dir, tree_hash: str) -> dict | None:
    file_tree_path = mgit_dir / "objects" / "trees" / tree_hash
    if not file_tree_path.exists():
        return None
    return json.loads(file_tree_path.read_text(encoding="utf-8"))
