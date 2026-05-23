import json
from pathlib import Path

from ..utils import get_mgit_dir_path
from ..storage.blobs import hash_file_sha1
from ..ignore import load_mgit_ignore, is_ignored


def mgit_add(files: list[str], all_changes: bool = False) -> bool:
    """Add file contents to the staging area.

    -A / --all: also remove deleted tracked files from the index.
    """
    mgit_dir = get_mgit_dir_path()
    if not mgit_dir.exists():
        print("fatal: not a mgit repository (or any of the parent directories)")
        return False

    index_file = mgit_dir / "index.json"
    if not index_file.exists():
        print("fatal: index not found. Run 'mgit init' first.")
        return False

    index_content = json.loads(index_file.read_text(encoding="utf-8"))
    blobs_dir = mgit_dir / "objects/blobs"
    blobs_dir.mkdir(exist_ok=True)

    if all_changes:
        # Remove deleted tracked files from the index
        for tracked_path in list(index_content.keys()):
            if not Path(tracked_path).exists():
                del index_content[tracked_path]
        files_to_add = _collect_all_files(mgit_dir)
    elif files == ["."]:
        files_to_add = _collect_all_files(mgit_dir)
    else:
        files_to_add = files

    for file in files_to_add:
        path = Path(file)
        if not path.exists() or not path.is_file():
            print(f"fatal: pathspec '{file}' did not match any files")
            continue

        file_bytes = path.read_bytes()
        file_hash = hash_file_sha1(file_bytes)
        index_content[str(path)] = file_hash

        blob_path = blobs_dir / file_hash
        if not blob_path.exists():
            blob_path.write_bytes(file_bytes)

    index_file.write_text(json.dumps(index_content, indent=2), encoding="utf-8")
    return True


def _collect_all_files(mgit_dir) -> list[str]:
    """Return all non-ignored files in the working directory."""
    ignore_patterns = load_mgit_ignore(mgit_dir)
    result = []
    for path in Path(".").rglob("*"):
        if not path.is_file():
            continue
        if ".mgit" in path.parts:
            continue
        if is_ignored(path, ignore_patterns):
            continue
        result.append(str(path))
    return result
