"""Build fictional packaging evidence and a decodable EAN-13 image."""

from pathlib import Path

from lot_code_check.barcodes import render_ean13
from lot_code_check.common import write_json
from lot_code_check.images import write_pgm, write_png

ROOT = Path(__file__).resolve().parent
GTIN = "4006381333931"
ORDER = {
    "work_order": "WO-2048",
    "gtin": GTIN,
    "lot": "BATCH-026",
    "expiry": "2027-11-30",
}


def observations():
    for package, changes, barcode in (
        ("PKG-001", {}, GTIN),
        ("PKG-002", {"lot": {"value": "BATCH-025", "confidence": 0.99}}, GTIN),
        ("PKG-003", {"expiry": {"value": "2027-11-30", "confidence": 0.38}}, GTIN),
        ("PKG-004", {}, "4006381333932"),
        ("PKG-005", {}, "(01)04006381333931(17)271130(10)BATCH-025"),
    ):
        ocr = {
            k: {"value": ORDER[k], "confidence": 0.99}
            for k in ("gtin", "lot", "expiry")
        }
        ocr.update(changes)
        yield {
            "package_id": package,
            "work_order": ORDER["work_order"],
            "ocr": ocr,
            "barcode": barcode,
            "evidence_ref": f"synthetic://packaging/{package}",
        }


if __name__ == "__main__":
    write_json(ROOT / "orders.json", [ORDER])
    write_json(ROOT / "observations.json", list(observations()))
    write_json(
        ROOT / "policy.json", {"min_confidence": 0.85, "require_barcode_lot": False}
    )
    image = render_ean13(GTIN)
    write_pgm(ROOT / "barcode.pgm", image)
    write_png(ROOT / "barcode.png", image)
