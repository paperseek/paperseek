from __future__ import annotations

import re
from html import unescape
from typing import Any
from urllib.parse import quote

from paperseek_core.models import (
    PaperAuthor, PaperCitation, PaperIdentifiers, PaperKeywords, PaperLinks,
    PaperNames, PaperRecord, PaperSource,
)
from paperseek_core.sources.contracts import (
    SourceCapabilities, SourceError, SourceSearchMetadata, SourceSearchRequest, SourceSearchResult,
)
from paperseek_core.sources.http import AsyncHttpTransport
from paperseek_core.sources.normalization import normalize_doi


# DataCite reads the query as Lucene syntax: a colon returns nothing and a stray bracket or quote is HTTP 400.
_QUERY_SYNTAX = re.compile(r'[+=&|><!(){}\[\]^"~*?:\\/]|(?<!\w)-|-(?!\w)|\b(?:AND|OR|NOT)\b')


def _text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", value)).split())


def _entries(value: Any) -> list[dict[str, Any]]:
    return [entry for entry in value if isinstance(entry, dict)] if isinstance(value, list) else []


def _number(value: Any) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return 0


class DataCiteSource:
    name = "datacite"
    BASE_URL = "https://api.datacite.org/dois"
    SORTS = {"relevance": "relevance", "impact": "-citation-count", "recent": "-published"}

    def __init__(self, *, transport: AsyncHttpTransport, email: str = "") -> None:
        self.transport = transport
        self.email = email.strip()
        self.capabilities = SourceCapabilities(
            source=self.name, lanes=tuple(self.SORTS), max_page_size=100,
            metadata_fields=("title", "names", "source", "identifiers", "abstract", "keywords", "citations"),
            supports_abstracts=True, supports_citations=True, api_key="not_required",
            backoff_policy="3 attempts for transport, 429, and transient 5xx responses",
        )
        self.last_response_info: dict[str, Any] = {}

    async def search(self, request: SourceSearchRequest) -> SourceSearchResult:
        query = " ".join(_QUERY_SYNTAX.sub(" ", request.query).split())
        if not query:
            raise SourceError(self.name, "DataCite search query is empty.")
        limit = max(1, min(request.limit, self.capabilities.max_page_size))
        page = max(1, request.page)
        agent = "paperseek/1.0"
        if self.email.isascii() and re.fullmatch(r"[^\s@()]+@[^\s@()]+", self.email):
            agent += f" (mailto:{self.email})"
        response, self.last_response_info = await self.transport.request(
            self.name, "GET", self.BASE_URL, query=query,
            params={"query": query, "page[size]": limit, "page[number]": page,
                    "sort": self.SORTS.get(request.lane, "relevance")},
            headers={"Accept": "application/vnd.api+json", "User-Agent": agent},
        )
        if response.status_code >= 400:
            raise SourceError(self.name, f"DataCite returned HTTP {response.status_code}.",
                              status=response.status_code, query=query,
                              retry_details=response.extensions.get("paperseek_retry"))
        try:
            payload = response.json()
        except ValueError as exc:
            raise SourceError(self.name, "DataCite returned a non-JSON response.", query=query) from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            raise SourceError(self.name, "DataCite returned an invalid search payload.", query=query)
        meta = payload.get("meta")
        if not isinstance(meta, dict) or not isinstance(meta.get("total"), int) or meta["total"] < 0:
            raise SourceError(self.name, "DataCite returned an invalid result count.", query=query)
        hits = [record for item in _entries(payload["data"]) if (record := self._to_record(item))]
        return SourceSearchResult(
            metadata=SourceSearchMetadata(total=meta["total"], page=page, limit=limit, raw_count=len(payload["data"])),
            hits=hits,
        )

    @classmethod
    def _to_record(cls, item: dict[str, Any]) -> PaperRecord | None:
        attrs = item.get("attributes")
        if not isinstance(attrs, dict):
            return None
        doi = normalize_doi(attrs.get("doi") or item.get("id") or "")
        if not doi:
            return None
        titles = _entries(attrs.get("titles"))
        title = next((_text(entry.get("title")) for entry in titles if not entry.get("titleType")), "")
        if not title and titles:
            title = _text(titles[0].get("title"))
        authors = []
        for creator in _entries(attrs.get("creators")):
            name = " ".join(filter(None, (_text(creator.get("givenName")), _text(creator.get("familyName")))))
            name = name or _text(creator.get("name"))
            if name:
                authors.append(PaperAuthor(display_name=name, wos_standard=name))
        descriptions = _entries(attrs.get("descriptions"))
        abstract = next((_text(entry.get("description")) for entry in descriptions
                         if entry.get("descriptionType") == "Abstract"), "")
        keywords = [_text(entry.get("subject")) for entry in _entries(attrs.get("subjects"))]
        types = attrs.get("types")
        kind = _text(types.get("resourceTypeGeneral")) if isinstance(types, dict) else ""
        container = attrs.get("container")
        venue = _text(container.get("title")) if isinstance(container, dict) else ""
        count = _number(attrs.get("citationCount"))
        link = "https://doi.org/" + quote(doi, safe="/")
        landing = attrs.get("url")
        if not isinstance(landing, str) or not landing.startswith(("https://", "http://")):
            landing = link
        return PaperRecord(
            uid=f"DOI:{doi}", title=title or doi, provider=cls.name, raw=attrs,
            types=[kind] if kind else [], source_types=[kind] if kind else [],
            source=PaperSource(source_title=venue or _text(attrs.get("publisher")),
                               publish_year=_number(attrs.get("publicationYear")) or None),
            names=PaperNames(authors=authors), identifiers=PaperIdentifiers(doi=doi),
            links=PaperLinks(record=link, landing_page=landing),
            citations=[PaperCitation(db="DataCite", count=count)] if count else [],
            keywords=PaperKeywords(author_keywords=list(filter(None, keywords))), abstract=abstract,
        )
