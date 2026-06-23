"""Status-change notifications.

When a deal moves to Won or to Site Survey, the operations team needs to know
immediately. Monday's built-in notifications are limited to in-app + email; this
module also pushes a formatted message to a Slack incoming webhook so the field
team sees it on their phones.
"""
from __future__ import annotations

import os

import requests

# Which stage transitions notify whom.
NOTIFY_ON: dict[str, str] = {
    "Site Survey": "Surveyor booking needed for: {name} ({address})",
    "Won": "DEAL WON: {name} - estimated {value}. Schedule project kickoff.",
    "Lost": "Deal lost: {name}. Reason capture due.",
}


def render_message(stage: str, *, name: str, address: str = "", value: str = "") -> str | None:
    template = NOTIFY_ON.get(stage)
    if not template:
        return None
    return template.format(name=name, address=address or "address TBC", value=value or "value TBC")


def send_slack(message: str, webhook_url: str | None = None) -> bool:
    """Post `message` to a Slack incoming webhook. Returns True on HTTP 200."""
    url = webhook_url or os.environ.get("SLACK_WEBHOOK_URL")
    if not url:
        # No webhook configured: degrade gracefully, do not crash the pipeline.
        return False
    resp = requests.post(url, json={"text": message}, timeout=15)
    return resp.status_code == 200


def notify_stage_change(stage: str, *, name: str, address: str = "", value: str = "") -> bool:
    msg = render_message(stage, name=name, address=address, value=value)
    if msg is None:
        return False
    return send_slack(msg)
