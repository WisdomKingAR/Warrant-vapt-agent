"""Debate feature public API, docs/04 section 4."""

from app.features.debate.service import debate_finding
from app.features.debate.router import router

__all__ = ["debate_finding", "router"]
