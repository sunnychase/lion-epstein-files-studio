#!/usr/bin/env python3
# (c) 2026 Sunny Chase - Lion Studios. Source-available licence (non-commercial use free; see LICENSE). Built by Sunny Chase (https://github.com/sunnychase) with Claude (Anthropic) · The Epstein Files - Lion Studios
"""dates.py -- read the date a page prints, and say how precisely it could be read (the Replay view's clock).

parse(text) -> {"t0": "YYYY-MM-DD", "t1": "YYYY-MM-DD", "prec": "day" | "month" | "year", "text": the date as read} or None.

The rule (never a guess, never more precise than the words):
  * a date with a month NAME and a day is read to the day ("January 5, 2001", "5 Jan 2001", "Jan. 5th, 2001"); ISO dates too;
  * a month name and a year is read to the month; a bare year to the year;
  * a NUMERIC date (1/5/2001) is read to the day only when it can be read one way: one of the two numbers is over 12, or both
    are equal. When it can be read two ways (day-first or month-first) the month is unknown as well, so it is placed at YEAR
    precision. Two-digit years are not read at all (the century would be a guess);
  * a RANGE or a list is never placed on one of its ends: "5-7 January 2001" and "between 3 and 10 March 2001" are the month,
    "June through August 2001" is the year, "1998-2001" and "the 1990s" are not placed at all. Any other number left beside a
    day-date (apart from a clock time) lowers it the same way; so does a second month name;
  * a day-first number counts as a day only when it stands alone or after one of a few words (on, the, dated, a weekday ...):
    "page 5 May 2001", "Box 5 March 2001", "$5 March 2001", "10:30 May 2001" are the month;
  * a year outside 1950-2029, a day the month does not have, or words without a year ("last summer", "Monday") give None.
A date on a page is the page's date, not the date of an event.  `python3 dates.py --test` runs the table below.
"""
import calendar
import re
import sys

LO, HI = 1950, 2029
_M = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
      "january": 1, "february": 2, "march": 3, "april": 4, "june": 6, "july": 7, "august": 8, "september": 9, "october": 10,
      "november": 11, "december": 12}
_NAMES = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
_MON = "(" + "|".join(sorted(_M, key=len, reverse=True)) + r")\.?"
_Y = r"((?:19|20)\d\d)"
_ISO = re.compile(r"(?<![\d:/.-])" + _Y + r"-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])(?![\d:/.-])")
_MDY = re.compile(r"\b" + _MON + r"\s+(\d{1,2})(?:st|nd|rd|th)?\s*[,.]?\s+" + _Y + r"\b", re.I)
_BEFORE = r"""(?<![^\s(\[,;:"'])"""                        # a day-first number stands alone: after a space or opening punctuation, never glued ($5, A5, N5)
_DMY = re.compile(_BEFORE + r"(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?" + _MON + r"\s*,?\s+" + _Y + r"\b", re.I)
_DMYH = re.compile(_BEFORE + r"(\d{1,2})-" + _MON + r"-" + _Y + r"\b", re.I)                      # 05-Jan-2001, a common log form
_MY = re.compile(r"\b" + _MON + r"\s*,?\s+(?:of\s+)?" + _Y + r"\b", re.I)
_NUM = re.compile(r"(?<![\d/.:-])(\d{1,2})([/.-])(\d{1,2})\2(\d{2,4})(?![\d/.:-])")
_YEAR = re.compile(r"(?<![\d:/.-])" + _Y + r"(?![\d:/.-]|'?s\b)")
_DECADE = re.compile(r"(?<!\d)(?:19|20)\d0'?s\b", re.I)
_ANYYEAR = re.compile(r"(?<!\d)" + _Y + r"(?!\d)")
_MONWORD = re.compile(r"\b" + _MON + r"(?![a-z])", re.I)
_CLOCK = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:[ap]\.?m\.?)?|\b\d{1,2}\s*[ap]\.?m\b\.?", re.I)
# the only words that may stand right before a day-first number ("on 5 March 2001"); any other word there ("page 5", "Box 5",
# "Gate 12", "Part 2") means the number is not known to be a day, and the date is lowered to its month
_MAYPRECEDE = re.compile(r"(?:^|[(\[,;\"']|\b(?:on|the|of|dated?|circa|ca|about|around|before|after|since|until|till|by|from|sent|received|filed|signed|entered|"
                         r"mon|monday|tue|tues|tuesday|wed|wednesday|thu|thur|thurs|thursday|fri|friday|sat|saturday|sun|sunday)[.,:]?)\s*$", re.I)


def _valid(y, m=1, d=1):
    return LO <= y <= HI and 1 <= m <= 12 and 1 <= d <= calendar.monthrange(y, m)[1]


def _day(y, m, d, text):
    s = "%04d-%02d-%02d" % (y, m, d)
    return {"t0": s, "t1": s, "prec": "day", "text": text}


def _month(y, m):
    return {"t0": "%04d-%02d-01" % (y, m), "t1": "%04d-%02d-%02d" % (y, m, calendar.monthrange(y, m)[1]), "prec": "month", "text": "%s %d" % (_NAMES[m], y)}


def _year(y):
    return {"t0": "%04d-01-01" % y, "t1": "%04d-12-31" % y, "prec": "year", "text": str(y)}


def parse(text):
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    if not s or _DECADE.search(s):
        return None                               # "the 1990s": ten years, not placed
    years = {int(y) for y in _ANYYEAR.findall(s)}
    if len(years) != 1:
        return None                               # no year, or "1998-2001": several years, not placed
    y = years.pop()
    if not _valid(y):
        return None
    months = {_M[m.lower()] for m in _MONWORD.findall(s)}

    def lowered(m):
        """a day-date that is not alone in its text: the month if the text names exactly that one month, else the year"""
        return _month(y, m) if months <= {m} else _year(y)

    def alone(match):
        """nothing else numeric beside the matched date (clock times aside) and no second month"""
        rest = _CLOCK.sub(" ", re.sub(r"T(?=\d{2}:)", " ", s[:match.start()] + " " + s[match.end():]))
        return not re.search(r"\d", rest) and len(months) <= 1

    m = _ISO.search(s)
    if m:
        mo, d = int(m.group(2)), int(m.group(3))
        if not _valid(y, mo, d):
            return _year(y)
        return _day(y, mo, d, m.group(0)) if alone(m) and not months else _year(y)
    for rx, gm, gd in ((_MDY, 1, 2), (_DMY, 2, 1), (_DMYH, 2, 1)):
        m = rx.search(s)
        if m:
            mo, d = _M[m.group(gm).lower()], int(m.group(gd))
            day_first_ok = gd == 2 or bool(_MAYPRECEDE.search(s[:m.start()]))
            if not _valid(y, mo, d) or not alone(m) or not day_first_ok:
                return lowered(mo)                # no such day, a range, a list, "page 5 May 2001"
            return _day(y, mo, d, m.group(0))
    m = _MY.search(s)
    if m:
        mo = _M[m.group(1).lower()]
        return _month(y, mo) if months == {mo} else _year(y)   # "June through August 2001": the year
    m = _NUM.search(s)
    if m:
        a, b = int(m.group(1)), int(m.group(3))
        if len(m.group(4)) != 4:
            return None                           # 1/5/01: the century would be a guess
        if a > 12 and b > 12:
            return None                           # no reading has a month
        if a != b and a <= 12 and b <= 12:
            return _year(y)                       # 1/5/2001: 5 January or 1 May; the month is unknown too
        mo, d = (b, a) if a > 12 else (a, b)      # 13/5/2001 day first; 5/13/2001 month first; 5/5/2001 both the same
        if not _valid(y, mo, d) or not alone(m) or months:
            return _year(y)
        return _day(y, mo, d, m.group(0))
    if _YEAR.search(s):
        return _year(y)
    return None


TABLE = [  # (text, t0, t1, prec) or (text, None)
    ("January 5, 2001", "2001-01-05", "2001-01-05", "day"),
    ("Jan. 5th, 2001", "2001-01-05", "2001-01-05", "day"),
    ("Sept 9 2002", "2002-09-09", "2002-09-09", "day"),
    ("5 January 2001", "2001-01-05", "2001-01-05", "day"),
    ("the 5th of January, 2001", "2001-01-05", "2001-01-05", "day"),
    ("2003-11-30", "2003-11-30", "2003-11-30", "day"),
    ("Monday, January 5, 2001 10:30 AM", "2001-01-05", "2001-01-05", "day"),   # a clock time beside the date does not lower it
    ("on or about March 2005", "2005-03-01", "2005-03-31", "month"),
    ("February of 2004", "2004-02-01", "2004-02-29", "month"),
    ("February 30, 2001", "2001-02-01", "2001-02-28", "month"),   # the month has no such day: the month and year still stand
    ("2001", "2001-01-01", "2001-12-31", "year"),
    ("the summer of 2002", "2002-01-01", "2002-12-31", "year"),
    ("13/5/2001", "2001-05-13", "2001-05-13", "day"),             # one reading
    ("5/13/2001", "2001-05-13", "2001-05-13", "day"),             # one reading
    ("5/5/2001", "2001-05-05", "2001-05-05", "day"),              # both readings agree
    ("1/5/2001", "2001-01-01", "2001-12-31", "year"),             # AMBIGUOUS: never guessed to a day or a month
    ("05-01-2001", "2001-01-01", "2001-12-31", "year"),           # AMBIGUOUS
    ("12.11.1999", "1999-01-01", "1999-12-31", "year"),           # AMBIGUOUS
    ("1/5/01", None),                                             # two-digit year: not read
    ("13/14/2001", None),                                         # no month in either reading
    ("May", None), ("last summer", None), ("Monday", None), ("", None),
    ("1949", None), ("2030", None),                               # outside the studio's range
    ("N908JE 1234567", None),                                     # digits that are not a year
    # ranges and lists: never one of their ends (second review, M6)
    ("the 1990s", None), ("the mid-1990's", None), ("1998-2001", None), ("from 1998 to 2001", None),
    ("5-7 January 2001", "2001-01-01", "2001-01-31", "month"),
    ("between 3 and 10 March 2001", "2001-03-01", "2001-03-31", "month"),
    ("January 5 and 9, 2001", "2001-01-01", "2001-12-31", "year"),      # a list of days: not one of them (the year is all that is read)
    ("June through August 2001", "2001-01-01", "2001-12-31", "year"),
    ("May 2001 to June 2001", "2001-01-01", "2001-12-31", "year"),
    ("January 5, 2001 to March 9, 2001", "2001-01-01", "2001-12-31", "year"),
    ("2003-11-30 to 2003-12-05", "2003-01-01", "2003-12-31", "year"),
    ("13/5/2001 - 15/5/2001", "2001-01-01", "2001-12-31", "year"),
    # numbers that are not a day (S2)
    ("10:30 May 2001", "2001-05-01", "2001-05-31", "month"),
    ("page 5 May 2001", "2001-05-01", "2001-05-31", "month"),
    ("Exhibit 12 March 2004", "2004-03-01", "2004-03-31", "month"),
    ("No. 7 June 2002", "2002-06-01", "2002-06-30", "month"),
    # second review S1: only a few words may stand before a day-first number; anything else gives the month
    ("$5 March 2001", "2001-03-01", "2001-03-31", "month"), ("A5 March 2001", "2001-03-01", "2001-03-31", "month"),
    ("Box 5 March 2001", "2001-03-01", "2001-03-31", "month"), ("Day 5 March 2001", "2001-03-01", "2001-03-31", "month"),
    ("Part 2 May 2001", "2001-05-01", "2001-05-31", "month"), ("Gate 12 June 2003", "2003-06-01", "2003-06-30", "month"),
    ("ext 12 March 2004", "2004-03-01", "2004-03-31", "month"),
    ("on 5 March 2001", "2001-03-05", "2001-03-05", "day"), ("dated 5 March 2001", "2001-03-05", "2001-03-05", "day"),
    ("Monday, 5 March 2001", "2001-03-05", "2001-03-05", "day"), ("(5 March 2001)", "2001-03-05", "2001-03-05", "day"),
    ("05-Jan-2001", "2001-01-05", "2001-01-05", "day"), ("2001-01-05T10:30:00", "2001-01-05", "2001-01-05", "day"),
    ("Jan. 17. 2019", "2019-01-17", "2019-01-17", "day"),        # a dot after the day: a form the real logs use
    ("Thur 7/12/2018", "2018-01-01", "2018-12-31", "year"),      # a weekday does not settle day-first or month-first: not guessed
    ("Ma 2 2018", "2018-01-01", "2018-12-31", "year"),           # a clipped month name is not a month
    ("Appendix to 5 March 2001", "2001-03-01", "2001-03-31", "month"), ("Time: 30 May 2001", "2001-05-01", "2001-05-31", "month"),
    ("Date: 5 March 2001", "2001-03-05", "2001-03-05", "day"), ("Filed: 5 March 2001", "2001-03-05", "2001-03-05", "day"),
]


def _test():
    bad = 0
    for row in TABLE:
        got = parse(row[0])
        if got:
            got = {k: got[k] for k in ("t0", "t1", "prec")}
        want = None if row[1] is None else {"t0": row[1], "t1": row[2], "prec": row[3]}
        if got != want:
            bad += 1
            print("FAIL %r: got %r, want %r" % (row[0], got, want))
    texts = [parse(t)["text"] for t in ("Jan. 5th, 2001", "5-7 January 2001", "the summer of 2002")]
    if texts != ["Jan. 5th, 2001", "January 2001", "2002"]:
        bad += 1
        print("FAIL the date as read: %r" % (texts,))
    print("dates: %d forms, %d failed" % (len(TABLE), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(_test() if "--test" in sys.argv else 0)
