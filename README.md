# Lot Code Check

[![Tests](https://github.com/One-Million-Lines/lot-code-check/actions/workflows/ci.yml/badge.svg)](https://github.com/One-Million-Lines/lot-code-check/actions)

Industrial packaging · OCR and barcode reconciliation · MIT · Python 3.10+

Verify printed lot, expiry and product identifiers against a manufacturing work order and independently decoded barcode evidence. Intended for packaging changeovers and exception-focused visual quality reviews.

A label with the previous batch's lot number can still carry the expected product barcode. Lot Code Check compares each field separately, preserves the evidence, and distinguishes a confirmed mismatch from unreadable or low-confidence content.

![Generated label example](examples/clean-label.png)

## Quick start

```bash
python -m lot_code_check verify --orders examples/orders.json --observations examples/observations.json --policy examples/policy.json --out output/demo
python -m pip install -r requirements-test.txt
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

## Four packaging label fixtures

| Correct package | Wrong printed lot | Wrong barcode | Torn label |
| --- | --- | --- | --- |
| ![Correct package](examples/synthetic_images/correct.png) | ![Wrong printed lot](examples/synthetic_images/wrong-lot.png) | ![Wrong barcode](examples/synthetic_images/wrong-barcode.png) | ![Torn label](examples/synthetic_images/torn-label.png) |

Each carton has a full label image, corresponding OCR crop and separate EAN-13 crop. The tests decode the real barcode pixels. With Tesseract available, the OCR integration test scans the actual printed crops and verifies each expected pass, reject or review. The Python 3.12 CI job installs Tesseract.

All images are deterministic, procedurally generated test fixtures with explicit expected results. They do not represent photographs of customer equipment. The images, manifest and generation script are committed to the repository.

```bash
python -m pip install -r requirements-test.txt
python -m lot_code_check scan --label examples/synthetic_images/correct-ocr.png --barcode examples/synthetic_images/correct-barcode.png --package correct --order WO-0781 --out output/package-scan.json
python -m lot_code_check verify --orders examples/synthetic_images/orders.json --observations output/package-scan.json --policy examples/policy.json --out output/package-report
python -m unittest discover -s tests -v
```

The source generator can be run with `python -m examples.generate_synthetic_images` from the repository root. Existing committed fixtures can be tested without regenerating them. See the manifest under `examples/synthetic_images/` for sample-level context and expected results.

## License

MIT. Generated example labels and work orders are fictional. See [LICENSE](LICENSE).
