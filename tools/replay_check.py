#!/usr/bin/env python3
# (c) 2026 Sunny Chase - Lion Studios. Source-available licence (non-commercial use free; see LICENSE). Built by Sunny Chase (https://github.com/sunnychase) with Claude (Anthropic) · The Epstein Files - Lion Studios
"""replay_check.py -- the Replay view's rules as checks, on a MADE-UP database (tools/replay_fixture.py); run by scripts/check.sh replay.
  1 every event has a page id, a read date with its precision, and exactly two different airports (no direction);
  2 a page naming three airports, one airport, one place under two names, or no readable date gives no event;
  3 a date that reads two ways, or a range of days, is never placed on a day;
  4 nothing of the page is withheld: `quote` is the page's own words (on every page, a page with a redaction label included)
    and `people` lists the people the page names, the most mentioned first; `others` is how many it names;
  5 the focus is the text typed: the entity with exactly that name, else the most mentioned one containing it. A redaction
    placeholder (a label, or a Doe-style name) is not taken as the focus; nor is a name on the desk's own suppressed list;
  6 the CSV carries the page, the date, the two airports and the people the page names; the picture carries no name;
  7 every word the view shows is one of the fixed templates of docs/REPLAY.md; replay.js holds no other wording (its other string
    literals are the frozen technical list below); the source draws a flat dashed line, not the globe's lofted, tapered arc.
"""
import json
import os
import re
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ok_n = bad_n = 0


def check(c, m):
    global ok_n, bad_n
    ok_n, bad_n = ok_n + bool(c), bad_n + (not c)
    print(("ok   " if c else "FAIL ") + m)


tmp = tempfile.mkdtemp(prefix="replay-check-")
os.environ["EFILES_DB"] = os.path.join(tmp, "fx.db"); os.environ["EFILES_CACHE"] = os.path.join(tmp, "cache")
import replay_fixture as FX  # noqa: E402
import replay  # noqa: E402
FX.make(os.environ["EFILES_DB"])
stats = replay.build(os.environ["EFILES_DB"])
again = replay.build(os.environ["EFILES_DB"])
import server  # noqa: E402
server.ROOT = tmp
NAMES = [n for _, n in FX.PEOPLE]
LABELS = [n for _, n in FX.RED]


def fresh(p):
    server._REPLAY.clear()
    return server.api_replay(p)


r = fresh({})
ev = r["events"]
by = {}
for e in ev:
    by.setdefault(e["page_id"], []).append(e)
check(stats == again and r["state"] == "ok" and r["n"] == r["total"] == len(ev) == 10 and r["span"] == ["2001-01-05", "2011-01-31"],
      "the made-up database gives its 10 events and their span; a second build gives the same counts")
check(all(e["page_id"] and e["t0"] and e["t1"] and e["prec"] in ("day", "month", "year") and e["date_text"] for e in ev), "1 every event has a page id and a read date with its precision")
check(all(e["a_id"] != e["b_id"] and (e["a_lat"], e["a_lon"]) != (e["b_lat"], e["b_lon"]) and e["a_label"] <= e["b_label"] for e in ev), "1 every event has exactly two different airports, in label order (no direction)")
check(sorted(by) == [1, 3, 4, 5, 8, 10, 11, 13, 14], "2 three airports (p2), one place under two names (p6), no readable date (p7), one airport (p9, p12): no event")
check(len(by[13]) == 1 and {by[13][0]["a_id"], by[13][0]["b_id"]} == {101, 102}, "2 two entries 230 m apart are one place: the page names exactly two airports (p13)")
check(len(by[3]) == 1 and by[3][0]["prec"] == "year" and (by[3][0]["t0"], by[3][0]["t1"]) == ("2002-01-01", "2002-12-31"), "3 a date that reads two ways (1/5/2002) sits at year precision")
check(sorted((e["t0"], e["prec"]) for e in by[8]) == [("2006-05-13", "day"), ("2006-07-01", "month")], "3 a numeric date with one reading is a day; a month name and a year is a month")
check(by[14][0]["prec"] == "month" and by[14][0]["date_text"] == "January 2011", "3 a range of days (5-7 January 2011) is the month, and the date shown is the date as read")
check(by[1][0]["people"] == ["Made Up Person One", "Made Up Person Two"] and by[1][0]["others"] == 2 and by[4][0]["people"] == ["Oftenname"] and by[4][0]["others"] == 1,
      "4 `people` lists the people the page names: two-word names, and a one-word name the record uses often (a rare single word is not listed); `others` is how many")
check("Made Up Person Two" in (by[1][0]["quote"] or ""), "4 the page's own words are in `quote`, as the page prints them")
check(all(by[p][0]["quote"] for p in (5, 10, 11)) and "Jane Doe 0" in by[5][0]["quote"],
      "4 nothing is withheld: a page with a redaction label (p5, p11) and every other page gives its quote as printed")
json.dump(["Hidden Made Up Name"], open(os.path.join(tmp, "suppressed.json"), "w"))
f = fresh({"name": "made up person one"})
check(sorted({e["page_id"] for e in f["events"]}) == [1, 5, 10] and f["focus"] == {"id": 201, "name": "Made Up Person One"} and f["total"] == 3,
      "5 the focus keeps the pages that mention the typed name (the exact name, any letter case)")
check(fresh({"name": "Person Two"})["focus"] == {"id": 202, "name": "Made Up Person Two"} and fresh({"name": "zzz no such"})["state"] == "no-focus",
      "5 a partial name takes the most mentioned entity that contains it (the badge shows the full name matched); no match says so")
check(fresh({"name": "Jane Doe 0"})["state"] == "bad-focus" and fresh({"focus": "301"})["state"] == "bad-focus", "5 a redaction label is not taken as the focus")
check(fresh({"name": "Jane Doe 7"})["state"] == "bad-focus" and fresh({"focus": "205"})["state"] == "bad-focus", "5 a Doe-style placeholder typed as a person is not taken as the focus")
check(fresh({"name": "Hidden Made Up Name"})["state"] == "bad-focus" and fresh({"focus": "203"})["state"] == "bad-focus", "5 a name on the desk's own suppressed list is not taken as the focus")
check(all(fresh({"focus": v})["state"] == "bad-focus" for v in ("abc", "inf", "nan", "1e30", "-5", "0", "12.7", "1_000", " ")), "a focus that is not an entity id is refused, never an error")
check(set(ev[0]) == {"id", "kind", "page_id", "t0", "t1", "prec", "date_text", "a_id", "a_label", "a_lat", "a_lon", "b_id", "b_label", "b_lat", "b_lon", "others", "item", "bates", "pdf_page", "quote", "people"},
      "the event's fields are the fixed list")
old = server.REPLAY_LIMIT; server.REPLAY_LIMIT = 4
cut = fresh({}); server.REPLAY_LIMIT = old
check(cut["n"] == 4 and cut["total"] == 10 and cut["span"] == ["2001-01-05", "2011-01-31"], "a limit that cuts says so: total and the whole span are still reported")

js = open(os.path.join(ROOT, "static", "replay.js"), encoding="utf-8").read()
hdr = re.search(r"const out = \['([^']*)'\];", js)
row = re.search(r"out\.push\(\[(.*?)\]\.map\(cell\)", js)
check(bool(hdr) and hdr.group(1) == "page_id,item,bates,pdf_page,date_printed_on_page,precision,airport_a,airport_b,named_on_this_page,note"
      and bool(row) and row.group(1).replace(" ", "") == "e.page_id,e.item,e.bates,e.pdf_page,e.date_text,e.prec,e.a_label,e.b_label,(e.people||[]).join(';'),T('disclaimer')",
      "6 the CSV (read in the source): page, item, Bates, the date the page prints, the two airports, the people the page names, and the fixed line on every row")
png = re.search(r"const plines = \[(.*?)\];", js, re.S)
check(bool(png) and "quote" not in png.group(1) and "focus" not in png.group(1) and "T('pngFiltered')" in js, "6 the picture's lines (read in the source) are the caption, the fixed line, the page ids and the footer; a filtered frame says it is filtered")

block = js[js.index("/* RT-BEGIN */"):js.index("/* RT-END */")]
rt = dict(re.findall(r"^\s*(\w+):\s*'((?:[^'\\]|\\.)*)',\s*$", block, re.M))
doc = open(os.path.join(ROOT, "docs", "REPLAY.md"), encoding="utf-8").read()
fence = re.search(r"<!-- templates -->\s*```text\n(.*?)```", doc, re.S)
want = dict(line.split(": ", 1) for line in fence.group(1).splitlines() if line.strip()) if fence else {}
check(len(rt) >= 40 and rt == want, "7 the %d templates in replay.js are exactly the list in docs/REPLAY.md" % len(rt))
check(all(k in rt for k in re.findall(r"\bTE?\('(\w+)'", js)), "7 every template the code asks for exists")
check(not re.search(r"(?i)\b(flew|flight|flown|travell?ed to|trip|passenger|route[sd]?\b(?! ))", " ".join(v for k, v in rt.items() if k not in ("disclaimer", "intro"))),
      "7 no template outside the two disclaimers uses a travel word")


def literals(src):
    """the string literals of a JavaScript source (comments skipped); template literals whole"""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            i = src.find("\n", i); i = n if i < 0 else i
        elif src.startswith("/*", i):
            i = src.find("*/", i) + 2
        elif c in "'\"`":
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            out.append(src[i + 1:j]); i = j + 1
        else:
            i += 1
    return out


ALLOWED = {   # every string literal with a letter that replay.js may hold outside its template list: ids, classes, tags, formats
    '#0b0d12', '#e6e8ee', '#gbhold', '#globebox', '#replay', '#replay:', '#rpbadge', '#rpcap', '#rpclock', '#rpcoarse', '#rpcsv', '#rpdate', '#rpfocus',
    '#rphold', '#rplayer', '#rplist', '#rpload', '#rpmsg', '#rpover', '#rpplay', '#rppng', '#rpshare', '#rpside', '#rpspeed', '#rpwin', '-filtered',
    '.csv', '.png', '/api/replay', '/default/', '/{z}/{y}/{x}.', '12px system-ui', '15px system-ui', '2d', '?name=', 'GoogleMapsCompatible_Level7',
    'GoogleMapsCompatible_Level9', 'MODIS_Terra_CorrectedReflectance_TrueColor', 'VIIRS_SNPP_DayNightBand', '[data-ev]', '[data-page]', '\\n', 'a', 'act',
    'bad-focus', 'button', 'canvas', 'card', 'card rp-side', 'change', 'checkbox', 'click', 'data-ev', 'data-page', 'day', 'div', 'globe', 'gnames', 'h3',
    'hit rp-row', 'image/png', 'input', 'jpg', 'label', 'leg', 'lnk', 'meta', 'modis', 'month', 'no-focus', 'not-built', 'ok', 'on', 'option',
    'page_id,item,bates,pdf_page,date_printed_on_page,precision,airport_a,airport_b,named_on_this_page,note', 'quote', 'range', 'replay', 'replay-', 'replay:', 'row',
    'rp-badge', 'rp-cap', 'rp-clock', 'rp-date', 'rp-focus', 'rp-hold', 'rp-over', 'rpbadge', 'rpcap', 'rpclock', 'rpcoarse', 'rpcsv', 'rpdate',
    'rpfocus', 'rphold', 'rplayer', 'rplist', 'rpload', 'rpmsg', 'rpover', 'rpplay', 'rppng', 'rpshare', 'rpside', 'rpspeed', 'rpwin', 'search', 'select',
    'sm', 'tag', 'text/csv', 'top', 'use strict', 'viirs', 'year',
}
rest = js[:js.index("/* RT-BEGIN */")] + js[js.index("/* RT-END */"):]
extra = sorted({s for s in literals(rest) if re.search(r"[A-Za-z]", s) and s not in rt and s not in ALLOWED})
check(not extra, "7 replay.js holds no string outside the template list and the frozen technical list (%s)" % extra[:4])
check("`" not in rest, "7 no template literal in replay.js (wording cannot hide in one)")
check("PolylineDashMaterialProperty" in js and not re.search(r"arcPositions|PolylineGlow|taperPower", js), "7 the source draws a dashed material and none of the globe's lofted, tapered arc (no direction, no path)")
check("byName" not in js and "'?name='" in js, "5 the source sends the name as typed to the server (one place decides what a name matches)")
gjs = open(os.path.join(ROOT, "static", "globe.js"), encoding="utf-8").read()
check("parentNode !== $('#gbhold')" in gjs and "rpMine()" in js, "the globe tab never draws into the replay's holder, nor the replay onto the globe tab (the shared viewer)")
check("not a reconstruction" in doc and "is not a record that anyone travelled" in doc and "quote" in doc, "the document says what the replay is not, and where the page's words appear")
print("replay_check: %d ok, %d failed" % (ok_n, bad_n))
sys.exit(1 if bad_n else 0)
