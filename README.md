# codex-reset-expiry

Check when your Codex rate-limit reset credits expire.

This is a tiny, read-only script for people who use Codex through ChatGPT auth. It reads your local Codex auth file, asks the Codex backend for your available reset credits, and prints the expiry times in a human-readable table.

## What It Shows

- How many Codex reset credits are available.
- When each reset expires.
- How much time is left.
- The reset title returned by the backend.

It does not redeem a reset. It does not upload your token anywhere. It only sends one authenticated `GET` request to ChatGPT's Codex backend.

## Requirements

- Python 3.
- A local Codex login created by `codex login`.

The script looks for Codex auth here by default:

- macOS/Linux: `~/.codex/auth.json`
- Windows: `%USERPROFILE%\.codex\auth.json`

## Usage

```bash
python codex-reset-expiry.py
```

On some systems:

```bash
python3 codex-reset-expiry.py
```

On Windows, if `python` is not configured:

```powershell
py codex-reset-expiry.py
```

## Options

Use a custom auth file:

```bash
python codex-reset-expiry.py --auth /path/to/auth.json
```

Print raw JSON:

```bash
python codex-reset-expiry.py --json
```

Print UTC times:

```bash
python codex-reset-expiry.py --utc
```

## Example Output

```text
Available resets: 4

#  Expires                  Remaining    Title
-  -----------------------  -----------  ----------------------
1  2026-07-12 04:24:07 CEST  7d 7h 44m   Full reset (Weekly + 5 hr)
2  2026-07-18 02:39:26 CEST  13d 5h 59m  Full reset (Weekly + 5 hr)
```

## Agent Instructions

If a user gives this repository to an agent and asks something like "check my Codex resets", the agent should:

1. Run the script from the repository root:

   ```bash
   python codex-reset-expiry.py
   ```

2. If `python` is unavailable, try `python3` on macOS/Linux or `py` on Windows.
3. Do not ask the user to paste tokens.
4. Do not print token values.
5. Do not call the consume endpoint.
6. Report the available reset count, each expiry time, and the remaining time.
7. If auth fails, tell the user to run `codex login` and retry.

## How It Works

The script reads:

```text
~/.codex/auth.json
```

Then it calls:

```text
GET https://chatgpt.com/backend-api/wham/rate-limit-reset-credits
```

The request uses the local Codex access token and account ID from `auth.json`.

Only these fields are printed by default:

- `available_count`
- `credits[].expires_at`
- `credits[].title`
- `credits[].status`

## Safety

This project is intentionally small and easy to audit:

- One Python file.
- Standard library only.
- No dependencies.
- No install step.
- No background process.
- No telemetry.
- No writes to your Codex config.
- No reset redemption.

The endpoint is not part of a public stable API. If OpenAI changes the internal Codex backend route or response shape, the script may need an update.
