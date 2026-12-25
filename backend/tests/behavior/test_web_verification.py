import unittest

import httpx

from paperseek_core.verification.engine import verify
from paperseek_core.verification.parse import parse_line
from paperseek_core.verification.web import search, supplement, SEARCH_ROUTES, SearchUnavailable
from paperseek_core.sources.crossref import CrossrefSource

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
            def handler(request):
                self.assertEqual(request.headers.get("X-Subscription-Token") if provider == "brave"
                                 else request.headers["Authorization"], "test" if provider == "brave" else "Bearer test")
                if provider == "tavily":
                    data = {"results": [{"url": URL}]}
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
