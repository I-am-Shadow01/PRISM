"""Narrow, attributable checks using a primary publisher's official RSS feed.

No input URL is fetched. Numbers and dates are derived from the report itself;
neither article text nor an inferred true/false verdict is published.
"""
import datetime as dt
from decimal import Decimal
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
import re
import unicodedata
from xml.etree import ElementTree as ET

META_FEED = "https://about.fb.com/news/feed/"
META_POST = re.compile(r"https://about\.fb\.com/news/[0-9]{4}/(?:0[1-9]|1[0-2])/[a-z0-9-]+/\Z")
CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"
LIMIT = 900_000
WINDOW = dt.timedelta(days=4)
MONTHS = {m.lower(): i for i, m in enumerate(
    ("January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"), 1)}
THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")
COUNTS = {
    name: re.compile(name + r"\s*([0-9]{1,9}(?:,[0-9]{3})*(?:\.[0-9]{1,3})?)\s*(ล้าน|แสน|หมื่น|พัน)?\s*(?:บัญชี)?(?=\s*(?:(?:,\s*|\s+)(?:Facebook|Instagram)\b|$))", re.I)
    for name in ("Instagram", "Facebook")
}
CUTOFF = re.compile(
    r"\bas of (\d{1,2}) ([a-z]+) (\d{4}),\s+[^.]{0,350}"
    r"accounts across Facebook and Instagram in Australia[^.]{0,120}under 16\b", re.I
)


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).translate(THAI_DIGITS).split())


def headline_counts(title):
    text = normalized(title)
    folded = text.casefold()
    if not (re.search(r"\bmeta\s+(?:ปิด|ระงับ|จำกัด)(?:การเข้าถึง)?บัญชี", folded) and "ออสเตรเลีย" in text and "บัญชี" in text
            and re.search(r"(?:ต่ำกว่า|ต่ำ|ไม่ถึง|อายุต่ำกว่า)\s*16\s*ปี", text)):
        return {}
    values = {}
    for label, expr in COUNTS.items():
        matches = list(expr.finditer(text))
        if len(matches) != 1:
            return {}
        numeral, suffix = matches[0].groups()
        value = Decimal(numeral.replace(",", "")) * {
            "ล้าน": 10**6, "แสน": 10**5, "หมื่น": 10**4, "พัน": 10**3, None: 1
        }[suffix]
        if not 0 < value <= 10**8 or value != int(value):
            return {}
        values[label] = int(value)
    return values


class ReportHTML(HTMLParser):
    """Read only visible text and table cells; ignore all embedded programs."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text, self.tables = [], []
        self.table, self.row, self.cell = None, None, None
        self.ignored = None

    def handle_starttag(self, tag, _):
        if self.ignored:
            return
        if tag in {"script", "style", "template", "noscript"}:
            self.ignored = tag
        elif tag == "table":
            self.table = []
        elif tag == "tr" and self.table is not None:
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell = []
        elif tag in {"p", "br", "li"}:
            self.text.append(" ")

    def handle_endtag(self, tag):
        if self.ignored:
            if tag == self.ignored:
                self.ignored = None
            return
        if tag in {"td", "th"} and self.cell is not None and self.row is not None:
            self.row.append(normalized("".join(self.cell)))
            self.cell = None
        elif tag == "tr" and self.row is not None and self.table is not None:
            self.table.append(self.row)
            self.row, self.cell = None, None
        elif tag == "table" and self.table is not None:
            self.tables.append(self.table)
            self.table, self.row, self.cell = None, None, None
        elif tag in {"p", "li"}:
            self.text.append(" ")

    def handle_data(self, data):
        if not self.ignored:
            self.text.append(data)
            if self.cell is not None:
                self.cell.append(data)


def report_table(raw, published):
    html = ReportHTML()
    html.feed(raw)
    cutoffs = CUTOFF.findall(normalized("".join(html.text)))
    if len(cutoffs) != 1:
        return None
    day, month, year = cutoffs[0]
    try:
        cutoff = dt.date(int(year), MONTHS[month.lower()], int(day))
    except (ValueError, KeyError):
        return None
    if not dt.timedelta(0) <= published.date() - cutoff <= dt.timedelta(days=60):
        return None
    tables = []
    for table in html.tables:
        if not table or table[0] != ["Platform", "Number of accounts for which access was removed"]:
            continue
        fields = {}
        for row in table[1:]:
            if (len(row) != 2 or row[0].lower() in fields or not
                    re.fullmatch(r"(?:[1-9][0-9]{0,7}|[1-9][0-9]{0,2}(?:,[0-9]{3}){1,2})", row[1])):
                break
            fields[row[0].lower()] = int(row[1].replace(",", ""))
        else:
            if set(fields) == {"facebook", "instagram", "total"}:
                if fields["facebook"] + fields["instagram"] == fields["total"]:
                    tables.append(fields)
    if len(tables) == 1:
        return {"asOf": cutoff.isoformat(), "counts": tables[0]}
    return None


def parse_meta(raw):
    if len(raw) > LIMIT or b"\x00" in raw or re.search(br"<!\s*(DOCTYPE|ENTITY)", raw, re.I):
        raise ValueError("unexpected Meta RSS")
    root = ET.fromstring(raw)
    if root.tag != "rss" or root.findtext("channel/link", "").rstrip("/") != "https://about.fb.com/news":
        raise ValueError("not the official Meta newsroom feed")
    reports = {}
    for item in root.findall("./channel/item")[:20]:
        url = item.findtext("link", "")
        title = normalized(item.findtext("title", "")).casefold()
        if not META_POST.fullmatch(url) or not all(k in title for k in ("australia", "social media", "compliance")):
            continue
        try:
            stamp = parsedate_to_datetime(item.findtext("pubDate", ""))
        except (ValueError, TypeError, OverflowError):
            continue
        content = item.findtext(CONTENT, "")
        if stamp is None or stamp.tzinfo is None or not 1 <= len(content) <= 70_000:
            continue
        result = report_table(content, stamp)
        # A URL with repeated entries must not produce an arbitrary result.
        if result:
            reports.setdefault(url, []).append((stamp, result))
    return [(url, group[0][0], group[0][1]) for url, group in reports.items() if len(group) == 1]


def check_meta(rows, fetch):
    pending = [(row, headline_counts(row.get("title", ""))) for row in rows
               if row.get("sourceId") == "blognone-headlines"]
    candidates = [(row, counts) for row, counts in pending if counts]
    if not candidates:
        return
    try:
        raw, _ = fetch(META_FEED, {"User-Agent": "PRISM Source Audit",
                                  "Accept": "application/rss+xml, application/xml"},
                       timeout=7, limit=LIMIT, attempts=1)
        reports = parse_meta(raw)
    except (OSError, ValueError, ET.ParseError):
        reports = []
        unavailable = True
    else:
        unavailable = False
    for row, numbers in candidates:
        stamp = dt.datetime.fromisoformat(row["published"])
        matched = [x for x in reports if abs(x[1] - stamp) <= WINDOW]
        if len(matched) != 1:
            row["originalCheck"] = {"kind": "meta-au-account-counts", "status":
                "source-unavailable" if unavailable else "ambiguous" if matched else "no-matching-record"}
            continue
        url, _, record = matched[0]
        row["originalCheck"] = {"kind": "meta-au-account-counts", "status": "source-compared",
                                "url": url, "headlineCounts": numbers, **record}

SQLITE_RELEASE_FORMAT = "https://www.sqlite.org/releaselog/{}.html"
SQLITE_VERSION = re.compile(r"(?<![0-9.])(?:[1-9][0-9]?)(?:\.[0-9]{1,2}){2}(?![0-9.])")


SQLITE_NEWS = "https://www.sqlite.org/news.html"
SQLITE_NEWS_LIMIT = 800_000
SQLITE_NEWS_ID = re.compile(r"https://www\.sqlite\.org/news\.html#(\d{4}_\d\d_\d\d)\Z")
SQLITE_HUMAN_CLAIM = (
    r"Up until the prior release \((?P<version>[0-9.]+)\), all SQLite code was "
    r"carefully hand-crafted by humans\. That has had to change\."
)


def sqlite_project_statement(raw):
    """Return a dated first-party statement, not an audit of authorship."""
    if len(raw) > SQLITE_NEWS_LIMIT:
        return None
    html = ReportHTML()
    html.feed(raw.decode("utf-8"))
    text = normalized("".join(html.text))
    # Segment on release headings so we attribute the statement to the entry
    # that contains it, rather than to the date of a newer entry above it.
    sections = re.split(r"(\d{4}-\d\d-\d\d)\s+-\s+Version\s+[0-9.]+", text)
    found = []
    for day, section in zip(sections[1::2], sections[2::2]):
        statements = list(re.finditer(SQLITE_HUMAN_CLAIM, section, re.I))
        for match in statements:
            try:
                published = dt.date.fromisoformat(day)
            except ValueError:
                return None
            version = match["version"]
            if SQLITE_VERSION.fullmatch(version):
                found.append((published, version))
    return found[0] if len(found) == 1 else None


def check_sqlite(rows, fetch):
    candidates = []
    for row in rows:
        if row.get("sourceId") != "blognone-headlines":
            continue
        title = normalized(row.get("title", ""))
        versions = set(SQLITE_VERSION.findall(title))
        if (re.search(r"\bSQLite\b", title, re.I) and any(word in title for word in ("เวอร์ชัน", "รุ่น")) and len(versions) == 1):
            candidates.append((row, next(iter(versions))))
    queried = {}
    statement = None
    looked_up_statement = False
    for row, version in candidates:
        url = SQLITE_RELEASE_FORMAT.format(version.replace(".", "_"))
        if version not in queried and len(queried) < 2:
            try:
                raw, _ = fetch(url, {"User-Agent": "PRISM Source Audit", "Accept": "text/html"},
                               timeout=6, limit=200_000, attempts=1)
                html = ReportHTML()
                html.feed(raw.decode("utf-8"))
                heading = r"SQLite Release " + re.escape(version) + r" On (\d{4}-\d\d-\d\d)"
                dates = {dt.date.fromisoformat(day) for day in re.findall(heading, normalized("".join(html.text)))}
            except (OSError, ValueError):
                queried[version] = "source-unavailable", None
            else:
                queried[version] = ("source-compared", dates.pop()) if len(dates) == 1 else ("no-matching-record", None)
        status, date = queried.get(version, ("no-matching-record", None))
        if date and date > dt.datetime.fromisoformat(row["published"]).date():
            status, date = "no-matching-record", None
        current = {"kind": "sqlite-release-date", "status": status}
        if date:
            current.update(releasedOn=date.isoformat(), version=version, url=url)
            title = normalized(row.get("title", ""))
            if "สุดท้าย" in title and "มนุษย์" in title and "เขียน" in title:
                if not looked_up_statement:
                    looked_up_statement = True
                    try:
                        raw, _ = fetch(SQLITE_NEWS, {"User-Agent": "PRISM Source Audit", "Accept": "text/html"},
                                       timeout=6, limit=SQLITE_NEWS_LIMIT, attempts=1)
                        statement = sqlite_project_statement(raw)
                    except (OSError, ValueError):
                        pass
                if statement:
                    published, reported_version = statement
                    article_date = dt.datetime.fromisoformat(row["published"]).date()
                    if reported_version == version and date <= published <= article_date:
                        current.update(statementOn=published.isoformat(),
                                       statementUrl=SQLITE_NEWS + "#" + published.strftime("%Y_%m_%d"))
        row["originalCheck"] = current


def check(rows, fetch):
    check_meta(rows, fetch)
    check_sqlite(rows, fetch)
