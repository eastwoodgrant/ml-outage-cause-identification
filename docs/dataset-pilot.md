# Outage dataset comparison pilot

This pilot compares the legacy Destination Unreachable documentation with the supplied
Investigated IODA outages - Combined.csv. Both remain unchanged raw sources. The
Combined export is the proposed primary population, pending reconciliation; it is not
a lossless replacement for the legacy CSV. Raw annotations must remain traceable.

Run from the repository root (Python 3.10+; no third-party dependencies):

```powershell
python -B -m unittest discover -s tests -v
python -B tools/compare_outages.py --old "data/raw/destination_unreachable/ioda_investigated_outages_cleaned_phase1+2.csv" --new "data/raw/investigated_ioda/Investigated IODA outages - Combined.csv" --output "data/processed/documentation_comparison"
```

The output includes input SHA-256 hashes, record counts and date coverage, cause counts,
row match candidates, field differences, and per-record quality flags. Record numbers
count CSV records (header = 1), not physical lines; quoted multiline cells are supported.

Matching uses IDs only when unique in both files. Otherwise it uses country and parsed
begin/end wall times, with geographic context or shared-field equality to narrow
multiple candidates. Multiple old records claiming one new record are flagged as
collisions. Matches remain candidates for human review, especially ID-based matches
with changed timestamps. Containment is a separate multiset comparison over shared
columns after whitespace/case normalization; it does not assert raw-byte equivalence.

Notes and Notes - DataWorks are compared to expose possible information loss, not
assumed to share provenance. Dates have no established timezone. Ongoing/missing end
times remain distinct from malformed dates and from zero-duration events. Incorrect
weekday labels and reversed durations are flagged; nothing is silently repaired.

Before IODA retrieval or clustering: reconcile ambiguous/colliding records and lost
notes; establish timezone and event-boundary rules; derive country/region/ASN entity
identifiers; preserve Unknown/Unconfirmed as annotation status rather than explanatory
causes; verify historical signal coverage in a small retrieval pilot; then define
baseline windows, missing-data policies, and numerical feature calculations.

No notebooks are executed, packages installed, or API requests made by this pilot.
