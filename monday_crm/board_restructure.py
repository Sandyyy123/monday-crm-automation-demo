"""Restructure a construction CRM board to a clean, sales-ready column layout.

For a construction business the pipeline is usually:
  Lead -> Site Survey -> Quote Sent -> Negotiation -> Won/Lost -> Project Scheduled

This module is idempotent: it reads the board's existing columns and only
creates the ones that are missing, so it is safe to re-run.
"""
from __future__ import annotations

from .client import MondayClient

# Target schema for a construction CRM. (title, monday column type, settings)
TARGET_COLUMNS: list[tuple[str, str, dict]] = [
    ("Deal Stage", "status", {
        "labels": {
            "0": "Lead",
            "1": "Site Survey",
            "2": "Quote Sent",
            "3": "Negotiation",
            "4": "Won",
            "5": "Lost",
            "6": "Project Scheduled",
        }
    }),
    ("Job Type", "status", {
        "labels": {"0": "Extension", "1": "New Build", "2": "Renovation", "3": "Roofing"}
    }),
    ("Estimated Value", "numbers", {}),
    ("Site Address", "location", {}),
    ("Quote Sent Date", "date", {}),
    ("Site Surveyor", "people", {}),
    ("Client Phone", "phone", {}),
]


def _existing_columns(client: MondayClient, board_id: int) -> dict[str, str]:
    """Return {column_title: column_id} for the board."""
    data = client.query(
        "query ($b: [ID!]) { boards(ids: $b) { columns { id title type } } }",
        {"b": [str(board_id)]},
    )
    cols = data["boards"][0]["columns"]
    return {c["title"]: c["id"] for c in cols}


def restructure_board(client: MondayClient, board_id: int, *, dry_run: bool = False) -> list[str]:
    """Create any missing target columns. Returns titles that were created."""
    existing = _existing_columns(client, board_id)
    created: list[str] = []
    import json

    for title, ctype, settings in TARGET_COLUMNS:
        if title in existing:
            continue
        if dry_run:
            created.append(title)
            continue
        client.query(
            """
            mutation ($b: ID!, $t: String!, $ct: ColumnType!, $defaults: JSON) {
              create_column(board_id: $b, title: $t, column_type: $ct, defaults: $defaults) {
                id title
              }
            }
            """,
            {
                "b": str(board_id),
                "t": title,
                "ct": ctype,
                "defaults": json.dumps(settings) if settings else None,
            },
        )
        created.append(title)
    return created
