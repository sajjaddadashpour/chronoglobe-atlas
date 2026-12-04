# Ideas layer (traditions, phases, and influence edges)

Schema and validation only. Nothing here changes the public site renderer. Example records under `examples/ideas/` are illustrations (`example: true`, year 9000), not historical claims.

## Records

- `ideas/<id>.yaml` — the **identity** of a tradition (a religion, school, text-tradition, or pattern). Shared fields such as `kind`, `name`, `own_origin_account`, `traditional_founding`, and `earliest_attested` live here.
- `ideas/phases/<id>.yaml` — one **dated place-and-phase** of that tradition. Several phases may share one tradition id. Christianity in Rome in 300 CE is a different record from Christianity in Armenia. Each phase has its own `place`, `earliest` / `latest`, and an optional `polity_id`.
- `ideas/edges/<id>.yaml` — an `influence` edge between two tradition identities.

Date fields follow the rest of the atlas: negative years are BCE. A tradition's `earliest_attested` is the earliest dated evidence of the tradition as a whole and is never merged with `traditional_founding` (the date the tradition itself gives). `traditional` is a confidence label only on `traditional_founding` and `own_origin_account`, never on the record as a whole.

A phase is bundled across its own `earliest`–`latest` span. It is not frozen in the century of the tradition's `earliest_attested`. A later or later-place phase is a new record, not an open-ended `latest` on the first one. Tradition identities themselves are listed once in `ideas/traditions.json` and are not century-sliced.

## Influence types

Each edge must cite at least one source in `sources/`.

| `link_type` | Confidence | Direction |
|---|---|---|
| `documented-borrowing` | `attested` or `scholarly-consensus` | `from` influenced `to` |
| `contested-influence` | `contested`, and at least one `alternatives[]` or `counter_cases[]` entry | `from` is the claimed direction |
| `shared-root` | `reconstructed` or `estimate` | `from` / `to` alphabetical, no direction |
| `parallel-only` | `reconstructed` or `estimate` | `from` / `to` alphabetical, no direction |

`from` and `to` must resolve to tradition identity ids. Nested source slugs (accounts, concepts, state backing, counter-cases) must also resolve. A phase's `tradition` field must resolve to a tradition identity. `state_backing[].polity` and `polity_id` must resolve to a polity.

`counter_cases` is required on every edge. An empty list is allowed only with `counter_cases_search`, which must say when the search was done and where, so "none found" is never confused with "never looked".

## What is not in this change

Historian drafted five worked records in a local design note. They are **not** copied into this repository. Historian will send sourced dates for Justin and the Arda Viraf text, and the eleven bibliography entries, as files later. Unchecked material stays in drafts until it is sourced. No `null` or `unverified` placeholders go into the data.

## Polity ids still needed for later phases

Historian is writing sourced bounds for a single Roman Empire id; for Second Temple Judea as a run of Persian Yehud, the Hasmoneans, the Herodians and the Roman province; and for a Norse id starting with the Icelandic Commonwealth, about 930–1262/64. Those records are not in this PR.

Already present in this atlas repo: `achaemenid`, `sasanian`, `abbasid` (among others). Live site only, not in this repo: `eu-roman-republic` (−509 to −27), `eu-western-roman-empire` (286–476), `eu-byzantine` (395–1453). No stub polities or geometry were added.
