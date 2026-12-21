from __future__ import annotations

import asyncio
from datetime import date
import re
from typing import Literal

from paperseek_core.models import CoreModel
from paperseek_core.ports import LLMPort
from .lookup import FieldName, Lookup, MissingKey
from .match import CJK, Evidence, ambiguous, compare, distinctive, normalized, same_wording, strong_match
from .parse import ARXIV, DOI, Reference, assist, doi_value

Verdict = Literal["verified", "identifier_only", "metadata_mismatch", "identifier_conflict",
                  "suspected_not_found", "inconclusive", "parse_failed"]


class Check(CoreModel):
    source: str
    via: FieldName
    status: Literal["found", "no_match", "unavailable", "no_key", "invalid", "partial"]
    count: int


class VerificationResult(CoreModel):
    reference: Reference
    verdict: Verdict
    checks: list[Check]
    candidates: list[Evidence]
    issues: list[str]
    model: Literal["off", "unavailable", "assisted", "fallback"]


def title_sources(ref: Reference) -> tuple[str, ...]:
    if CJK.search(ref.title):
        return "nssd", "wanfang", "openalex"
    if re.search(r"dataset|software|data set|\[(DS|DB|CP)", ref.kind, re.I):
        return "datacite", "openalex", "crossref"
    if ref.arxiv or re.search(r"\b(arxiv|preprint|icml|neurips|iclr|cvpr|emnlp|acl)\b", ref.venue, re.I):
        return "arxiv", "crossref", "semanticscholar"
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


async def verify(ref: Reference, lookup: Lookup, *, use_model: bool = False, llm: LLMPort | None = None) -> VerificationResult:
    model = "off"
    if use_model and ref.uncertain and ref.style not in {"identifier", "structured"}:
        model = "unavailable"
        if llm:
            ref = await assist(ref, llm)
            model = "fallback" if ref.uncertain else "assisted"

    checks: list[Check] = []
    identifiers: list[Evidence] = []
    candidates: list[Evidence] = []
    issues: list[str] = []
    unresolved: list[FieldName] = []
    deadline = asyncio.get_running_loop().time() + 35

    def finish(verdict: Verdict, *reasons: str) -> VerificationResult:
        ranked = sorted(candidates, key=lambda item: (strong_match(item), item.similarity, len(item.matches)), reverse=True)
        if verdict == "inconclusive" and any("authors" in item.missing for item in identifiers + ranked[:1]):
            issues.append("authors_unconfirmed")
        if any(item.assisted for item in identifiers + ranked[:3]):
            issues.append("model_matched")
        return VerificationResult(reference=ref, verdict=verdict, checks=checks, model=model,
                                  issues=list(dict.fromkeys([*issues, *reasons])), candidates=identifiers + ranked[:3])

    wording: dict[tuple[str, str], bool] = {}

    async def reconcile(item: Evidence, listed: bool) -> Evidence:
        # The model only settles how authors or a venue are written, and only for a record whose title already agrees.
        asked = {name: (getattr(ref, name), getattr(item, name)) for name in ("authors", "venue")
                 if name in item.differences and (name == "venue" or listed)}
        if not (use_model and llm and asked) or "title" not in item.matches and item.similarity < 0.9:
            return item
        new = {name: pair for name, pair in asked.items() if (name, pair[1]) not in wording}
        if new and len(wording) < 4 and asyncio.get_running_loop().time() < deadline:
            same = await same_wording(new, llm)
            wording.update({(name, pair[1]): name in same for name, pair in new.items()})
        agreed = [name for name, pair in asked.items() if wording.get((name, pair[1]))]
        return item.model_copy(update={
            "matches": [*item.matches, *agreed], "assisted": agreed,
            "differences": [name for name in item.differences if name not in agreed],
        })

    async def search(source: str, via: FieldName, query: str) -> list[Evidence]:
        try:
            async with asyncio.timeout_at(min(deadline, asyncio.get_running_loop().time() + 10)):
                hits = await lookup(source, via, query)
                evidence = [compare(ref, hit, source, via) for hit in hits]
        except MissingKey:
            checks.append(Check(source=source, via=via, status="no_key", count=0))
            return []
        except Exception:
            checks.append(Check(source=source, via=via, status="unavailable", count=0))
            return []
        # Evidence shows at most 15 authors, so a longer list cannot be put to the model.
        evidence = [await reconcile(item, bool(hit.names) and len(hit.names.authors) <= 15)
                    for item, hit in zip(evidence, hits, strict=True)]
        if via == "title":
            status = "found" if any(strong_match(item) for item in evidence) else "no_match"
            if any(not item.title or item.similarity >= 0.65 for item in evidence) and status != "found":
                status = "partial"
        else:
            status = "found" if evidence else "no_match"
        checks.append(Check(source=source, via=via, status=status, count=len(evidence)))
        return evidence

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
            issues.append("unresolved_" + field)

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
        confirmed_ids = {item.via for item in identifiers}
        if any(set(item.differences) - confirmed_ids for item in identifiers):
            return finish("metadata_mismatch", "fields_differ")
        if any("authors" in item.missing or "year" in item.missing for item in identifiers):
            return finish("inconclusive", "missing_metadata")
        return finish("verified")

    if has_title:
        for source in title_sources(ref):
            found = await search(source, "title", ref.title)
            candidates.extend(found)
            strong = [item for item in candidates if strong_match(item)]
            if strong and not ambiguous(strong) and not strong[0].differences:
                break
    if conflict:
        return finish("identifier_conflict")
    strong = [item for item in candidates if strong_match(item)]
    if ambiguous(strong):
        return finish("inconclusive", "ambiguous")
    if strong:
        if identifiers and not all(strong_match(item) for item in identifiers):
            return finish("inconclusive", "different_records")
        best = max(strong, key=lambda item: (item.similarity, len(item.matches)))
        # Chinese DOIs and others outside Crossref and DataCite are confirmed by the matching record that carries them.
        confirmed = {field for field in unresolved if field in best.matches}
        unresolved = [field for field in unresolved if field not in confirmed]
        issues[:] = [issue for issue in issues if issue.removeprefix("unresolved_") not in confirmed]
        if unresolved and any(check.status == "unavailable" and check.via in unresolved for check in checks):
            return finish("inconclusive", "incomplete")
        if best.differences or unresolved:
            return finish("metadata_mismatch", "fields_differ")
        if {"authors", "year"} & set(best.missing):
            return finish("inconclusive", "missing_metadata")
        return finish("verified")
    if _can_report_miss(ref, checks, candidates):
        return finish("suspected_not_found", "no_evidence")
    if any(check.status in {"no_key", "unavailable"} for check in checks):
        return finish("inconclusive", "incomplete")
    return finish("inconclusive", "ambiguous" if any(item.similarity >= 0.65 for item in candidates) else "insufficient_fields")
