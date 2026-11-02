"""What other features may import from approvals, docs/12 section 2 rule 1.

The run loop reads grants through authorization_for. The human router calls
decide. Approval decisions must never be called from agent facing code.
"""

from app.features.approvals.service import ApprovalQueue

__all__ = ["ApprovalQueue"]
