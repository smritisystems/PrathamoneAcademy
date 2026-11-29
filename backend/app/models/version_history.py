# /**
#  * @file        version_history.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.models
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-29
#  * @updated     2026-11-29
#  *
#  * @description Append-only Ledger/Audit ORM model recording per-installation application versions, schema revisions, and maintenance lifecycle events.
#  */

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SystemVersionHistory(Base):
    """
    Entity Classification: Audit / Ledger.
    Immutable chronological log of application version, schema revision,
    Data Vault engine upgrades, repairs, and restorations for an installation.
    """

    __tablename__ = "system_version_history"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    app_version: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    build_number: Mapped[str] = mapped_column(String(120), nullable=False)
    schema_revision: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    vault_engine_version: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    runtime_target: Mapped[str] = mapped_column(String(20), nullable=False, default="hosted")
    event_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="SUCCESS")
    actor: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
