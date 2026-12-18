# Ideas layer (traditions, phases, and influence edges)

Schema and validation only. Nothing here changes the public site renderer. Example records under `examples/ideas/` are illustrations (`example: true`, year 9000), not historical claims.

## Records

- `ideas/<id>.yaml` — the **identity** of a tradition (a religion, school, text-tradition, or pattern). Shared fields such as `kind`, `name`, `own_origin_account`, `traditional_founding`, and `earliest_attested` live here.
- `ideas/phases/<id>.yaml` — one **dated place-and-phase** of that tradition. Several phases may share one tradition id. Christianity in Rome in 300 CE is a different record from Christianity in Armenia. Each phase has its own `place`, `earliest`, and either a `latest` year or `latest_unknown: true` when the end is not known (do not invent an end date). Optional `polity_id`.
- `ideas/edges/<id>.yaml` — an `influence` edge between two tradition identities.

Date fields follow the rest of the atlas: negative years are BCE. A tradition's `earliest_attested` is the earliest dated evidence of the tradition as a whole and is never merged with `traditional_founding`. An optional `composed` object records when the text or doctrine was composed (`earliest`, `latest`, `confidence`, `sources`, and optional `alternatives` using `value` and `note`). `composed.earliest` must be less than or equal to `composed.latest`, and its sources must resolve. When `earliest_attested_confidence` is `estimate`, `earliest_attested_low` is the first-attested bound used in checks. `traditional` is a confidence label only on `traditional_founding` and `own_origin_account`, never on the record as a whole.

`evidence_type` has no placeholder value; `unverified` is not allowed. On a tradition identity the field is required. On a phase it may be omitted.

A phase's dates must fall on or after the tradition's `composed.earliest` when that field is present, otherwise on or after the first-attested bound, and, when `polity_id` is set, inside that polity's `earliest`–`latest`. If they do not, the phase must carry a non-empty `date_exception_reason`, kept for genuinely odd cases, not for the usual gap between composition and the oldest manuscript. When `latest_unknown` is true, only `earliest` is checked against those bounds; the unknown end is not treated as an infinite year and is not invented.

A closed phase is bundled across its own `earliest`–`latest` span. An open-ended phase (`latest_unknown: true`) is placed only in the century of `earliest`; later centuries are not projected. Add another dated phase when a later bound is known. Tradition identities themselves are listed once in `ideas/traditions.json` and are not century-sliced.

## Phase changes

A phase may list `next`: the phase or phases that followed it. Each entry names the following `phase` (it must resolve and must not be the phase itself), the kind of `change` (`adopted`, `weakened`, `replaced`, `banned`, `revived`), the change's own `earliest` and `latest`, its own `sources` and one `confidence` label. The change's dates are not the phase's end: a custom can weaken over a century while the old phase is still recorded. A change that ends before its phase begins is refused.

## Influence types

Each edge must cite at least one source in `sources/`.

| `link_type` | Confidence | Direction |
|---|---|---|
| `documented-borrowing` | `attested` or `scholarly-consensus` | `from` influenced `to` |
| `contested-influence` | `contested`, and at least one `alternatives[]` or `counter_cases[]` entry | `from` is the claimed direction |
| `shared-root` | `reconstructed` or `estimate` | `from` / `to` alphabetical, no direction |
| `parallel-only` | `reconstructed` or `estimate` | `from` / `to` alphabetical, no direction |

`from` and `to` must resolve to tradition identity ids. Nested source slugs (accounts, concepts, state backing, counter-cases) must also resolve. A phase's `tradition` field must resolve to a tradition identity. `state_backing[].polity` and `polity_id` must resolve to a polity.

`alternatives` on edges use `value`, the same field name as alternatives on traditions and on other atlas facts.

`counter_cases` is required on every edge. An empty list is allowed only with `counter_cases_search`, which must give `when` as a real ISO date (`YYYY-MM-DD`) and `where` as where the search was done, so "none found" is never confused with "never looked". `counter_cases_search` is forbidden when the list is not empty.

## External atlas cards

`external_atlas_cards` holds consequence-atlas card ids (for example `x.relig.*`). These point outside this repository and are **not** resolved here. There is no in-repo card registry.

## Polity relations

A polity may optionally name a `parent` (umbrella or predecessor polity) and `successors` (a list of successor polity ids). Each id must resolve under `polities/` and must not point at the polity itself.

## What is not in this change

Historian's worked examples, bibliography and new polity ids are not committed here. They will follow in a later change, after Historian adjusts them to these rules and reviews the head, and after Sajjad says yes. No `null` or `unverified` placeholders go into the data.
