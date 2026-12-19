# Belief persistence pilot: Iran and Korea, 500 to 1900 CE

Written 18 December 2026. This is a plan and a set of schema proposals. Nothing in the schema, the validator or the existing data is changed by this file. The proposals below are for Sajjad to decide; no work that depends on them starts until he does.

## Why

The "To Observe Knowingly" review asked whether Chronoglobe could test this claim: beliefs and customs formed in longer, steadier contexts are harder to move. It found that the records are built the right way (date bounds, one label, sources), but that three things barely exist: dated belief and custom records, climate stability records, and records of trade and migrant contact.

## What the schema already holds

| Need | Holds it today? | Where |
|---|---|---|
| A belief or custom, with a place and dated start and end | Yes | `ideas/` (kind `pattern` or `religion`) and `ideas/phases/`; `latest_unknown: true` for an end not known |
| State support or persecution of a belief, with dates | Yes | `state_backing` on a phase (`official`, `tolerated`, `persecuted`) |
| Climate values over time | Yes, numerically | `layers/climate/`, with `value_low`, `value_high`, `unit`, `method` and `subject` |
| Shocks: conquests, new rulers, capital moves | Yes | `polities/`, `rulers/`, `capitals/` |
| A link from one phase to the phase that replaced it, with the kind of change | No | see proposal B |
| A place key that joins a climate value to a belief phase | No | `place` on phases and `subject` on layers are free text; see proposal C |
| Trade routes, migration, diaspora and other contact | No | no record type; see proposal A |

## The pilot

**1. Climate stability layer.** Giuliano and Nunn (2021, Review of Economic Studies 88(4), doi 10.1093/restud/rdaa074) average the Mann et al. (2009, Science 326, doi 10.1126/science.1177303) temperature reconstruction on its 5 by 5 degree grid into 70 twenty-year generations from 500 CE and take the standard deviation across generations. They say the year-to-year variation in that reconstruction is not credible, so only the variation between generations is used. The plan is one `layers/climate/` record per grid cell over Iran and Korea for 500 to 1899, labelled `estimate`, with the method written out, and a second set for their shorter windows (starting 700, 900, 1100, 1300, 1500 and 1700). The data are free (NOAA NCEI, a US government archive). **Blocked today:** this work session's network does not reach NOAA's server (www.ncei.noaa.gov) or the authors' mirror (www.meteo.psu.edu), so the values could not be computed. Allowing one of those hosts for Chronoglobe sessions would unblock it.

**2. About 200 dated belief and custom records.** One small pull request per topic. Free sources only: the Encyclopedia of Korean Culture and Encyclopaedia Iranica (both read in full), primary texts where they are free online (Joseon Sillok, Samguk sagi, translated Iranian texts), Wikipedia only as a cross-check. Topics, in rough order:
- Korea: marriage residence (pull request 16, opened), inheritance between sons and daughters and its shift to the eldest son (property-division records, 분재기), ancestral rites and family shrines, adoption of heirs, genealogies (족보), Buddhist cremation and burial, Catholicism from 1784, Donghak from 1860.
- Iran: conversion to Islam (dated as a process, not as the conquest), Zoroastrian communities (Yazd, Kerman), the spread of Twelver Shiism among the population (dated apart from the Safavid founding), Sufi orders, Nowruz and other calendar customs, the Babi and Baha'i movements from 1844.

**3. Shocks** come from the polity and ruler records already in the atlas.

**4. Contact** waits for proposal A.

**The trap to avoid.** Do not use the governance layer as "belief" or polity turnover as "stability". Both come from the same polity dates, so they would agree by construction. The same holds for any phase whose bounds are dynasty dates because the source gives nothing closer: such a phase says so in its note and is left out of duration and change measures. Topics are picked partly because their change dates do not fall on dynasty changes.

## Schema proposals for Sajjad

**A. A new record type for contact (trade, migration, diaspora).** A `contacts/` folder, one record per dated link: two places (or a place and a region), a kind (`trade-route`, `migration`, `diaspora`, `embassy`, `pilgrimage`), `earliest` and `latest` (or `latest_unknown`), sources and one label. Why: the review notes that contact weakens persistence, so leaving it out would bias the test. Suggested mark: **yes**, built after the climate layer.

**B. Link a phase to the phase that replaced it.** An optional `next` field on a phase: the id of the phase that followed, the kind of change (`adopted`, `weakened`, `replaced`, `banned`, `revived`), the change's own date bounds, sources and a label. Why: today a change is two phases side by side, and nothing says one replaced the other. Suggested mark: **yes**, small.

**C. A place key on climate values and phases.** Optional `coordinates` (with the grid cell size) on layer values, and use of the existing optional `coordinates` on phase places for every pilot record. Why: to join a belief to the climate of the place where it formed without matching free text. Suggested mark: **yes** for layers; for phases it needs no schema change, only a house rule.

Proposal 1 on the v0.2 sheet (separate start and end bounds, already marked yes) also matters here: several changes are dated only to a century, and today the old and new phases have to overlap by a whole century to show that.
