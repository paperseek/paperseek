from __future__ import annotations

import asyncio
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import AsyncMock, patch
from zipfile import ZipFile

import httpx
from openpyxl import Workbook
from starlette.testclient import TestClient

from paperseek_community.api import create_app
from paperseek_core.models import PaperAuthor, PaperIdentifiers, PaperNames, PaperRecord, PaperSource
from paperseek_core.sources.arxiv import ArxivSource
from paperseek_core.sources.crossref import CrossrefSource
from paperseek_core.sources.datacite import DataCiteSource
from paperseek_core.sources.http import AsyncHttpTransport
from paperseek_core.sources.openalex import OpenAlexSource
from paperseek_core.sources.pubmed import PubMedSource
from paperseek_core.verification import engine
from paperseek_core.verification.engine import title_sources, verify
from paperseek_core.verification.imports import MAX_BYTES, preview
from paperseek_core.verification.lookup import MissingKey, create_lookup
from paperseek_core.verification.parse import Reference, assist, parse_line

TITLE = "The evolution of life on earth"
APA = f"Smith, J. (2020). {TITLE}. Science, 12(1), 19–24."
DOI = "10.1234/example"


async def wait_for_cancel(*args, **kwargs):
    await asyncio.Event().wait()


def paper(title=TITLE, doi=DOI, year=2020, author="John Smith", **fields):
    return PaperRecord(
        uid=doi, title=title, identifiers=PaperIdentifiers(doi=doi),
        names=PaperNames(authors=[PaperAuthor(display_name=author)]),
        source=PaperSource(source_title="Science", publish_year=year, volume="12", issue="1", pages="19-24"),
        **fields,
    )


class ImportTests(unittest.TestCase):
    def test_headerless_csv_and_explicit_column(self):
        content = f'{APA}\n"{APA}"\n'.encode()
        result = preview(content, "csv")
        self.assertEqual([item.raw for item in result.references], [APA, APA])
        self.assertEqual(preview(b'other,PMID:42', "csv", column=1).references[0].pmid, "42")

    def test_mixed_styles(self):
        lines = [APA, f'Smith, John. “{TITLE}.” Science, vol. 12, no. 1, 2020, pp. 19–24.',
                 f'Smith, John. 2020. "{TITLE}." Science 12, no. 1 (2020): 19–24.',
                 "[4] 张三, 李四. 计算机视觉研究综述[J]. 计算机学报, 2020, 12(1): 19–24."]
        refs = preview("\n".join(lines).encode(), "txt").references
        self.assertEqual([ref.style for ref in refs], ["apa", "mla", "chicago", "gb"])
        self.assertEqual([ref.title for ref in refs], [TITLE] * 3 + ["计算机视觉研究综述"])
        self.assertEqual([ref.raw for ref in refs], lines)
        for ref in refs:
            self.assertEqual((ref.year, ref.volume, ref.issue, ref.pages), ("2020", "12", "1", "19–24"))

    def test_bare_and_linked_identifiers(self):
        for raw, field, token in [
            (DOI, "doi", DOI), ("1. https://doi.org/10.1234/Ab(C).", "doi", "10.1234/ab(c)"),
            ("[5] https://arxiv.org/pdf/hep-th/9901001v2.pdf", "arxiv", "hep-th/9901001v2"),
            ("https://pubmed.ncbi.nlm.nih.gov/12345/", "pmid", "12345"),
        ]:
            ref = parse_line(raw, 1)
            self.assertEqual((ref.style, getattr(ref, field)), ("identifier", token))

    def test_bibtex_and_ris(self):
        raw = b'@string{j = "Nature"}\n@article{key,\n title = {An {AI} result}, author = "A and B", journal=j, year=2019}\n@misc{two,eprint={1706.03762}}'
        first, second = preview(raw, "txt").references
        self.assertEqual((first.title, first.venue, first.authors, first.key), ("An AI result", "Nature", "A; B", "key"))
        self.assertEqual((first.row, second.row, second.arxiv), (2, 4, "1706.03762"))
        ris = preview(b"TY  - JOUR\nAU  - Smith\nAU  - Jones\nTI  - Study\nDO  - 10.1234/Name\nER  -", "ris")
        self.assertEqual((ris.references[0].doi, ris.references[0].authors), ("10.1234/name", "Smith; Jones"))

    def test_spreadsheet(self):
        workbook = Workbook()
        workbook.active.append(["=123"])
        workbook.create_sheet("Data").append(["ID", "引文"])
        workbook["Data"].append(["X", APA])
        output = BytesIO()
        workbook.save(output)
        result = preview(output.getvalue(), "xlsx", sheet=1, column=1)
        self.assertEqual(result.sheets[1], "Data")
        self.assertEqual(result.references[0].title, TITLE)
        with self.assertRaisesRegex(ValueError, "formula_cell"):
            preview(output.getvalue(), "xlsx")

    def test_printer_settings_are_accepted_and_macros_rejected(self):
        workbook = Workbook()
        workbook.active.append([APA])
        output = BytesIO()
        workbook.save(output)
        with ZipFile(output, "a") as archive:
            archive.writestr("xl/printerSettings/printerSettings1.bin", b"printer")
        self.assertEqual(preview(output.getvalue(), "xlsx").references[0].title, TITLE)
        with ZipFile(output, "a") as archive:
            archive.writestr("xl/vbaProject.bin", b"macro")
        with self.assertRaisesRegex(ValueError, "external_workbook"):
            preview(output.getvalue(), "xlsx")

    def test_long_lines_and_unclosed_quotes_stay_bounded(self):
        with self.assertRaisesRegex(ValueError, "long_field"):
            preview(b"x" * 16385, "txt")
        start = time.perf_counter()
        preview(("“" * 16384).encode(), "txt")
        self.assertLess(time.perf_counter() - start, 2)

    def test_csv_and_limits(self):
        result = preview('题名,作者,年份,DOI\n"文章,题名",王某,2020,10.1234/XYZ'.encode("gb18030"), "csv")
        self.assertEqual(result.references[0].title, "文章,题名")
        self.assertEqual(result.references[0].doi, "10.1234/xyz")
        self.assertEqual(preview(b"other\tcitation\nx\tPMID:42\n", "tsv").references[0].pmid, "42")
        for data in [b"", b"a\n" * 501, b"x" * (MAX_BYTES + 1)]:
            with self.assertRaises(ValueError):
                preview(data, "txt")

    def test_reference_manager_exports_keep_pages_and_et_al(self):
        ris = preview(b"TY  - JOUR\nTI  - Study\nSP  - 436\nEP  - 444\nER  -", "ris").references[0]
        bib = preview(b"@article{k, title={Study}, author={Smith, John and others}}", "bib").references[0]
        self.assertEqual((ris.pages, bib.authors), ("436-444", "Smith, John et al"))
        for data, format, code in [(b"@misc{k, title={T}}\n" * 800, "bib", "invalid_count"),
                                   (b"x," * 64 + b"x", "csv", "oversized_table")]:
            with self.assertRaisesRegex(ValueError, code):
                preview(data, format)


class VerificationTests(unittest.IsolatedAsyncioTestCase):
    async def test_streaming_uploads_do_not_occupy_parsers(self):
        release = asyncio.Event()
        started = [asyncio.Event(), asyncio.Event()]

        async def slow_body(ready):
            ready.set()
            await release.wait()
            yield APA.encode()

        with TemporaryDirectory() as temp:
            app = create_app(Path(temp) / "verification.db")
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
                path = "/api/v1/verification/preview"
                tasks = [asyncio.create_task(client.post(path, content=slow_body(ready))) for ready in started]
                try:
                    async with asyncio.timeout(3):
                        await asyncio.gather(*(ready.wait() for ready in started))
                        self.assertEqual((await client.post(path, content=APA.encode())).status_code, 200)
                finally:
                    release.set()
                    await asyncio.gather(*tasks)

    async def test_kygl_author_list_and_partial_metadata(self):
        doi = "10.19571/j.cnki.1000-2995.2025.06.014"
        title = "数智时代开源社区创新绩效的影响机制研究"
        found = PaperRecord(
            uid=doi, identifiers=PaperIdentifiers(doi=doi), title=title,
            names=PaperNames(authors=[PaperAuthor(display_name=name) for name in ("陈晓红", "周源")]),
            source=PaperSource(source_title="科研管理", publish_year=2025, volume="46", issue="6", pages="136-145"),
        )
        for names, expected in [("陈晓红、周源", "verified"), ("陈晓红等", "verified"),
                                ("周源、陈晓红", "metadata_mismatch"), ("陈晓红、王明", "metadata_mismatch"),
                                ("陈晓红、周源、王明", "metadata_mismatch"), ("陈晓红", "metadata_mismatch")]:
            raw = f"{names}. {title}[J]. 科研管理, 2025, 46(6): 136-145. DOI: {doi}"
            result = await verify(parse_line(raw, 1), AsyncMock(return_value=[found]))
            self.assertEqual(result.verdict, expected, names)
            llm = AsyncMock()
            llm.chat_json.return_value = '{"authors":true}'
            result = await verify(parse_line(raw, 1), AsyncMock(return_value=[found]), use_model=True, llm=llm)
            self.assertEqual(result.verdict, expected, names)
            self.assertEqual(llm.chat_json.await_count, int(expected == "metadata_mismatch"))
            self.assertEqual("authors" in result.candidates[0].differences, expected == "metadata_mismatch")
        raw = f"陈晓红、周源. {title}[J]. 科研管理, 2025, 46(6): 136-145. DOI: {doi}"
        self.assertIn("is_authors_truncated", OpenAlexSource.SELECT)
        for metadata in [{"is_authors_truncated": True}, {"authorships": [{}, {}]}, {"authors_complete": False},
                         {"authors_count": 2}, {"authorCount": "2"}, {"authors_incomplete": True}]:
            partial = found.model_copy(update={"names": PaperNames(authors=found.names.authors[:1]), "raw": metadata})
            result = await verify(parse_line(raw, 1), AsyncMock(return_value=[partial]))
            self.assertEqual(result.verdict, "inconclusive")
            self.assertIn("authors", result.candidates[0].missing)
            self.assertNotIn("authors", result.candidates[0].differences)

    async def test_short_titles_require_extra_coordinates_and_respect_style(self):
        record = PaperRecord(
            uid="test", title="Deep learning", identifiers=PaperIdentifiers(doi=DOI),
            names=PaperNames(authors=[PaperAuthor(display_name=name) for name in
                                     ["Yann LeCun", "Yoshua Bengio", "Geoffrey Hinton"]]),
            source=PaperSource(source_title="Nature", publish_year=2015, volume="521", issue="7553",
                               pages={"first_page": "436", "last_page": "444"}),
        )
        for raw in [
            "LECUN Y, BENGIO Y, HINTON G. Deep learning[J]. Nature, 2015, 521(7553):436-444.",
            'LeCun, Yann, Yoshua Bengio, and Geoffrey Hinton. "Deep Learning." Nature 521, no. 7553 (May 28, 2015): 436–44.',
            "LeCun, Y., Bengio, Y., & Hinton, G. (2015). Deep learning. Nature, 521, 436–444.",
            'LeCun, Yann, et al. “Deep Learning.” Nature, vol. 521, no. 7553, 2015, pp. 436–44.',
        ]:
            result = await verify(parse_line(raw, 1), AsyncMock(return_value=[record]))
            self.assertEqual(result.verdict, "verified", result)
        bare = await verify(parse_line("Deep learning", 1), AsyncMock(return_value=[record]))
        self.assertEqual(bare.verdict, "inconclusive")

    async def test_citation_conventions_agree_with_source_records(self):
        def record(authors, venue="Nature", **identifiers):
            return PaperRecord(
                uid="test", title="Deep learning", identifiers=PaperIdentifiers(**identifiers),
                names=PaperNames(authors=[PaperAuthor(display_name=name) for name in authors]),
                source=PaperSource(source_title=venue, publish_year=2015, volume="521", issue="7553",
                                   pages={"first_page": "436", "last_page": "444"}),
            )
        full = ["Yann LeCun", "Yoshua Bengio", "Geoffrey Hinton"]
        chicago = 'LeCun, Yann, Yoshua Bengio, and Geoffrey Hinton. "Deep Learning." Nature 521, no. 7553 (2015): 436–44.'
        for ref, found in [
            (parse_line('Y. LeCun, Y. Bengio, and G. Hinton, "Deep learning," Nature, vol. 521, no. 7553, pp. 436-444, 2015.', 1),
             record(full)),
            (parse_line(chicago + " PMID: 26017442", 1), record(["LeCun Y", "Bengio Y", "Hinton G"], pmid="26017442")),
            (Reference(row=1, raw="x", title="Deep learning", authors="LeCun, Y.; Bengio, Y.; Hinton, G.", year="2015",
                       venue="Phys. Rev. Lett.", volume="521", pages="436"), record(full, "Physical Review Letters")),
            (parse_line("van der Maaten, L., & García Márquez, G. (2015). Deep learning. Nature, 521, 436–444.", 1),
             record(["Laurens van der Maaten", "Gabriel García Márquez"])),
        ]:
            result = await verify(ref, AsyncMock(return_value=[found]))
            self.assertEqual((result.verdict, result.candidates[0].differences), ("verified", []), result)
        for style in ["auto", "vancouver", "ama"]:
            medical = parse_line("LeCun Y, Bengio Y, Hinton G. Deep learning. Nature. 2015;521(7553):436-44. PMID: 26017442", 1, style)
            listed = record(["LeCun Y", "Bengio Y", "Hinton G"], pmid="26017442")
            result = await verify(medical, AsyncMock(return_value=[listed]))
            self.assertEqual((medical.title, result.verdict), ("Deep learning", "verified"))
        unread = parse_line("garbled reference no clear title PMID: 26017442", 1)
        result = await verify(unread, AsyncMock(return_value=[record(["LeCun Y"], pmid="26017442")]))
        self.assertEqual((unread.uncertain, result.verdict), (True, "inconclusive"))

    async def test_proceedings_keep_the_edition_and_exclude_publication_details(self):
        for citation, indexed in [
            ("Proceedings of the 34th ACM International Conference on Information and Knowledge Management (CIKM '25)",
             "Proceedings of the 34th ACM International Conference on Information and Knowledge Management"),
            ("Proceedings of the 37th IEEE/ACM International Conference on Software Engineering (ICSE)",
             "2015 IEEE/ACM 37th IEEE International Conference on Software Engineering"),
            ("第12届全国计算机会议论文集", "第12届全国计算机会议论文集"),
        ]:
            ref = parse_line(f"Smith J. {TITLE}[C]//{citation}. New York: ACM, 2020: 19-24.", 1)
            self.assertEqual((ref.venue, ref.year, ref.pages), (citation, "2020", "19-24"))
            for source, same in [(indexed, True), ("IEEE/ACM International Conference on Software Testing", False)]:
                found = paper()
                record = found.model_copy(update={"source": found.source.model_copy(update={"source_title": source})})
                result = await verify(ref, AsyncMock(return_value=[record]))
                self.assertEqual("venue" in result.candidates[0].differences, not same, result)
        ref = parse_line("Smith J. Example title[C/OL] // 2024 Conference on Data, Systems and AI, 2025: 1-7.", 1)
        self.assertEqual((ref.venue, ref.year), ("2024 Conference on Data, Systems and AI", "2025"))

    async def test_conference_acronym(self):
        ref = parse_line(APA.replace("Science", "Proceedings of NAACL-HLT") + " " + DOI, 1)
        venue = "Proceedings of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies"
        record = paper()
        for value, expected in [(venue, "verified"), ("NAACL-HLT", "verified"), ("ACL", "metadata_mismatch")]:
            publication = record.source.model_copy(update={"source_title": value})
            result = await verify(ref, AsyncMock(return_value=[record.model_copy(update={"source": publication})]))
            self.assertEqual(result.verdict, expected)
        cvpr = "2016 IEEE Conference on Computer Vision and Pattern Recognition (CVPR)"
        for cited, value, expected in [
            ("Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition", cvpr, "verified"),
            ("CVPR", cvpr, "verified"), ("ICML", "International Conference on Machine Learning", "verified"),
            ("PNAS", "Proceedings of the National Academy of Sciences", "verified"),
            ("Science", "Proceedings of Science", "metadata_mismatch"),
        ]:
            publication = record.source.model_copy(update={"source_title": value})
            ref = parse_line(APA.replace("Science", cited) + " " + DOI, 1)
            result = await verify(ref, AsyncMock(return_value=[record.model_copy(update={"source": publication})]))
            self.assertEqual(result.verdict, expected, cited)

    async def test_multiword_author_order_and_identity_are_not_model_decisions(self):
        ref = parse_line(APA + " " + DOI, 1)
        names = PaperNames(authors=[PaperAuthor(display_name=n) for n in ("Eric von Hippel", "Georg von Krogh")])
        llm = AsyncMock()
        llm.chat_json.return_value = '{"authors":true}'
        for names_in_citation in ("von Krogh G, von Hippel E", "Miller D, Cohen J"):
            citation = ref.model_copy(update={"authors": names_in_citation, "style": "gb"})
            result = await verify(citation, AsyncMock(return_value=[paper().model_copy(update={"names": names})]),
                                  use_model=True, llm=llm)
            self.assertEqual(result.verdict, "metadata_mismatch", names_in_citation)

    async def test_numeric_issue_and_article_number(self):
        ref = parse_line(APA + " " + DOI, 1).model_copy(update={"issue": "01", "pages": "e0221358"})
        record = CrossrefSource._to_record({"DOI": DOI, "title": [TITLE], "author": [{"given": "John", "family": "Smith"}],
            "container-title": ["Science"], "volume": "12", "issue": "1", "article-number": "e0221357",
            "published-print": {"date-parts": [[2020]]}})
        result = await verify(ref, AsyncMock(return_value=[record]))
        self.assertEqual(result.candidates[0].differences, ["pages"])

    async def test_conflicting_pmid_doi_cannot_be_overruled(self):
        ref = parse_line(APA + " " + DOI, 1).model_copy(update={"pmid": "1234567"})
        async def lookup(source, via, value):
            if via == "pmid":
                return [paper().model_copy(update={"identifiers": PaperIdentifiers(pmid=value, doi="10.1234/other")})]
            return [paper()]
        self.assertEqual((await verify(ref, lookup)).verdict, "identifier_conflict")

    async def test_publisher_names_and_issue_date_survive_reconciliation(self):
        names = [f"Person {chr(65 + i)}name" for i in range(26)]
        tags = {"title": TITLE, "doi": DOI, "publication_date": "2020/02", "volume": "12", "issue": "1",
                "firstpage": "19", "lastpage": "24", "journal_title": "Science"}
        html = "".join(f'<meta name="citation_{k}" content="{v}">' for k, v in
                       [*tags.items(), *(("author", name) for name in names)])
        url = "https://link.springer.com/article/" + DOI
        def send(request):
            return httpx.Response(302, headers={"Location": url}) if request.url.host == "doi.org" else httpx.Response(200, content=html.encode())
        async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
            for count in (25, 26):
                ref = parse_line(APA + " " + DOI, 1).model_copy(update={"authors": "; ".join(names[:count])})
                result = await verify(ref, AsyncMock(return_value=[]), doi_client=client)
                self.assertEqual(result.verdict, "verified" if count == 26 else "metadata_mismatch")
                self.assertEqual(result.candidates[0].authors.split("; "), names)
            early = paper(year=2019, raw={"published-online": {"date-parts": [[2019]]}})
            for year in ("2019", "2020"):
                ref = ref.model_copy(update={"year": year})
                source = early.model_copy(update={"names": PaperNames(authors=[PaperAuthor(display_name=n) for n in names])})
                result = await verify(ref, AsyncMock(return_value=[source]), doi_client=client)
                self.assertEqual(result.verdict, "verified" if year == "2020" else "metadata_mismatch")
                self.assertEqual(result.candidates[0].year, "2020")

    async def test_all_author_differences_reach_the_model(self):
        ref = parse_line(APA + " " + DOI, 1)
        llm = AsyncMock()
        llm.chat_json.return_value = '{"authors":true}'
        translated = paper(author="约翰·史密斯")
        result = await verify(ref, AsyncMock(return_value=[translated]), use_model=True, llm=llm)
        self.assertEqual((result.verdict, result.candidates[0].assisted), ("verified", ["authors"]))
        llm.chat_json.assert_awaited_once()
        names = PaperNames(authors=[PaperAuthor(display_name=n) for n in ["Jane Doe", "John Smith"]])
        source = paper().model_copy(update={"names": names})
        for authors in ("Smith, J., & Doe, J.", "Smith, J. et al.", "Smith, J., Doe, J., & Wang, W."):
            llm.reset_mock()
            result = await verify(ref.model_copy(update={"authors": authors}), AsyncMock(return_value=[source]),
                                  use_model=True, llm=llm)
            self.assertEqual(result.verdict, "metadata_mismatch", authors)
            llm.chat_json.assert_awaited_once()

    async def test_multiword_names_and_journals_are_reviewed_together(self):
        ref = parse_line("von Hippel E, von Krogh G. Open source software and the private-collective innovation "
                         "model: Issues for organization science[J]. Org Sci Review, 2003, 14(2):209-223. "
                         "DOI:10.1287/orsc.14.2.209.14992.", 1)
        record = PaperRecord(uid=ref.doi, title=ref.title, identifiers=PaperIdentifiers(doi=ref.doi),
            names=PaperNames(authors=[PaperAuthor(display_name=n) for n in ("Eric von Hippel", "Georg von Krogh")]),
            source=PaperSource(source_title="Organization Science", publish_year=2003, volume="14", issue="2", pages="209-223"))
        llm = AsyncMock()
        llm.chat_json.return_value = '{"authors":true,"venue":false}'
        result = await verify(ref, AsyncMock(return_value=[record]), use_model=True, llm=llm)
        self.assertEqual(result.candidates[0].differences, ["venue"])
        self.assertEqual(result.candidates[0].assisted, ["authors"])
        llm.chat_json.return_value = '{"authors":true}'
        result = await verify(ref.model_copy(update={"venue": "Organization Science"}),
                              AsyncMock(return_value=[record]), use_model=True, llm=llm)
        self.assertEqual((result.verdict, result.wording_model), ("verified", "assisted"))
        self.assertEqual(llm.chat_json.await_count, 2)

    async def test_explicit_names_initials_and_editions_cannot_be_waived(self):
        venue = "Proceedings of the 34th ACM International Conference on Information and Knowledge Management"
        ref = parse_line(f"Xu H. {TITLE}[C]//{venue}. New York: ACM, 2020: 19-24.", 1)
        record = paper(author="Henry Robert Xu")
        record = record.model_copy(update={"source": record.source.model_copy(update={"source_title": venue})})
        for author, cited, field in (
            ("Xu H", venue, ""), ("Xu H R", venue, ""), ("Xu HR", venue, ""),
            ("Helen Xu", venue, "authors"), ("Xu Helen", venue, "authors"),
            ("Xu H R X", venue, "authors"), ("Xu HELEN", venue, "authors"),
            ("Xu H J", venue, "authors"), ("Xu HJ", venue, "authors"),
            ("Xu H", venue.replace("34th", "33rd"), "venue"),
        ):
            for enabled in (False, True):
                llm = AsyncMock()
                llm.chat_json.return_value = json.dumps({field: True})
                result = await verify(ref.model_copy(update={"authors": author, "venue": cited}),
                                      AsyncMock(return_value=[record]), use_model=enabled, llm=llm)
                if not field:
                    self.assertEqual(result.verdict, "verified", (author, cited))
                else:
                    self.assertIn(result.verdict, {"metadata_mismatch", "inconclusive"})
                    self.assertIn(field, result.candidates[0].differences)
                    self.assertEqual(llm.chat_json.await_count, int(enabled))
        for actual_name, cited_name, verified_ok in (
            ("Mingfeng Hong", "Ming-Feng Hong", True),
            ("Ming-Feng Hong", "Hong, Mingfeng", True),
            ("Mingfeng Hong", "Hong, M.-F.", True),
            ("Mingfeng Hong", "Hong, M.-X.", False),
            ("Mingfeng Hong", "Ming-Hao Hong", False),
        ):
            rec = paper(author=actual_name).model_copy(
                update={"source": record.source.model_copy(update={"source_title": venue})}
            )
            res = await verify(ref.model_copy(update={"authors": cited_name, "venue": venue}), AsyncMock(return_value=[rec]))
            if verified_ok:
                self.assertEqual(res.verdict, "verified", (actual_name, cited_name))
            else:
                self.assertIn(res.verdict, {"metadata_mismatch", "inconclusive"})
                self.assertIn("authors", res.candidates[0].differences)

    async def test_uppercase_given_names_and_extra_initials_are_not_prefix_matches(self):
        for supplied, actual, expected in (
            ("LeCun, YANN", "Yann LeCun", "verified"),
            ("LeCun, Y.", "Yann LeCun", "verified"),
            ("LeCun, Yves", "Yann LeCun", "metadata_mismatch"),
            ("LeCun, YVES", "Yann LeCun", "metadata_mismatch"),
            ("LeCun, Y. X.", "Yann LeCun", "metadata_mismatch"),
            ("Smith, John", "JACK SMITH", "metadata_mismatch"),
            ("Smith, John Michael", "John Smith", "metadata_mismatch"),
        ):
            with self.subTest(supplied=supplied, actual=actual):
                raw = f"@article{{x,author={{{supplied}}},title={{{TITLE}}},year={{2020}},doi={{{DOI}}}}}"
                ref = preview(raw.encode(), "bibtex").references[0]
                result = await verify(ref, AsyncMock(return_value=[paper(author=actual)]))
                self.assertEqual(result.verdict, expected)
                if expected == "metadata_mismatch":
                    self.assertIn("authors", result.candidates[0].differences)

    async def test_pubmed_packed_initials_support_full_names(self):
        record = PubMedSource._to_record("42", {
            "title": TITLE, "authors": [{"name": "Smith JR"}], "pubdate": "2020",
        }, "")
        for name, expected in (("John Robert", "verified"), ("John Peter", "metadata_mismatch")):
            ref = Reference(row=1, raw="x", style="structured", title=TITLE, pmid="42",
                            authors="Smith, " + name, year="2020")
            result = await verify(ref, AsyncMock(return_value=[record]))
            self.assertEqual(result.verdict, expected)

    async def test_order_takes_precedence_over_matching_initials(self):
        ref = parse_line(APA + " " + DOI, 1).model_copy(update={"authors": "Jane Smith; John Smith"})
        names = PaperNames(authors=[PaperAuthor(display_name=n) for n in ["John Smith", "Jane Smith"]])
        llm = AsyncMock()
        llm.chat_json.return_value = '{"authors":true}'
        result = await verify(ref, AsyncMock(return_value=[paper().model_copy(update={"names": names})]),
                              use_model=True, llm=llm)
        self.assertEqual(result.verdict, "metadata_mismatch")
        llm.chat_json.assert_awaited_once()

    async def test_model_cannot_clear_an_author_conflict_alongside_a_venue(self):
        ref = parse_line(APA.replace("Science", "Sci").replace("Smith, J.", "Smith, J., & Wang, W.") + " " + DOI, 1)
        llm = AsyncMock()
        llm.chat_json.return_value = '{"authors":true,"venue":true}'
        result = await verify(ref, AsyncMock(return_value=[paper()]), use_model=True, llm=llm)
        system, user = (message["content"] for message in llm.chat_json.await_args.args[0])
        self.assertEqual(list(json.loads(user)), ["authors", "venue"])
        self.assertIn('{"authors": true or false, "venue": true or false}', system)
        self.assertEqual((result.verdict, result.candidates[0].differences), ("metadata_mismatch", ["authors"]))

    async def test_slow_model_shares_one_budget_and_leaves_time_for_lookups(self):
        llm = AsyncMock()
        llm.chat_json.side_effect = wait_for_cancel
        async def lookup(source, field, value):
            await asyncio.sleep(0)
            if source == "crossref":
                return [paper(author=n) for n in ("史密斯", "约翰·史密斯", "约翰史密斯", "史密斯约翰")]
            return []
        with patch.object(engine, "MODEL_BUDGET", 0.03):
            async with asyncio.timeout(1):
                result = await verify(parse_line(APA, 1), lookup, use_model=True, llm=llm)
        self.assertEqual(llm.chat_json.await_count, 1)
        self.assertEqual(result.wording_model, "fallback")
        self.assertEqual([c.status for c in result.checks], ["partial", "no_match", "no_match"])

    async def test_parse_and_comparison_share_model_time(self):
        ref = parse_line(APA.replace("Science", "Sci") + " " + DOI, 1).model_copy(update={"uncertain": True})
        llm = AsyncMock()
        llm.chat_json.side_effect = wait_for_cancel
        with patch.object(engine, "MODEL_BUDGET", 0.03):
            async with asyncio.timeout(1):
                result = await verify(ref, AsyncMock(return_value=[paper()]), use_model=True, llm=llm)
        self.assertEqual(llm.chat_json.await_count, 1)
        self.assertEqual((result.parsing_model, result.wording_model, result.model), ("fallback", "fallback", "fallback"))
        self.assertEqual(result.checks[0].status, "found")

    async def test_provider_timeout_is_distinct_from_total_time_limit(self):
        for budget, timeout, expected in [(0.03, 1, "budget_exhausted"), (1, 0.01, "unavailable")]:
            with patch.object(engine, "VERIFICATION_BUDGET", budget), patch.object(engine, "LOOKUP_TIMEOUT", timeout):
                async with asyncio.timeout(2):
                    result = await verify(parse_line(APA, 1), wait_for_cancel)
            self.assertEqual({c.status for c in result.checks}, {expected})
            self.assertEqual(result.verdict, "inconclusive")

    async def test_exhausted_budget_does_not_report_a_provider_outage(self):
        lookup = AsyncMock()
        with patch.object(engine, "VERIFICATION_BUDGET", 0):
            result = await verify(parse_line(APA, 1), lookup)
        self.assertEqual(result.verdict, "inconclusive")
        self.assertEqual({c.status for c in result.checks}, {"budget_exhausted"})
        lookup.assert_not_awaited()

    async def test_keyless_optional_index_is_not_a_miss_or_an_outage(self):
        for responses, expected in [([[], [], MissingKey()], "suspected_not_found"),
                                    ([[], TimeoutError(), MissingKey()], "inconclusive"),
                                    ([[], [], TimeoutError()], "inconclusive")]:
            result = await verify(parse_line(APA, 1), AsyncMock(side_effect=responses))
            self.assertEqual(result.verdict, expected)

    async def test_untrusted_input_does_not_set_lookup_urls_or_leak_failures(self):
        ref = Reference(row=1, raw="arbitrary", doi="10.1234/../../untrusted")
        lookup = AsyncMock()
        invalid = await verify(ref, lookup)
        lookup.assert_not_called()
        self.assertIn("invalid_doi", invalid.issues)
        rejected = await verify(parse_line(APA, 1), AsyncMock(side_effect=ValueError("secret input")))
        self.assertNotIn("secret input", rejected.model_dump_json())
        self.assertEqual(rejected.verdict, "inconclusive")

    async def test_model_only_accepts_spans_and_cannot_supply_evidence(self):
        ref = parse_line("Smith — the long title — 2020", 1)
        llm = AsyncMock()
        for output in [{"title": "Invented work"}, {"title": "the long title", "doi": DOI}, {"verdict": "verified"}]:
            llm.chat_json.return_value = json.dumps(output)
            self.assertEqual(await assist(ref, llm), ref)
        llm.chat_json.return_value = json.dumps({"title": "the long title", "authors": "Smith"})
        result = await verify(ref, AsyncMock(return_value=[]), use_model=True, llm=llm)
        self.assertEqual((result.verdict, result.model, result.reference.title), ("inconclusive", "assisted", "the long title"))

    async def test_id_and_title_consistency(self):
        lookup = AsyncMock(return_value=[paper()])
        result = await verify(parse_line(APA + " " + DOI, 1), lookup)
        self.assertEqual(result.verdict, "verified")
        lookup.assert_awaited_once_with("crossref", "doi", DOI)
        self.assertEqual((await verify(parse_line(DOI, 1), lookup)).verdict, "identifier_only")
        wrong = await verify(parse_line(APA.replace("2020", "2019") + " " + DOI, 1), lookup)
        self.assertEqual(wrong.verdict, "metadata_mismatch")
        self.assertIn("year", wrong.candidates[0].differences)

    async def test_issue_year_and_advance_online_year_are_distinct(self):
        record = paper(raw={"published-print": {"date-parts": [[2020]]},
                            "published-online": {"date-parts": [[2019]]}, "issued": {"date-parts": [[2019]]}})
        lookup = AsyncMock(return_value=[record])
        for citation, verdict in [
            (APA, "verified"),
            (APA.replace("2020", "2019"), "metadata_mismatch"),
            (f"Smith, J. (2019). {TITLE}. Science. Advance online publication.", "verified"),
            (f"Smith, J. (2018). {TITLE}. Science.", "metadata_mismatch"),
        ]:
            with self.subTest(citation=citation):
                result = await verify(parse_line(citation + " " + DOI, 1), lookup)
                self.assertEqual(result.verdict, verdict, result)
                item = result.candidates[0]
                self.assertEqual((item.year, item.online_year), ("2020", "2019"))
                self.assertEqual("year" in item.differences, verdict == "metadata_mismatch")

    async def test_crossref_issue_dates_reach_doi_and_title_verification(self):
        entry = {"DOI": DOI, "title": [TITLE], "author": [{"given": "John", "family": "Smith"}],
                 "volume": "12", "issue": "1", "page": "19-24", "container-title": ["Science"],
                 "published-online": {"date-parts": [[2019]]}, "issued": {"date-parts": [[2019]]},
                 "journal-issue": {"published-print": {"date-parts": [[2020]]}}}
        calls = []

        def respond(request):
            calls.append(request)
            if request.url.path == "/works":
                selected = request.url.params.get("select")
                item = {k: v for k, v in entry.items() if not selected or k in selected.split(",")}
                return httpx.Response(200, json={"message": {"items": [item], "total-results": 1}})
            return httpx.Response(200, json={"message": entry})

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            source = CrossrefSource(transport=AsyncHttpTransport(client=client))
            lookup = create_lookup({"crossref": source}.get)
            for citation in (APA, APA + " " + DOI):
                result = await verify(parse_line(citation, 1), lookup)
                self.assertEqual(result.verdict, "verified", result)
                self.assertEqual((result.candidates[0].year, result.candidates[0].online_year), ("2020", "2019"))
        self.assertEqual(len(calls), 2)

    async def test_electronic_issue_and_individual_locators(self):
        record = CrossrefSource._to_record({
            "DOI": DOI, "title": [TITLE], "published-online": {"date-parts": [[2019]]},
            "journal-issue": {"published-online": {"date-parts": [[2020]]}},
        })
        for field in ("volume", "issue", "pages"):
            ref = Reference(row=1, raw="x", title=TITLE, doi=DOI, year="2019", **{field: "2"})
            item = (await verify(ref, AsyncMock(return_value=[record]))).candidates[0]
            self.assertEqual((item.year, item.online_year), ("2020", "2019"))
            self.assertIn("year", item.differences)

    async def test_title_search_keeps_issue_evidence_over_a_single_online_year(self):
        async def lookup(source, field, query):
            if source == "crossref":
                return [paper(raw={"published-online": {"date-parts": [[2019]]}})]
            return [paper(year=2019)]

        result = await verify(parse_line(APA.replace("2020", "2019"), 1), lookup)
        self.assertEqual(result.verdict, "metadata_mismatch")
        self.assertEqual(result.candidates[0].year, "2020")

    async def test_online_only_and_unlabelled_dates_do_not_invent_an_issue_year(self):
        ref = parse_line(APA + " " + DOI, 1)
        for key in ("published-online", "issued", "published"):
            record = CrossrefSource._to_record({
                "DOI": DOI, "title": [TITLE], key: {"date-parts": [[2020]]},
                "created": {"date-parts": [[2018]]}, "published-print": {"date-parts": [[None]]},
            })
            result = await verify(ref, AsyncMock(return_value=[record]))
            self.assertEqual(result.candidates[0].year, "2020")
            self.assertIn("year", result.candidates[0].matches)
        unknown = await verify(ref, AsyncMock(return_value=[paper(year=None, raw={"created": {"date-parts": [[2020]]}})]))
        self.assertEqual(unknown.verdict, "inconclusive")

    async def test_pubmed_issue_date_precedes_epub_note(self):
        ref = parse_line(f"Smith J. {TITLE}. Science. 2020 Jan;12(1):19-24. Epub 2019 Dec 18. PMID:42", 1)
        self.assertEqual((ref.year, ref.volume, ref.issue, ref.pages), ("2020", "12", "1", "19-24"))
        record = PubMedSource._to_record("42", {
            "title": TITLE, "authors": [{"name": "Smith J"}], "source": "Science", "volume": "12",
            "issue": "1", "pages": "19-24", "pubdate": "2020 Jan", "epubdate": "2019 Dec 18",
        }, "")
        result = await verify(ref, AsyncMock(return_value=[record]))
        self.assertEqual(result.verdict, "verified", result)
        self.assertEqual((result.candidates[0].year, result.candidates[0].online_year), ("2020", "2019"))

    async def test_issue_year_combines_with_complete_title_before_ranking(self):
        partial = paper("The evolution", doi=DOI.upper(), raw={
            "published-print": {"date-parts": [[2020]]}, "published-online": {"date-parts": [[2019]]},
        })
        early = paper(doi="https://doi.org/" + DOI, year=2019)
        unrelated = paper("Unrelated work", doi="10.1234/different", year=2018)
        result = await verify(parse_line(APA, 1), AsyncMock(side_effect=[[partial, unrelated], [early], []]))
        self.assertEqual(result.verdict, "verified", result)
        self.assertEqual(len(result.candidates), 1)
        best = result.candidates[0]
        self.assertEqual((best.doi, best.title, best.year, best.online_year), (DOI, TITLE, "2020", "2019"))
        self.assertEqual(set(best.sources), {"openalex", "crossref"})
        self.assertEqual(best.field_sources["year"], "crossref")
        self.assertIn("year", best.matches)
        self.assertNotIn("year", best.differences)

        # Neither an unrelated DOI nor a similar title with no DOI supplies an issue year.
        for other in ("10.1234/different", ""):
            foreign = partial.model_copy(update={"identifiers": PaperIdentifiers(doi=other)})
            result = await verify(parse_line(APA, 1), AsyncMock(side_effect=[[foreign], [early], []]))
            self.assertEqual(result.verdict, "metadata_mismatch")
            self.assertEqual(result.candidates[0].year, "2019")

    async def test_doi_resolution_reuses_registry_records_and_does_not_follow_arbitrary_redirects(self):
        seen = []

        def handler(request):
            seen.append(str(request.url))
            return httpx.Response(302, headers={"Location": "https://unrelated.example/landing"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=True) as client:
            for origin, ref in (("citation", parse_line(APA + " DOI: " + DOI, 1)), ("candidate", parse_line(APA, 1))):
                lookup = AsyncMock(return_value=[paper()])
                result = await verify(ref, lookup, doi_client=client)
                self.assertEqual(result.verdict, "verified")
                self.assertEqual([(d.origin, d.status) for d in result.doi_checks], [(origin, "resolved")])
                self.assertIsNone(result.web)
                self.assertEqual(lookup.await_count, 1)
        self.assertEqual(seen, ["https://doi.org/" + DOI] * 2)

    async def test_candidate_doi_enriches_a_match_and_ignores_unrelated_hits(self):
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(404))) as client:
            ref = parse_line(APA, 1)
            sparse = paper().model_copy(update={"source": PaperSource(source_title="Science", publish_year=2020)})
            lookup = AsyncMock(side_effect=[[], [sparse], [paper()]])
            result = await verify(ref, lookup, doi_client=client)
            lookup.assert_awaited_with("crossref", "doi", DOI)
            self.assertEqual(result.doi_checks[0].status, "not_found")
            self.assertEqual(result.candidates[0].field_sources["pages"], "crossref")
            self.assertEqual(result.verdict, "verified")
            result = await verify(ref, AsyncMock(return_value=[paper("Another unrelated title")]), doi_client=client)
            self.assertEqual(result.doi_checks, [])

    async def test_doi_redirect_needs_matching_metadata_to_establish_identity(self):
        ref = parse_line(APA + " DOI: " + DOI, 1)
        for status, token, verdict in [(403, DOI, "inconclusive"), (200, "10.1234/other", "inconclusive"),
                                        (200, DOI, "verified")]:
            def handler(request):
                if request.url.host == "doi.org":
                    return httpx.Response(302, headers={"Location": "https://www.nature.com/article"})
                fields = dict(title=TITLE, author="John Smith", journal_title="Science", publication_date="2020",
                              volume="12", issue="1", firstpage="19", lastpage="24", doi=token)
                html = "".join(f'<meta name="citation_{k}" content="{v}">' for k, v in fields.items())
                return httpx.Response(status, text=html, headers={"Content-Type": "text/html"})

            def resolver(request):
                self.assertEqual(request.url.host, "doi.org")
                return handler(request)

            def publisher(request):
                self.assertEqual(request.url.host, "www.nature.com")
                return handler(request)

            async with (httpx.AsyncClient(transport=httpx.MockTransport(resolver)) as registry,
                        httpx.AsyncClient(transport=httpx.MockTransport(publisher)) as public):
                result = await verify(ref, AsyncMock(return_value=[]), doi_client=registry, publisher_client=public)
                self.assertEqual(result.verdict, verdict, result)
                self.assertEqual(result.doi_checks[0].publisher, verdict == "verified")
                self.assertEqual(result.doi_checks[0].status, "resolved")

    async def test_doi_outage_cannot_overturn_verified_metadata(self):
        def timeout(request):
            raise httpx.ReadTimeout("offline")
        async with httpx.AsyncClient(transport=httpx.MockTransport(timeout)) as client:
            result = await verify(parse_line(APA, 1), AsyncMock(return_value=[paper()]), doi_client=client)
            self.assertEqual((result.verdict, result.doi_checks[0].status), ("verified", "unavailable"))

    async def test_discovered_doi_can_recover_an_issue_year_when_crossref_title_misses(self):
        issue = paper("The evolution", raw={"published-print": {"date-parts": [[2020]]},
                                           "published-online": {"date-parts": [[2019]]}})
        lookup = AsyncMock(side_effect=[[], [paper(year=2019)], [issue]])
        result = await verify(parse_line(APA, 1), lookup)
        lookup.assert_awaited_with("crossref", "doi", DOI)
        self.assertEqual(result.verdict, "verified", result)
        self.assertEqual(result.candidates[0].year, "2020")
        self.assertEqual(result.candidates[0].via, "title")

    async def test_title_timeout_can_recover_first_page_from_a_discovered_doi(self):
        sparse = paper().model_copy(update={"source": PaperSource(publish_year=2020)})
        first = paper().model_copy(update={"source": paper().source.model_copy(update={"pages": "19"})})
        lookup = AsyncMock(side_effect=[TimeoutError(), [], [sparse], [first]])
        result = await verify(parse_line(APA, 1), lookup)
        lookup.assert_awaited_with("crossref", "doi", DOI)
        self.assertEqual(result.verdict, "verified", result)
        self.assertIn("last_page_unconfirmed", result.issues)
        self.assertEqual(result.candidates[0].pages, "19")
        self.assertEqual(set(result.candidates[0].sources), {"semanticscholar", "crossref"})

    async def test_crossref_subtitle_and_small_caps_are_not_title_conflicts(self):
        for main, subtitle in [("The evolution", ["of life on earth"]), ("The evolution of <scp>L</scp> ife on earth", [])]:
            record = paper(main, raw={"subtitle": subtitle})
            result = await verify(parse_line(APA + " " + DOI, 1), AsyncMock(return_value=[record]))
            self.assertEqual(result.verdict, "verified", result)
            self.assertNotIn("<scp>", result.candidates[0].title)

    async def test_missing_last_page_is_not_a_confirmed_range_or_a_difference(self):
        def pages(value):
            return paper().model_copy(update={"source": paper().source.model_copy(update={"pages": value})})

        ref = parse_line(APA.replace("19–24", "128-152"), 1)
        for value in ("128", {"first_page": "128", "last_page": None}):
            result = await verify(ref, AsyncMock(side_effect=[[pages(value)], [pages("128")], [pages(None)]]))
            self.assertEqual(result.verdict, "verified", result)
            self.assertIn("last_page_unconfirmed", result.issues)
            item = result.candidates[0]
            self.assertEqual(item.pages, "128")
            self.assertIn("last_page", item.missing)
            self.assertNotIn("pages", item.differences + item.matches)

        for value, verdict in [("128-52", "verified"), ("128-151", "metadata_mismatch"), ("129", "metadata_mismatch")]:
            result = await verify(ref, AsyncMock(side_effect=[[pages("128")], [pages(value)], []]))
            self.assertEqual(result.verdict, verdict, result)
            self.assertNotIn("last_page_unconfirmed", result.issues)
            self.assertEqual("pages" in result.candidates[0].differences, verdict == "metadata_mismatch")

        result = await verify(ref, AsyncMock(side_effect=[[pages("129")], [], []]))
        self.assertEqual(result.verdict, "metadata_mismatch")

        cited_doi = ref.model_copy(update={"doi": DOI})
        foreign = pages("128-152").model_copy(update={"identifiers": PaperIdentifiers(doi="10.1234/other")})
        result = await verify(cited_doi, AsyncMock(side_effect=[[pages("128")], [foreign], []]))
        self.assertIn("last_page_unconfirmed", result.issues)
        result = await verify(cited_doi, AsyncMock(side_effect=[[pages("128")], [pages("128-152")]]))
        self.assertEqual((result.verdict, result.issues), ("verified", []))
        self.assertEqual(result.candidates[0].field_sources["pages"], "openalex")

    async def test_conflicting_doi_preserves_both_papers(self):
        async def lookup(source, field, value):
            return [paper("Some entirely unrelated article", author="Other")] if field == "doi" else [paper(doi="10.1234/correct")]
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(404))) as client:
            result = await verify(parse_line(APA + " " + DOI, 1), lookup, doi_client=client)
        self.assertEqual([d.doi for d in result.doi_checks], [DOI, "10.1234/correct"])
        self.assertEqual(result.verdict, "identifier_conflict")
        self.assertEqual([item.doi for item in result.candidates[:2]], [DOI, "10.1234/correct"])

    async def test_matching_record_confirms_a_doi_from_another_registry(self):
        async def lookup(source, field, value):
            return [] if field == "doi" else [paper()]
        result = await verify(parse_line(APA + " " + DOI, 1), lookup)
        self.assertEqual((result.verdict, result.issues), ("verified", []))

    async def test_title_lookup_continues_until_the_doi_is_confirmed(self):
        title = "数智时代开源社区创新绩效的影响机制研究"
        doi = "10.19571/j.cnki.1000-2995.2025.06.014"
        ref = parse_line(f"陈晓红、周源. {title}[J]. 科研管理, 2025, 46(6): 136-145. DOI: {doi}", 1)
        names = PaperNames(authors=[PaperAuthor(display_name=n) for n in ("陈晓红", "周源")])
        first = PaperRecord(uid="nssd:1", title=title, names=names, source=PaperSource(
            source_title="科研管理", publish_year=2025, volume="46", issue="6", pages="136-145"))
        # A sparse record that confirms the DOI outranks a rich record that lacks it.
        exact = first.model_copy(update={"uid": doi, "identifiers": PaperIdentifiers(doi=doi),
                                        "source": PaperSource(source_title="科研管理", publish_year=2025)})
        lookup = AsyncMock(side_effect=[[], [], [first], MissingKey(), [exact]])
        result = await verify(ref, lookup)
        self.assertEqual((result.verdict, result.issues), ("verified", []))
        self.assertEqual((result.candidates[0].doi, result.candidates[0].source), (doi, "openalex"))
        self.assertEqual([c.source for c in result.checks], ["crossref", "datacite", "nssd", "wanfang", "openalex"])
        result = await verify(ref, AsyncMock(side_effect=[[], [], [first], [], []]))
        self.assertEqual(result.verdict, "inconclusive")
        self.assertIn("unresolved_doi", result.issues)

    async def test_model_judges_wording_of_a_matching_record_only(self):
        neurips = paper().source.model_copy(update={"source_title": "Advances in Neural Information Processing Systems"})
        lookup = AsyncMock(return_value=[paper().model_copy(update={"source": neurips})])
        ref = parse_line(APA.replace("Science", "NeurIPS") + " " + DOI, 1)
        llm = AsyncMock()
        for answer, verdict, assisted in [('{"venue": true}', "verified", ["venue"]), ('{"venue": false}', "metadata_mismatch", []),
                                          ('{"venue": true, "title": true}', "metadata_mismatch", [])]:
            llm.chat_json.return_value = answer
            result = await verify(ref, lookup, use_model=True, llm=llm)
            self.assertEqual((result.verdict, result.candidates[0].assisted, "model_matched" in result.issues),
                             (verdict, assisted, bool(assisted)))
            self.assertEqual(result.parsing_model, "off")
            self.assertEqual(result.wording_model, "assisted" if "title" not in answer else "fallback")
            self.assertEqual(result.model, result.wording_model)
        self.assertEqual(json.loads(llm.chat_json.await_args.args[0][1]["content"]), {
            "venue": {"citation": "NeurIPS", "record": "Advances in Neural Information Processing Systems"}})
        llm.reset_mock()
        self.assertEqual((await verify(ref, lookup, llm=llm)).verdict, "metadata_mismatch")
        other = AsyncMock(return_value=[paper("Some entirely unrelated article", author="Other")])
        self.assertEqual((await verify(ref, other, use_model=True, llm=llm)).verdict, "identifier_conflict")
        llm.chat_json.assert_not_awaited()

    async def test_miss_recovery_and_ambiguity(self):
        async def lookup(source, field, value):
            return [] if field == "doi" else [paper(doi="10.1234/real")]
        recovered = await verify(parse_line(APA + " " + DOI, 1), lookup)
        self.assertEqual(recovered.verdict, "metadata_mismatch")
        self.assertIn("unresolved_doi", recovered.issues)
        ambiguous = await verify(parse_line(APA, 1), AsyncMock(return_value=[paper(), paper(doi="10.1234/other")]))
        self.assertEqual(ambiguous.verdict, "inconclusive")
        lookup = AsyncMock(return_value=[paper(author="Jane Doe")])
        self.assertEqual((await verify(parse_line(APA, 1), lookup)).verdict, "inconclusive")
        self.assertEqual((await verify(parse_line(APA, 1), AsyncMock(return_value=[paper()]))).verdict, "verified")

    async def test_miss_needs_successful_coverage(self):
        ref = parse_line(APA, 1)
        self.assertEqual((await verify(ref, AsyncMock(return_value=[]))).verdict, "suspected_not_found")
        for changes in [{"kind": "[M]"}, {"year": "2029"}, {"authors": ""}, {"doi": DOI}, {"uncertain": True}]:
            result = await verify(ref.model_copy(update=changes), AsyncMock(return_value=[]))
            self.assertEqual(result.verdict, "inconclusive")
        result = await verify(ref, AsyncMock(side_effect=[[], TimeoutError(), []]))
        self.assertEqual(result.verdict, "inconclusive")
        self.assertEqual(result.checks[1].status, "unavailable")
        with self.assertRaises(asyncio.CancelledError):
            await verify(ref, AsyncMock(side_effect=asyncio.CancelledError()))

    async def test_routing_and_empty_input(self):
        self.assertEqual(title_sources(parse_line(APA, 1)), ("crossref", "openalex", "semanticscholar"))
        self.assertEqual(
            title_sources(Reference(row=1, raw="x", venue="Adv. Neural Inf. Process. Syst.")),
            ("arxiv", "crossref", "openalex", "semanticscholar"),
        )
        for fields, provider in [({"kind": "dataset"}, "datacite"), ({"venue": "ICML"}, "arxiv"),
                                 ({"title": "中文期刊"}, "nssd"), ({"pmid": "123"}, "pubmed")]:
            self.assertEqual(title_sources(Reference(row=1, raw="x", **fields))[0], provider)
        lookup = AsyncMock()
        self.assertEqual((await verify(parse_line("!!!", 1), lookup)).verdict, "parse_failed")
        lookup.assert_not_called()

    async def test_identifiers_use_the_provider_apis(self):
        calls = []
        def respond(request):
            calls.append(request)
            if request.url.host == "api.crossref.org":
                return httpx.Response(404)
            if request.url.host == "api.datacite.org":
                return httpx.Response(200, json={"data": {"id": DOI, "attributes": {"titles": [{"title": TITLE}]}}})
            if request.url.host == "export.arxiv.org":
                return httpx.Response(200, text='<feed xmlns="http://www.w3.org/2005/Atom"><entry>'
                                      '<id>http://arxiv.org/abs/hep-th/9901001v2</id><title>Paper</title></entry></feed>')
            return httpx.Response(200, json={"result": {"uids": ["42"], "42": {"uid": "42", "title": TITLE}}})

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            transport = AsyncHttpTransport(client=client)
            sources = {"crossref": CrossrefSource(transport=transport), "datacite": DataCiteSource(transport=transport),
                       "arxiv": ArxivSource(transport=transport, throttle_seconds=0), "pubmed": PubMedSource(transport=transport)}
            for raw in [DOI, "arXiv:hep-th/9901001v2", "PMID:42"]:
                result = await verify(parse_line(raw, 1), create_lookup(sources.get))
                self.assertEqual(result.verdict, "identifier_only", result)
        self.assertEqual(calls[0].url.path, "/works/" + DOI)
        self.assertEqual(calls[1].url.path, "/dois/" + DOI)
        self.assertEqual(calls[2].url.params.get("id_list"), "hep-th/9901001v2")
        self.assertEqual(calls[3].url.params["id"], "42")

    async def test_unknown_pmid_is_a_miss_not_an_outage(self):
        missing = {"result": {"uids": ["99999999"], "99999999": {"uid": "99999999", "error": "cannot get document summary"}}}
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=missing))) as client:
            sources = {"pubmed": PubMedSource(transport=AsyncHttpTransport(client=client))}
            result = await verify(parse_line("PMID: 99999999", 1), create_lookup(sources.get))
        self.assertEqual((result.checks[0].status, result.issues[0]), ("no_match", "unresolved_pmid"))


class ApiTests(unittest.TestCase):
    def test_first_pause_persists_consent_and_queued_edits_across_restart(self):
        from threading import Event
        from paperseek_core.verification.web import SearchUnavailable
        module = "paperseek_community.api_routes.verification."
        base = "/api/v1/verification/"
        defaults = {"search": "original", "web_scope": "academic"}
        route = dict(provider="tavily", model="search", base_url="https://example.org/v1")
        entered = Event()

        async def block(*args, **kwargs):
            entered.set()
            await asyncio.Event().wait()

        with (TemporaryDirectory() as temp,
              patch(module + "WorkspaceSettingsStore.defaults", side_effect=lambda *_: defaults),
              patch(module + "WorkspaceSettingsStore.connection_secret", return_value=(route, "dummy"))):
            path = Path(temp) / "batch.db"
            refs = [parse_line(APA, n).model_dump() for n in (1, 2)]
            with TestClient(create_app(path), base_url="http://localhost") as client, patch(module + "verify", block):
                identity = client.post(base + "history", json=dict(references=refs)).json()["id"]
                url = base + "history/" + identity
                refs[1]["title"] = "Corrected title"
                job = dict(record_id=identity, references=refs, use_web=True)
                self.assertEqual(client.post(base + "jobs", json=job).status_code, 202)
                self.assertTrue(entered.wait(3))
                self.assertEqual(client.post(url + "/pause").status_code, 204)
            defaults.update(search="another", web_scope="all")
            with (TestClient(create_app(path), base_url="http://localhost") as client,
                  patch(module + "verify", block), patch(module + "supplement", side_effect=SearchUnavailable) as web):
                record = client.get(url).json()
                self.assertTrue(record["progress"]["use_web"])
                self.assertEqual(record["rows"][1]["citation"]["title"], "Corrected title")
                route["base_url"] = "https://changed.example.org"
                self.assertEqual(client.post(base + "jobs", json=job).status_code, 409)
                entered.clear()
                self.assertEqual(client.post(base + "jobs", json=dict(job, confirm_web_change=True)).status_code, 202)
                self.assertTrue(entered.wait(3))
                self.assertEqual(client.get("/api/v1/data/summary").json()["active"], 1)
                self.assertEqual(client.post("/api/v1/data/history/clear").status_code, 200)
                self.assertNotIn(identity, client.app.state.verification_jobs.tasks)
                self.assertEqual(client.get(url).status_code, 404)
                web.assert_not_called()

    def test_web_retry_pins_connection_and_scope_and_never_searches_without_consent(self):
        from datetime import UTC, datetime
        from paperseek_core.verification.web import WebEvidence, WebSource
        module = "paperseek_community.api_routes.verification."
        ref = parse_line(APA, 1)
        item = asyncio.run(verify(ref, AsyncMock(return_value=[]))).model_copy(update={"verdict": "inconclusive"})
        defaults = {"search": "original", "web_scope": "academic"}
        route = dict(provider="tavily", model="search", base_url="https://example.org/v1")
        evidence = WebEvidence(provider="tavily", model="search", checked_at=datetime.now(UTC), sources=[
            WebSource(url="https://example.org/article", title=TITLE)], calls=1)
        calls = []

        async def search(before, client, selected, key, lookup, **kwargs):
            calls.append((before.web_selection.connection, kwargs["restricted"]))
            return before.model_copy(update={"web": evidence})

        base = "/api/v1/verification/"
        with (TemporaryDirectory() as temp, TestClient(create_app(Path(temp) / "retry.db"),
                base_url="http://localhost") as client,
              patch(module + "WorkspaceSettingsStore.defaults", side_effect=lambda _: defaults.copy()),
              patch(module + "WorkspaceSettingsStore.connection_secret", return_value=(route, "fake-private-key")),
              patch(module + "verify", return_value=item), patch(module + "supplement", search)):
            job = {"references": [ref.model_dump()], "use_web": True}

            def run():
                response = client.post(base + "jobs", json=job)
                self.assertEqual(response.status_code, 202, response.text)
                job["record_id"] = response.json()["id"]
                for _ in range(100):
                    batch = client.get(base + "history/" + job["record_id"]).json()
                    if not batch["progress"] or not batch["progress"]["running"]:
                        self.assertIsNone(batch["progress"])
                        self.assertNotIn("fake-private-key", str(batch))
                        return batch["rows"][0]["result"]["web"]
                    time.sleep(.02)
                self.fail("Job did not finish")

            original = run()
            self.assertTrue(original["sources"])
            job.update(retry=True, use_web=False)
            self.assertEqual(run(), original)
            self.assertEqual(run(), original)
            self.assertEqual(calls, [("original", True)])
            defaults.update(search="another", web_scope="all")
            job["use_web"] = True
            run()
            self.assertEqual(calls, [("original", True)] * 2)
            route["base_url"] = "https://different.example.org"
            self.assertEqual(client.post(base + "jobs", json=job).status_code, 409)
            self.assertEqual(len(calls), 2)
            job["confirm_web_change"] = True
            run()
            self.assertEqual(calls[-1], ("another", False))


    def test_four_rows_at_a_time_in_both_phases_and_pause_resumes_only_unfinished_rows(self):
        from threading import Event
        from datetime import UTC, datetime
        from paperseek_core.verification.web import WebEvidence

        module = "paperseek_community.api_routes.verification."
        path = "/api/v1/verification/"
        references = [parse_line(f"{n} {APA}", n).model_dump() for n in range(1, 7)]
        references.append(dict(references[0], row=7))
        defaults = {"search": "connection", "web_scope": "academic", "verification_llm": ""}
        route = dict(provider="tavily", model="search", base_url="https://example.org/v1")
        evidence = WebEvidence(provider="tavily", model="search", checked_at=datetime.now(UTC), sources=[], calls=1)
        reached = [Event(), Event()]
        release = [Event(), Event()]
        calls = [[], []]
        cancelled = []

        async def gate(phase, n, use_model):
            if use_model:
                calls[phase].append(n)
            if len(calls[phase]) == 4:
                reached[phase].set()
            try:
                while not release[phase].is_set():
                    await asyncio.sleep(.01)
            except asyncio.CancelledError:
                cancelled.append(n)
                raise

        async def base(ref, *args, **kwargs):
            await gate(0, ref.row, kwargs["use_model"])
            return await verify(ref, AsyncMock(return_value=[]))

        async def web(result, *args, **kwargs):
            await gate(1, result.reference.row, kwargs["use_model"])
            return result.model_copy(update={"web": evidence})

        with (TemporaryDirectory() as temp, TestClient(create_app(Path(temp) / "batch.db"),
              base_url="http://localhost") as client,
              patch(module + "WorkspaceSettingsStore.defaults", return_value=defaults),
              patch(module + "WorkspaceSettingsStore.connection_secret", return_value=(route, "dummy")),
              patch(module + "verify", base), patch(module + "supplement", web)):
            payload = dict(references=references, use_web=True, use_model=True)
            started = client.post(path + "jobs", json=payload)
            payload["record_id"] = started.json()["id"]
            url = path + "history/" + payload["record_id"]
            for phase in (0, 1):
                self.assertTrue(reached[phase].wait(4), calls)
                state = client.get(url).json()["progress"]
                self.assertEqual(sorted(state["active_rows"]), [1, 2, 3, 4])
                self.assertEqual(len(calls[phase]), 4)
                self.assertEqual(state["web_current"], 0)
                if phase == 0:
                    release[0].set()
            self.assertEqual(client.post(url + "/pause").status_code, 204)
            self.assertEqual(sorted(cancelled), [1, 2, 3, 4])
            self.assertEqual(client.get(url).json()["progress"]["active_rows"], [])
            release[1].set()
            self.assertEqual(client.post(path + "jobs", json=payload).status_code, 202)
            for _ in range(100):
                record = client.get(url).json()
                if not record["progress"]:
                    break
                time.sleep(.03)
            self.assertIsNone(record["progress"])
            self.assertEqual(sorted(calls[0]), list(range(1, 7)))
            self.assertEqual(sorted(calls[1][4:]), list(range(1, 7)))
            self.assertTrue(all(row["result"]["web"] for row in record["rows"]))

    def test_job_finishes_without_polling_and_pause_only_stops_pending_work(self):
        import asyncio
        import threading
        import time

        reached = threading.Event()
        done = threading.Event()
        calls = []

        async def checking(ref, *_args, **_kwargs):
            calls.append(ref.row)
            if ref.row == 2 and calls.count(2) == 1:
                reached.set()
                await asyncio.sleep(30)
            if ref.row == 3:
                done.set()
            return await verify(ref, AsyncMock(return_value=[paper()]))

        path = "/api/v1/verification"
        references = [parse_line(APA, n).model_copy(update={"raw": f"{n} {APA}"}).model_dump() for n in (1, 2, 3)]
        references.append(dict(references[0], row=4))
        with TemporaryDirectory() as temp, TestClient(create_app(Path(temp) / "jobs.db"),
                base_url="http://localhost") as client, patch("paperseek_community.api_routes.verification.verify", checking):
            payload = {"references": references, "serial": True}
            started = client.post(path + "/jobs", json=payload)
            self.assertEqual(started.status_code, 202, started.text)
            payload["record_id"] = started.json()["id"]
            url = path + "/history/" + payload["record_id"]
            self.assertTrue(reached.wait(5))
            self.assertEqual(client.get(url).json()["progress"]["active"], 2)
            self.assertEqual(client.post(path + "/jobs", json=payload).status_code, 202)
            self.assertEqual(client.post(url + "/pause").status_code, 204)
            self.assertFalse(client.get(url).json()["progress"]["running"])
            self.assertEqual(client.post(path + "/jobs", json=payload).status_code, 202)
            self.assertTrue(done.wait(5))
            for _ in range(50):
                record = client.get(url).json()
                if record["progress"] is None:
                    break
                time.sleep(.05)
            self.assertIsNone(record["progress"])
            self.assertTrue(all(row["result"] for row in record["rows"][:3]))
            self.assertEqual(calls, [1, 2, 2, 3])


    def test_history_survives_restart_and_binds_results_to_the_imported_rows(self):
        history = "/api/v1/verification/history"
        check = "/api/v1/verification/check"
        reference = parse_line(APA, 1).model_dump()
        with TemporaryDirectory() as temp:
            db = Path(temp) / "verification.db"
            with TestClient(create_app(db), base_url="http://localhost") as client:
                self.assertEqual(client.post(history, json={"references": [reference, reference]}).status_code, 422)
                record = client.post(history, json={"references": [reference, dict(reference, row=2)]}).json()
                url = history + "/" + record["id"]
                payload = {"record_id": record["id"], "reference": reference}
                with (patch("paperseek_community.api_routes.verification.create_lookup", return_value=AsyncMock(return_value=[paper()])) as lookup,
                  patch("paperseek_core.verification.engine.resolve_doi", return_value=("resolved", ""))):
                    self.assertEqual(client.post(check, json=dict(payload, use_model=True)).status_code, 404)
                    self.assertEqual(client.post(check, json=dict(payload, reference=dict(reference, raw="other"))).status_code, 404)
                    lookup.assert_not_called()
                    result = client.post(check, json=payload).json()
                    self.assertEqual(result["verdict"], "verified")
                self.assertEqual(client.patch(url, json={"title": "Title 100%"}).status_code, 204)
            with TestClient(create_app(db), base_url="http://localhost") as client:
                page = client.get(history, params={"query": "title 100%"}).json()
                self.assertEqual(page["items"][0]["paper_count"], 2)
                rows = client.get(url).json()["rows"]
                self.assertEqual(rows[0]["result"], result)
                self.assertIsNone(rows[1]["result"])
                self.assertEqual(client.delete(url).status_code, 204)
                self.assertEqual(client.get(url).status_code, 404)
                self.assertEqual(client.post(check, json=payload).status_code, 404)
                self.assertEqual(client.get(history).json()["total_count"], 0)

    def test_local_model_and_keyless_sources(self):
        from paperseek_community.settings import CommunityDeploymentSettings
        module = "paperseek_community.api_routes.verification"
        settings = CommunityDeploymentSettings.from_environment().model_copy(update={
            "llm_base_url": "http://127.0.0.1:11434/v1", "llm_api_type": "openai_chat", "llm_api_key": "",
            "semantic_scholar_api_key": "",
        })
        lookup = AsyncMock(return_value=[])

        def inspect_sources(factory):
            self.assertIsNone(factory("semanticscholar"))
            self.assertIsNotNone(factory("openalex"))
            return lookup

        with TemporaryDirectory() as temp:
            app = create_app(Path(temp) / "verification.db", deployment_settings=settings)
            with TestClient(app, base_url="http://localhost") as client, patch(
                module + ".create_lookup", side_effect=inspect_sources
            ), patch(module + ".HttpLLMAdapter") as adapter:
                adapter.return_value.chat_json = AsyncMock(return_value='{"title":"Long title"}')
                ref = parse_line("Smith — Long title — 2020", 1)
                result = client.post("/api/v1/verification/check", json={"reference": ref.model_dump(), "use_model": True})
                self.assertEqual(result.json()["model"], "assisted")
                self.assertFalse(adapter.call_args.kwargs["require_api_key"])
                adapter.reset_mock()  # A citation that parsed cleanly still gets the model for wording differences.
                client.post("/api/v1/verification/check", json={"reference": parse_line(APA, 1).model_dump(), "use_model": True})
                adapter.assert_called_once()

    def test_preview_then_check(self):
        with TemporaryDirectory() as temp, TestClient(create_app(Path(temp) / "test.db"), base_url="http://localhost") as client:
            with (patch("paperseek_community.api_routes.verification.create_lookup", return_value=AsyncMock(return_value=[paper()])) as lookup,
                  patch("paperseek_core.verification.engine.resolve_doi", return_value=("resolved", ""))):
                response = client.post("/api/v1/verification/preview?format=txt", content=APA.encode())
                self.assertEqual(response.status_code, 200)
                lookup.assert_not_called()
                payload = {"reference": response.json()["references"][0]}
                result = client.post("/api/v1/verification/check", json=payload)
                self.assertEqual(result.json()["verdict"], "verified")
                self.assertNotIn("raw", result.json()["candidates"][0])
                self.assertEqual(result.json()["doi_checks"][0]["origin"], "candidate")
            self.assertEqual(client.post("/api/v1/verification/preview?format=xlsx", content=b"broken").status_code, 422)
            self.assertEqual(client.post("/api/v1/verification/preview", content=b"." * (MAX_BYTES + 1)).status_code, 413)

    def test_successful_duplicate_fills_earlier_and_later_rows(self):
        async def check(ref, *_args, **_kwargs):
            if ref.row == 1:
                raise RuntimeError("temporary failure")
            return await verify(ref, AsyncMock(return_value=[paper()]))

        refs = [parse_line(APA, n).model_dump() for n in (1, 2, 3)]
        with (TemporaryDirectory() as temp, TestClient(create_app(Path(temp) / "dup.db"),
              base_url="http://localhost") as client,
              patch("paperseek_community.api_routes.verification.verify", side_effect=check) as calls):
            started = client.post("/api/v1/verification/jobs", json={"references": refs})
            url = "/api/v1/verification/history/" + started.json()["id"]
            for _ in range(100):
                record = client.get(url).json()
                if not (record["progress"] or {}).get("running"):
                    break
                time.sleep(.02)
            self.assertIsNone(record["progress"])
            self.assertEqual(calls.await_count, 2)
            for n, row in enumerate(record["rows"], 1):
                self.assertEqual(row["result"]["reference"]["row"], n)
                self.assertEqual(row["result"]["verdict"], "verified")

            from paperseek_community.persistence.sqlite_verification import SQLiteVerificationStore
            with patch.object(SQLiteVerificationStore, "save", autospec=True) as save:
                resumed = client.post("/api/v1/verification/jobs", json={"record_id": record["id"], "references": refs})
                self.assertEqual(resumed.status_code, 202)
                for _ in range(100):
                    if not (client.get(url).json()["progress"] or {}).get("running"):
                        break
                    time.sleep(.02)
                save.assert_not_called()
                self.assertEqual(calls.await_count, 2)

    def test_duplicate_batch_row_is_not_stranded_when_primary_check_fails(self):
        import time

        async def failing(_ref, *_args, **_kwargs):
            raise RuntimeError("transient check failure")

        first = parse_line(APA, 1).model_dump()
        duplicate = dict(first, row=2)
        with TemporaryDirectory() as temp, TestClient(create_app(Path(temp) / "dup_fail.db"),
                base_url="http://localhost") as client, patch("paperseek_community.api_routes.verification.verify", failing):
            started = client.post("/api/v1/verification/jobs", json={"references": [first, duplicate]})
            self.assertEqual(started.status_code, 202)
            url = "/api/v1/verification/history/" + started.json()["id"]
            for _ in range(50):
                record = client.get(url).json()
                if record["progress"] and not record["progress"]["running"]:
                    break
                time.sleep(0.02)
            self.assertEqual(record["progress"]["failed"], [1, 2])
