from pathlib import Path


def read_head_ref(head_content: str) -> str | None:
    if head_content.startswith("ref: "):
        return head_content[5:].strip()
    return None


def read_branch(mgit_dir: Path, ref_path) -> str:
    ref_file = mgit_dir / ref_path
    if not ref_file.exists():
        return ""
    return ref_file.read_text().strip()


def get_head_data(mgit_dir: Path, head_content: str) -> tuple[str, str | None]:
    ref_path = read_head_ref(head_content)
    if ref_path:
        commit_hash = read_branch(mgit_dir, ref_path)
    else:
        commit_hash = head_content.strip()
    return commit_hash, ref_path
