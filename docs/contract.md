# Packaging verification contract

Orders JSON is an array of objects containing unique work_order, gtin, lot and expiry. GTIN must be a checksum-valid 13- or 14-digit string; lot strings use the configured example character set (uppercase ASCII letters, digits, period, underscore, slash or hyphen), and expiry must be a valid ISO calendar date (YYYY-MM-DD).

Observations JSON is an array containing package_id, work_order, ocr, barcode and optional evidence_ref. OCR is a mapping from gtin, lot and expiry to value and confidence, a number from 0 to 1. Unknown or missing fields are unresolved. Preserve leading zeros. EAN-13 and GTIN-14 are compared by zero-padding to 14 digits.

Barcode text may be a plain checksum-verified GTIN or a parenthesized GS1 interchange string such as (01)04006381333931(17)271130(10)BATCH-026. This parser supports that ordering only and assumes the 2000–2099 date century. It does not interpret raw FNC1-separated data or a day value of 00. Send decoded normalized observations from qualified readers for additional formats.

Policy format: min_confidence (0–1), require_barcode_lot (boolean). If require_barcode_lot is true, both lot and expiry must be available from the barcode too. Otherwise a valid product-only barcode and all three verified printed fields are sufficient.

A high-confidence printed mismatch, barcode mismatch or disagreement produces REJECT. Low-confidence, malformed, unreadable or absent required data produces REVIEW unless a confirmed mismatch already exists. Unknown work-order identity is REVIEW. Duplicate observation IDs are rejected as invalid input.

OCR confidence is a recognition score and is not a calibrated probability. The generated image scan is a functional adapter demonstration. It uses Tesseract in line-oriented mode and the minimum token confidence. The EAN-13 decoder tests five rows and requires at least three consistent valid results, supports reversed horizontal scanlines, and expects uniform module widths, high contrast and sufficient quiet zones. It does not correct perspective or arbitrary barcode rotation.

Output contains a portable HTML report and verification.json with field-level evidence and input SHA-256 hashes. Exit 0 = all observations pass, 1 = review or reject present, 2 = input/runtime error. The scan command returns 0 upon generating observations, even if the downstream verification should review them.
