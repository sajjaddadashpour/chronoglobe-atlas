"""Tests for verify/consistency.py: the three outcomes, labels and the baseline."""

import json
from pathlib import Path

from verify import consistency


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def polity(root, pid, earliest, latest, extra=""):
    write(root, f"polities/{pid}.yaml", f"id: {pid}\nname: {pid}\nearliest: {earliest}\nlatest: {latest}\nconfidence: scholarly-consensus\n{extra}")


def ruler(root, pid, rid, earliest, latest, title="King", confidence="scholarly-consensus", extra=""):
    write(root, f"rulers/{pid}/{rid}.yaml", f"id: {rid}\nname: {rid}\ntitle: {title}\npolity: {pid}\nearliest: {earliest}\nlatest: {latest}\nconfidence: {confidence}\n{extra}")


def by_check(findings, check):
    return [f for f in findings if f.check == check]


def test_inside_is_consistent(tmp_path):
    polity(tmp_path, "p", 100, 200)
    ruler(tmp_path, "p", "r", 120, 150)
    assert consistency.check(tmp_path) == []


def test_outside_firm_needs_label_not_contradiction(tmp_path):
    polity(tmp_path, "p", 100, 200)
    ruler(tmp_path, "p", "exile", 210, 230)
    [f] = consistency.check(tmp_path)
    assert f.check == "ruler-outside-polity" and f.outcome == "label-needed"


def test_alternative_end_makes_it_possible(tmp_path):
    polity(
        tmp_path, "p", 100, 200,
        "alternatives:\n- value: 'end: 240'\n  low: 240\n  high: 240\n  sources: [s]\n",
    )
    ruler(tmp_path, "p", "late", 205, 230)
    [f] = [f for f in consistency.check(tmp_path) if f.check == "ruler-outside-polity"]
    assert f.outcome == "possible"


def test_soft_label_is_never_worse_than_possible(tmp_path):
    polity(tmp_path, "p", 100, 200)
    ruler(tmp_path, "p", "legend", -50, 10, confidence="legendary")
    [f] = consistency.check(tmp_path)
    assert f.outcome == "possible" and "legendary" in f.message


def test_planted_contradiction_start_after_end(tmp_path):
    polity(tmp_path, "p", 100, 200)
    ruler(tmp_path, "p", "broken", 180, 150)
    found = by_check(consistency.check(tmp_path), "start-after-end")
    assert [f.outcome for f in found] == ["contradiction"]


def test_successor_before_predecessor_is_contradiction(tmp_path):
    polity(tmp_path, "early", 100, 200, "successors:\n- later\n")
    polity(tmp_path, "later", 50, 300)
    [f] = by_check(consistency.check(tmp_path), "successor-before-predecessor")
    assert f.outcome == "contradiction"


def test_overlap_needs_label_and_one_year_handover_does_not(tmp_path):
    polity(tmp_path, "p", 100, 300)
    ruler(tmp_path, "p", "a", 100, 150)
    ruler(tmp_path, "p", "b", 150, 200)  # one-year handover: fine
    ruler(tmp_path, "p", "c", 190, 250)  # ten years with b: needs a label
    found = by_check(consistency.check(tmp_path), "reign-overlap")
    assert [f.key for f in found] == ["reign-overlap:b:c"]
    assert found[0].outcome == "label-needed"


def test_source_agreement_lists_every_reading(tmp_path):
    polity(
        tmp_path, "p", 100, 200,
        "sources: [one]\nalternatives:\n- value: 'end: 240'\n  low: 240\n  high: 240\n  sources: [two]\n",
    )
    [f] = by_check(consistency.check(tmp_path), "source-agreement")
    assert "one" in f.message and "two" in f.message and "240" in f.message


def test_year_zero_flagged(tmp_path):
    polity(tmp_path, "p", -50, 0)
    [f] = by_check(consistency.check(tmp_path), "year-zero")
    assert f.outcome == "possible"


def test_baseline_lets_known_contradictions_pass_and_new_ones_fail(tmp_path):
    polity(tmp_path, "p", 100, 200)
    ruler(tmp_path, "p", "broken", 180, 150)
    assert consistency.main(["--root", str(tmp_path)]) == 1
    base = tmp_path / "base.json"
    base.write_text(json.dumps({"contradictions": [{"key": "start-after-end:broken"}]}))
    assert consistency.main(["--root", str(tmp_path), "--baseline", str(base)]) == 0


def test_examples_are_ignored(tmp_path):
    polity(tmp_path, "p", 100, 200)
    ruler(tmp_path, "p", "ex", 900, 950, extra="example: true\n")
    assert consistency.check(tmp_path) == []


def test_repository_has_no_new_contradictions():
    root = Path(__file__).resolve().parents[2]
    assert consistency.main(["--root", str(root)]) == 0
