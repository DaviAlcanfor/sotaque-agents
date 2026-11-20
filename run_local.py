"""Roda o agent-api localmente no Windows.

O psycopg (Postgres assíncrono) não funciona no ProactorEventLoop, que é o padrão do uvicorn
no Windows. Em Linux/Mac/produção use `uv run fastapi run` normalmente.

Uso: uv run python run_local.py [porta]
"""

import asyncio
import sys

import uvicorn

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = uvicorn.Server(uvicorn.Config("agent_api.main:app", port=port))
    asyncio.run(server.serve(), loop_factory=asyncio.SelectorEventLoop)
