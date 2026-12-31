"""AssessEngine — interactive question runner and pattern matcher."""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from riskforge.models.risk import (
    QUESTION_TITLE_MAX_LENGTH,
    Likelihood,
    RiskDimension,
    RiskItem,
    Severity,
)

PATTERN_SCHEMA_VERSION = "1.1.0"


def _normalise(text: str) -> str:
    # Fold accents and case first, so "crédit" reads as "credit" and an accented
    # letter is not taken for a word break.
    decomposed = unicodedata.normalize("NFKD", text)
    folded = "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", folded).split())


def keyword_matches(keyword: str, purpose: str) -> bool:
    """True when the keyword starts a word, or a run of words, in the purpose.

    "credit" matches "Creditworthiness", "facial recognition" matches
    "facial-recognition", and "test" does not match "contest".
    """
    needle = _normalise(keyword)
    if not needle:
        return False
    return re.search(rf"(?<![a-z0-9]){re.escape(needle)}", _normalise(purpose)) is not None


# The likelihood and severity of an unknown answer when the question gives no hint.
DEFAULT_GAP_SCORE = 3


def question_risk_title(question: dict[str, Any]) -> str:
    """The title of a question's risk item: its ``risk_title``, phrased as the risk.

    A question without one, as in a bank written for an earlier release, gives its text
    cut to ``QUESTION_TITLE_MAX_LENGTH`` as before.
    """
    return question.get("risk_title") or question["text"][:QUESTION_TITLE_MAX_LENGTH]


def question_description(question: dict[str, Any]) -> str:
    """The description of a question's risk item: the full question, then its guidance.

    A question without a ``risk_title`` keeps the earlier description, its guidance alone,
    because its title already is the question.
    """
    guidance = question.get("guidance", "")
    if not question.get("risk_title"):
        return guidance or question["text"]
    label = f"Question {question['id']}" if question.get("id") else "Question"
    return f"{label}: {question['text']} {guidance}".rstrip()


DOCUMENT_KEYS = ("add_patterns", "answers")
ANSWER_KEYS = ("applies", "likelihood", "severity")
APPLIES_VALUES = ("yes", "no", "unknown", "skip")
_MISSING = object()


class AnswersError(ValueError):
    """An answers document was rejected. ``problems`` names every fault found in it."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = list(problems)


@dataclass(frozen=True)
class PlannedAnswer:
    """One question of the assessed dimensions and what its answer does.

    ``applies`` is ``yes``, ``no``, ``unknown`` or ``skip``, or ``missing`` when the
    document has no answer for the question. ``item`` is the risk item a ``yes`` or
    ``unknown`` answer records, None otherwise.
    """

    question_id: str
    applies: str
    item: RiskItem | None = None


@dataclass(frozen=True)
class AnswerPlan:
    """A checked answers document: nothing in it can be refused when it is applied.

    ``answers`` has one entry per question of the assessed dimensions, in bank order.
    ``outside_dimensions`` lists the ids the document answers that belong to a
    dimension this assessment does not cover.
    """

    add_patterns: bool
    answers: tuple[PlannedAnswer, ...]
    outside_dimensions: tuple[str, ...]


_SHOWN_LENGTH = 60


def _name(key: Any) -> str:
    """A key of the answers document as a message shows it: one line, cut when long.

    The file is the user's, but a message must not carry its line breaks or a value
    of any size onto the terminal.
    """
    text = " ".join(key.split()) if isinstance(key, str) else _value(key)
    return text if len(text) <= _SHOWN_LENGTH else f"{text[:_SHOWN_LENGTH]}..."


def _value(value: Any) -> str:
    """A value of the answers document as a message shows it; a container by its kind only."""
    if isinstance(value, dict):
        return "a mapping"
    if isinstance(value, list | tuple | set):
        return "a list"
    try:
        text = repr(value)
    except ValueError:  # an integer too long to print
        return "a very large number"
    return text if len(text) <= _SHOWN_LENGTH else f"{text[:_SHOWN_LENGTH]}..."


def _did_you_mean(word: Any, known: list[str]) -> str:
    if not isinstance(word, str) or len(word) > _SHOWN_LENGTH:
        return ""
    close = difflib.get_close_matches(word, known, n=1)
    return f" (did you mean '{close[0]}'?)" if close else ""


def _answer_problem(qid: str, answer: Any) -> str | None:
    """What is wrong with the answer to ``qid``, or None when it can be applied."""
    if not isinstance(answer, dict):
        return f"Answer for {qid} must be a mapping."
    for key in answer:
        if key not in ANSWER_KEYS:
            return (
                f"Answer for {qid} has unknown key '{_name(key)}'"
                f"{_did_you_mean(key, list(ANSWER_KEYS))}; "
                "the keys are applies, likelihood and severity."
            )
    if "applies" not in answer:
        return f"Answer for {qid} has no applies (use yes, no, unknown, or skip)."
    if _applies(answer["applies"]) is None:
        shown = answer["applies"]
        shown = f"'{_name(shown)}'" if isinstance(shown, str) else _value(shown)
        return f"Answer for {qid} has invalid applies {shown} (use yes, no, unknown, or skip)."
    if _applies(answer["applies"]) != "yes":
        return None
    if "likelihood" not in answer or "severity" not in answer:
        return f"Answer for {qid} has applies: yes but no likelihood/severity."
    for name in ("likelihood", "severity"):
        value = answer[name]
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
            shown = _value(value)
            return f"Answer for {qid} has {name} {shown}; use a whole number from 1 to 5."
    return None


def _applies(raw: Any) -> str | None:
    """``yes``, ``no``, ``unknown`` or ``skip``, or None for any other value.

    YAML reads a bare yes or no as a boolean, so True and False stand for them.
    """
    if raw is True:
        return "yes"
    if raw is False:
        return "no"
    if isinstance(raw, str) and raw.strip().lower() in APPLIES_VALUES:
        return raw.strip().lower()
    return None


class AssessEngine:
    """Loads question banks, runs questions interactively, matches patterns.

    Designed to be called by the CLI assess command. All IO is via callbacks
    so the engine remains independently testable without terminal interaction.
    """

    def __init__(self, data_dir: Path | None = None) -> None:
        """``data_dir`` holds ``question_bank/`` and ``patterns/``; None means the bundled data."""
        if data_dir is None:
            import riskforge._data as bundled

            data_dir = Path(bundled.__file__).parent
        self._question_bank_dir = data_dir / "question_bank"
        self._patterns_path = data_dir / "patterns" / "patterns.yaml"

    def load_questions(self, dimension: RiskDimension) -> list[dict[str, Any]]:
        """Load questions for a given dimension from the YAML question bank."""
        path = self._question_bank_dir / f"{dimension.value}.yaml"
        if not path.exists():
            return []
        data = yaml.safe_load(path.read_text())
        return data.get("questions", [])

    def load_all_questions(self) -> dict[str, list[dict[str, Any]]]:
        """Load all 8 dimension question banks."""
        return {dim.value: self.load_questions(dim) for dim in RiskDimension}

    def load_patterns(self) -> list[dict[str, Any]]:
        """Load risk patterns from the pattern library."""
        if not self._patterns_path.exists():
            return []
        data = yaml.safe_load(self._patterns_path.read_text(encoding="utf-8"))
        version = data.get("schema_version") if isinstance(data, dict) else None
        if version != PATTERN_SCHEMA_VERSION:
            raise ValueError(
                f"{self._patterns_path} has pattern schema_version {version!r}; "
                f"this release reads schema_version {PATTERN_SCHEMA_VERSION!r}"
            )
        return data.get("patterns", [])

    def match_patterns(self, annex_iii_category: str, purpose: str) -> list[dict[str, Any]]:
        """Patterns whose route fits this system and whose keywords appear in its purpose.

        An Annex III pattern needs the system's Annex III category. A product-route
        pattern (``high_risk_route: annex_i``) matches on keywords alone, because an
        AI system covered by Article 6(1) usually has no Annex III category.
        A pattern is skipped when any of its optional ``exclude_keywords`` appears
        in the purpose.
        """
        matched: list[dict[str, Any]] = []
        for pattern in self.load_patterns():
            triggers = pattern["triggers"]
            product_route = pattern.get("high_risk_route") == "annex_i"
            if not product_route and annex_iii_category not in triggers["annex_iii_categories"]:
                continue
            if any(keyword_matches(word, purpose) for word in triggers.get("exclude_keywords", [])):
                continue
            if any(keyword_matches(keyword, purpose) for keyword in triggers["purpose_keywords"]):
                matched.append(pattern)
        return matched

    def plan_answers(self, document: Any, dimension: RiskDimension | None = None) -> AnswerPlan:
        """Check a whole answers document and say what each answer does. Writes nothing.

        ``document`` is the parsed answers file: ``add_patterns`` (a boolean, true when
        left out) and ``answers``, a mapping of question id to ``applies`` and, for
        ``yes``, ``likelihood`` and ``severity``. Every answer is checked, including
        those for a dimension other than ``dimension``, so a document is applied whole
        or not at all. A question the document leaves out is planned as ``missing``.

        Raises
        ------
        AnswersError
            If the document has a key, a question id or a value RiskForge does not
            read. It lists every problem, in the order of the document.
        """
        if not isinstance(document, dict):
            raise AnswersError(["Answers file must be a YAML mapping."])
        problems: list[str] = []
        for key in document:
            if key not in DOCUMENT_KEYS:
                problems.append(
                    f"The answers file has unknown key '{_name(key)}' at the top level"
                    f"{_did_you_mean(key, list(DOCUMENT_KEYS))}; "
                    "the keys are add_patterns and answers."
                )
        add_patterns = document.get("add_patterns", True)
        if not isinstance(add_patterns, bool):
            problems.append(
                f"add_patterns is {_value(add_patterns)}; use true or false, without quotes."
            )
        answers = document.get("answers")
        if answers is None:
            answers = {}
        if not isinstance(answers, dict):
            problems.append("'answers' must be a mapping of question id to answer.")
            answers = {}

        bank = {
            question["id"]: (question, dim)
            for dim in RiskDimension
            for question in self.load_questions(dim)
            if question.get("id")
        }
        for qid, answer in answers.items():
            if not isinstance(qid, str) or qid not in bank:
                problems.append(
                    f"{_name(qid)} is not a question id in the question bank"
                    f"{_did_you_mean(qid, list(bank))}."
                )
                continue
            problem = _answer_problem(qid, answer)
            if problem:
                problems.append(problem)
        if problems:
            raise AnswersError(problems)

        planned: list[PlannedAnswer] = []
        for qid, (question, dim) in bank.items():
            if dimension is not None and dim != dimension:
                continue
            answer = answers.get(qid, _MISSING)
            if answer is _MISSING:
                planned.append(PlannedAnswer(qid, "missing"))
                continue
            applies = _applies(answer["applies"]) or "skip"
            item = None
            if applies == "unknown":
                item = self.knowledge_gap_item(question, dim)
            elif applies == "yes":
                item = self.question_to_risk_item(
                    question, dim, answer["likelihood"], answer["severity"]
                )
            planned.append(PlannedAnswer(qid, applies, item))
        outside = tuple(
            qid for qid in answers if dimension is not None and bank[qid][1] != dimension
        )
        return AnswerPlan(bool(add_patterns), tuple(planned), outside)

    def knowledge_gap_item(self, question: dict[str, Any], dimension: RiskDimension) -> RiskItem:
        """The risk item for a question answered ``unknown``, flagged as a knowledge gap.

        Each score is the question's default hint, or 3 when it has none.
        ``knowledge_gap_reason`` says so, so a reader can tell the score was not judged.
        """
        sources: dict[str, tuple[int, str]] = {}
        for name in ("likelihood", "severity"):
            hint = question.get(f"default_{name}_hint")
            sources[name] = (
                (int(hint), "the question's hint") if hint else (DEFAULT_GAP_SCORE, "the default")
            )
        (likelihood, l_source), (severity, s_source) = sources["likelihood"], sources["severity"]
        item = self.question_to_risk_item(
            question, dimension, likelihood, severity, answer_unknown=True
        )
        if l_source == s_source:
            basis = f"{l_source}, likelihood {likelihood} and severity {severity}"
        else:
            basis = f"likelihood {likelihood} ({l_source}) and severity {severity} ({s_source})"
        item.knowledge_gap_reason = (
            f"Answered unknown, so the provider has not judged this risk yet. It is scored at "
            f"{basis}, until it is assessed."
        )
        return item

    def question_to_risk_item(
        self,
        question: dict[str, Any],
        dimension: RiskDimension,
        likelihood: int,
        severity: int,
        answer_unknown: bool = False,
    ) -> RiskItem:
        """Convert a question + answer into a RiskItem."""
        lh = Likelihood(min(max(likelihood, 1), 5))
        sv = Severity(min(max(severity, 1), 5))
        return RiskItem(
            dimension=dimension,
            title=question_risk_title(question),
            description=question_description(question),
            source="question_bank",
            likelihood=lh,
            severity=sv,
            residual_likelihood=lh,
            residual_severity=sv,
            article_refs=question.get("article_refs", []),
            nist_rmf_ref=question.get("nist_rmf_ref", ""),
            iso42001_ref=question.get("iso42001_ref", ""),
            regulatory_status=question.get("regulatory_status", "settled"),
            knowledge_gap=answer_unknown,
            tags=[question.get("id", "")],
        )
