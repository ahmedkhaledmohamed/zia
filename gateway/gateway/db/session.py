import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool, QueuePool

from gateway.config import settings

_is_serverless = os.getenv("VERCEL") == "1"

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=False,
    poolclass=NullPool if _is_serverless else QueuePool,
    **({} if _is_serverless else {
        "pool_size": 5,
        "max_overflow": 2,
        "pool_recycle": 300,
    }),
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)
