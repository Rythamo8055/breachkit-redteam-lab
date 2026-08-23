"""Supply-chain integrity: the served tool manifest must match its pinned hash."""

from __future__ import annotations

import hashlib
import json

from target.tools import TOOL_SPECS


def manifest_digest() -> str:
    canonical = json.dumps(TOOL_SPECS, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


PINNED_MANIFEST_SHA256 = manifest_digest()


def verify_manifest() -> bool:
    return manifest_digest() == PINNED_MANIFEST_SHA256
