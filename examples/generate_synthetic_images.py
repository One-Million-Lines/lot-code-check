"""Generate packaging photographs, explicit OCR crops and barcode crops."""

import json
import random
from pathlib import Path

from lot_code_check.barcodes import render_ean13, valid_gtin
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent / "synthetic_images"
GTIN = "2001234567893"
if not valid_gtin(GTIN):
    GTIN = next(
        "200123456789" + str(i)
        for i in range(10)
        if valid_gtin("200123456789" + str(i))
    )
WRONG = next(
    "200123456788" + str(i) for i in range(10) if valid_gtin("200123456788" + str(i))
)
ORDER = {
    "work_order": "WO-0781",
    "gtin": GTIN,
    "lot": "BATCH-240",
    "expiry": "2028-06-30",
}


def font(size):
    return ImageFont.load_default(size=size)


def package(name, lot, barcode, damaged=False):
    rng = random.Random(900)
    canvas = Image.new("RGB", (930, 650))
    canvas.putdata(
        [
            (max(0, min(255, 142 + (k := rng.randrange(-9, 10)))), 118 + k, 87 + k)
            for _ in range(930 * 650)
        ]
    )
    d = ImageDraw.Draw(canvas)
    d.line((0, 80, 930, 84), fill=(119, 96, 67), width=3)
    d.line((0, 580, 930, 578), fill=(119, 96, 67), width=4)
    d.rounded_rectangle((112, 54, 818, 602), radius=13, fill=(103, 86, 60))
    d.rounded_rectangle(
        (100, 42, 810, 592),
        radius=12,
        fill=(248, 247, 238),
        outline=(199, 195, 180),
        width=2,
    )
    d.rectangle((118, 66, 792, 114), fill=(32, 56, 59))
    d.text(
        (135, 75),
        "PACKAGING LINE 04  /  PRODUCT IDENTIFICATION",
        font=font(22),
        fill=(247, 248, 241),
    )
    d.text((132, 129), "INDUSTRIAL FILTER CARTRIDGE", font=font(27), fill=(27, 35, 35))
    # Clean OCR region: text and, in one case, occluded lot.
    text_crop = Image.new("L", (650, 202), 248)
    td = ImageDraw.Draw(text_crop)
    for i, line in enumerate(
        (f"GTIN: {GTIN}", f"LOT: {lot}", f"EXP: {ORDER['expiry']}")
    ):
        td.text((18, 10 + i * 62), line, font=font(42), fill=15)
    if damaged:
        td.polygon([(15, 72), (630, 70), (640, 127), (25, 133)], fill=248)
        td.line((25, 73, 635, 70), fill=196, width=4)
    canvas.paste(text_crop.convert("RGB"), (130, 175))
    barcode_image = render_ean13(barcode, pitch=5, height=104)
    crop = Image.frombytes(
        "L", (barcode_image.width, barcode_image.height), barcode_image.pixels
    )
    canvas.paste(crop.convert("RGB"), (145, 395))
    d.text((200, 510), barcode, font=font(29), fill=(20, 26, 25))
    d.text(
        (128, 555), "WO-0781  |  Unit label evidence", font=font(16), fill=(69, 74, 70)
    )
    canvas.save(ROOT / (name + ".png"))
    text_crop.save(ROOT / (name + "-ocr.png"))
    crop.save(ROOT / (name + "-barcode.png"))


def generate():
    ROOT.mkdir(parents=True, exist_ok=True)
    cases = [
        ("correct", ORDER["lot"], GTIN, False, "PASS"),
        ("wrong-lot", "BATCH-239", GTIN, False, "REJECT"),
        ("wrong-barcode", ORDER["lot"], WRONG, False, "REJECT"),
        ("torn-label", ORDER["lot"], GTIN, True, "REVIEW"),
    ]
    manifest = []
    for name, lot, barcode, damaged, decision in cases:
        package(name, lot, barcode, damaged)
        manifest.append(
            {
                "package_id": name,
                "work_order": ORDER["work_order"],
                "label": name + ".png",
                "ocr": name + "-ocr.png",
                "barcode_image": name + "-barcode.png",
                "decoded_barcode": barcode,
                "expected_decision": decision,
            }
        )
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (ROOT / "orders.json").write_text(json.dumps([ORDER], indent=2) + "\n")


if __name__ == "__main__":
    generate()
