"""Reconcile independent visible-text and barcode evidence against an expected work order."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from .barcodes import valid_gtin
from .common import digest, metric, number, read_json, report, table, write_json

FIELDS = ("gtin", "lot", "expiry")
LOT = re.compile(r"[A-Z0-9][A-Z0-9._/-]{0,31}", re.ASCII)


def normalize_gtin(value: str) -> str:
    if not isinstance(value, str) or not valid_gtin(value):
        raise ValueError("invalid GTIN checksum or format")
    return value.zfill(14)


def normalize(field: str, value: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field}: expected text")
    value = value.strip()
    if field == "gtin":
        return normalize_gtin(value)
    if field == "lot":
        if not LOT.fullmatch(value):
            raise ValueError("invalid lot format")
        return value
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value, flags=re.ASCII):
        raise ValueError("expiry must be YYYY-MM-DD")
    return date.fromisoformat(value).isoformat()


def parse_barcode(payload: str) -> dict[str, str]:
    if not isinstance(payload, str):
        raise ValueError("barcode must be text")
    if payload.isdigit():
        return {"gtin": normalize_gtin(payload)}
    # Supported interchange format for already-decoded GS1 element strings.
    match = re.fullmatch(
        r"\(01\)([0-9]{14})(?:\(17\)([0-9]{6}))?(?:\(10\)([A-Z0-9._/-]{1,32}))?",
        payload,
    )
    if not match:
        raise ValueError("unsupported barcode syntax")
    gtin, expiry, lot = match.groups()
    result = {"gtin": normalize_gtin(gtin)}
    if expiry:
        result["expiry"] = normalize(
            "expiry", f"20{expiry[:2]}-{expiry[2:4]}-{expiry[4:]}"
        )
    if lot:
        result["lot"] = normalize("lot", lot)
    return result


def verify(
    order: dict,
    observation: dict,
    min_confidence: float = 0.85,
    require_barcode_lot: bool = False,
) -> dict:
    expected = {field: normalize(field, order[field]) for field in FIELDS}
    problems = []
    evidence = {}
    ocr = observation.get("ocr", {})
    trusted = {}
    for field in FIELDS:
        item = ocr.get(field, {})
        try:
            confidence = number(item.get("confidence"), f"{field} confidence", 0, 1)
            if confidence < min_confidence:
                raise ValueError("low OCR confidence")
            observed = normalize(field, item.get("value"))
        except (ValueError, TypeError, AttributeError) as exc:
            problems.append(
                {
                    "severity": "review",
                    "field": field,
                    "reason": f"OCR evidence unavailable: {exc}",
                }
            )
            continue
        trusted[field] = observed
        evidence[field] = {
            "expected": expected[field],
            "ocr": observed,
            "confidence": confidence,
        }
        if observed != expected[field]:
            problems.append(
                {
                    "severity": "reject",
                    "field": field,
                    "reason": "printed value differs from work order",
                }
            )
    try:
        barcode = parse_barcode(observation.get("barcode"))
    except ValueError as exc:
        barcode = {}
        problems.append({"severity": "review", "field": "barcode", "reason": str(exc)})
    if require_barcode_lot and not {"lot", "expiry"} <= barcode.keys():
        problems.append(
            {
                "severity": "review",
                "field": "barcode",
                "reason": "required lot or expiry is absent",
            }
        )
    for field, value in barcode.items():
        evidence.setdefault(field, {"expected": expected[field]})["barcode"] = value
        if value != expected[field]:
            problems.append(
                {
                    "severity": "reject",
                    "field": field,
                    "reason": "barcode differs from work order",
                }
            )
        if field in trusted and trusted[field] != value:
            problems.append(
                {
                    "severity": "reject",
                    "field": field,
                    "reason": "printed value and barcode disagree",
                }
            )
    decision = (
        "REJECT"
        if any(p["severity"] == "reject" for p in problems)
        else "REVIEW"
        if problems
        else "PASS"
    )
    return {
        "package_id": observation["package_id"],
        "work_order": order["work_order"],
        "decision": decision,
        "evidence_ref": observation.get("evidence_ref", ""),
        "evidence": evidence,
        "findings": problems,
    }


def evaluate(
    orders_path: Path, observations_path: Path, policy_path: Path, output: Path
) -> dict:
    policy = read_json(policy_path)
    confidence = number(policy["min_confidence"], "min_confidence", 0, 1)
    required = policy["require_barcode_lot"]
    if not isinstance(required, bool):
        raise ValueError("require_barcode_lot must be a boolean")
    orders = read_json(orders_path)
    index = {}
    for order in orders:
        key = order["work_order"]
        if not isinstance(key, str) or not key or key in index:
            raise ValueError("invalid or duplicate work_order")
        for field in FIELDS:
            normalize(field, order[field])
        index[key] = order
    results = []
    seen = set()
    for item in read_json(observations_path):
        key = item["package_id"]
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError("invalid or duplicate package_id")
        seen.add(key)
        if item.get("work_order") not in index:
            results.append(
                {
                    "package_id": key,
                    "work_order": item.get("work_order"),
                    "decision": "REVIEW",
                    "evidence_ref": item.get("evidence_ref", ""),
                    "evidence": {},
                    "findings": [
                        {
                            "severity": "review",
                            "field": "work_order",
                            "reason": "unknown order",
                        }
                    ],
                }
            )
            continue
        results.append(verify(index[item["work_order"]], item, confidence, required))
    if not results:
        raise ValueError("no package observations")
    counts = {
        d: sum(r["decision"] == d for r in results)
        for d in ("PASS", "REJECT", "REVIEW")
    }
    result = {
        "schema_version": 1,
        "inputs": {
            "orders": digest(orders_path),
            "observations": digest(observations_path),
            "policy": digest(policy_path),
        },
        "policy": policy,
        "counts": counts,
        "packages": results,
    }
    write_json(output / "verification.json", result)
    body = (
        '<div class="metrics">'
        + "".join(metric(d, n) for d, n in counts.items())
        + "</div>"
    )
    body += "<h2>Packaging checks</h2>" + table(
        ["Package", "Order", "Decision", "Findings", "Evidence"],
        [
            [
                r["package_id"],
                r["work_order"],
                r["decision"],
                "; ".join(f"{p['field']}: {p['reason']}" for p in r["findings"]),
                r["evidence_ref"],
            ]
            for r in results
        ],
    )
    details = []
    for r in results:
        for field, values in r["evidence"].items():
            details.append(
                [
                    r["package_id"],
                    field,
                    values.get("expected", ""),
                    values.get("ocr", ""),
                    values.get("barcode", ""),
                    values.get("confidence", ""),
                ]
            )
    body += "<h2>Field-level evidence</h2>" + table(
        ["Package", "Field", "Expected", "Printed OCR", "Barcode", "OCR confidence"],
        details,
    )
    report(
        output / "index.html",
        "Lot Code Check",
        "Packaging verification",
        "Independent printed and barcode observations · work-order reconciliation",
        body,
    )
    return result
