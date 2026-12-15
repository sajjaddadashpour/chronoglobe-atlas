# South Asia pass 1, batch 1: the Maratha successor states

First South Asian polities in the atlas: Baroda, Gwalior, Indore and Nagpur. Polity records only; capitals and rulers come in a later batch. Nothing in `schema/` or `verify/` was changed. Written 2026-12-15 (America/Regina). The plan for the whole region is `research/south_asia_sources.md`.

## What is in this batch

| id | span | label | sources |
|---|---|---|---|
| `baroda` | 1721-1949 | estimate | `ig1908-vol07`, `goi-1950-white-paper-indian-states` |
| `gwalior` | 1726-1948 | estimate | `ig1908-vol12`, `goi-1950-white-paper-indian-states` |
| `indore` | 1728-1948 | estimate | `ig1908-vol13`, `goi-1950-white-paper-indian-states` |
| `nagpur` | 1739-1854 | contested | `ig1908-vol18`, `ig1908-vol04` |

## Sources, and how they were read

Both sources are free and rights-clear. Page numbers are the printed pages, checked against the Digital South Asia Library's page index for the Gazetteer (its search returns volume and page for each passage). Each was read as full OCR text from the Internet Archive scan, not from a snippet or a summary. Where one scan's OCR was garbled (the Digital Library of India copy of vol. 7 drops letters in the Baroda history), a cleaner scan of the same edition was used, and the source record names that scan.

- **The Imperial Gazetteer of India, new edition (Oxford: Clarendon Press, 1908-1909).** Public domain. One source record per volume (`ig1908-volNN`), because each volume is a separate book with its own pages. Tier `reference`. It is a British official work: good for 1900s administration and for the dates the Government of India accepted, but not independent testimony for 18th-century Maratha events. A later scholarly history (Gordon 1993, Ramusack 2003) should be cross-checked when one can be read without a paid licence.
- **White Paper on Indian States (Government of India, Ministry of States, 1950).** Tier `primary (official statement)`. Used only for end dates: the ministry that ran the integration reporting when agreements were signed and handovers made.

## Conventions

The same as the Iran and Korea passes (`docs/iran/README.md`, `docs/korea/README.md`):

- `earliest` and `latest` are the outer bounds. Inner readings are in `note`.
- One label per fact, the weaker of start and end.
- A Maratha house grew into a state over years, by grants of revenue rights, conquests and recognition. When a source gives a founder and a first grant or command, but no founding act, the start year is that grant or command, and the start is labelled `estimate`. The note says which event the year marks and what the next dated steps were.
- An end year is the year the state stopped being a separate unit: a merger agreement and handover (Baroda), a union of states (Gwalior, Indore) or a declared lapse (Nagpur).

## Corrections to old chronoglobe data

Old data: `sajjaddadashpour/chronoglobe` `data/polities.json` at main `823d77e`.

- `in-gwalior` began in 1761. The Gazetteer dates the Gwalior house from Ranoji Sindhia's 1726 Malwa grant, and gives 1761 only as Panipat, after which Mahadji succeeded. `gwalior` now starts in 1726.
- `in-baroda` (1721-1949) and `in-indore` (1728-1948) keep their spans, which now carry sources. `in-nagpur` (1743-1853) widens to 1739-1854: the start lies between Raghuji Bhonsla's two interventions (1739, 1743), and the Gazetteer dates the lapse to 1853 in the Nagpur District article and to 1854 in vol. 4.
- The old records had a single capital for the whole span (Baroda 1721-1949, Gwalior 1761-1948, Indore 1728-1948). The Gazetteer gives moves for all three: Songarh until 1766 and then Patan for the Gaikwars (the later move to Baroda town is still to be dated from a source); Ujjain, then Lashkar from 1810 for Sindhia; Maheshwar until 1818, then Indore for Holkar. These go into the capitals batch, with dates only where a source gives them.

## Old chronoglobe id to atlas id

| id | name | old chronoglobe id |
|---|---|---|
| `baroda` | Baroda State | in-baroda |
| `gwalior` | Gwalior State | in-gwalior |
| `indore` | Indore State | in-indore |
| `nagpur` | Nagpur State (Bhonsla Rajas) | in-nagpur |

## Open questions

- The inauguration date of Madhya Bharat was not read; the end year 1948 rests on the April 1948 agreement.
- The Gazetteer gives 1853 (vol. 18, Nagpur District) and 1854 (vol. 4) for the lapse of Nagpur; a later scholarly history should settle which is the formal date.
- Nagpur under the British Resident (1818-1830) is not split out.

## Batch 2: capitals of the Maratha successor states

Six capital records, all from the same Gazetteer volumes (plus the White Paper for end years). Ids follow `<polity>-capital-<place>`.

| id | span | label |
|---|---|---|
| `baroda-capital-songarh` | 1721-1766 | contested (the Gazetteer gives both 1766 and "shortly after" 1761 for the move to Patan) |
| `gwalior-capital-ujjain` | 1726-1810 | estimate (no year for the move to Ujjain) |
| `gwalior-capital-lashkar` | 1810-1948 | attested |
| `indore-capital-maheshwar` | 1728-1818 | estimate (Maheshwar held before 1731, no year given) |
| `indore-capital-indore` | 1818-1948 | attested |
| `nagpur-capital-nagpur` | 1739-1854 | estimate (no year for the move; bounds follow the polity) |

Left out for want of a year: Patan and then Baroda town as Gaikwar capitals, and Jaswant Rao Holkar's head-quarters at Rampura and Bhanpura (mentioned in the Maheshwar note).
