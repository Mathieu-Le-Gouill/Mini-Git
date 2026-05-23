from pathlib import Path


def load_mgit_ignore(mgit_dir: Path) -> set[str]:
    ignore_file = mgit_dir.parent / ".mgitignore"
    patterns: set[str] = {".mgitignore"}
    if not ignore_file.exists():
        return patterns
    for line in ignore_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            patterns.add(line)
    return patterns


def is_ignored(path: Path, ignore_patterns: set[str]) -> bool:
    return any(pat in str(path) for pat in ignore_patterns)
