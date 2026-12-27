#!/usr/bin/env python3
"""Translators' notes (footnotes) from QuranEnc.com, one file per translation.

    python3 tools/qwnotes.py fetch <edition> --cache DIR   # download, politely, once
    python3 tools/qwnotes.py build <edition> --cache DIR   # write translation-notes/<edition>.json
    python3 tools/qwnotes.py check [--cache DIR]           # what CI runs; with --cache, also
                                                           # compares with the raw download
    python3 tools/qwnotes.py review <edition> --out DIR    # the owner's approval page (HTML)
    python3 tools/qwnotes.py outdated                      # has QuranEnc published a new version?

The rule everything here serves: NO CHARACTER OF A NOTE OR A TRANSLATION IS
CHANGED. A note is QuranEnc's `footnotes` string for the ayah, whole and
unsplit. translations/*.json is only ever read. See "translation-notes/" in
the README for the file format and why it is a separate file.

Needs nothing but the standard library.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import json
import random
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import qwtrans as Q

API = "https://quranenc.com/api/v1"
# Deliberately generic: a request says nothing about who is asking.
USER_AGENT = "Mozilla/5.0"
PAUSE_SECONDS = 1.5

# Our edition name -> QuranEnc's key. Listing one here does not publish it: a
# translation gets a notes file only when the owner has approved its page.
SOURCES = {
    "en-sahih": "english_saheeh",
}
# Fetched from QuranEnc whole, so their notes are already in translations/
# (field `f`, markers in `t`) and they need no notes file. Key and version as
# in the README; `review` and `outdated` cover them too. Only what the current
# app asks for: ka-rwwad (Georgian 1.0.7) is kept for older versions of the app.
OWN_NOTES = {
    "ka-rwwad-108": ("georgian_rwwad", "1.0.8"),
    "ro-islam4ro": ("romanian_project", "1.0.4"),
}

NOTES = Q.REPO / "translation-notes"
SCHEMA = 1
# \d takes every script's digits: some translations use their own.
MARKER = re.compile(r"\[\d+\]")
NOTE_START = re.compile(r"^\[\d+\]", re.MULTILINE)


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        if response.status != 200:
            sys.exit(f"HTTP {response.status} from {url}")
        return response.read()


def _cached(path: Path, url: str) -> bytes:
    """The bytes QuranEnc served, from disk if they were ever fetched."""
    if path.exists():
        return path.read_bytes()
    body = _get(url)
    json.loads(body)  # an error page must not be cached as data
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    time.sleep(PAUSE_SECONDS)
    return body


def cmd_fetch(args) -> int:
    key = SOURCES[args.edition]
    cache = Path(args.cache)
    _cached(cache / "list.json", f"{API}/translations/list")
    for surah in range(1, 115):
        _cached(cache / key / f"{surah}.json", f"{API}/translation/sura/{key}/{surah}")
    print(f"{key}: the list and 114 surahs are in {cache}")
    return 0


# --------------------------------------------------------------------------
# Raw download -> notes file
# --------------------------------------------------------------------------

def read_raw(cache: Path, key: str) -> dict[str, dict]:
    """What QuranEnc served, keyed "surah:ayah". Stops if any ayah is missing."""
    raw = {}
    for surah in range(1, 115):
        for row in json.loads((cache / key / f"{surah}.json").read_bytes())["result"]:
            raw[f"{row['sura']}:{row['aya']}"] = row
    if list(raw) != Q.CANONICAL_KEYS:
        sys.exit(f"{key}: the download is not the 6,236 ayahs in order")
    return raw


def utf16(text: str) -> int:
    """Length as JavaScript counts it."""
    return len(text.encode("utf-16-le")) // 2


def text_hash(text: str) -> str:
    """FNV-1a over UTF-16 code units. The app has the same function."""
    value = 0x811C9DC5
    data = text.encode("utf-16-le")
    for i in range(0, len(data), 2):
        value = ((value ^ int.from_bytes(data[i:i + 2], "little")) * 0x01000193) & 0xFFFFFFFF
    return f"{value:08x}"


def place(ours: str, theirs: str) -> list[list]:
    """Where each of QuranEnc's markers goes in OUR text: [position, marker].

    Only where the two texts are identical once the markers are out. Otherwise
    every position is null, and the app shows the note under the ayah: a spot
    is never guessed (owner, 2026-12-24).
    """
    markers = list(MARKER.finditer(theirs))
    if MARKER.sub("", theirs) != ours:
        return [[None, m.group()] for m in markers]
    placed, removed = [], 0
    for m in markers:
        placed.append([utf16(theirs[:m.start()]) - removed, m.group()])
        removed += utf16(m.group())
    return placed


def put_back(ours: str, marks: list[list]) -> str:
    """Our text with the markers back in: QuranEnc's text, if `place` was right."""
    data, out, at = ours.encode("utf-16-le"), b"", 0
    for position, marker in marks:
        out += data[at * 2:position * 2] + marker.encode("utf-16-le")
        at = position
    return (out + data[at * 2:]).decode("utf-16-le")


def digest(pairs) -> str:
    """sha256 over (ayah, text) pairs, in order, every byte of the text included."""
    h = hashlib.sha256()
    for key, text in pairs:
        h.update(f"{key}\0{text}\0".encode("utf-8"))
    return h.hexdigest()


def is_placed(entry: dict) -> bool:
    return all(position is not None for position, _ in entry["m"])


def cmd_build(args) -> int:
    key, cache = SOURCES[args.edition], Path(args.cache)
    listed = next(t for t in json.loads((cache / "list.json").read_bytes())["translations"] if t["key"] == key)
    raw = read_raw(cache, key)
    ours = Q.load(Q.TRANSLATIONS / f"{args.edition}.json")
    notes = {}
    for ayah, row in raw.items():
        if row["footnotes"]:
            notes[ayah] = {
                "f": row["footnotes"],
                "m": place(ours[ayah]["t"], row["translation"]),
                "h": text_hash(ours[ayah]["t"]),
            }
    fetched = datetime.date.fromtimestamp((cache / "list.json").stat().st_mtime)
    data = {
        "schema": SCHEMA,
        "edition": args.edition,
        "source": {
            "site": "QuranEnc.com",
            "key": key,
            "title": listed["title"],
            "description": listed["description"],
            "version": listed["version"],
            "lastUpdate": listed["last_update"],
            "fetched": fetched.isoformat(),
            # Both taken from the raw download, never from `notes`.
            "notesSha256": digest((k, r["footnotes"]) for k, r in raw.items() if r["footnotes"]),
            "textSha256": digest((k, raw[k]["translation"]) for k, e in notes.items() if is_placed(e)),
        },
        "dir": listed["direction"],
        "notes": notes,
    }
    NOTES.mkdir(exist_ok=True)
    path = NOTES / f"{args.edition}.json"
    Q.dump(path, data)
    print(f"wrote {path.relative_to(Q.REPO)}: {len(notes)} ayahs, {path.stat().st_size:,} bytes")
    return 0


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------

def mismatched(text_markers: list[str], notes: str) -> bool:
    return text_markers != NOTE_START.findall(notes)


def check_file(path: Path, cache: Path | None) -> list[str]:
    data = Q.load(path)
    source, notes = data["source"], data["notes"]
    ours = Q.load(Q.TRANSLATIONS / f"{path.stem}.json")
    wrong = []
    if data["schema"] != SCHEMA or data["edition"] != path.stem or source["key"] != SOURCES.get(path.stem):
        wrong.append("schema, edition or key is not what this file should have")
    if list(notes) != [k for k in Q.CANONICAL_KEYS if k in notes]:
        wrong.append("an ayah reference is not valid, or out of order")
        return wrong
    if any(entry.get("f") for entry in ours.values()):
        # Installed apps print any `f` in full under the ayah.
        wrong.append(f"translations/{path.name} has notes of its own")
    if digest((k, e["f"]) for k, e in notes.items()) != source["notesSha256"]:
        wrong.append("the notes are not the ones downloaded (notesSha256)")
    placed = {k: e for k, e in notes.items() if is_placed(e)}
    if digest((k, put_back(ours[k]["t"], e["m"])) for k, e in placed.items()) != source["textSha256"]:
        wrong.append("putting the markers back does not give QuranEnc's text (textSha256)")
    for k, e in notes.items():
        if e["h"] != text_hash(ours[k]["t"]):
            wrong.append(f"{k}: our translation changed since the notes were made: build again")
        if not e["m"]:
            wrong.append(f"{k}: a note with no marker in the text")
        elif mismatched([marker for _, marker in e["m"]], e["f"]):
            wrong.append(f"{k}: the markers and the notes do not pair up")
    if cache:
        raw = read_raw(cache, source["key"])
        if {k: r["footnotes"] for k, r in raw.items() if r["footnotes"]} != {k: e["f"] for k, e in notes.items()}:
            wrong.append("the notes differ from the raw download")
        for k, r in raw.items():
            markers = MARKER.findall(r["translation"])
            if markers != [marker for _, marker in notes.get(k, {"m": []})["m"]]:
                wrong.append(f"{k}: the markers differ from the raw download")
            if k in placed and put_back(ours[k]["t"], placed[k]["m"]) != r["translation"]:
                wrong.append(f"{k}: the text differs from the raw download")
    return wrong


def cmd_check(args) -> int:
    failed = 0
    for path in sorted(NOTES.glob("*.json")):
        wrong = check_file(path, Path(args.cache) if args.cache else None)
        failed += bool(wrong)
        notes = Q.load(path)["notes"].values()
        print(f"{'FAIL' if wrong else 'OK  '}  {path.stem}: {len(notes)} ayahs with notes, "
              f"{sum(len(e['m']) for e in notes)} notes, "
              f"{sum(not is_placed(e) for e in notes)} ayahs where our wording differs"
              f"{', compared with the raw download' if args.cache else ''}")
        for line in wrong[:20]:
            print(f"        {line}")
        if len(wrong) > 20:
            print(f"        ... and {len(wrong) - 20} more")
    return 1 if failed else 0


def cmd_outdated(args) -> int:
    """Reports only. A new version needs a new fetch, page and approval."""
    listed = {t["key"]: t for t in json.loads(_get(f"{API}/translations/list"))["translations"]}
    held = dict(OWN_NOTES)
    for path in sorted(NOTES.glob("*.json")):
        source = Q.load(path)["source"]
        held[path.stem] = (source["key"], source["version"])
    for edition, (key, version) in held.items():
        now = listed[key]["version"] if key in listed else "not listed"
        print(f"{'same ' if now == version else 'NEWER'}  {edition}: ours {version}, QuranEnc {now}")
    return 0


# --------------------------------------------------------------------------
# The owner's approval page
# --------------------------------------------------------------------------

# A word search for the scholar's list, wide on purpose: it can still miss a
# hadith, and lists notes that quote none. The page says so.
HADITH = {
    "en-sahih": r"ḥadīth|hadith|narrat|Bukhār|sunnah|prophet|Muḥammad|ﷺ",
    "ka-rwwad-108": r"ჰადის|ბუხარ|თირმიზ|სუნნ|მუჰამმად|შუამავ|მოციქულ|წინასწარ",
    "ro-islam4ro": r"hadis|hadith|Bukhari|sunna|relat|profet|Muhammad",
}
CODE = re.compile(r"<[^>]*>|&[#\w]+;")
LONG, SHORT = 1000, 15


def review_rows(edition: str, cache: str | None) -> tuple[dict, list[dict]]:
    """(source, one row per ayah with notes). `text` is ours, with the markers in.

    `theirs` is QuranEnc's text, only where it differs from ours.
    """
    ours = Q.load(Q.TRANSLATIONS / f"{edition}.json")
    if edition in OWN_NOTES:
        key, version = OWN_NOTES[edition]
        rows = [{"k": k, "text": ours[k]["t"], "f": ours[k]["f"], "theirs": None}
                for k in Q.CANONICAL_KEYS if ours[k].get("f")]
        return {"key": key, "version": version}, rows
    data = Q.load(NOTES / f"{edition}.json")
    rows, raw = [], None
    for k, e in data["notes"].items():
        if is_placed(e):
            rows.append({"k": k, "text": put_back(ours[k]["t"], e["m"]), "f": e["f"], "theirs": None})
            continue
        if not cache:
            sys.exit("our wording differs in some ayahs: give --cache, to show QuranEnc's beside it")
        raw = raw or read_raw(Path(cache), data["source"]["key"])
        rows.append({"k": k, "text": ours[k]["t"], "f": e["f"], "theirs": raw[k]["translation"]})
    return data["source"], rows


def oddities(row: dict) -> list[str]:
    odd = []
    if row["theirs"] is None and mismatched(MARKER.findall(row["text"]), row["f"]):
        odd.append("the numbers in the text and in the notes differ")
    if CODE.search(row["f"]):
        odd.append("has a formatting code: " + " ".join(sorted(set(CODE.findall(row["f"])))))
    if len(row["f"]) > LONG:
        odd.append(f"long: {len(row['f']):,} characters")
    if len(row["f"]) < SHORT:
        odd.append("very short")
    if row["f"] != row["f"].strip():
        odd.append("starts or ends with a space")
    return odd


PAGE_STYLE = """
body{font:17px/1.55 -apple-system,system-ui,sans-serif;color:#1d2b26;background:#faf7f0;margin:0}
main{max-width:46rem;margin:0 auto;padding:1.5rem 1rem 4rem}h1{font-size:1.6rem;margin:0 0 .5rem}
h2{font-size:1.2rem;margin:2.5rem 0 .5rem}table{border-collapse:collapse}td{padding:.25rem 1rem .25rem 0;vertical-align:top;overflow-wrap:anywhere}td:first-child{white-space:nowrap}
.a{background:#fff;border:1px solid #e3dccb;border-radius:10px;padding:.8rem 1rem;margin:.7rem 0;overflow-wrap:anywhere}
.k{font-weight:700;color:#0d5c46}.t,.f{white-space:pre-wrap;margin:.3rem 0}.f{border-left:3px solid #c8a24a;padding-left:.8rem;font-size:.95em}
.m{color:#0d5c46;font-weight:700;font-size:.8em}.odd{color:#8a3b00;font-size:.9em}.q{color:#5d6a64}
input{font:inherit;width:100%;box-sizing:border-box;padding:.6rem;border:1px solid #b9b09a;border-radius:8px}
details>summary{cursor:pointer;font-weight:700;padding:.6rem 0}code{font-size:.85em;overflow-wrap:anywhere}
"""
SEARCH = r"""
const box=document.getElementById('find'),all=[...document.querySelectorAll('#all .a')],count=document.getElementById('count');
const plain=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const words=all.map(a=>plain(a.textContent));
box.addEventListener('input',()=>{const q=plain(box.value.trim());let n=0;
all.forEach((a,i)=>{const on=/^\d+:\d*$/.test(q)?a.dataset.k.startsWith(q):words[i].includes(q);a.hidden=!on;n+=on});count.textContent=n+' of '+all.length+' ayahs'});
"""


def cmd_review(args) -> int:
    source, rows = review_rows(args.edition, args.cache)
    own = args.edition in OWN_NOTES

    def card(row, extra=""):
        if row["theirs"]:
            extra = f'<p class="q">QuranEnc’s wording:</p><div class="t">{html.escape(row["theirs"])}</div>' + extra
        text = MARKER.sub(lambda m: f'<span class="m">{m.group()}</span>', html.escape(row["text"]))
        return (f'<div class="a" data-k="{row["k"]}"><div class="k">{row["k"]}</div><div class="t">{text}</div>'
                f'<div class="f">{html.escape(row["f"])}</div>{extra}</div>')

    def section(title, intro, cards):
        body = "".join(cards) or '<p class="q">None.</p>'
        return f"<h2>{html.escape(title)}</h2><p>{html.escape(intro)}</p>{body}"

    longest = sorted(rows, key=lambda r: -len(r["f"]))[:10]
    picked = random.Random(args.edition).sample(rows, min(20, len(rows)))
    odd = [(r, oddities(r)) for r in rows]
    odd = [(r, why) for r, why in odd if why]
    differs = [r for r in rows if r["theirs"]]
    hadith = [r for r in rows if re.search(HADITH[args.edition], r["f"], re.IGNORECASE)]
    count = sum(len(MARKER.findall(r["text"])) for r in rows) if own else \
        sum(len(e["m"]) for e in Q.load(NOTES / f"{args.edition}.json")["notes"].values())
    path = (Q.TRANSLATIONS if own else NOTES) / f"{args.edition}.json"
    facts = [
        ("Translation", args.title), ("Published by", args.publisher),
        ("Source", f"QuranEnc.com, {source['key']}, version {source['version']}"),
        ("Ayahs with notes", f"{len(rows):,}"), ("Notes", f"{count:,}"),
        ("Longest", f"{len(longest[0]['f']):,} characters ({longest[0]['k']})"),
        ("Our wording differs", f"{len(differs)} of these ayahs"),
        ("File", f"{path.relative_to(Q.REPO)}, sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}"),
    ]
    table = "".join(f"<tr><td class=q>{html.escape(a)}</td><td>{html.escape(b)}</td></tr>" for a, b in facts)
    status = ("These notes are already in the app, under the ayah. Only the way they show would change. Nothing here is new text."
              if own else "Not in the app yet. You approve all of these notes or none: QuranEnc's terms do not allow leaving some out.")
    odd_cards = [card(r, f'<div class="odd">{html.escape("; ".join(why))}</div>') for r, why in odd]
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Notes: {html.escape(args.title)}</title><style>{PAGE_STYLE}</style></head><body><main>
<h1>Translator’s notes: {html.escape(args.title)}</h1><p>{html.escape(status)}</p><table>{table}</table>
<p class="q">Every note is shown exactly as QuranEnc published it. The green numbers show where the translator put each note.</p>
{section("1. The 10 longest", "", [card(r) for r in longest])}
{section("2. 20 picked at random", "", [card(r) for r in picked])}
{section("3. Where our wording differs from QuranEnc’s", "Punctuation and spaces count. The note would open from the line under the ayah, with no number in the text.", [card(r) for r in differs])}
{section("4. Anything odd", "Numbers that do not match, formatting codes, or an unusual length.", odd_cards)}
<h2>5. For the scholar: hadith and the Prophet ﷺ ({len(hadith)})</h2>
<p>Notes that mention hadith, narrations or a prophet, found by a word search. It can miss some, and many here quote no hadith.</p>
<details><summary>Show them</summary>{"".join(card(r) for r in hadith)}</details>
<h2>6. Every note</h2><p>Search by a word, or by ayah, such as 2:255.</p>
<input id="find" type="search" aria-label="Search the notes" placeholder="Search"><p id="count" class="q">{len(rows)} ayahs</p>
<div id="all">{"".join(card(r) for r in rows)}</div>
</main><script>{SEARCH}</script></body></html>
"""
    out = Path(args.out) / f"{args.edition}.html"
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out}: {len(rows)} ayahs, {count} notes, {len(differs)} differ, {len(odd)} odd, {len(hadith)} mention hadith")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="qwnotes.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("fetch")
    p.add_argument("edition", choices=SOURCES)
    p.add_argument("--cache", required=True)
    p.set_defaults(fn=cmd_fetch)
    p = sub.add_parser("build")
    p.add_argument("edition", choices=SOURCES)
    p.add_argument("--cache", required=True)
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("check")
    p.add_argument("--cache")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("review")
    p.add_argument("edition", choices=[*SOURCES, *OWN_NOTES])
    p.add_argument("--out", required=True)
    p.add_argument("--cache", help="needed only where our wording differs")
    p.add_argument("--title", required=True, help="as the app names it")
    p.add_argument("--publisher", required=True)
    p.set_defaults(fn=cmd_review)
    p = sub.add_parser("outdated")
    p.set_defaults(fn=cmd_outdated)
    args = parser.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
