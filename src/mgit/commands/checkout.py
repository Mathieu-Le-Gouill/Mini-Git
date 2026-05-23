import re
from pathlib import Path

from ..utils import get_mgit_dir_path
from ..refs import get_head_data
from ..index import write_index
from ..storage.commits import load_commit
from ..storage.trees import load_tree

_VALID_BRANCH = re.compile(r'^[a-zA-Z0-9_][a-zA-Z0-9_\-]*$')


def mgit_checkout(branch_name: str, create: bool = False) -> bool:
    mgit_dir = get_mgit_dir_path()
    if not mgit_dir.exists():
        print("fatal: not a mgit repository (or any of the parent directories)")
        return False

    head_file = mgit_dir / "HEAD"
    try:
        head_content = head_file.read_text(encoding="utf-8").strip()
    except Exception as e:
        print(f"error: {e}")
        return False

    if not _VALID_BRANCH.match(branch_name):
        print(f"error: invalid reference: {branch_name}")
        return False

    branch_path = mgit_dir / f"refs/heads/{branch_name}"
    commit_hash, _ = get_head_data(mgit_dir, head_content)

    if create:
        if branch_path.exists():
            head_file.write_text(f"ref: refs/heads/{branch_name}\n", encoding="utf-8")
            print(f"Switched to branch '{branch_name}'.")
            return True
        try:
            branch_path.parent.mkdir(parents=True, exist_ok=True)
            branch_path.write_text(commit_hash + "\n", encoding="utf-8")
            head_file.write_text(f"ref: refs/heads/{branch_name}\n", encoding="utf-8")
            print(f"Switched to a new branch '{branch_name}'.")
            return True
        except Exception as e:
            print(f"error: {e}")
            return False
    else:
        if not branch_path.exists():
            print(f"error: pathspec '{branch_name}' did not match any branch known to mgit")
            return False
        target_hash = branch_path.read_text().strip()
        _restore_working_tree(mgit_dir, target_hash)
        head_file.write_text(f"ref: refs/heads/{branch_name}\n", encoding="utf-8")
        print(f"Switched to branch '{branch_name}'.")
        return True


def _restore_working_tree(mgit_dir, target_commit_hash: str) -> None:
    """Restore the working directory and index to match the target commit's tree."""
    if not target_commit_hash:
        return
    target_commit = load_commit(mgit_dir, target_commit_hash)
    if not target_commit:
        return
    target_tree = load_tree(mgit_dir, target_commit["tree"])
    if not target_tree:
        return
    for file_path, blob_hash in target_tree.items():
        blob_path = mgit_dir / "objects/blobs" / blob_hash
        if not blob_path.exists():
            continue
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob_path.read_bytes())
    write_index(mgit_dir, target_tree)
