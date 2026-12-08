# Replay: the record on a clock

The Replay tab (Connections › Replay) puts the dated flight-record pages on a time slider and draws them on the globe.

## What it is

- **One dashed gold line is one page.** A line is drawn only for a page that names **exactly two airports**, while the clock is
  inside the date that page prints. A page that names three or more airports gives no line: the studio does not pair airports the
  page did not pair. The line is flat, has no direction and no start or end: it joins two names on a page. It is not a route.
- **The date is the page's.** `dates.py` reads the date as the page prints it and keeps how far it could be read: to the day, to
  the month, or to the year. A numeric date that can be read two ways (1/5/2002: 5 January or 1 May) is placed at year precision,
  never on a day. A range or a list ("5-7 January 2001", "June through August 2001") is never placed on one of its ends; "the
  1990s" and "1998-2001" are not placed at all. Two-digit years are not read. Pages dated only to a year are listed and counted;
  they are drawn only if you ask.
- **Nothing of the page is withheld.** Click a line or a row for the page viewer, the page's own words (the 280 characters around
  the date, exactly as the page prints them) and the people the page names. The pairing of a person with a page is the page's:
  the wording is "named on this page", never "flew".

## What it is not

- It is **not a reconstruction** of anyone's movements. A page that names two airports is not a record that anyone travelled, and
  a date on a page is not the date of an event. The caption says so on the globe, under it, and in every exported picture.
- **A name is not an identity.** Type a name (or part of one) as the focus and the replay keeps the pages that mention it; the
  badge above the globe shows the full name that was matched, with the reminder that other people can share a name.
- **Redactions stay as the record has them.** Nothing here changes, removes or tries to resolve a redaction. One thing the focus
  does not take: a redaction placeholder (a "Jane Doe 3" style label). The replay does not line a redacted party up against
  dates and airports; the pages themselves stay searchable and readable everywhere in the studio, quotes included.
- **Nothing is dramatized:** no camera path, no aircraft, no narration. The optional satellite layer is a public NASA GIBS product
  for the clock's date, named with its date in the caption; nothing of it is stored. An image of that date under a line still does
  not make the line a flight: read the caption.

## Limits

- The airports are the ones the studio's offline gazetteer knows. A page that names a third airport the gazetteer lacks looks
  like a page that names exactly two. A three-letter code is read as an airport only beside another code on the same line; initials
  can look like a code.
- A bare four-digit number that the extractor took for a date (a year of birth, a 24-hour time) is a page "dated only to a year":
  listed, and drawn only if you ask.
- The replay loads at most 50,000 page dates; when there are more it says so, and a focus narrows it.

## Exports

- **CSV** of the pages in the window: page id, item, Bates / docket, the date the page prints and its precision, the two airports,
  the people the page names, and the fixed line above on every row (a table of dates, airports and names is not a travel record).
- **PNG** of the frame with the caption, the fixed line above and the page ids burnt in.
- **A link** that re-opens the same clock position (and the focus you typed).

## Building it

`python3 replay.py --db efiles.db` (after ingest, merge and geo) fills the table `replay_events`; `/api/replay` serves it
(`?name=<text>` or `?focus=<entity id>`). `python3 dates.py --test` runs the date table; `scripts/check.sh replay` runs every
rule above on a made-up database.

## The fixed wording

Every word the view shows is one of these templates (`scripts/check.sh replay` compares this list with `static/replay.js`).

<!-- templates -->
```text
intro: The record on a clock. A dashed gold line is one page that names exactly two airports, drawn while the clock is inside the date that page prints. It joins two names on a page; it is not a route. Nothing here is a reconstruction of anyone’s movements.
focusPlaceholder: pages that mention the name… (empty = every page)
winLabel: window
win1: 1 day
win7: 7 days
win30: 30 days
win365: 1 year
speedLabel: speed
speed1: 1 day per second
speed7: 7 days per second
speed30: 30 days per second
coarse: also draw pages dated only to a year
layerLabel: satellite layer
layerNone: none
load: Load
play: Play
pause: Pause
csv: Pages of this window (CSV)
png: Picture of this frame (PNG)
share: Copy a link to this clock position
copied: Link copied.
caption: pages dated {from} to {to}
captionDay: pages dated {from}
disclaimer: A page that names two airports is not a record that anyone travelled. The date is the page’s, not an event’s.
span: the dated pages run from {from} to {to}
counter: pages dated in this window: {n}
drawn: pages drawn: {n}
capped: pages drawn: {n} of {m}, the first by date
truncated: the first {n} of {m} page dates are loaded: type a name to narrow
yearOnly: pages in this window dated only to a year, listed and not drawn: {n}
layerCaption: satellite layer: {product}, {date}
layerBefore: satellite layer: {product} has no image before {date}
focusBadge: pages that mention the name “{name}”
namesake: A name is not an identity: other people can share it.
noFocus: No name on the desk matches that.
badFocus: That name cannot be a focus of the replay.
notBuilt: The replay has not been built for this database: run replay.py.
empty: No page in this window.
sideHead: One page: {a} · {b}
rowLeg: {date} · {a} · {b}
rowRef: {bates} · PDF page {page}
precDay: date read to the day
precMonth: date read to the month
precYear: date read to the year
people: named on this page: {names}
peopleMore: named on this page: {names} and {n} more
peopleNone: no person is named on this page
quoteHead: the page’s words
noQuote: The record holds no quote for this date: open the page.
openPage: Open the page
moreRows: and {n} more pages in this window
pngIds: page ids: {ids}
pngMore: page ids: {ids} and {n} more
pngFiltered: a filtered view: only pages that mention a name the viewer typed
pngFooter: The Epstein Files - Lion Studios
```
