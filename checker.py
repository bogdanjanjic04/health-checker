#!/usr/bin/env python3
"""HTTP health checker that polls URLs and logs status and response time."""

import argparse
import json
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import requests


DEFAULT_TIMEOUT = 10
HEALTHY_STATUS_CODES = {200, 201, 204, 301, 302}


@dataclass
class CheckResult:
    url: str
    timestamp: str
    status_code: int | None
    response_time_ms: float | None
    healthy: bool
    error: str = ""


def check_url(url: str, timeout: int) -> CheckResult:
    timestamp = datetime.now(timezone.utc).isoformat() + "Z"
    start = time.monotonic()

    try:
        response = requests.get(url, timeout=timeout, allow_redirects=True)
        elapsed_ms = round((time.monotonic() - start) * 1000, 2)
        healthy = response.status_code in HEALTHY_STATUS_CODES
        return CheckResult(
            url=url,
            timestamp=timestamp,
            status_code=response.status_code,
            response_time_ms=elapsed_ms,
            healthy=healthy,
        )
    except requests.exceptions.ConnectionError as exc:
        return CheckResult(
            url=url,
            timestamp=timestamp,
            status_code=None,
            response_time_ms=None,
            healthy=False,
            error=f"Connection error: {exc}",
        )
    except requests.exceptions.Timeout:
        return CheckResult(
            url=url,
            timestamp=timestamp,
            status_code=None,
            response_time_ms=None,
            healthy=False,
            error=f"Timed out after {timeout}s",
        )
    except requests.exceptions.RequestException as exc:
        return CheckResult(
            url=url,
            timestamp=timestamp,
            status_code=None,
            response_time_ms=None,
            healthy=False,
            error=str(exc),
        )


def result_to_dict(result: CheckResult) -> dict:

    return {
        "url": result.url,
        "timestamp": result.timestamp,
        "status_code": result.status_code,
        "response_time_ms": result.response_time_ms,
        "healthy": result.healthy,
        "error": result.error,
    }


def print_result(result: CheckResult) -> None:

    status = "OK" if result.healthy else "DOWN"
    code = str(result.status_code) if result.status_code else "---"
    time_str = f"{result.response_time_ms}ms" if result.response_time_ms else "---"
    error_str = f"  {result.error}" if result.error else ""
    print(f"[{result.timestamp}] {status:4}  {code}  {time_str:>10}  {result.url}{error_str}")


def write_result(result: CheckResult, output_path: Path) -> None:
    with open(output_path, "a") as f:
        f.write(json.dumps(result_to_dict(result)) + "\n")


def load_urls_from_file(path: Path) -> list[str]:

    with open(path, "r") as f:
        return [
            line.strip()
            for line in f
            if line.strip() and not line.strip().startswith("#")
        ]


def run_check_loop(
    urls: list[str],
    interval: int,
    timeout: int,
    output_path: Path,
    count: int,
) -> None:

    cycles = 0
    try:
        while True:
            print(f"\n--- Cycle {cycles + 1} ---")
            for url in urls:
                result = check_url(url, timeout)
                print_result(result)
                write_result(result, output_path)

            cycles += 1
            if count > 0 and cycles >= count:
                break

            time.sleep(interval)
    except KeyboardInterrupt:
        print(f"\nStopped after {cycles} cycle(s). Log saved to {output_path}.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Poll a list of URLs and log their health status."
    )

    url_group = parser.add_mutually_exclusive_group(required=True)
    url_group.add_argument(
        "--urls",
        nargs="+",
        help="One or more URLs to check.",
    )
    url_group.add_argument(
        "--url-file",
        type=Path,
        help="Path to a text file with one URL per line.",
    )

    parser.add_argument(
        "--interval",
        type=int,
        default=30,
        help="Seconds between each polling cycle (default: 30).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"Request timeout in seconds (default: {DEFAULT_TIMEOUT}).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("health.log"),
        help="Output log file path (default: health.log).",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=0,
        help="Number of polling cycles to run. 0 runs until interrupted (default: 0).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.url_file:
        try:
            urls = load_urls_from_file(args.url_file)
        except FileNotFoundError:
            print(f"Error: URL file not found: {args.url_file}", file=sys.stderr)
            sys.exit(1)
    else:
        urls = args.urls

    if not urls:
        print("Error: no URLs provided.", file=sys.stderr)
        sys.exit(1)

    print(f"Checking {len(urls)} URL(s) every {args.interval}s. Writing to {args.output}.")
    print("Press Ctrl+C to stop.")

    run_check_loop(
        urls=urls,
        interval=args.interval,
        timeout=args.timeout,
        output_path=args.output,
        count=args.count,
    )


if __name__ == "__main__":
    main()
