"""
In-memory deduplication for job listings fetched across multiple sources.

Two duplicate types are handled per search run:
  1. URL-based:       exact same application URL (cross-posted jobs)
  2. Signature-based: same title + company (same job at different URL versions)

This module operates BEFORE any database write.
Database-level deduplication (UNIQUE constraint on url) is the persistence
safety net. This layer prevents redundant inserts within a single search run.
"""

import logging
from typing import List, Set, Tuple

from models.job import JobListing

logger = logging.getLogger(__name__)


def _normalize_url(url: str) -> str:
    """Strips trailing slashes and lowercases a URL for consistent comparison."""
    return url.strip().rstrip("/").lower()


def _job_signature(job: JobListing) -> str:
    """Creates a canonical title|company key for fuzzy cross-source matching."""
    title = (job.title or "").lower().strip()
    company = (job.company or "").lower().strip()
    return f"{title}|{company}"


def deduplicate_new(
    jobs: List[JobListing],
    existing_urls: Set[str],
) -> Tuple[List[JobListing], List[str]]:
    """
    Separates fetched jobs into new (not in DB) and previously seen (already in DB).

    Within the incoming list, URL and signature duplicates are also removed
    so only the first occurrence per job is kept.

    Args:
        jobs:          All JobListing objects fetched in this search run.
        existing_urls: Set of normalized URLs already present in the database
                       (obtained via db_manager.get_existing_urls()).

    Returns:
        Tuple of:
        - new_jobs:     Jobs not yet in the database → ready for INSERT.
        - updated_urls: Normalized URLs of jobs already in the DB -> their
                        last_seen timestamp should be refreshed.
    """
    new_jobs: List[JobListing] = []
    updated_urls: List[str] = []

    # Track what we've seen within this single search run
    seen_in_run_urls: Set[str] = set()
    seen_in_run_sigs: Set[str] = set()

    for job in jobs:
        if not job.url:
            logger.debug("Skipping job without URL: '%s' at '%s'", job.title, job.company)
            continue

        norm_url = _normalize_url(job.url)
        sig = _job_signature(job)

        # Case 1: already in the database -> mark for last_seen refresh
        if norm_url in existing_urls:
            updated_urls.append(norm_url)
            continue

        # Case 2: duplicate within this search run -> skip
        if norm_url in seen_in_run_urls or sig in seen_in_run_sigs:
            logger.debug("Intra-run duplicate skipped: '%s' at '%s'", job.title, job.company)
            continue

        # New job -> accept it
        seen_in_run_urls.add(norm_url)
        seen_in_run_sigs.add(sig)
        new_jobs.append(job)

    logger.info(
        "Deduplication: %d total fetched -> %d new, %d already in DB",
        len(jobs),
        len(new_jobs),
        len(updated_urls),
    )
    return new_jobs, updated_urls
