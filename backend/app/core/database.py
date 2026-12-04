# /**
#  * @file        database.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.core
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-03
#  * @updated     2026-12-04
#  *
#  * @description SQLAlchemy database engine, session factory, and declarative base definitions.
#  */

import os
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings

_EFFECTIVE_DB_URL = str(settings.DATABASE_URL or "").strip()
if not _EFFECTIVE_DB_URL and os.getenv("PRATHAM_CLI_DIAGNOSTIC", "").strip() == "1":
    _EFFECTIVE_DB_URL = "postgresql+asyncpg://unconfigured:unconfigured@127.0.0.1:1/unconfigured"

engine = create_async_engine(
    _EFFECTIVE_DB_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession,
)
# Canonical alias for background daemons and external utilities
async_session_maker = AsyncSessionLocal


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

