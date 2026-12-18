"""Good and bad fixtures for the Chronoglobe validator."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from verify.bundle import ValidationFailed, build_bundle, century_starts, main as bundle_main
from verify.validate import main, validate_root, yaml11_bool_issues

REPO = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).parent / "fixtures"
GOOD = FIXTURES / "good" / "mini"

EXAMPLE_IDS = {
    "src-example-gazetteer",
    "src-example-sketch",
    "src-example-reading-a",
    "src-example-reading-b",
    "examplemere",
    "example-ruler-north",
    "example-ruler-south",
    "examplehaven",
    "examplemere-border",
    "examplemere-population",
    "examplemere-gdp",
    "examplemere-climate",
    "examplemere-governance",
    "example-tradition-north",
    "example-tradition-south",
    "example-tradition-north-examplemere",
    "example-tradition-north-examplehaven",
    "example-tradition-south-examplemere",
    "example-tradition-south-open",
    "example-influence-north-south",
}

BAD = {
    "yaml-no-trap": ("unquoted YAML scalar 'no'", "YAML 1.1"),
    "duplicate-ids": ("duplicate id 'fixture-dup'",),
    "dangling-source": ("src-missing", "not in sources/"),
    "dangling-succession": ("missing-ruler", "does not resolve to a ruler"),
    "estimate-missing-range": ("confidence estimate requires low, high, method",),
    "border-provenance-folder": ("allowed only under borders/gpl/",),
    "border-ccby-derives-from-gpl": ("must not derive from GPL shapes",),
    "border-ccby-missing-fresh-source": ("must declare fresh_source",),
    "contested-dangling-alternative": ("alternative 0", "src-missing"),
    "border-ccby-cites-gpl": (
        "must not cite a GPL or historical-basemaps source",
        "dataset 'fresh-drawn'",
    ),
    "border-fresh-in-gpl": ("borders/gpl/ requires provenance 'historical-basemaps-gpl'",),
    "border-ccby-geometry-ref-gpl": ("must not reference a GPL shape",),
}

YAML11_WORDS = ["yes", "Yes", "YES", "no", "No", "NO", "on", "On", "off", "OFF", "y", "Y", "n", "N"]

LICENSE_SECTION = (
    "Code is under MIT (`LICENSE`). Data is under CC-BY-4.0 (`LICENSE-DATA`), "
    "except `borders/gpl/`, which stays GPL-3.0 (`borders/gpl/LICENSE`)."
)


def _text(report) -> str:
    return "\n".join(str(issue) for issue in report.issues)


def _write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _source(root: Path, name: str = "src-fixture") -> None:
    _write(
        root,
        f"sources/{name}.json",
        json.dumps(
            {
                "id": name,
                "authors": ["Fixture Author"],
                "title": "Fixture source, not a real work",
                "year": 2026,
                "publisher": "Fixture Press",
            }
        ),
    )


def _polity(root: Path, earliest: int = 1, latest: int = 1) -> None:
    _source(root)
    _write(
        root,
        "polities/fixture-polity.yaml",
        (
            "id: fixture-polity\nname: Fixture Polity\n"
            f"earliest: {earliest}\nlatest: {latest}\n"
            "sources:\n  - src-fixture\nconfidence: legendary\n"
            'note: "Fixture. Not a historical claim."\n'
        ),
    )


def test_repository_is_valid():
    """The tree validates. Examples stay exactly the illustration set; every other record is sourced data outside examples/."""
    report = validate_root(REPO)
    assert report.issues == [], _text(report)
    example_docs = [doc for doc in report.documents if doc.path.startswith("examples/")]
    data_docs = [doc for doc in report.documents if not doc.path.startswith("examples/")]
    assert {doc.document["id"] for doc in example_docs} == EXAMPLE_IDS
    assert len(example_docs) == len(EXAMPLE_IDS)
    for doc in data_docs:
        assert "example" not in doc.document, doc.path
        assert EXAMPLE_IDS.isdisjoint({doc.document["id"]}), doc.path
    assert report.files_checked == len(report.documents)


def test_examples_are_marked_and_not_historical_dates():
    report = validate_root(REPO)
    assert report.issues == [], _text(report)
    for doc in report.documents:
        if not doc.path.startswith("examples/"):
            continue
        assert doc.document["example"] is True
        assert "not a historical claim" in doc.document["note"].casefold()
        if doc.kind == "source":
            continue
        if doc.kind == "tradition":
            assert doc.document["earliest_attested"] >= 9000
            continue
        assert doc.document["earliest"] >= 9000
        if doc.kind == "phase" and doc.document.get("latest_unknown") is True:
            assert "latest" not in doc.document
            continue
        assert doc.document["latest"] >= 9000


def test_readme_license_section_stays():
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert LICENSE_SECTION in readme
    assert "GPL-3.0" in readme


def test_schemas_are_draft_2020_12():
    for path in sorted((REPO / "schema").glob("*.json")):
        Draft202012Validator.check_schema(json.loads(path.read_text(encoding="utf-8")))


def test_good_fixtures_pass():
    report = validate_root(GOOD)
    assert report.issues == [], _text(report)
    kinds = {doc.path: doc.kind for doc in report.documents}
    assert kinds["sources/src-fixture-book.json"] == "source"
    assert kinds["borders/gpl/fixture-border-gpl.yaml"] == "border"
    assert kinds["borders/ccby/fixture-border-ccby.yaml"] == "border"
    climate = next(doc for doc in report.documents if doc.document["id"] == "fixture-climate")
    assert climate.document["note"] == "no"
    assert climate.document["confidence"] == "scholarly-consensus"
    polity = next(doc for doc in report.documents if doc.document["id"] == "fixture-polity")
    assert polity.document["earliest"] < 0
    ccby = next(doc for doc in report.documents if doc.document["id"] == "fixture-border-ccby")
    assert ccby.resolved_geometry["type"] == "Polygon"
    assert kinds["ideas/fixture-tradition-a.yaml"] == "tradition"
    assert kinds["ideas/phases/fixture-tradition-a-phase.yaml"] == "phase"
    assert kinds["ideas/edges/fixture-influence-shared.yaml"] == "influence"
    shared = next(doc for doc in report.documents if doc.document["id"] == "fixture-influence-shared")
    assert shared.document["link_type"] == "shared-root"
    assert shared.document["from"] < shared.document["to"]
    phase = next(doc for doc in report.documents if doc.document["id"] == "fixture-tradition-a-phase")
    assert phase.document["tradition"] == "fixture-tradition-a"
    assert phase.document["earliest"] == -50
    assert phase.document["latest"] == 50


@pytest.mark.parametrize("name", sorted(BAD))
def test_bad_fixtures_fail(name: str):
    report = validate_root(FIXTURES / "bad" / name)
    text = _text(report)
    assert report.issues, name
    for needle in BAD[name]:
        assert needle in text, (name, needle, text)


def test_yaml_no_trap_fails():
    report = validate_root(FIXTURES / "bad" / "yaml-no-trap")
    text = _text(report)
    assert "unquoted YAML scalar 'no'" in text
    assert "YAML 1.1" in text


@pytest.mark.parametrize("word", YAML11_WORDS)
def test_unquoted_yaml11_bool_word_is_rejected(word: str):
    issues = yaml11_bool_issues(f"flag: {word}\n", "trap.yaml")
    assert len(issues) == 1
    assert f"unquoted YAML scalar {word!r}" in issues[0].message


@pytest.mark.parametrize("word", ["yes", "no", "on", "off", "y", "n"])
def test_quoted_yaml11_bool_word_is_kept(word: str):
    assert yaml11_bool_issues(f'flag: "{word}"\n', "ok.yaml") == []
    assert yaml11_bool_issues(f"flag: '{word}'\n", "ok.yaml") == []


def test_true_false_comments_and_longer_words_are_not_traps():
    assert yaml11_bool_issues("flag: true\nother: false\n", "ok.yaml") == []
    assert yaml11_bool_issues("# no\nid: ok\n", "ok.yaml") == []
    assert yaml11_bool_issues("flag: no way\n", "ok.yaml") == []
    assert yaml11_bool_issues("flag: |\n  no\n", "ok.yaml") == []


def test_span_reversed_fails(tmp_path: Path):
    _polity(tmp_path, earliest=10, latest=1)
    report = validate_root(tmp_path)
    assert any("earliest must be <= latest" in issue.message for issue in report.issues)


def test_estimate_low_above_high_fails(tmp_path: Path):
    _polity(tmp_path)
    _write(
        tmp_path,
        "rulers/fixture-ruler-a.yaml",
        (
            "id: fixture-ruler-a\nname: Fixture Ruler A\npolity: fixture-polity\n"
            "earliest: 1\nlatest: 2\nsources:\n  - src-fixture\nconfidence: estimate\n"
            "low: 5\nhigh: 1\nmethod: fixture method\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("requires low <= high" in issue.message for issue in report.issues)


def test_alternatives_rejected_unless_contested(tmp_path: Path):
    _polity(tmp_path)
    _write(
        tmp_path,
        "polities/fixture-polity.yaml",
        (
            "id: fixture-polity\nname: Fixture Polity\nearliest: 1\nlatest: 1\n"
            "sources:\n  - src-fixture\nconfidence: attested\n"
            "alternatives:\n  - value: other\n    sources:\n      - src-fixture\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("only allowed when confidence is contested" in issue.message for issue in report.issues)


def test_unclosed_ring_fails(tmp_path: Path):
    _fresh_border(tmp_path, "[[0, 0], [1, 0], [1, 1], [0, 1]]")
    report = validate_root(tmp_path)
    assert any("is not closed" in issue.message for issue in report.issues)


def test_border_needs_one_geometry(tmp_path: Path):
    _fresh_border(tmp_path, "[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]", geometry=False)
    report = validate_root(tmp_path)
    assert any("geometry or a geometry_ref" in issue.message for issue in report.issues)


def test_layer_directory_must_match(tmp_path: Path):
    _polity(tmp_path)
    _write(
        tmp_path,
        "layers/population/fixture-population.yaml",
        (
            "id: fixture-population\nlayer: gdp\npolity: fixture-polity\n"
            "earliest: 1\nlatest: 1\nvalue_low: 1\nvalue_high: 2\nunit: persons\n"
            "method: fixture\nsources:\n  - src-fixture\nconfidence: legendary\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("must match the directory" in issue.message for issue in report.issues)


def test_id_must_match_filename(tmp_path: Path):
    _source(tmp_path)
    _write(
        tmp_path,
        "polities/wrong-name.yaml",
        (
            "id: fixture-polity\nname: Fixture Polity\nearliest: 1\nlatest: 1\n"
            "sources:\n  - src-fixture\nconfidence: legendary\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("must match the filename stem" in issue.message for issue in report.issues)


def test_example_true_outside_examples_fails(tmp_path: Path):
    _source(tmp_path)
    _write(
        tmp_path,
        "polities/fixture-polity.yaml",
        (
            "id: fixture-polity\nname: Fixture Polity\nearliest: 1\nlatest: 1\n"
            "sources:\n  - src-fixture\nconfidence: legendary\nexample: true\n"
            'note: "Illustration only. Not a historical claim."\n'
        ),
    )
    report = validate_root(tmp_path)
    assert any("only allowed under examples/" in issue.message for issue in report.issues)


def test_examples_must_be_marked(tmp_path: Path):
    _write(
        tmp_path,
        "examples/polities/fixture-polity.yaml",
        (
            "id: fixture-polity\nname: Fixture Polity\nearliest: 9000\nlatest: 9000\n"
            "sources:\n  - src-fixture\nconfidence: legendary\n"
        ),
    )
    _write(
        tmp_path,
        "examples/sources/src-fixture.json",
        json.dumps(
            {
                "id": "src-fixture",
                "authors": ["Fixture Author"],
                "title": "Fixture source, not a real work",
                "year": 2026,
                "publisher": "Fixture Press",
                "example": True,
                "note": "Illustration only. Not a historical claim.",
            }
        ),
    )
    report = validate_root(tmp_path)
    assert any("must set example: true" in issue.message for issue in report.issues)


def test_duplicate_border_key_fails(tmp_path: Path):
    _fresh_border(tmp_path, "[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]")
    _write(
        tmp_path,
        "borders/ccby/fixture-border-b.yaml",
        (tmp_path / "borders/ccby/fixture-border.yaml")
        .read_text(encoding="utf-8")
        .replace("id: fixture-border\n", "id: fixture-border-b\n"),
    )
    report = validate_root(tmp_path)
    assert any("duplicate border for polity" in issue.message for issue in report.issues)


def test_self_succession_fails(tmp_path: Path):
    _polity(tmp_path)
    _write(
        tmp_path,
        "rulers/fixture-ruler-a.yaml",
        (
            "id: fixture-ruler-a\nname: Fixture Ruler A\npolity: fixture-polity\n"
            "earliest: 1\nlatest: 1\nsuccession:\n  - role: successor\n    id: fixture-ruler-a\n"
            "sources:\n  - src-fixture\nconfidence: legendary\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("must not point at the ruler itself" in issue.message for issue in report.issues)


def test_year_outside_span_fails(tmp_path: Path):
    _fresh_border(tmp_path, "[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]")
    text = (tmp_path / "borders/ccby/fixture-border.yaml").read_text(encoding="utf-8")
    (tmp_path / "borders/ccby/fixture-border.yaml").write_text(
        text.replace("year: 1\n", "year: 5\n"),
        encoding="utf-8",
    )
    report = validate_root(tmp_path)
    assert any("year must lie inside earliest and latest" in issue.message for issue in report.issues)


def test_yaml_rejects_a_second_document(tmp_path: Path):
    _write(tmp_path, "polities/two.yaml", "id: one\n---\nid: two\n")
    report = validate_root(tmp_path)
    assert any("one YAML document" in issue.message for issue in report.issues)


def test_source_needs_a_locator(tmp_path: Path):
    _write(
        tmp_path,
        "sources/src-bare.json",
        json.dumps(
            {
                "id": "src-bare",
                "authors": ["Fixture Author"],
                "title": "Bare",
                "year": 2026,
            }
        ),
    )
    report = validate_root(tmp_path)
    assert any("publisher, a doi, or a url" in issue.message for issue in report.issues)


def test_cli_accepts_the_repository(capsys: pytest.CaptureFixture[str]):
    assert main(["--root", str(REPO)]) == 0
    assert "valid" in capsys.readouterr().out


def test_cli_rejects_the_no_trap(capsys: pytest.CaptureFixture[str]):
    assert main(["--root", str(FIXTURES / "bad" / "yaml-no-trap")]) == 1
    captured = capsys.readouterr()
    assert "unquoted YAML scalar 'no'" in captured.err
    assert captured.out == ""



def _tradition(
    root: Path,
    stem: str = "fixture-tradition-a",
    *,
    kind: str = "religion",
    earliest: int = 10,
    confidence: str = "attested",
    extra: str = "",
) -> None:
    _source(root)
    _write(
        root,
        f"ideas/{stem}.yaml",
        (
            f"id: {stem}\nkind: {kind}\nname: Fixture {stem}\n"
            f"earliest_attested: {earliest}\n"
            "earliest_attested_confidence: attested\n"
            "evidence_type: manuscript\n"
            "own_origin_account:\n  text: Fixture origin.\n  sources:\n    - src-fixture\n"
            "outside_account:\n  text: Fixture outside.\n  sources:\n    - src-fixture\n"
            "  confidence: attested\n"
            "afterlife_punishment:\n  value: not-coded\n"
            "sources:\n  - src-fixture\n"
            f"confidence: {confidence}\n"
            f"{extra}"
        ),
    )


def _phase(
    root: Path,
    stem: str = "fixture-tradition-a-phase",
    *,
    tradition: str = "fixture-tradition-a",
    earliest: int = 10,
    latest: int = 20,
    extra: str = "",
) -> None:
    _write(
        root,
        f"ideas/phases/{stem}.yaml",
        (
            f"id: {stem}\ntradition: {tradition}\n"
            "place:\n  region: Fixture region\n  confidence: attested\n"
            f"earliest: {earliest}\nlatest: {latest}\n"
            "sources:\n  - src-fixture\nconfidence: attested\n"
            f"{extra}"
        ),
    )


def _two_traditions(root: Path) -> None:
    _tradition(root, "fixture-tradition-a")
    _tradition(root, "fixture-tradition-b")


EMPTY_COUNTER_CASES = (
    "counter_cases: []\n"
    "counter_cases_search:\n"
    '  when: "2026-12-03"\n'
    '  where: "Fixture search, not a real catalogue"\n'
)


def test_phase_span_reversed_fails(tmp_path: Path):
    _tradition(tmp_path)
    _phase(tmp_path, earliest=20, latest=10)
    report = validate_root(tmp_path)
    assert any("earliest must be <= latest" in issue.message for issue in report.issues)


def test_tradition_estimate_range_required(tmp_path: Path):
    _tradition(tmp_path)
    text = (tmp_path / "ideas/fixture-tradition-a.yaml").read_text(encoding="utf-8")
    (tmp_path / "ideas/fixture-tradition-a.yaml").write_text(
        text.replace("earliest_attested_confidence: attested\n", "earliest_attested_confidence: estimate\n"),
        encoding="utf-8",
    )
    report = validate_root(tmp_path)
    assert any("earliest_attested_low and earliest_attested_high" in issue.message for issue in report.issues)


def test_phase_state_backing_must_resolve(tmp_path: Path):
    _tradition(tmp_path)
    _phase(
        tmp_path,
        extra=(
            "state_backing:\n  - polity: missing-polity\n    earliest: 10\n    latest: 20\n"
            "    kind: official\n    sources:\n      - src-fixture\n    confidence: attested\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("missing-polity" in issue.message and "does not resolve to a polity" in issue.message for issue in report.issues)


def test_phase_tradition_must_resolve(tmp_path: Path):
    _tradition(tmp_path)
    _phase(tmp_path, tradition="missing-tradition")
    report = validate_root(tmp_path)
    assert any("missing-tradition" in issue.message and "does not resolve to a tradition" in issue.message for issue in report.issues)


def test_phase_polity_id_must_resolve(tmp_path: Path):
    _tradition(tmp_path)
    _phase(tmp_path, extra="polity_id: missing-polity\n")
    report = validate_root(tmp_path)
    assert any("missing-polity" in issue.message and "does not resolve to a polity" in issue.message for issue in report.issues)


def test_tradition_nested_source_must_resolve(tmp_path: Path):
    _tradition(tmp_path)
    text = (tmp_path / "ideas/fixture-tradition-a.yaml").read_text(encoding="utf-8")
    (tmp_path / "ideas/fixture-tradition-a.yaml").write_text(
        text.replace(
            "afterlife_punishment:\n  value: not-coded\n",
            "afterlife_punishment:\n  value: hot\n  text: fire\n  source: src-missing\n",
        ),
        encoding="utf-8",
    )
    report = validate_root(tmp_path)
    assert any("src-missing" in issue.message and "afterlife_punishment" in issue.message for issue in report.issues)


def test_traditional_is_rejected_as_record_confidence(tmp_path: Path):
    _tradition(tmp_path, confidence="traditional")
    report = validate_root(tmp_path)
    text = _text(report)
    assert report.issues
    assert "traditional" in text


def test_influence_from_must_resolve(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: missing-tradition\nto: fixture-tradition-b\n"
            "link_type: documented-borrowing\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: attested\n"
            + EMPTY_COUNTER_CASES
        ),
    )
    report = validate_root(tmp_path)
    assert any("missing-tradition" in issue.message and "does not resolve to a tradition" in issue.message for issue in report.issues)


def test_documented_borrowing_rejects_low_confidence(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: fixture-tradition-a\nto: fixture-tradition-b\n"
            "link_type: documented-borrowing\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: contested\n"
            "counter_cases:\n  - text: maybe not\n    sources:\n      - src-fixture\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("documented-borrowing requires confidence attested or scholarly-consensus" in issue.message for issue in report.issues)


def test_contested_influence_needs_a_rival(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: fixture-tradition-a\nto: fixture-tradition-b\n"
            "link_type: contested-influence\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: contested\n"
            + EMPTY_COUNTER_CASES
        ),
    )
    report = validate_root(tmp_path)
    assert any("at least one alternative or counter-case" in issue.message for issue in report.issues)


def test_undirected_influence_must_be_alphabetical(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: fixture-tradition-b\nto: fixture-tradition-a\n"
            "link_type: shared-root\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: reconstructed\n"
            + EMPTY_COUNTER_CASES
        ),
    )
    report = validate_root(tmp_path)
    assert any("alphabetical order" in issue.message for issue in report.issues)


def test_counter_case_source_must_resolve(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: fixture-tradition-a\nto: fixture-tradition-b\n"
            "link_type: shared-root\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: reconstructed\n"
            "counter_cases:\n  - text: maybe not\n    sources:\n      - src-missing\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("src-missing" in issue.message and "counter_cases 0" in issue.message for issue in report.issues)


def test_empty_counter_cases_need_a_search_note(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: fixture-tradition-a\nto: fixture-tradition-b\n"
            "link_type: documented-borrowing\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: attested\ncounter_cases: []\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("counter_cases_search" in issue.message and "when and where" in issue.message for issue in report.issues)


def test_empty_counter_cases_with_search_note_pass(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: fixture-tradition-a\nto: fixture-tradition-b\n"
            "link_type: documented-borrowing\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: attested\n"
            + EMPTY_COUNTER_CASES
        ),
    )
    report = validate_root(tmp_path)
    assert report.issues == [], _text(report)


def test_empty_counter_cases_search_needs_when_and_where(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: fixture-tradition-a\nto: fixture-tradition-b\n"
            "link_type: documented-borrowing\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: attested\n"
            "counter_cases: []\ncounter_cases_search:\n  when: sometime\n  where: Fixture catalogue\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("ISO date" in issue.message for issue in report.issues)


def test_counter_cases_search_when_must_be_a_real_date(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: fixture-tradition-a\nto: fixture-tradition-b\n"
            "link_type: documented-borrowing\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: attested\n"
            "counter_cases: []\ncounter_cases_search:\n  when: \"2026-13-40\"\n  where: Fixture catalogue\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("ISO date" in issue.message or "2026-13-40" in issue.message for issue in report.issues)


def test_counter_cases_search_forbidden_when_list_is_not_empty(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: fixture-tradition-a\nto: fixture-tradition-b\n"
            "link_type: documented-borrowing\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: attested\n"
            "counter_cases:\n  - text: maybe not\n    sources:\n      - src-fixture\n"
            "counter_cases_search:\n  when: \"2026-12-03\"\n  where: Fixture catalogue\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("only allowed when counter_cases is empty" in issue.message for issue in report.issues)


def test_unverified_evidence_type_is_rejected(tmp_path: Path):
    _tradition(tmp_path)
    text = (tmp_path / "ideas/fixture-tradition-a.yaml").read_text(encoding="utf-8")
    (tmp_path / "ideas/fixture-tradition-a.yaml").write_text(
        text.replace("evidence_type: manuscript\n", "evidence_type: unverified\n"),
        encoding="utf-8",
    )
    report = validate_root(tmp_path)
    assert any("unverified" in issue.message for issue in report.issues)


def test_phase_before_tradition_first_attested_is_rejected(tmp_path: Path):
    _tradition(tmp_path, earliest=75)
    _phase(tmp_path, earliest=-500, latest=10)
    report = validate_root(tmp_path)
    assert any("before tradition" in issue.message and "first attested" in issue.message for issue in report.issues)


def test_phase_before_tradition_first_attested_allowed_with_reason(tmp_path: Path):
    _tradition(tmp_path, earliest=75)
    _phase(tmp_path, earliest=-500, latest=10, extra="date_exception_reason: composition is earlier than the first surviving manuscript\n")
    report = validate_root(tmp_path)
    assert report.issues == [], _text(report)


def test_phase_before_attested_after_composed_passes(tmp_path: Path):
    _tradition(
        tmp_path,
        earliest=1249,
        extra=(
            "composed:\n"
            "  earliest: 224\n"
            "  latest: 1000\n"
            "  confidence: contested\n"
            "  sources:\n"
            "    - src-fixture\n"
        ),
    )
    _phase(tmp_path, earliest=801, latest=1000)
    report = validate_root(tmp_path)
    assert report.issues == [], _text(report)


def test_phase_before_composed_is_rejected(tmp_path: Path):
    _tradition(
        tmp_path,
        earliest=1249,
        extra=(
            "composed:\n"
            "  earliest: 224\n"
            "  latest: 1000\n"
            "  confidence: contested\n"
            "  sources:\n"
            "    - src-fixture\n"
        ),
    )
    _phase(tmp_path, earliest=100, latest=200)
    report = validate_root(tmp_path)
    assert any(
        "composed earliest" in issue.message and "224" in issue.message
        for issue in report.issues
    )


def test_phase_before_composed_allowed_with_reason(tmp_path: Path):
    _tradition(
        tmp_path,
        earliest=1249,
        extra=(
            "composed:\n"
            "  earliest: 224\n"
            "  latest: 1000\n"
            "  confidence: contested\n"
            "  sources:\n"
            "    - src-fixture\n"
        ),
    )
    _phase(
        tmp_path,
        earliest=100,
        latest=200,
        extra="date_exception_reason: sourced exception for a genuinely odd case\n",
    )
    report = validate_root(tmp_path)
    assert report.issues == [], _text(report)


def test_composed_earliest_after_latest_is_rejected(tmp_path: Path):
    _tradition(
        tmp_path,
        earliest=1249,
        extra=(
            "composed:\n"
            "  earliest: 1000\n"
            "  latest: 224\n"
            "  confidence: contested\n"
            "  sources:\n"
            "    - src-fixture\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("composed.earliest must be <= composed.latest" in issue.message for issue in report.issues)


def test_composed_sources_must_resolve(tmp_path: Path):
    _tradition(
        tmp_path,
        earliest=1249,
        extra=(
            "composed:\n"
            "  earliest: 224\n"
            "  latest: 1000\n"
            "  confidence: contested\n"
            "  sources:\n"
            "    - src-missing\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("composed cites source ids that are not in sources/" in issue.message for issue in report.issues)


def test_phase_before_polity_start_is_rejected(tmp_path: Path):
    _tradition(tmp_path, earliest=-1000)
    _write(
        tmp_path,
        "polities/roman-empire.yaml",
        (
            "id: roman-empire\nname: Fixture Roman Empire\n"
            "earliest: -27\nlatest: 476\n"
            "sources:\n  - src-fixture\nconfidence: legendary\n"
        ),
    )
    _phase(tmp_path, earliest=-900, latest=-800, extra="polity_id: roman-empire\n")
    report = validate_root(tmp_path)
    assert any("outside polity 'roman-empire'" in issue.message for issue in report.issues)


def test_phase_past_polity_end_is_rejected(tmp_path: Path):
    _tradition(tmp_path, earliest=1)
    _write(
        tmp_path,
        "polities/icelandic-commonwealth.yaml",
        (
            "id: icelandic-commonwealth\nname: Fixture Icelandic Commonwealth\n"
            "earliest: 930\nlatest: 1262\n"
            "sources:\n  - src-fixture\nconfidence: legendary\n"
        ),
    )
    _phase(tmp_path, earliest=1, latest=5000, extra="polity_id: icelandic-commonwealth\n")
    report = validate_root(tmp_path)
    assert any("outside polity 'icelandic-commonwealth'" in issue.message for issue in report.issues)


def test_open_ended_phase_latest_unknown_is_accepted(tmp_path: Path):
    _tradition(tmp_path, earliest=10)
    _write(
        tmp_path,
        "ideas/phases/fixture-tradition-a-phase.yaml",
        (
            "id: fixture-tradition-a-phase\ntradition: fixture-tradition-a\n"
            "place:\n  region: Fixture region\n  confidence: attested\n"
            "earliest: 10\nlatest_unknown: true\n"
            "sources:\n  - src-fixture\nconfidence: attested\n"
        ),
    )
    report = validate_root(tmp_path)
    assert report.issues == [], _text(report)


def test_open_ended_phase_cannot_also_set_latest(tmp_path: Path):
    _tradition(tmp_path, earliest=10)
    _write(
        tmp_path,
        "ideas/phases/fixture-tradition-a-phase.yaml",
        (
            "id: fixture-tradition-a-phase\ntradition: fixture-tradition-a\n"
            "place:\n  region: Fixture region\n  confidence: attested\n"
            "earliest: 10\nlatest: 20\nlatest_unknown: true\n"
            "sources:\n  - src-fixture\nconfidence: attested\n"
        ),
    )
    report = validate_root(tmp_path)
    assert report.issues
    text = _text(report)
    assert "latest_unknown" in text or "latest" in text


def test_open_ended_phase_start_still_checked_against_polity(tmp_path: Path):
    _tradition(tmp_path, earliest=-1000)
    _write(
        tmp_path,
        "polities/roman-empire.yaml",
        (
            "id: roman-empire\nname: Fixture Roman Empire\n"
            "earliest: -27\nlatest: 476\n"
            "sources:\n  - src-fixture\nconfidence: legendary\n"
        ),
    )
    _write(
        tmp_path,
        "ideas/phases/fixture-tradition-a-phase.yaml",
        (
            "id: fixture-tradition-a-phase\ntradition: fixture-tradition-a\n"
            "place:\n  region: Fixture region\n  confidence: attested\n"
            "earliest: -900\nlatest_unknown: true\n"
            "polity_id: roman-empire\n"
            "sources:\n  - src-fixture\nconfidence: attested\n"
        ),
    )
    report = validate_root(tmp_path)
    assert any("outside polity 'roman-empire'" in issue.message for issue in report.issues)


def test_influence_alternatives_use_value_not_text(tmp_path: Path):
    _two_traditions(tmp_path)
    _write(
        tmp_path,
        "ideas/edges/fixture-edge.yaml",
        (
            "id: fixture-edge\nfrom: fixture-tradition-a\nto: fixture-tradition-b\n"
            "link_type: contested-influence\nearliest: 10\nlatest: 20\n"
            "sources:\n  - src-fixture\nconfidence: contested\n"
            "alternatives:\n  - text: old field name\n    sources:\n      - src-fixture\n"
            "counter_cases: []\n"
            "counter_cases_search:\n  when: \"2026-12-03\"\n  where: Fixture catalogue\n"
        ),
    )
    report = validate_root(tmp_path)
    assert report.issues
    assert "text" in _text(report) or "additional" in _text(report).lower() or "value" in _text(report)


def test_polity_parent_and_successors_must_resolve(tmp_path: Path):
    _polity(tmp_path)
    _write(
        tmp_path,
        "polities/fixture-child.yaml",
        (
            "id: fixture-child\nname: Fixture Child\nearliest: 1\nlatest: 1\n"
            "sources:\n  - src-fixture\nconfidence: legendary\n"
            "parent: missing-parent\nsuccessors:\n  - missing-successor\n"
        ),
    )
    report = validate_root(tmp_path)
    text = _text(report)
    assert "parent 'missing-parent' does not resolve to a polity" in text
    assert "successors 0 'missing-successor' does not resolve to a polity" in text


def test_polity_parent_and_successors_cannot_be_self(tmp_path: Path):
    _source(tmp_path)
    _write(
        tmp_path,
        "polities/fixture-polity.yaml",
        (
            "id: fixture-polity\nname: Fixture Polity\nearliest: 1\nlatest: 1\n"
            "sources:\n  - src-fixture\nconfidence: legendary\n"
            "parent: fixture-polity\nsuccessors:\n  - fixture-polity\n"
        ),
    )
    report = validate_root(tmp_path)
    text = _text(report)
    assert "parent must not point at the polity itself" in text
    assert "successors 0 must not point at the polity itself" in text


def test_polity_parent_and_successors_resolve_when_present(tmp_path: Path):
    _polity(tmp_path)
    _write(
        tmp_path,
        "polities/fixture-child.yaml",
        (
            "id: fixture-child\nname: Fixture Child\nearliest: 1\nlatest: 1\n"
            "sources:\n  - src-fixture\nconfidence: legendary\n"
            "parent: fixture-polity\n"
        ),
    )
    report = validate_root(tmp_path)
    assert report.issues == [], _text(report)


def test_century_starts_use_mathematical_floor():
    assert century_starts(-150, -150) == [-200]
    assert century_starts(-100, -1) == [-100]
    assert century_starts(1, 100) == [0, 100]
    assert century_starts(-50, 50) == [-100, 0]
    assert century_starts(9000, 9001) == [9000]
    assert century_starts(-450, -400) == [-500, -400]


def test_bundle_of_the_repository_keeps_examples_apart(tmp_path: Path):
    output = tmp_path / "dist"
    assert bundle_main(["--root", str(REPO), "--output", str(output), "--generated-at", "2026-11-14T00:00:00Z"]) == 0
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["format"] == "chronoglobe-bundle"
    assert manifest["version"] == "0.1.0"
    assert manifest["generated_at"] == "2026-11-14T00:00:00Z"
    data_records = validate_root(REPO).documents
    assert manifest["counts"]["records"] == len(data_records)
    assert manifest["counts"]["examples"] == len(EXAMPLE_IDS)
    assert manifest["fact_url_template"] == "https://chronoglobe.si/f/{id}@{version}"
    paths = [item["path"] for item in manifest["bundles"]]
    assert paths
    example_paths = [path for path in paths if path.endswith(".examples.json")]
    assert example_paths
    for item in manifest["bundles"]:
        assert item["example"] is item["path"].endswith(".examples.json"), item["path"]
        records = json.loads((output / item["path"]).read_text(encoding="utf-8"))["records"]
        ids = {record["id"] for record in records}
        if item["example"]:
            assert ids <= EXAMPLE_IDS, item["path"]
        else:
            assert ids.isdisjoint(EXAMPLE_IDS), item["path"]
    assert not any(path.startswith("borders/gpl/") for path in paths)
    population = json.loads((output / "layers/population/c9000.examples.json").read_text(encoding="utf-8"))
    ids = {record["id"] for record in population["records"]}
    assert ids == {"examplemere-population"}
    assert "examplemere-governance" not in ids
    assert population["records"][0]["fact_url"] == "https://chronoglobe.si/f/examplemere-population@0.1.0"
    assert all(not key.startswith("_") for record in population["records"] for key in record)
    fact = next(item for item in manifest["facts"] if item["id"] == "examplemere")
    assert fact["fact_url"] == "https://chronoglobe.si/f/examplemere@0.1.0"
    border = json.loads((output / "borders/ccby/c9000.examples.json").read_text(encoding="utf-8"))
    assert border["license"] == "CC-BY-4.0"
    assert border["records"][0]["document"]["geometry"]["type"] == "Polygon"
    identities = json.loads((output / "ideas/traditions.examples.json").read_text(encoding="utf-8"))
    assert {record["id"] for record in identities["records"]} == {
        "example-tradition-north",
        "example-tradition-south",
    }
    c9000 = json.loads((output / "ideas/phases/c9000.examples.json").read_text(encoding="utf-8"))
    assert {record["id"] for record in c9000["records"]} == {
        "example-tradition-north-examplemere",
        "example-tradition-south-examplemere",
        "example-tradition-south-open",
    }
    c9100 = json.loads((output / "ideas/phases/c9100.examples.json").read_text(encoding="utf-8"))
    assert {record["id"] for record in c9100["records"]} == {
        "example-tradition-north-examplehaven",
    }
    c9200 = json.loads((output / "ideas/phases/c9200.examples.json").read_text(encoding="utf-8"))
    assert {record["id"] for record in c9200["records"]} == {"example-tradition-north-examplehaven"}
    for century in ("c9100", "c9200"):
        body = json.loads((output / f"ideas/phases/{century}.examples.json").read_text(encoding="utf-8"))
        assert "example-tradition-south-open" not in {record["id"] for record in body["records"]}
    assert not (output / "ideas/c9000.examples.json").exists()


def test_good_fixture_bundle_splits_centuries_and_licenses(tmp_path: Path):
    bundle = build_bundle(GOOD, generated_at="2026-11-14T00:00:00Z")
    manifest = bundle.manifest
    assert manifest["generated_at"] == "2026-11-14T00:00:00Z"
    assert manifest["version"] == "0.0.0"
    assert manifest["counts"]["examples"] == 0
    assert manifest["counts"]["by_kind"]["layer"] == 4
    population = [item for item in manifest["bundles"] if item["layer"] == "population"]
    assert {item["century_start"] for item in population} == {-500, -400}
    assert all(item["license"] == "CC-BY-4.0" for item in population)
    gpl = next(item for item in manifest["bundles"] if item["layer"] == "borders-gpl")
    ccby = next(item for item in manifest["bundles"] if item["layer"] == "borders-ccby")
    assert gpl["license"] == "GPL-3.0"
    assert ccby["license"] == "CC-BY-4.0"
    assert gpl["path"].startswith("borders/gpl/")
    assert ccby["path"].startswith("borders/ccby/")
    phase_bundles = [item for item in manifest["bundles"] if item["layer"] == "ideas/phases"]
    assert {item["century_start"] for item in phase_bundles} == {-100, 0}
    identities = json.loads(bundle.files["ideas/traditions.json"])
    assert {record["id"] for record in identities["records"]} == {
        "fixture-tradition-a",
        "fixture-tradition-b",
    }
    ccby_body = json.loads(bundle.files[ccby["path"]])
    assert ccby_body["records"][0]["document"]["geometry"]["type"] == "Polygon"
    assert "examplemere" not in {item["id"] for item in manifest["facts"]}
    output = tmp_path / "dist"
    assert bundle_main(["--root", str(GOOD), "--output", str(output)]) == 0
    assert (output / "manifest.json").is_file()
    assert (output / gpl["path"]).is_file()


def test_bundle_refuses_an_invalid_tree(tmp_path: Path):
    output = tmp_path / "dist"
    bad = FIXTURES / "bad" / "yaml-no-trap"
    assert bundle_main(["--root", str(bad), "--output", str(output)]) == 1
    assert not output.exists()
    with pytest.raises(ValidationFailed):
        build_bundle(bad)


def test_dist_is_gitignored():
    ignore = (REPO / ".gitignore").read_text(encoding="utf-8")
    assert "dist/" in ignore.splitlines()


def _fresh_border(root: Path, ring: str, *, geometry: bool = True) -> None:
    _write(
        root,
        "sources/src-fixture-sketch.yaml",
        (
            "id: src-fixture-sketch\nauthors:\n  - Fixture Author\n"
            'title: "Fixture fresh sketch, not a real map"\nyear: 2026\n'
            'url: "https://example.invalid/fixture-sketch"\nlicense: CC-BY-4.0\n'
            "dataset: fresh-drawn\n"
        ),
    )
    _write(
        root,
        "polities/fixture-polity.yaml",
        (
            "id: fixture-polity\nname: Fixture Polity\nearliest: 1\nlatest: 1\n"
            "sources:\n  - src-fixture-sketch\nconfidence: legendary\n"
        ),
    )
    geometry_block = (
        "geometry:\n  type: Polygon\n  coordinates:\n    - " + ring + "\n" if geometry else ""
    )
    _write(
        root,
        "borders/ccby/fixture-border.yaml",
        (
            "id: fixture-border\npolity: fixture-polity\nyear: 1\nearliest: 1\nlatest: 1\n"
            "sources:\n  - src-fixture-sketch\nconfidence: legendary\n"
            "provenance: fresh-drawn\nderived_from_gpl: false\n"
            "fresh_source: src-fixture-sketch\n" + geometry_block
        ),
    )


def _contact(root: Path, body: str, name: str = "fixture-contact") -> None:
    _write(root, f"contacts/{name}.yaml", f"id: {name}\n" + body)


CONTACT_BODY = (
    "kind: trade-route\n"
    "from:\n  region: Fixture Coast\n  polity_id: fixture-polity\n  confidence: legendary\n"
    "to:\n  coordinates: [10.0, 20.0]\n  confidence: legendary\n"
    "earliest: 1\nlatest: 1\n"
    "sources:\n  - src-fixture\nconfidence: legendary\n"
    'note: "Fixture. Not a historical claim."\n'
)


def test_contact_is_accepted(tmp_path: Path):
    _polity(tmp_path)
    _contact(tmp_path, CONTACT_BODY)
    report = validate_root(tmp_path)
    assert report.issues == [], _text(report)
    assert {doc.path: doc.kind for doc in report.documents}["contacts/fixture-contact.yaml"] == "contact"


def test_contact_latest_unknown_is_accepted_and_goes_in_one_century(tmp_path: Path):
    _polity(tmp_path)
    _contact(tmp_path, CONTACT_BODY.replace("latest: 1\n", "latest_unknown: true\n"))
    report = validate_root(tmp_path)
    assert report.issues == [], _text(report)
    bundle = build_bundle(tmp_path)
    assert [path for path in bundle.files if path.startswith("contacts/")] == ["contacts/c0.json"]


def test_contact_needs_latest_or_latest_unknown(tmp_path: Path):
    _polity(tmp_path)
    _contact(tmp_path, CONTACT_BODY.replace("latest: 1\n", ""))
    assert "'latest' is a required property" in _text(validate_root(tmp_path))
    _contact(tmp_path, CONTACT_BODY.replace("latest: 1\n", "latest: 1\nlatest_unknown: true\n"))
    assert "latest_unknown cannot be set together with latest" in _text(validate_root(tmp_path))


def test_contact_kind_is_closed(tmp_path: Path):
    _polity(tmp_path)
    _contact(tmp_path, CONTACT_BODY.replace("kind: trade-route", "kind: influence"))
    assert "is not one of" in _text(validate_root(tmp_path))


def test_contact_polity_must_resolve_and_overlap(tmp_path: Path):
    _polity(tmp_path, earliest=1, latest=1)
    _contact(tmp_path, CONTACT_BODY.replace("polity_id: fixture-polity", "polity_id: nowhere-polity"))
    assert "from polity_id 'nowhere-polity' does not resolve" in _text(validate_root(tmp_path))
    _contact(tmp_path, CONTACT_BODY.replace("earliest: 1\nlatest: 1", "earliest: 5\nlatest: 9"))
    assert "does not overlap the contact's years" in _text(validate_root(tmp_path))


def test_contact_ends_must_differ_and_be_on_the_globe(tmp_path: Path):
    _polity(tmp_path)
    same = CONTACT_BODY.replace(
        "to:\n  coordinates: [10.0, 20.0]\n",
        "to:\n  region: Fixture Coast\n  polity_id: fixture-polity\n",
    )
    _contact(tmp_path, same)
    assert "from and to must be different places" in _text(validate_root(tmp_path))
    _contact(tmp_path, CONTACT_BODY.replace("[10.0, 20.0]", "[200.0, 20.0]"))
    assert "to longitude must be between -180 and 180" in _text(validate_root(tmp_path))


def test_contact_sources_must_resolve(tmp_path: Path):
    _polity(tmp_path)
    _contact(tmp_path, CONTACT_BODY.replace("  - src-fixture\n", "  - src-missing\n"))
    assert "contact 'fixture-contact' cites source ids that are not in sources/" in _text(
        validate_root(tmp_path)
    )
