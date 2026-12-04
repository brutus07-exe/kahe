from datetime import datetime
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid4())


class Hackathon(Base):
    __tablename__ = 'hackathons'
    __table_args__ = (
        UniqueConstraint('platform', 'external_id', name='uq_hackathons_platform_external'),
        Index('ix_hackathons_platform_mode', 'platform', 'mode'),
        Index('ix_hackathons_city_country', 'city', 'country'),
        Index('ix_hackathons_start_date', 'start_date'),
        Index('ix_hackathons_registration_deadline', 'registration_deadline'),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    dedupe_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    organizer: Mapped[str | None] = mapped_column(String(500))
    organization_id: Mapped[str | None] = mapped_column(String(255))
    organizer_website: Mapped[str | None] = mapped_column(String(2048))
    platform: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_platforms: Mapped[list | None] = mapped_column(JSON)
    mode: Mapped[str | None] = mapped_column(String(64), index=True)
    description_html: Mapped[str | None] = mapped_column(Text)
    description_text: Mapped[str | None] = mapped_column(Text)
    summary: Mapped[str | None] = mapped_column(Text)
    sections: Mapped[list | None] = mapped_column(JSON)
    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    registration_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    registration_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    registration_open: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    registration_url: Mapped[str | None] = mapped_column(String(2048))
    event_url: Mapped[str | None] = mapped_column(String(2048))
    prize_pool: Mapped[str | None] = mapped_column(String(500))
    prizes: Mapped[list | None] = mapped_column(JSON)
    benefits: Mapped[list | None] = mapped_column(JSON)
    tags: Mapped[list | None] = mapped_column(JSON)
    min_team_size: Mapped[int | None] = mapped_column(Integer)
    max_team_size: Mapped[int | None] = mapped_column(Integer)
    eligibility: Mapped[str | None] = mapped_column(Text)
    participation_type: Mapped[str | None] = mapped_column(String(128))
    competition_format: Mapped[str | None] = mapped_column(Text)
    rounds: Mapped[list | None] = mapped_column(JSON)
    tracks: Mapped[list | None] = mapped_column(JSON)
    problem_statements: Mapped[list | None] = mapped_column(JSON)
    banner_url: Mapped[str | None] = mapped_column(String(2048))
    logo_url: Mapped[str | None] = mapped_column(String(2048))
    contact_email: Mapped[str | None] = mapped_column(String(320))
    website: Mapped[str | None] = mapped_column(String(2048))
    social_links: Mapped[dict | None] = mapped_column(JSON)
    location: Mapped[str | None] = mapped_column(Text)
    location_type: Mapped[str | None] = mapped_column(String(32))
    venue: Mapped[str | None] = mapped_column(String(500))
    address: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(255))
    state: Mapped[str | None] = mapped_column(String(255))
    country: Mapped[str | None] = mapped_column(String(255))
    latitude: Mapped[float | None] = mapped_column(Numeric(10, 7))
    longitude: Mapped[float | None] = mapped_column(Numeric(10, 7))
    map_url: Mapped[str | None] = mapped_column(String(2048))
    location_source: Mapped[str | None] = mapped_column(String(128))
    location_verified: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    extraction_status: Mapped[str | None] = mapped_column(String(32))
    fields_extracted: Mapped[list | None] = mapped_column(JSON)
    fields_missing: Mapped[list | None] = mapped_column(JSON)
    extraction_errors: Mapped[list | None] = mapped_column(JSON)
    source_data: Mapped[dict | list | None] = mapped_column(JSON)
    source_url: Mapped[str | None] = mapped_column(String(2048))
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_extracted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    saved_by: Mapped[list['SavedHackathon']] = relationship(back_populates='hackathon', cascade='all, delete-orphan')


class SavedHackathon(Base):
    __tablename__ = 'saved_hackathons'
    __table_args__ = (UniqueConstraint('student_id', 'hackathon_id', name='uq_saved_hackathons_student_event'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    hackathon_id: Mapped[str] = mapped_column(ForeignKey('hackathons.id', ondelete='CASCADE'), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    hackathon: Mapped[Hackathon] = relationship(back_populates='saved_by')


class HackathonSyncRun(Base):
    __tablename__ = 'hackathon_sync_runs'
    __table_args__ = (Index('ix_hackathon_sync_runs_started_at', 'started_at'),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    discovered_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    inserted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source_reports: Mapped[list | None] = mapped_column(JSON)
    error_message: Mapped[str | None] = mapped_column(Text)
