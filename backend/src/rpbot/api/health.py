"""Health check endpoint.

Provides a simple ``GET /health`` route that returns the service status.
This endpoint is used by:

- **Load balancers** to determine if the instance is ready to receive traffic
- **Monitoring tools** to check service availability
- **Developers** to verify the server is running after setup

The response is intentionally minimal. Future iterations may include
subsystem checks (database connectivity, LLM provider reachability).
"""

import logging

from fastapi import APIRouter

logger = logging.getLogger("rpbot.api.health")

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    """Return service health status.

    Returns:
        A dict with a single ``status`` key. Value is ``"ok"`` when healthy.
    """
    logger.debug("Health check requested")
    return {"status": "ok"}
