"""Research workflows, scholarly sources, and shared paper models."""

from paperseek_core.models import (
    PaperAuthor,
    PaperCitation,
    PaperIdentifiers,
    PaperKeywords,
    PaperLinks,
    PaperNames,
    PaperRecord,
    PaperSource,
)

__version__ = "1.2.0rc1"

__all__ = [
    "PaperAuthor",
    "PaperCitation",
    "PaperIdentifiers",
    "PaperKeywords",
    "PaperLinks",
    "PaperNames",
    "PaperRecord",
    "PaperSource",
    "__version__",
]
