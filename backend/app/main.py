"""Warrant backend entry, docs/12 step 1.1.

Create the FastAPI application and mount feature routers here as they come
into existence. Until then only the health route exists. The health route is
not a finding, an action or an audit event; it just says the process answers.
"""

from fastapi import FastAPI

app = FastAPI(title="Warrant API", version="0.0.0")


@app.get("/health")
async def health() -> dict:
    """Report process health. Returns the camelCase shape used across API JSON."""
    return {"status": "ok", "service": "warrant-backend"}
