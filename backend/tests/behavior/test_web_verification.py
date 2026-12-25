import unittest

import httpx

from paperseek_core.verification.engine import verify
from paperseek_core.verification.parse import parse_line
from paperseek_core.verification.web import search, supplement, SEARCH_ROUTES, SearchUnavailable
from paperseek_core.sources.crossref import CrossrefSource
from paperseek_core.sources.pubmed import PubMedSource

DOI = "10.2307/2393553"
TITLE = "Absorptive capacity: A new perspective on learning and innovation"
REF = parse_line(f"Cohen W M, Levinthal D A. {TITLE}[J]. Administrative Science Quarterly, 1990, 35(1): 128-152.", 1)
URL = "https://www.jstor.org/stable/2393553"


async def lookup(*args):
    return [CrossrefSource._to_record({
        "title": [TITLE], "DOI": DOI, "published-print": {"date-parts": [[1990]]},
        "author": [{"family": "Cohen", "given": "Wesley M."}, {"family": "Levinthal", "given": "Daniel A."}],
        "volume": "35", "issue": "1", "page": "128", "container-title": ["Administrative Science Quarterly"],
    })]


class SearchTests(unittest.IsolatedAsyncioTestCase):
    async def test_api_shapes_and_no_fabricated_citations(self):
        for provider, (model, base) in SEARCH_ROUTES.items():
            if provider == "custom":
                base, model = "https://example.org", "tavily"
            if provider == "searxng":
                base = "https://example.org"
            def handler(request):
                header = {"brave": "X-Subscription-Token", "exa": "x-api-key", "serper": "x-api-key"}.get(provider)
                self.assertEqual(request.headers[header or "Authorization"], "test" if header else "Bearer test")
                if provider in {"deepseek", "tavily", "custom", "exa", "searxng"}:
                    if provider == "deepseek":
                        self.assertEqual(request.url.path, "/v1/tools/search")
                    if provider == "searxng":
                        self.assertEqual(request.url.params["format"], "json")
                    data = {"results": [{"url": URL}]}
                elif provider in {"zhipu", "serper"}:
                    data = {"organic" if provider == "serper" else "search_result": [{"link": URL}]}
                elif provider == "brave":
                    data = {"web": {"results": [{"url": URL}]}}
                else:
                    self.assertIn(b"web_search", request.content)
                    data = {"output": [{"type": "web_search_call", "status": "completed",
                                        "action": {"type": "search", "sources": [{"url": URL}]}},
                                       {"type": "message", "content": [{"text": "https://invented.example"}]}]}
                return httpx.Response(200, json=data)
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                result = await search(client, dict(provider=provider, model=model, base_url=base), "test", TITLE)
                self.assertEqual([s.url for s in result.sources], [URL])
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(
                200, json={"output": [{"type": "message", "content": [{"text": "128-152"}]}]}))) as client:
            with self.assertRaises(SearchUnavailable):
                await search(client, dict(provider="deepseek", model="test", base_url="https://example.org"), "x", TITLE)

    async def test_only_verified_page_metadata_can_complete_a_range(self):
        previous = await verify(REF, lookup)
        self.assertIn("last_page_unconfirmed", previous.issues)
        for doi, pages, verdict in [(DOI, "152", "verified"), (DOI, "151", "metadata_mismatch"),
                                    ("10.1234/other", "152", "verified")]:
            def handler(request):
                if request.method == "POST":
                    return httpx.Response(200, json={"results": [
                        {"url": "javascript:alert(1)"}, {"url": "https://www.jstor.org.invalid/"},
                        {"url": URL, "content": "128-152"}]})
                self.assertEqual(str(request.url), URL)
                tags = {"doi": doi, "title": TITLE, "firstpage": "128", "lastpage": pages}
                return httpx.Response(200, headers={"content-type": "text/html"}, text="".join(f'<meta name="citation_{k}" content="{v}">' for k,v in tags.items()))
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                result = await supplement(previous, client, dict(provider="tavily", model="search",
                                          base_url="https://api.tavily.com"), "test", lookup)
            self.assertEqual(result.verdict, verdict)
            self.assertEqual("last_page_unconfirmed" in result.issues, doi != DOI)
            self.assertEqual(result.candidates[0].pages, "128-" + pages if doi == DOI else "128")
            self.assertEqual(len(result.web.sources), 1)
            self.assertEqual(previous.candidates[0].pages, "128")

    async def test_eric_without_doi_requires_author_title_and_issue(self):
        previous = await verify(REF, lookup)
        for author in ("Levinthal, Daniel A.", "Someone Else"):
            def handler(request):
                if request.method == "POST":
                    return httpx.Response(200, json={"results": [{"url": "https://eric.ed.gov/?id=EJ406851"}]})
                tags = ('<meta name="citation_author" content="Cohen, Wesley M.">'
                        f'<meta name="citation_author" content="{author}">')
                return httpx.Response(200, headers={"Content-Type": "text/html"},
                                      text=f"{tags}<h1>{TITLE}</h1><p>{REF.venue}, v35 n1 p128-52 Mar 1990</p>")
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                result = await supplement(previous, client, dict(provider="tavily", model="search",
                                          base_url="https://api.tavily.com"), "test", lookup)
            self.assertEqual(result.candidates[0].pages, "128" if author == "Someone Else" else "128-152")
            self.assertEqual("last_page_unconfirmed" in result.issues, author == "Someone Else")

    async def test_unindexed_chinese_journal_uses_publisher_when_search_returns_only_leads(self):
        ref = parse_line("牛华,葛昀,宋香凝.全球芯片供应链韧性与中断风险研究[J].地理研究,2025,44(9):2470-2489. DOI:10.11821/dlyj020240981.", 1)

        async def missing(*args):
            return []

        def handler(request):
            if request.method == "POST":
                return httpx.Response(200, json={"results": [{"url": "https://wap.cnki.net/article"}]})
            self.assertNotIn("authorization", request.headers)
            if request.url.host == "wap.cnki.net":
                return httpx.Response(302, headers={"Location": "/verify"})
            self.assertEqual(str(request.url), "https://www.dlyj.ac.cn/CN/10.11821/dlyj020240981")
            fields = dict(title=ref.title, doi=ref.doi, journal_title="地理研究", volume="44", issue="9",
                          publication_date="2025/09/10", firstpage="2470", lastpage="2489")
            html = "".join(f'<meta name="citation_{k}" content="{v}">' for k, v in fields.items())
            html += "".join(f'<meta name="dc.creator" content="{name}">' for name in ("牛华", "葛昀", "宋香凝"))
            return httpx.Response(200, text=html, headers={"content-type": "text/html"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            for pages, verdict in [("2470-2489", "verified"), ("2470-2488", "metadata_mismatch")]:
                original = await verify(ref.model_copy(update={"pages": pages}), missing)
                result = await supplement(original, client, dict(provider="tavily", model="search",
                                          base_url="https://api.tavily.com"), "test", missing)
                self.assertEqual(result.verdict, verdict)
                self.assertEqual(result.candidates[0].pages, "2470-2489")
                self.assertIn("authors", result.web.sources[0].fields)
                self.assertNotIn("unresolved_doi", result.issues)

    async def test_pubmed_search_links_use_only_the_identified_record(self):
        ref = parse_line("LeCun Y, Bengio Y, Hinton G. Deep learning[J]. Nature, 2015, 521(7553):436-444. "
                         "DOI:10.1038/nature14539.", 1)
        url = "https://pubmed.ncbi.nlm.nih.gov/"
        queries = []

        def handler(request):
            if request.method == "POST":
                links = [{"url": url + suffix} for suffix in ("?sort=date&term=26017442", "26017442/")]
                return httpx.Response(200, json={"output": [{"type": "web_search_call", "status": "completed",
                    "action": {"type": "search", "sources": links}}]})
            return httpx.Response(503)

        async def missing(*args):
            return []

        async def by_id(*args):
            queries.append(args)
            return [PubMedSource._to_record("26017442", {
                "title": "Deep learning.", "articleids": [{"idtype": "doi", "value": doi}],
                "authors": [{"name": name} for name in ("LeCun Y", "Bengio Y", "Hinton G")],
                "pubdate": "2015 May", "fulljournalname": "Nature", "volume": "521", "issue": "7553", "pages": "436-44",
            }, "")]

        route = dict(provider="openai", model="test", base_url="https://api.openai.com/v1")
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            for doi, year, expected in [(ref.doi, "2015", "verified"), (ref.doi, "2014", "metadata_mismatch"),
                                        (DOI, "2015", "inconclusive")]:
                queries.clear()
                original = await verify(ref.model_copy(update={"year": year}), missing)
                result = await supplement(original, client, route, "test", by_id)
                self.assertEqual(queries, [("pubmed", "pmid", "26017442")])
                self.assertEqual(result.verdict, expected)
                self.assertEqual("pages" in result.web.sources[0].fields, doi == ref.doi)

    async def test_journal_date_and_article_locator_are_checked(self):
        async def missing(*args):
            return []

        def handler(request):
            if request.method == "POST":
                return httpx.Response(200, json={"results": [{"url": "https://www.bmj.com/content/372/bmj.n71"}]})
            fields = dict(title=ref.title, doi=ref.doi, journal_title="BMJ", volume="372", id="372/mar29_2/n71",
                          date="2021/03/29", author="Matthew J Page")
            html = "".join(f'<meta name="citation_{k}" content="{v}">' for k, v in fields.items())
            return httpx.Response(200, text=html, headers={"content-type": "text/html"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            for pages, verdict in [("n71", "verified"), ("n72", "metadata_mismatch"), ("160018", "metadata_mismatch")]:
                ref = parse_line("Page M J, et al. The PRISMA 2020 statement: an updated guideline for reporting "
                                 f"systematic reviews[J]. BMJ, 2021, 372:{pages}. DOI:10.1136/bmj.n71.", 1)
                self.assertEqual(ref.pages, pages)
                original = await verify(ref, missing)
                result = await supplement(original, client, dict(provider="tavily", model="search",
                                          base_url="https://api.tavily.com"), "test", missing)
                self.assertEqual(result.verdict, verdict)
                self.assertIn("pages", result.web.sources[0].fields)

    async def test_publisher_article_lead_requires_matching_pubmed_doi(self):
        ref = parse_line("Wilkinson M D, Dumontier M, Aalbersberg I J, et al. The FAIR Guiding Principles for "
                         "scientific data management and stewardship[J]. Scientific Data, 2016, 3:160018. "
                         "DOI:10.1038/sdata.2016.18.", 1)
        self.assertEqual(ref.pages, "160018")

        def handler(request):
            if request.method == "POST":
                return httpx.Response(200, json={"results": [{"url": "https://www.nature.com/articles/sdata201618"}]})
            return httpx.Response(503)

        async def by_id(*args):
            if args != ("pubmed", "doi", ref.doi):
                return []
            return [PubMedSource._to_record("26978244", {
                "title": ref.title, "articleids": [{"idtype": "doi", "value": doi}],
                "authors": [{"name": name} for name in ("Wilkinson MD", "Dumontier M", "Aalbersberg IJ")],
                "pubdate": "2016 Mar", "fulljournalname": "Scientific data", "volume": "3", "pages": "160018",
            }, "")]

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            for doi in (ref.doi, DOI):
                original = await verify(ref, by_id)
                result = await supplement(original, client, dict(provider="tavily", model="search",
                                          base_url="https://api.tavily.com"), "test", by_id)
                self.assertEqual(result.verdict, "verified" if doi == ref.doi else "inconclusive")
                if doi == ref.doi:
                    self.assertEqual(result.web.sources[0].url, "https://pubmed.ncbi.nlm.nih.gov/26978244/")
                    self.assertIn("pages", result.web.sources[0].fields)

    async def test_web_failures_do_not_all_blame_configuration(self):
        for status, expected in [(401, "web_auth"), (429, "web_rate"), (504, "web_timeout"), (200, "web_no_call")]:
            async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(
                    status, json={"output": [], "secret": "never expose this"}))) as client:
                with self.assertRaises(SearchUnavailable) as caught:
                    await search(client, dict(provider="openai", model="test", base_url="https://api.openai.com/v1"),
                                 "private", TITLE)
                self.assertEqual(caught.exception.code, expected)
                self.assertNotIn("secret", str(caught.exception))
