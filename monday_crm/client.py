"""Thin Monday.com GraphQL API client.

Wraps the single POST https://api.monday.com/v2 endpoint that all Monday.com
operations go through. Reads the API token from the MONDAY_API_TOKEN env var.

Docs: https://developer.monday.com/api-reference/docs
"""
from __future__ import annotations

import os
import time
from typing import Any

import requests

API_URL = "https://api.monday.com/v2"
API_VERSION = "2024-01"


class MondayError(RuntimeError):
    """Raised when the Monday.com API returns an errors[] payload."""


class MondayClient:
    """Minimal GraphQL client with retry on rate-limit (HTTP 429)."""

    def __init__(self, token: str | None = None, *, max_retries: int = 4) -> None:
        self.token = token or os.environ.get("MONDAY_API_TOKEN")
        if not self.token:
            raise ValueError(
                "Set MONDAY_API_TOKEN (Monday.com -> Admin -> API -> personal token)."
            )
        self.max_retries = max_retries
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": self.token,
                "API-Version": API_VERSION,
                "Content-Type": "application/json",
            }
        )

    def query(self, graphql: str, variables: dict[str, Any] | None = None) -> dict:
        """Run a GraphQL query/mutation and return the `data` object."""
        payload = {"query": graphql, "variables": variables or {}}
        backoff = 1.0
        for attempt in range(1, self.max_retries + 1):
            resp = self.session.post(API_URL, json=payload, timeout=30)
            # Monday returns 429 (and a complexity-budget message) when throttled.
            if resp.status_code == 429:
                if attempt == self.max_retries:
                    resp.raise_for_status()
                time.sleep(backoff)
                backoff *= 2
                continue
            resp.raise_for_status()
            body = resp.json()
            if body.get("errors"):
                raise MondayError(body["errors"])
            return body["data"]
        raise MondayError("exhausted retries")
