"""Entry point: restructure a construction CRM board, then run status rules.

Usage:
    export MONDAY_API_TOKEN=...      # required
    export SLACK_WEBHOOK_URL=...     # optional, for notifications
    python main.py --board 1234567890
    python main.py --board 1234567890 --dry-run   # no writes, just plan

With no token set you can still see the pure-logic pieces work:
    python main.py --demo
"""
from __future__ import annotations

import argparse
import sys

from monday_crm.automations import Item, apply_status_rules, follow_up_due_date
from monday_crm.board_restructure import restructure_board
from monday_crm.client import MondayClient
from monday_crm.notifications import render_message


def run_demo() -> None:
    """Offline demo of the deterministic logic (no API token needed)."""
    print("== Offline logic demo (no Monday.com token required) ==\n")

    print("R1 follow-up date math (3 working days after a Friday quote):")
    print("  quote 2026-06-26 (Fri) -> follow-up", follow_up_due_date("2026-06-26"))
    print()

    print("Notification rendering:")
    for stage in ("Site Survey", "Won", "Lost", "Lead"):
        msg = render_message(stage, name="42 Oak Lane Extension",
                             address="42 Oak Lane, Leeds", value="GBP 38,000")
        print(f"  {stage:12} -> {msg}")


def run_live(board_id: int, dry_run: bool) -> None:
    client = MondayClient()
    created = restructure_board(client, board_id, dry_run=dry_run)
    print(f"Columns {'planned' if dry_run else 'created'}: {created or '(board already structured)'}")

    # Example: walk the first page of items and apply status rules.
    data = client.query(
        """
        query ($b: [ID!]) {
          boards(ids: $b) {
            items_page(limit: 50) {
              items { id name column_values { id text } }
            }
          }
        }
        """,
        {"b": [str(board_id)]},
    )
    items = data["boards"][0]["items_page"]["items"]
    print(f"Scanning {len(items)} items for status rules...")
    for raw in items:
        cv = {c["id"]: c["text"] for c in raw["column_values"]}
        item = Item(
            id=raw["id"],
            name=raw["name"],
            stage=cv.get("deal_stage", ""),
            quote_date=cv.get("quote_sent_date") or None,
        )
        if dry_run:
            continue
        actions = apply_status_rules(client, board_id, item)
        if actions:
            print(f"  {item.name}: {'; '.join(actions)}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Monday.com construction CRM automation")
    p.add_argument("--board", type=int, help="Monday.com board id")
    p.add_argument("--dry-run", action="store_true", help="plan only, no writes")
    p.add_argument("--demo", action="store_true", help="run offline logic demo")
    args = p.parse_args(argv)

    if args.demo or not args.board:
        run_demo()
        return 0
    run_live(args.board, args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
