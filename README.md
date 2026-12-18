# Lot Code Check

[![Tests](https://github.com/One-Million-Lines/lot-code-check/actions/workflows/ci.yml/badge.svg)](https://github.com/One-Million-Lines/lot-code-check/actions)

Industrial packaging · OCR and barcode reconciliation · MIT · Python 3.10+

Verify printed lot, expiry and product identifiers against a manufacturing work order and independently decoded barcode evidence. Intended for packaging changeovers and exception-focused visual quality reviews.

A label with the previous batch's lot number can still carry the expected product barcode. Lot Code Check compares each field separately, preserves the evidence, and distinguishes a confirmed mismatch from unreadable or low-confidence content.

![Generated label example](examples/clean-label.png)

## Quick start

```bash
python -m lot_code_check verify --orders examples/orders.json --observations examples/observations.json --policy examples/policy.json --out output/demo
python -m unittest discover -s tests -v
```

The first command deliberately returns exit 1 because the fixture includes errors. Open `output/demo/index.html` to investigate all five fictional packages. One passes, two are rejected for mismatches and two need review.

[Example report](docs/example-report.html) · [Image-scan report](docs/scan-report.html) · [Field and barcode contract](docs/contract.md) · [Related projects](docs/portfolio.md)

## Scan a label image

The core verification engine is dependency-free. The optional image path decodes clean front-facing EAN-13 crops with a checksum-verified scanline algorithm and reads labels with a locally installed Tesseract executable. Install the optional Pillow extra for PNG and other common image formats.

```bash
python -m pip install '.[images]'
lot-code-check scan --label examples/clean-label.png --barcode examples/barcode.png --package PKG-001 --order WO-2048 --out output/scan.json
lot-code-check verify --orders examples/orders.json --observations output/scan.json --policy examples/policy.json --out output/scan-verification
```

The generated samples include a crisp printed label and a deliberately difficult bitmap label. OCR results vary with Tesseract versions and image quality. The crisp image was scanned locally and its three fields and EAN-13 barcode matched the fictional order.

The scan accepts separate pre-cropped text and barcode images. On a label with printed lines `GTIN: ...`, `LOT: ...`, `EXP: ...`, the parser uses the lowest word confidence from each line. Duplicate recognized field labels remain unresolved.

```mermaid
flowchart LR
  L[Printed label OCR] --> V[Field verifier]
  B[Barcode decoder] --> V
  O[Work order] --> V
  V --> P[Pass]
  V --> R[Review]
  V --> X[Reject]
```

## Integration

Import OCR and barcode observations from other vendors using the JSON contract. Parenthesized, already-decoded GS1 element strings containing GTIN, optional expiration and lot are supported alongside plain EAN-13. The built-in scan algorithm decodes EAN-13 only and expects clean horizontal bars with quiet zones; use a validated industrial reader for other symbologies.

Export package identity, decisions, verified fields, source evidence and work orders to an integration layer such as [Part Trace Replay](https://github.com/One-Million-Lines/part-trace-replay). The current report is an offline exception review. Actual packaging line acceptance requires representative captures, validated reader configuration, and a controlled quality process.

## License

MIT. Generated example labels and work orders are fictional. See [LICENSE](LICENSE).
