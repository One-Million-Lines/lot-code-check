"""Generate a high-contrast fictional printed label using a tiny original bitmap font."""

from pathlib import Path

from lot_code_check.images import GrayImage, write_pgm, write_png

GLYPHS = {
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "N": ["10001", "11001", "11001", "10101", "10011", "10011", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "0": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    " ": ["00000"] * 7,
}


def render(lines: list[str], scale=6) -> GrayImage:
    margin = 24
    w = margin * 2 + max(map(len, lines)) * 6 * scale
    h = margin * 2 + len(lines) * 10 * scale
    pixels = bytearray([255] * (w * h))
    for row, line in enumerate(lines):
        for col, char in enumerate(line):
            for yy, pattern in enumerate(GLYPHS[char]):
                for xx, bit in enumerate(pattern):
                    if bit == "1":
                        for py in range(scale):
                            offset = (
                                (margin + (row * 10 + yy) * scale + py) * w
                                + margin
                                + (col * 6 + xx) * scale
                            )
                            pixels[offset : offset + scale] = bytes([12]) * scale
    return GrayImage(w, h, bytes(pixels))


def clean_label(root: Path) -> None:
    """Render the same fields with Pillow's built-in scalable font."""
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("L", (840, 240), 255)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=48)
    for i, line in enumerate(
        ["GTIN: 4006381333931", "LOT: BATCH-026", "EXP: 2027-11-30"]
    ):
        draw.text((28, 20 + i * 68), line, font=font, fill=10)
    image.save(root / "clean-label.png")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    image = render(["GTIN: 4006381333931", "LOT: BATCH-026", "EXP: 2027-11-30"])
    write_pgm(root / "label.pgm", image)
    write_png(root / "label.png", image)
    try:
        clean_label(root)
    except ImportError:
        print("Install the images extra to regenerate clean-label.png")
