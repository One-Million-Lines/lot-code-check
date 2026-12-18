"""Adapters for Tesseract TSV text recognition and front-facing EAN-13 image decode."""

import csv
import io
import re
import subprocess
from pathlib import Path

from .barcodes import decode_image
from .common import digest, write_json
from .images import read_image

LABEL = re.compile(r"^(LOT|EXP|GTIN)\s*:?\s*(\S+)\s*$", re.IGNORECASE)


def parse_tsv(tsv: str) -> dict:
    lines = {}
    for row in csv.DictReader(io.StringIO(tsv), delimiter="\t"):
        if row.get("level") != "5" or not row.get("text", "").strip():
            continue
        group = (row["page_num"], row["block_num"], row["par_num"], row["line_num"])
        lines.setdefault(group, []).append((row["text"], float(row["conf"]) / 100))
    parsed = {}
    duplicates = set()
    field_names = {"LOT": "lot", "EXP": "expiry", "GTIN": "gtin"}
    for tokens in lines.values():
        match = LABEL.fullmatch(" ".join(word for word, _ in tokens))
        if not match:
            continue
        field = field_names[match[1].upper()]
        if field in parsed:
            duplicates.add(field)
        parsed[field] = {
            "value": match[2],
            "confidence": max(0, min(1, min(c for _, c in tokens))),
        }
    return {key: v for key, v in parsed.items() if key not in duplicates}


def scan(label: Path, barcode: Path, package: str, order: str, output: Path) -> dict:
    try:
        completed = subprocess.run(
            ["tesseract", str(label.resolve()), "stdout", "--psm", "6", "tsv"],
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
    except FileNotFoundError as exc:
        raise ValueError(
            "Tesseract executable is required for OCR image scanning"
        ) from exc
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ValueError("Tesseract could not read the label image") from exc
    result = {
        "package_id": package,
        "work_order": order,
        "ocr": parse_tsv(completed.stdout),
        "barcode": decode_image(read_image(barcode)),
        "evidence_ref": label.name,
        "image_sha256": {"label": digest(label), "barcode": digest(barcode)},
    }
    write_json(output, [result])
    return result
