#!/usr/bin/env python
"""Ping the deployed OJT Monitor health endpoint to reduce free-tier cold starts."""

from __future__ import annotations

import os
import sys
import urllib.error
import urllib.request


def main() -> int:
    base = os.getenv("KEEP_ALIVE_URL", "").strip().rstrip("/")
    if not base:
        print("KEEP_ALIVE_URL is not set", file=sys.stderr)
        return 1

    url = f"{base}/healthz"
    request = urllib.request.Request(url, method="GET", headers={"User-Agent": "ojt-monitor-booter/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8", errors="replace")
            print(f"{response.status} {url} {body}")
            return 0 if 200 <= response.status < 300 else 1
    except urllib.error.HTTPError as exc:
        print(f"HTTP {exc.code} for {url}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - surface any network failure for logs
        print(f"keep-alive failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
