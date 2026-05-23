import json
from datetime import datetime
from pathlib import Path

from ..utils import get_mgit_dir_path
from ..refs import get_head_data
from ..index import read_index, write_index
from ..storage.blobs import hash_file_sha1
from ..storage.trees import compute_tree_hash, store_tree
from ..storage.commits import Commit, serialize_commit, store_commit


def _create_commit(mgit_dir: Path, parents: list[str], message: str, timestamp: datetime) -> bool:
    index = read_index(mgit_dir)
    if index is None:
        print("nothing to commit, working tree clean")
        return False

    tree_hash = compute_tree_hash(index.items())
    store_tree(mgit_dir, tree_hash, index)

    commit_obj = Commit(tree_hash, parents, timestamp, message)
    serialized = serialize_commit(commit_obj)
    commit_hash = hash_file_sha1(serialized)

    store_commit(mgit_dir, commit_hash, commit_obj)

    head_content = (mgit_dir / "HEAD").read_text(encoding="utf-8").strip()
    _, ref_path = get_head_data(mgit_dir, head_content)

    if ref_path:
        (mgit_dir / ref_path).write_text(commit_hash + "\n", encoding="utf-8")
    else:
        (mgit_dir / "HEAD").write_text(commit_hash + "\n", encoding="utf-8")

    write_index(mgit_dir, index)
    print(f"[{commit_hash[:7]}] {message}")
    return True


def mgit_commit(message: str = "", all_changes: bool = False) -> bool:
    """Save staged changes to the repository.

    -a / --all: automatically stage all tracked modified and deleted files.
    """
    mgit_dir = get_mgit_dir_path()
    if not mgit_dir.exists():
        print("fatal: not a mgit repository (or any of the parent directories)")
        return False

    if not message:
        print("error: empty commit message")
        return False

    if all_changes:
        _auto_stage(mgit_dir)

    commit_hash = ""
    head_file = mgit_dir / "HEAD"
    if head_file.exists():
        head_content = head_file.read_text(encoding="utf-8").strip()
        commit_hash, _ = get_head_data(mgit_dir, head_content)

    return _create_commit(mgit_dir, [commit_hash], message, datetime.now())


def _auto_stage(mgit_dir: Path) -> None:
    """Stage all modifications and deletions for already-tracked files."""
    index_file = mgit_dir / "index.json"
    if not index_file.exists():
        return

    index_content = json.loads(index_file.read_text(encoding="utf-8"))
    blobs_dir = mgit_dir / "objects/blobs"
    blobs_dir.mkdir(exist_ok=True)
    changed = False

    for file_path in list(index_content.keys()):
        path = Path(file_path)
        if not path.exists():
            del index_content[file_path]
            changed = True
        else:
            file_bytes = path.read_bytes()
            new_hash = hash_file_sha1(file_bytes)
            if new_hash != index_content[file_path]:
                index_content[file_path] = new_hash
                blob_path = blobs_dir / new_hash
                if not blob_path.exists():
                    blob_path.write_bytes(file_bytes)
                changed = True

    if changed:
        index_file.write_text(json.dumps(index_content, indent=2), encoding="utf-8")
