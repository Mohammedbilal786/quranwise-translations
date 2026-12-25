#!/usr/bin/env python3
"""Command line for the translation data checks.

    python3 tools/qwt.py check                 # report on every edition
    python3 tools/qwt.py check ku-amin fa-taji # ...or just these
    python3 tools/qwt.py normalise             # apply the mechanical fixes
    python3 tools/qwt.py normalise --dry-run   # ...show what would change
    python3 tools/qwt.py convert <in.json> <edition>   # QUL export -> repo file
    python3 tools/qwt.py versions              # regenerate versions.json
    python3 tools/qwt.py versions --check      # ...fail if it is out of date
    python3 tools/qwt.py site <folder>         # what data.quranwise.app serves

`check` exits non-zero on any new blocker-severity finding, which is what
makes it usable from CI; --strict also fails on the known backlog. `convert`
refuses to write on a blocker.

Needs nothing but the standard library.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import qwtrans as Q

SEVERITY_ORDER = {"blocker": 0, "review": 1, "normalised": 2}
MARK = {"blocker": "FAIL", "review": "WARN", "normalised": "OK  "}


def _selected(names: list[str]) -> list[Path]:
    if not names:
        return Q.editions()
    picked = []
    for name in names:
        path = Q.TRANSLATIONS / f"{name.removesuffix('.json')}.json"
        if not path.exists():
            sys.exit(f"no such edition: {path.name}")
        picked.append(path)
    return picked


def _verse_summary(verses: list[str], limit: int = 12) -> str:
    shown = ", ".join(verses[:limit])
    if len(verses) > limit:
        shown += f", ... (+{len(verses) - limit} more)"
    return shown


# --------------------------------------------------------------------------

def cmd_check(args) -> int:
    allow = Q.allowlist()
    baseline = {} if args.strict else Q.known_issues()
    heuristics = {} if args.strict else Q.heuristic_baseline()
    blockers = reviews = accepted = settled = 0
    clean: list[str] = []

    for path in _selected(args.editions):
        name = path.stem
        data = Q.load(path)
        allowed = allow.get(name, {}).get("allow", [])
        findings = Q.check_edition(name, data, allowed)

        # The corpus-level heuristics are reported only where they have MOVED.
        # Each is a standing observation about an edition's house style as much
        # as a defect report, so reprinting the same hundred-odd verses every
        # run would teach everyone to skip the output. See Q.HEURISTIC_CHECKS.
        kept = []
        for f in findings:
            if f.check not in Q.HEURISTIC_CHECKS:
                kept.append(f)
                continue
            seen = set(heuristics.get(name, {}).get(f.check, {}).get("verses", []))
            fresh = [v for v in f.verses if v not in seen]
            if not fresh:
                settled += 1
                continue
            if seen:
                f.detail += f" -- plus {len(seen)} already in the heuristics baseline"
            f.verses = fresh
            kept.append(f)
        findings = kept

        if not findings:
            clean.append(name)
            continue

        findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.check))
        print(f"\n{name}  ({len(data)} verses)")
        for f in findings:
            # A blocker counts against the build only where it is new: a verse
            # not already recorded in the baseline for this edition and check.
            known = set(baseline.get(name, {}).get(f.check, {}).get("verses", []))
            new_verses = [v for v in f.verses if v not in known]
            if f.severity == "blocker":
                if new_verses:
                    blockers += 1
                else:
                    accepted += 1
            elif f.severity == "review":
                reviews += 1
            mark = MARK[f.severity]
            if f.severity == "blocker" and not new_verses:
                mark = "KNOWN"
            print(f"  {mark}  {f.check}  [{f.count}]")
            if f.detail:
                print(f"        {f.detail}")
            print(f"        {_verse_summary(f.verses)}")

    print()
    print(f"{len(clean)} clean, {blockers} new blocking finding(s), "
          f"{accepted} accepted in the baseline, {reviews} needing review")
    if settled:
        print(f"{settled} heuristic finding(s) unchanged from the baseline, not listed")
    if clean and args.verbose:
        print("clean: " + ", ".join(clean))
    if blockers:
        print("\nNew blocking findings need a fresh export from QUL or a content")
        print("decision; they are never auto-repaired. See tools/README.md.")
    if accepted and not args.strict:
        print("\nFindings marked KNOWN are recorded in tools/known-issues.json.")
        print("Run with --strict to fail on those too.")
    return 1 if blockers else 0


def cmd_normalise(args) -> int:
    total_files = total_verses = 0

    for path in _selected(args.editions):
        data = Q.load(path)
        fixed, changed = Q.normalise_edition(data, path.stem)
        if not changed:
            continue
        total_files += 1
        total_verses += changed
        print(f"{path.stem:20} {changed:5} verse(s) normalised")
        if not args.dry_run:
            Q.dump(path, fixed)

    verb = "would change" if args.dry_run else "changed"
    print(f"\n{verb} {total_verses} verse(s) across {total_files} edition(s)")
    if args.dry_run:
        print("(dry run -- nothing written)")
    return 0


def cmd_convert(args) -> int:
    """Convert a QUL `simple.json` export into this repo's file shape.

    QUL gates every download behind sign-in and offers no API, so the export has
    to be downloaded by hand first; this takes the file from disk.
    """
    source = Path(args.source)
    raw = json.loads(source.read_text(encoding="utf-8"))

    # QUL ships either a flat {"1:1": "text"} map or a nested per-surah array.
    if isinstance(raw, dict):
        data = {k: {"t": v["t"] if isinstance(v, dict) else v} for k, v in raw.items()}
    elif isinstance(raw, list):
        data = {}
        for surah_index, verses in enumerate(raw, start=1):
            for ayah_index, text in enumerate(verses, start=1):
                data[f"{surah_index}:{ayah_index}"] = {"t": text}
    else:
        sys.exit("unrecognised export shape: expected an object or an array")

    data, changed = Q.normalise_edition(data, args.edition)
    print(f"normalised {changed} verse(s) on import")

    allow = Q.allowlist().get(args.edition, {}).get("allow", [])
    findings = Q.check_edition(args.edition, data, allow)
    blocking = [f for f in findings if f.severity == "blocker"]

    for f in sorted(findings, key=lambda f: SEVERITY_ORDER[f.severity]):
        print(f"  {MARK[f.severity]}  {f.check}  [{f.count}]  {f.detail}")
        print(f"        {_verse_summary(f.verses)}")

    if blocking and not args.force:
        print("\nRefusing to write: fix the blocking findings at the source, or")
        print("pass --force if the gap is genuinely upstream and documented.")
        return 1

    target = Q.TRANSLATIONS / f"{args.edition}.json"
    Q.dump(target, data)
    print(f"\nwrote {target.relative_to(Q.REPO)}  ({len(data)} verses)")
    return 0


def cmd_versions(args) -> int:
    """Regenerate versions.json, the manifest the app revalidates against.

    Every data change must land with this file regenerated, or phones that
    already cached the old copy will never be told to fetch the new one --
    which is the whole bug this manifest exists to close (quranwise#73).
    CI runs `--check` so that cannot be forgotten.
    """
    current = Q.read_versions()
    fresh = Q.build_versions()

    added = sorted(set(fresh) - set(current))
    removed = sorted(set(current) - set(fresh))
    changed = sorted(k for k in fresh.keys() & current.keys() if fresh[k] != current[k])

    for name in added:
        print(f"  added    {name}  {fresh[name]}")
    for name in removed:
        print(f"  removed  {name}")
    for name in changed:
        print(f"  changed  {name}  {current[name]} -> {fresh[name]}")

    if not (added or removed or changed):
        print(f"versions.json is up to date ({len(fresh)} files)")
        return 0

    if args.check:
        print("\nversions.json is out of date. Run `python3 tools/qwt.py versions`")
        print("and commit the result alongside the data change, or readers who")
        print("already cached these files will keep serving the old copy.")
        return 1

    Q.write_versions(fresh)
    print(f"\nwrote versions.json ({len(fresh)} files)")
    return 0


def cmd_site(args) -> int:
    """Copy the files in versions.json, and that list, into an empty folder.

    Nothing else in this repo is published: not the tools, the known issues or
    the READMEs. The app checks each file against the list, so one that is not
    the file listed would be refused by every phone: stop here instead.
    """
    versions = Q.read_versions()
    if versions != Q.build_versions():
        print("versions.json does not match the files. Run `python3 tools/qwt.py versions`")
        return 1
    out = Path(args.folder)
    if out.exists() and any(out.iterdir()):
        print(f"{out} is not empty")
        return 1
    for name in [*versions, "versions.json"]:
        source = Q.REPO / name
        if source.is_symlink():
            print(f"{name} is a symbolic link, not a file")
            return 1
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    print(f"{len(versions)} files and versions.json are in {out}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="qwt.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", help="report defects across the editions")
    p.add_argument("editions", nargs="*", help="edition names; default is all of them")
    p.add_argument("-v", "--verbose", action="store_true", help="also list the clean editions")
    p.add_argument("--strict", action="store_true",
                   help="ignore tools/known-issues.json and fail on the whole backlog")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("normalise", help="apply the mechanical fixes in place")
    p.add_argument("editions", nargs="*")
    p.add_argument("-n", "--dry-run", action="store_true")
    p.set_defaults(fn=cmd_normalise)

    p = sub.add_parser("convert", help="QUL simple.json export -> repo file")
    p.add_argument("source", help="path to the downloaded QUL export")
    p.add_argument("edition", help="edition name, e.g. ku-amin")
    p.add_argument("--force", action="store_true",
                   help="write even with blocking findings (documented upstream gaps only)")
    p.set_defaults(fn=cmd_convert)

    p = sub.add_parser("versions", help="regenerate the versions.json manifest")
    p.add_argument("--check", action="store_true",
                   help="report and exit non-zero instead of writing; used by CI")
    p.set_defaults(fn=cmd_versions)

    p = sub.add_parser("site", help="gather what data.quranwise.app serves")
    p.add_argument("folder", help="a new or empty folder")
    p.set_defaults(fn=cmd_site)

    args = parser.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
