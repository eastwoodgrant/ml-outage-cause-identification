# Project Notes — ML Outage Cause Identification

Living context doc. Source: group lab notebook (pasted 2026-10-29). Update as things change.

## What this is

A Fall 2026 course research project (team project, weekly class sessions). The goal is to
use supervised classification and unsupervised clustering on **IODA** (Internet Outage
Detection and Analysis, Georgia Tech INet Intel) measurements to identify the **causes** of
Internet outages automatically, cutting down on manual investigation.

**Current priority (after Oct 15 feedback):** classify **government-ordered shutdowns**,
using **#KeepItOn** (Access Now) as the source of confirmed events.

**Team:** Michael Kolby, Grant Eastwood (two-person team).

## ⭐ Modified scope (Michael's notebook entry, ~Oct 29): **current direction**

> Investigate whether **unsupervised** ML can identify recurring patterns in historical
> internet outage measurements, and evaluate how these patterns relate to documented outage
> causes, giving insight into the characteristics and possible underlying mechanisms of
> internet disruptions.

The framing moves from *predicting causes* to **finding recurring outage signatures** and
then checking how they line up with causes.

1. **Unsupervised first.** Supervised is limited by missing, unreliable and imbalanced labels.
   The primary method is **agglomerative hierarchical clustering** (interpretable, shows
   similarity at several levels).
2. **Population = documented IODA outages.** They came from alerts plus investigation, but
   clustering on independently engineered features (magnitude, duration, onset, recovery)
   won't just rediscover the alert rules. There is **selection bias**: findings describe
   *documented IODA outages*, not all internet outages.
3. **Features come from the IODA API.** Primary: BGP, AP, IBR. Supplementary: GTR and possibly
   Mozilla (`mozilla` is a real datasource). Features: relative declines, duration,
   onset/recovery, baseline variability, cross-signal agreement/divergence. **Normalize** so
   clusters don't just reflect network size. Compare feature sets and sources.
4. **Clustering and evaluation.**
   - Ward linkage on standardized features, compared with other linkages and baseline
     algorithms (e.g. K-means).
   - Internal validation: Silhouette, BetaCV, Davies–Bouldin, stability.
   - External validation against documented causes: ARI, AMI, cluster-vs-cause tables.
   - Weak alignment ≠ bad clustering, since different causes can share a signature.

### Reconciling this scope with the data findings (Claude, 2026-10-29)

- ⚠️ **Item 2 vs. 3 conflict:** "historical availability requires verification" has now been
  verified. **The public API has no BGP/AP/IBR before 2022-01-18**, and no alerts or events
  either (see the API section). If "existing outage documentation" means the Destination
  Unreachable 2018–21 set, its events **can't get API features**. **Open:** does it mean the
  team's own documentation sheet (from `ioda-outage-documentation-automation`)? If that sheet
  covers 2022+ with causes filled in, it fits this scope directly. **Check its date range and
  how many rows have causes.**
- The external-validation labels for 2022+ events would come from #KeepItOn (shutdowns),
  the team's sheet, and IODA's internal 2022+ list (if Bischof shares it).
- The 2022 telescope migration (UCSD → Merit) changes how IBR behaves (Gaps in the Record).
  It's fine within 2022+, but don't mix eras in one clustering without a flag or normalization.
- Normalizing per entity matters a lot: drop as a % of the pre-event baseline, not raw /24
  counts. Ward also assumes roughly spherical, comparably scaled features.
- The supervised comparison is still in the original RQs. Keep a small **shutdown vs. not**
  baseline as a secondary comparison, and decide whether it's in or out of scope.
- The alert-selection point is sound, and a selection-bias statement belongs in limitations.

## Motivation (from proposal slides)

- **Signal noise:** IODA ingests BGP, AP and IBR continuously and raises thousands of automated
  anomalies. Many are benign: routing shifts, local glitches, background noise.
- **Signals don't always agree:** e.g., a network stops answering active probes while its
  BGP routes stay stable. Judging severity and cause means cross-referencing the signals by
  hand.
- Automating it would reduce manual investigation, make cause labels more consistent, and
  improve automated outage reports.

## Mechanism-level descriptors (proposal slide 2)

Besides cause labels, the proposal framed outages along observable axes. These could serve
as intermediate labels or features:

| Axis | Values |
| --- | --- |
| Failure type | **Routing failure** (BGP routes withdrawn: the "map" is lost) vs. **Reachability failure** (routes exist, but traffic is blocked) |
| Drop speed | Sudden crash (instant drop to ~0) vs. gradual decay (over hours) |
| Scale | Single network (one ASN) vs. geographic (all providers in a region) |
| Severity | Total blackout vs. throttled (connected but artificially slow) |

The broader proposal goal also covered detection-side tasks: finding anomalies, refining
start/end times, mapping geographic boundaries, and quantifying severity.

## Research questions

**Primary:** Can ML identify the underlying causes of Internet outages from their
observable characteristics in IODA data?

Supporting:
1. Which outage characteristics best distinguish causes?
2. How accurately can supervised models classify outages into predefined cause categories?
3. Do unsupervised clusters line up with similar underlying causes?
4. How do supervised and unsupervised approaches compare?
5. Which causes are hard to tell apart using IODA data alone?
6. *(proposal)* Does adding external contextual information improve classification?
7. *(proposal)* Which causes are frequently confused with one another? (confusion matrix)

## Methodology (planned)

1. **Literature review**: done (7 papers, see below).
2. **Historical dataset construction**: outage events with known or verified causes, plus
   IODA measurements.
3. **Feature engineering**: duration, severity, geographic extent, affected networks,
   cross-signal patterns.
4. **Supervised classification**: Random Forest, Gradient Boosted Trees (the proposal also
   listed logistic regression as a baseline).
5. **Unsupervised clustering**: K-means, hierarchical (the proposal also listed K-modes for
   categorical features); check how well clusters align with known causes.
6. **Evaluation and comparison**: performance, feature importance, interpretability, and
   whether automation is feasible.

## End-of-semester goals (Fall 2026)

- Focused lit review with methods, findings, and gaps
- Historical outage dataset: IODA measurements + engineered features + verified labels
- Initial supervised and clustering models
- Comparison of performance and interpretability; which categories can be told apart
  reliably
- *(proposal, stretch)* A **prototype** that shows a predicted cause and a **confidence
  score** for a detected event

## Timeline

| Date | Session | Status |
| --- | --- | --- |
| Oct 8 | Directed group work: RQs, methodology, data needs | done |
| Oct 15 | Presentation (Progress Report) + feedback | done |
| Oct 22 | Directed group work: scope revision, data source review | done |
| Oct 29 | Presentation + feedback | done |
| Nov 5 | Directed group work | done |
| Nov 12 | Presentation + feedback | done |
| Nov 19 | Directed group work | |
| Nov 26 | No class | |
| Dec 3 | **Final presentations** | |

## Feedback received (Oct 15)

- Look at IODA's power-outage pilot program:
  https://ioda.inetintel.cc.gatech.edu/reports/inside-iodas-pilot-program-for-monitoring-global-power-outage-data/
- /24 network-block-level data could give finer detail (Heidemann et al., *Back Out*, which
  uses Trinocular /24 block data)
- **Prioritize government-ordered shutdown categorization**
- Use the **#KeepItOn** dataset for confirmed shutdowns

## Data sources

| Source | Role |
| --- | --- |
| IODA signals: BGP, Active Probing (AP), Internet Background Radiation (IBR / telescope) | Time-series inputs for features and clustering |
| IODA API | Programmatic access to signals, alerts, events, severity, entities |
| IODA outage documentation (manually reviewed records) | Cause labels, timestamps, scope, evidence |
| Public historical IODA outage dataset ("Destination Unreachable") | Additional manually investigated events |
| #KeepItOn dataset | Confirmed government shutdowns (ground truth for the priority class) |
| /24 block-level data | Maybe; access through IODA not yet confirmed |
| News, operator statements, government announcements | Cause verification |

### IODA API (v2): verified 2026-10-29

Base `https://api.ioda.inetintel.cc.gatech.edu/v2`. No auth. Swagger spec is embedded in the
`/v2/` HTML page (Nelmio). Timestamps are unix seconds.

| Endpoint | Key params |
| --- | --- |
| `GET /signals/raw/{entityType}/{entityCode}` | `from`, `until` (req), `datasource`, `sourceParams`, `maxPoints` |
| `GET /signals/events/{entityType}/{entityCode}` | `from`, `until`, `maxPoints` |
| `GET /outages/alerts` | `from`, `until` (req), `entityType`, `entityCode`, `datasource`, `relatedTo`, `ignoreMethods`, `extendWindow`, `limit`, `page` |
| `GET /outages/events` | same as alerts + `includeAlerts`, `orderBy`, `overall`, `format` |
| `GET /outages/summary` | `from`, `until` (req), entity filters, `orderBy`, `ignoreMethods` |
| `GET /entities/query` | `entityType`, `entityCode`, `relatedTo`, `search` |
| `GET /datasources/`, `/topo/{entityType}`, `/sym/` | metadata, topojson, short URLs |

Entity types: `country`, `region`, `asn` (and `continent`). Datasources:

| datasource | Signal | Units | Step |
| --- | --- | --- | --- |
| `bgp` | BGP | visible /24s | 300 s |
| `ping-slash24` | Active Probing | up /24s | 600 s |
| `ping-slash24-loss`, `ping-slash24-latency` | AP loss / latency | % / ms | |
| `merit-nt` | Telescope (IBR) | unique source IPs | 300 s |
| `gtr`, `gtr-norm`, `gtr-sarima` | Google Transparency Report traffic | traffic | 1800 s |
| `upstream-delay-*` | upstream delay | freq / ms | |
| `mozilla` | Mozilla telemetry | % | |

The response shape is `data: [[ {datasource, from, until, step, values: [...]}, ... ]]`
(a nested list). Values can be `null`.

#### ⚠️ Historical coverage gap (key finding, 2026-10-29)

Spot checks on `country/IR`, one day per probe:

| Window | Signals returned |
| --- | --- |
| 2019-06, 2019-11 (Iran shutdown) | **gtr only**: no bgp / ping-slash24 / merit-nt |
| 2020-01 → 2021-06 | empty |
| 2022-01 | gtr only |
| 2022-06, 2023-11 | gtr + **bgp + ping-slash24 + merit-nt** ✅ |
| 2023-01 | bgp + merit-nt, no ping |

**Confirmed by a broad sweep (2026-10-29):** 6 countries (IR, VE, IQ, SY, US, IN), one
day per quarter from 2018 to 2025 (script: `$TMPDIR/scripts/sweep.py`, not saved in the repo):

| Period | Public API returns |
| --- | --- |
| 2018 | nothing |
| 2019 | Google traffic (`gtr`) only |
| 2020 – 2021 | nothing |
| **from 2022-01-18** (binary-searched on US bgp) | **BGP + Active Probing + Telescope + gtr**, all 6 countries |

`/outages/alerts` and `/outages/events` also return **0 results** for known 2019–2021
events (Iran Nov-2019 shutdown, Venezuela Mar-2019 blackout, Iraq Jun-2020 exams,
Syria Jun-2021 exams). So **no IODA data of any kind is publicly available before 2022**.
There were occasional transient `ERR`s on single requests, so pulls need retries.

**Consequence:** none of the 1,704 Destination Unreachable labels (2018–2021; only 4 are
from 2022) can be featurized from the public API. Paths:
1. Ask IODA staff for archived 2018–21 signals (the DU CSV links to `internal.ioda...` Grafana).
2. Build labels from **2022-01-18 on**: the team's documentation sheet + #KeepItOn 2022+ +
   IODA reports and news.
3. Use DU labels with **metadata-only features** (duration, local timing, scope, recurrence,
   human visibility flags). These need no API.

### Documentation fields by ML role (watch for leakage)

- **Features:** duration, country, region, ASN, scope, severity score, signal visibility
  (duration and visibility can be replaced by API-derived features)
- **Target:** manually assigned cause
- **Validation only (never features):** confirmation status, manual verification flag,
  evidence links, reviewer notes
- **Admin:** record ID, reviewer, IODA URL (used for joining)
- Note: a *confirmed outage* does not mean the *cause* is confirmed.

## Labeled data: Destination Unreachable dataset (profiled 2026-10-29)

File: `InetIntel/internet_outages/data/ioda/ioda_investigated_outages_cleaned_phase1+2.csv`
(SIGCOMM '23, Bischof et al.). **1,704 rows, 2018–2021** (2018: 103, 2019: 549, 2020: 598,
2021: 447, 2022: 4).

Columns: `ID, Begin time, End time, Country, IODA BGP/AP/IBR visible by human, Scope, Region,
AS, Cause, Confirmation Status, Manually verified, Grafana URLs, Notes`. The data is messy:
dates look like "Wednesday, March 17, 2021, 4:40:00 PM", booleans are written
TRUE/True/ture/N/A, there are ~80 trailing empty columns, scope is written like
"Region (Central Equitoria)", and country names are nonstandard ("Myanmar/Burma",
"Swaziland").

**Cause distribution:**

| Cause | n |
| --- | --- |
| *(blank)* | 997 |
| Unknown | 463 |
| **Government-Ordered** | **102** (all Confirmed) |
| **Exams** | **64** |
| Cable-Cut | 40 |
| Power-Outage | 15 |
| Equipment-Failure, Weather | 5 each |
| Misc-Routing-Problem | 4 |
| Generic-Technical | 3 |
| Route-Leak | 2 |
| Earthquake, Other-Natural-Disaster, Maintenance, DDoS | 1 each |
| Fire, Conflict | 0 |

→ Only **~244 rows have a real cause**. 166 of them are shutdowns (Gov-Ordered + Exams) and
~78 are everything else. Most non-shutdown classes have fewer than 15 examples. **That makes
a strong case for binary shutdown vs. not-shutdown (or 3-way: shutdown / cable-cut / other)**,
with unlabeled and Unknown rows used for clustering.

Other stats: scope is Country 916 / Region 710 / AS 78. Top countries: Venezuela 340,
Iran 103, Iraq 61, Syria 55, Myanmar 54, Togo 43. Confirmation: 269 Confirmed / 455
Unconfirmed / 980 blank. Visibility: IBR is FALSE far more often (396) than BGP (~143) or
AP (~26).

### How Destination Unreachable matched #KeepItOn to IODA (`notebooks/merge-kio-ioda.ipynb`)

- KIO CSVs are **not in the repo**. Download them from Access Now (the DU snapshot is
  2022-07-12: `kio_2016-2018.csv`, `kio_2019.csv`, `kio_2020.csv`, `kio_2021.csv`).
- They standardize country names with pycountry plus manual fixes, and parse KIO dates
  fuzzily ("ongoing"/"unknown" → None).
- Match rule (SQL): same country **AND** `kio.full_network_shutdown` **AND**
  `kio.start − 1 day ≤ ioda.start ≤ kio.start + 2 days` (or `≤ kio.end + 1 day`).
- KIO fields they derived: shutdown type (full network / throttling / service-based), geo
  scope (national / regional / local), broadband vs. mobile affected.
- Their "shutdown" set = KIO-matched **or** cause ∈ {Government-Ordered, Exams}. The
  "outage" set = everything else.

### Shutdown-vs-outage features used in DU (`summary-and-technical-analysis.ipynb`)

Duration ECDFs, **local** start hour, **local start minute** (shutdowns cluster on round
times), local day of week, per-signal alert rates (AP / BGP / telescope), and recurrence
(gaps between country-level events). These are proven, cheap baseline features, and none
of them need raw signals.

## #KeepItOn (Access Now) data: obtained 2026-10-29

Access Now is a digital-rights NGO. #KeepItOn is its shutdown campaign, and **STOP** is its
dataset. The per-year CSVs for 2018–2025 come from the *Gaps in the Record* Zenodo archive
and are in `data/raw/kio/` (see `data/README.md`). No request form was needed.

**Full-network shutdowns, 2022–2025** (`shutdown_extent` contains "Full network"):

| Year | Nationwide records (countries) | Subnational records (of which India) |
| --- | --- | --- |
| 2022 | 29 (13) | 140 (84) |
| 2023 | 21 (14) | 212 (103) |
| 2024 | 30 (19) | 207 (78) |
| 2025 | 17 (12) | 215 (60) |
| **Total** | **97** | **774** |

Top nationwide countries: Iran 11, Iraq 10, Sudan 8, Ukraine 7, Russia 6, Syria 6.
Nationwide causes are mostly protests, exam cheating, conflict and elections.

Caveats:
- A KIO record isn't the same as an IODA event. One exam-season record can cover weeks of
  daily shutdowns, which become many IODA-visible drops, so the number of usable instances
  could be **higher** than the record count.
- Not every KIO shutdown is visible in IODA (see the next section), so the usable count
  could also be **lower**.
- Subnational events (774, mostly India: Manipur, J&K, …) would need IODA `region`-level
  signals. That's a big pool, but the signals are weaker.

## Gaps in the Record (Cheek, Bischof, Meng, Dainotti, FOCI '26), the closest prior work

https://www.petsymposium.org/foci/2026/foci-2026-0015.pdf. Data and code:
https://doi.org/10.5281/zenodo.20965948 (copied to `data/raw/gaps_in_the_record/`).
**Add it to the lit review.** It's Georgia Tech / IODA, it covers exactly our period, and it
uses KIO as the reference.

- **IODA's event-documentation criteria:** a prolonged, significant drop clearly visible in ≥2
  signals, *or* in 1 signal corroborated by an external source.
- **IODA's 2022+ investigated-event list is NOT public** (their README says so). Ask Bischof.
- Country-level KIO→IODA match rate: 60% (2021) → 26% (2022), 19% (2023), 21% (2024).
  Matched countries per year: 6 / 5 / 7 for 2022 / 23 / 24.
- **Per-signal visibility of drops (matters for features):**

  | Signal | Shutdown 18–21 | Outage 18–21 | Shutdown 22–24 | Outage 22–24 |
  | --- | --- | --- | --- | --- |
  | Active Probing | 98.4% | 97.7% | 94.3% | 92.8% |
  | BGP | 99.5% | 92.0% | 92.9% | 93.2% |
  | Telescope | 96.2% | 65.4% | 53.9% | 15.6% |
  | All three | 94.5% | 55.3% | 51.8% | 15.2% |

  → In 2018–21, "all three signals drop" was a strong shutdown indicator (94.5% vs. 55.3%).
  After the 2022 telescope migration (UCSD → Merit) it's weaker, but **telescope visibility
  still separates the classes (54% vs. 16%)**. Expect a distribution shift between eras, so
  don't train on 2018–21 and test on 2022+ without accounting for it.
- 73 national 2022–24 KIO shutdowns are missing from IODA's list. The paper groups them as
  (i) armed conflict (Palestine, Ukraine, Myanmar, Sudan): subtle or gradual AP drops and
  gradual recovery; (ii) AS-targeted shutdowns (e.g. Senegal 2023: only Sudatel and Tigo
  went down, national signals stayed flat, only Google traffic dropped); (iii)
  application-layer blocking (e.g. Sudan 2022: daily ~2 h abrupt drops in Google/Cloudflare
  with no BGP/AP/telescope change). Some are plain documentation misses (Iran, Sierra Leone).
- **Confirmed through 2024:** about 50% of national shutdowns start between **4–8 am local
  time**, and about 40% recur at **~24 h intervals**. Both are strong features.
- Google Search traffic (`gtr`) caught several shutdowns the network signals missed, so
  include `gtr` as a feature source.
- Implication for labeling: the paper's "conflict" cases look **different** from clean
  government shutdowns (gradual onset and recovery). Decide whether conflict counts as
  "shutdown" in our label rule. KIO itself attributes many of them to infrastructure
  destruction.

## Team's outage documentation system (`../ioda-outage-documentation-automation`)

Local repo, branch `continous` (uncommitted changes plus a new `integrations/jev_classify.py`).
It's an **IODA outage monitor**:
- `Continous.py` polls `/outages/summary` and `/outages/events` every 60 min (1 h lookback),
  refines times, merges regional outages that overlap by 30 min, dedups on
  `Country|ASN|Begin(10-min floor)`, marks Active/Closed, appends to a CSV, and syncs to
  Google Sheets ("IODA Outages" / "Main", with per-reviewer tabs). A Streamlit UI is in `ui/`.
- `api/ioda_client.py` is a reusable IODA client: summaries (`ignoreMethods=*.sarima`, drops
  rows where the bgp or ping score is 0), events, alerts, entity lookups. It uses
  `verify=False`.
- Output columns (`config.py` `OUTPUT_COLUMNS`): ID, Begin/End Time, Country, Data Source,
  Area, Assigned To, BGP/AP/IBR Auto Alert, BGP/AP/IBR visible by human, Outage Score, Scope,
  Region, ASN, IODA URL, **Cause**, Confirmation Status, Visible in IODA?, Auto Detected,
  More Info, Manually verified, Grafana URLs.
- `integrations/jev_classify.py` uses TypeSafe Jev to guess **Confirmation Status**
  (genuine vs. false positive). Its notes say an earlier **Cause** question was tried on
  real IODA data and dropped. It judged asn+region scope inconsistently, and once the
  criteria were tightened its answer just followed the Scope column. That's a useful
  negative result: metadata-only cause prediction gave nothing beyond Scope, which argues
  for signal-shape features.
- The GitHub `.../tree/main/data` link 404s because `data/` holds only Python
  (processors/formatters), not datasets.
- The linked **Google Sheet** is the reviewer **instructions tab** (column definitions,
  zero data rows). Reviewer tasks: find duplicates, check begin/end/country/region/ASN,
  fill BGP/AP/IBR visible-by-human, cause, confirmation, more info, manually verified,
  and notes. Begin time = start of the connectivity drop; end = when the signal starts to
  recover.

## Power outage pilot (IODA report)

A pilot that builds a global power-outage dataset for about a dozen countries, picked for
high shutdown frequency and data availability. Data is scraped from utility and government
sites; the US data comes from Georgia Tech's GROWER Lab. It will annotate the IODA dashboard
and be released in three formats (raw / unified / simplified time ranges and locations).
**Relevance:** it can help confirm or rule out Power-Outage as a cause, which is the main
confound for shutdowns. It isn't released as an API yet, as far as the report says.
More from the full text (Jul 31 2025): the interviewee is **Dr. Zachary Bischof**, first
author of Destination Unreachable and a likely contact for archived signals and data
questions. Four Georgia Tech OMSCS students built the pilot for class credit. The countries
were picked partly for shutdown frequency and partly because their data was accessible, so
some shutdown-heavy countries aren't covered. The report shows power data overlaid with
Active Probing for Hurricanes Helene and Milton (GA/FL).

## Candidate features (from signals)

- Signal-drop magnitude: max/mean % decline vs. pre-outage baseline, per signal
- Duration
- Onset and recovery: speed of loss, recovery rate, abrupt vs. gradual
- Cross-signal agreement: how many signals drop significantly
- Cross-signal divergence: differences in magnitude and timing across BGP/AP/IBR
  (e.g., AP drops without a BGP drop suggests a different mechanism than all three dropping)
- Scope: country / region / ASN level, number of affected entities
- Temporal: hour of day, day of week, recurrence (relevant for exam shutdowns)
- Baseline variability before the outage

## Cause taxonomy

16 existing labels in IODA documentation, with proposed broader groups:

| Group | Labels |
| --- | --- |
| Physical infrastructure | Cable-Cut, Power-Outage, Equipment-Failure, Fire |
| Routing issues | Route-Leak, Misc-Routing-Problem |
| Natural hazards | Earthquake, Weather, Other-Natural-Disaster |
| Government restrictions | Government-Ordered, Exams |
| Planned operations | Maintenance |
| Cyberattacks | DDoS |
| Conflict-related | Conflict |
| Unspecified technical | Generic-Technical |
| Unknown | probably excluded from supervised training |

Known issues: class imbalance, overlapping causes, physical-infrastructure causes that look
alike, missing or inconsistent labels, timestamp discrepancies, duplicate or related records
for the same incident, and some classes too sparse to classify alone.

## Planned next steps (from Oct 22)

- Finalize cause categories and write a **labeling rule**
- Pull #KeepItOn entries and IODA outage documentation; check their coverage and overlap
- Split labeling work across the team
- Prototype feature extraction on a few events (pilot script exists: `ioda_feature_pilot.py`,
  not yet in this repo)

## Open questions

- How many categories do we commit to this semester? (Binary gov-shutdown vs. other, or
  several groups?)
- Is /24 block-level data accessible through IODA?
- How many labeled events per category are needed?
- ~~How do we match #KeepItOn entries to IODA?~~ The DU notebook has a working rule (see
  above). Reuse it, but it only matches at country level.
- **Can we get BGP/AP/telescope raw signals for 2018–2021?** The public API looks like it only
  serves them from about mid-2022. Ask IODA contacts. This decides which labeled set we can use.
- If we can't, do we use 2022+ labels from our own documentation sheet plus KIO 2022+? How
  many labeled shutdowns does that give us?
- ~~Do we have the current KIO CSVs (2022–2025)?~~ Yes: `data/raw/kio/`.
- Can we get IODA's **2022+ investigated outage list** (non-public; used by Gaps in the Record)?
  It would give both shutdown labels and *non-shutdown outage* labels for the era where
  signals exist. Ask Bischof together with the 2018–21 archived-signals request.
- Without that list, where do 2022+ **negative** (non-shutdown) examples come from? Options:
  our documentation sheet, IODA reports/blog, Cloudflare Radar outage center, news.
- Does "conflict" (infrastructure destruction) count as shutdown, outage, or its own class?
- Which repo(s) / languages / tooling will we use? (Repo is empty as of 2026-10-29. Python
  is the obvious choice to match the documentation repo.)

## Links

- Outage documentation repo: https://github.com/InetIntel/ioda-outage-documentation-automation/tree/main/data
- Destination Unreachable repo: https://github.com/InetIntel/internet_outages
- IODA dashboard: https://ioda.inetintel.cc.gatech.edu/
- IODA API (Swagger UI): https://api.ioda.inetintel.cc.gatech.edu/v2/
- Local outage documentation repo: `/Users/granteastwood/projects/ioda-outage-documentation-automation`
- Power-outage pilot report: https://ioda.inetintel.cc.gatech.edu/reports/inside-iodas-pilot-program-for-monitoring-global-power-outage-data/
- Spreadsheet: https://docs.google.com/spreadsheets/d/1qDmbbMg6J3hvmaiUST6tW3WdXV_dmalF-F_wlQdHz3U/edit?gid=2035654715
- Proposal slides: https://docs.google.com/presentation/d/1MzWYu77jlCITzuaH9Bno5M82koXpzaIapZPRfg6mTLY/edit?usp=sharing
- Progress Report slides: https://docs.google.com/presentation/d/15fqNBxk8tFoSV4Gi79fIE5dt1A0FjUX9nyjMYEOsKOw/edit?usp=sharing

## Literature

From the Oct 15 Progress Report slides. The notebook's PDF filenames are descriptive and
don't match the real titles; the mapping is in brackets.

| # | Paper | Result | Implication for us |
| --- | --- | --- | --- |
| 1 | **Back Out: End-to-end Inference of Common Points-of-Failure in the Internet**, Heidemann et al. 2018 [*Clustering Correlated Internet Outages…*] | Clustering temporally correlated outages identifies networks that share points of failure | Supports clustering related outages; correlation ≠ root cause. This is the "Heidemann paper" behind the /24-block feedback |
| 2 | **Destination Unreachable: Characterizing Internet Outages and Shutdowns**, Bischof et al. 2023 (both reviewed) | Distinct temporal and measurement traits separate government shutdowns from spontaneous outages | **Most relevant to the shutdown priority.** Use duration, timing, recurrence and IODA signals as features |
| 3 | **How to Find Correlated Internet Failures**, Dainotti et al. 2019 [*Detecting Shared Internet Failures…*] | Geo- and temporally-correlated disruptions reveal shared failures, including small ones | Add geographic scope, affected networks and temporal correlation to features and clustering |
| 4 | **DIAGNET: Towards a Generic, Internet-Scale Root Cause Analysis Solution**, Bonniot et al. 2020 [*ML-Based Internet Root-Cause Diagnosis with Previously Unseen Faults*] | ML diagnoses service-degradation types and fault locations, including unseen scenarios | ML can find cause-distinguishing patterns in measurements |
| 5 | **Outage Cause Classification of Power Distribution Systems with ML and Real-World Data**, Sun et al. 2022 [*ML-Based Outage Cause Classification Using Time-Series…*] | Time series + contextual info works for cause classification (power-grid domain) | Combine raw IODA patterns with engineered features and context |
| 6 | **Machine Learning-Based Network Status Detection and Fault Localization**, Mohammed et al. 2021 [*Supervised Network Fault Classification Using Gradient Boosting*] | Gradient boosting distinguishes network conditions and localizes faults (emulated network) | GBT as a supervised baseline |
| 7 | *Time-Series Clustering Algorithms, Similarity Measures, and Feature Extraction* (in notebook, not in slides) | — | Methods reference for clustering and similarity measures |

**Stated research gap:** prior work covers outage characterization, shared-failure
detection and network fault classification. Nobody has compared **supervised and
unsupervised approaches for identifying causes from IODA measurements** specifically.

**Feature framing from the slides:**
- Raw inputs: BGP (control plane, route visibility), Active Probing (data-plane reachability),
  Telescope/IBR (background radiation to unused address space)
- Base features: temporal (duration, start/end, recurrence), geographic footprint,
  network scope (ASNs, IP prefixes)
- Advanced features: signal divergence across the three signals, and correlation features
  (geographic and temporal overlap, for shared points of failure)

Lit review doc (`Literature Review.docx`) is not yet in this repo.

## Pipeline: 2022+ event population and KIO labels (built 2026-11-04)

Run from the repo root with `.venv/bin/python scripts/<n>.py`, in order. IODA responses are
cached in `data/cache/ioda/` (gitignored), so reruns don't hit the API.

| Script | Output | What it does |
| --- | --- | --- |
| `src/ioda_client.py` | — | IODA v2 client: retries with backoff, on-disk JSON cache, `outage_events`, `raw_signals` |
| `01_pull_events.py` | `data/interim/ioda_events_raw.csv` | Automated country-level `/outages/events`, 2022-01-18 → 2025-12-31, by month (a window that keeps failing is bisected) |
| `02_clean_kio.py` | `data/processed/kio_2022_2025.csv` | KIO 2022–25 deduped across yearly files, ISO-2 codes, `full_network` / `nationwide` flags |
| `03_build_episodes.py` | `data/processed/episodes.csv` | Merge per-signal events into country episodes (gap ≤ 1 h, network signals only, no sarima), count signals, flag gtr overlap, KIO match using the DU rule |

**Results (first run):**
- 50,587 raw events → **22,700 episodes** (240 countries). **1,200 are `documented_like`**
  (≥2 network signals, which is IODA's documentation bar). Combos: BGP+AP 1,096, BGP+IBR 67,
  all three 25, AP+IBR 12.
- KIO matches among `documented_like`: **168 episodes** (146 nationwide). Iraq 91 (daily exam
  shutdowns) and Syria 42 dominate, so **group by KIO record or country when splitting and
  validating**, or Iraq exams will swamp everything.
- KIO full-network **nationwide** records matched by at least one episode: **27/89 (30%)**. That's
  in line with the 19–26% country-level match rate in Gaps in the Record. Subnational: 16/731
  (expected, since these need `region`-level episodes).
- **Long-duration artifacts:** 316 `documented_like` episodes last more than 72 h (the longest
  run ~1,800 h). Several small territories (ST, LI, GI) start at the same minute
  (2024-09-24 17:29) and last about 67 days, which looks like a measurement-side issue rather
  than real outages. **First clustering population = `documented_like` & `duration_h ≤ 72`: 884
  episodes, 150 KIO-matched.**
- Data gap: `/outages/events` returns HTTP 500 for **2023-09-18 19:30 → 2023-09-22 13:30 UTC**,
  even one day at a time.
- KIO dedup gives 89 nationwide full-network records, not the 97 counted earlier from the raw
  yearly files.

**Next:** pull raw BGP/AP/IBR (+gtr) for each episode with a pre-event baseline window and
compute the clustering features (relative drop per signal, onset/recovery slope, cross-signal
agreement/lag, baseline variability, local start hour/minute, 24 h recurrence).

## Results on documented outages (updated 2026-11-17)

Michael's work (`dataset_tests`, then his 2026-11-17 pushes to `main`) is merged. His
`IODA-outage-features.csv` (4,915 documented 2022+ observations, BGP/AP shape features) is
the input. On 2026-11-17 he recomputed the features of 43 records against their documented
UTC windows, and all outputs below were regenerated from that version.

| Script | Output | What it does |
| --- | --- | --- |
| `04_label_observations.py` | `data/processed/observations_labeled.csv` | Documented cause (via `source_record`), KIO match, local start hour, 24 h recurrence, duplicate flag |
| `05_cluster.py` | `results/clustering_report.md`, `results/figures/`, `data/processed/clusters.csv` | Ward k-sweep with per-k stability/AMI, linkage + K-means comparison, AMI with permutation p and country-bootstrap CI |
| `06_supervised_baseline.py` | `results/supervised_report.md` | Logistic / RF shutdown-vs-not, leave-one-country-out (LOCO), feature ablation |
| `07_plot_cluster_examples.py` | `results/figures/cluster_examples_shape_country_{typical,labeled}.png` | Real BGP/AP traces nearest each country-scope cluster centroid (uses the IODA API, cached) |
| `08_du_timing_baseline.py` | `results/timing_baseline_report.md` | Timing-only model on Destination Unreachable 2018-21 and transfer to 2022+ |

### Labels and population

- Only 253/4,915 observations have a documented cause. The DU country-level KIO rule
  **over-matches** here: 350 of 515 matches came from *subnational* KIO records (338: an
  Indian district, a Ukrainian oblast) or nationwide records running > 30 days (12), applied
  to whole-country or ASN outages. The strict `label_shutdown` therefore requires a documented
  Government-Ordered/Exams cause **or** a match to a *nationwide* KIO record of ≤ 30 days
  (202 shutdown / 66 outage). `label_shutdown_loose` keeps the original rule for sensitivity.
- Documentation wins over KIO: a documented outage/conflict cause is never relabeled a shutdown.
- **115 records overlap an earlier record on the same entity** (e.g. two records for one
  Syrian exam shutdown, 5 min apart) and are dropped as duplicates.
- Population: duration ≤ 72 h, not a duplicate, all features present → **4,098**
  (asn 2,715 / region 831 / country 552). Strict labels: **176 shutdown / 46 outage**.
  IR/IQ/SY supply ~80% of the shutdown labels.

### Clustering (unsupervised)

`recur_24h` stays 0/1 and everything else is z-scored. (Z-scoring the rare binary first
produced a "daily-recurring cluster" that was a **scaling artifact**, so don't present it.)

| run | n | k | silhouette | stability | AMI | AMI 95% CI (by country) |
| --- | --- | --- | --- | --- | --- | --- |
| shape_all | 4,098 | 8 | 0.29 | 0.60 | 0.046 | [0.020, 0.296] |
| timing_all | 4,098 | 6 | 0.19 | 0.65 | 0.030 | [0.006, 0.288] |
| **shape_country** | 552 | 5 | **0.39** | 0.66 | **0.146** | **[0.028, 0.532]** |
| timing_country | 552 | 3 | 0.25 | 0.82 | 0.156 | [0.036, 0.458] |

- **The robust statement is across k, not at one k.** The silhouette-chosen k is fragile
  (dropping 2% duplicates moved shape_all from k = 3 to 8). **Country-scope AMI is
  0.14–0.20 for every k in 3..8; all-scope stays at 0.02–0.05.** Mixing country, region and
  ASN observations washes the signal out.
- **Country-scope clusters (shape_country, k = 5) are national shutdown styles** (labeled
  base rate 75% shutdown):

  | Signature | n | labeled shutdown / outage | Who |
  | --- | --- | --- | --- |
  | Total blackout: BGP and AP ~96% down, AP recovers more slowly than BGP | 40 | 32 / 0 | all Syria (exams) |
  | Partial step cut: BGP ~30%, AP ~59% down together, abrupt start/end, ~06:00 local | 144 | 44 / 9 | Iraq (exams), Comoros, Chad, Tajikistan |
  | Barely visible: < 10% drop in both signals | 130 | 12 / 10 | Iran (mobile/throttling) + cable cuts |
  | AP-only partial dip, no BGP drop | 233 | 7 / 12 | mostly ordinary outages (cable cuts, technical) |
  | Drop that outlasts the documented window | 5 | 0 / 0 | likely mis-documented end times |

  Part of the AMI is cluster ≈ country. That's itself the finding: there isn't one shutdown
  signature, there are a few national *styles*, and Iran's shutdowns are nearly invisible
  to BGP/AP (consistent with Gaps in the Record).
- Average and complete linkage on all scopes are degenerate (one cluster holds 96–99.7%).
  Michael's notebooks use complete linkage **per scope** with 7 features and get usable
  trees. His cause-validation notebook reports AMI up to 0.48 (country, k = 14, 79 labeled)
  and 0.61 (region, k = 7, 41 labeled). Those are selected at high k on few labels and not
  grouped by country, so they're likely optimistic. **Agree on one validation protocol before
  the final slides.**
- **Shared-protocol comparison** (`scripts/09_compare_protocols.py` →
  `results/protocol_comparison.md`): Michael's complete-linkage/7-feature method and Ward/11
  run per scope on the **same rows** (482 country / 802 region / 2,696 asn), with k chosen
  without labels and the same country-grouped validation.
  - **Both methods agree that only country scope has structure:** AMI 0.18–0.31 at every k
    (complete7 k = 2: 0.309; ward11 k = 4: 0.197). Region and ASN: 0.06–0.14 at the chosen
    k, CIs include 0, and only 61 / 29 labels.
  - **Honest caveat:** on this population the country-bootstrap CI lower bound is just below
    0 for both (−0.013 / −0.007), and AMI without IR/IQ/SY is ~0.07. The country signal is
    real in-sample (permutation p = 0.002) but **driven by a handful of national styles**.
    Say so on the slides.
  - Ward is more stable (bootstrap ARI 0.60–0.81 vs. 0.42–0.49 for complete). complete7's
    k = 2 country split is essentially "big drop vs. small drop" (245 / 237).
  - Michael's k rule is label-free, so it's fine. Only his exploratory high-k AMI table in the
    cause-validation notebook is optimistic.
  - **Michael's follow-up notebooks (2026-11-19)** reach the same conclusion independently:
    - `notebooks/IODA-linkage-feature-and-cause-comparison.ipynb`: Ward vs. complete × 7 vs.
      11 features on the same 3,980 rows as 09. Stricter label-free cut rule: highest
      silhouette among cuts with stability ≥ 0.5 and every cluster ≥ 2%. **Ward is
      consistently more stable** (country 0.88–0.92 vs. 0.14–0.60 for complete). Exams and
      cable cuts each concentrate in distinct clusters across configurations (reported with
      distinct countries and country-days as independence checks).
    - Same notebook, signals beyond timing (logistic, LOCO, 111 country-level outages, 29
      countries): timing 0.890, timing + 7 signal features 0.852, **timing + cluster
      indicator 0.928** (paired-difference CI includes 0). This **independently reproduces**
      our ablation; the cluster indicator is a hint that clusters add signal, not a finding.
    - `notebooks/IODA-seven-feature-Ward-complete-confirmed-causes.ipynb`: validates against
      the 165 causes explicitly marked *Confirmed* (54 government-ordered, 42 exams, 20
      cable-cut, 17 war, …), a stricter label than ours.
  - **Method decision (pending team confirmation):** Ward as the main method, complete linkage
    as a robustness check. Both analyses point there.
- **Candidate unlabeled shutdowns:** the typical members of the partial-cut cluster include
  TD 2024-05-13 (03:00 local), NE 2023-05-16 and 2023-05-19 (03:00–04:00 local, same shape
  3 days apart) and SD 2023-06-20. **None has a KIO record within ±30 days**, and SD falls
  during the war. They're unconfirmed, so present them as "worth checking", not as discoveries.

### Supervised (secondary)

Strict labels, 222 labeled (country scope: 126, 29 countries). LOCO = the model never sees
the test country. 95% CIs resample countries.

| features | all scopes, logistic | all scopes, RF | country, logistic | country, RF |
| --- | --- | --- | --- | --- |
| **timing only** (hour sin/cos, recur_24h, log duration) | **0.78** | 0.71 | **0.87** | **0.90** [0.75, 0.98] |
| signal shape only (11) | 0.66 | 0.54 | 0.41 | 0.62 |
| timing + shape (15) | 0.73 | 0.64 | 0.63 | 0.82 |
| (timing + shape, random 5-fold, leaky) | 0.86 | 0.91 | 0.91 | 0.96 |

- **Across countries, timing beats signal shape, and adding shape doesn't help.** Shape is
  country-specific (see the clusters), so it doesn't transfer to a country the model hasn't seen.
  Random folds inflate AUC by 0.1–0.3 because the model learns each country's style.
- **The timing signature holds across eras.** A timing-only logistic model trained on
  Destination Unreachable 2018-21 (219 labeled, 149/70, 50 countries; LOCO AUC 0.90) scores
  **AUC 0.89 on 2022+ country-scope labels** (0.73 on all scopes) with no 2022+ training data.

  | era | label | n | median duration (h) | starts 04:00–08:00 local | recurs at 24 h |
  | --- | --- | --- | --- | --- | --- |
  | 2018-21 | outage | 70 | 5.0 | 11% | 0% |
  | 2018-21 | shutdown | 149 | 5.5 | 43% | 56% |
  | 2022+ | outage | 46 | 4.2 | 15% | 0% |
  | 2022+ | shutdown | 176 | 3.0 | 47% | 34% |

### Caveats to state in the presentation

- Selection: documented IODA outages plus KIO. The labeled set is ~75–80% shutdowns, so
  compare cluster rates with that base rate. AMI is the better summary than ARI here.
- IR/IQ/SY dominate shutdown labels, so always validate grouped by country.
- Only 46 (2022+) / 70 (2018-21) non-shutdown outages are labeled, so negatives are the
  binding constraint and the CIs are wide.
- `recur_24h` is computed among *documented* records, so it partly reflects documentation
  practice (exam seasons get documented day after day).
- DU times are taken as UTC. Multi-zone countries (US, RU, BR…, 1,595 rows) use one zone.

### Open items

- Michael: commit `outputs/build_ioda_features.py`. The raw bulk payloads are committed as
  of 2026-11-19 (`data/raw/ioda_api/bulk_v1/`, 216 MB), but without the script the feature
  CSV still can't be rebuilt.
- Agree on a validation protocol across both clustering approaches. `09_compare_protocols.py`
  implements one (label-free k, same rows, country-grouped CI), so start from its numbers.
- More non-shutdown labels (2022+ IODA reports, Cloudflare Radar, which needs an API token).
- IBR drop features from Michael's raw payloads; region-scope run.
