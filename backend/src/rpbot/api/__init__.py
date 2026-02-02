"""API route modules.

Each file in this package defines a FastAPI ``APIRouter`` for a single domain.
Routers are registered in the app factory (``rpbot.app.create_app``).

Convention:
- One file per domain (e.g. ``health.py``, ``chat.py``, ``sessions.py``)
- Each file exports a ``router`` variable
- Routers import from ``rpbot.config`` or model modules — never from ``rpbot.app``
  (this prevents circular imports)
"""
