import sys

from .commands.init import mgit_init
from .commands.add import mgit_add
from .commands.commit import mgit_commit
from .commands.help import mgit_help
from .commands.status import mgit_status
from .commands.diff import mgit_diff
from .commands.branch import mgit_branch
from .commands.checkout import mgit_checkout
from .commands.merge import mgit_merge


def main() -> None:
    if len(sys.argv) == 1:
        mgit_help()
        return

    cmd = sys.argv[1]
    args = sys.argv[2:]

    match cmd:
        case "init":
            mgit_init()

        case "status":
            short = "-s" in args or "--short" in args
            mgit_status(short=short)

        case "help":
            mgit_help()

        case "add":
            all_flag = "-A" in args or "--all" in args
            files = [f for f in args if not f.startswith("-")]
            if not files and not all_flag:
                print("Nothing specified. Did you mean 'mgit add .'?")
            else:
                mgit_add(files, all_changes=all_flag)

        case "commit":
            all_flag = "-a" in args or "--all" in args
            if "-m" not in args:
                print("error: switch `-m` with a message argument")
            else:
                idx = args.index("-m")
                if idx + 1 >= len(args):
                    print("error: missing commit message after -m")
                else:
                    mgit_commit(message=args[idx + 1], all_changes=all_flag)

        case "diff":
            files = [f for f in args if not f.startswith("-")]
            mgit_diff(files)

        case "branch":
            verbose = "-v" in args or "--verbose" in args
            action = next((a for a in args if a in ("-m", "-d")), "")
            names = [a for a in args if not a.startswith("-")]

            if not action and not names:
                mgit_branch(verbose=verbose)
            elif action:
                if not names:
                    print(f"usage: mgit branch {action} <name>")
                else:
                    mgit_branch(names[0], action)
            else:
                mgit_branch(names[0])

        case "checkout":
            if not args:
                print("usage: mgit checkout [-b] <branch>")
            elif args[0] == "-b":
                if len(args) < 2:
                    print("usage: mgit checkout -b <branch>")
                else:
                    mgit_checkout(args[1], create=True)
            else:
                mgit_checkout(args[0])

        case "merge":
            if not args:
                print("usage: mgit merge <branch>")
            else:
                mgit_merge(args[0])

        case _:
            print(f"mgit: '{cmd}' is not a mgit command. See 'mgit help'.")


if __name__ == "__main__":
    main()
