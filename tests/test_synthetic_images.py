"""Decode actual barcode crops and exercise OCR against print layout variants."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from lot_code_check.barcodes import decode_image
from lot_code_check.images import read_image
from lot_code_check.scan import scan
from lot_code_check.verify import verify

ROOT = Path(__file__).resolve().parents[1] / "examples/synthetic_images"


class PackagingImageTests(unittest.TestCase):
    def test_committed_barcode_crops(self):
        images = json.loads((ROOT / "manifest.json").read_text())
        for item in images:
            with self.subTest(package=item["package_id"]):
                self.assertEqual(
                    decode_image(read_image(ROOT / item["barcode_image"])),
                    item["decoded_barcode"],
                )

    @unittest.skipUnless(
        shutil.which("tesseract"), "optional OCR executable unavailable"
    )
    def test_real_ocr_and_independent_barcode(self):
        order = json.loads((ROOT / "orders.json").read_text())[0]
        with tempfile.TemporaryDirectory() as folder:
            for item in json.loads((ROOT / "manifest.json").read_text()):
                with self.subTest(package=item["package_id"]):
                    obs = scan(
                        ROOT / item["ocr"],
                        ROOT / item["barcode_image"],
                        item["package_id"],
                        item["work_order"],
                        Path(folder) / "scan.json",
                    )
                    result = verify(order, obs, min_confidence=0.60)
                    self.assertEqual(result["decision"], item["expected_decision"])


if __name__ == "__main__":
    unittest.main()
