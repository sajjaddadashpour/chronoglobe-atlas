# Consistency checker v0

`python3 -m verify.consistency` (or `make consistency`) asks one question: do the records agree with
each other? It never asks whether they are true. A consistent atlas can still be consistently wrong;
checking each fact against its cited sources stays with the Historian's review.

## Dates are intervals

Each record gives candidate years for its start and its end: its own `earliest` and `latest`, the
years in its `alternatives` when it is `contested`, and `low` and `high` when it is an `estimate`.
A check passes, fails or may pass depending on which readings you take.

v0 stand-in: the schema has no per-bound fields yet, so an alternative year counts as a reading of
whichever bound (start or end) it is nearer to. Schema v0.2 proposals 1 and 2 (separate start and end
bounds, labels per bound) replace this guess with data. The stand-in is printed on every report.

Records labelled `estimate`, `reconstructed` or `legendary` say their dates are not firm, so a conflict
that involves one is reported as possible, never as a contradiction.

## Outcomes

| Outcome | Meaning | Fails the run |
|---|---|---|
| contradiction | false for every reading, every record involved firm | yes, unless listed in `verify/consistency-baseline.json` |
| possible | true for some readings, or a record's dates are not firm | no |
| needs a label | a legal historical state the schema cannot name yet | no |
| source agreement | a record whose sources give more than one reading, each shown with its sources | no |

Contradictions in v0:
- a record that starts after it ends under every reading;
- a polity whose `successors` entry starts before the polity itself under every reading.

Needs a label in v0:
- a ruler or capital whose dates fall outside its polity's span. A founder before the conventional
  start, a king in exile and a titular shah under a later dynasty are all real; the role field in
  schema v0.2 proposal 10 is how they get said;
- two rulers of one polity with the same title whose reigns certainly overlap by more than one year
  (co-rule, regency, rival claimants).

Also reported as possible: a date of 0, which this atlas's convention does not have (-1 is 1 BCE).

## Not in v0

These need fields or data the atlas does not have yet: a flag for dates converted from another
calendar (Hijri, Julian, regnal years, Chinese and Korean era names); geometry checks against
borders (overlaps without a contested label, borders over open sea, a capital inside its polity's
border that year), which need capital coordinates and borders in this repository; and relative or
synchronism dating.
