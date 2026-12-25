# quran-morphology-corpus.txt — the Quranic Arabic Corpus

A changed version of the Quranic Arabic Corpus morphology data, version 0.4 (Kais
Dukes, <http://corpus.quran.com>), mirrored here so the app does not depend on a
third-party repository at runtime.

It is **not** the Corpus's own file. It comes from
<https://github.com/mustafa0x/quran-morphology>, copied on 2026-09-09. That project
calls itself a fork of version 0.4: it replaced the Buckwalter letters with Arabic,
added roots to several words, corrected many roots and lemmas, and changed some tags.
Its own page lists the changes. The copy here is byte for byte what was fetched from
that project, and we have not edited it. Its SHA-256 is below.

(Until 2026-12-25 this page called the file a verbatim copy of the Corpus. That was
wrong.)

## Licence and required attribution

The corpus is distributed under the GNU General Public License. Its terms state:

> Permission is granted to copy and distribute verbatim copies of this file, but
> changing it is not allowed. This annotation can be used in any website or
> application, provided its source (the Quranic Arabic Corpus) is clearly
> indicated, and a link is made to http://corpus.quran.com

That is the Corpus's wording for its own file. The file here was changed by the
project named above, and `morphology.json` beside it was put together by us from the
roots and QUL's English word meanings. **Owner decision, 2026-12-25:** both stay in use
as they are, and the owner accepts the licence risk.

In practice:

- Don't edit this file in place. A correction is a decision for the owner.
- Any surface that shows this data must credit **the Quranic Arabic Corpus** and
  link to <http://corpus.quran.com>.

## Format

One segment per line, tab-separated:

    surah:ayah:word:segment <TAB> arabic <TAB> POS <TAB> tags

`tags` is a `|`-delimited mix of bare flags (`GEN`, `ACT_PCPL`, …) and key:value
pairs (`ROOT:`, `LEM:`, `VF:`, `MOOD:`, `FAM:`). A single word may span several
segments (prefix + stem + suffix), all sharing one `surah:ayah:word`.

**Note for consumers:** a bare `P` tag is ambiguous by position — on a particle
(`POS = P`) it means *preposition*; on a noun (`POS = N`) it means *plural*.
Decoding it without checking the POS column mislabels every preposition in the
Quran (12,992 segments).

    SHA-256: 742bfac59941b2cb09736d5b7aae694af50792261fb8450cbf6afafcc340645f
