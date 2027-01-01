"""Exporter abstract base class."""

from __future__ import annotations

from abc import ABC, abstractmethod

from riskforge.models.risk import QUESTION_TITLE_MAX_LENGTH
from riskforge.models.rmf import RiskManagementFile

_SENTENCE_ENDS = ("?", ".", "!")


def display_label(value: object) -> str:
    """A stored name such as ``almost_certain`` or ``question_bank`` as words a reader expects.

    >>> display_label("almost_certain")
    'Almost certain'
    """
    text = str(getattr(value, "name", value)).replace("_", " ").strip()
    return text[:1].upper() + text[1:]


def display_title(title: str) -> str:
    """The title as a report shows it: a title cut at creation gets a trailing "...".

    Display only. The register and the content digest keep the stored title.
    """
    if len(title) == QUESTION_TITLE_MAX_LENGTH and not title.endswith(_SENTENCE_ENDS):
        return f"{title}..."
    return title


class ExporterUnavailableError(RuntimeError):
    """An exporter cannot run on this machine, for example for want of a system library.

    The message says what is missing and what to do. Nothing was written.
    """


class Exporter(ABC):
    """Base class for all RiskForge exporters.

    Each exporter receives a fully-populated and schema-validated
    RiskManagementFile and returns bytes for writing to disk.
    """

    @abstractmethod
    def render(self, rmf: RiskManagementFile) -> bytes:
        """Render the RMF to bytes in the target format."""
        ...
