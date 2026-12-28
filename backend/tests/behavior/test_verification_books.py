import asyncio
import json
import unittest

import httpx

from paperseek_core.verification.engine import verify
from paperseek_core.verification.books import _download
from paperseek_core.verification.imports import preview
from paperseek_core.verification.parse import parse_line
from paperseek_core.verification.web import PageCache, batch_pages, supplement

CITATION = "Ostrom E. Governing the Commons[M]. 2nd ed. Cambridge: Cambridge University Press, 1990. ISBN 0-521-40599-8."
GOOGLE = "https://books.google.com/books/about/Commons.html?id=A12&hl=it"
WORLDCAT = "https://search.worldcat.org/title/commons/oclc/12345"


def google(year="1990", isbn="9780521405997", edition="2"):
    fields = {"Title": "Governing the Commons<br>Series", "Author": "Elinor Ostrom", "Edition": edition,
              "Publisher": f"Cambridge University Press, {year}", "ISBN": isbn}
    return '<table id="metadata_content_table">' + "".join(
        f"<tr><td>{k}</td><td><span>{v}</span></td></tr>" for k, v in fields.items()) + "</table>"


class BookVerification(unittest.IsolatedAsyncioTestCase):
    def test_imports(self):
        ref = parse_line(CITATION, 1)
        self.assertEqual((ref.title, ref.edition, ref.publisher, ref.year, ref.isbn, ref.pages),
                         ("Governing the Commons", "2nd ed", "Cambridge University Press", "1990", "0-521-40599-8", ""))
        ref = parse_line("费孝通. 乡土中国[M/OL]. 第2版. 北京：群言出版社，2020：11-20.", 1)
        self.assertEqual((ref.publisher, ref.edition, ref.pages), ("群言出版社", "第2版", "11-20"))
        for fmt, text in [("bibtex", "@book{x,title={T},publisher={P},edition={2},isbn={0521405998}}"),
                          ("ris", "TY  - BOOK\nTI  - T\nET  - 2\nPB  - P\nSN  - 0521405998\nER  -")]:
            ref = preview(text.encode(), fmt).references[0]
            self.assertEqual((ref.publisher, ref.edition, ref.isbn), ("P", "2", "0521405998"))
        article = preview(b"TY  - JOUR\nTI  - T\nSN  - 0123-4567\nER  -", "ris").references[0]
        self.assertFalse(article.isbn)
        self.assertFalse(parse_line("A. B[M]//C. P, 2020.", 1).is_book)

    async def check(self, records, citation=CITATION):
        async def empty(*args):
            return []
        previous = await verify(parse_line(citation, 1), empty)
        def send(request):
            if request.url.host == "api.tavily.com":
                self.assertIn("search.worldcat.org", json.loads(request.content)["include_domains"])
                return httpx.Response(200, json={"results": [{"title": "Governing the Commons", "url": link}
                                                           for link in records]})
            self.assertNotIn("Authorization", request.headers)
            self.assertIn(request.url.host, {"books.google.com", "search.worldcat.org", "openlibrary.org"})
            value = next((v for url, v in records.items() if httpx.URL(url).host == request.url.host), "")
            return httpx.Response(200, text=value)
        async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
            return await supplement(previous, client, {"base_url": "https://api.tavily.com", "provider": "tavily",
                                    "model": "search"}, "test", empty)

    async def test_batch_shares_downloads_but_compares_each_reference_independently(self):
        calls = []
        def send(request):
            if request.url.host == "api.tavily.com":
                return httpx.Response(200, json={"results": [{"url": GOOGLE}]})
            calls.append(request.url)
            return httpx.Response(200, text=google())
        token = batch_pages.set(PageCache())
        try:
            async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
                async def run(year):
                    async def empty(*args):
                        return []
                    previous = await verify(parse_line(f"Ostrom E. Governing the Commons[M]. Cambridge University Press, {year}.", 1), empty)
                    return await supplement(previous, client, {"base_url": "https://api.tavily.com", "provider": "tavily",
                                            "model": "search"}, "test", empty)
                good, wrong = await asyncio.gather(run(1990), run(1997))
                self.assertEqual((good.verdict, wrong.verdict), ("verified", "inconclusive"))
                self.assertEqual(len(calls), 1)
        finally:
            batch_pages.reset(token)

    async def test_open_library_requests_are_paced_across_batches(self):
        calls = []
        def send(request):
            calls.append(asyncio.get_running_loop().time())
            return httpx.Response(200, json={})
        async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
            await asyncio.gather(_download(client, "https://openlibrary.org/books/OL123M"),
                                 _download(client, "https://openlibrary.org/books/OL456M"))
        self.assertEqual(len(calls), 2)
        self.assertGreaterEqual(calls[1] - calls[0], 0.95)

    async def test_same_edition(self):
        result = await self.check({GOOGLE: google()})
        self.assertEqual(result.verdict, "verified")
        self.assertIn("isbn", result.web.sources[0].fields)
        self.assertEqual(result.candidates[0].year, "1990")
        self.assertEqual(result.web.calls, 1)

    async def test_no_cross_edition_or_title_only_verification(self):
        for data in [google("1996"), google(edition="3rd"), google(isbn="9780521405998"), google(edition=""),
                     google(isbn="9780465050659"), google().replace("Elinor", "Alice"), "Governing the Commons"]:
            self.assertEqual((await self.check({GOOGLE: data})).verdict, "inconclusive")
        for citation in ["Ostrom E. Governing the Commons[M].", CITATION.replace("599-8", "599-9"),
                         CITATION + " DOI:10.1234/abc", CITATION.replace("Press", "House")]:
            self.assertEqual((await self.check({GOOGLE: google()}, citation)).verdict, "inconclusive")

    async def test_worldcat_and_open_library(self):
        data = {"@type": "Book", "name": "Governing the Commons", "author": {"name": "Elinor Ostrom"},
                "publisher": {"name": "Cambridge University Press"}, "datePublished": "1990", "isbn": "0521405998",
                "bookEdition": "Second edition"}
        def page():
            return '<script type="application/ld+json">' + json.dumps({"@graph": [data]}) + "</script>"
        result = await self.check({WORLDCAT: page()})
        self.assertEqual(result.verdict, "verified")
        data["datePublished"] = "1996"
        for citation in (CITATION, "Ostrom E. Governing the Commons[M]. ISBN 0521405998."):
            conflict = await self.check({WORLDCAT: page(), GOOGLE: google()}, citation)
            self.assertEqual(conflict.verdict, "inconclusive")
            self.assertIn("book_edition_conflict", conflict.issues)
        data["@type"] = "Article"
        self.assertEqual((await self.check({WORLDCAT: page()})).verdict, "inconclusive")
        record = {"title": data["name"], "publishers": [data["publisher"]["name"]], "publish_date": "1990",
                  "by_statement": "Elinor Ostrom.", "edition_name": "Second edition", "isbn_10": ["0521405998"]}
        self.assertEqual((await self.check({"https://openlibrary.org/books/OL123M": json.dumps(record)})).verdict, "verified")

    async def test_repeated_worldcat_links_cannot_exhaust_the_page_budget(self):
        links = {f"https://search.worldcat.org/title/{i}": "blocked" for i in range(5)}
        result = await self.check({**links, GOOGLE: google()}, CITATION.split(". ISBN")[0])
        self.assertEqual(result.verdict, "verified")

    async def test_reject_untrusted_links(self):
        result = await self.check({"https://books.google.com.fake.org/books?id=123": google(),
                                   "https://books.google.com/redirect?id=A12": google(),
                                   "https://www.worldcat.org/search?q=Commons": google()},
                                  "Ostrom E. Governing the Commons[M]. Cambridge University Press, 1990.")
        self.assertEqual(result.verdict, "inconclusive")
        self.assertFalse(any(source.fields for source in result.web.sources))
