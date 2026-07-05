"""
Post-fetch job filtering — applies user SearchFilters after sources return results.

Source APIs often ignore work mode, employment type, location, and company
watchlists. This module enforces those constraints in Python before scoring.
"""

from __future__ import annotations

import logging
from typing import List

from models.job import JobListing, SearchFilters

logger = logging.getLogger(__name__)

_INDIA_KEYWORDS = (
    "india", "in", "bangalore", "bengaluru", "mumbai", "hyderabad",
    "pune", "delhi", "ncr", "gurgaon", "gurugram", "noida", "chennai",
    "kolkata", "ahmedabad", "jaipur", "kochi", "indore", "nagpur",
)

_REMOTE_KEYWORDS = ("remote", "work from home", "wfh", "telecommute", "anywhere", "worldwide")


def _text_blob(job: JobListing) -> str:
    return " ".join(filter(None, [
        job.title, job.company, job.location, job.description,
        job.work_mode, " ".join(job.skills_required),
    ])).lower()


def _matches_location(job: JobListing, filters: SearchFilters) -> bool:
    if not filters.locations:
        return True

    blob = _text_blob(job)
    loc_lower = (job.location or "").lower()
    is_remote_job = (
        (job.work_mode or "").lower() == "remote"
        or any(k in blob for k in _REMOTE_KEYWORDS)
    )

    for loc in filters.locations:
        token = loc.lower().strip()
        if not token:
            continue
        if token in _REMOTE_KEYWORDS and is_remote_job:
            return True
        if token in _INDIA_KEYWORDS or token == "india":
            if any(k in loc_lower or k in blob for k in _INDIA_KEYWORDS):
                return True
            continue
        if token in loc_lower or token in blob:
            return True

    return False


def _matches_work_mode(job: JobListing, filters: SearchFilters) -> bool:
    if filters.work_mode == "any":
        return True

    mode = (job.work_mode or "").lower()
    blob = _text_blob(job)
    is_remote = mode == "remote" or any(k in blob for k in _REMOTE_KEYWORDS)

    if filters.work_mode == "remote":
        return is_remote
    if filters.work_mode == "onsite":
        return not is_remote
    if filters.work_mode == "hybrid":
        return "hybrid" in blob or mode == "hybrid"
    return True


def _matches_employment_type(job: JobListing, filters: SearchFilters) -> bool:
    if filters.employment_type == "any":
        return True

    emp = (job.employment_type or "").lower()
    blob = _text_blob(job)
    target = filters.employment_type.lower()

    if emp and target in emp:
        return True

    keyword_map = {
        "full-time": ("full time", "full-time", "permanent"),
        "part-time": ("part time", "part-time"),
        "contract": ("contract", "freelance", "consultant"),
        "internship": ("intern", "internship", "trainee"),
    }
    return any(k in blob for k in keyword_map.get(target, (target,)))


def _matches_experience_level(job: JobListing, filters: SearchFilters) -> bool:
    if filters.experience_level == "any":
        return True

    blob = _text_blob(job)
    level = filters.experience_level.lower()

    if level == "entry":
        return not any(k in blob for k in ("senior", "lead", "principal", "head of", "director"))
    if level == "senior":
        return any(k in blob for k in ("senior", "lead", "principal", "sr.", "head"))
    if level == "mid":
        return not any(k in blob for k in ("intern", "trainee", "entry level", "fresher"))
    return True


def _matches_education_requirement(job: JobListing, filters: SearchFilters) -> bool:
    target = getattr(filters, "education_requirement", "any")
    if target == "any":
        return True

    blob = _text_blob(job)
    education_terms = {
        "bachelors": (
            "bachelor", "bachelors", "b.sc", "bsc", "b.tech", "btech",
            "undergraduate", "graduate degree",
        ),
        "masters": (
            "master", "masters", "m.sc", "msc", "m.tech", "mtech",
            "postgraduate", "post graduate", "ms degree",
        ),
        "phd": (
            "phd", "ph.d", "doctorate", "doctoral", "postdoc",
            "postdoctoral",
        ),
    }

    terms = education_terms.get(target, ())
    if not terms:
        return True

    if any(term in blob for term in terms):
        return True

    # If a posting does not mention education at all, keep it visible. Many APIs
    # return short snippets where degree requirements are omitted.
    all_education_terms = tuple(term for values in education_terms.values() for term in values)
    return not any(term in blob for term in all_education_terms)


def _matches_preferred_company(job: JobListing, filters: SearchFilters) -> bool:
    if not filters.preferred_companies:
        return True

    company_lower = (job.company or "").lower()
    return any(pref.lower().strip() in company_lower for pref in filters.preferred_companies if pref.strip())


def apply_post_filters(jobs: List[JobListing], filters: SearchFilters) -> List[JobListing]:
    """Returns jobs that satisfy all active user filter dimensions."""
    if not jobs:
        return []

    filtered = [
        job for job in jobs
        if _matches_location(job, filters)
        and _matches_work_mode(job, filters)
        and _matches_employment_type(job, filters)
        and _matches_experience_level(job, filters)
        and _matches_education_requirement(job, filters)
        and _matches_preferred_company(job, filters)
    ]

    logger.info(
        "Post-filter: %d -> %d jobs (locations=%s, work_mode=%s, education=%s, companies=%s)",
        len(jobs), len(filtered), filters.locations, filters.work_mode,
        getattr(filters, "education_requirement", "any"),
        filters.preferred_companies or "any",
    )
    return filtered
