# Ideas layer (traditions and influence edges)

Schema and validation only. Nothing here changes the public site renderer. Example records under `examples/ideas/` are illustrations (`example: true`, year 9000), not historical claims.

## Records

- `ideas/<id>.yaml` — a `tradition`: a religion, school, text-tradition, or pattern.
- `ideas/edges/<id>.yaml` — an `influence` edge between two traditions.

Date fields follow the rest of the atlas: negative years are BCE. A tradition's `earliest_attested` is the earliest dated evidence and is never merged with `traditional_founding` (the date the tradition itself gives). `traditional` is a confidence label only on `traditional_founding` and `own_origin_account`, never on the record as a whole.

## Influence types

Each edge must cite at least one source in `sources/`.

| `link_type` | Confidence | Direction |
|---|---|---|
| `documented-borrowing` | `attested` or `scholarly-consensus` | `from` influenced `to` |
| `contested-influence` | `contested`, and at least one `alternatives[]` or `counter_cases[]` entry | `from` is the claimed direction |
| `shared-root` | `reconstructed` or `estimate` | `from` / `to` alphabetical, no direction |
| `parallel-only` | `reconstructed` or `estimate` | `from` / `to` alphabetical, no direction |

`from` and `to` must resolve to tradition ids. Nested source slugs (accounts, concepts, state backing, counter-cases) must also resolve. `state_backing[].polity` and `polity_id` must resolve to a polity.

## What is not in this change

Historian drafted five worked records (Roman Mithraism, early Christianity, the Arda Viraf hell vision, Snorri's Gylfaginning, and a twelve-lunations pattern, plus three edges) in a local design note. They are **not** copied into this repository.

They do not validate as written, and several cells were marked unverified or "do not enter a date from this draft". Filling the gaps would mean inventing facts or sources, which this repo does not do. In particular:

- None of the cited source slugs yet exist as Chronoglobe `sources/<slug>.yaml` records (the atlas source schema needs authors, title, year, and a publisher, DOI, or URL).
- Several required fields are null, set to the word `unverified`, or omitted, including top-level `sources` and some `earliest_attested` dates.
- Some nested `sources` arrays are empty.
- `confidence: unverified` is not a legal label.
- Historian asked that Justin's dates be confirmed before commit, and that no date be entered for the Arda Viraf text from the draft.

Those records can be added in a later PR once the source bibliography exists and Historian has filled the required fields.

## Polity ids still needed for later `state_backing`

Checked on this branch and in the live site registry (`chronoglobe` `data/polities.json`):

- Present in this atlas repo: `achaemenid`, `sasanian`, `abbasid` (among others).
- Live site only, not in this repo: `eu-roman-republic` (−509 to −27), `eu-western-roman-empire` (286–476), `eu-byzantine` (395–1453). There is no single "Roman Empire" id covering the principate or the empire as a whole.
- Missing in both: Second Temple Judea; medieval Iceland; Norse states as a group. Live-site `judah` ends in −587 (First Temple / kingdom period), which is not Second Temple Judea.

No stub polities were added here. A polity record still needs sourced `earliest` / `latest` bounds and at least one `sources/` entry. Dates and sources were not invented, and no geometry was added.
