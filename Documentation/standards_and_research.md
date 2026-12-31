# Standards and research notes

## Research basis

Propeller's official PPK upload guidance describes missing inputs, duplicate timestamp entries, and an observation span that does not cover image timestamps. Its public PPK specification requires image, GNSS, and metadata files to match; it also describes duplicate metadata checks and timestamp bounds. The repository includes a local EXIF checker and RINEX checker. The EXIF script uses ExifTool and reports missing tags. The RINEX script checks required headers and counts satellites with L1/L2 SNR above a threshold by epoch. These are component checks. The same repository also includes `dji_to_propeller_ppk.py`, a more direct DJI-to-Propeller conversion workflow: it copies and renames JPEGs, filters EXIF tags, converts DJI timestamp MRK data into a metadata CSV, and calls `convbin` to convert `PPKRAW.bin` to RINEX. The converter requires ExifTool and convbin and expects exactly one timestamp MRK and one raw GNSS file per mission. It is a targeted format-conversion workflow rather than a processor-independent readiness receipt. Source inspection shows it passes a fixed `-tr` date to convbin, hard-codes demo metadata, does not check subprocess exit statuses, and filters EXIF fields that appear to omit `CameraSerialNumber` and `SerialNumber`, which the repository's spec marks mandatory. The script was not run; treat that apparent mismatch as a source-level concern, not an observed failed conversion.

KlauPPK's documented processor workflow shows image event counts, observation overlap, coverage warnings, and handling for duplicate file names and duplicate copies. For a single processor, the existing processor workflow is the baseline and may be sufficient. A standalone normalized receipt has a possible residual use only for processor-independent handoffs. No target team's environment was supplied, so the exact gap and user benefit remain unverified.

The primary-source review confirms overlap without proving equivalent workflow. Propeller's current PPK specification describes JPEG-to-metadata matching, image EXIF requirements, GNSS coverage and timestamp rules, and metadata timestamp constraints. Its EXIF and RINEX scripts inspect components, and its DJI converter generates a Propeller-format package from native DJI inputs. That converter is a stronger, targeted incumbent for DJI-to-Propeller preparation. Its additional prerequisites, fixed date argument, hard-coded demo fields, missing subprocess status checks, and apparent omission of two mandatory EXIF fields need fixture validation. It differs from this app's normalized-manifest readiness receipt. KlauPPK documents camera-event counts, time-overlap and base-coverage checks, multi-flight handling, and duplicate photo-name behavior. These are vendor documents, not independent tests of the vendor applications. No vendor tool was installed or run for this project, and no customer-native dataset was supplied.

PIX4D documents image EXIF inspection. DJI documents geospatial workflows. Product differentiation, adoption, and willingness to pay remain unproven.

## Engineering choices and checks

| Basis | Decision | Evidence and limit |
| --- | --- | --- |
| Official Python docs | Use Python 3.11+ with standard-library Tkinter, CSV, JSON, datetime, and pathlib. | Tkinter is Python's standard GUI interface and is documented for Windows. Local interpreter and GUI launch still require project verification. |
| Microsoft keyboard guidance | Keep inputs and actions reachable by keyboard; verify focus and activation in the Windows app. | The folder field now receives initial focus and shortcut events from child inputs reach the window handlers in Tk integration checks. Visible tab order and physical key activation are still unverified. This is not an accessibility conformance claim. |
| Project-specific proposal | Require explicit offsets and an exact time-base label; do not infer conversions. | Prevents silent interpretation but cannot establish that the declared time base is correct. |
| Project-specific proposal | Keep the check read-only and save a deterministic receipt. | Verify fixture hashes and repeated output bytes. The app does not validate file contents. |

## Sources

- [Propeller Aero: PPK upload errors](https://help.propelleraero.com/hc/en-us/articles/19383553528599-Why-Can-t-I-Upload-PPK-Data-Common-Errors-and-How-To-Resolve-Them)
- [Propeller Aero: open PPK specification](https://github.com/PropellerAero/propeller-ppk-spec)
- [Propeller Aero: local EXIF check](https://github.com/PropellerAero/propeller-ppk-spec/blob/main/check_exif.py)
- [Propeller Aero: local RINEX check](https://github.com/PropellerAero/propeller-ppk-spec/blob/main/check_rinex.py)
- [Propeller Aero: DJI PPK to Propeller converter](https://github.com/PropellerAero/propeller-ppk-spec/blob/main/dji_to_propeller_ppk.py)
- [KlauPPK: processing workflow](https://www.klauppk.com/user-manual/processing-workflow)
- [PIX4D: image EXIF metadata guidance](https://support.pix4d.com/hc/en-us/articles/360015702911)
- [DJI Enterprise: geospatial solutions FAQ](https://enterprise-insights.dji.com/blog/geospatial-solutions-faq)
- [Python 3.11 Tkinter documentation](https://docs.python.org/3.11/library/tkinter.html)
- [Microsoft: keyboard accessibility for Windows apps](https://learn.microsoft.com/en-us/windows/apps/design/accessibility/keyboard-accessibility)
- [Microsoft: Win32 accessibility best practices](https://learn.microsoft.com/en-us/windows/win32/winauto/accessibility-best-practices)
- [Microsoft: UI Automation for automated testing](https://learn.microsoft.com/en-us/windows/desktop/WinAuto/uiauto-usefortesting)

## Open evidence

The current research handoff is `needs evidence`. Still open: target-team native-tool comparison, representative user task observation, adoption evidence, and the historical broad fixture/performance evaluation. Engineering behavior on synthetic inputs cannot close those qualification gates. The owner-only suite passes 20 core checks and 15 Tk GUI integration checks. Those checks do not establish visible pointer or physical keyboard behavior, and they do not replace a same-scenario run through an installed incumbent processor.
