import argparse
import sys
from pathlib import Path

from .scan import scan
from .verify import evaluate


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify industrial packaging codes against a work order."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("verify")
    run.add_argument("--orders", type=Path, required=True)
    run.add_argument("--observations", type=Path, required=True)
    run.add_argument("--policy", type=Path, required=True)
    run.add_argument("--out", type=Path, required=True)
    capture = sub.add_parser("scan")
    capture.add_argument("--label", type=Path, required=True)
    capture.add_argument("--barcode", type=Path, required=True)
    capture.add_argument("--package", required=True)
    capture.add_argument("--order", required=True)
    capture.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "scan":
            scan(args.label, args.barcode, args.package, args.order, args.out)
            print(f"Scan evidence: {args.out}")
            return 0
        result = evaluate(args.orders, args.observations, args.policy, args.out)
        print(result["counts"])
        return 1 if result["counts"]["REJECT"] or result["counts"]["REVIEW"] else 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"lot-code-check: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
