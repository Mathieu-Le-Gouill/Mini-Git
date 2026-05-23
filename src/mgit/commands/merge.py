import json
import re
from pathlib import Path
from datetime import datetime

from ..utils import get_mgit_dir_path
from ..refs import get_head_data, read_branch
from ..storage.commits import load_commit
from ..storage.trees import load_tree
from .commit import _create_commit

_VALID_BRANCH = re.compile(r'^[a-zA-Z0-9_][a-zA-Z0-9_\-]*$')


def mgit_merge(target_branch: str) -> bool:
    """Merge another branch into the current branch."""
    if not _VALID_BRANCH.match(target_branch):
        print(f"fatal: '{target_branch}' is not a valid branch name")
        return False

    mgit_dir = get_mgit_dir_path()
    if not mgit_dir.exists():
        print("fatal: not a mgit repository (or any of the parent directories)")
        return False

    src_hash, target_hash = _resolve_branches(mgit_dir, target_branch)
    if not src_hash or not target_hash:
        return False

    src_tree, target_tree = _load_trees(mgit_dir, src_hash, target_hash)
    if src_tree is None or target_tree is None:
        return False

    merged_tree, conflicts = _merge_trees(src_tree, target_tree)
    if conflicts:
        _print_conflicts(conflicts)
        return False

    (mgit_dir / "index.json").write_text(json.dumps(merged_tree, indent=2), encoding="utf-8")
    _update_workspace(mgit_dir, merged_tree)

    _create_commit(mgit_dir, [src_hash, target_hash], f"Merge branch '{target_branch}'", datetime.now())
    print(f"Merged '{target_branch}' into current branch.")
    return True


def _resolve_branches(mgit_dir, target_branch: str) -> tuple[str, str]:
    head_file = mgit_dir / "HEAD"
    if not head_file.exists():
        print("fatal: HEAD not found")
        return "", ""

    head_content = head_file.read_text().strip()
    src_hash, _ = get_head_data(mgit_dir, head_content)

    target_branch_path = mgit_dir / f"refs/heads/{target_branch}"
    if not target_branch_path.exists():
        print(f"error: branch '{target_branch}' not found")
        return "", ""

    target_hash = read_branch(mgit_dir, target_branch_path)
    if not target_hash:
        print(f"error: branch '{target_branch}' has no commits")
        return "", ""

    if not src_hash:
        print("error: current branch has no commits")
        return "", ""

    if src_hash == target_hash:
        print("Already up to date.")
        return "", ""

    return src_hash, target_hash


def _load_trees(mgit_dir, src_hash: str, target_hash: str) -> tuple[dict | None, dict | None]:
    src_commit = load_commit(mgit_dir, src_hash)
    target_commit = load_commit(mgit_dir, target_hash)

    if not src_commit or not target_commit:
        print("error: failed to load commits")
        return None, None

    src_tree = load_tree(mgit_dir, src_commit["tree"])
    target_tree = load_tree(mgit_dir, target_commit["tree"])

    if src_tree is None or target_tree is None:
        print("error: failed to load trees")
        return None, None

    return src_tree, target_tree


def _merge_trees(src_tree: dict, target_tree: dict) -> tuple[dict, list]:
    merged = dict(src_tree)
    conflicts = []

    for path, blob in target_tree.items():
        if path in src_tree and src_tree[path] != blob:
            conflicts.append(path)
        else:
            merged[path] = blob

    return merged, conflicts


def _print_conflicts(conflicts: list) -> None:
    print("error: merge failed due to conflicts:")
    for path in conflicts:
        print(f"        both modified:   {path}")
    print("\nResolve conflicts manually before merging again.")


def _update_workspace(mgit_dir, tree: dict) -> None:
    for file_path, blob_hash in tree.items():
        blob_path = mgit_dir / "objects/blobs" / blob_hash
        if not blob_path.exists():
            print(f"error: missing blob {blob_hash}")
            return
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob_path.read_bytes())
