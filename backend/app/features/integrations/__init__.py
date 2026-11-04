"""Integrations feature public API."""
from app.features.integrations.router import MATRIX

def get_matrix():
    return MATRIX

__all__ = ["get_matrix"]

