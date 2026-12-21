"""Only pass a bounded, quoted subset of Lucene to DataCite."""

import re

from paperseek_core.models import ConceptGroup

# DataCite reads the query as Lucene syntax: a colon returns nothing and a stray bracket or quote is HTTP 400.
_QUERY_SYNTAX = re.compile(r'[+=&|><!(){}\[\]^"~*?:\\/]|(?<!\w)-|-(?!\w)|\b(?:AND|OR|NOT)\b')


def plain_term(value: str) -> str:
    return " ".join(_QUERY_SYNTAX.sub(" ", value).split())


def grouped_query(groups: list[ConceptGroup]) -> str:
    # Reserve one search term for each remaining concept before adding synonyms.
    clauses: list[str] = []
    remaining = 12
    for i, group in enumerate(groups[:12]):
        limit = min(4, remaining - (min(len(groups), 12) - i - 1))
        terms: dict[str, str] = {}
        for value in group.terms:
            term = plain_term(value)
            if term:
                terms.setdefault(term.casefold(), f'"{term}"')
            if len(terms) == limit:
                break
        if terms:
            clauses.append("(" + " OR ".join(terms.values()) + ")")
            remaining -= len(terms)
    return " AND ".join(clauses)


def is_grouped(value: str) -> bool:
    if not value.startswith('("') or not value.endswith('")'):
        return False
    count = 0
    for clause in value[2:-2].split('") AND ("'):
        terms = clause.split('" OR "')
        count += len(terms)
        if len(terms) > 4 or count > 12 or any(not term or plain_term(term) != term for term in terms):
            return False
    return True


def safe_query(value: str) -> str:
    value = value.strip()
    return value if is_grouped(value) else plain_term(value)
