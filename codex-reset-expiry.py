#!/usr/bin/env python3
"""Show when local Codex rate-limit reset credits expire."""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ENDPOINT = "https://chatgpt.com/backend-api/wham/rate-limit-reset-credits"


def default_auth_path() -> Path:
    return Path.home() / ".codex" / "auth.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Print expiry times for Codex rate-limit reset credits."
    )
    parser.add_argument(
        "--auth",
        type=Path,
        default=Path(os.environ.get("CODEX_AUTH_FILE", default_auth_path())),
        help="Path to Codex auth.json. Defaults to ~/.codex/auth.json.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the raw API response as formatted JSON.",
    )
    parser.add_argument(
        "--utc",
        action="store_true",
        help="Print timestamps in UTC instead of local time.",
    )
    return parser.parse_args()


def load_auth(path: Path) -> tuple[str, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(
            f"Codex auth file not found: {path}\n"
            "Run `codex login` first, then try again."
        )
    except json.JSONDecodeError as error:
        raise SystemExit(f"Could not parse Codex auth file: {path}\n{error}")

    tokens = data.get("tokens")
    if not isinstance(tokens, dict):
        raise SystemExit(f"Codex auth file has no tokens object: {path}")

    access_token = tokens.get("access_token")
    account_id = tokens.get("account_id")
    if not isinstance(access_token, str) or not access_token:
        raise SystemExit(f"Codex auth file has no access_token: {path}")
    if not isinstance(account_id, str) or not account_id:
        raise SystemExit(f"Codex auth file has no account_id: {path}")

    return access_token, account_id


def fetch_reset_credits(access_token: str, account_id: str) -> dict[str, Any]:
    request = urllib.request.Request(
        ENDPOINT,
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {access_token}",
            "ChatGPT-Account-Id": account_id,
            "User-Agent": "codex-reset-expiry/1.0",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        message = error.read().decode("utf-8", errors="replace")[:500]
        if error.code in {401, 403}:
            raise SystemExit(
                f"Request failed with HTTP {error.code}.\n"
                "Your Codex login may be expired. Run `codex login`, then try again.\n"
                f"{message}"
            )
        raise SystemExit(f"Request failed with HTTP {error.code}.\n{message}")
    except urllib.error.URLError as error:
        raise SystemExit(f"Request failed: {error.reason}")

    try:
        data = json.loads(body)
    except json.JSONDecodeError as error:
        raise SystemExit(f"Backend returned invalid JSON: {error}")

    if not isinstance(data, dict):
        raise SystemExit("Backend returned an unexpected response shape.")
    return data


def parse_timestamp(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    return datetime.fromisoformat(normalized)


def format_timestamp(value: str, use_utc: bool) -> str:
    timestamp = parse_timestamp(value)
    if use_utc:
        timestamp = timestamp.astimezone(timezone.utc)
    else:
        timestamp = timestamp.astimezone()
    return timestamp.strftime("%Y-%m-%d %H:%M:%S %Z")


def format_remaining(value: str) -> str:
    expires_at = parse_timestamp(value).astimezone(timezone.utc)
    now = datetime.now(timezone.utc)
    seconds = int((expires_at - now).total_seconds())
    if seconds <= 0:
        return "expired"

    days, remainder = divmod(seconds, 24 * 60 * 60)
    hours, remainder = divmod(remainder, 60 * 60)
    minutes, _ = divmod(remainder, 60)
    if days > 0:
        return f"{days}d {hours}h {minutes}m"
    if hours > 0:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


def print_summary(data: dict[str, Any], use_utc: bool) -> None:
    credits = data.get("credits")
    if not isinstance(credits, list):
        raise SystemExit("Backend response has no credits list.")

    available = [
        credit
        for credit in credits
        if isinstance(credit, dict) and credit.get("status") == "available"
    ]
    print(f"Available resets: {data.get('available_count', len(available))}")
    print()

    if not available:
        print("No available Codex reset credits found.")
        return

    rows: list[tuple[str, str, str, str]] = []
    for index, credit in enumerate(available, start=1):
        expires_at = credit.get("expires_at")
        if not isinstance(expires_at, str):
            continue
        title = credit.get("title")
        rows.append(
            (
                str(index),
                format_timestamp(expires_at, use_utc),
                format_remaining(expires_at),
                title if isinstance(title, str) and title else "Codex reset",
            )
        )

    headers = ("#", "Expires", "Remaining", "Title")
    widths = [
        max(len(headers[column]), *(len(row[column]) for row in rows))
        for column in range(len(headers))
    ]
    print("  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(value.ljust(widths[index]) for index, value in enumerate(row)))


def main() -> int:
    args = parse_args()
    access_token, account_id = load_auth(args.auth.expanduser())
    data = fetch_reset_credits(access_token, account_id)

    if args.json:
        print(json.dumps(data, indent=2, sort_keys=True))
    else:
        print_summary(data, args.utc)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
