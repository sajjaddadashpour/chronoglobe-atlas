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


def test_successor_before_predecessor_needs_label_not_contradiction(tmp_path):
    # A successor can be older than what it absorbs (Muscovy and Kazan), so this is never a contradiction.
    polity(tmp_path, "early", 100, 200, "successors:\n- later\n")
    polity(tmp_path, "later", 50, 300)
    [f] = by_check(consistency.check(tmp_path), "successor-before-predecessor")
    assert f.outcome == "label-needed"
    assert "relation label" in f.message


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


def test_soft_start_after_end_is_reported_as_possible(tmp_path):
    polity(tmp_path, "p", 100, 200)
    ruler(tmp_path, "p", "r", 160, 150, confidence="legendary")
    [f] = by_check(consistency.check(tmp_path), "start-after-end")
    assert f.outcome == "possible"


def test_missing_bound_is_listed_not_dropped(tmp_path):
    polity(tmp_path, "p", 100, 200)
    ruler(tmp_path, "p", "r", 150, "null")
    write(tmp_path, "polities/q.yaml", "id: q\nname: q\nearliest: 100\nconfidence: attested\n")
    found = by_check(consistency.check(tmp_path), "not-checked")
    assert sorted(f.id for f in found) == ["q", "r"]
    assert all(f.outcome == "skipped" for f in found)


def test_ongoing_polity_has_an_open_end(tmp_path):
    polity(tmp_path, "p", 1979, 2026, 'note: "End: present. Ongoing. latest is 2026, the year of this data pass."\n')
    ruler(tmp_path, "p", "r", 2020, 2030)
    write(tmp_path, "capitals/p/c.yaml", "id: c\npolity: p\nplace: x\nearliest: 1979\nlatest: 2040\nconfidence: attested\n")
    assert consistency.check(tmp_path) == []


def test_ongoing_field_is_read(tmp_path):
    polity(tmp_path, "p", 1979, 2026, "ongoing: true\n")
    ruler(tmp_path, "p", "r", 2027, 2031)
    assert consistency.check(tmp_path) == []


def test_ongoing_ruler_under_ended_polity_is_flagged(tmp_path):
    polity(tmp_path, "p", 100, 200)
    ruler(tmp_path, "p", "r", 150, 2026, extra='note: "Ongoing."\n')
    [f] = consistency.check(tmp_path)
    assert f.check == "ruler-outside-polity" and f.outcome == "label-needed"
    assert "end ongoing" in f.message


def test_years_between_has_no_year_zero():
    assert consistency.years_between(-1, 1) == 1
    assert consistency.years_between(-5, 1) == 5
    assert consistency.years_between(10, 12) == 2
    assert consistency.years_between(1, -1) == -1


def test_overlap_across_the_era_boundary_counts_without_year_zero(tmp_path):
    polity(tmp_path, "p", -100, 100)
    # -2..1 and -1..3 share -1..1, which is one year apart in historical numbering: not flagged
    ruler(tmp_path, "p", "a", -2, 1)
    ruler(tmp_path, "p", "b", -1, 3)
    assert by_check(consistency.check(tmp_path), "reign-overlap") == []
    # -5..2 and -2..4 share -2..2, three years apart: flagged as at least 3
    ruler(tmp_path, "p", "c", -5, 2, title="Queen")
    ruler(tmp_path, "p", "d", -2, 4, title="Queen")
    [f] = by_check(consistency.check(tmp_path), "reign-overlap")
    assert "at least 3 years" in f.message


def test_overlap_with_soft_record_is_possible(tmp_path):
    polity(tmp_path, "p", 100, 300)
    ruler(tmp_path, "p", "a", 120, 160)
    ruler(tmp_path, "p", "b", 130, 170, confidence="estimate")
    [f] = by_check(consistency.check(tmp_path), "reign-overlap")
    assert f.outcome == "possible"


def test_korea_style_ongoing_note_is_read(tmp_path):
    # the Korea pass writes "Ongoing:" with a colon; the Iran pass writes "Ongoing."
    polity(tmp_path, "p", 1948, 2026, 'note: "Start: 15 Aug 1948. Ongoing: latest 2026 is the year of this pass."\n')
    ruler(tmp_path, "p", "r", 2028, 2030)
    assert consistency.check(tmp_path) == []
    assert consistency.is_ongoing({"note": "Tenure: 2011 - present. Ongoing: 2026 is the year of this pass."})
    assert not consistency.is_ongoing({"note": "The war was ongoing until 1953."})
