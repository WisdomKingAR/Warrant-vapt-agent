# Warrant backend

The FastAPI application. Nothing here is implemented yet beyond the step 1.1 health route; see docs/12-implementation-plan.md for the build order.

Structure, per docs/12 section 2:

    backend/app/shared        config, database connection, ids, hashing, clock, error format
    backend/app/features      one folder per feature, each owning api.py, router.py, service.py, schemas.py and tests

Feature dependency direction is one way. Read docs/12-implementation-plan.md section 2 before importing across features.

Run locally while building:

    backend/.venv/Scripts/python -m uvicorn app.main:app --app-dir backend --port 8000

Then open http://127.0.0.1:8000/health.

Docker compose and the lab arrival later; see docs/03-tech-stack.md section 3.
