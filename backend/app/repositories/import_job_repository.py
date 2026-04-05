from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import ImportJob, ImportJobStatus, SourceType


class ImportJobRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, source_type: SourceType, request_payload: dict | None = None) -> ImportJob:
        job = ImportJob(source_type=source_type, status=ImportJobStatus.running, request_payload=request_payload)
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def finish(self, job: ImportJob, *, status: ImportJobStatus, logs: str | None = None) -> ImportJob:
        job.status = status
        job.finished_at = datetime.now(timezone.utc)
        if logs is not None:
            job.logs = logs
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def save(self, job: ImportJob) -> ImportJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get(self, job_id: int) -> ImportJob | None:
        return self.db.get(ImportJob, job_id)

    def list_jobs(self, limit: int = 50) -> list[ImportJob]:
        stmt = select(ImportJob).order_by(ImportJob.started_at.desc()).limit(limit)
        return list(self.db.scalars(stmt))

    def list_failed_jobs(self, limit: int = 50) -> list[ImportJob]:
        stmt = (
            select(ImportJob)
            .where(ImportJob.status == ImportJobStatus.failed)
            .order_by(ImportJob.started_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt))
