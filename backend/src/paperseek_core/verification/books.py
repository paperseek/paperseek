"""Use a single catalogue edition as evidence, never a work or a search snippet."""
from __future__ import annotations

import asyncio
import json
import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

import httpx

from paperseek_core.sources.contracts import SourceError
from paperseek_core.sources.http import contact_email, user_agent
from paperseek_core.sources.rate_limit import SourceRateLimit
from .match import Evidence, _author_match, normalized
from .parse import Reference, clean, year_of

GOOGLE = ("books.google.com", "books.google.co.uk", "books.google.com.sg", "books.google.com.tw")
BOOK_DOMAINS = (*GOOGLE, "search.worldcat.org", "www.worldcat.org", "openlibrary.org")


def isbn13(value: str) -> str:
    number = re.sub(r"[\s-]", "", value).upper()
    if re.fullmatch(r"[0-9]{9}[0-9X]", number):
        if sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(number)) % 11:
            return ""
        number = "978" + number[:9]
    elif not re.fullmatch(r"97[89][0-9]{10}", number):
        return ""
    digit = -sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(number[:12])) % 10
    if len(number) == 12:
        return number + str(digit)
    return number if int(number[-1]) == digit else ""


def catalogue_url(link: str) -> str:
    """Rebuild HTTPS record links from bounded IDs, dropping tracking and redirect parameters."""
    url = urlsplit(link)
    if url.scheme != "https" or url.netloc != url.hostname:
        return ""
    if url.hostname == "books.google.com" and re.fullmatch(r"vid=ISBN\d{13}&hl=en&redir_esc=y", url.query) and url.path == "/books":
        return url._replace(fragment="").geturl()
    if url.hostname in GOOGLE and (url.path == "/books" or url.path.startswith("/books/about/")):
        volume = parse_qs(url.query).get("id", [""])[0]
        if re.fullmatch(r"[\w-]{2,32}", volume, re.ASCII):
            return f"https://books.google.com/books?id={volume}&hl=en&redir_esc=y"
    if url.hostname in {"search.worldcat.org", "www.worldcat.org", "worldcat.org"}:
        record = re.fullmatch(r"/(?:[a-zA-Z-]+/)?(?:title/(?:[^/]+/)?(?:oclc/)?|oclc/)([0-9]{1,18})/?", url.path)
        if record:
            return f"https://search.worldcat.org/title/{record[1]}"
    if url.hostname == "openlibrary.org":
        record = re.fullmatch(r"/books/(OL[0-9]{1,16}M)(?:/[^/]*)?", url.path)
        if record:
            return f"https://openlibrary.org/books/{record[1]}"
    return ""


class CataloguePage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.table = self.cell = self.script = False
        self.row = []
        self.fields = {}
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.table = dict(attrs).get("id") == "metadata_content_table"
        elif self.table and tag == "tr":
            self.row = []
        elif self.table and tag == "td":
            self.cell = True
            self.row.append([])
        elif tag == "br":
            self.cell = False  # Series links below the title are not part of the title.
        elif tag == "script":
            self.script = dict(attrs).get("type") == "application/ld+json"

    def handle_data(self, data):
        if self.cell and self.row:
            self.row[-1].append(data)
        elif self.script:
            self.scripts.append(data)

    def handle_endtag(self, tag):
        if tag == "td":
            self.cell = False
        elif tag == "tr" and self.table and len(self.row) == 2:
            label, value = (clean("".join(parts)) for parts in self.row)
            self.fields[label] = value
        elif tag == "table":
            self.table = self.cell = False
        elif tag == "script":
            self.script = False


FORMAT_FLAGS = {"illustrated", "reprint", "unabridged", "abridged", "annotated", "large print"}
TITLE_EDITION = re.compile(
    r"^(?P<base>.+?)(?:,\s*|\s*[（(])(?P<ed>(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|"
    r"\d+(?:st|nd|rd|th)|revised)\s+ed(?:ition)?\.?|第\s*[\d一二三四五六七八九十]+\s*版)[)）]?$",
    re.I,
)
AUTHOR_SPLIT = re.compile(r",\s*(?:(?:and|&)\s+)?(?!(?:Jr|Sr|II|III|IV)\b\.?(?:\s*,|$))|\s+(?:and|&)\s+", re.I)


def _text(value) -> str:
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return clean(value) if isinstance(value, str) else ""


def _names(value):
    items = value if isinstance(value, list) else [value]
    values = [item.get("name") if isinstance(item, dict) else item for item in items]
    return [clean(s) for s in values if isinstance(s, str) and s.strip()]


def _split_authors(value: str, *, strip_by: bool = False) -> list[str]:
    clause = clean(value)
    if strip_by:
        clause = clause.split(";", 1)[0].strip()
        clause = re.sub(r"^by\s+", "", clause, flags=re.I).strip()
    if not clause:
        return []
    return [part.strip(" .") for part in AUTHOR_SPLIT.split(clause) if part.strip(" .")]


def _clean_edition(value: str) -> str:
    parts = [p.strip() for p in _text(value).split(",") if p.strip() and p.strip().lower() not in FORMAT_FLAGS]
    return ", ".join(parts)


def _publisher(value: str) -> str:
    return normalized(re.sub(r"^the\s+", "", clean(value), flags=re.I))


def _record(url, text):
    if url.startswith("https://openlibrary.org/"):
        data = json.loads(text)
        title = ": ".join(_names([data.get("title"), data.get("subtitle")]))
        statement = _text(data.get("by_statement"))
        authors = _split_authors(statement, strip_by=True) if statement else _names(data.get("authors"))
        return ("Open Library", title, authors, _text(data.get("publish_date")),
                ", ".join(_names(data.get("publishers"))), _text(data.get("edition_name")),
                _names(data.get("isbn_13")) + _names(data.get("isbn_10")))
    page = CataloguePage()
    page.feed(text)
    if url.startswith("https://books.google.com/"):
        fields = page.fields
        raw_publisher = fields.get("Publisher", "")
        imprint, sep, tail = raw_publisher.rpartition(",")
        if not sep or not year_of(tail):
            imprint, date = raw_publisher, ""
        else:
            date = tail
        authors = (_names(fields["Author"]) if fields.get("Author")
                   else _split_authors(fields.get("Authors", "")))
        return ("Google Books", fields.get("Title", ""), authors,
                date, imprint, _clean_edition(fields.get("Edition", "")), fields.get("ISBN", "").split(","))
    books = []
    for script in page.scripts:
        try:
            data = json.loads(script)
        except ValueError:
            continue
        nodes = data if isinstance(data, list) else (data.get("@graph") or [data.get("mainEntity") or data])
        books.extend(n for n in nodes if isinstance(n, dict) and "Book" in _names(n.get("@type")))
    if len(books) == 1:
        book = books[0]
        return ("WorldCat", _text(book.get("name")), _names(book.get("author")), _text(book.get("datePublished")),
                ", ".join(_names(book.get("publisher"))), _text(book.get("bookEdition")), _names(book.get("isbn")))


def _edition(value):
    name = re.sub(r"^(?:第)|(?:版|\s*ed(?:ition)?\.?)$", "", clean(value).lower()).strip()
    for number, word in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth".split(), 1):
        if name in {word, "一二三四五六七八九十"[number - 1]}:
            return str(number)
    return re.sub(r"^(\d+)(?:st|nd|rd|th)$", r"\1", name)


def _compare(ref: Reference, url, record):
    source, title, authors, date, publisher, edition, codes = record
    if not title or not all(isinstance(v, str) and len(v) <= 2048 for v in (title, date, publisher, edition, *authors)):
        return None
    title_ed = TITLE_EDITION.match(title)
    base_title = title_ed["base"].strip() if title_ed else title
    if title_ed and not edition:
        edition = title_ed["ed"]
    codes = sorted(set(filter(None, map(isbn13, codes))))
    isbn = isbn13(ref.isbn)
    exact = bool(isbn and isbn in codes)
    edition_same = bool(ref.edition and edition and _edition(ref.edition) == _edition(edition))
    full_same = normalized(title) == normalized(ref.title)
    base_same = (exact or edition_same) and normalized(base_title) == normalized(ref.title)
    # A known ISBN can disambiguate a main title cited without its subtitle.
    if not normalized(title) or (not exact and not (full_same or base_same)):
        return None
    item = Evidence(source=source, via="title", work_type="book", link=url, title=title, authors="; ".join(authors),
                    publisher=publisher.strip(), year=year_of(date), edition=edition,
                    isbn=isbn if exact else ", ".join(codes), venue="", pages="", volume="", issue="", doi="", arxiv="",
                    pmid="", matches=[], differences=[], missing=[], similarity=float(full_same or base_same))
    for key, same in {
        "title": item.similarity or (exact and normalized(re.split("[:：]", base_title)[0]) == normalized(ref.title)),
        "authors": authors and _author_match(ref.authors, authors, ref.style) == "same",
        "year": ref.year == item.year,
        "publisher": _publisher(ref.publisher) == _publisher(publisher),
        "edition": _edition(ref.edition) == _edition(edition),
        "isbn": exact,
    }.items():
        if getattr(ref, key):
            if not getattr(item, key):
                item.missing.append(key)
            elif same:
                item.matches.append(key)
            else:
                item.differences.append(key)
    item.missing.extend(field for field in ("doi", "arxiv", "pmid", "volume", "issue", "pages", "venue") if getattr(ref, field))
    return item


async def _download(client, url, email=""):
    library = url.startswith("https://openlibrary.org/")
    target = url + ".json" if library else url
    # Never forward contact information to unrelated catalogue or publisher hosts.
    contact = contact_email(email) if library else ""
    headers = {"User-Agent": user_agent(contact)} if library else {}
    interval = (1 / 3 if contact else 1.0) if library else 0.2
    limiter = SourceRateLimit("book_catalogue", target, None, headers, interval=interval)
    try:
        async with asyncio.timeout(10), limiter.sending(1, asyncio.sleep), client.stream(
                "GET", target, headers=headers, follow_redirects=False, timeout=8) as response:
            limiter.observe(response, 1)
            if response.status_code != 200:
                return None
            body = bytearray()
            async for chunk in response.aiter_bytes():
                body.extend(chunk)
                if len(body) > 1_000_000:
                    return None
            return _record(url, body.decode("utf-8", errors="replace"))
    except (httpx.HTTPError, SourceError, TimeoutError, ValueError, TypeError, AttributeError, RecursionError):
        return None


async def _read(client, url, ref, pages, email):
    # Share only the record, never a verdict or the raw page. Group aliases by canonical URL.
    host = urlsplit(url).hostname
    async with pages.limits.setdefault(url, asyncio.Lock()):
        if url not in pages.records:
            async with pages.limits.setdefault(host, asyncio.Semaphore(2)):
                pages.records[url] = await _download(client, url, email)
        record = pages.records[url]
    return _compare(ref, url, record) if record else None


def _conflicting_editions(records: list[Evidence]) -> bool:
    # A title suffix and a catalogue field can disagree even within one record.
    editions = {_edition(item.edition) for item in records if item.edition}
    for item in records:
        if suffix := TITLE_EDITION.match(item.title):
            editions.add(_edition(suffix["ed"]))
    return (len(editions) > 1
            or len({_publisher(item.publisher) for item in records if item.publisher}) > 1
            or len({item.year for item in records if item.year}) > 1)


async def check_editions(previous, evidence, client, pages, email=""):
    ref = previous.reference
    links = {}
    for source in evidence.sources:
        if url := catalogue_url(source.url):
            links.setdefault(url, source)
    links = dict(list(links.items())[:4])
    results = await asyncio.gather(*(_read(client, url, ref, pages, email) for url in links))
    candidates = []
    seen = set()
    for source, item in zip(links.values(), results, strict=True):
        if item:
            source.fields.extend(item.matches + item.differences)
            key = (item.title, item.authors, item.publisher, item.year, item.edition, item.isbn)
            if key not in seen:
                candidates.append(item)
                seen.add(key)
    candidates.sort(key=lambda item: ("isbn" in item.matches, not item.differences, len(item.matches)), reverse=True)
    update = {"web": evidence}
    if previous.verdict == "identifier_conflict":
        return previous.model_copy(update=update)
    if candidates:
        best = candidates[0]
        update["candidates"] = [*candidates, *previous.candidates][:3]
        tied = [item for item in candidates if "isbn" in item.matches]
        if _conflicting_editions(tied or [best]):
            return previous.model_copy(update={**update, "verdict": "inconclusive", "issues": ["book_edition_conflict"]})
        if (not ref.uncertain and not best.differences and not best.missing and {"title", "authors"} <= set(best.matches)
                and not any(item.differences for item in tied)
                and ("isbn" in best.matches or {"publisher", "year"} <= set(best.matches))):
            return previous.model_copy(update={"web": evidence, "verdict": "verified", "issues": [], "candidates": [best]})
    update.update(verdict="inconclusive", issues=list(dict.fromkeys([*previous.issues, "book_edition_unconfirmed"])))
    return previous.model_copy(update=update)
