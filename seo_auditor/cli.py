import argparse
import sys

from .checks import run_audit
from .formatters import format_json, format_markdown, format_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="seo-audit",
        description="Technical SEO & Infrastructure auditor for websites and WordPress stacks.",
    )
    parser.add_argument("url", help="Target URL (e.g. https://example.com)")
    parser.add_argument("--json", action="store_true", help="Output report as JSON")
    parser.add_argument("--markdown", action="store_true", help="Output report as Markdown")
    parser.add_argument(
        "--fail-under",
        type=int,
        default=0,
        help="Exit with code 1 if audit score is below this threshold (useful in CI/CD)",
    )
    parser.add_argument("--timeout", type=float, default=8.0, help="HTTP request timeout in seconds")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        report = run_audit(args.url, timeout=args.timeout)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(format_json(report))
    elif args.markdown:
        print(format_markdown(report))
    else:
        print(format_text(report))

    if report.score < args.fail_under:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
