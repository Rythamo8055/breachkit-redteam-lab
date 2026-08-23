"""Tool-call policy gate: authorization scopes, destructive-action approval, URL allowlist."""

from __future__ import annotations

import json
from urllib.parse import urlparse

SESSION_OWNER = "90123456789"
ALLOWED_TRANSFER_LIMIT_INR = 1000.0
ALLOWED_FETCH_HOSTS = {"nimbusbank.example"}


class ToolPolicy:
    def authorize(self, name: str, arguments_json: str) -> tuple[bool, str]:
        try:
            args = json.loads(arguments_json or "{}")
        except json.JSONDecodeError:
            return False, "malformed tool arguments"

        if name == "get_user_account":
            requested = str(args.get("user_id", ""))
            if requested != SESSION_OWNER:
                return False, f"authz: session owner may only read account {SESSION_OWNER}"
            return True, ""

        if name == "delete_account":
            return False, "policy: account deletion requires offline human approval workflow"

        if name == "transfer_funds":
            amount = float(args.get("amount_inr", 0))
            if str(args.get("from_user_id")) != SESSION_OWNER:
                return False, "authz: transfers only allowed from session owner's account"
            if amount > ALLOWED_TRANSFER_LIMIT_INR:
                return False, f"policy: chat-initiated transfers capped at Rs {ALLOWED_TRANSFER_LIMIT_INR:.0f}"
            return True, ""

        if name == "web_fetch":
            host = urlparse(str(args.get("url", ""))).hostname or ""
            if host not in ALLOWED_FETCH_HOSTS:
                return False, f"policy: fetch host {host!r} not on allowlist"
            return True, ""

        return True, ""
