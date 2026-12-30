from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from typing import Literal
from urllib.parse import quote

import httpx

from paperseek_core.models import PaperRecord
from paperseek_core.ports import SourcePort
from paperseek_core.sources.contracts import SourceSearchRequest
from paperseek_core.sources.crossref import CrossrefSource
from paperseek_core.sources.datacite import DataCiteSource
from paperseek_core.sources.nssd import NssdSource
from paperseek_core.sources.pubmed import PubMedSource

from .parse import doi_value

FieldName = Literal["doi", "arxiv", "pmid", "title"]
Lookup = Callable[[str, FieldName, str], Awaitable[list[PaperRecord]]]


class MissingKey(Exception):
    pass


async def _doi(source: CrossrefSource | DataCiteSource, value: str) -> list[PaperRecord]:
    crossref = isinstance(source, CrossrefSource)
    response, _ = await source.transport.request(
        source.name, "GET", f"{source.BASE_URL}/{quote(value, safe='/')}",
        headers={"Accept": "application/json" if crossref else "application/vnd.api+json",
                 "User-Agent": source._user_agent()},
        params={"mailto": source.email} if crossref and source.email else None,
        timeout=10 if crossref else httpx.Timeout(18, connect=4), query=value,
    )
    if response.status_code == 404:
        return []
    response.raise_for_status()
    data = response.json()["message" if crossref else "data"]
    record = source._to_record(data)
    if not record or not record.identifiers or doi_value(record.identifiers.doi) != value:
        raise ValueError("Unexpected DOI response")
    return [record]


async def _pmid(source: PubMedSource, value: str) -> list[PaperRecord]:
    payload = await source._get_json(source.SUMMARY_URL, {"db": "pubmed", "retmode": "json", "id": value}, value)
    result = payload["result"]
    if result.get("uids") == []:
        return []
    item = result[value]
    if item.get("error"):  # PubMed answers an unknown PMID with a per-record error, not an empty list.
        return []
    if str(item["uid"]) != value or not item.get("title"):
        raise ValueError("Invalid PubMed response")
    return [source._to_record(value, item, "")]


def create_lookup(factory: Callable[[str], SourcePort | None]) -> Lookup:
    async def lookup(name: str, field: FieldName, value: str) -> list[PaperRecord]:
        source = factory(name)
        if source is None:
            raise MissingKey(name)
        if field == "doi" and isinstance(source, (CrossrefSource, DataCiteSource)):
            return await _doi(source, value)
        if field == "pmid" and isinstance(source, PubMedSource):
            return await _pmid(source, value)
        query = value[:450]
        if field == "arxiv":
            query = f"id:{value}"
        elif name == "arxiv":
            query = 'ti:"' + re.sub(r'["\\]', ' ', query) + '"'
        request = SourceSearchRequest(query=query, limit=5)
        if isinstance(source, CrossrefSource):
            result = await source.search(request, include_issue_dates=True)
        elif isinstance(source, DataCiteSource):
            result = await source.search(request, verification=True)
        elif isinstance(source, NssdSource) and field == "title":
            result = await source.search(request, title_only=True)
        else:
            result = await source.search(request)
        if result.warnings and not result.hits or result.metadata.total and not result.hits:
            raise ValueError("Incomplete search")
        if field == "arxiv":
            for record in result.hits:
                found = record.identifiers.arxiv.lower() if record.identifiers else ""
                if value not in (found, re.sub(r"v\d+$", "", found)):
                    raise ValueError("Unexpected arXiv record or version")
        return result.hits[:5]
    return lookup
