"""
Python-only relevance scoring for job listings against user search filters.

No LLM is used here. Scores are computed purely from keyword overlap
between user filters and job content fields.

Score breakdown (out of 100):
  - Role / title match  : 40 points  (title weighted 2x over full-text)
  - Keyword match       : 40 points  (skills, description, requirements)
  - Location match      : 20 points  (skipped / credited fully for remote jobs)

Partial credit is given when only some filters are specified so that
unfiltered dimensions don't penalize otherwise strong matches.

Future improvements (no refactoring needed — just update this module):
  - TF-IDF weighted term importance
  - Skills overlap with user profile from DB
  - Recency bonus proportional to days since posting
"""

import logging
from typing import List

from models.job import JobListing, SearchFilters

logger = logging.getLogger(__name__)


def _overlap_ratio(terms: List[str], text: str) -> float:
    """
    Returns the fraction of terms found in text (case-insensitive).

    Returns 0.0 if either argument is empty (avoids division-by-zero).
    """
    if not terms or not text:
        return 0.0
    text_lower = text.lower()
    matched = sum(1 for term in terms if term.lower() in text_lower)
    return matched / len(terms)


def compute_relevance(job: JobListing, filters: SearchFilters) -> float:
    """
    Computes a relevance score (0.0–100.0) for a job against user filters.

    Args:
        job:     The job listing to score.
        filters: The user's active search filters.

    Returns:
        Float in [0, 100]. Higher means more relevant.
        Returns 50.0 (neutral) when no filters are specified.
    """
    has_any_filter = bool(filters.roles or filters.keywords or filters.locations)
    if not has_any_filter:
        return 50.0

    # Build a single searchable text blob from all content fields
    content_blob = " ".join(filter(None, [
        job.title,
        job.description,
        job.requirements,
        job.responsibilities,
        " ".join(job.skills_required),
    ]))

    score = 0.0

    # ── Role match (40 points) ─────────────────────────────────────────────
    if filters.roles:
        title_ratio = _overlap_ratio(filters.roles, job.title or "")
        content_ratio = _overlap_ratio(filters.roles, content_blob)
        # Title match is a stronger signal — weight it 2x
        role_score = (title_ratio * 2.0 + content_ratio) / 3.0
        score += role_score * 40.0
    else:
        score += 20.0  # Partial credit: no role restriction specified

    # ── Keyword match (40 points) ──────────────────────────────────────────
    if filters.keywords:
        kw_ratio = _overlap_ratio(filters.keywords, content_blob)
        score += kw_ratio * 40.0
    else:
        score += 20.0  # Partial credit: no keyword restriction

    # ── Location match (20 points) ─────────────────────────────────────────
    if filters.work_mode == "remote" or job.work_mode == "remote":
        # Remote jobs are location-agnostic → full credit
        score += 20.0
    elif filters.locations and job.location:
        loc_ratio = _overlap_ratio(filters.locations, job.location)
        score += loc_ratio * 20.0
    else:
        score += 10.0  # Partial credit: location unknown or unfiltered

    # ── Preferred company bonus (+10, capped at 100) ───────────────────────
    if filters.preferred_companies and job.company:
        company_lower = job.company.lower()
        for pref in filters.preferred_companies:
            if pref.lower() in company_lower:
                score = min(score + 10.0, 100.0)
                break

    final = round(min(score, 100.0), 1)
    logger.debug("Relevance %.1f | %s @ %s", final, job.title, job.company)
    return final
