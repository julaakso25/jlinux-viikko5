"""Fail unless a running endpoint reports the exact deployed SHA and healthy dependencies."""

import argparse
import json
import time
import urllib.error
import urllib.request


def check_payload(payload, expected):
    return (
        isinstance(payload, dict)
        and payload.get("status") == "ok"
        and payload.get("commit") == expected
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("sha")
    parser.add_argument("--attempts", type=int, default=20)
    args = parser.parse_args()
    for attempt in range(args.attempts):
        try:
            with urllib.request.urlopen(args.url, timeout=10) as response:
                payload = json.load(response)
            if check_payload(payload, args.sha):
                print(f"HEALTH OK: {args.url} commit={args.sha}")
                return
        except (urllib.error.URLError, ValueError, TimeoutError, OSError):
            pass
        if attempt + 1 < args.attempts:
            time.sleep(2)
    raise SystemExit(f"HEALTH FAILED: {args.url} did not report running commit {args.sha}")


if __name__ == "__main__":
    main()
