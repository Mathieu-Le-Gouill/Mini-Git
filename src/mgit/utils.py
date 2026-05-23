from pathlib import Path


def get_mgit_dir_path() -> Path:
    return Path.cwd() / ".mgit"
