"""Consistency checker v0: do the atlas records agree with each other?

This reports consistency between records, never accuracy. A consistent atlas can still be wrong;
that is the Historian's evidence half, not this file's job.

Every date is treated as an interval. Each record gives a set of candidate years for its start and
for its end:

- the record's own ``earliest`` and ``latest``;
- for a ``contested`` record, every year in its ``alternatives`` (``low``, ``high``, ``value_low``,
  ``value_high``);
- for an ``estimate`` record, its ``low`` and ``high``.

v0 has no per-bound fields yet (schema v0.2 proposals 1 and 2 add them). Until then an alternative
year is counted as a reading of whichever bound it is nearer to. That stand-in is written into every
report so nobody mistakes it for a per-bound label.

Records labelled ``estimate``, ``reconstructed`` or ``legendary`` state that their dates are not firm,
so a conflict that involves one of them is reported as possible, never as a contradiction.

Three outcomes, as the Board's review asked:

- consistent: true for every reading;
- possible: true for some readings and false for others, or a soft-labelled record is involved;
- contradiction: false for every reading, and every record involved is firm.

Contradictions (these fail the run):

- a record whose start comes after its end under every reading;
- a polity whose ``successors`` entry certainly starts before the polity itself starts.

Reported without failing:

- outside its polity: a ruler or capital whose dates fall outside its polity's span (an Allen-style
  *during* check over interval bounds). This is not called a contradiction, because a ruler can
  legitimately sit outside the span the atlas gives the polity: a founder before the conventional
  start, a king in exile, a titular shah under a later dynasty. v0 has no role field to say which
  (schema v0.2 proposal 10), so these are listed for a label;
- overlaps: two rulers of one polity with the same title whose reigns certainly overlap by more than
  one year (co-rule, regency and rival claimants are legal states, but need a label);
- year 0: a date of 0 under a convention that has no year 0 (-1 is 1 BCE);
- source agreement: every record whose sources give more than one reading, with each reading and its
  sources, so a disagreement is shown, not picked silently.

Usage::

    python3 -m verify.consistency                     # print a summary, exit 1 on new contradictions
    python3 -m verify.consistency --report out.md     # also write the full Markdown report
    python3 -m verify.consistency --json out.json     # also write the findings as JSON

Contradictions already listed in ``verify/consistency-baseline.json`` are reported but do not fail.
A new one fails, so the list can only shrink by fixing records.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

SOFT_LABELS = {"estimate", "reconstructed", "legendary"}
FIRM_LABELS = {"attested", "scholarly-consensus", "contested"}
BASELINE_NAME = "consistency-baseline.json"
STAND_IN_NOTE = (
    "v0 stand-in: an alternative year counts as a reading of whichever bound (start or end) it is "
    "nearer to, until schema v0.2 gives each bound its own field."
)


@dataclass
class Span:
    """Candidate years for a record's start and end."""

    starts: list[int]
    ends: list[int]
    label: str | None

    @property
    def start_lo(self) -> int:
        return min(self.starts)

    @property
    def start_hi(self) -> int:
        return max(self.starts)

    @property
    def end_lo(self) -> int:
        return min(self.ends)

    @property
    def end_hi(self) -> int:
        return max(self.ends)

    @property
    def soft(self) -> bool:
        return self.label in SOFT_LABELS

    def text(self) -> str:
        def rng(lo: int, hi: int) -> str:
            return str(lo) if lo == hi else f"{lo}..{hi}"

        return f"start {rng(self.start_lo, self.start_hi)}, end {rng(self.end_lo, self.end_hi)}"


@dataclass
class Record:
    kind: str
    id: str
    path: str
    polity: str | None
    title: str | None
    span: Span
    readings: list[dict] = field(default_factory=list)
    successors: list[str] = field(default_factory=list)


@dataclass
class Finding:
    check: str
    outcome: str  # consistent | possible | contradiction | label-needed | report
    path: str
    id: str
    message: str
    key: str


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _numbers(item: dict, names: tuple[str, ...]) -> list[int]:
    out = []
    for name in names:
        value = item.get(name)
        if _is_int(value):
            out.append(value)
        elif isinstance(value, float) and value.is_integer():
            out.append(int(value))
    return out


def span_of(data: dict) -> Span | None:
    earliest, latest = data.get("earliest"), data.get("latest")
    if not (_is_int(earliest) and _is_int(latest)):
        return None
    starts, ends = [earliest], [latest]
    label = data.get("confidence")

    def place(year: int) -> None:
        if abs(year - earliest) <= abs(year - latest):
            starts.append(year)
        else:
            ends.append(year)

    if label == "estimate":
        for year in _numbers(data, ("low", "high")):
            place(year)
    for alt in data.get("alternatives") or []:
        if isinstance(alt, dict):
            for year in _numbers(alt, ("low", "high", "value_low", "value_high")):
                place(year)
    return Span(starts=starts, ends=ends, label=label if isinstance(label, str) else None)


def readings_of(data: dict) -> list[dict]:
    """Every reading a record gives, each with its own sources, for the source-agreement report."""
    alts = data.get("alternatives") or []
    if not alts:
        return []
    out = [
        {
            "reading": f"{data.get('earliest')} to {data.get('latest')}",
            "label": data.get("confidence"),
            "sources": list(data.get("sources") or []),
        }
    ]
    for alt in alts:
        if not isinstance(alt, dict):
            continue
        years = _numbers(alt, ("low", "high", "value_low", "value_high"))
        text = alt.get("value")
        if text is None and years:
            text = " to ".join(str(y) for y in sorted(set(years)))
        out.append({"reading": str(text), "label": "alternative", "sources": list(alt.get("sources") or [])})
    return out


def load_records(root: Path) -> list[Record]:
    records: list[Record] = []
    for kind, folder in (("polity", "polities"), ("ruler", "rulers"), ("capital", "capitals")):
        base = root / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("example") is True:
                continue
            span = span_of(data)
            if span is None:
                continue
            records.append(
                Record(
                    kind=kind,
                    id=str(data.get("id", path.stem)),
                    path=path.relative_to(root).as_posix(),
                    polity=data.get("polity") if kind != "polity" else data.get("id"),
                    title=data.get("title"),
                    span=span,
                    readings=readings_of(data),
                    successors=[x for x in (data.get("successors") or []) if isinstance(x, str)],
                )
            )
    return records


def within(child: Span, parent: Span) -> str:
    """Is the child interval inside the parent interval? consistent | possible | contradiction."""
    always = child.start_lo >= parent.start_hi and child.end_hi <= parent.end_lo
    sometimes = child.start_hi >= parent.start_lo and child.end_lo <= parent.end_hi
    if always:
        return "consistent"
    if sometimes or child.soft or parent.soft:
        return "possible"
    return "outside"


def check(root: Path) -> list[Finding]:
    records = load_records(root)
    polities = {r.id: r for r in records if r.kind == "polity"}
    findings: list[Finding] = []

    for rec in records:
        if rec.kind == "polity" or rec.polity not in polities:
            continue
        parent = polities[rec.polity]
        outcome = within(rec.span, parent.span)
        if outcome == "consistent":
            continue
        if outcome == "outside":
            outcome = "label-needed"
        why = ""
        if outcome == "possible" and (rec.span.soft or parent.span.soft):
            soft = rec if rec.span.soft else parent
            why = f"; {soft.id} is labelled {soft.span.label}, so its dates are not firm"
        findings.append(
            Finding(
                check=f"{rec.kind}-outside-polity",
                outcome=outcome,
                path=rec.path,
                id=rec.id,
                message=(
                    f"{rec.kind} {rec.id} ({rec.span.text()}) "
                    + ("falls outside" if outcome == "label-needed" else "may fall outside")
                    + f" polity {parent.id} ({parent.span.text()}){why}"
                    + ("; a role label (founder before the start, in exile, titular) would say why"
                       if outcome == "label-needed" else "")
                ),
                key=f"{rec.kind}-outside-polity:{rec.id}",
            )
        )

    for rec in records:
        if rec.span.start_lo > rec.span.end_hi and not rec.span.soft:
            findings.append(
                Finding(
                    check="start-after-end",
                    outcome="contradiction",
                    path=rec.path,
                    id=rec.id,
                    message=f"{rec.id} starts after it ends under every reading ({rec.span.text()})",
                    key=f"start-after-end:{rec.id}",
                )
            )

    for rec in records:
        if rec.kind != "polity":
            continue
        for succ_id in rec.successors:
            succ = polities.get(succ_id)
            if succ is None:
                continue
            if succ.span.start_hi < rec.span.start_lo:
                outcome = "possible" if (succ.span.soft or rec.span.soft) else "contradiction"
                findings.append(
                    Finding(
                        check="successor-before-predecessor",
                        outcome=outcome,
                        path=rec.path,
                        id=rec.id,
                        message=(
                            f"successor {succ.id} ({succ.span.text()}) starts before its predecessor "
                            f"{rec.id} ({rec.span.text()}) under every reading"
                        ),
                        key=f"successor-before-predecessor:{rec.id}:{succ.id}",
                    )
                )

    by_polity: dict[tuple[str, str], list[Record]] = {}
    for rec in records:
        if rec.kind == "ruler" and rec.polity and rec.title:
            by_polity.setdefault((rec.polity, rec.title), []).append(rec)
    for (polity, title), group in sorted(by_polity.items()):
        group.sort(key=lambda r: (r.span.start_lo, r.id))
        for i, a in enumerate(group):
            for b in group[i + 1 :]:
                if b.span.start_lo > a.span.end_hi:
                    break
                certain_overlap = min(a.span.end_lo, b.span.end_lo) - max(a.span.start_hi, b.span.start_hi)
                if certain_overlap > 1:
                    findings.append(
                        Finding(
                            check="reign-overlap",
                            outcome="label-needed",
                            path=b.path,
                            id=b.id,
                            message=(
                                f"{a.id} ({a.span.text()}) and {b.id} ({b.span.text()}) both hold "
                                f"'{title}' of {polity} for at least {certain_overlap} years: co-rule, "
                                "regency or rival claimants are legal but need a label"
                            ),
                            key=f"reign-overlap:{a.id}:{b.id}",
                        )
                    )

    for rec in records:
        if 0 in rec.span.starts or 0 in rec.span.ends:
            findings.append(
                Finding(
                    check="year-zero",
                    outcome="possible",
                    path=rec.path,
                    id=rec.id,
                    message=f"{rec.id} uses year 0, which this atlas's convention does not have (-1 is 1 BCE)",
                    key=f"year-zero:{rec.id}",
                )
            )

    for rec in records:
        if len(rec.readings) > 1:
            parts = "; ".join(
                f"{r['reading']} [{r['label']}; {', '.join(r['sources']) or 'no source'}]" for r in rec.readings
            )
            findings.append(
                Finding(
                    check="source-agreement",
                    outcome="report",
                    path=rec.path,
                    id=rec.id,
                    message=f"{rec.id}: {parts}",
                    key=f"source-agreement:{rec.id}",
                )
            )
    return findings


def load_baseline(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    return {item["key"] for item in data.get("contradictions", [])}


def markdown(findings: list[Finding], baseline: set[str]) -> str:
    groups = {
        "contradiction": "Contradictions (false for every reading, both records firm)",
        "possible": "Possible conflicts (true for some readings, or a record's dates are not firm)",
        "label-needed": "Needs a label (outside its polity's span, or reigns that overlap)",
        "report": "Source agreement (records whose sources give more than one reading)",
    }
    lines = [
        "# Consistency report",
        "",
        "Generated by `python3 -m verify.consistency`. It reports whether records agree with each other,",
        "never whether they are accurate.",
        "",
        f"_{STAND_IN_NOTE}_",
        "",
        "| Outcome | Count |",
        "|---|---:|",
    ]
    for key, title in groups.items():
        lines.append(f"| {title.split(' (')[0]} | {sum(1 for f in findings if f.outcome == key)} |")
    for key, title in groups.items():
        items = [f for f in findings if f.outcome == key]
        lines += ["", f"## {title}", ""]
        if not items:
            lines.append("None.")
            continue
        for f in items:
            mark = " (known, in baseline)" if key == "contradiction" and f.key in baseline else ""
            lines.append(f"- `{f.path}`: {f.message}{mark}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--report", type=Path, help="write the full Markdown report here")
    parser.add_argument("--json", type=Path, help="write the findings as JSON here")
    parser.add_argument("--baseline", type=Path, help=f"default: verify/{BASELINE_NAME}")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    baseline = load_baseline(args.baseline or root / "verify" / BASELINE_NAME)
    findings = check(root)
    if args.report:
        args.report.write_text(markdown(findings, baseline), encoding="utf-8")
    if args.json:
        args.json.write_text(
            json.dumps({"note": STAND_IN_NOTE, "findings": [asdict(f) for f in findings]}, indent=1) + "\n",
            encoding="utf-8",
        )

    counts = {k: sum(1 for f in findings if f.outcome == k) for k in ("contradiction", "possible", "label-needed", "report")}
    print(
        f"consistency: {counts['contradiction']} contradictions, {counts['possible']} possible, "
        f"{counts['label-needed']} to label, {counts['report']} records with more than one reading"
    )
    new = [f for f in findings if f.outcome == "contradiction" and f.key not in baseline]
    for f in new:
        print(f"NEW CONTRADICTION {f.path}: {f.message}")
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
