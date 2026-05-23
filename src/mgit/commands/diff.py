import json
from pathlib import Path

from ..utils import get_mgit_dir_path
from ..storage.blobs import str_diff


def mgit_diff(files: list[str] = []) -> bool:
    """Show differences between staged files and the working directory."""
    mgit_dir = get_mgit_dir_path()
    if not mgit_dir.exists():
        print("fatal: not a mgit repository (or any of the parent directories)")
        return False

    index_file = mgit_dir / "index.json"
    if not index_file.exists():
        print("fatal: index not found. Run 'mgit init' first.")
        return False

    try:
        index_content = json.loads(index_file.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"error: {e}")
        return False

    if not index_content:
        print("No files staged. Use 'mgit add' to stage files.")
        return False

    if not files:
        files_to_diff = list(index_content.keys())
    else:
        not_staged = [f for f in files if f not in index_content]
        if not_staged:
            print(f"warning: not staged, ignored: {', '.join(not_staged)}")
        files_to_diff = [f for f in files if f in index_content]

    if not files_to_diff:
        print("No matching staged files to diff.")
        return False

    blobs_dir = mgit_dir / "objects/blobs"
    found_diff = False
    for file_path in files_to_diff:
        if _file_diff(file_path, index_content[file_path], blobs_dir):
            found_diff = True

    if not found_diff:
        print("No differences found.")
    return found_diff


def _file_diff(file_path: str, blob_hash: str, blobs_dir: Path) -> bool:
    working_path = Path(file_path)
    blob_path = blobs_dir / blob_hash

    if not blob_path.exists():
        print(f"error: missing blob for {file_path}")
        return True

    staged_text = blob_path.read_text(encoding="utf-8")

    if not working_path.exists():
        print(f"deleted: {file_path}")
        return True

    working_text = working_path.read_text(encoding="utf-8")
    diff = str_diff(staged_text, working_text)
    if diff.strip():
        print(f"diff --mgit {file_path}\n{diff}")
        return True

    return False
