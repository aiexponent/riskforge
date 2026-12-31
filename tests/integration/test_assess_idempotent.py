"""assess --answers is idempotent; a changed answer updates the matching item (PRD-334)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml
from rf_testkit import run_rf

REPO = Path(__file__).resolve().parents[2]
ANSWERS = REPO / "examples" / "credit-scoring" / "answers.yaml"
UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def _init(project: Path) -> str:
    result = run_rf(
        [
            "init",
            "-n",
            "CreditFlow",
            "-s",
            "2.1.0",
            "-p",
            "Automated credit scoring for retail loan and mortgage underwriting decisions.",
            "--provider",
            "Acme",
            "-c",
            "essential_services",
            "--project-dir",
            str(project),
        ]
    )
    assert result.returncode == 0, result.output
    match = UUID_RE.search(result.output)
    assert match, result.output
    return match.group(0)


def _assess(project: Path, sid: str, answers: Path):
    return run_rf(
        [
            "assess",
            sid,
            "-a",
            "Alice",
            "-r",
            "Lead",
            "--answers",
            str(answers),
            "--project-dir",
            str(project),
        ]
    )


def _register_path(project: Path) -> Path:
    return next((project / ".riskforge" / "systems").glob("*/register.yaml"))


def _items(project: Path) -> list[dict]:
    return yaml.safe_load(_register_path(project).read_text(encoding="utf-8"))["items"]


def _item(project: Path, tag: str) -> dict:
    return next(i for i in _items(project) if i["tags"] == [tag])


def _entries(project: Path) -> list[dict]:
    log = (project / ".riskforge" / "audit.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in log.splitlines()]


def _snapshot(project: Path) -> dict[str, bytes]:
    """Every file under .riskforge/ by relative path, except the two any command creates.

    ``audit.lock`` and ``.nodelete`` are written when a command opens the project; the
    1.1.3 fixture has neither.
    """
    root = project / ".riskforge"
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.name not in {"audit.lock", ".nodelete"}
    }


def _notice(output: str, id_prefix: str) -> str:
    """The review line assess printed for the item whose id starts with ``id_prefix``."""
    lines = [line for line in output.splitlines() if line.startswith(f"! {id_prefix} ")]
    assert len(lines) == 1, output
    return lines[0]


def _answers_with(tmp_path: Path, **changes: dict) -> Path:
    document = yaml.safe_load(ANSWERS.read_text(encoding="utf-8"))
    for qid, answer in changes.items():
        document["answers"][qid.replace("_", "-")] = answer
    path = tmp_path / "answers-changed.yaml"
    path.write_text(yaml.dump(document, sort_keys=False), encoding="utf-8")
    return path


def test_same_answers_twice_change_nothing(tmp_path: Path) -> None:
    sid = _init(tmp_path)
    first_run = _assess(tmp_path, sid, ANSWERS)
    assert first_run.returncode == 0, first_run.output
    before = _snapshot(tmp_path)
    second_run = _assess(tmp_path, sid, ANSWERS)
    assert second_run.returncode == 0, second_run.output
    assert "0 added, 0 updated, 10 unchanged" in second_run.output, second_run.output
    assert "Total in register: 10." in second_run.output
    assert "nothing is duplicated" in second_run.output
    assert _snapshot(tmp_path) == before
    assert run_rf(["verify", "--project-dir", str(tmp_path)]).returncode == 0


def test_changed_score_updates_the_matching_item(tmp_path: Path) -> None:
    sid = _init(tmp_path)
    assert _assess(tmp_path, sid, ANSWERS).returncode == 0
    before = _item(tmp_path, "DI-001")
    entries_before = _entries(tmp_path)
    changed = _answers_with(tmp_path, DI_001={"applies": "yes", "likelihood": 2, "severity": 5})
    result = _assess(tmp_path, sid, changed)
    assert result.returncode == 0, result.output
    assert "0 added, 1 updated, 9 unchanged" in result.output, result.output
    item = _item(tmp_path, "DI-001")
    assert item["id"] == before["id"]
    assert (item["likelihood"], item["severity"]) == (2, 5)
    assert (item["residual_likelihood"], item["residual_severity"]) == (2, 5)
    assert len(_items(tmp_path)) == 10
    new_entries = _entries(tmp_path)[len(entries_before) :]
    assert [e["event"] for e in new_entries] == ["risk_item.updated"]
    assert new_entries[0]["payload"] == {
        "risk_item_id": item["id"],
        "old_score": 20,
        "new_score": 10,
        "reason": "reassessment",
        "old_likelihood": 4,
        "new_likelihood": 2,
        "old_severity": 5,
        "new_severity": 5,
        "old_knowledge_gap": False,
        "new_knowledge_gap": False,
    }
    assert run_rf(["verify", "--project-dir", str(tmp_path)]).returncode == 0


def test_unknown_then_yes_clears_the_knowledge_gap(tmp_path: Path) -> None:
    sid = _init(tmp_path)
    assert _assess(tmp_path, sid, ANSWERS).returncode == 0
    assert _item(tmp_path, "DG-001")["knowledge_gap"] is True
    changed = _answers_with(tmp_path, DG_001={"applies": "yes", "likelihood": 2, "severity": 3})
    result = _assess(tmp_path, sid, changed)
    assert "0 added, 1 updated, 9 unchanged" in result.output, result.output
    item = _item(tmp_path, "DG-001")
    assert item["knowledge_gap"] is False
    assert (item["likelihood"], item["severity"]) == (2, 3)


def test_changed_score_on_a_mitigated_item_keeps_its_residual(tmp_path: Path) -> None:
    sid = _init(tmp_path)
    assert _assess(tmp_path, sid, ANSWERS).returncode == 0
    target = _item(tmp_path, "DI-001")
    mitigated = run_rf(
        [
            "risk",
            "mitigate",
            sid,
            target["id"][:8],
            "-m",
            "Quarterly disparate impact test on held-out applicants, signed off by the DPO.",
            "-c",
            "detective",
            "--owner",
            "Model Risk",
            "--by",
            "Alice, Lead",
            "--status",
            "implemented",
            "--residual-likelihood",
            "2",
            "--residual-severity",
            "4",
            "--project-dir",
            str(tmp_path),
        ]
    )
    assert mitigated.returncode == 0, mitigated.output
    changed = _answers_with(tmp_path, DI_001={"applies": "yes", "likelihood": 5, "severity": 5})
    result = _assess(tmp_path, sid, changed)
    notice = _notice(result.output, target["id"][:8])
    assert "likelihood 4 to 5" in notice and "has 1 mitigation(s)" in notice, notice
    assert notice.endswith("review its residual score."), notice
    assert "accept" not in notice
    item = _item(tmp_path, "DI-001")
    assert (item["likelihood"], item["severity"]) == (5, 5)
    assert (item["residual_likelihood"], item["residual_severity"]) == (2, 4)
    assert len(item["mitigations"]) == 1


def _accept(tmp_path: Path, sid: str, risk_id: str) -> None:
    accepted = run_rf(
        ["risk", "accept", sid, risk_id[:8], "-r", "Reviewed at this score.", "--by"]
        + ["Alice, Lead", "--project-dir", str(tmp_path)]
    )
    assert accepted.returncode == 0, accepted.output


def _validate(tmp_path: Path, sid: str):
    return run_rf(["validate", sid, "--project-dir", str(tmp_path)])


def test_a_raised_score_withdraws_the_acceptance(tmp_path: Path) -> None:
    """Finding RF02 of the 2.1.0 independent review: an acceptance outlived a higher score."""
    sid = _init(tmp_path)
    assert _assess(tmp_path, sid, ANSWERS).returncode == 0
    target = _item(tmp_path, "DI-001")
    old_score = target["likelihood"] * target["severity"]
    _accept(tmp_path, sid, target["id"])
    open_before = _validate(tmp_path, sid).output.count(target["id"][:8])
    assert open_before == 0

    changed = _answers_with(tmp_path, DI_001={"applies": "yes", "likelihood": 5, "severity": 5})
    result = _assess(tmp_path, sid, changed)

    assert result.returncode == 0, result.output
    notice = _notice(result.output, target["id"][:8])
    assert "likelihood 4 to 5" in notice and "severity" not in notice, notice
    assert f"Its score rose from {old_score} to 25, so its acceptance is withdrawn." in notice
    assert "Accept it again with riskforge risk accept" in notice, notice
    item = _item(tmp_path, "DI-001")
    assert item["accepted"] is False
    assert item["acceptance_rationale"] == ""
    assert "accepted_by" not in item
    assert (item["likelihood"], item["severity"]) == (5, 5)
    entry = _entries(tmp_path)[-1]
    assert entry["event"] == "risk_item.updated"
    assert entry["payload"]["acceptance_withdrawn"] is True
    assert entry["payload"]["withdrawn_accepted_by"] == "Alice, Lead"
    assert len(entry["payload"]["withdrawn_rationale_hash"]) == 16
    assert "Reviewed at this score." not in json.dumps(entry)

    # A later command, in a new process, still sees the item as open.
    checked = _validate(tmp_path, sid)
    assert checked.returncode == 1, checked.output
    assert target["id"][:8] in checked.output
    assert run_rf(["verify", "--project-dir", str(tmp_path)]).returncode == 0

    _accept(tmp_path, sid, target["id"])
    assert target["id"][:8] not in _validate(tmp_path, sid).output
    assert _item(tmp_path, "DI-001")["accepted"] is True


def test_a_planned_control_does_not_hold_the_residual_score_down(tmp_path: Path) -> None:
    """A planned control is not in place: the residual follows a raised score (RF03)."""
    sid = _init(tmp_path)
    low = _answers_with(tmp_path, DI_001={"applies": "yes", "likelihood": 2, "severity": 2})
    assert _assess(tmp_path, sid, low).returncode == 0
    target = _item(tmp_path, "DI-001")
    planned = run_rf(
        ["risk", "mitigate", sid, target["id"][:8], "-m", "Quarterly parity audit by the QA team"]
        + [
            "-c",
            "detective",
            "--owner",
            "QA",
            "--by",
            "Alice, Lead",
            "--project-dir",
            str(tmp_path),
        ]
    )
    assert planned.returncode == 0, planned.output

    high = _answers_with(tmp_path, DI_001={"applies": "yes", "likelihood": 5, "severity": 5})
    assert _assess(tmp_path, sid, high).returncode == 0

    item = _item(tmp_path, "DI-001")
    assert (item["likelihood"], item["severity"]) == (5, 5)
    assert (item["residual_likelihood"], item["residual_severity"]) == (5, 5)
    assert target["id"][:8] in _validate(tmp_path, sid).output


def test_a_lowered_or_equal_score_keeps_the_acceptance(tmp_path: Path) -> None:
    sid = _init(tmp_path)
    assert _assess(tmp_path, sid, ANSWERS).returncode == 0
    target = _item(tmp_path, "DI-001")
    _accept(tmp_path, sid, target["id"])
    lower = {"applies": "yes", "likelihood": target["likelihood"] - 1, "severity": 5}
    result = _assess(tmp_path, sid, _answers_with(tmp_path, DI_001=lower))
    assert result.returncode == 0, result.output
    notice = _notice(result.output, target["id"][:8])
    assert "It is accepted; review its residual score and acceptance." in notice, notice
    item = _item(tmp_path, "DI-001")
    assert item["accepted"] is True
    assert item["acceptance_rationale"] == "Reviewed at this score."
    assert "acceptance_withdrawn" not in _entries(tmp_path)[-1]["payload"]


def test_answer_changed_to_no_keeps_the_item(tmp_path: Path) -> None:
    sid = _init(tmp_path)
    assert _assess(tmp_path, sid, ANSWERS).returncode == 0
    before = _snapshot(tmp_path)
    changed = _answers_with(tmp_path, PR_001={"applies": "no"}, HO_001={"applies": "skip"})
    result = _assess(tmp_path, sid, changed)
    assert result.returncode == 0, result.output
    assert (
        "Not answered yes or unknown this time (no, skip or missing) but kept in the register: "
        "HO-001, PR-001." in result.output
    ), result.output
    assert "never removes" in result.output
    assert _item(tmp_path, "PR-001")["likelihood"] == 3
    assert _item(tmp_path, "HO-001")["likelihood"] == 2
    assert _snapshot(tmp_path) == before


def test_items_written_by_v113_are_recognised(v113_project: tuple[Path, str]) -> None:
    root, sid = v113_project
    before = _snapshot(root)
    result = _assess(root, sid, ANSWERS)
    assert result.returncode == 0, result.output
    assert "0 added, 0 updated, 10 unchanged" in result.output, result.output
    assert _snapshot(root) == before


def test_knowledge_gap_change_on_an_accepted_item_names_the_flag(tmp_path: Path) -> None:
    sid = _init(tmp_path)
    assert _assess(tmp_path, sid, ANSWERS).returncode == 0
    target = _item(tmp_path, "DG-001")
    accepted = run_rf(
        [
            "risk",
            "accept",
            sid,
            target["id"][:8],
            "-r",
            "Reviewed.",
            "--by",
            "Alice, Lead",
            "--project-dir",
            str(tmp_path),
        ]
    )
    assert accepted.returncode == 0, accepted.output
    same_scores = {
        "applies": "yes",
        "likelihood": target["likelihood"],
        "severity": target["severity"],
    }
    result = _assess(tmp_path, sid, _answers_with(tmp_path, DG_001=same_scores))
    assert "0 added, 1 updated, 9 unchanged" in result.output, result.output
    notice = _notice(result.output, target["id"][:8])
    assert "knowledge-gap flag cleared" in notice, notice
    assert "likelihood" not in notice and "severity" not in notice, notice
    assert "is accepted" in notice


def test_duplicates_from_v113_are_listed_and_kept(v113_project: tuple[Path, str]) -> None:
    root, sid = v113_project
    register_path = _register_path(root)
    register = yaml.safe_load(register_path.read_text(encoding="utf-8"))
    original = next(i for i in register["items"] if i["tags"] == ["DI-001"])
    # 1.1.3 appended every item again on each re-run, so its registers can hold twins.
    twin = {**original, "id": "00000000-0000-4000-8000-000000000001", "likelihood": 2}
    register["items"].append(twin)
    register_path.write_text(yaml.dump(register, sort_keys=False), encoding="utf-8")
    changed = _answers_with(root, DI_001={"applies": "yes", "likelihood": 3, "severity": 5})
    result = _assess(root, sid, changed)
    assert result.returncode == 0, result.output
    assert "nothing is duplicated" not in result.output
    assert (
        "! 2 items in the register came from question DI-001: "
        f"{original['id'][:8]}, 00000000. assess updates only the first; "
        "review them with riskforge risk list."
    ) in result.output, result.output
    items = [i for i in _items(root) if i["tags"] == ["DI-001"]]
    assert [(i["id"], i["likelihood"]) for i in items] == [
        (original["id"], 3),
        (twin["id"], 2),
    ]
    assert len(_items(root)) == 11
    assert run_rf(["verify", "--project-dir", str(root)]).returncode == 0
