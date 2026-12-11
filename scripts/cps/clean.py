"""Free the disk space old builds hold: the motion-check movies earlier versions kept by default.

    ./cps clean FOLDER [FOLDER...]          list every motion-check.mp4 under the folders, with sizes
    ./cps clean FOLDER [FOLDER...] --yes    delete them (the motion strip and motion-check.json stay)

A movie is rebuildable at any time with `./cps build SPEC --out OUT --movie --keep-movie`.
"""
from __future__ import annotations

import argparse
from pathlib import Path


def movies(roots: list[Path]) -> list[Path]:
    return sorted({p for r in roots for p in Path(r).rglob("motion-check.mp4") if p.is_file()})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folders", nargs="+", type=Path)
    ap.add_argument("--yes", action="store_true", help="delete them (otherwise only list)")
    a = ap.parse_args(argv)
    found = movies(a.folders)
    total = sum(p.stat().st_size for p in found)
    for p in found:
        print(f"{p.stat().st_size / 1e6:8.0f} MB  {p}")
    print(f"{len(found)} movies, {total / 1e9:.2f} GB" + ("" if a.yes else " - add --yes to delete them"))
    if a.yes:
        for p in found:
            p.unlink()
        print(f"deleted {len(found)} movies, freed {total / 1e9:.2f} GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
