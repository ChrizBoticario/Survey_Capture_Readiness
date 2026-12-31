# Survey Capture Readiness

Survey Capture Readiness is a local, offline, read-only Windows desktop app that checks whether a normalized capture manifest (CSV or JSON) names direct-child JPEG files in a selected folder and whether explicit timestamps fit a declared observation span.

Before uploading to an existing survey service, a technician selects the folder and manifest, enters the observation span, and runs a local check. The app highlights missing files, duplicate records, and timestamp or time-base issues with color-coded rows, summary badges, interactive filter chips, and sortable columns, then exports or copies a deterministic JSON receipt. A clear local check (`NO_LOCAL_FINDINGS`) does **not** prove survey accuracy or predict vendor acceptance.

## Features

- **Dark precision UI**: Custom styled `clam` theme harmonized with the project's survey reticle visual identity, Windows High-DPI awareness, Windows dark title bar (Win10/11), and multi-resolution bundled app icon (`Codes/assets/app.ico`).
- **Accessible contrast & keyboard-first UX**: Programmatically verified WCAG AA contrast across all 22 text/surface pairs (minimum **6.36:1**), visible lime focus rings, semantic icons paired with status text (never color alone), startup focus on the capture-folder entry, and full shortcuts (`Alt+F` folder, `Alt+M` manifest, `Alt+R` / `Ctrl+Enter` run check, `Alt+S` save receipt).
- **Interactive findings workspace**: Status pill + summary banner (`READY`, `REVIEW_REQUIRED`, `NO_LOCAL_FINDINGS`, `INPUT_ERROR`), dynamic filter chips per finding code, clickable ascending/descending column sorting, horizontal + vertical scrollbars, **Copy JSON** clipboard export, and **Clear** reset.
- **Deterministic, read-only core**: Pure Python 3.11+ standard library runtime. Source folders and manifests are never modified, and repeated runs produce byte-identical JSON with no wall-clock field.
- **Input safety**: Blocks saving receipts inside the checked capture folder or overwriting the checked manifest (even if fields are edited after a check). Empty folder/manifest fields fail cleanly with field-level error highlighting.

## Run from Source

Requires 64-bit Windows 10 or 11 with Python 3.11+ and Tkinter enabled. No third-party runtime packages are required.

```powershell
python --version
python .\Codes\main.py
```

## Supported Input Contract

The manifest contains exactly `capture_id`, `file_name`, `captured_at`, and `time_base` for each record (CSV header or JSON `{"captures": [...]}`).

```json
{
  "captures": [
    {
      "capture_id": "C001",
      "file_name": "IMG_001.JPG",
      "captured_at": "2026-01-01T10:00:10Z",
      "time_base": "UTC"
    }
  ]
}
```

Only direct-child `.jpg` and `.jpeg` files are checked (case-insensitive, non-recursive). Timestamps require `Z`/`z` or a numeric UTC offset. See [Documentation/acceptance.md](Documentation/acceptance.md) for the complete schema and finding codes.

## Local Tests & Verification

The owner-only `Tests/` folder is Git-ignored. From the project root:

```powershell
python .\Tests\run_tests.py
python .\Tests\run_gui_integration.py
python .\Tests\run_extended_suite.py
```

Latest verified results:
- `Results/automated-check.json`: **20/20** core contract checks passed.
- `Results/gui-integration.json`: **16/16** Tk callback integration checks passed (mocked OS dialogs), including a regression check that the findings table fills its card.
- `Results/extended-verification.json`: **20/20** seeded failure cases, **20/20** normal/boundary/unsupported cases, **8/8** UI feature checks, **22/22** dark-theme contrast pairs (min **6.36:1**), and **1,000-reference benchmark: 84.04 ms** (target ≤ 60,000 ms). Light-theme contrast still needs its own audit.

## Build & Portable Release

PyInstaller is needed only on the build machine:

```powershell
python -m pip install --user PyInstaller
python -m PyInstaller --noconfirm --clean --windowed --name SurveyCaptureReadiness `
  --icon "$PWD\Codes\assets\app.ico" `
  --add-data "$PWD\Codes\assets\app.ico;assets" `
  --distpath "$PWD\Codes\dist_v1.1" `
  --workpath "$PWD\Codes\build" `
  --specpath "$PWD\Codes" `
  "$PWD\Codes\main.py"
```

Run `Codes\dist_v1.1\SurveyCaptureReadiness\SurveyCaptureReadiness.exe`. Keep the full `SurveyCaptureReadiness` directory together — it contains the executable, bundled Python/Tk runtime, and icon asset. The current portable archive is `Releases/SurveyCaptureReadiness-v1.1.0-win64.zip`; its SHA-256 is listed in `Releases/SHA256SUMS.txt`. This is a portable desktop package, not a signed MSI/EXE installer.

## Scope, Limits & Open Qualification Evidence

The app checks file presence and normalized manifest timestamps only. It does **not** inspect EXIF, decode vendor sidecars/RINEX, verify position or time accuracy, check continuity, certify flights, or upload data. Real OS file-dialog clicks, physical keyboard traversal on the packaged EXE, and a same-input comparison against an installed incumbent processor remain open. See:
- [Documentation/standards_and_research.md](Documentation/standards_and_research.md)
- [Documentation/incumbent_comparison_protocol.md](Documentation/incumbent_comparison_protocol.md)
- [Results/independent-verification.md](Results/independent-verification.md)
- [Results/qualification-review.md](Results/qualification-review.md)
