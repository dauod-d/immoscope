"""Container entrypoint: waits for PostgreSQL, seeds daten.bw + RAG data, then launches FastAPI + MCP server."""
from __future__ import annotations

import uvicorn

from mcp_server.seed_db import seed_all


def main() -> None:
    seed_all()
    uvicorn.run("mcp_server.server:app", host="0.0.0.0", port=8000, log_level="info")


if __name__ == "__main__":
    main()
