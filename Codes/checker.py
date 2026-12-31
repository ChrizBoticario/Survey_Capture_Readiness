"""Deterministic, read-only checks for normalized survey capture inventories."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FIELDS = {"capture_id", "file_name", "captured_at", "time_base"}
SCHEMA_VERSION = "1.0"


def parse_timestamp(value: str, label: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} is empty.")
    normalized = value.strip()
    if normalized.endswith(("Z", "z")):
        normalized = normalized[:-1] + "+00:00"
    try:
        result = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"{label} must use ISO 8601 with Z or a numeric UTC offset.") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(f"{label} must include Z or a numeric UTC offset.")
    return result


def load_records(manifest_path: Path) -> list[dict[str, str]]:
    suffix = manifest_path.suffix.casefold()
    try:
        if suffix == ".csv":
            with manifest_path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if reader.fieldnames is None or set(reader.fieldnames) != FIELDS or len(reader.fieldnames) != len(FIELDS):
                    raise ValueError("CSV header must contain exactly capture_id, file_name, captured_at, and time_base.")
                records = list(reader)
                if any(None in row for row in records):
                    raise ValueError("A CSV row has more values than the header.")
        elif suffix == ".json":
            data = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict) or set(data) != {"captures"} or not isinstance(data["captures"], list):
                raise ValueError('JSON must be an object with exactly one "captures" array.')
            records = data["captures"]
        else:
            raise ValueError("Choose a CSV or JSON manifest.")
    except (OSError, json.JSONDecodeError, csv.Error) as exc:
        raise ValueError(f"Cannot read the manifest: {exc}") from exc

    if not records:
        raise ValueError("The manifest must contain at least one capture record.")
    normalized_records: list[dict[str, str]] = []
    for index, record in enumerate(records, start=2):
        if not isinstance(record, dict) or set(record) != FIELDS:
            raise ValueError(f"Manifest record {index} must contain exactly the four supported fields.")
        converted: dict[str, str] = {}
        for field in FIELDS:
            value = record[field]
            if value is None:
                value = ""
            if not isinstance(value, str):
                raise ValueError(f"Manifest record {index}: {field} must be text.")
            converted[field] = value.strip()
        for field in ("capture_id", "file_name", "captured_at"):
            if not converted[field]:
                raise ValueError(f"Manifest record {index}: {field} must not be empty.")
        if "/" in converted["file_name"] or "\\" in converted["file_name"] or converted["file_name"] in {".", ".."}:
            raise ValueError(f"Manifest record {index}: file_name must be a direct child file name.")
        normalized_records.append(converted)
    return normalized_records


def _finding(code: str, record: dict[str, str] | None = None, file_name: str | None = None) -> dict[str, str]:
    item = {"code": code}
    if record:
        item.update({"capture_id": record["capture_id"], "file_name": record["file_name"], "captured_at": record["captured_at"]})
    elif file_name:
        item["file_name"] = file_name
    return item


def inspect(folder: Path, manifest: Path, span_start: str, span_end: str, span_time_base: str) -> dict[str, Any]:
    folder = folder.expanduser().resolve()
    manifest = manifest.expanduser().resolve()
    if not folder.is_dir():
        raise ValueError("Capture folder does not exist. Select an existing folder and run the check again.")
    if not manifest.is_file():
        raise ValueError("Manifest file does not exist. Select an existing CSV or JSON file and run the check again.")
    if not span_time_base.strip():
        raise ValueError("Observation time base is empty. Enter the declared time base and run the check again.")

    start = parse_timestamp(span_start, "Observation start")
    end = parse_timestamp(span_end, "Observation end")
    if end < start:
        raise ValueError("Observation end is earlier than the start. Correct the span and run the check again.")
    records = load_records(manifest)
    local_files = {entry.name.casefold(): entry.name for entry in folder.iterdir() if entry.is_file() and entry.suffix.casefold() in {".jpg", ".jpeg"}}
    findings: list[dict[str, str]] = []
    seen_ids: dict[str, list[dict[str, str]]] = defaultdict(list)
    seen_names: dict[str, list[dict[str, str]]] = defaultdict(list)
    seen_times: dict[str, list[dict[str, str]]] = defaultdict(list)
    referenced_names: set[str] = set()
    for record in records:
        seen_ids[record["capture_id"].casefold()].append(record)
        seen_names[record["file_name"].casefold()].append(record)
        seen_times[record["captured_at"]].append(record)
        referenced_names.add(record["file_name"].casefold())
        if record["file_name"].casefold() not in local_files:
            findings.append(_finding("MISSING_FILE", record))

        time_base = record["time_base"].strip()
        row_is_comparable = True
        if not time_base or time_base.casefold() == "unknown":
            findings.append(_finding("UNKNOWN_TIME_BASE", record))
            row_is_comparable = False
        elif time_base != span_time_base.strip():
            findings.append(_finding("TIME_BASE_MISMATCH", record))
            row_is_comparable = False
        try:
            captured = parse_timestamp(record["captured_at"], "Captured timestamp")
        except ValueError:
            findings.append(_finding("MALFORMED_TIMESTAMP", record))
            row_is_comparable = False
        else:
            if row_is_comparable and not (start <= captured <= end):
                findings.append(_finding("OUT_OF_SPAN", record))

    for group in seen_ids.values():
        if len(group) > 1:
            findings.extend(_finding("DUPLICATE_CAPTURE_ID", row) for row in group)
    for group in seen_names.values():
        if len(group) > 1:
            findings.extend(_finding("DUPLICATE_FILE_NAME", row) for row in group)
    for group in seen_times.values():
        if len(group) > 1:
            findings.extend(_finding("DUPLICATE_CAPTURED_AT", row) for row in group)
    for folded_name, actual_name in local_files.items():
        if folded_name not in referenced_names:
            findings.append(_finding("UNREFERENCED_FILE", file_name=actual_name))

    findings.sort(key=lambda item: (item["code"], item.get("file_name", "").casefold(), item.get("capture_id", "").casefold(), item.get("captured_at", "")))
    return {
        "schema_version": SCHEMA_VERSION,
        "status": "REVIEW_REQUIRED" if findings else "NO_LOCAL_FINDINGS",
        "scope": "Direct-child JPEG presence and normalized manifest timestamp-span consistency only.",
        "observation_span": {"start": span_start.strip(), "end": span_end.strip(), "time_base": span_time_base.strip(), "inclusive": True},
        "inputs": {"folder_name": folder.name, "manifest_name": manifest.name, "record_count": len(records), "jpeg_count": len(local_files)},
        "findings": findings,
        "interpretation": "NO_LOCAL_FINDINGS is not a survey-accuracy result or a prediction of vendor acceptance.",
    }


def receipt_bytes(receipt: dict[str, Any]) -> bytes:
    return (json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
