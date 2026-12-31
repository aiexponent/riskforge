"""assess --answers checks the whole file before it writes anything.

A rejected answers file used to keep the answers that came before the bad one, so a
failed run could lower a score and open gate G3 (finding RF01 of the 2.1.0 independent
review). A misspelled key, an id the bank does not have and a quoted ``"false"`` were
accepted (finding RF05).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from rf_testkit import run_rf
from riskforge.engine.assess import AssessEngine
from riskforge.models.risk import RiskDimension

UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
BANK_IDS = [q["id"] for dim in RiskDimension for q in AssessEngine().load_questions(dim)]
RAISED = "HS-001"
OTHERS = [qid for qid in BANK_IDS if qid != RAISED]
POSITIONS = {"first": OTHERS[0], "middle": OTHERS[len(OTHERS) // 2], "last": OTHERS[-1]}


def _init(project: Path) -> str:
    result = run_rf(
        ["init", "-n", "Hiring", "-s", "1", "-p", "Rank applicants for human review"]
        + ["--provider", "Example", "-c", "employment", "--intended-user", "Staff"]
        + ["--input", "CV", "--output", "Rank", "--deployment-context", "HR"]
        + ["--provider-contact", "x@example.com", "--project-dir", str(project)]
    )
    assert result.returncode == 0, result.output
    sid = UUID_RE.search(result.output).group(0)
    confirmed = run_rf(["system", "classify", sid, "--confirm", "--project-dir", str(project)])
    assert confirmed.returncode == 0, confirmed.output
    return sid


def _document(raised_score: int) -> dict:
    """Every question answered: the first of each dimension yes at 3 x 3, the rest no."""
    answers: dict[str, dict] = {}
    for qid in BANK_IDS:
        if qid.endswith("-001"):
            answers[qid] = {"applies": True, "likelihood": 3, "severity": 3}
        else:
            answers[qid] = {"applies": False}
    answers[RAISED] = {"applies": True, "likelihood": raised_score, "severity": raised_score}
    return {"add_patterns": False, "answers": answers}


def _assess(project: Path, sid: str, document: object, *extra: str):
    path = project / "input.yaml"
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return run_rf(
        ["assess", sid, "-a", "Alex", "-r", "Manager", "--answers", str(path)]
        + ["--project-dir", str(project), *extra]
    )


def _stored(project: Path) -> dict[str, bytes]:
    """Every file RiskForge keeps for the project, by path."""
    root = project / ".riskforge"
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.name != "audit.lock"
    }


def _validate(project: Path, sid: str) -> int:
    return run_rf(["validate", sid, "--project-dir", str(project)]).returncode


def _seed_above_appetite(project: Path) -> str:
    sid = _init(project)
    result = _assess(project, sid, _document(5))
    assert result.returncode == 0, result.output
    assert _validate(project, sid) == 1
    return sid


@pytest.mark.parametrize("position", sorted(POSITIONS))
def test_a_rejected_file_leaves_the_register_and_gates_unchanged(
    tmp_path: Path, position: str
) -> None:
    sid = _seed_above_appetite(tmp_path)
    before = _stored(tmp_path)

    document = _document(3)  # would bring HS-001 from 25 down to 9 and open gate G3
    document["answers"][POSITIONS[position]] = {"applies": True, "likelihood": 3, "severity": 7}
    result = _assess(tmp_path, sid, document)

    assert result.returncode == 3, result.output
    assert "use a whole number from 1 to 5" in result.output
    assert "Nothing was written" in result.output
    assert _stored(tmp_path) == before
    assert _validate(tmp_path, sid) == 1


def test_a_rejected_file_creates_no_register_in_a_new_project(tmp_path: Path) -> None:
    sid = _init(tmp_path)
    document = _document(3)
    document["answers"][POSITIONS["last"]] = {"applies": True, "likelihood": 3, "severity": 7}

    result = _assess(tmp_path, sid, document)

    assert result.returncode == 3, result.output
    assert not list((tmp_path / ".riskforge" / "systems").glob("*/register.yaml"))


def test_the_corrected_file_applies_once(tmp_path: Path) -> None:
    sid = _seed_above_appetite(tmp_path)
    document = _document(3)
    document["answers"][POSITIONS["last"]] = {"applies": True, "likelihood": 3, "severity": 7}
    assert _assess(tmp_path, sid, document).returncode == 3

    document["answers"][POSITIONS["last"]] = {"applies": False}
    first = _assess(tmp_path, sid, document)
    assert first.returncode == 0, first.output
    assert "0 added, 1 updated" in " ".join(first.output.split())
    assert _validate(tmp_path, sid) == 0

    again = _assess(tmp_path, sid, document)
    assert again.returncode == 0, again.output
    assert "0 added, 0 updated" in " ".join(again.output.split())


def _rejected(tmp_path: Path, document: object, fragment: str) -> str:
    sid = _init(tmp_path)
    result = _assess(tmp_path, sid, document)
    assert result.returncode == 3, result.output
    assert "Traceback" not in result.output, result.output
    assert len(result.stderr.strip().splitlines()) == 1, result.stderr
    output = " ".join(result.output.split())
    assert fragment in output, result.output
    assert not list((tmp_path / ".riskforge" / "systems").glob("*/register.yaml"))
    return output


def test_a_misspelled_answer_key_is_rejected(tmp_path: Path) -> None:
    document = _document(3)
    document["answers"][RAISED]["applie"] = document["answers"][RAISED].pop("applies")
    output = _rejected(tmp_path, document, "Answer for HS-001 has unknown key 'applie'")
    assert "did you mean 'applies'?" in output


def test_an_id_the_bank_does_not_have_is_rejected(tmp_path: Path) -> None:
    document = _document(3)
    document["answers"]["HS-999"] = document["answers"].pop(RAISED)
    _rejected(tmp_path, document, "HS-999 is not a question id in the question bank")


def test_a_quoted_false_for_add_patterns_is_rejected(tmp_path: Path) -> None:
    document = _document(3)
    document["add_patterns"] = "false"
    _rejected(tmp_path, document, "add_patterns is 'false'; use true or false, without quotes")


def test_an_unknown_top_level_key_is_rejected(tmp_path: Path) -> None:
    document = _document(3)
    document["add_pattern"] = document.pop("add_patterns")
    output = _rejected(tmp_path, document, "unknown key 'add_pattern' at the top level")
    assert "did you mean 'add_patterns'?" in output


def test_an_answer_without_applies_is_rejected(tmp_path: Path) -> None:
    document = _document(3)
    document["answers"][RAISED] = {"likelihood": 3, "severity": 3}
    _rejected(tmp_path, document, "Answer for HS-001 has no applies")


def test_an_empty_answer_is_rejected(tmp_path: Path) -> None:
    document = _document(3)
    document["answers"][RAISED] = None
    _rejected(tmp_path, document, "Answer for HS-001 must be a mapping")


def test_every_problem_is_reported_in_one_line(tmp_path: Path) -> None:
    document = _document(3)
    document["answers"][RAISED]["severity"] = 7
    document["answers"]["HS-999"] = {"applies": False}
    output = _rejected(tmp_path, document, "The answers file has 2 problems")
    assert "HS-999 is not a question id" in output
    assert "Answer for HS-001 has severity 7" in output


def test_one_dimension_ignores_valid_answers_for_the_others(tmp_path: Path) -> None:
    sid = _init(tmp_path)
    result = _assess(tmp_path, sid, _document(3), "--dimension", "privacy")
    assert result.returncode == 0, result.output
    output = " ".join(result.output.split())
    assert "1 added" in output
    assert "outside the selected dimension(s)" in output


def test_one_dimension_still_rejects_a_bad_answer_for_another(tmp_path: Path) -> None:
    sid = _init(tmp_path)
    document = _document(3)
    document["answers"][RAISED]["severity"] = 7  # health_safety, not the dimension assessed
    result = _assess(tmp_path, sid, document, "--dimension", "privacy")
    assert result.returncode == 3, result.output
    assert not list((tmp_path / ".riskforge" / "systems").glob("*/register.yaml"))


def _raw(tmp_path: Path, text: str):
    sid = _init(tmp_path)
    path = tmp_path / "input.yaml"
    path.write_text(text, encoding="utf-8")
    result = run_rf(
        ["assess", sid, "-a", "Alex", "-r", "Manager", "--answers", str(path)]
        + ["--project-dir", str(tmp_path)]
    )
    assert result.returncode == 3, result.output
    assert "Traceback" not in result.output, result.output
    assert len(result.stderr.strip().splitlines()) == 1, result.stderr
    assert not list((tmp_path / ".riskforge" / "systems").glob("*/register.yaml"))
    return result


def test_a_line_break_in_a_key_stays_on_the_one_line(tmp_path: Path) -> None:
    forged = "HS-999\n\u2713 Non-interactive assessment complete"
    result = _raw(tmp_path, yaml.safe_dump({"answers": {forged: {"applies": False}}}))
    assert "HS-999 \u2713 Non-interactive assessment complete is not a question id" in " ".join(
        result.stderr.split()
    )


def test_a_container_is_named_by_its_kind_not_printed(tmp_path: Path) -> None:
    bomb = "a: &a [x, x, x, x, x, x, x, x, x]\nb: &b [*a, *a, *a, *a, *a, *a, *a, *a, *a]\n"
    bomb += "c: &c [*b, *b, *b, *b, *b, *b, *b, *b, *b]\nadd_patterns: [*c, *c, *c, *c, *c, *c]\n"
    result = _raw(tmp_path, bomb)
    assert "add_patterns is a list" in result.stderr
    assert len(result.stderr) < 2000


@pytest.mark.parametrize(
    "text",
    [
        "answers:\n  HS-001: { applies: yes, likelihood: " + "9" * 5000 + ", severity: 3 }\n",
        "answers:\n  HS-001: { applies: yes, likelihood: 2026-13-45, severity: 3 }\n",
    ],
    ids=["huge-number", "impossible-date"],
)
def test_a_value_yaml_cannot_build_is_refused_without_a_traceback(
    tmp_path: Path, text: str
) -> None:
    _raw(tmp_path, text)
