# quranwise-translations

Quran translation text used by the [Quranwise](https://github.com/Mohammedbilal786/quranwise) app, served from `https://data.quranwise.app` (GitHub Pages) and, when that does not answer and for older versions of the app, via [jsdelivr](https://www.jsdelivr.com/) from this repo, which has to be public for it.

## Source

All files are sourced from [QUL — Quranic Universal Library](https://qul.tarteel.ai/resources/translation) (Tarteel AI), `simple.json` export format — **except those that come from [QuranEnc.com](https://quranenc.com) under its re-publishing terms: Georgian (`ka-rwwad`, `ka-rwwad-108`) and `ro-islam4ro`.** See Licensing below before touching either.

## Format

Each file is a flat map of every ayah in the Quran, keyed `"<surah>:<ayah>"`:

```json
{
  "1:1": { "t": "In the name of Allāh, the Entirely Merciful, the Especially Merciful." },
  "1:2": { "t": "[All] praise is [due] to Allāh, Lord of the worlds -" }
}
```

Every translation file carries all 6,236 ayahs, with one documented exception:
`ku-amin` has 6,235, because 108:3 is absent from
[its QUL source](https://qul.tarteel.ai/resources/translation/144) itself.

## Validation

`tools/` holds the conversion and validation pass — a completeness check against
the canonical 6,236 keys, normalisation of invisible export residue, Unicode NFC
composition, and script checks that flag stray characters. Run it before adding
or replacing any file:

```sh
python3 tools/qwt.py check                             # validate every edition
python3 tools/qwt.py convert <export.json> <edition>   # QUL export -> repo file
```

CI runs `check` on every push. See [tools/README.md](tools/README.md) for what
each check covers and, importantly, which characters must never be stripped.

## `versions.json`

A manifest mapping every file the app fetches to a short hash of its contents:

```json
{ "translations/ku-amin.json": "8d2f1a0c7b45" }
```

The app caches each whole-Quran blob on the device permanently, so without
this there is no way to tell a phone that a file it already holds has been
corrected — it would serve the stale copy forever (quranwise#73). The app
reads this manifest, compares it against what it cached, and re-fetches only
the files whose hash moved.

**Regenerate it in the same commit as any data change**, or readers who
already cached that file will never see the fix:

```sh
python3 tools/qwt.py versions
```

CI runs `versions --check` and fails the build if it is out of date.

## Where the app gets the files

- **`https://data.quranwise.app/<path>`**: GitHub Pages. The `publish` job in
  `.github/workflows/check-translations.yml` puts there the files in `versions.json`, and that list,
  after the checks have passed on `main`. Nothing else in this repo is published
  (`python3 tools/qwt.py site <folder>` shows what is). A change can take 10 minutes to show.
  - It publishes nothing if a listed file does not match the list, or is itself a symbolic link.
    A folder that is a symbolic link is not looked for.
  - **Re-running an old run can cancel a newer `publish` that is still waiting its turn**: GitHub
    keeps one waiting job, the latest, and the old one then publishes nothing, as its commit is not
    the newest. The site stays as it was. Remedy: Actions > check translations > Run workflow, on
    `main`.
- **`https://cdn.jsdelivr.net/gh/Mohammedbilal786/quranwise-translations@main/<path>`**: what older
  versions of the app ask, and what newer ones fall back to. It refuses repos over 50 MB some of
  the time, and this one is over.

The app checks every file against `versions.json`, whichever address it came from. **Never rename
or remove a listed file:** older versions of the app still ask for it.

## Release checklist: a change to the Mushaf layout or the Indo-Pak text

This applies to `mushaf-layout/indopak-16-lines-taj.json`,
the Indo-Pak text (`quran-script/digital-khatt-indopak-202612.json` since the change of 2026-12-29)
and `quran-script/qpc-hafs.json`. **A change to one of them needs an app update to reach anyone on a version from quranwise#305 on.** For the first two,
that update follows within days (owner rule, 2026-10-16).

**Since quranwise#305 (2026-12-25) the app reads these files only from inside itself.** It never
downloads them, and deletes copies an older version stored. So a correction here does nothing by
itself for people on that version or later. Versions before it still download the files: there, a
corrected layout or Indo-Pak text puts the Mushaf page in the #169 fallback (no per-device type
size, no magnifier) until the person updates. That is why a corrected Indo-Pak text gets **a new file
with a name of its own**, and the old one is never edited (see `quran-script/`, below).

1. Make the change here (for the Indo-Pak text, in a new file, and put its name in the app's
   `src/reading/mushafLayouts.ts`). Regenerate `versions.json` in the same commit (above). CI passes.
2. In the app repo, for the layout or the Indo-Pak text: set the widths generator's `DATA_COMMIT` to
   the commit on `main` after merging (a squash merge makes a new one) and run
   `npm run generate:mushaf-widths`. For `qpc-hafs.json`: put that commit and the file's sha256 in
   `src/api/qpcHafsSource.json`.
3. Run `npm run bundle:mushaf-data`, which puts the files at that commit into the app, and copy that
   commit's `versions.json` over `src/api/dataFingerprints.json`. The app's tests fail if they do not
   match. Its accuracy tests (`src/accuracy`) also compare these files with QUL's originals, so a
   correction that differs from QUL fails there.
4. Release the app.
5. Any edit to the Qur'an text itself needs the owner's explicit authorization first,
   whatever the evidence.

## Licensing

Licensing varies per translation — see [QUL's translations page](https://qul.tarteel.ai/resources/translation) for the license note on each individual resource before adding more files here. Translations explicitly marked "© copyrighted" on that page are not included.

### Georgian: two files, two versions

| File | QuranEnc version | Who asks for it |
|---|---|---|
| `translations/ka-rwwad-108.json` | **1.0.8** (2026-12-01), fetched 2026-12-27 | the app from the change of 2026-12-27 on (quranwise, `feat/georgian-1.0.8`) |
| `translations/ka-rwwad.json` | 1.0.7 (2026-07-28) | every version of the app before it, build 8 included |

**Never put 1.0.8's text in `ka-rwwad.json`, or change that file at all.** Each version of the text
has wrong ayahs of its own, and the app hides them by the file's name. Three ayahs of 1.0.8 have
another ayah's text (4:6, 9:76, 10:90): an older app would show them, as it hides only the 11 that
are wrong in 1.0.7. A later QuranEnc version gets a new name for the same reason, unless it is
certain that no hidden ayah changes, in either direction.

`ka-rwwad-108.json` is exactly what `GET https://quranenc.com/api/v1/translation/sura/georgian_rwwad/{n}`
served: each `t` is its `translation` string and `f` its `footnotes` string, present only where there
is a footnote (371 ayahs). QuranEnc's own CSV download has the same text and notes in all 6,236 ayahs.
Its small slips are left as they are. All that the next section says about the terms, about not
normalising and about credit holds for it too. Unlike 1.0.7 it has no line breaks inside an ayah, so
`check` reports nothing for it. On 2026-12-27 QuranEnc's page listed six terms: the one about "keeping
the transcript information inside the document" was no longer there.

### Polish and Chinese: two files each, two versions

| File | QUL's file | Who asks for it |
|---|---|---|
| `translations/pl-bielawski-202612.json` | 241, updated 2026-12-27 23:35 UTC (zip md5 `a681ba5940c89d8244fcc2f769c326ac`) | the app from the change of 2026-12-28 on |
| `translations/zh-majian-202612.json` | 267, updated 2026-12-27 23:32 UTC (zip md5 `e365c2a1a6a4ffefb65a9151fc426a30`) | the same |
| `translations/pl-bielawski.json`, `translations/zh-majian.json` | the ones before them | every version of the app before it, build 8 included |

As with Georgian: **never put a newer text in a file that already exists here.** Each version has wrong
ayahs of its own, and the app hides them by the file's name. QUL gives no version numbers, so the name
has the year and month of its file. The faults known in each are in `tools/known-issues.json`.

The text is QUL's, through `qwt.py convert`. In all 12,472 ayahs that changed one thing: an invisible
byte order mark before Polish 1:1.

QUL lists both as "Copyright free (Goodword Books / CPS International)" and asks that its licence page be
linked wherever the file is used or passed on:

- Polish: translated by Józef Bielawski, published by Goodword Books / CPS International. Source: QUL
  (qul.tarteel.ai), <https://qul.tarteel.ai/resources/translation/jozef-bielawski?tab=licence>
- Chinese: translated by Ma Jian, published by Goodword Books / CPS International. Source: QUL
  (qul.tarteel.ai), <https://qul.tarteel.ai/resources/translation/chinese-translation-simplified-ma-jain?tab=licence>

### `ka-rwwad` is not from QUL — read this before touching it

Apart from `ro-islam4ro` (next section), every other translation here came from QUL. The Georgian edition did not: QUL's
own Georgian resource stops at surah 6 (899 of 6,236 verses), an upstream gap
that re-downloading does not fix. `translations/ka-rwwad.json` comes from
**QuranEnc.com**, translation key `georgian_rwwad`, **version 1.0.7 (2026-07-28)**,
fetched from `GET https://quranenc.com/api/v1/translation/sura/georgian_rwwad/{n}`
and verified at 6,236/6,236 verses against the canonical per-surah counts.

Credit: *Rowwad Translation Center, in cooperation with the Rabwah Dawah
Association, the Islamic Content Service Association in Languages, and the
IslamHouse.com website.*

QuranEnc **expressly permit re-publishing** — a stronger position than QUL's
silence — on seven conditions, quoted verbatim from the terms modal on every
page of their site:

> Contents of the translations can be downloaded and re-published, with the following terms and conditions:
> 1. No modification, addition, or deletion of the content.
> 2. Clearly referring to the publisher and the source (QuranEnc.com).
> 3. Mentioning the version number when re-publishing the translation.
> 4. Keeping the transcript information inside the document.
> 5. Notifying the source (QuranEnc.com) of any note on the translation.
> 6. Updating the translation according to the latest version issued from the source (QuranEnc.com).
> 7. Inappropriate advertisements must not be included when displaying translations of the meanings of the Noble Quran.

What that means in practice for this repo:

- **The file is stored exactly as fetched.** No normalisation was applied. In
  particular the **146 verses containing literal newlines are deliberately
  preserved** — they are the source's own line breaks, and folding them to
  spaces is the modification term 1 prohibits. `qwt.py check` therefore reports
  a standing `pending-normalisation` finding for this edition. **That finding is
  expected and must stay unresolved. Do not run `qwt.py normalise` to "fix" it.**
  `qwtrans.UNMODIFIABLE` enforces this in code so the tooling cannot rewrite the
  file by accident.
- **372 verses carry a `f` footnote body** alongside `t`, paired exactly with an
  inline `[1]`-style marker in the translation. Dropping them would orphan the
  markers and delete content under terms 1 and 4. This is the only edition here
  with a second field; `normalise_edition` preserves all fields for that reason.
- **Terms 2 and 3 are satisfied in the app**, not just here — the
  note under the translation picker and the About screen name the publisher,
  QuranEnc.com and the version. Both read the file's own record in
  `src/content/translationCredits.ts` in the app repo.
- **Term 6 is an ongoing obligation.** QuranEnc still flag this translation as
  "in progress", so revisions should be expected. **A re-fetch goes in a new file, never in this
  one: see "Georgian: two files, two versions" above.** Since 1.0.8
  `/translations/list` gives its version (it did not before), so
  `tools/qwnotes.py outdated` reports a newer one. On any re-fetch, record
  the version above and in the new file's record in the app's
  `src/content/translationCredits.ts` (its test pins the version too).
- **Term 5**: report corrections via `POST https://quranenc.com/api/v1/translations/note`.

### `ro-islam4ro` is not from QUL either — same terms, same rules

`translations/ro-islam4ro.json` replaced `ro-grigore` **in the app** on 2026-09-17
(quranwise#112). It comes from **QuranEnc.com**, translation key `romanian_project`,
**version 1.0.4** (QuranEnc `last_update` 1746075668 = 2025-05-01), fetched
2026-09-17 from `GET https://quranenc.com/api/v1/translation/sura/romanian_project/{n}`.
Unlike `georgian_rwwad`, this key *is* listed in `/translations/list/ro`, which
reports the version directly.

Credit: *Romanian Translation — Islam4ro.com* ("Translation of the Noble Quran's
meanings into Romanian; issued by islam4ro.com").

**Why not QUL's Romanian resources.** QUL resource 135 (`ro-grigore`) carries a
93-slot shift with two verses lost, identical in QUL's own export. QUL resource
465 **is this same translation** (6,235/6,236 verses identical once footnote
markers are ignored), but QUL's `simple.json` strips QuranEnc's footnotes from
1,127 verses, which terms 1 and 4 below forbid, so it cannot be shipped from
QUL. QUL resource 293 (Islamic and Cultural League) has no stated licence.

**The seven QuranEnc terms apply to this file exactly as to `ka-rwwad`**, quoted
verbatim from QuranEnc's terms:

> Contents of the translations can be downloaded and re-published, with the following terms and conditions:
> 1. No modification, addition, or deletion of the content.
> 2. Clearly referring to the publisher and the source (QuranEnc.com).
> 3. Mentioning the version number when re-publishing the translation.
> 4. Keeping the transcript information inside the document.
> 5. Notifying the source (QuranEnc.com) of any note on the translation.
> 6. Updating the translation according to the latest version issued from the source (QuranEnc.com).
> 7. Inappropriate advertisements must not be included when displaying translations of the meanings of the Noble Quran.

How each is met:

- **Terms 1 and 4 — stored exactly as fetched.** Each entry's `t` is the API's
  `translation` string and `f` its `footnotes` string, unaltered, with `f`
  present only where the API returns a non-empty footnote (1,127 verses). Every
  `f` pairs with an inline `[n]` marker in its `t`, and no marker lacks one,
  checked across all 6,236 verses. No normalisation was applied; unlike
  `ka-rwwad`, this edition happens to contain no literal newlines, so it raises
  no standing `pending-normalisation` finding. `qwtrans.UNMODIFIABLE` covers it,
  so the tooling cannot rewrite it.
- **Terms 2 and 3 — in the app.** The note under the translation picker and
  the About screen name Islam4ro.com, QuranEnc.com and the version, from the
  `ro-islam4ro` record in the app's `src/content/translationCredits.ts`.
- **Term 5** — report corrections via `POST https://quranenc.com/api/v1/translations/note`.
- **Term 6 is an ongoing obligation.** Check `/translations/list/ro` for a newer
  `version`; on any re-fetch, bump both the version above and
  the `ro-islam4ro` version in the app's `src/content/translationCredits.ts`
  (its test pins the version too).
- **Term 7** — the app carries no advertising.

**`ro-grigore.json` stays in this repo, deliberately**, like `cs-czech.json`: it
is evidence for the shared-pipeline hypothesis recorded in `known-issues.json`,
and it is no longer in the app's edition registry. Readers who had it selected
are moved to `ro-islam4ro` by the app.

## Files

| File | Language | Translator |
|---|---|---|
| `translations/en-sahih.json` | English | Saheeh International |
| `translations/de-bubenheim.json` | German | Frank Bubenheim and Nadeem |
| `translations/ru-kuliev.json` | Russian | Elmir Kuliev |
| `translations/zh-majian-202612.json` | Chinese (Simplified), December 2026 | Ma Jian |
| `translations/zh-majian.json` | Chinese (Simplified), for older versions of the app | the same |
| `translations/pl-bielawski-202612.json` | Polish, December 2026 | Józef Bielawski |
| `translations/pl-bielawski.json` | Polish, for older versions of the app | the same |
| `translations/ur-jalandhry.json` | Urdu | Fatah Muhammad Jalandhari |
| `translations/ka-rwwad-108.json` | Georgian, 1.0.8 | Rowwad Translation Center (via QuranEnc.com, **not** QUL) |
| `translations/ka-rwwad.json` | Georgian, 1.0.7, for older versions of the app | the same |
| `translations/ro-islam4ro.json` | Romanian | Islam4ro.com (via QuranEnc.com, **not** QUL) |

## `translation-notes/`

Translators' notes (footnotes) for translations that came from QUL, whose export strips the
notes QuranEnc publishes with them. One file per translation, fetched from **QuranEnc.com**
under the seven terms quoted above. Georgian and `ro-islam4ro` need none: they came from
QuranEnc whole, notes included.

| File | From | Version | Fetched | Ayahs | Notes |
|---|---|---|---|---|---|
| `translation-notes/en-sahih.json` | `english_saheeh`, Saheeh International, issued by Noor International Center | 1.1.2 | 2026-12-24 | 1,613 | 1,904 |

**Merging a file here publishes it.** The owner approves each translation's notes first, all or
none (term 1 allows no deletion), from the page `tools/qwnotes.py review` makes.

**Never add an `f` field to the matching `translations/` file instead.** Installed apps print any
`f` in full under the ayah, so every reader would get every note at once, with no app update.

```json
{
  "schema": 1,
  "edition": "en-sahih",
  "source": { "site": "QuranEnc.com", "key": "english_saheeh", "version": "1.1.2", "notesSha256": "...", "textSha256": "..." },
  "dir": "ltr",
  "notes": { "2:2": { "f": "[8] Literally, ...", "m": [[87, "[8]"]], "h": "..." } }
}
```

- `f`: QuranEnc's `footnotes` string for the ayah, byte for byte. Never split, trimmed or corrected.
- `m`: the markers QuranEnc has in its text, in order, each with its place in **our** text
  (a UTF-16 position). The place is `null` where our text is not identical to QuranEnc's once its
  markers are out: the app then shows the note under the ayah and draws no number. A place is
  never guessed. In English that is one ayah, 85:7, over one space.
- `h`: a hash (FNV-1a, 32 bits, over UTF-16) of our text for that ayah. If the text on a phone is
  not the one the places were made for, the app draws no numbers there.
- The English numbers run from 2 to 2017 with 113 gaps, nearly all between the last note of one
  surah and the first of the next. They look like notes on the surahs' titles, which QuranEnc's
  API does not serve with the ayahs. The numbers stay as published.
- `notesSha256`, `textSha256`: taken from the raw download when the file is built. `check` works
  them out again from this file and from `translations/`.

```sh
python3 tools/qwnotes.py fetch en-sahih --cache DIR   # 115 requests, one at a time, never twice
python3 tools/qwnotes.py build en-sahih --cache DIR
python3 tools/qwnotes.py check --cache DIR            # against the raw download; CI runs it without
python3 tools/qwt.py versions
python3 tools/qwnotes.py outdated                     # term 6: has QuranEnc published a newer version?
```

**A change to `translations/en-sahih.json` needs its notes built again in the same commit**; `check`
fails until they are. To withdraw a file, publish it with an empty `notes`: phones keep their copy
of a file that is deleted.

## `topics/topics.json`

Quranic topics/concepts data, sourced from [QUL's Ayah Topics resource](https://qul.tarteel.ai/resources/ayah-topics/45) — a structured concept graph (topic names, Ontology/Thematic/General categorization, parent/child hierarchy, and which ayahs belong to each topic), not translated prose. Converted from QUL's downloadable SQLite export; the `description`/`wiki_link`/`related_topics` columns were deliberately dropped (short encyclopedic text with unclear sourcing/licensing, and not needed for a "browse by theme" feature). Topics with zero associated ayahs (pure category nodes) are also excluded.

Flat array, each entry:

```json
{
  "id": 1,
  "name": "Allah",
  "arabicName": "الله",
  "thematic": true,
  "ontology": true,
  "parentId": null,
  "thematicParentId": 1837,
  "ontologyParentId": null,
  "ayahs": ["1:1", "1:2", "2:255", "..."]
}
```

## `morphology/morphology.json`

Word-level meaning and root data, put together by us in one file and sourced from QUL's [English Word by Word Translation](https://qul.tarteel.ai/resources/translation/92) (gloss per word) and [Word root](https://qul.tarteel.ai/resources/morphology/76) (root letters + transliteration per word) resources. QUL credits the word meanings to Dr. Shehnaz Shaikh, with islamicstudies.info as their source; [their licence page](https://qul.tarteel.ai/resources/translation/english-word-by-word-translation?tab=licence) says "Permission required", "Unverified" and "All rights reserved" (read 2026-12-30). The roots are from the Quranic Arabic Corpus (Kais Dukes), the same open academic linguistic-annotation project as `topics/topics.json`'s Ontology data. No Arabic word text is included here: the app splits its own already-displayed Arabic text into words and joins by position, so this file only needs to carry the per-word English gloss and, where the word has one, its root.

Flat map keyed `"<surah>:<ayah>"`, each value an array ordered by word position (1-based, implicit from array index) — the trailing ayah-number marker QUL's export includes as an extra "word" is stripped:

```json
{
  "73:4": [
    { "meaning": "Or" },
    { "meaning": "add", "root": "ز ي د", "rootTranslit": "zyd" },
    { "meaning": "to it" },
    { "meaning": "and recite", "root": "ر ت ل", "rootTranslit": "rtl" },
    { "meaning": "the Quran", "root": "ق ر ا", "rootTranslit": "qrA" },
    { "meaning": "(with) measured rhythmic recitation", "root": "ر ت ل", "rootTranslit": "rtl" }
  ]
}
```

Words with no root (particles, pronouns — about 39% of all words) simply omit `root`/`rootTranslit`.

## `similar-ayahs/similar-ayahs.json`

Related/similar-ayah data, sourced from QUL's [Similar Ayah](https://qul.tarteel.ai/resources/similar-ayah/74) resource — QUL's own computed word-overlap metric between ayah pairs (not translated prose, not even a named external corpus, just numeric relationships between ayah references).

The source data is directional and asymmetric (e.g. `1:1 → 27:30` scores 80, but the reverse `27:30 → 1:1` scores 50 — score is relative to the matched ayah's own length). Merged into one per-ayah view: for each ayah, combined the rows where it's the source (preferred when both directions exist for the same pair) with rows where it's only the target (deduped), sorted by score descending.

Flat map keyed `"<surah>:<ayah>"`, each value an array of related ayahs:

```json
{
  "1:1": [
    { "ayah": "27:30", "score": 80, "matchedWords": 4, "coverage": 50 },
    { "ayah": "59:22", "score": 56, "matchedWords": 2, "coverage": 15 },
    { "ayah": "1:3", "score": 50, "matchedWords": 2, "coverage": 100 },
    { "ayah": "41:2", "score": 50, "matchedWords": 2, "coverage": 50 }
  ]
}
```

Only the 1,644 ayahs (of 6,236) with at least one match are present.

## `quran-script/digital-khatt-indopak-202612.json` and `quran-script/digital-khatt-indopak.json`

| File | QUL's file | Who asks for it |
|---|---|---|
| `quran-script/digital-khatt-indopak-202612.json` | 1329, updated 2026-12-29 (zip md5 `4948ac1d853ca3921ad0b34b1edb002f`) | the app from the change of 2026-12-29 on, which has it inside itself |
| `quran-script/digital-khatt-indopak.json` | the same, of 2026-02-03 (zip md5 `fa5c2d8f9a7a82f316348bb4d6de384a`) | every version of the app before it |

**The new file differs from the old one in three words and nothing else**: QUL's own corrections of
2026-12-29, copied from its file by a program, on the app owner's explicit yes the same day.

| Place (surah:ayah:word) | Before | After | What QUL corrected |
|---|---|---|---|
| 4:15:16 | يَتَوَفّٰهُنَّ | يَتَوَفّٰىهُنَّ | U+0649 (the silent letter) added after the small alif |
| 30:45:5 | الصَّلِحٰتِ | الصّٰلِحٰتِ | U+0670 (small alif) in place of U+064E (fatha) on the third letter |
| 39:56:7 | فَرَّطْتُ | فَرَّطْتُّ | U+0651 (shadda) added on the last letter |

**Never change the old file.** A version of the app older than quranwise#305 downloads it, and would lose
its per-device type size and the magnifier over a text its widths table was not measured from (the
release checklist, above). All that follows holds for both files.

Indo-Pak Qur'an script text, sourced from QUL's [Digital Khatt Indopak Script - Word by Word](https://qul.tarteel.ai/resources/quran-script/565) resource. Replaces the app's previous Indo-Pak script source (a `fawazahmed0/quran-api` edition rendered in Noto Naskh Arabic, resolved in issue #21/#14) — a full replacement, not an addition, per an explicit call by the app owner after weighing both.

The raw export is word-by-word, keyed `"<surah>:<ayah>:<word>"`; converted here into one flat map keyed `"<surah>:<ayah>"`, each value the full ayah text with all its words joined by a single space in word order (matching this repo's other per-ayah files, and analogous to how `mushaf-layout/words-indopak-nastaleeq.json` above resolves its own word ranges). The trailing ayah-end marker QUL includes as the ayah's last "word" (e.g. `۝٢٨٦ࣖ` — the end-of-ayah glyph plus the ayah's own Arabic-Indic numeral and, where present, a ruku/waqf mark) is kept as authentic to the source and to real Indo-Pak Mushaf print convention, not stripped — the app's own separate ayah-number badge UI is additional context, not a replacement for it. One ayah (1:7) had a stray U+202E (right-to-left override, a zero-width bidi control code, not a visible glyph) in its raw export; stripped during conversion as noise, not data loss — no font renders a glyph for it regardless.

```json
{
  "1:1": "بِسْمِ اللّٰهِ الرَّحْمٰنِ الرَّحِيْمِ ۝"
}
```

All 114 surahs / 6,236 ayahs present and verified against the standard per-surah ayah-count table — no gaps, no extras.

**Licence of the text, as QUL's page words it on 2026-12-29: "Sadaqa-e-Jaria (non-commercial)".** Read on
[the text's licence page](https://qul.tarteel.ai/resources/quran-script/digital-khatt-indopak-script-word-by-word?tab=licence):

> Prepared by Ayman Siddiqui and R. Siddiqua for the service of the Quran and released as Sadaqah Jariyah. Free to use in free and personal apps, sites and projects, with no ads, no paywall and clear attribution. Commercial use needs their written permission.

Under "Ask first" the page lists "Free (Sadaqa-e-Jaria) apps with paid premium features and no ads", and
under "Terms and conditions": no ads and no paywall, only as Sadaqa-e-Jaria, clear attribution. It names as
copyright holders Ayman Siddiqui, Al-Qalam and Ghandhara Software, and the King Fahd Glorious Quran Printing
Complex (KFGQPC), and thanks Dr. Amine Anane for converting the script to standard Unicode. It asks for this
credit wherever the text is used or passed on:

> Digital Khatt Indopak Script - Word by Word
> For the full licence, see https://qul.tarteel.ai/resources/quran-script/digital-khatt-indopak-script-word-by-word?tab=licence

QUL listed the same text as CC BY 4.0 before. The notes below, of August to October 2026, are from when its
page said nothing; for the text, what the page says today replaces them.

**Licensing note of 2026-08-31 — the FONT is confirmed clean; this file's TEXT is not.** These are two separate questions and they have different answers. Corrected 2026-08-31 — this note previously read "confirmed clean, not an exception" and was about the font throughout, which let it be read as a green light for the data. It was not one.

**Font — clean.** The companion font (`font/568`, see the [quranwise](https://github.com/Mohammedbilal786/quranwise) app repo's bundled `.otf`) is DigitalKhatt's Indopak font, `github.com/DigitalKhatt/indopakfont` — confirmed OFL-1.1 via the GitHub repo's own license metadata *and* the font file's own embedded OFL name-table entries, sponsored directly by Tarteel AI (QUL's own creator). Glyph coverage of the font against every character actually used in this file's text was verified via fontTools against the full dataset (not a spot check): 84/85 unique characters resolve, the one non-match being the U+202E control code described above (inherently glyph-less in any font, not a coverage gap).

**Text — ambiguous silence, same risk class as the resources below.** That OFL grant reaches the font and nothing else: `DigitalKhatt/indopakfont` ships font sources only (`indopak.mp`, `glyphs.mp`, `features.fea`, the C++ build) and contains no Qur'an text corpus, so it cannot be the licence for this wording. Checked for terms on the data itself and found none anywhere:

- [The resource page](https://qul.tarteel.ai/resources/quran-script/565) carries no copyright marker, no licence statement and no attribution note — grepping the raw 62 KB page for `copyright`/`licen[cs]e`/`permission`/`rights`/`©` returns zero occurrences. The `quran-script` category listing carries no category-level statement either.
- The downloaded JSON has no metadata or licence field — all 6,236 keys are `"<surah>:<ayah>"`; grep of the raw 1.48 MB for `licen[cs]e|copyright|tanzil|ofl|attribution` returns zero hits.
- QUL's [Credits](https://qul.tarteel.ai/credits) names Dr. Amin Anane "For developing and providing the DigitalKhatt fonts" — the fonts, not this compilation, which is credited to nobody. The same page states that "the majority of the resources currently available in QUL were created or curated by the community, not Tarteel."
- QUL's [FAQ](https://qul.tarteel.ai/faq) says to "review the licensing information provided by each resource's author before use" — the author published none, and its commercial-use answer is conditional on exactly that review.
- `TarteelAI/quranic-universal-library` is MIT, which covers the platform code and not resource content.

Provenance could not be established: no stated derivation from Tanzil or any named corpus. (The wording is empirically the standard text — 98.4% identical consonantal skeleton to `quran-script/59` once hamza encoding is normalised — but that is what any faithful edition looks like, so it identifies no rights holder.)

This is prose-like content, which under the app repo's standing rule means ambiguous silence blocks rather than permits. Note it is **not** covered by a recorded owner exception the way `transliteration/transliteration-tajweed.json` (#30) and the `mushaf-layout/` files are: no such decision was ever made for it, because it was published on the strength of the licensing note above at a time when that note only established the font. It was an open call for the app owner from 2026-08-31 until:

**Owner exception, 2026-10-16 (quranwise#182).** This text is now hosted here and shipped inside the app under a one-time owner exception, the same treatment as #30 and the `mushaf-layout/` files. It covers both download and shipping inside the app, and it is not a change to the standing rule. `quran-script/565` is part of the Tarteel AI/QUL permission request being made for #30, with no reply as of 2026-10-16. If that request is refused, the fallback is Tanzil's text with a regenerated widths table, which must still resolve the layout's 83,668 word IDs. The authority is recorded in the app repo's HANDOFF, in its licensing section. Edits to the text still need the owner's explicit authorization.

## `mushaf-layout/`

Print-accurate Mushaf page/line layout data, sourced from QUL's [Mushaf Layouts](https://qul.tarteel.ai/resources/mushaf-layout) resources — powers a real page-for-page Indo-Pak reading mode (16-liner and 13-liner) rather than plain reflowed text.

- `mushaf-layout/indopak-16-lines-taj.json` — [Indopak 16 lines layout (Taj company)](https://qul.tarteel.ai/resources/mushaf-layout/11), 548 pages.
- `mushaf-layout/indopak-13-lines-taj.json` — [Indopak 13 lines layout (Taj company)](https://qul.tarteel.ai/resources/mushaf-layout/313), 847 pages.
- `mushaf-layout/words-indopak-nastaleeq.json` — [Indopak Nastaleeq script - Word by Word](https://qul.tarteel.ai/resources/quran-script/59), the per-word glyph text both layouts above reference by word ID (shared, since both layouts use the same `indopak-nastaleeq` font/script). **No longer used by the app** — see the licensing note below.

Converted from QUL's downloadable SQLite exports, grouped by page at conversion time rather than shipping the raw per-line table. The conversion keeps one `type` per line, as the export gives it. **`indopak-16-lines-taj.json` now carries two things that did not come from the export** — two `basmallah` rows and a `basmalaInHeader` flag on 80 header rows — both recorded in the correction note at the end of this section; any future re-export has to carry them forward. Layout files:

```json
{
  "info": { "linesPerPage": 16, "numberOfPages": 548, "fontName": "indopak-nastaleeq", "surahStartPages": { "1": 1, "2": 2 } },
  "pages": [
    [
      { "type": "surah_name", "centered": true, "surahNumber": 1 },
      { "type": "ayah", "centered": true, "firstWordId": 1, "lastWordId": 5 }
    ]
  ]
}
```

`pages[i]` is page `i+1`'s lines, in reading order. `type` is `surah_name` | `basmallah` | `ayah`; only `ayah` lines carry a word-ID range (resolved against `words-indopak-nastaleeq.json`), only `surah_name` lines carry `surahNumber`. A `surah_name` line may also carry `"basmalaInHeader": true` (16-line file only, 80 lines; the key is absent everywhere else and is never written as `false`) — see the correction of 2026-10-09/10 below. `centered` distinguishes center- vs justify-alignment for that line — this is QUL's own documented rendering algorithm (`qul.tarteel.ai/docs/mushaf-layout`), not a reinterpretation.

The words file de-duplicates the per-word `"surah:ayah"` key QUL's export repeats on every word of the same ayah:

```json
{
  "words": ["بِسْمِ", "اللّٰهِ", "الرَّحْمٰنِ", "الرَّحِیْمِ", "۟"],
  "ayahBoundaries": [{ "key": "1:1", "start": 1 }, { "key": "1:2", "start": 6 }]
}
```

`words[i]` is word ID `i+1`'s text (word IDs are a single running index across the whole Quran, matching the layout files' `firstWordId`/`lastWordId`, per QUL's schema — not scoped per-ayah). `ayahBoundaries` gives the first word ID of each ayah, in order; the last ID belonging to an ayah is the entry before the next boundary (or the final word ID for 114:6). 83,668 words total, 6,236 ayah boundaries — full-Quran coverage confirmed (every layout file's highest referenced word ID is exactly 83,668, matching this file's word count).

**Licensing note:** none of these three resources carry QUL's `"This resource is © copyrighted."` marker on their detail or category pages, but there's no explicit redistribution grant either — the same ambiguous-silence situation as `transliteration/transliteration-tajweed.json` below. Two of the three (the layout files) are page/line geometry and numeric word-ID ranges with no Qur'an wording in them at all — arguably closer to the lower-risk structural/computed class (`topics.json`/`morphology.json`/`similar-ayahs.json`) than to prose. The third (the word-by-word script text) does contain the Qur'an's actual wording, so it's treated at the same risk level as the transliteration file. **All three hosted here as a deliberate, explicit, one-time exception made directly by the app owner**, each confirmed individually as it was discovered rather than assumed to be covered by a blanket instruction — not a change to the standing rule for this repo. **Extended 2026-10-16 (quranwise#182):** the owner's exception for `indopak-16-lines-taj.json` also covers shipping it inside the app.

**Update 2026-09-02 — the font is gone, and so is the app's use of the word file.** The font that rendered `words-indopak-nastaleeq.json` (`Indopak Nastaleeq font`, [qul.tarteel.ai/resources/font/242](https://qul.tarteel.ai/resources/font/242)) was previously described here as covered by the same one-time exception and bundled in the [quranwise](https://github.com/Mohammedbilal786/quranwise) app repo. That is no longer accurate in either respect. Reading the font binary's own name table — rather than its QUL resource page, which carries no marker — shows an explicit prohibition: *"Made only for Sadaqa-e-Jaria purposes. No Copyright infringement intended. NOT FOR SALE, NOT FOR MODIFICATION, NOT FOR DISTRIBUTION OR NOT FOR DEVELOPMENT WITHOUT WRITTEN NOTICE BY QURANWBW.COM"*. That is the opposite of the ambiguous silence the exception was granted against, so it does not qualify, and the file has been deleted from the app repo.

The two layout files above are unaffected and still in use — the app now resolves their word IDs against `quran-script/digital-khatt-indopak.json` instead, rebuilding the same 83,668-word running index on device (word division matches on 6,235 of 6,236 verses; 72:16 is rejoined in app code). `words-indopak-nastaleeq.json` is kept here for provenance and is referenced by nothing.

**Process note for any future font:** dump the binary's own name table (nameID 0 = copyright, nameID 13 = licence description) before bundling it. A resource page with no visible notice says nothing about what the file itself declares, and cmap-coverage checks — which this font passed — never look there.

**Correction 2026-10-09 and 2026-10-10 — `indopak-16-lines-taj.json` is no longer the QUL export unchanged. Two basmala rows were added, and 80 header rows were flagged, both from the print and not by re-export.** These are the only two places the file departs from what was converted from QUL's mushaf-layout/11. Both were made on the app owner's explicit decisions (2026-10-09: "fix the data, not the loader"; 2026-10-10: "the flag lives in the layout file, not the loader: 'basmala in this band' is a fact about the print, so it belongs with the data"), under the same owner exception as the file itself.

*1. The two basmala rows for surahs 79 and 80 (2026-10-09).*

- **What changed.** Two rows, each `{"type":"basmallah","centered":true}` — a copy of the file's 30 existing `basmallah` rows, same keys, same order. Nothing else: no word-ID range, no other page, nothing in `info`.
  - Page 529 (surah 79): inserted as row 8, directly under the `surah_name` row at row 7. Before: 15 rows (ayah rows 1–6, header 7, ayah rows 8–15). After: 16 rows (ayah rows 1–6, header 7, basmala 8, ayah rows 9–16).
  - Page 530 (surah 80): inserted as row 15, directly under the `surah_name` row at row 14. Before: 15 rows (ayah rows 1–13, header 14, ayah row 15). After: 16 rows (ayah rows 1–13, header 14, basmala 15, ayah row 16).
  - Totals: 8,742 → 8,744 rows; `basmallah` rows 30 → 32; every page now has 16 rows except pages 1 and 2 (7 each) and 548 (10). The file grew by 74 bytes, which is those two rows and their commas.
- **Why.** The Taj 16-line print sets the basmala on a row of its own under the header for these two surahs, and the export this file was converted from had no row for either. Both pages were one row short of the print, and the app drew no basmala there. A `basmallah` row carries no text: the app draws it from the Qur'an text it already holds (the first four words of 1:1), so this change adds no Qur'an wording to this repo.
- **Evidence, and its limits.** A scan of one printing: archive.org item `AlQuranAlKareem16LinesTajCompany`, leaves `n530` and `n531` (the scan's folio is the app's page + 1, so these are pages 529 and 530). On `n530` the header band is the 7th of 16 ruled rows and the basmala the 8th; on `n531` the header is the 14th, the basmala the 15th, and one ayah row follows. The scan is bitonal, it is one printing (Taj printings differ), and it was read by AI agents, not by a person: the audit's reading, then the two readings of the per-surah table described under 2 below, all agreeing, each identifying the basmala's shape and its row, not reading marks. **Nobody has yet checked this against a printed copy; the owner intends to.** If a printed copy disagrees, revert this correction.
- **QUL's live data differs, and this is not a re-export.** QUL's own page rendering of layout 11, fetched 2026-10-09, has 16 rows on both pages, so QUL has gained these rows since this file was exported. On page 530 its order matches the print. On page 529 it puts the basmala row *before* the header (basmala row 7, header row 8), which is not what the scan shows. This correction follows the print. Do not adopt a fresh export without diffing it against this file and the print. The page-529 row order was reported to QUL on 2026-10-09: [TarteelAI/quranic-universal-library#821](https://github.com/TarteelAI/quranic-universal-library/issues/821).
- **Hashes.** sha256 before `acaaf5be78ef4dbedb420a0ffca121d218a565f02cde76facd99c5d297777a87` (`versions.json`: `acaaf5be78ef`), after `b52f4530441efb72579da9827e140d6b1a484daf1aaa1f2b6fa6e5f878a7d023` (`versions.json`: `b52f4530441e`). The file is minified with no trailing newline, before and after; deleting the two inserted rows from the new bytes gives back the old bytes exactly. (These are the hashes of step 1 alone; step 2 below moved the file again.)
- **What it does to installed apps.** The `versions.json` entry moved, so every install re-fetches the layout. Builds that predate this correction already draw a `basmallah` row, so they show the basmala on pages 529 and 530 with no app update.

*2. The `basmalaInHeader` flag on 80 header rows (2026-10-10).*

- **What changed.** 80 `surah_name` rows gained one key, `"basmalaInHeader": true`, written as the last key of the row: `{"type":"surah_name","centered":true,"surahNumber":3,"basmalaInHeader":true}`. The key is on those 80 rows only. It is absent from every other row and is never written as `false`. No row was added, removed or moved, so every page keeps its row count, and no word-ID range and nothing in `info` changed. The file grew by 1,840 bytes (80 × 23); deleting `,"basmalaInHeader":true` everywhere gives back step 1's bytes exactly.
- **What the flag means.** In the print, this surah's basmala is set *inside the header band*: one row holds the surah's caption and the basmala together, and there is no separate basmala row. The layout stays as the print — one header row — and the flag says the basmala belongs to that band. The app draws it from the Qur'an text it already holds (the first four words of 1:1), so the flag adds no Qur'an wording to this repo. The renderer only reads the flag; it does not decide it.
- **The 80 surahs.** 3–8, 10–20, 23–27, 29, 32, 33, 35, 38–42, 44, 45, 47, 48, 52–55, 57, 65, 66, 68, 69, 71–77, 81–103, 105–109 and 112. That is every surah except: 1 (Al-Fatihah, whose basmala is ayah 1:1 on the ornamental opening page), 9 (At-Tawbah, which has none), and the 32 whose basmala is a row of its own — the 30 from the export (2, 21, 22, 28, 30, 31, 34, 36, 37, 43, 46, 49, 50, 51, 56, 58, 59, 60, 61, 62, 63, 64, 67, 70, 78, 104, 110, 111, 113, 114) plus 79 and 80 from step 1. So every surah but 1 and 9 now has exactly one of the two: a flagged header, or a `basmallah` row directly under an unflagged one.
- **How it was lost.** QUL's own data carries this fact: its page view of layout 11 marks such a line as both surah name and bismillah (`line--surah-name line--bismillah`). Its export gives each line one type, and a combined line comes out as `surah_name` alone. That is reasoned from QUL's page view and exporter source; the original export file was not kept, so it could not be re-read to confirm.
- **Evidence, and its limits.** The 80 were set from the scan of the print, **not from QUL's rendering.** Same item as above, archive.org `AlQuranAlKareem16LinesTajCompany`, all 114 openings (97 leaves). Two AI agents read it: the first from contact sheets of header crops, the second one opening at a time; they disagreed on no placement, and the flagged set is exactly the 80 openings both recorded as "basmala in header band". It is one bitonal scan of one printing, neither reader reads the script, and what was identified is the basmala's shape and where it sits, not its marks or wording. **The owner intends to check it against a printed copy and has not signed it off.** If a printed copy disagrees at any opening, correct that row here.
- **Why not QUL's rendering.** It disagrees with the scan at three openings: surah 14 (QUL shows no basmala; the scan has it in the header band), surah 21 (QUL marks the header as carrying the basmala *and* has a separate basmala row; the scan has only the separate row), and page 529 (row order, above). All three are reported upstream in [TarteelAI/quranic-universal-library#821](https://github.com/TarteelAI/quranic-universal-library/issues/821): page 529 is the issue's subject, and surahs 14 and 21 were added to the same issue as a comment on 2026-10-09. As of 2026-10-10 the issue is open and QUL has not replied.
- **A future re-export must carry both corrections forward.** Diff any fresh export against this file and the print before adopting it: a plain re-conversion would silently drop all 80 flags, and could bring in page 529's row order and the surah 14 and 21 differences.
- **Hashes.** sha256 before (step 1) `b52f4530441efb72579da9827e140d6b1a484daf1aaa1f2b6fa6e5f878a7d023` (`versions.json`: `b52f4530441e`), after `74c75df7e6ab68fdf3413b7c33a9475bea2a76b5578d8f53b3c00a681ed4e683` (`versions.json`: `74c75df7e6ab`). Still minified, no trailing newline.
- **What it does to installed apps.** Nothing on screen. Builds that predate the flag read only `type`, `centered`, `surahNumber` and the word-ID range from a row and ignore a key they do not know, so they draw those 80 headers exactly as before, until an app version that reads the flag ships. They re-fetch the file once because its hash moved.

`tools/known-issues.json` has no entry for this: that file is the `qwt.py check` baseline for translation editions, keyed by edition and verse, and nothing in `tools/` reads the layout files beyond hashing them for `versions.json`.

## `transliteration/transliteration-tajweed.json`

Tajweed-enhanced Latin transliteration, sourced from QUL's [English Transliteration(Tajweed)](https://qul.tarteel.ai/resources/transliteration/469) resource. This is a distinct edition from the app's default transliteration (a separate, non-QUL source, `src/api/quran.ts`'s `fetchSurahTransliteration`) — the "tajweed enhancement" here is baked into the respelling itself (reflecting connected-recitation pronunciation: hamzat-ul-wasl elision, idgham/assimilation across word boundaries, etc.), not a colour/markup annotation layer, so no bracket-tag parsing is needed to use it.

**Licensing note:** checked QUL's own copyright marker (`"This resource is © copyrighted."`, shown on some individual translation resources) on both this resource's detail page and its category listing — absent for this one. No named author/attribution for this specific resource on QUL's Credits page either. That's ambiguous silence, not a confirmed-clear finding — this content is prose-like (a full text rendering of the Qur'an's wording), the same risk class as a translation edition, not the lower-risk structural/computed data category (`topics.json`/`morphology.json`/`similar-ayahs.json`). **Hosted here as a deliberate, explicit, one-time exception made directly by the app owner**, who is personally pursuing redistribution permission from Tarteel AI/QUL afterward — this is not a change to the standing rule for this repo (verify license before hosting; default to mechanism-only on ambiguous silence for prose-like content). Future additions still follow that standing rule.

Flat map keyed `"<surah>:<ayah>"` → string, all 6,236 ayahs:

```json
{
  "1:1": "Bismil laahir Rahmaanir Raheem"
}
```

## `audio-segments/`

Word-level recitation timing data — the millisecond start and end of every word as
actually recited — together with the audio URLs those timings were measured
against. This is what lets the [quranwise](https://github.com/Mohammedbilal786/quranwise)
app highlight the word currently being recited during playback (quranwise#85).
It is numeric alignment data, not Qur'an wording: no Arabic text, no translation.

Two recitations are published here, and deliberately only two — see **Why only
these two** below before adding a third.

- `audio-segments/abdul-basit-mujawwad.json` + `audio-segments/abdul-basit-mujawwad-surahs.json`
  — QUL's [Abdul Basit Abdul Samad, Surah by Surah](https://qul.tarteel.ai/resources/recitation/abdul-basit-mujawwad-recitation)
  recitation (Mujawwad, Hafs, with segments). QUL offers this one at
  letter-level granularity as well — the only catalog entry that did when
  quranwise#85 surveyed it — but the word-level export is what is hosted here,
  since nothing highlights finer than a word.
- `audio-segments/hani-ar-rifai.json` — QUL's [Hani ar-Rifai Recitation, Ayah by
  Ayah](https://qul.tarteel.ai/resources/recitation/104) (Murattal, Hafs, with
  segments).

Both carry all 6,236 ayahs.

### What consumes them

One file in the app: `src/api/qulAudioSegments.ts`, and within it one entry
point, `fetchTimingsForReciter(surahNumber, reciterId, preferWholeSurah)`. Four
different sources sit behind it, and callers are not meant to care which one
answered — what travels downstream is whether an entry carries a playback
`window`, not where it came from.

| condition, in the order the function tests them | timing source |
|---|---|
| reciter id `1001` (Abdul Basit Mujawwad) | `abdul-basit-mujawwad.json` + `-surahs.json`, hosted here |
| `preferWholeSurah` — 8 reciters | QUL's whole-surah export zips, hot-linked straight from QUL's static CDN. **Not hosted here**; see `WHOLE_SURAH_ZIP_SOURCES` in the app's `src/reading/reciters.ts` |
| reciter id `5` (Hani ar-Rifai) | `hani-ar-rifai.json`, hosted here |
| everything else | `api.quran.com`'s own word segments |

The ordering is load-bearing: `preferWholeSurah` is tested *before* the Rifai
branch, so a "play this surah start to finish" request for Hani ar-Rifai is
served by QUL's whole-surah zip rather than by the file here. Only the per-ayah
path reaches `hani-ar-rifai.json`.

### Format

`abdul-basit-mujawwad.json` is a flat map keyed `"<surah>:<ayah>"`, each value
carrying QUL's `[wordNumber, startMs, endMs]` triples plus the ayah's own span:

```json
{
  "1:1": {
    "segments": [[1, 0, 960], [2, 960, 1470], [3, 1470, 2720], [4, 2720, 6480]],
    "duration_sec": 6,
    "duration_ms": 6480,
    "timestamp_from": 0,
    "timestamp_to": 6480
  }
}
```

**Those timestamps are absolute within the surah's audio file, not relative to
the ayah**, and they reset at each surah — they are only valid against the
surah-level MP3s named in the companion file, which is a flat map keyed by surah
number:

```json
{
  "1": {
    "surah_number": 1,
    "audio_url": "https://audio-cdn.tarteel.ai/quran/surah/abdulBasit/mujawwad/mp3/001.mp3",
    "duration": 78
  }
}
```

A word may also appear more than once per ayah here: Mujawwad repeats phrases,
so 606 ayahs hold several spans for the same word number. Join on the distinct
word number, never on the span count.

`hani-ar-rifai.json` is per-ayah audio and per-ayah timings, so each entry
carries its own URL and its segments start at zero:

```json
{
  "1:1": {
    "audio_url": "https://audio.qurancdn.com/Rifai/mp3/001001.mp3",
    "segments": [[2, 0, 1810], [3, 1820, 2770], [4, 2780, 3710]]
  }
}
```

### Why only these two

Seven QUL ayah-by-ayah exports were evaluated for quranwise#85. Six were
rejected, on two grounds that are independent of each other — fixing either one
would not clear the other.

**Data quality.** Roughly a quarter of every segment in the six is a short
placeholder rather than a measured word boundary. Counting a segment as a stub
when `end - start <= 110 ms`, measured across the full exports rather than
sampled:

| export | median segment | stub rate |
|---|---|---|
| Abdul Basit Abdul Samad, Murattal | 640 ms | 26.38% |
| Abdul Rahman Al-Sudais | 480 ms | 26.31% |
| Abu Bakr Al-Shatri | 520 ms | 26.25% |
| Mahmoud Khalil Al-Husary | 760 ms | 26.35% |
| Mishari Rashid Al-Afasy | 560 ms | 26.38% |
| Saud Al-Shuraim | 440 ms | 26.38% |
| **Hani ar-Rifai — published** | **1010 ms** | **0.27%** |

Highlighting off that data would sit on a word for a tenth of a second and then
track nothing through the gap. The threshold is stated because it moves the
digits and not the conclusion — at a wider `<= 150 ms` window the same
measurement gives 26.7–27.0% against 0.41%, which is where the slightly
different figures in commit `8fe904b` come from.

Note this is *not* a verdict on QUL's whole-surah exports for the same reciters.
Those are a different and far better export — the Afasy one measures 0.08% on
the same `<= 110 ms` test — and they are what `preferWholeSurah` hot-links.

**Licensing.** Separately, the six are ambiguous in a way the published Rifai
file is not. Every `audio_url` in them points into `audio-cdn.tarteel.ai` — six
exports × 6,236 ayahs is an index of ~37,400 direct links into Tarteel's own
hosting of someone else's performed recitation. Republishing that is closer to
redistributing an index of their media library than to shipping structural data.
`hani-ar-rifai.json` points at `audio.qurancdn.com`, which is Quran.com's public
CDN and already the app's own `AUDIO_CDN_BASE` (`src/api/quranAudio.ts`) — the
app calls it openly for every non-QUL reciter, so the file names a host this
project already uses rather than opening a new one.

To be straight about it, that contrast is not absolute: the published
`abdul-basit-mujawwad-surahs.json` does carry 114 `audio-cdn.tarteel.ai` URLs of
its own. It is one link per surah rather than one per ayah, and QUL is the only
source that exists for that recitation's timings at all, but it is the one place
this repo points at Tarteel's hosting and it should not be discovered by
surprise later.

One of the six carries a third problem on top of both of these: the export
labelled *Mahmoud Khalil Al-Husary, Murattal* in fact points at the **Muallim**
(teaching-pace) recitation throughout — a different performance under the wrong
name. See quranwise#105 before that export is adopted under any Al-Husary label.

**Do not revisit hosting the six** unless QUL's underlying alignment improves
*and* the licensing question is answered. One or the other is not enough.

### Reproducing these files

`audio-segments` is in `qwtrans.DATA_DIRS`, so [`versions.json`](#versionsjson)
covers these files like any other — same rule, regenerate it in the same commit.
Those values are `sha256(file bytes).hexdigest()[:12]` (`content_version` in
`tools/qwtrans.py`), hashed from bytes and so blind to formatting.

- **The Mujawwad files are byte-identical to the source export.** The zip's
  `segments.json` and `surah.json` hash to `ddc4aa08d941` and `5f7dd33e2d62` —
  exactly their `versions.json` entries. Nothing was transformed, so a
  re-download either reproduces them precisely or tells you QUL regenerated the
  export.
- **`hani-ar-rifai.json` is sanitised, not raw**, and so is not byte-identical —
  but it is deterministically reproducible. Sort each ayah's segments by
  `(start, end)`, then give every zero- or negative-length span an end at the
  next word's start, floored at `start + 10 ms`. 19 spans in the source needed
  that repair and 15 of them hit the floor. Replaying those two steps over the
  source zip reproduces all 6,236 ayahs exactly. The 34 ayahs that are missing a
  word's segment outright are deliberately left alone — nothing can invent them,
  and they degrade to no highlight in the app.

### Keep the source zips — they cannot be re-downloaded unattended

The exports these were built from live in the **app** repo's `.scratch/`
directory, which is gitignored there and committed nowhere in either repo. Keep
them.

QUL's download endpoint is now behind a login: `GET
/resources/recitation/<id>/download` answers `302` to
`https://qul.tarteel.ai/users/sign_in`. Its on-page resource preview is gated
the same way. So neither CI nor any script here can re-fetch a source export or
re-verify one against its origin, and if the local zips are lost the
reproduction recipe above has nothing left to run against.
