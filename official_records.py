"""Scoped official document matching. Fetch only links from bounded known origins."""
import datetime as dt
import re
from urllib.parse import urljoin

from original_claims import MONTHS, ReportHTML, normalized

BANK_INDEX = "https://www.sc.com/en/media/press-releases/"
BANK_NOTE = re.compile(r"https://www\.sc\.com/en/press-release/[a-z0-9-]{8,100}/\Z")
UNESCO = "https://ich.unesco.org/en/RL/chud-thai-knowledge-craftsmanship-and-practices-of-the-thai-national-costume-02321"
MFA = "https://www.mfa.go.th/en/content/unescochudthai-eng?cate=5d5bcb4e15e39c306000683c"
YOUTUBE = "https://blog.youtube/news-and-events/youtube-ai-music-artist-protections/"
RELEASE_WINDOW = dt.timedelta(days=4)
HEADERS = {"User-Agent": "PRISM Source Audit", "Accept": "text/html"}


class Document(ReportHTML):
    def __init__(self):
        super().__init__()
        self.hrefs = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if not self.ignored and tag == "a":
            url = dict(attrs).get("href")
            self.anchor = (url, []) if url else None

    def handle_data(self, data):
        super().handle_data(data)
        if self.anchor and not self.ignored:
            self.anchor[1].append(data)

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if tag == "a" and self.anchor:
            url, words = self.anchor
            self.hrefs.append((url, normalized(" ".join(words)).casefold()))
            self.anchor = None


def read(fetch, url, limit=550_000):
    raw, _ = fetch(url, HEADERS, timeout=7, limit=limit, attempts=1)
    document = Document()
    document.feed(raw.decode("utf-8"))
    return document


def words(document):
    return normalized(" ".join(document.text))


SHORT_MONTHS = {k[:3]: i for k, i in MONTHS.items()}


def date_value(day, month, year):
    return dt.date(int(year), SHORT_MONTHS[month.lower()[:3]], int(day))


def bank(fetch):
    title = "update on recent disruption to mobile and online banking"
    links = {urljoin(BANK_INDEX, url) for url, label in read(fetch, BANK_INDEX).hrefs if title in label}
    links = {url for url in links if BANK_NOTE.fullmatch(url)}
    if len(links) != 1:
        return None
    link = links.pop()
    page = words(read(fetch, link))
    folded = page.casefold()
    header = re.search(r"update on recent disruption to mobile and online banking\s+(\d{1,2}) ([a-z]{3}) (\d{4})", folded)
    if not header or not all(p in folded for p in (
        "unusual but limited activity", "temporarily suspend internet and mobile banking services in a number of markets",
        "progressively restoring services",
    )):
        return None
    issued = date_value(*header.groups())
    return {"url": link, "publishedOn": issued.isoformat()}


def culture(fetch):
    primary = words(read(fetch, UNESCO)).casefold()
    registered = re.search(r"inscribed in (\d{4})\s*\(\s*(\d+\.com)\s*\)\s*on the representative list",
                           primary)
    if not registered or "chud thai" not in primary or "thailand" not in primary:
        return None
    year, session = registered.groups()
    text = words(read(fetch, MFA)).casefold()
    decision = re.search(
        r"the decision was made during the (\d+)(?:st|nd|rd|th) session[^.]{20,450}"
        r"held on (\d{1,2}) ([a-z]+) (\d{4}) in xiamen", text)
    if not decision or "chud thai" not in text or "representative list of the intangible cultural heritage" not in text:
        return None
    session_number, day, month, decision_year = decision.groups()
    issued = date_value(day, month, decision_year)
    if year != decision_year or session != session_number + ".com":
        return None
    return {"url": UNESCO, "contextUrl": MFA, "publishedOn": issued.isoformat(), "sessionNumber": int(session_number)}


def youtube(fetch):
    text = words(read(fetch, YOUTUBE)).casefold()
    # Match the policy in YouTube's own section, not a testimonial elsewhere.
    date = re.search(r"waleed diab.{0,140}?\b([a-z]{3}) (\d{1,2}), (\d{4})\b", text)
    policy = re.search(r"subscription payouts favor human artists(?P<section>.{1,850}?)"
                       r"discovery that puts artists first", text)
    if not date or not policy or not re.search(
        r"currently rolling out changes to exclude tracks that are fully ai from subscription payouts\b",
        policy["section"],
    ):
        return None
    month, day, year = date.groups()
    return {"url": YOUTUBE, "publishedOn": date_value(day, month, year).isoformat()}


def check(rows, fetch):
    hits = {}
    for row in rows:
        sid = row["sourceId"]
        title = normalized(row["title"]).casefold()
        if sid == "blognone-headlines" and all(t in title for t in ("standard chartered", "ปิด", "ออนไลน์")):
            kind, provider = "bank-bulletin", bank
        elif sid == "blognone-headlines" and all(t in title for t in ("youtube", "จ่าย", "เพลง", "ai")):
            kind, provider = "youtube-music-payout", youtube
        elif sid == "wiki-th-timeline" and all(t in title for t in ("ยูเนสโก", "ขึ้นทะเบียน", "ชุดไทย")):
            kind, provider = "unesco-inscription", culture
        else:
            continue
        day = dt.datetime.fromisoformat(row["published"]).date()
        # At most one candidate lookup per provider per refresh; do not crawl arbitrary article URLs.
        if kind not in hits:
            try:
                hits[kind] = provider(fetch), False
            except (OSError, ValueError, KeyError, StopIteration):
                hits[kind] = None, True
        record, failed = hits[kind]
        age = day - dt.date.fromisoformat(record["publishedOn"]) if record else None
        # A policy announcement may not corroborate an older headline.
        eligible = age is not None and (dt.timedelta(0) <= age <= RELEASE_WINDOW
                    if kind == "youtube-music-payout" else abs(age) <= RELEASE_WINDOW)
        if eligible:
            row["originalCheck"] = {"kind": kind, "status": "source-compared", **record}
        else:
            row["originalCheck"] = {"kind": kind, "status": "source-unavailable" if failed else "no-matching-record"}
