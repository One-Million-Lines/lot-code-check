"""Checksum-verified EAN-13 decoder for clean, front-facing linear barcodes."""

from __future__ import annotations

from collections import Counter

from .images import GrayImage

L = (
    "0001101",
    "0011001",
    "0010011",
    "0111101",
    "0100011",
    "0110001",
    "0101111",
    "0111011",
    "0110111",
    "0001011",
)
R = tuple("".join("1" if c == "0" else "0" for c in code) for code in L)
G = tuple(code[::-1] for code in R)
PARITY = (
    "LLLLLL",
    "LLGLGG",
    "LLGGLG",
    "LLGGGL",
    "LGLLGG",
    "LGGLLG",
    "LGGGLL",
    "LGLGLG",
    "LGLGGL",
    "LGGLGL",
)


def valid_gtin(value: str) -> bool:
    if len(value) not in (13, 14) or not value.isascii() or not value.isdigit():
        return False
    return (
        sum(
            int(c) * (3 if i % 2 == 0 else 1)
            for i, c in enumerate(reversed(value[:-1]))
        )
        + int(value[-1])
    ) % 10 == 0


def encode_ean13(value: str) -> str:
    if len(value) != 13 or not valid_gtin(value):
        raise ValueError("EAN-13 checksum invalid")
    return (
        "101"
        + "".join(
            (L if parity == "L" else G)[int(d)]
            for parity, d in zip(PARITY[int(value[0])], value[1:7])
        )
        + "01010"
        + "".join(R[int(d)] for d in value[7:])
        + "101"
    )


def decode_modules(bits: str) -> str | None:
    if (
        len(bits) != 95
        or bits[:3] != "101"
        or bits[45:50] != "01010"
        or bits[-3:] != "101"
    ):
        return None
    left, types, right = [], [], []
    for i in range(3, 45, 7):
        block = bits[i : i + 7]
        if block in L:
            left.append(str(L.index(block)))
            types.append("L")
        elif block in G:
            left.append(str(G.index(block)))
            types.append("G")
        else:
            return None
    parity = "".join(types)
    if parity not in PARITY:
        return None
    for i in range(50, 92, 7):
        block = bits[i : i + 7]
        if block not in R:
            return None
        right.append(str(R.index(block)))
    result = str(PARITY.index(parity)) + "".join(left + right)
    return result if valid_gtin(result) else None


def decode_row(samples: list[int]) -> str | None:
    low, high = min(samples), max(samples)
    if high - low < 60:
        return None
    threshold = (low + high) / 2
    dark = [i for i, v in enumerate(samples) if v < threshold]
    if not dark:
        return None
    start, end = dark[0], dark[-1] + 1
    pitch = (end - start) / 95
    if pitch < 1.5 or start < 7 * pitch or len(samples) - end < 7 * pitch:
        return None
    modules = "".join(
        "1"
        if samples[min(end - 1, int(start + (i + 0.5) * pitch))] < threshold
        else "0"
        for i in range(95)
    )
    return decode_modules(modules) or decode_modules(modules[::-1])


def decode_image(image: GrayImage) -> str | None:
    if image.height < 5:
        return None
    rows = [
        round((image.height - 1) * fraction) for fraction in (0.2, 0.35, 0.5, 0.65, 0.8)
    ]
    results = [decode_row([image.at(x, y) for x in range(image.width)]) for y in rows]
    counts = Counter(v for v in results if v is not None)
    if len(counts) != 1:
        return None
    code, count = counts.most_common(1)[0]
    return code if count >= 3 else None


def render_ean13(value: str, pitch: int = 3, height: int = 90) -> GrayImage:
    if pitch < 2 or height < 5:
        raise ValueError("barcode image is too small")
    bits = "0" * 11 + encode_ean13(value) + "0" * 11
    line = bytes(20 if bit == "1" else 245 for bit in bits for _ in range(pitch))
    return GrayImage(len(line), height, line * height)
