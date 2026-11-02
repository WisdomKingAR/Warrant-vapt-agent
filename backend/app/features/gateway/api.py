"""What other features may import from gateway, docs/12 section 2 rule 1.

The run loop (runs) uses ActionGate, TaintMarker, PROFILES and action_hash.
Nothing else reaches into the gateway.
"""

from app.features.gateway.service import (
    PROFILES,
    ActionGate,
    TaintMarker,
    action_hash,
)

__all__ = ["PROFILES", "ActionGate", "TaintMarker", "action_hash"]
