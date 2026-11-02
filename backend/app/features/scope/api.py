"""What other features may import from scope, docs/12 section 2 rule 1.

The gateway uses check_target. The runs feature reads scope summaries.
"""

from app.features.scope.service import (
    check_target,
    get_scope,
    register_scope,
    scope_record,
)

__all__ = ["check_target", "get_scope", "register_scope", "scope_record"]
