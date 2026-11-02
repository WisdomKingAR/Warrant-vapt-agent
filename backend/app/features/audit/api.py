"""What other features may import from audit, docs/12 section 2 rule 1.

The gateway, approvals and runs record gate decisions, approvals and tool
runs here. Read the chain only through verify_chain.
"""

from app.features.audit.service import (
    GENESIS_PREVIOUS,
    record_entry,
    verify_chain,
)

__all__ = ["GENESIS_PREVIOUS", "record_entry", "verify_chain"]
