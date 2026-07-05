"""
India-focused job search engine with pluggable source adapters.

Active sources (in priority order):
  - AdzunaSource  — India jobs (aggregates Naukri and local boards); requires ADZUNA_* keys
  - JoobleSource    — Multi-board aggregator (Naukri, Indeed, etc.); requires JOOBLE_API_KEY
  - JSearchSource   — LinkedIn + Indeed via RapidAPI; requires RAPIDAPI_KEY

Greenhouse, Lever, RemoteOK, Remotive, and Arbeitnow were removed — they returned
mostly irrelevant international roles for India-focused bioinformatics searches.
"""

import asyncio
import logging
import os
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import List, Optional

import httpx
from dotenv import load_dotenv

from models.job import JobListing, SearchFilters

load_dotenv()

logger = logging.getLogger(__name__)

_HEADERS = {
    "User-Agent": (
        "CareerNavigator/1.0 (educational project; India job search; respectful API usage)"
    ),
    "Accept": "application/json",
}
_TIMEOUT = httpx.Timeout(25.0, connect=10.0)


class BaseSource(ABC):
    source_name: str = "base"

    @abstractmethod
    async def fetch(self, filters: SearchFilters) -> List[JobListing]:
        ...

    @staticmethod
    def _parse_date(date_str: Optional[str]) -> Optional[datetime]:
        if not date_str:
            return None
        try:
            clean = date_str.split(".")[0].replace("Z", "").strip()
            for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
                try:
                    dt = datetime.strptime(clean[: len(fmt)], fmt)
                    return dt.replace(tzinfo=timezone.utc)
                except ValueError:
                    continue
        except Exception:
            pass
        return None

    def _is_within_days(self, date_str: Optional[str], days: int) -> bool:
        if not date_str or days <= 0:
            return True
        dt = self._parse_date(date_str)
        if dt is None:
            return True
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
        return dt >= cutoff


class AdzunaSource(BaseSource):
    """India job search via Adzuna (includes listings from Naukri and other Indian boards)."""

    source_name = "adzuna"
    _URL = "https://api.adzuna.com/v1/api/jobs/in/search/{page}"

    def __init__(self) -> None:
        self.app_id = os.getenv("ADZUNA_APP_ID", "")
        self.api_key = os.getenv("ADZUNA_API_KEY", "")
        self.is_available = bool(self.app_id and self.api_key)

    async def fetch(self, filters: SearchFilters) -> List[JobListing]:
        if not self.is_available:
            return []

        jobs: List[JobListing] = []
        queries = _build_search_queries(filters)
        where = filters.locations[0] if filters.locations else "India"

        async with httpx.AsyncClient(timeout=_TIMEOUT, headers=_HEADERS) as client:
            for query in queries[:4]:
                for page in (1, 2, 3):
                    params = {
                        "app_id": self.app_id,
                        "app_key": self.api_key,
                        "what": query,
                        "where": where,
                        "results_per_page": 50,
                        "content-type": "application/json",
                    }
                    url = self._URL.format(page=page)
                    try:
                        resp = await client.get(url, params=params)
                        resp.raise_for_status()
                        data = resp.json()
                    except Exception as exc:
                        logger.warning("Adzuna page %d query '%s' failed: %s", page, query, exc)
                        break

                    results = data.get("results", [])
                    if not results:
                        break

                    for item in results:
                        created = item.get("created")
                        if not self._is_within_days(created, filters.date_posted_days):
                            continue

                        loc_obj = item.get("location", {})
                        location = loc_obj.get("display_name") if isinstance(loc_obj, dict) else None
                        co_obj = item.get("company", {})
                        company = (
                            co_obj.get("display_name")
                            if isinstance(co_obj, dict)
                            else str(co_obj or "Unknown")
                        )

                        sal_min = item.get("salary_min")
                        sal_max = item.get("salary_max")
                        salary_range = (
                            f"₹{int(sal_min):,} – ₹{int(sal_max):,}"
                            if sal_min and sal_max
                            else None
                        )

                        contract_type = item.get("contract_type", "")
                        emp_map = {
                            "permanent": "full-time",
                            "contract": "contract",
                            "part_time": "part-time",
                        }
                        emp_type = emp_map.get(contract_type)

                        jobs.append(JobListing(
                            title=item.get("title") or "Unknown Role",
                            company=company or "Unknown Company",
                            url=item.get("redirect_url") or "",
                            source=self.source_name,
                            location=location,
                            employment_type=emp_type,
                            description=item.get("description") or "",
                            salary_range=salary_range,
                            posted_date=created[:10] if created else None,
                        ))

        logger.info("Adzuna: %d jobs fetched", len(jobs))
        return jobs


class JoobleSource(BaseSource):
    """Jooble API — aggregates Naukri, Indeed, Shine, and other Indian job boards."""

    source_name = "jooble"
    _URL = "https://jooble.org/api/{api_key}"

    def __init__(self) -> None:
        self.api_key = os.getenv("JOOBLE_API_KEY", "")
        self.is_available = bool(self.api_key)

    async def fetch(self, filters: SearchFilters) -> List[JobListing]:
        if not self.is_available:
            return []

        jobs: List[JobListing] = []
        location = ", ".join(filters.locations) if filters.locations else "India"
        queries = _build_search_queries(filters)

        async with httpx.AsyncClient(timeout=_TIMEOUT, headers=_HEADERS) as client:
            for query in queries[:3]:
                payload = {"keywords": query, "location": location}
                url = self._URL.format(api_key=self.api_key)
                try:
                    resp = await client.post(url, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                except Exception as exc:
                    logger.warning("Jooble query '%s' failed: %s", query, exc)
                    continue

                for item in data.get("jobs", []):
                    posted = item.get("updated") or item.get("snippet", "")
                    posted_date = posted[:10] if posted and len(posted) >= 10 else None
                    if not self._is_within_days(posted_date, filters.date_posted_days):
                        continue

                    jobs.append(JobListing(
                        title=item.get("title") or "Unknown Role",
                        company=item.get("company") or "Unknown Company",
                        url=item.get("link") or "",
                        source=self.source_name,
                        location=item.get("location") or location,
                        description=item.get("snippet") or "",
                        salary_range=item.get("salary") or None,
                        posted_date=posted_date,
                    ))

        logger.info("Jooble: %d jobs fetched", len(jobs))
        return jobs


class JSearchSource(BaseSource):
    """LinkedIn + Indeed jobs via JSearch on RapidAPI (country=in for India)."""

    source_name = "jsearch"

    def __init__(self) -> None:
        self.api_key = os.getenv("RAPIDAPI_KEY", "")
        self.host = os.getenv("RAPIDAPI_HOST", "jsearch.p.rapidapi.com").strip()
        self.search_path = os.getenv("RAPIDAPI_SEARCH_PATH", "/search-v5").strip() or "/search-v5"
        if not self.search_path.startswith("/"):
            self.search_path = f"/{self.search_path}"
        self.url = f"https://{self.host}{self.search_path}"
        self.is_available = bool(self.api_key)

    async def fetch(self, filters: SearchFilters) -> List[JobListing]:
        if not self.is_available:
            return []

        jobs: List[JobListing] = []
        query = filters.get_search_query()
        location = filters.locations[0] if filters.locations else "India"
        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": self.host,
        }

        async with httpx.AsyncClient(timeout=_TIMEOUT, headers=headers) as client:
            for page in (1, 2):
                params = {
                    "query": f"{query} in {location}",
                    "page": str(page),
                    "num_pages": "1",
                    "country": "in",
                    "date_posted": "month" if filters.date_posted_days <= 30 else "all",
                }
                try:
                    resp = await client.get(self.url, params=params)
                    if resp.status_code in (401, 403, 404):
                        logger.warning(
                            "RapidAPI %s failed (%s): %s. Check RAPIDAPI_HOST, "
                            "RAPIDAPI_SEARCH_PATH, and whether your RapidAPI account is "
                            "subscribed to that API.",
                            self.host,
                            resp.status_code,
                            resp.text[:300],
                        )
                        break
                    resp.raise_for_status()
                    data = resp.json()
                except Exception as exc:
                    logger.warning("RapidAPI job search page %d failed: %s", page, exc)
                    break

                results = data.get("data") or data.get("jobs") or data.get("results") or []
                if not results:
                    break

                for item in results:
                    posted = (
                        item.get("job_posted_at_datetime_utc")
                        or item.get("job_posted_at_timestamp")
                        or item.get("date")
                        or item.get("posted_date")
                    )
                    posted_date = None
                    if isinstance(posted, str) and len(posted) >= 10:
                        posted_date = posted[:10]
                    elif isinstance(posted, (int, float)):
                        posted_date = datetime.fromtimestamp(posted, tz=timezone.utc).strftime("%Y-%m-%d")

                    if not self._is_within_days(posted_date, filters.date_posted_days):
                        continue

                    source_label = (
                        item.get("job_publisher")
                        or item.get("publisher")
                        or item.get("source")
                        or self.source_name
                    ).lower()
                    is_remote = item.get("job_is_remote", False)
                    emp_type = (item.get("job_employment_type") or "").lower() or None

                    jobs.append(JobListing(
                        title=item.get("job_title") or item.get("title") or "Unknown Role",
                        company=item.get("employer_name") or item.get("company") or "Unknown Company",
                        url=(
                            item.get("job_apply_link")
                            or item.get("job_google_link")
                            or item.get("url")
                            or item.get("link")
                            or ""
                        ),
                        source=source_label if "linkedin" in source_label or "indeed" in source_label else self.source_name,
                        location=item.get("job_location") or item.get("location") or location,
                        work_mode="remote" if is_remote else None,
                        employment_type=emp_type,
                        description=item.get("job_description") or item.get("description") or "",
                        salary_range=item.get("job_salary") or item.get("salary") or None,
                        posted_date=posted_date,
                    ))

        logger.info("RapidAPI job search (%s%s): %d jobs fetched", self.host, self.search_path, len(jobs))
        return jobs


def _build_search_queries(filters: SearchFilters) -> List[str]:
    """Builds distinct search queries from roles, keywords, and company watchlist."""
    queries: List[str] = []

    if filters.roles:
        for role in filters.roles:
            role = role.strip()
            if role:
                kw = " ".join(filters.keywords[:3]) if filters.keywords else ""
                queries.append(f"{role} {kw}".strip())

    if filters.keywords and not queries:
        queries.append(" ".join(filters.keywords[:6]))

    if filters.preferred_companies:
        for company in filters.preferred_companies:
            company = company.strip()
            if company:
                base = filters.roles[0] if filters.roles else "bioinformatics"
                queries.append(f"{base} {company}")

    if not queries:
        queries.append(filters.get_search_query())

    seen = set()
    unique: List[str] = []
    for q in queries:
        key = q.lower()
        if key not in seen:
            seen.add(key)
            unique.append(q)
    return unique


class SearchEngine:
    """Orchestrates parallel job fetching from India-focused sources."""

    def __init__(self) -> None:
        candidates = [AdzunaSource(), JoobleSource(), JSearchSource()]
        self._sources = [s for s in candidates if getattr(s, "is_available", True)]
        if not self._sources:
            logger.warning("No job sources configured — add API keys in Settings.")
        active = [s.source_name for s in self._sources]
        logger.info("SearchEngine initialized | active sources: %s", active)

    async def search(self, filters: SearchFilters) -> List[JobListing]:
        logger.info(
            "Search started | query='%s' | locations=%s | work_mode=%s",
            filters.get_search_query(), filters.locations, filters.work_mode,
        )

        tasks = [source.fetch(filters) for source in self._sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_jobs: List[JobListing] = []
        for source, result in zip(self._sources, results):
            if isinstance(result, Exception):
                logger.error("Source '%s' raised: %s", source.source_name, result)
            elif isinstance(result, list):
                all_jobs.extend(result)

        logger.info("Search complete: %d total jobs across all sources", len(all_jobs))
        return all_jobs

    def search_sync(self, filters: SearchFilters) -> List[JobListing]:
        return asyncio.run(self.search(filters))
