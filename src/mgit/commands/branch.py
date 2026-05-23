import re

from ..utils import get_mgit_dir_path
from ..refs import get_head_data, read_head_ref
from ..storage.commits import load_commit

_VALID_BRANCH = re.compile(r'^[a-zA-Z0-9_][a-zA-Z0-9_\-]*$')


def mgit_branch(branch_name: str = "", mode: str = "", verbose: bool = False) -> bool:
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

    if not branch_name:
        return _list_branches(mgit_dir, head_content, verbose)

    if not _VALID_BRANCH.match(branch_name):
        print(f"fatal: '{branch_name}' is not a valid branch name")
        return False

    branch_path = mgit_dir / f"refs/heads/{branch_name}"

    if mode == "-m":
        return _rename_branch(mgit_dir, branch_name, branch_path, head_file, head_content)
    elif mode == "-d":
        return _delete_branch(mgit_dir, branch_name, branch_path, head_content)
    else:
        return _create_branch(mgit_dir, branch_name, branch_path, head_content)


def _list_branches(mgit_dir, head_content: str, verbose: bool = False) -> bool:
    heads_dir = mgit_dir / "refs/heads"
    current_ref = read_head_ref(head_content)
    current_branch = current_ref.split("/")[-1] if current_ref else None

    for branch_file in sorted(heads_dir.iterdir()):
        if not branch_file.is_file():
            continue
        marker = "* " if branch_file.name == current_branch else "  "
        if verbose:
            commit_hash = branch_file.read_text().strip()
            if commit_hash:
                commit = load_commit(mgit_dir, commit_hash)
                msg = commit.get("message", "") if commit else ""
                print(f"{marker}{branch_file.name:<20} {commit_hash[:7]} {msg}")
            else:
                print(f"{marker}{branch_file.name:<20} (no commits)")
        else:
            print(f"{marker}{branch_file.name}")
    return True


def _rename_branch(mgit_dir, branch_name, branch_path, head_file, head_content) -> bool:
    if not head_content.startswith("ref: "):
        print("fatal: HEAD is detached, cannot rename branch")
        return False
    ref_path = head_content[5:].strip()
    old_branch_file = mgit_dir / ref_path
    if not old_branch_file.exists():
        print(f"error: branch file '{ref_path}' not found")
        return False
    try:
        old_branch_file.rename(branch_path)
        head_file.write_text(f"ref: refs/heads/{branch_name}\n", encoding="utf-8")
        print(f"Renamed branch to '{branch_name}'.")
        return True
    except Exception as e:
        print(f"error: {e}")
        return False


def _delete_branch(mgit_dir, branch_name, branch_path, head_content) -> bool:
    if not branch_path.exists():
        print(f"error: branch '{branch_name}' not found")
        return False

    heads_dir = mgit_dir / "refs/heads"
    if len([b for b in heads_dir.iterdir() if b.is_file()]) <= 1:
        print("error: cannot delete the last branch")
        return False

    current_branch = None
    if head_content.startswith("ref: "):
        current_branch = head_content[5:].strip().split("/")[-1]

    if current_branch == branch_name:
        print(f"error: cannot delete branch '{branch_name}' that is currently checked out")
        return False

    try:
        branch_path.unlink()
        print(f"Deleted branch {branch_name}.")
        return True
    except Exception as e:
        print(f"error: {e}")
        return False


def _create_branch(mgit_dir, branch_name, branch_path, head_content) -> bool:
    if branch_path.exists():
        print(f"fatal: a branch named '{branch_name}' already exists")
        return False
    commit_hash, _ = get_head_data(mgit_dir, head_content)
    try:
        branch_path.parent.mkdir(parents=True, exist_ok=True)
        branch_path.write_text(commit_hash + "\n", encoding="utf-8")
        print(f"Branch '{branch_name}' created.")
        return True
    except Exception as e:
        print(f"error: {e}")
        return False
