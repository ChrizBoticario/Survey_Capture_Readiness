# Acceptance contract

## Scope

The first slice is a read-only Windows desktop check for normalized capture records. It compares a selected folder of direct-child JPEG files with one CSV or JSON manifest and a user-entered observation span. It does not inspect image metadata, calculate survey accuracy, verify continuity, control equipment, upload files, or predict vendor acceptance.

Target: Windows 10 or 11 x64 with CPython 3.11 or later and Tk enabled. No third-party package is required. Launch from the project root with `python .\Codes\main.py`.

## Input contract

The manifest must contain exactly these fields, in any order: `capture_id`, `file_name`, `captured_at`, `time_base`. The first three values must be non-empty strings. An empty time-base value is treated as unknown. CSV requires one header row and at least one record. JSON requires an object with one `captures` array of records using the same four fields. Extra or missing fields are invalid. Rows are checked in source order, but receipt findings are sorted by code, file name, capture ID, and timestamp.

The selected folder is not searched recursively. Only direct-child `.jpg` and `.jpeg` files are in scope. File-name matching is case-insensitive. The observation start and end and each `captured_at` value must be ISO 8601 timestamps with `Z` or a numeric UTC offset. The observation start must be earlier than or equal to the end. Each row's `time_base` must exactly match the observation time-base label. No time-base conversion or inference occurs. Span endpoints are inclusive.

## Finding codes and status

| Code | Meaning |
| --- | --- |
| `MISSING_FILE` | A manifest row names no direct-child JPEG in the selected folder. |
| `DUPLICATE_CAPTURE_ID` | More than one row uses the same capture ID. |
| `DUPLICATE_FILE_NAME` | More than one row uses the same file name, ignoring case. |
| `DUPLICATE_CAPTURED_AT` | More than one row uses the same timestamp string. |
| `MALFORMED_TIMESTAMP` | A row timestamp is not valid ISO 8601 with an explicit offset. |
| `UNKNOWN_TIME_BASE` | The row's time-base label is empty or `unknown` (case-insensitive). |
| `TIME_BASE_MISMATCH` | A row's declared time base differs from the span's label. |
| `OUT_OF_SPAN` | A parseable, matching-time-base timestamp is outside the inclusive span. |
| `UNREFERENCED_FILE` | A direct-child JPEG is not named by any manifest row. |

`REVIEW_REQUIRED` means at least one finding exists. `NO_LOCAL_FINDINGS` means the supported local checks found no issue. Neither status means the data is accurate or that a vendor will accept it. Invalid input produces a clear error and no receipt.

## Requirements

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| SCR-01 | Select the folder and manifest, enter the span, run the check, and save a JSON receipt through the GUI. | Complete the synthetic scenario through the normal GUI and inspect the saved receipt. |
| SCR-02 | Report missing files and duplicate IDs, file names, and timestamps by stable code. | Compare each finding with a precomputed expected result. |
| SCR-03 | Apply explicit-offset, exact time-base matching and inclusive span bounds. | Check in-span, boundary, out-of-span, malformed, unknown, and mismatched rows. |
| SCR-04 | Never report ambiguous or unsupported input as having no local findings. | Confirm every relevant finding yields `REVIEW_REQUIRED`; invalid input yields no receipt. |
| SCR-05 | Leave input unchanged and produce byte-identical receipt JSON for identical supported input. | Hash inputs before and after; repeat with the same selected output path and compare bytes. |
| SCR-06 | Explain invalid paths, malformed manifests, and invalid spans with a recovery action. | Exercise each listed failure and confirm no partial receipt is saved. |
| SCR-07 | Make primary controls keyboard reachable and operable. | On Windows, use Tab/Shift+Tab and Enter/Space through all fields and actions; observe visible focus. |

## Frozen representative scenario

Synthetic folder contents: `IMG_001.JPG` and `IMG_003.JPG`. No `IMG_002.JPG` exists. Span: UTC `2026-01-01T10:00:05Z` through `2026-01-01T10:00:20Z`, inclusive. Manifest rows:

| Capture ID | File name | Captured at | Time base |
| --- | --- | --- | --- |
| C001 | IMG_001.JPG | 2026-01-01T10:00:00Z | UTC |
| C002 | IMG_002.JPG | 2026-01-01T10:00:10Z | unknown |
| C003 | IMG_003.JPG | 2026-01-01T10:00:20Z | UTC |

Expected: `REVIEW_REQUIRED`; `IMG_001.JPG` has `OUT_OF_SPAN`; `IMG_002.JPG` has `MISSING_FILE` and `UNKNOWN_TIME_BASE` and is not also assigned `OUT_OF_SPAN`; `IMG_003.JPG` has no finding. The receipt has no wall-clock field. Finding order follows the stable sort rule above. Input bytes remain unchanged.

## Failure cases

Missing folder and missing manifest, malformed CSV/JSON, missing/extra fields, no manifest records, and invalid or reversed span stop the run before receipt creation. A row timestamp without an offset creates a `MALFORMED_TIMESTAMP` finding. Duplicate IDs/file names/timestamps and unknown or mismatched time bases create findings so the user can inspect all affected records. Correct the input and run the check again.

## Deferred evidence

The historical 20-failure/20-normal-or-unsupported suite and the ≤60 s target for 1,000 references are not acceptance claims for this first GUI slice. Add them only after the baseline and target hardware are defined. The installed native-tool comparison, buyer usability, adoption, willingness to pay, and product qualification remain open. The current research handoff is `needs evidence`.

## Review and enforcement

Product planning proposed this contract. A Test Engineer reviewed it before implementation and approved it after the schema, codes, fixture, determinism, and deferred-evidence rules were made explicit. This is procedural separation. The contract and fixtures are not protected from edits by permissions in this local workspace.
