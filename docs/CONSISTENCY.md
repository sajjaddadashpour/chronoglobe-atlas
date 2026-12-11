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

**Ongoing records have an open end.** Today `latest` holds 2026, the year of the data pass, for the
Islamic Republic, both Koreas and their current leaders and capitals. That is not an end date, so the
checker reads a record as ongoing if it has `ongoing: true` (schema v0.2 proposal 4) or its note says
"Ongoing." or "Ongoing:" (the Iran and Korea passes write it differently), and treats its end as open. A ruler starting in 2027 under an ongoing polity is fine.

**Year numbering is historical.** There is no year 0: -1 is 1 BCE and the next year is 1 CE. Lengths
of time are counted that way, so -1 to 1 is one year apart (astronomical numbering would say two).

**Nothing is skipped silently.** A record with no whole-year `earliest` or `latest` (and not marked
ongoing) cannot be placed on the line, so it is listed under "Not checked" with what it holds.

## Outcomes

| Outcome | Meaning | Fails the run |
|---|---|---|
| contradiction | false for every reading, every record involved firm | yes, unless listed in `verify/consistency-baseline.json` |
| possible | true for some readings, or a record's dates are not firm | no |
| needs a label | a legal historical state the schema cannot name yet | no |
| not checked | a record with a missing or non-whole-year bound | no |
| source agreement | a record whose sources give more than one reading, each shown with its sources | no |

Contradictions in v0:
- a firm record that starts after it ends under every reading (a soft-labelled one is possible).

Needs a label in v0:
- a ruler or capital whose dates fall outside its polity's span. A label would say why: proclaimed
  before the conventional start (Cyrus II as king of Anshan before 550 BCE), an office in a predecessor
  state, a rival claimant or a restoration (Bessus, Buyeo Pung), in exile, titular, or the record
  belongs to another polity. The role field in schema v0.2 proposal 10 is how these get said;
- a polity whose `successors` entry starts before the polity itself under every reading. A successor
  can be older than what it absorbs (Muscovy and Kazan, a dynasty that rose as a vassal), so until
  v0.2 has a relation type this is a label, not a contradiction;
- two firm rulers of one polity with the same title whose reigns certainly overlap by more than one
  year (co-rule, regency, an acting holder, rival claimants, approximate dates). If either record is
  soft-labelled, the overlap is reported as possible.

Also reported as possible: a date of 0, which this atlas's convention does not have (-1 is 1 BCE).

## Not in v0

These need fields or data the atlas does not have yet: a flag for dates converted from another
calendar (Hijri, Julian, regnal years, Chinese and Korean era names); geometry checks against
borders (overlaps without a contested label, borders over open sea, a capital inside its polity's
border that year), which need capital coordinates and borders in this repository; and relative or
synchronism dating. Checks are also pairwise only (a record against its polity, a successor pair, two
rulers): pairwise agreement does not prove a whole network of dates agrees, so v0 can miss a
contradiction that only shows across three or more records, but it cannot invent one.
