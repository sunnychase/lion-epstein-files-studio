#!/usr/bin/env python3
# (c) 2026 Sunny Chase - Lion Studios. Source-available licence (non-commercial use free; see LICENSE). Built by Sunny Chase (https://github.com/sunnychase) with Claude (Anthropic) · The Epstein Files - Lion Studios
"""replay.py -- the Replay view's events, built once from efiles.db (after ingest / merge / geo): table `replay_events`.

One event = one page + one date printed on that page. This pass makes the "leg" events:
  * a leg comes ONLY from a page that names EXACTLY two airports (two located airports more than 3 km apart; one airport
    under two names is one). A page that names three or more gives no leg: the studio does not pair airports the page did
    not pair. The two airports are stored in label order, never as from / to: the page gives no direction, nor does the studio;
  * the date is read by dates.py with its precision (day / month / year); a range or a date that can be read two ways is
    never placed on a day; a date that cannot be read gives no event. `date_text` is the date as read;
  * NOTHING of the page is withheld: `quote` is the page's own words around the date, as printed (the roughly 280 characters
    the mentions table holds), and `people` is the list of the people the page names: two-word names, and a one-word name the
    record uses at least 50 times (a surname the files use on its own), the most mentioned on the page first, at most 12.
    `others` is how many such people the page names in all.
    The pairing of a person with a page is the page's, not the studio's: "named on this page", never "flew";
  * redactions stay as the record has them: nothing here changes, removes or tries to resolve one.
A date on a page is the page's date, not the date of an event; a page that names two airports is not a record that anyone
travelled.  Usage: python3 replay.py --db efiles.db   (prints counts only)
"""
import collections
import json
import math
import os
import sqlite3
import sys

import dates

MAX_DATES_PER_PAGE = 40
ONE_WORD_MIN_MENTIONS = 50      # a one-word person name is listed only when the record uses it this often (a surname the files
                                # use on its own); rarer single words are mostly extraction noise
SAME_SPOT_KM = 3.0
COLS = """(id INTEGER PRIMARY KEY, kind TEXT, page_id INTEGER, t0 TEXT, t1 TEXT, prec TEXT, date_text TEXT,
 a_id INTEGER, a_label TEXT, a_lat REAL, a_lon REAL, b_id INTEGER, b_label TEXT, b_lat REAL, b_lon REAL,
 others INTEGER, item TEXT, bates TEXT, pdf_page INTEGER, quote TEXT, people TEXT)"""


def _km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742.0 * math.asin(min(1.0, math.sqrt(h)))


def build(path):
    db = sqlite3.connect(path, timeout=60, isolation_level=None)
    db.execute("BEGIN IMMEDIATE")                             # the old table stays readable until the new one is complete
    db.execute("DROP TABLE IF EXISTS replay_events_new")
    db.execute("CREATE TABLE replay_events_new" + COLS)
    spots = collections.defaultdict(list)                     # page -> [(entity id, label, lat, lon)], one per place on the ground
    for pid, eid, label, name, lat, lon in db.execute(
            "SELECT DISTINCT m.page_id, m.entity_id, g.label, e.name, g.lat, g.lon FROM mentions m JOIN geo g ON g.entity_id=m.entity_id "
            "JOIN entities e ON e.id=m.entity_id WHERE g.kind='airport' ORDER BY m.page_id, m.entity_id"):
        if not any(_km((lat, lon), (s[2], s[3])) < SAME_SPOT_KM for s in spots[pid]):
            spots[pid].append((eid, label or name, lat, lon))
    legs = {pid: sorted(v, key=lambda x: (x[1], x[0])) for pid, v in spots.items() if len(v) == 2}
    db.execute("CREATE TEMP TABLE _lp(page_id INTEGER PRIMARY KEY)")
    db.executemany("INSERT INTO _lp VALUES(?)", [(p,) for p in legs])
    named = collections.defaultdict(collections.Counter)      # page -> the people it names (two-word names), with their mentions
    for pid, name in db.execute("SELECT m.page_id, e.name FROM mentions m JOIN _lp ON _lp.page_id=m.page_id "
                                "JOIN entities e ON e.id=m.entity_id WHERE e.type='PERSON' AND (e.name LIKE '% %' OR e.mentions >= ?)", (ONE_WORD_MIN_MENTIONS,)):
        named[pid][name] += 1
    info = {r[0]: r[1:] for r in db.execute("SELECT p.id, p.pdf_page, p.bates, d.docket, p.item FROM pages p JOIN _lp ON _lp.page_id=p.id "
                                            "LEFT JOIN documents d ON d.id=p.doc_id")}
    per = collections.defaultdict(dict)                       # page -> (t0, t1, prec) -> (the date as read, quote)
    unread = 0
    for pid, name, quote in db.execute("SELECT m.page_id, e.name, m.quote FROM mentions m JOIN _lp ON _lp.page_id=m.page_id "
                                       "JOIN entities e ON e.id=m.entity_id WHERE e.type='DATE' ORDER BY m.page_id, m.id"):
        d = dates.parse(name)
        if not d:
            unread += 1
            continue
        per[pid].setdefault((d["t0"], d["t1"], d["prec"]), (d["text"], quote or None))
    out = []
    for pid, ds in per.items():
        if pid not in info:
            continue
        a, b = legs[pid]
        pdf_page, bates, docket, item = info[pid]
        ppl = json.dumps([n for n, _ in sorted(named[pid].items(), key=lambda x: (-x[1], x[0]))[:12]], ensure_ascii=False)
        for (t0, t1, prec), (text, q) in sorted(ds.items())[:MAX_DATES_PER_PAGE]:
            out.append(("leg", pid, t0, t1, prec, text, a[0], a[1], a[2], a[3], b[0], b[1], b[2], b[3], len(named[pid]), item,
                        bates or docket, pdf_page, q, ppl))
    out.sort(key=lambda r: (r[2], r[1], r[5]))
    db.executemany("INSERT INTO replay_events_new(kind, page_id, t0, t1, prec, date_text, a_id, a_label, a_lat, a_lon, b_id, b_label, b_lat, "
                   "b_lon, others, item, bates, pdf_page, quote, people) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", out)
    db.execute("DROP TABLE IF EXISTS replay_events")
    db.execute("ALTER TABLE replay_events_new RENAME TO replay_events")
    db.execute("CREATE INDEX replay_events_t0 ON replay_events(t0)")
    db.execute("CREATE INDEX replay_events_page ON replay_events(page_id)")
    db.execute("COMMIT")
    prec = collections.Counter(r[4] for r in out)
    stats = {"pages_naming_an_airport": len(spots), "pages_naming_exactly_two": len(legs), "pages_with_a_read_date": len(per),
             "events": len(out), "day": prec["day"], "month": prec["month"], "year": prec["year"], "dates_not_read": unread,
             "events_without_a_quote_in_the_record": sum(1 for r in out if r[18] is None)}
    db.close()
    return stats


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    argv = [a for a in sys.argv[1:] if a != "--db"]             # `--db efiles.db` like the other passes, or the path alone
    s = build(argv[0] if argv else os.environ.get("EFILES_DB", os.path.join(here, "efiles.db")))
    print("REPLAY-DONE " + " ".join("%s=%s" % kv for kv in s.items()))
