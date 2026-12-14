import logging
import os

import uvicorn
from sqlalchemy.exc import SQLAlchemyError

from backend.app.core.config import get_settings
from backend.app.database import create_postgres_engine, database_url
from backend.app.deployment import migrate


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    try:
        get_settings()
        port = int(os.getenv("PORT", "10000"))
        if not 1 <= port <= 65535:
            raise ValueError("Invalid port")
        url = database_url()
        if not url:
            raise ValueError("DATABASE_URL is required for deployment")
        engine = create_postgres_engine(url)
        try:
            migrate(engine)
        finally:
            engine.dispose()
    except ValueError, RuntimeError, SQLAlchemyError:
        logging.getLogger("quantci.deployment").error(
            "Startup failed. Check DATABASE_URL, database availability, migration permissions, and PORT. No server was started."
        )
        raise SystemExit(1) from None
    uvicorn.run(
        "backend.app.main:app",
        host="0.0.0.0",
        port=port,
        workers=1,
        access_log=False,
        server_header=False,
    )


if __name__ == "__main__":
    main()
