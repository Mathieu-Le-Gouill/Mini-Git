import shutil

from ..utils import get_mgit_dir_path


def mgit_init() -> bool:
    """
    Initialize a minimal mgit repository in the current folder.
    """
    git_dir = get_mgit_dir_path()

    if git_dir.exists():
        print("A mgit repository already exists. Reinitializing...")
        shutil.rmtree(git_dir)

    try:
        (git_dir / "objects").mkdir(parents=True, exist_ok=True)
        for subdir in ["blobs", "trees", "commits"]:
            (git_dir / f"objects/{subdir}").mkdir(parents=True, exist_ok=True)

        (git_dir / "refs" / "heads").mkdir(parents=True, exist_ok=True)
        (git_dir / "refs" / "heads" / "master").write_text("", encoding="utf-8")
        (git_dir / "HEAD").write_text("ref: refs/heads/master\n", encoding="utf-8")
        (git_dir / "index.json").write_text("{}", encoding="utf-8")

        print("The mgit repository has been successfully created.")
        return True
    except Exception as e:
        print(f"Error during the mgit repository initialization: {e}")
        return False