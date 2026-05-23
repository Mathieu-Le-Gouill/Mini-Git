import hashlib
import difflib


def hash_file_sha1(content: bytes) -> str:
    return hashlib.sha1(content).hexdigest()


def str_diff(str1: str, str2: str) -> str:
    diff = difflib.unified_diff(str1.splitlines(), str2.splitlines(), lineterm="")
    return "\n".join(
        line for line in diff
        if line.startswith(("+", "-", "@")) and not line.startswith(("+++", "---"))
    )
