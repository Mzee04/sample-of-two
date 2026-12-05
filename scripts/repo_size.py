"""Count lines in tracked NetworkX text files at the checked-out commit."""

import subprocess
from pathlib import Path

from sot.io import write_json


def main():
    root = Path.cwd()
    checkout = root / "work/networkx"
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=checkout).split(b"\0")
    lines, counted = 0, 0
    for entry in filter(None, tracked):
        path = checkout / entry.decode()
        if path.is_symlink() or not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" not in data:
            lines += len(data.splitlines())
            counted += 1
    write_json(root / "results/repo_size.json", {
        "repository": "networkx/networkx", "sha": rev, "tracked_text_files": counted,
        "lines": lines, "method": "git ls-files -z, non-binary regular files, byte splitlines",
    })
    if lines < 50_000:
        raise SystemExit("NetworkX checkout did not reach the required repository size")


if __name__ == "__main__":
    main()
