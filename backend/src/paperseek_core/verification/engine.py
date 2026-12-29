from __future__ import annotations

import asyncio
from datetime import date
import re
from typing import Literal

from paperseek_core.models import CoreModel
from paperseek_core.ports import LLMPort
from paperseek_core.sources.contracts import SourceError, SourceFailureKind
from .lookup import FieldName, Lookup, MissingKey
from .match import CJK, Evidence, ambiguous, combine_doi, compare, distinctive, normalized, ModelReview, ModelStatus, strong_match
from .web import DoiResolution, PageCache, WebEvidence, batch_pages, journal_url, resolve_doi
from .parse import ARXIV, DOI, Reference, assist, doi_value

VERIFICATION_BUDGET = 35.0
MODEL_BUDGET = 15.0
LOOKUP_TIMEOUT = 10.0
SOURCE_TIMEOUTS = {"nssd": 15.0, "datacite": 20.0}
Verdict = Literal["verified", "identifier_only", "metadata_mismatch", "identifier_conflict",
                  "suspected_not_found", "inconclusive", "parse_failed"]


class Check(CoreModel):
    source: str
    via: FieldName
    status: Literal["found", "no_match", "unavailable", "no_key", "invalid", "partial", "budget_exhausted"]
    count: int


class WebSelection(CoreModel):
    mode: Literal["community", "paperseek", "byok"]
    connection: str
    provider: str
    model: str
    scope: Literal["academic", "all"]
    endpoint_hash: str


class VerificationResult(CoreModel):
    reference: Reference
    verdict: Verdict
    checks: list[Check]
    candidates: list[Evidence]
    issues: list[str]
    model: ModelStatus
    parsing_model: ModelStatus
    wording_model: ModelStatus
    doi_checks: list[DoiResolution] = []
    web: WebEvidence | None = None
    web_selection: WebSelection | None = None
    batch_credits: int = 0


CS_CONFERENCE_VENUES = re.compile(
    r"\b(icml|pmlr|neurips|nips|iclr|cvpr|iccv|eccv|emnlp|naacl|acl|coling|aaai|ijcai|sigkdd|kdd|sigir)\b"
    r"|neural inf(?:ormation|\.)?\s*process(?:ing|\.)?\s*syst"
    r"|international conference on (?:machine learning|learning representations)"
    r"|computer vision and pattern recognition",
    re.I,
)


def title_sources(ref: Reference) -> tuple[str, ...]:
    if CJK.search(ref.title):
        return "nssd", "wanfang", "openalex"
    if re.search(r"dataset|software|data set|\[(DS|DB|CP)", ref.kind, re.I):
        return "datacite", "openalex", "crossref"
    if ref.arxiv or re.search(r"\b(arxiv|preprint)\b", ref.venue, re.I):
        return "arxiv", "crossref", "semanticscholar"
    if CS_CONFERENCE_VENUES.search(ref.venue):
        return "arxiv", "crossref", "openalex", "semanticscholar"
    if ref.pmid or re.search(r"\b(medical|medicine|clinical|lancet|jama|bmj|oncology|cancer)\b", ref.venue, re.I):
        return "pubmed", "crossref", "openalex"
    return "crossref", "openalex", "semanticscholar"


def _can_report_miss(ref: Reference, checks: list[Check], candidates: list[Evidence]) -> bool:
    return bool(
        not (ref.doi or ref.arxiv or ref.pmid or ref.uncertain)
        and ref.authors and ref.venue and distinctive(ref.title) and len(ref.title) <= 450
        and ref.year.isdecimal() and 1980 <= int(ref.year) < date.today().year
        and ref.kind.lower() in {"", "[j]", "[j/ol]", "[c]", "article", "inproceedings", "jour", "conf"}
        and (ref.kind or ref.volume or ref.issue or ref.pages or re.search(r"journal|proceedings|学报|期刊", ref.venue, re.I))
        and not re.search(r"press|publisher|university|thesis|dissertation|report|出版社", ref.venue, re.I)
        and len({check.source for check in checks if check.status == "no_match"}) >= 2
        and all(check.status == "no_match" or (check.source == "semanticscholar" and check.status == "no_key")
                for check in checks)
        and all(item.similarity < 0.65 and "authors" not in item.matches for item in candidates)
    )


async def verify(ref: Reference, lookup: Lookup, *, use_model: bool = False, llm: LLMPort | None = None,
                 doi_client=None, publisher_client=None) -> VerificationResult:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + VERIFICATION_BUDGET
    review = ModelReview(use_model, llm, MODEL_BUDGET, deadline - LOOKUP_TIMEOUT)
    parsing: ModelStatus = "off"
    if use_model and ref.uncertain and ref.style not in {"identifier", "structured"}:
        if llm:
            ref = await review.ask(lambda model: assist(ref, model)) or ref
            parsing = "fallback" if ref.uncertain else "assisted"
        else:
            parsing = "unavailable"

    pages = batch_pages.get() or PageCache()
    problems = set()
    doi_checks: list[DoiResolution] = []
    checks: list[Check] = []
    identifiers: list[Evidence] = []
    candidates: list[Evidence] = []
    issues: list[str] = []
    unresolved: list[FieldName] = []
    pending: set[FieldName] = set()

    def rank(item: Evidence) -> tuple[bool, int, float, int]:
        return strong_match(item), len(pending.intersection(item.matches)), item.similarity, len(item.matches)

    def by_doi(records: list[Evidence]) -> list[Evidence]:
        groups: dict[str, list[Evidence]] = {}
        separate = []
        for item in sorted(records, key=rank, reverse=True):
            if DOI.fullmatch(item.doi):
                groups.setdefault(item.doi, []).append(item)
            else:
                separate.append(item)
        return separate + [combine_doi(group, ref) for group in groups.values()]

    def finish(verdict: Verdict, *reasons: str) -> VerificationResult:
        # Paper indexes alone cannot establish the cited edition.
        if ref.is_book and verdict in {"verified", "suspected_not_found", "inconclusive"}:
            verdict = "inconclusive"
            issues.append("book_edition_unconfirmed")
        ranked = sorted(candidates, key=rank, reverse=True)
        shown = identifiers + ranked[:3]
        if verdict in {"verified", "metadata_mismatch"}:
            shown = identifiers + ranked[:1]
            if any("last_page" in item.missing for item in shown):
                issues.append("last_page_unconfirmed")
        model: ModelStatus = review.status if review.status != "off" else parsing
        if parsing == "assisted" or review.status == "assisted":
            model = "assisted"
        if verdict in {"inconclusive", "suspected_not_found"} and problems:
            verdict = "inconclusive"
            issues.extend(sorted(problems))
            reasons = tuple(reason for reason in reasons if reason not in {"incomplete", "no_evidence"})
        if verdict == "inconclusive" and any("authors" in item.missing for item in identifiers + ranked[:1]):
            issues.append("authors_unconfirmed")
        if any(item.assisted for item in shown):
            issues.append("model_matched")
        return VerificationResult(reference=ref, verdict=verdict, checks=checks, model=model, doi_checks=doi_checks,
                                  parsing_model=parsing, wording_model=review.status,
                                  issues=list(dict.fromkeys([*issues, *reasons])), candidates=shown)

    async def search(source: str, via: FieldName, query: str) -> list[Evidence]:
        if loop.time() >= deadline:
            checks.append(Check(source=source, via=via, status="budget_exhausted", count=0))
            return []
        try:
            async with asyncio.timeout_at(min(deadline, loop.time() + SOURCE_TIMEOUTS.get(source, LOOKUP_TIMEOUT))):
                hits = await lookup(source, via, query)
                comparisons = [compare(ref, hit, source, via) for hit in hits]
        except MissingKey:
            checks.append(Check(source=source, via=via, status="no_key", count=0))
            return []
        except Exception as exc:
            if isinstance(exc, TimeoutError) or isinstance(exc, SourceError) and exc.failure_kind in {
                SourceFailureKind.CONNECT_TIMEOUT, SourceFailureKind.FIRST_BYTE_TIMEOUT,
                SourceFailureKind.READ_IDLE_TIMEOUT, SourceFailureKind.STEP_DEADLINE,
            }:
                problems.add("nssd_timeout" if source == "nssd" else "source_timeout")
            checks.append(Check(source=source, via=via, count=0,
                                status="budget_exhausted" if loop.time() >= deadline else "unavailable"))
            return []
        evidence = [await review.reconcile(ref, item) for item in comparisons]
        if via == "title":
            status = "found" if any(strong_match(item) for item in evidence) else "no_match"
            if any(not item.title or item.similarity >= 0.65 for item in evidence) and status != "found":
                status = "partial"
        else:
            status = "found" if evidence else "no_match"
        checks.append(Check(source=source, via=via, status=status, count=len(evidence)))
        return evidence

    async def publisher(token: str, origin, existing: Evidence | None) -> Evidence | None:
        status, obtained = "unavailable", None
        try:
            async with asyncio.timeout_at(min(deadline, loop.time() + 7)):
                status, url = await resolve_doi(doi_client, token)
                if (existing and not existing.differences and not existing.missing
                        and (existing.has_issue_year or not (ref.volume or ref.issue or ref.pages))):
                    return None
                # Some Chinese journals publish canonical DOI pages even when doi.org returns 404.
                url = journal_url(token) or url
                if not url:
                    return None
                obtained = False
                record = await pages.read(publisher_client or doi_client, url, ref, existing, lookup, problems)
                if not record or not record.identifiers or doi_value(record.identifiers.doi) != token:
                    return None
                obtained = True
                via = "doi" if origin == "citation" else "title"
                compared = compare(ref, record, "publisher", via)
                return await review.reconcile(ref, compared)
        except TimeoutError:
            problems.add("publisher_timeout")
            return None
        except ValueError:
            return None
        finally:
            doi_checks.append(DoiResolution(doi=token, origin=origin, status=status, publisher=obtained))

    targets = (
        ("doi", ref.doi, ("datacite", "crossref") if ref.doi.lower().startswith("10.48550/") else ("crossref", "datacite"), DOI),
        ("arxiv", ref.arxiv, ("arxiv",), ARXIV),
        ("pmid", ref.pmid, ("pubmed",), re.compile(r"[1-9]\d{0,8}")),
    )
    for field, value, sources, pattern in targets:
        if not value:
            continue
        token = doi_value(value) if field == "doi" else value.lower()
        if not pattern.fullmatch(token) or any(part in {".", ".."} for part in token.split("/")):
            issues.append("invalid_" + field)
            unresolved.append(field)
            checks.append(Check(source=sources[0], via=field, status="invalid", count=0))
            continue
        for source in sources:
            if results := await search(source, field, token):
                identifiers.append(results[0])
                break
        else:
            unresolved.append(field)
            pending.add(field)
            issues.append("unresolved_" + field)

    if len({item.doi for item in identifiers if item.doi}) > 1 or any(
            {"doi", "pmid", "arxiv"}.intersection(item.differences) for item in identifiers):
        return finish("identifier_conflict", "different_records")

    if doi_client is not None and ref.pmid and not ref.doi and not ref.uncertain:
        for i, item in enumerate(identifiers):
            if (item.via != "pmid" or not DOI.fullmatch(item.doi) or not strong_match(item)
                    or {".", ".."}.intersection(item.doi.split("/"))):
                continue
            related = [item]
            for registry in ("crossref", "datacite"):
                hits = await search(registry, "doi", item.doi)
                if hits and hits[0].doi == item.doi and strong_match(hits[0]):
                    related.append(hits[0])
                    break
            page = await publisher(item.doi, "candidate", combine_doi(related, ref))
            if page and strong_match(page):
                related.append(page)
            identifiers[i] = combine_doi(related, ref)

    if doi_client is not None and ref.doi and "invalid_doi" not in issues:
        token = doi_value(ref.doi)
        existing = next((item for item in identifiers if item.doi == token), None)
        page = await publisher(token, "citation", existing)
        if page and not existing and "doi" in pending:
            identifiers.append(page)
            unresolved.remove("doi")
            pending.remove("doi")
            issues.remove("unresolved_doi")
        elif page and existing and strong_match(page) and strong_match(existing):
            identifiers[identifiers.index(existing)] = combine_doi([existing, page], ref)

    has_title = len(normalized(ref.title)) >= 2
    if not has_title and not identifiers:
        return finish("inconclusive" if unresolved else "parse_failed", "insufficient_fields")
    if identifiers and not has_title:
        if len({normalized(item.title) for item in identifiers if item.title}) > 1:
            return finish("inconclusive", "different_records")
        return finish("inconclusive" if unresolved else "identifier_only", "identifier_only")

    # An uncertain parse may have put the fields in the wrong places, so it cannot show a conflict.
    conflict = not ref.uncertain and any(
        item.title and item.similarity < 0.55 and (distinctive(ref.title) or ref.authors and ref.year)
        and bool(CJK.search(ref.title)) == bool(CJK.search(item.title))
        and "authors" not in item.matches
        for item in identifiers
    )
    if conflict:
        issues.append("different_records")
    elif identifiers and all(strong_match(item) for item in identifiers) and not unresolved:
        for index, item in enumerate(identifiers):
            if "last_page" not in item.missing or not DOI.fullmatch(item.doi):
                continue
            group = [item]
            for source in title_sources(ref):
                if source == item.source:
                    continue
                found = await search(source, "title", ref.title)
                group.extend(hit for hit in found if hit.doi == item.doi)
                identifiers[index] = combine_doi(group, ref)
                if "last_page" not in identifiers[index].missing:
                    break
        if any(item.differences for item in identifiers):
            return finish("metadata_mismatch", "fields_differ")
        if any("authors" in item.missing or "year" in item.missing for item in identifiers):
            return finish("inconclusive", "missing_metadata")
        return finish("verified")

    if has_title:
        hits: list[Evidence] = []
        tried_doi = ""
        for source in title_sources(ref):
            hits.extend(await search(source, "title", ref.title))
            candidates = by_doi(hits)
            strong = [item for item in candidates if strong_match(item)]
            if strong and not ambiguous(strong):
                best = max(strong, key=rank)
                # A failed title lookup may leave only an index year or incomplete pages.
                needs_year = ("year" in best.differences and not best.has_issue_year
                              and (ref.volume or ref.issue or ref.pages))
                needs_pages = {"pages", "last_page"}.intersection(best.missing)
                if ((needs_year or needs_pages) and not tried_doi and not ref.doi and not conflict
                        and DOI.fullmatch(best.doi) and not {".", ".."}.intersection(best.doi.split("/"))
                        and any(check.source == "crossref" for check in checks)
                        and not any(hit.source == "crossref" and hit.doi == best.doi for hit in hits)):
                    tried_doi = best.doi
                    extra = await search("crossref", "doi", best.doi)
                    if extra and extra[0].doi == best.doi:
                        # The user supplied a title. Keep the stricter title matching threshold.
                        hits.append(extra[0].model_copy(update={"via": "title"}))
                        candidates = by_doi(hits)
                        best = next(item for item in candidates if item.doi == best.doi)
                        if not strong_match(best):
                            continue
                # A later index listing only the online year must not erase a known issue date.
                online_only_difference = best.differences == ["year"] and ref.year == best.online_year
                if (pending.issubset(best.matches) and (not best.differences or online_only_difference)
                        and not {"authors", "year", "last_page"}.intersection(best.missing)):
                    break
        strong = [item for item in candidates if strong_match(item)]
        if doi_client is not None and not ref.uncertain and strong and not ambiguous(strong):
            best = max(strong, key=rank)
            token = best.doi
            if (token and token != doi_value(ref.doi) and DOI.fullmatch(token)
                    and not {".", ".."}.intersection(token.split("/"))):
                extra = []
                # Reuse any same-DOI registry hit, including an earlier exact lookup for dates or pages.
                if not any(hit.doi == token and hit.source in {"crossref", "datacite"} for hit in hits):
                    for name in ("crossref", "datacite"):
                        if name == "crossref" and tried_doi == token:
                            continue
                        found = await search(name, "doi", token)
                        if found and found[0].doi == token:
                            extra.append(found[0].model_copy(update={"via": "title"}))
                            break
                page = await publisher(token, "candidate", combine_doi([best, *extra], ref))
                if page and strong_match(page):
                    extra.append(page)
                if extra:
                    candidates = by_doi(hits + extra)
    if conflict:
        return finish("identifier_conflict")
    strong = [item for item in candidates if strong_match(item)]
    if ambiguous(strong):
        return finish("inconclusive", "ambiguous")
    if strong:
        if identifiers and not all(strong_match(item) for item in identifiers):
            return finish("inconclusive", "different_records")
        best = max(strong, key=rank)
        # Chinese DOIs and others outside Crossref and DataCite are confirmed by the matching record that carries them.
        confirmed = pending.intersection(best.matches)
        unresolved = [field for field in unresolved if field not in confirmed]
        issues[:] = [issue for issue in issues if issue.removeprefix("unresolved_") not in confirmed]
        unavailable = any(check.status in {"unavailable", "budget_exhausted"} and check.via in unresolved
                          for check in checks)
        if unresolved and (unavailable or not set(unresolved).intersection(best.differences)):
            return finish("inconclusive", "incomplete")
        if best.differences:
            return finish("metadata_mismatch", "fields_differ")
        if {"authors", "year"} & set(best.missing):
            return finish("inconclusive", "missing_metadata")
        return finish("verified")
    if _can_report_miss(ref, checks, candidates):
        return finish("suspected_not_found", "no_evidence")
    if any(check.status in {"no_key", "unavailable", "budget_exhausted"} for check in checks):
        return finish("inconclusive", "incomplete")
    return finish("inconclusive", "ambiguous" if any(item.similarity >= 0.65 for item in candidates) else "insufficient_fields")
