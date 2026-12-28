import json
import unittest
from unittest.mock import AsyncMock

import httpx

from paperseek_core.sources.http import AsyncHttpTransport
from paperseek_core.sources.nssd import NssdSource
from paperseek_core.verification.engine import verify
from paperseek_core.verification.lookup import create_lookup
from paperseek_core.verification.parse import parse_line
from paperseek_core.verification.web import supplement, published_citation

REF = parse_line("戎珂,柳卸林,魏江,等.数字经济时代创新生态系统研究[J].管理工程学报,2023,37(6):1-7."
                 "DOI:10.13587/j.cnki.jieem.2023.06.001.", 1)
URL = "https://www.academax.com/GLGCXB/doi/" + REF.doi
ROUTE = dict(provider="tavily", model="search", base_url="https://api.tavily.com")


def article(**changes):
    fields = dict(title="Research on innovation ecosystems in the digital era", doi=REF.doi, volume="37",
                  issue="6", firstpage="1", lastpage="7", cover_date="2023-10-12",
                  journal_title="Journal of Industrial Engineering and Engineering Management")
    authors = changes.pop("authors", ("RONG Ke", "LIU Xielin", "WEI Jiang", "HAO Fei"))
    fields.update(changes)
    return "".join(f'<meta name="citation_{k}" content="{v}">' for k, v in fields.items()) + "".join(
        f'<meta name="citation_author" content="{a}">' for a in authors)


async def empty(*args):
    return []


class VerificationEvidenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_chinese_title_query_and_timeout(self):
        from urllib.parse import parse_qs
        def handler(request):
            self.assertEqual(parse_qs(request.content.decode())["search"], [f'IKTE="{REF.title}"'])
            self.assertLess(request.extensions["timeout"]["connect"], 5)
            return httpx.Response(200, json={"data": {"total": 1, "rows": [
                dict(id="a", title=REF.title, years="2023", num="6", vol="037", beginpage="1", endpage="7")]}})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            lookup = create_lookup(lambda _: NssdSource(transport=AsyncHttpTransport(client=client)))
            self.assertEqual((await lookup("nssd", "title", REF.title))[0].source.pages, "1-7")

        async def timed_out(source, *_):
            if source == "nssd":
                raise TimeoutError
            return []
        result = await verify(REF, timed_out)
        self.assertEqual(result.verdict, "inconclusive")
        self.assertIn("nssd_timeout", result.issues)

    async def test_translation_cannot_change_numbers_or_identity(self):
        llm = AsyncMock()
        llm.chat_json.return_value = '{"title":true,"authors":true,"venue":true}'
        def handler(request):
            if request.method == "POST":
                return httpx.Response(200, json={"results": [{"url": URL}]})
            return httpx.Response(200, html=html)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            previous = await verify(REF, empty)
            for changes, expected in [({}, "verified"), ({"lastpage": "9"}, "metadata_mismatch"),
                                      ({"cover_date": "2021"}, "metadata_mismatch"),
                                      ({"doi": "10.1234/unrelated"}, "inconclusive"),
                                      ({"authors": ["Other"]}, "inconclusive"),
                                      ({"title": "同卷同期的另一篇无关文章"}, "inconclusive")]:
                html = article(**changes)
                llm.reset_mock()
                result = await supplement(previous, client, ROUTE, "key", empty, use_model=True, llm=llm)
                self.assertEqual(result.verdict, expected, changes)
                if expected != "inconclusive":
                    self.assertEqual(result.candidates[0].assisted, ["title", "authors", "venue"])
                    self.assertEqual(set(json.loads(llm.chat_json.await_args.args[0][1]["content"])), {"title", "authors", "venue"})
                else:
                    llm.chat_json.assert_not_awaited()
            html = article(cover_date="", publication_date="2024-01-01")
            unconfirmed = await supplement(previous, client, ROUTE, "key", empty, use_model=True, llm=llm)
            self.assertEqual(unconfirmed.verdict, "inconclusive")
            self.assertIn("year", unconfirmed.candidates[0].missing)
            self.assertNotIn("year", unconfirmed.web.sources[0].fields)
            html = article()
            self.assertEqual((await supplement(previous, client, ROUTE, "key", empty)).verdict, "inconclusive")
            llm.chat_json.return_value = '{"title":true,"authors":true,"venue":true,"year":true}'
            self.assertEqual((await supplement(previous, client, ROUTE, "key", empty, use_model=True, llm=llm)).verdict,
                             "inconclusive")

    async def test_batch_cache_is_scoped_and_timeouts_are_not_misses(self):
        from paperseek_core.verification.web import PageCache, batch_pages
        gets = []
        def handler(request):
            if request.method == "POST":
                return httpx.Response(200, json={"results": [{"url": URL + "#top"}]})
            gets.append(str(request.url))
            if offline:
                raise httpx.ConnectTimeout("timeout")
            return httpx.Response(200, html=article())
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            previous = await verify(REF, empty)
            for offline in [False, True]:
                token = batch_pages.set(PageCache())
                try:
                    for _ in range(2):
                        result = await supplement(previous, client, ROUTE, "key", empty)
                        if offline:
                            self.assertIn("publisher_timeout", result.issues)
                            self.assertEqual(result.verdict, "inconclusive")
                finally:
                    batch_pages.reset(token)
            self.assertEqual(gets, [URL, URL])

    def test_issue_listing_requires_an_independent_matching_doi_and_issue(self):
        citation = f"戎珂,柳卸林,魏江,郝飞. {REF.title}[J]. 管理工程学报,2023,37(6):1–7. DOI:{REF.doi}"
        body = "管理工程学报\n2023年第37卷第6期\n" + citation
        url = "https://www.academax.com/GLGCXB/issue/2023/6"
        record = published_citation(url, body, REF.title)
        self.assertEqual((record.title, record.identifiers.doi, record.source.pages), (REF.title, REF.doi, "1–7"))
        for changed in (body.replace("第6期", "第5期"), body.replace(REF.doi, "10.1234/test"), citation,
                        body.replace("第37卷", "第36卷"), body.replace("管理工程学报\n", "其他期刊\n")):
            self.assertIsNone(published_citation(url, changed, REF.title))

    def test_pdf_masthead_not_bibliography(self):
        masthead = ("管理工程学报\nVol.37,No.6\nJournal of Industrial Engineering\n2023年第6期\n"
                    "数字经济时代创新生态系统研究\n戎珂1,柳卸林2,魏江3,郝飞1*\n"
                    "文章编号：1004-6062(2023)06-0001-007\nDOI：10.13587/j.cnki.jieem.2023.06.001")
        url = "https://www.academax.com/doi/pdf/page"
        self.assertEqual(published_citation(url, masthead, REF.title).source.pages, "1-7")
        self.assertIsNone(published_citation(url, "参考文献\n" + masthead, REF.title))

