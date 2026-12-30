"""Copies Kanchy into the Herdr app's folder. Nothing switches by itself.

    python install.py
    herdr-app do layout.switch --name aura

If you already have a different file under one of these names, nothing is copied and the names are
listed. `python install.py --replace` moves yours aside first, into <Herdr folder>/replaced-<time>.
Keys are only added: a key you already use keeps its binding.
Go back with `herdr-app do layout.switch --name main`.
"""

import filecmp
import json
import os
import shutil
import sys
import time

REPO = os.path.dirname(os.path.abspath(__file__))


def files(path):
    """The files under `path`, relative to it; [""] when `path` is a file."""
    if os.path.isfile(path):
        return [""]
    return [os.path.relpath(os.path.join(folder, name), path) for folder, _, names in os.walk(path) for name in names]


def same(ours, theirs):
    """Is every file of ours already there? Herdr may have added files of its own."""
    pairs = [(os.path.join(ours, f), os.path.join(theirs, f)) if f else (ours, theirs) for f in files(ours)]
    return all(os.path.isfile(b) and filecmp.cmp(a, b, shallow=False) for a, b in pairs)


def add_keys(home):
    path = os.path.join(home, "keys.json")
    if not os.path.exists(path):
        # A file with only our keys would count as yours, and Herdr's own shortcuts would never be written.
        print("no keys.json yet: open Herdr once, then run this again to add the keys")
        return
    with open(path, encoding="utf-8") as f:
        keys = json.load(f)
    with open(os.path.join(REPO, "keys.json"), encoding="utf-8") as f:
        added = json.load(f)
    before = json.dumps(keys)
    for section, bindings in added.items():
        have = keys.setdefault(section, {})
        for key, command in bindings.items():
            if have.setdefault(key, command) != command:
                print(f"kept your binding for {key} in {section}")
    if json.dumps(keys) == before:
        return
    with open(path + ".new", "w", encoding="utf-8", newline="\n") as f:
        json.dump(keys, f, indent=2)
    os.replace(path + ".new", path)


def install(home, replace=False):
    # mods first, so the layout never names one that is missing
    parts = [f"{folder}/{name}" for folder in ("mods", "themes", "layouts")
             for name in sorted(os.listdir(os.path.join(REPO, folder)))]
    new = [p for p in parts if not same(os.path.join(REPO, p), os.path.join(home, p))]
    taken = [p for p in new if os.path.exists(os.path.join(home, p))]
    if taken and not replace:
        print("nothing copied. You already have your own version of:", *taken, sep="\n  ")
        print("run again with --replace to move those aside and install these")
        return 1
    aside = os.path.join(home, f"replaced-{time.strftime('%Y%m%d-%H%M%S')}")
    for part in taken:
        os.makedirs(os.path.dirname(os.path.join(aside, part)), exist_ok=True)
        shutil.move(os.path.join(home, part), os.path.join(aside, part))
    if taken:
        print(f"moved {len(taken)} of yours to {aside}")
    for part in new:
        source, target = os.path.join(REPO, part), os.path.join(home, part)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if os.path.isdir(source):
            shutil.copytree(source, target)
        else:
            shutil.copyfile(source, target)
    add_keys(home)
    print(f"installed into {home}")
    print("show it with: herdr-app do layout.switch --name aura")
    return 0


if __name__ == "__main__":
    unknown = [a for a in sys.argv[1:] if a != "--replace"]
    if unknown:
        sys.exit(__doc__)
    sys.exit(install(os.environ.get("HERDR_APP_HOME") or os.path.expanduser("~/.config/herdr-app"), "--replace" in sys.argv))
