> **⚠️ Proprietary — All Rights Reserved.** © 2026 Sandeep Grover. This repository is licensed to Sandeep Grover and may **not** be used, run, copied, modified, distributed, or used to train models without prior written permission. Public visibility does not grant a license. See [LICENSE](LICENSE).

---

# Monday.com Construction CRM Automation Demo

A small, runnable demo of the kind of work a construction business needs on its
Monday.com CRM: **restructure the board, add code-backed automations, and push
status-change notifications** to the field team.

It talks to the real Monday.com GraphQL API (`https://api.monday.com/v2`) and is
idempotent and safe to re-run. A `--dry-run` mode plans without writing, and a
`--demo` mode runs the deterministic logic with no API token at all.

## What it does

| Module | Responsibility |
|--------|----------------|
| `monday_crm/client.py` | Thin GraphQL client with 429 rate-limit retry/back-off |
| `monday_crm/board_restructure.py` | Idempotently creates a construction sales schema: Deal Stage, Job Type, Estimated Value, Site Address, Quote Sent Date, Site Surveyor, Client Phone |
| `monday_crm/automations.py` | Code-backed status rules that Monday's no-code engine cannot express |
| `monday_crm/notifications.py` | Slack webhook alerts on key stage changes |
| `main.py` | CLI entry point (restructure -> scan items -> apply rules) |

### Pipeline

```
Lead -> Site Survey -> Quote Sent -> Negotiation -> Won / Lost -> Project Scheduled
```

### Automation rules (the part Monday's no-code builder cannot do)

- **R1 - Quote follow-up:** when a deal hits *Quote Sent*, set `Follow-up Due` to
  the quote date **plus 3 working days** (weekends skipped). Monday cannot do
  working-day math natively.
- **R2 - Win handoff:** when a deal is *Won*, auto-create a linked
  `[PROJECT] ...` item at stage *Project Scheduled* and notify operations.
- **R3 - Loss close-out:** when a deal is *Lost*, stamp `Closed Date` for
  reporting.

## Architecture

```
main.py
  |- monday_crm.client.MondayClient        (single GraphQL endpoint, retries)
  |- monday_crm.board_restructure          (read columns -> create missing)
  |- monday_crm.automations                (per-item status rules)
        |- monday_crm.notifications        (Slack webhook)
```

Everything routes through one POST endpoint, so the surface area is small and the
client is the only place that touches the network.

## Setup

```bash
pip install -r requirements.txt

# Monday.com -> avatar -> Developers -> My Access Tokens
export MONDAY_API_TOKEN="your_token"
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."   # optional
```

## Run

```bash
# No token needed - shows the working-day math and notification rendering:
python main.py --demo

# Plan the board restructure without writing anything:
python main.py --board 1234567890 --dry-run

# Live: restructure + apply status rules:
python main.py --board 1234567890
```

## Tests

```bash
pytest -q     # pure-logic tests, no API token required
```

## Notes

This is an illustrative demo, not the client's production system. The schema and
rules are tuned for a construction sales pipeline and are meant to show approach
and code quality. The actual columns, labels, and rules would be matched to your
existing board in the first milestone.
