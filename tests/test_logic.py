"""Pure-logic tests that need no Monday.com token."""
from monday_crm.automations import follow_up_due_date
from monday_crm.notifications import render_message


def test_follow_up_skips_weekend():
    # Friday + 3 working days -> next Wednesday.
    assert follow_up_due_date("2026-06-26") == "2026-07-01"


def test_follow_up_midweek():
    # Monday + 3 working days -> Thursday.
    assert follow_up_due_date("2026-06-22") == "2026-06-25"


def test_render_known_stage():
    msg = render_message("Won", name="Job A", value="GBP 10,000")
    assert "DEAL WON" in msg and "Job A" in msg


def test_render_unknown_stage_returns_none():
    assert render_message("Lead", name="Job A") is None
