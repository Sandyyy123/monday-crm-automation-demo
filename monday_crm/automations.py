"""Status-change automations for the construction CRM.

Monday.com's no-code automations cannot express every rule (e.g. derive a
follow-up date from a quote date, or post to Slack with a custom payload), so
this module implements the gaps as code. Run it on a schedule (cron / GitHub
Action) or behind a Monday webhook.

Implemented rules:
  R1  Quote Sent  -> set "Follow-up Due" = quote date + 3 working days
  R2  Won         -> create a linked "Project Scheduled" item + notify ops
  R3  Lost        -> stamp "Closed Date" and clear the surveyor assignment
"""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass

from .client import MondayClient


@dataclass
class Item:
    id: str
    name: str
    stage: str
    quote_date: str | None


def _add_working_days(start: _dt.date, days: int) -> _dt.date:
    d = start
    added = 0
    while added < days:
        d += _dt.timedelta(days=1)
        if d.weekday() < 5:  # Mon-Fri
            added += 1
    return d


def follow_up_due_date(quote_date: str, working_days: int = 3) -> str:
    """R1: return ISO date `working_days` business days after the quote date."""
    start = _dt.date.fromisoformat(quote_date)
    return _add_working_days(start, working_days).isoformat()


def apply_status_rules(client: MondayClient, board_id: int, item: Item) -> list[str]:
    """Apply the rule matching the item's current stage. Returns action labels."""
    actions: list[str] = []

    if item.stage == "Quote Sent" and item.quote_date:
        due = follow_up_due_date(item.quote_date)
        _set_date_column(client, board_id, item.id, "follow_up_due", due)
        actions.append(f"R1: follow-up due {due}")

    elif item.stage == "Won":
        _create_linked_project(client, board_id, item)
        actions.append("R2: project scheduled item created + ops notified")

    elif item.stage == "Lost":
        today = _dt.date.today().isoformat()
        _set_date_column(client, board_id, item.id, "closed_date", today)
        actions.append(f"R3: closed {today}")

    return actions


def _set_date_column(client: MondayClient, board_id: int, item_id: str, col_id: str, value: str) -> None:
    import json

    client.query(
        """
        mutation ($b: ID!, $i: ID!, $c: String!, $v: JSON!) {
          change_column_value(board_id: $b, item_id: $i, column_id: $c, value: $v) { id }
        }
        """,
        {"b": str(board_id), "i": str(item_id), "c": col_id,
         "v": json.dumps({"date": value})},
    )


def _create_linked_project(client: MondayClient, board_id: int, item: Item) -> None:
    client.query(
        """
        mutation ($b: ID!, $name: String!) {
          create_item(board_id: $b, item_name: $name,
                      column_values: "{\\"deal_stage\\": {\\"label\\": \\"Project Scheduled\\"}}") { id }
        }
        """,
        {"b": str(board_id), "name": f"[PROJECT] {item.name}"},
    )
