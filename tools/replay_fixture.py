#!/usr/bin/env python3
# (c) 2026 Sunny Chase - Lion Studios. Source-available licence (non-commercial use free; see LICENSE). Built by Sunny Chase (https://github.com/sunnychase) with Claude (Anthropic) · The Epstein Files - Lion Studios
"""replay_fixture.py -- a tiny MADE-UP efiles.db for the Replay checks (no record, no real name, no real airport): the tables
replay.py and /api/replay read, with one page for each rule the replay must keep.  Usage: python3 tools/replay_fixture.py out.db"""
import sqlite3
import sys

AIRPORTS = [(101, "Made-Up Field (MUF)", 10.0, 20.0), (102, "Sample Strip (SSP)", 30.0, -40.0), (103, "Example Airpark (EXA)", -15.0, 60.0),
            (104, "Made-Up Field, second spelling", 10.001, 20.001),          # 104 is the same spot as 101 under another name
            (105, "Made-Up Field annex", 10.0015, 20.0015)]                    # 105 is 230 m from 101: the same place on the ground
PEOPLE = [(201, "Made Up Person One"), (202, "Made Up Person Two"), (203, "Hidden Made Up Name"), (204, "Mononym"),
          (205, "Jane Doe 7"),                                                 # a placeholder name the extractor typed as a PERSON
          (206, "Oftenname")]                                                  # a one-word name the record uses often (60 mentions)
RED = [(301, "Jane Doe 0")]
# page id -> (airport ids, date strings, people ids, redaction ids, the quote of every date mention on the page)
PAGES = {
    1: ([101, 102], ["January 5, 2001"], [201, 202], [], "On January 5, 2001 Made Up Person Two is listed between MUF and SSP."),
    2: ([101, 102, 103], ["March 3, 2001"], [201], [], "Three airports on one page: no leg."),
    3: ([102, 103], ["1/5/2002"], [202], [], "A date that reads two ways, 1/5/2002."),
    4: ([101, 103], ["2003"], [204, 206], [], "A year only, 2003."),
    5: ([101, 102], ["June 2004"], [201], [301], "June 2004, with Jane Doe 0 named in the same line."),
    6: ([101, 104], ["May 9, 2005"], [201], [], "One spot under two names: not two airports."),
    7: ([102, 103], ["last summer"], [201], [], "No readable date: no event."),
    8: ([101, 102], ["13/5/2006", "July 2006"], [203, 204], [], "Two dates on one page, 13/5/2006 and July 2006."),
    9: ([103], ["May 1, 2007"], [201], [], "One airport: no leg."),
    10: ([101, 102], ["August 8, 2008"], [201, 203], [], "August 8, 2008: Made Up Person One and Hidden Made Up Name, MUF and SSP."),
    11: ([101, 102], ["September 9, 2009"], [], [301], "September 9, 2009, MUF and SSP; the label is cut by the quote's edge: Doe"),
    12: ([103], ["May 2, 2007"], [205], [], "A placeholder name typed as a person."),
    13: ([101, 105, 102], ["October 10, 2010"], [], [], "October 10, 2010: one field under two entries, and SSP."),
    14: ([102, 103], ["5-7 January 2011"], [], [], "A range of days, 5-7 January 2011: the month, not a day."),
}


def make(path):
    db = sqlite3.connect(path)
    db.executescript("""
    CREATE TABLE items(id TEXT PRIMARY KEY, title TEXT, url TEXT, source_dir TEXT, pdf TEXT, mode TEXT, ingested TEXT, pages INTEGER, note TEXT);
    CREATE TABLE documents(id INTEGER PRIMARY KEY, item TEXT, case_no TEXT, docket TEXT, filed TEXT, title TEXT, first_page INTEGER, last_page INTEGER, npages INTEGER, bates_begin TEXT, bates_end TEXT, path TEXT);
    CREATE TABLE pages(id INTEGER PRIMARY KEY, item TEXT, doc_id INTEGER, pdf_page INTEGER, doc_page INTEGER, text TEXT, chars INTEGER, pdf_path TEXT, image_path TEXT, bates TEXT, photo INTEGER DEFAULT 0);
    CREATE TABLE entities(id INTEGER PRIMARY KEY, type TEXT, name TEXT, norm TEXT UNIQUE, mentions INTEGER DEFAULT 0, docs INTEGER DEFAULT 0, note TEXT);
    CREATE TABLE mentions(id INTEGER PRIMARY KEY, entity_id INTEGER, page_id INTEGER, doc_id INTEGER, start INTEGER, end INTEGER, quote TEXT, surface TEXT);
    CREATE TABLE geo(entity_id INTEGER PRIMARY KEY, lat REAL, lon REAL, country TEXT, kind TEXT, label TEXT, source TEXT);
    """)
    db.execute("INSERT INTO items(id, title) VALUES('made-up-item', 'A made-up item')")
    db.execute("INSERT INTO documents(id, item, docket) VALUES(1, 'made-up-item', 'MADE-UP 1-1')")
    ent = [(i, "PLACE", n) for i, n, _, _ in AIRPORTS] + [(i, "PERSON", n) for i, n in PEOPLE] + [(i, "REDACTION", n) for i, n in RED]
    for i, t, n in ent:
        db.execute("INSERT INTO entities(id, type, name, norm, mentions) VALUES(?,?,?,?,?)", (i, t, n, t.lower() + ":" + n.lower(), 60 if n == "Oftenname" else 0))
    for i, n, lat, lon in AIRPORTS:
        db.execute("INSERT INTO geo VALUES(?,?,?,?,?,?,?)", (i, lat, lon, "Nowhere", "airport", n, "made-up"))
    did = 400
    for pid, (aps, ds, ppl, reds, quote) in PAGES.items():
        db.execute("INSERT INTO pages(id, item, doc_id, pdf_page, text, bates) VALUES(?,?,?,?,?,?)", (pid, "made-up-item", 1, pid, quote, "MU%06d" % pid))
        for e in aps + ppl + reds:
            db.execute("INSERT INTO mentions(entity_id, page_id, doc_id, quote, surface) VALUES(?,?,?,?,?)", (e, pid, 1, quote, ""))
        for d in ds:
            did += 1
            db.execute("INSERT INTO entities(id, type, name, norm) VALUES(?,?,?,?)", (did, "DATE", d, "date:%d:%s" % (did, d)))
            db.execute("INSERT INTO mentions(entity_id, page_id, doc_id, quote, surface) VALUES(?,?,?,?,?)", (did, pid, 1, quote, d))
    db.commit(); db.close()


if __name__ == "__main__":
    make(sys.argv[1])
