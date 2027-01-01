"""AssessEngine.plan_answers checks a whole answers document without writing."""

from __future__ import annotations

import pytest
from riskforge.engine.assess import AnswersError, AssessEngine
from riskforge.models.risk import RiskDimension


def _problems(document: object) -> list[str]:
    with pytest.raises(AnswersError) as caught:
        AssessEngine().plan_answers(document)
    return caught.value.problems


def test_a_plan_has_one_entry_per_bank_question() -> None:
    engine = AssessEngine()
    plan = engine.plan_answers(
        {
            "answers": {
                "PR-001": {"applies": "YES", "likelihood": 4, "severity": 5},
                "HS-001": {"applies": "unknown"},
                "DI-001": {"applies": False},
                "TR-001": {"applies": "skip"},
            }
        }
    )
    by_id = {answer.question_id: answer for answer in plan.answers}
    assert len(by_id) == sum(len(engine.load_questions(dim)) for dim in RiskDimension)
    assert plan.add_patterns is True
    assert by_id["PR-001"].applies == "yes"
    assert by_id["PR-001"].item.risk_score == 20
    assert by_id["HS-001"].item.knowledge_gap is True
    assert (by_id["DI-001"].applies, by_id["DI-001"].item) == ("no", None)
    assert (by_id["TR-001"].applies, by_id["TR-001"].item) == ("skip", None)
    assert (by_id["PR-002"].applies, by_id["PR-002"].item) == ("missing", None)
    assert plan.outside_dimensions == ()


def test_a_dimension_plans_its_own_questions_and_lists_the_others() -> None:
    plan = AssessEngine().plan_answers(
        {
            "add_patterns": False,
            "answers": {"PR-001": {"applies": "no"}, "HS-001": {"applies": "no"}},
        },
        RiskDimension.privacy,
    )
    assert {answer.question_id[:2] for answer in plan.answers} == {"PR"}
    assert plan.add_patterns is False
    assert plan.outside_dimensions == ("HS-001",)


def test_an_empty_document_plans_every_question_as_missing() -> None:
    for document in ({}, {"answers": None}, {"answers": {}}):
        plan = AssessEngine().plan_answers(document)
        assert {answer.applies for answer in plan.answers} == {"missing"}


@pytest.mark.parametrize(
    ("document", "fragment"),
    [
        ([], "Answers file must be a YAML mapping."),
        ({"answers": []}, "'answers' must be a mapping of question id to answer."),
        ({"add_patterns": "false"}, "add_patterns is 'false'"),
        ({"add_patterns": 0}, "add_patterns is 0"),
        ({"answer": {}}, "unknown key 'answer' at the top level (did you mean 'answers'?)"),
        ({"answers": {"PR-999": {"applies": "no"}}}, "PR-999 is not a question id"),
        ({"answers": {7: {"applies": "no"}}}, "7 is not a question id"),
        ({"answers": {"PR-001": "yes"}}, "Answer for PR-001 must be a mapping."),
        ({"answers": {"PR-001": {}}}, "Answer for PR-001 has no applies"),
        ({"answers": {"PR-001": {"applies": "maybe"}}}, "invalid applies 'maybe'"),
        ({"answers": {"PR-001": {"applies": 1}}}, "invalid applies 1 "),
        ({"answers": {"PR-001": {"applies": [1, 2]}}}, "invalid applies a list"),
        ({"add_patterns": {"a": 1}}, "add_patterns is a mapping"),
        ({"answers": {"PR-001": {"applies": "x" * 500}}}, "x" * 60 + "...'"),
        ({"answers": {"PR-\n999": {"applies": "no"}}}, "PR- 999 is not a question id"),
        ({"answers": {"PR-001": {"applies": "yes"}}}, "applies: yes but no likelihood/severity"),
        (
            {"answers": {"PR-001": {"applies": True, "likelihood": True, "severity": 2}}},
            "has likelihood True; use a whole number from 1 to 5",
        ),
        (
            {"answers": {"PR-001": {"applies": True, "likelihood": 2, "severity": "3"}}},
            "has severity '3'; use a whole number from 1 to 5",
        ),
        (
            {"answers": {"PR-001": {"applies": "no", "note": "x"}}},
            "Answer for PR-001 has unknown key 'note'",
        ),
    ],
)
def test_a_document_riskforge_cannot_read_is_refused(document: object, fragment: str) -> None:
    problems = _problems(document)
    assert len(problems) == 1
    assert fragment in problems[0]


def test_every_problem_is_listed_in_document_order() -> None:
    problems = _problems(
        {
            "add_patterns": "no",
            "answers": {
                "PR-001": {"applies": "yes", "likelihood": 9, "severity": 1},
                "XX-001": {"applies": "no"},
                "HS-001": {"aplies": "no"},
            },
        }
    )
    assert [problem.split()[0] for problem in problems] == [
        "add_patterns",
        "Answer",
        "XX-001",
        "Answer",
    ]
    assert "did you mean 'applies'?" in problems[3]
