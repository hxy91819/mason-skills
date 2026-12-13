"""Read-only, content-free inventory of removed lines between two Git commits."""

import argparse
from collections import Counter
import json
import os
import re
import subprocess


def git(*args):
    return subprocess.check_output(["git", *args])


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip().decode()


def removals(base, head):
    # Disable rename detection so moving a rule never erases the old entry point.
    records = git("diff", "--raw", "-z", "--no-abbrev", "--no-renames",
                  "--ignore-submodules=none", base, head, "--").split(b"\0")
    for entry, name in zip(records[::2], records[1::2]):
        old, new, before, after, status = entry[1:].decode().split()
        if status == "A":
            continue
        item = {"path": os.fsdecode(name), "old_mode": old, "new_mode": new}
        if status == "D":
            yield dict(item, kind="deleted", old_lines="all")
        elif old != new:
            yield dict(item, kind="mode_or_type", old_lines="inspect")
        elif old == "160000":
            yield dict(item, kind="submodule", old_lines="inspect")
        else:
            patch = git("diff", "-U0", "--no-color", "--no-ext-diff", "--no-textconv",
                        "--no-indent-heuristic", before, after)
            hunks = re.findall(rb"^@@ -(\d+)(?:,(\d+))? \+", patch, re.MULTILINE)
            if not hunks:
                yield dict(item, kind="opaque", old_lines="inspect")
                continue
            lines = [[int(start), int(count or b"1")] for start, count in hunks if count != b"0"]
            if lines:
                yield dict(item, kind="edited", old_lines=lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("head")
    args = parser.parse_args()
    base, head = commit(args.base), commit(args.head)
    items = list(removals(base, head))
    print(json.dumps({"base": base, "head": head, "paths": len(items),
                      "by_kind": Counter(row["kind"] for row in items),
                      "range_format": "[old_start, removed_count]", "items": items},
                     indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
