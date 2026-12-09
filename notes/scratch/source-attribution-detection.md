# Rethinking "pages likely imported from other online text collections"

**Status: OPEN, not scoped — noted 2026-12-09.** A placeholder to rethink the
sources audit, not a plan. No fix has been chosen; the obvious patch (below) was
considered and rejected.

## What the audit does today

`find_bulk_import_candidates` (`pipeline/audit.py`) flags a Main page when it
links to a `BULK_TEXT_REPO_DOMAINS` domain **and** either:

- **dominance** — the repo domain accounts for all but at most one of the
  page's external links (`repo_hits >= len(domains) - 1`), or
- **header** — the page has a `_SOURCE_HEADER_RE` section heading
  (`==स्रोतः==`, `==स्रोतम्==`, `==Sources==`, …).

Both are proxies. Neither reads what the page actually *says* about where its
text came from.

## The example that exposed it: मानसारम् (mānasāram), 2026-11 → 2026-12

Flagged under peterffreund.com in the 2026-11-01 audit, silently dropped in
2026-12-01 (peterffreund.com 28 → 27, total 323 → 322). The page did **not**
lose its attribution. Its `==सन्दर्भः==` section still reads:

    * अस्य स्रोतः अत्र अस्ति - http://www.peterffreund.com/Vedic_Literature/Vedic%20Literature%20Unicode/Upaveda/Sthapatya%20Veda/manasara.rtf

What changed: two edits on 2026-11-13 (revs 420150, 420151, user अनुनाद सिंह)
added a second archive.org link to a scan of Acharya's edition in the same
reference list. That gave 1 peterffreund link out of 3, so the dominance check
failed. The header check never applied: `सन्दर्भः` ("references") isn't a source
heading, and the attribution is inline prose (`अस्य स्रोतः अत्र अस्ति`, "its
source is here"), not a heading.

So **adding a bibliography citation removed a page from the audit**, and the
page's explicit statement of its source was never what qualified it in the
first place.

## Why the obvious patch was rejected

Dropping archive.org (or every scan/bibliography domain) from the dominance
denominator would bring मानसारम् back, but only by tuning the proxy to this one
case. The next page that cites two sources, or a different repo, or a
translation, fails the same way. The counting rule is the wrong shape for the
question.

## Things to think about when this is picked up

- Attribution is often **inline prose**, not a heading: `अस्य स्रोतः`,
  `स्रोतः अत्र`, and probably English variants. How many pages state their source
  this way, and in how many different phrasings?
- `सन्दर्भः` sections mix "copied from here" with "see also / printed edition".
  Classifying the link's *role* matters more than counting links.
- Link-count dominance is fragile under ordinary editing. It moves whenever an
  editor adds a citation, so the audit's month-to-month counts reflect edit
  noise as well as real change.
- Any new rule should be measured against the current flagged set (322) for both
  directions: what it newly catches, and what it drops.
