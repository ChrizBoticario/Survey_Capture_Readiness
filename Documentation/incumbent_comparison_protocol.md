# Incumbent Comparison & Pilot Evidence Protocol

This worksheet closes the remaining **Product Evidence** (`NEEDS EVIDENCE`) items in [qualification-review.md](../Results/qualification-review.md) without fabricating data. Complete it only after identifying a real civil survey / earthworks team and obtaining an authorized or synthetic fixture.

## 1. Target team intake

| Field | Value to record |
| --- | --- |
| Team / role interviewed | `[MISSING]` |
| Survey processor & version (Propeller, KlauPPK, DJI Terra, PIX4Dmapper, other) | `[MISSING]` |
| Jobs cross multiple processors? | `[Yes / No — evidence]` |
| Current pre-upload checklist / script | `[MISSING]` |
| Observed failure frequency (missing files / bad timestamps per 10 flights) | `[MISSING]` |

## 2. Same-input comparison protocol

Author or authorize **one matched scenario** containing:
1. Direct-child JPEG folder matching the target team's naming convention.
2. One normalized manifest (CSV or JSON) for Survey Capture Readiness **plus** the native sidecar/MRK/RINEX package expected by the incumbent tool.
3. Three deliberate faults: (a) one missing image, (b) one out-of-span timestamp, (c) one unknown or mismatched time base.
4. One clean boundary image at the inclusive end timestamp.

### Run matrix

| Method | Setup required | Missing image caught? | Out-of-span caught? | Unknown time base flagged? | Wall-clock time (s) | Notes / limits |
| --- | --- | --- | --- | --- | --- | --- |
| Manual vendor checklist | Spreadsheet / printed list | `[ ]` | `[ ]` | `[ ]` | `[MISSING]` | |
| Installed incumbent tool (`[name/version]`) | Native package | `[ ]` | `[ ]` | `[ ]` | `[MISSING]` | |
| Survey Capture Readiness v1.0 | Normalized CSV/JSON + folder | `[x]` (verified synthetic) | `[x]` (verified synthetic) | `[x]` (verified synthetic) | `[MISSING]` | Does not inspect EXIF/RINEX/GNSS |

### Decision rule (per research handoff)
- If the installed incumbent tool catches all three faults cleanly inside the team's normal workflow, **screen out** the standalone tool and reuse the incumbent.
- If jobs cross processors and the team lacks a fast, processor-independent local receipt, record the measured time delta and move to the pilot test below.

## 3. Pilot & adoption thresholds (from MAJ-20261211-03-C02)

| Milestone | Target | Observed |
| --- | --- | --- |
| Teams completing anonymized/synthetic trial | 5 teams | `0` (`[MISSING]`) |
| Repeat users after initial trial | 3 repeat users | `0` (`[MISSING]`) |
| Paid-pilot commitments | 2 commitments | `0` (`[MISSING]`) |
| Median review-time reduction vs. manual/native baseline | ≥ 30% | `[MISSING]` |

## 4. Measured synthetic baseline (already completed locally)

- Core contract suite (`Tests/run_tests.py`): **20/20 passed**.
- Tk callback integration (`Tests/run_gui_integration.py`): **15/15 passed** (mocked OS dialogs).
- Extended suite (`Tests/run_extended_suite.py`): **20/20 failure cases**, **20/20 normal/boundary/unsupported cases**, **8/8 UI feature checks**, **22/22 dark-theme contrast pairs** (minimum `6.36:1`). Light-theme contrast remains unaudited.
- 1,000-reference performance benchmark: **82.08 ms** vs. historical target `<= 60,000 ms`.
- These synthetic checks confirm local engineering behavior only; they do **not** replace an incumbent comparison or customer adoption evidence.
