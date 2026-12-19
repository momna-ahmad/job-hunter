import argparse
import logging

from sqlalchemy import select, update

from fetch_jobs import SessionLocal
from job_requirements import (
    RequirementExtractionError,
    RequirementTokenLimitError,
    extract_job_requirements,
)
from models import Job


logger = logging.getLogger(__name__)


def reextract_job_requirements(
    overwrite_existing: bool = False, limit: int | None = None
) -> tuple[int, int]:
    """Rebuild stored requirements from each job's original description."""
    if limit is not None and limit < 1:
        raise ValueError("limit must be greater than zero.")

    statement = select(Job.id, Job.jd_text).where(Job.jd_text.is_not(None))
    if not overwrite_existing:
        statement = statement.where(Job.requirements.is_(None))
    if limit is not None:
        statement = statement.limit(limit)

    with SessionLocal() as session:
        jobs = session.execute(statement).all()

    updates = []
    failures = 0
    for job_id, description in jobs:
        try:
            requirements = extract_job_requirements(description)
            updates.append(
                (job_id, requirements.model_dump(mode="json"))
            )
        except RequirementTokenLimitError as exc:
            failures += 1
            logger.warning(
                "Skipping job %s due to token limit; continuing to next job: %s",
                job_id,
                exc,
            )
        except RequirementExtractionError as exc:
            failures += 1
            logger.warning(
                "Could not re-extract requirements for job %s: %s",
                job_id,
                exc,
            )

    if updates:
        with SessionLocal() as session:
            for job_id, requirements in updates:
                session.execute(
                    update(Job)
                    .where(Job.id == job_id)
                    .values(requirements=requirements)
                )
            session.commit()

    return len(updates), failures


def main():
    parser = argparse.ArgumentParser(
        description="Re-extract job requirements from stored descriptions."
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Re-extract even jobs that already have requirements.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Limit the number of job descriptions processed.",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    updated, failed = reextract_job_requirements(
        overwrite_existing=args.all,
        limit=args.limit,
    )
    logger.info("Updated requirements for %s jobs; %s failed.", updated, failed)


if __name__ == "__main__":
    main()
