from pathlib import Path

from ..utils import get_mgit_dir_path
from ..refs import get_head_data
from ..storage.blobs import hash_file_sha1
from ..storage.commits import load_commit
from ..storage.trees import load_tree
from ..index import read_index
from ..ignore import load_mgit_ignore, is_ignored


def mgit_status(short: bool = False) -> bool:
    """Display the current repository status.

    -s / --short: compact two-column format (XY filename).
    """
    mgit_dir = get_mgit_dir_path()
    if not mgit_dir.exists():
        print("fatal: not a mgit repository (or any of the parent directories)")
        return False

    head_file = mgit_dir / "HEAD"
    if not head_file.exists():
        print("fatal: HEAD not found. Run 'mgit init' first.")
        return False

    head_content = head_file.read_text().strip()
    index_data = read_index(mgit_dir) or {}
    head_tree = _get_head_tree(mgit_dir, head_content)

    if short:
        _show_short_status(mgit_dir, index_data, head_tree)
    else:
        _show_branch_status(head_content)
        has_staged = _show_staged_changes(index_data, head_tree)
        has_unstaged = _show_not_staged_changes(index_data)
        has_untracked = _show_untracked_files(mgit_dir, index_data)
        if not has_staged and not has_unstaged and not has_untracked:
            print("\nnothing to commit, working tree clean")
    return True


def _get_head_tree(mgit_dir, head_content: str) -> dict:
    commit_hash, _ = get_head_data(mgit_dir, head_content)
    if not commit_hash:
        return {}
    commit = load_commit(mgit_dir, commit_hash)
    if not commit:
        return {}
    return load_tree(mgit_dir, commit["tree"]) or {}


def _show_branch_status(head_content: str) -> None:
    if head_content.startswith("ref:"):
        current_branch = head_content.split(" ")[1].split("/")[-1]
        print(f"On branch {current_branch}")
    else:
        print("HEAD detached at " + head_content[:7])


def _show_staged_changes(index_data: dict, head_tree: dict) -> bool:
    staged = []
    for file_path, blob_hash in index_data.items():
        if file_path not in head_tree:
            staged.append(("new file", file_path))
        elif head_tree[file_path] != blob_hash:
            staged.append(("modified", file_path))

    if staged:
        print("\nChanges to be committed:")
        for label, path in staged:
            print(f"        {label}:   {path}")
    return bool(staged)


def _show_not_staged_changes(index_data: dict) -> bool:
    changes = []
    for file_path, staged_hash in index_data.items():
        path = Path(file_path)
        if not path.exists():
            changes.append(("deleted", file_path))
        elif hash_file_sha1(path.read_bytes()) != staged_hash:
            changes.append(("modified", file_path))

    if changes:
        print("\nChanges not staged for commit:")
        for label, path in changes:
            print(f"        {label}:   {path}")
    return bool(changes)


def _show_untracked_files(mgit_dir, index_data: dict) -> bool:
    tracked_files = set(index_data.keys())
    ignore_patterns = load_mgit_ignore(mgit_dir)
    untracked = []

    for path in Path(".").rglob("*"):
        if not path.is_file():
            continue
        if ".mgit" in path.parts:
            continue
        normalized = str(path)
        if normalized in tracked_files or is_ignored(path, ignore_patterns):
            continue
        untracked.append(normalized)

    if untracked:
        print("\nUntracked files:")
        for path in untracked:
            print(f"        {path}")
    return bool(untracked)


def _show_short_status(mgit_dir, index_data: dict, head_tree: dict) -> None:
    """Compact XY format: X = staged status, Y = unstaged status."""
    ignore_patterns = load_mgit_ignore(mgit_dir)
    tracked_files = set(index_data.keys())

    # Compute staged (X) column vs HEAD
    staged_col: dict[str, str] = {}
    for file_path, blob_hash in index_data.items():
        if file_path not in head_tree:
            staged_col[file_path] = "A"
        elif head_tree[file_path] != blob_hash:
            staged_col[file_path] = "M"
        else:
            staged_col[file_path] = " "

    # Compute unstaged (Y) column vs index
    unstaged_col: dict[str, str] = {}
    for file_path, staged_hash in index_data.items():
        path = Path(file_path)
        if not path.exists():
            unstaged_col[file_path] = "D"
        elif hash_file_sha1(path.read_bytes()) != staged_hash:
            unstaged_col[file_path] = "M"
        else:
            unstaged_col[file_path] = " "

    for file_path in sorted(set(staged_col) | set(unstaged_col)):
        x = staged_col.get(file_path, " ")
        y = unstaged_col.get(file_path, " ")
        if x != " " or y != " ":
            print(f"{x}{y} {file_path}")

    for path in sorted(Path(".").rglob("*")):
        if not path.is_file() or ".mgit" in path.parts:
            continue
        normalized = str(path)
        if normalized not in tracked_files and not is_ignored(path, ignore_patterns):
            print(f"?? {normalized}")
