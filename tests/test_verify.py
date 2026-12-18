import tempfile
import unittest
from pathlib import Path

from lot_code_check.barcodes import (
    decode_image,
    decode_modules,
    encode_ean13,
    render_ean13,
    valid_gtin,
)
from lot_code_check.common import read_json
from lot_code_check.images import GrayImage
from lot_code_check.scan import parse_tsv
from lot_code_check.verify import evaluate, parse_barcode, verify

ROOT = Path(__file__).resolve().parents[1]
GTIN = "4006381333931"


class PackagingTests(unittest.TestCase):
    def test_barcode_checksum_decode_reverse(self):
        self.assertTrue(valid_gtin(GTIN))
        self.assertFalse(valid_gtin(GTIN[:-1] + "2"))
        image = render_ean13(GTIN)
        self.assertEqual(decode_modules(encode_ean13(GTIN)), GTIN)
        self.assertEqual(decode_image(image), GTIN)
        reversed_image = GrayImage(
            image.width,
            image.height,
            b"".join(
                image.pixels[y * image.width : (y + 1) * image.width][::-1]
                for y in range(image.height)
            ),
        )
        self.assertEqual(decode_image(reversed_image), GTIN)
        self.assertIsNone(
            decode_image(
                GrayImage(image.width, image.height, bytes([128]) * len(image.pixels))
            )
        )

    def test_observations(self):
        with tempfile.TemporaryDirectory() as folder:
            result = evaluate(
                ROOT / "examples/orders.json",
                ROOT / "examples/observations.json",
                ROOT / "examples/policy.json",
                Path(folder),
            )
            self.assertEqual(result["counts"], {"PASS": 1, "REJECT": 2, "REVIEW": 2})
            self.assertTrue((Path(folder) / "index.html").exists())

    def test_require_gs1_batch_and_expiry(self):
        orders = read_json(ROOT / "examples/orders.json")
        observation = read_json(ROOT / "examples/observations.json")[0]
        self.assertEqual(
            verify(orders[0], observation, require_barcode_lot=True)["decision"],
            "REVIEW",
        )
        observation["barcode"] = "(01)04006381333931(17)271130(10)BATCH-026"
        self.assertEqual(
            verify(orders[0], observation, require_barcode_lot=True)["decision"], "PASS"
        )
        with self.assertRaises(ValueError):
            parse_barcode("(01)04006381333931(17)271132")

    def test_tesseract_tsv_conservative_parsing(self):
        header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
        data = (
            header
            + "5\t1\t1\t1\t1\t1\t0\t0\t1\t1\t98\tLOT:\n"
            + "5\t1\t1\t1\t1\t2\t0\t0\t1\t1\t73\tBATCH-026\n"
        )
        self.assertEqual(
            parse_tsv(data)["lot"], {"value": "BATCH-026", "confidence": 0.73}
        )


if __name__ == "__main__":
    unittest.main()
