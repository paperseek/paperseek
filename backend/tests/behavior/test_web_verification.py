import unittest

import httpx

from paperseek_core.verification.engine import verify
from paperseek_core.verification.parse import parse_line
from paperseek_core.verification.web import published_citation, search, supplement, SEARCH_ROUTES, SearchUnavailable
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
    async def test_restricted_search_uses_the_same_scope_in_requests_and_results(self):
        import json
        for provider in ("exa", "brave", "tavily", "openai", "deepseek", "zhipu", "serper", "searxng"):
            model, base = SEARCH_ROUTES[provider]
            route = dict(provider=provider, model=model, base_url=base or "https://example.org")
            urls = [URL, "https://jstor.org.invalid/a", "https://notjstor.org/a", "https://www.nature.com/a"]
            rows = [{"url": url, "link": url} for url in urls]
            requests = []

            def handler(request):
                requests.append(request)
                return httpx.Response(200, json={
                    "web": {"results": rows}, "results": rows, "organic": rows, "search_result": rows,
                    "output": [{"type": "web_search_call", "status": "completed",
                                "action": {"type": "search", "sources": rows}}],
                })

            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                domains = ["https://JSTOR.ORG./path", "jstor.org"]
                hit = await search(client, route, "key", TITLE, domains=domains)
                self.assertEqual([s.url for s in hit.sources], [URL], provider)
                request, = requests
                body = json.loads(request.content) if request.content else dict(request.url.params)
                if provider == "exa":
                    self.assertEqual(body["includeDomains"], ["jstor.org", "*.jstor.org"])
                elif provider == "brave":
                    self.assertEqual(body["count"], "20")
                    self.assertEqual(body["goggles"], "$discard\n$site=jstor.org")
                elif provider == "openai":
                    self.assertEqual(body["tools"][0]["filters"]["allowed_domains"], ["jstor.org"])
                elif provider == "tavily":
                    self.assertEqual(body["include_domains"], ["jstor.org"])
                elif provider == "deepseek":
                    self.assertIn("site:jstor.org", body["query"])
                elif provider == "zhipu":
                    self.assertEqual(body["count"], 50)
                    self.assertEqual(body["search_domain_filter"], "jstor.org")
                empty = await search(client, route, "key", TITLE, domains=[])
                self.assertEqual((empty.sources, empty.calls, len(requests)), ([], 0, 1))
                broad = await search(client, route, "key", TITLE, restricted=False, domains=[])
                self.assertEqual(len(broad.sources), 4)
                wire = str(requests[-1].url) + requests[-1].content.decode()
                for param in ("includeDomains", "goggles", "allowed_domains", "include_domains", "site:", "search_domain_filter"):
                    self.assertNotIn(param, wire)

    async def test_deepseek_uses_site_operators_only_from_the_allowed_list(self):
        import json

        def handler(request):
            query = json.loads(request.content)["query"]
            self.assertIn("site:jstor.org OR site:nature.com", query)
            self.assertNotIn("site:example.org", query)
            return httpx.Response(200, json={"results": []})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            await search(client, dict(provider="deepseek", model="search", base_url=SEARCH_ROUTES["deepseek"][1]),
                         "key", TITLE + " site:example.org", domains=["jstor.org", "nature.com"])

    async def test_deepseek_large_scope_keeps_late_domains_in_one_search(self):
        import json
        requests = []
        urls = ["https://proceedings.neurips.cc/paper/abc", "https://www.dlyj.ac.cn/article"]

        def handler(request):
            requests.append(json.loads(request.content))
            rows = [{"url": "https://example.org/other"}] * 45 + [{"url": url} for url in urls]
            return httpx.Response(200, json={"results": rows})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            hit = await search(client, dict(provider="deepseek", model="search", base_url=SEARCH_ROUTES["deepseek"][1]),
                               "key", TITLE + " site:example.org")
        self.assertEqual(requests, [{"query": TITLE, "count": 50}])
        self.assertEqual(hit.calls, 1)
        self.assertCountEqual([s.url for s in hit.sources], urls)

    async def test_rank_all_candidates_before_truncating_or_fetching(self):
        from unittest.mock import AsyncMock, patch
        ref = REF.model_copy(update={"doi": DOI})
        previous = await verify(ref, AsyncMock(return_value=[]))
        record, = await lookup()
        for provider, count in (("brave", 20), ("zhipu", 50), ("exa", 12)):
            urls = ["https://www.jstor.org/stable/" + str(i) for i in range(count - 1)] + [URL]
            rows = [{"url": url, "link": url, "title": TITLE if url == URL else "Other title"} for url in urls]
            rows[0]["title"] = TITLE + " cited by"
            rows[0]["url"] = rows[0]["link"] = "https://www.jstor.org/"
            requests = []

            def handler(request):
                requests.append(request)
                return httpx.Response(200, json={"web": {"results": rows}, "search_result": rows, "results": rows})

            model, base = SEARCH_ROUTES[provider]
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                with patch("paperseek_core.verification.web.page_record",
                           side_effect=lambda _, url, *args: record if url == URL else None) as read:
                    result = await supplement(previous, client, dict(provider=provider, model=model, base_url=base),
                                              "key", lookup)
            self.assertLessEqual(read.await_count, 4)
            self.assertEqual(len(result.web.sources), 8)
            self.assertEqual(result.web.sources[0].url, URL)
            self.assertIn("title", result.web.sources[0].fields)
            self.assertEqual(result.web.calls, len(requests))

    async def test_targeted_second_search_is_bounded_and_preserves_first_leads(self):
        import json
        from unittest.mock import AsyncMock, patch
        ref = REF.model_copy(update={"doi": DOI})
        previous = await verify(ref, AsyncMock(return_value=[]))
        record, = await lookup()
        for provider in ("serper", "zhipu", "searxng"):
            model, base = SEARCH_ROUTES[provider]
            route = dict(provider=provider, model=model, base_url=base or "https://example.org")
            for status in (200, 429):
                requests = []

                def handler(request):
                    if request.url.host == "doi.org":
                        return httpx.Response(404)
                    body = json.loads(request.content) if request.content else dict(request.url.params)
                    requests.append(body)
                    if len(requests) == 2:
                        if provider == "zhipu":
                            self.assertEqual(body["search_domain_filter"], "jstor.org")
                        else:
                            self.assertIn("site:jstor.org", body["q"])
                        if provider == "searxng":
                            self.assertEqual(body["engines"], "google")
                        if status != 200:
                            return httpx.Response(status)
                    url = URL if len(requests) == 2 else "https://www.nature.com/unrelated"
                    rows = [{"url": url, "link": url, "engine": "google", "title": TITLE if url == URL else "Other"}]
                    return httpx.Response(200, json={"organic": rows, "search_result": rows, "results": rows,
                                                     "usage": {"cost_usd": 0.01}})

                async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                    with patch("paperseek_core.verification.web.page_record",
                               side_effect=lambda _, url, *args: record if url == URL else None) as read:
                        result = await supplement(previous, client, route, f"target-{status}", lookup)
                self.assertEqual((len(requests), result.web.calls), (2, 2))
                self.assertLessEqual(read.await_count, 4)
                self.assertIn("https://www.nature.com/unrelated", [s.url for s in result.web.sources])
                self.assertEqual(any(s.fields for s in result.web.sources), status == 200)
                if status == 200:
                    self.assertEqual(result.web.cost_usd, 0.02)
                    self.assertEqual(result.web.sources[0].url, URL)
                    self.assertIn("title", result.web.sources[0].fields)

    async def test_complete_metadata_needs_no_second_search_and_session_urls_are_deduplicated(self):
        from unittest.mock import AsyncMock
        ref = REF.model_copy(update={"doi": DOI})
        previous = await verify(ref, AsyncMock(return_value=[]))
        requests = []
        url = "https://www.jstor.org/doi/" + DOI

        def handler(request):
            requests.append(request)
            if request.method == "POST":
                return httpx.Response(200, json={"organic": [{"link": url + ";JSESSIONID=temp"}, {"link": url}]})
            self.assertEqual(str(request.url), url)
            tags = dict(doi=DOI, title=TITLE, journal_title=ref.venue, volume="35", issue="1",
                        publication_date="1990", firstpage="128", lastpage="152")
            html = "".join(f'<meta name="citation_{k}" content="{v}">' for k, v in tags.items())
            html += '<meta name="citation_author" content="Wesley M. Cohen"><meta name="citation_author" content="Daniel A. Levinthal">'
            return httpx.Response(200, text=html, headers={"content-type": "text/html"})

        model, base = SEARCH_ROUTES["serper"]
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await supplement(previous, client, dict(provider="serper", model=model, base_url=base), "key", lookup)
        self.assertEqual([s.url for s in result.web.sources], [url])
        self.assertEqual((result.verdict, result.web.calls, len(requests)), ("verified", 1, 2))

    async def test_no_paid_followup_on_error_unknown_engine_or_unrestricted_search(self):
        from unittest.mock import AsyncMock
        previous = await verify(REF.model_copy(update={"doi": DOI}), AsyncMock(return_value=[]))
        for provider, status, restricted in (("serper", 401, True), ("zhipu", 429, True), ("serper", 504, True),
                                             ("searxng", 200, True), ("serper", 200, False)):
            requests = []

            def handler(request):
                if request.url.host == "doi.org":
                    return httpx.Response(404)
                requests.append(request)
                return httpx.Response(status, json={"results": [], "organic": []})

            model, base = SEARCH_ROUTES[provider]
            route = dict(provider=provider, model=model, base_url=base or "https://example.org")
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                if status != 200:
                    with self.assertRaises(SearchUnavailable):
                        await supplement(previous, client, route, f"error-{status}", lookup)
                else:
                    await supplement(previous, client, route, f"error-{status}", lookup, restricted=restricted)
            # Retry the original request on a gateway timeout, never start a second targeted search.
            self.assertEqual(len(requests), 3 if status == 504 else 1)

    async def test_unanchored_evidence_conflicts_are_order_independent(self):
        from datetime import UTC, datetime
        from unittest.mock import AsyncMock, patch
        from paperseek_core.verification.web import WebEvidence, WebSource
        ref = REF.model_copy(update={"doi": DOI})
        previous = await verify(ref, AsyncMock(return_value=[]))
        source, = await lookup()
        first = source.model_copy(update={"source": source.source.model_copy(update={"pages": "128-152"})})
        second = "https://link.springer.com/article/" + DOI
        for changes, issue in (({"publish_year": 1991}, "web_year_conflict"),
                               ({"pages": "128-153"}, "web_pages_conflict")):
            records = {URL: first, second: first.model_copy(update={"source": first.source.model_copy(update=changes)})}
            for order in ((URL, second), (second, URL)):
                web = WebEvidence(provider="brave", model="search", calls=1, checked_at=datetime.now(UTC),
                                  sources=[WebSource(url=url, title=TITLE) for url in order])
                with (patch("paperseek_core.verification.web.search", return_value=web),
                      patch("paperseek_core.verification.web.page_record", side_effect=lambda _, url, *_args: records[url])):
                    result = await supplement(previous, None, {"provider": "brave"}, "", lookup)
                self.assertEqual(result.verdict, "inconclusive")
                self.assertIn(issue, result.issues)
                field = "year" if issue == "web_year_conflict" else "pages"
                self.assertEqual({s.url for s in result.web.sources if field in s.fields}, set(order))

    async def test_doi_leads_skip_nonmatching_records_and_keep_successful_parsing(self):
        from unittest.mock import AsyncMock
        ref = REF.model_copy(update={"venue": "Alternative journal"})
        previous = (await verify(ref, AsyncMock(return_value=[]))).model_copy(
            update={"parsing_model": "assisted", "model": "assisted"})
        hits = await lookup()
        leads = ["10.2307/0000001", DOI]
        first = hits[0].model_copy(update={"title": "Other article"})
        registry = AsyncMock(side_effect=[[first], hits])
        def handler(request):
            if request.method == "POST":
                return httpx.Response(200, json={"results": [{"url": "https://doi.org/" + d} for d in leads]})
            return httpx.Response(404)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await supplement(previous, client, dict(provider="tavily", model="search",
                                      base_url="https://api.tavily.com"), "test", registry, use_model=True)
        self.assertEqual([call.args[-1] for call in registry.await_args_list], leads)
        self.assertEqual(result.candidates[0].doi, DOI)
        self.assertEqual(result.wording_model, "unavailable")
        self.assertEqual(result.model, "assisted")

    async def test_transient_doi_outage_can_recover_in_supplement(self):
        from unittest.mock import AsyncMock, patch
        from paperseek_core.verification.web import DoiResolution
        ref = REF.model_copy(update={"doi": DOI})
        previous = await verify(ref, AsyncMock(return_value=[]))
        previous = previous.model_copy(update={
            "doi_checks": [DoiResolution(doi=DOI, origin="citation", status="unavailable")]})
        record, = await lookup()
        def handler(request):
            return httpx.Response(200, json={"results": []})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            with (patch("paperseek_core.verification.web.resolve_doi", return_value=("resolved", URL)) as resolve,
                  patch("paperseek_core.verification.web.page_record", return_value=record)):
                result = await supplement(previous, client, dict(provider="tavily", model="search",
                                          base_url="https://api.tavily.com"), "test", lookup)
        resolve.assert_awaited_once()
        self.assertEqual(result.doi_checks[0].status, "resolved")
        self.assertTrue(result.doi_checks[0].publisher)
        self.assertEqual(previous.doi_checks[0].status, "unavailable")
        self.assertEqual(result.candidates[0].doi, DOI)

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
            for change, verdict in [({}, "verified"), ({"pages": "2470-2488"}, "metadata_mismatch"),
                                    ({"year": "2024"}, "metadata_mismatch")]:
                original = await verify(ref.model_copy(update=change), missing)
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

    async def test_tavily_publisher_text_survives_website_outage_without_trusting_snippets(self):
        ref = parse_line("牛华,葛昀,宋香凝.全球芯片供应链韧性与中断风险研究[J].地理研究,2025,44(9):2470-2489. DOI:10.11821/dlyj020240981.", 1)
        url = "https://www.dlyj.ac.cn/CN/abstract/article/1000-0585/73633"
        raw = ref.title + "\n牛华 , 葛昀 , 宋香凝 . " + ref.title + r"\[J]. 地理研究, 2025 , 44(9) : 2470 -2489 . DOI: " + ref.doi
        route = dict(provider="tavily", model="search", base_url="https://api.tavily.com")

        async def missing(*args):
            return []

        def handler(request):
            if request.method == "POST":
                self.assertIn(b"include_raw_content", request.content)
                return httpx.Response(200, json={"results": [{"url": url, "content": raw, "raw_content": body}]})
            return httpx.Response(503)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            for body, verdict in [(raw, "verified"), ("", "inconclusive"), (raw.replace("2489", "2488"), "metadata_mismatch")]:
                result = await supplement(await verify(ref, missing), client, route, "test", missing)
                self.assertEqual(result.verdict, verdict)
                self.assertNotIn("raw_content", result.model_dump_json())

    async def test_pdf_issue_and_article_number_require_a_matching_doi(self):
        ref = parse_line("戎珂,柳卸林,魏江,等.数字经济时代创新生态系统研究[J].管理工程学报,2023,37(6):1-7.DOI:10.13587/j.cnki.jieem.2023.06.001.", 1)
        raw = ("管 理 工 程 学 报\nVol. 37 ,No. 6 Journal of Industrial Engineering 2023 年 第 6 期\n"
               "数字经济时代创新生态系统研究\n戎 珂1 , 柳卸林 2 , 魏 江3 , 郝 飞1∗\n"
               "文章编号 : 1004 -6062 (2023 )06 -0001 -007\nDOI : 10. 13587 / j. cnki. jieem. 2023. 06. 001")
        record = published_citation("https://www.academax.com/doi/pdf/test", raw, ref.title)
        self.assertEqual((record.identifiers.doi, record.source.publish_year, record.source.pages), (ref.doi, 2023, "1-7"))
        self.assertIsNone(published_citation("https://www.academax.com/doi/pdf/test", raw.replace("06 -", "05 -"), ref.title))
        self.assertIsNone(published_citation("https://example.org/doi/pdf/test", raw, ref.title))

    async def test_secondary_citation_never_proves_the_doi(self):
        raw = "柳卸林, 王倩. 创新管理研究的新范式:创新生态系统管理[J].科学学与科学技术管理, 2021, 42(10):20-33."
        ref = parse_line(raw + " DOI:10.20201/j.cnki.ssstm.2021.10.002.", 1)

        async def missing(*args):
            return []

        def handler(request):
            if request.method == "POST":
                return httpx.Response(200, json={"results": [{"url": "https://www.kjjb.org/CN/abstract/article/sample",
                    "raw_content": "Other work\n" + raw}]})
            return httpx.Response(503)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await supplement(await verify(ref, missing), client,
                                      dict(provider="tavily", model="search", base_url="https://api.tavily.com"), "test", missing)
            self.assertEqual(result.verdict, "inconclusive")
            self.assertIn("secondary_citation", result.issues)
            self.assertEqual(result.candidates[0].missing, ["doi"])
            self.assertEqual(len(result.web.sources[0].fields), 7)

    async def test_title_footnote_requires_independent_matching_issue_and_authors(self):
        ref = parse_line("Mindel V, Mathiassen L, Rai A. The sustainability of polycentric information commons[J]. "
                         "MIS Quarterly, 2018, 42(2): 607-631.", 1)
        async def index(*args):
            return [CrossrefSource._to_record({
                "title": [ref.title + "1"], "DOI": "10.25300/misq/2018/14015", "published-print": {"date-parts": [[2018]]},
                "author": [{"family": name, "given": initial} for name, initial in
                           [("Mindel", "Vitali"), ("Mathiassen", "Lars"), ("Rai", "Arun")]],
                "volume": "42", "issue": "2", "page": "607-631", "container-title": ["MIS Quarterly"]})]

        def handler(request):
            if request.method == "POST":
                return httpx.Response(200, json={"results": [{"url": "https://aisel.aisnet.org/misq/vol42/iss2/13"}]})
            self.assertTrue(request.url.path.endswith("/"))
            tags = [("title", ref.title), ("date", "2018"), ("volume", "42"), ("issue", "2"), ("firstpage", "607"),
                    ("lastpage", end), ("author", "Vitali Mindel"), ("author", "Lars Mathiassen"), ("author", "Arun Rai")]
            html = "".join(f'<meta name="bepress_citation_{k}" content="{v}">' for k, v in tags)
            return httpx.Response(200, text=html, headers={"content-type": "text/html"})

        original = await verify(ref, index)
        self.assertEqual(original.verdict, "metadata_mismatch")
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            for end, verdict in [("631", "verified"), ("628", "metadata_mismatch")]:
                result = await supplement(original, client, dict(provider="tavily", model="search",
                                          base_url="https://api.tavily.com"), "test", index)
                self.assertEqual(result.verdict, verdict)

    async def test_web_failures_do_not_all_blame_configuration(self):
        for status, expected in [(401, "web_auth"), (429, "web_rate"), (504, "web_timeout"), (200, "web_no_call")]:
            async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(
                    status, json={"output": [], "secret": "never expose this"}))) as client:
                with self.assertRaises(SearchUnavailable) as caught:
                    await search(client, dict(provider="openai", model="test", base_url="https://api.openai.com/v1"),
                                 f"private-{status}", TITLE)
                self.assertEqual(caught.exception.code, expected)
                self.assertNotIn("secret", str(caught.exception))

    async def test_fragment_deduplication_and_official_proceedings_supplement(self):
        from unittest.mock import AsyncMock
        ref = parse_line(
            "Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., & Polosukhin, I. "
            "(2017). Attention is all you need. Adv. Neural Inf. Process. Syst., 30.", 1,
        )
        short = "https://proceedings.neurips.cc/paper/7181-attention-is-all-you-need"
        abstract = "https://proceedings.neurips.cc/paper_files/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html"
        acm = "https://dlnext.acm.org/doi/10.5555/3295222.3295349"

        def handler(request):
            if request.method == "POST":
                return httpx.Response(200, json={"results": [
                    {"url": short + "#1", "title": "Chunk 1"},
                    {"url": short + "#2", "title": "Chunk 2"},
                    {"url": acm + "#1", "title": "ACM Guide"},
                ]})
            if str(request.url) == short:
                return httpx.Response(302, headers={"Location": abstract})
            if str(request.url) == abstract:
                authors = ["Vaswani, Ashish", "Shazeer, Noam", "Parmar, Niki", "Uszkoreit, Jakob",
                           "Jones, Llion", "Gomez, Aidan N", "Kaiser, Łukasz", "Polosukhin, Illia"]
                tags = "".join(f'<meta name="citation_author" content="{a}">' for a in authors)
                tags += ('<meta name="citation_title" content="Attention is All you Need">'
                         '<meta name="citation_conference_title" content="Advances in Neural Information Processing Systems">'
                         '<meta name="citation_volume" content="30">'
                         '<meta name="citation_publication_date" content="2017">')
                return httpx.Response(200, text=tags, headers={"content-type": "text/html"})
            return httpx.Response(403)

        route = dict(provider="deepseek", model="search", base_url="https://api.deepseek.com")
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            previous = await verify(ref, AsyncMock(return_value=[]))
            result = await supplement(previous, client, route, "test", AsyncMock(return_value=[]))
            self.assertEqual([s.url for s in result.web.sources], [short, acm])
            self.assertEqual(result.verdict, "verified")
            self.assertEqual(result.candidates[0].volume, "30")
            # A DOI-less proceedings page still cannot confirm an unverified cited DOI.
            with_doi = await verify(ref.model_copy(update={"doi": "10.9999/unverified"}), AsyncMock(return_value=[]))
            unconfirmed = await supplement(with_doi, client, route, "test", AsyncMock(return_value=[]))
            self.assertEqual(unconfirmed.verdict, "inconclusive")
