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

__version__ = "1.1.1"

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
