"""
Job Search Agent — orchestrates search, scoring, deduplication, and persistence.

This agent is intentionally pure Python for all core operations:
  - Fetching jobs      → core.search_engine.SearchEngine
  - Scoring relevance  → core.relevance.compute_relevance
  - Deduplication      → core.deduplicator.deduplicate_new
  - Persistence        → database.db_manager.bulk_upsert_jobs

Gemini is NEVER called from this agent for searching, listing, or storing.
It is only available as an optional dependency for future AI summarization
features (e.g., "summarize this JD in 3 bullets") that callers opt into.

This design keeps API quota consumption at zero for the job discovery workflow.
"""

import logging
from typing import Optional

from core.deduplicator import deduplicate_new
from core.filters import apply_post_filters
from core.relevance import compute_relevance
from core.search_engine import SearchEngine
from database.db_manager import (
    bulk_upsert_jobs,
    get_existing_urls,
    get_jobs,
    touch_last_seen,
)
from models.job import JobListing, SearchFilters

logger = logging.getLogger(__name__)

# Status label mapping for clean text output
_STATUS_LABEL = {
    "new": "[NEW]", "saved": "[SAVED]", "applied": "[APPLIED]",
    "interview": "[INTERVIEW]", "rejected": "[REJECTED]", "offer": "[OFFER]",
}


class JobSearchAgent:
    """
    Searches job sources, scores results, deduplicates, and persists to SQLite.

    Constructor params:
        gemini_client: Optional google.genai.Client instance. When provided,
                       enables future AI-powered summarization. Not used for
                       any core search operations.
        gemini_model:  Gemini model name string.
    """

    def __init__(
        self,
        gemini_client=None,
        gemini_model: str = "gemini-2.5-flash",
    ) -> None:
        self._engine = SearchEngine()
        self._client = gemini_client
        self._model = gemini_model
        logger.info(
            "JobSearchAgent initialized | AI features: %s",
            "enabled" if gemini_client else "disabled",
        )

    # ── Core pipeline ──────────────────────────────────────────────────────

    def search_and_save(self, filters: SearchFilters) -> dict:
        """
        Runs the full search → score → dedup → upsert pipeline.

        Pipeline steps:
            1. Fetch from all registered sources in parallel (asyncio.gather)
            2. Score each job for relevance against the user's filters
            3. Separate new jobs from already-known ones (deduplicator)
            4. Bulk-upsert new jobs into SQLite (single transaction)
            5. Refresh last_seen timestamp on previously-known jobs

        Args:
            filters: User-specified search criteria from the UI.

        Returns:
            Dict with keys: total_fetched, new_jobs, updated_jobs, sources_searched
        """
        logger.info(
            "search_and_save | query='%s' | locations=%s",
            filters.get_search_query(),
            filters.locations,
        )

        # 1. Fetch
        all_jobs: list[JobListing] = self._engine.search_sync(filters)

        # 1b. Apply user filters (location, work mode, companies, etc.)
        all_jobs = apply_post_filters(all_jobs, filters)

        # 2. Score
        for job in all_jobs:
            job.relevance_score = compute_relevance(job, filters)

        # 3. Dedup
        existing_urls = get_existing_urls()
        new_jobs, seen_urls = deduplicate_new(all_jobs, existing_urls)

        # 4. Persist new jobs
        inserted, _ = bulk_upsert_jobs(new_jobs)

        # 5. Refresh timestamps on already-known jobs
        touch_last_seen(seen_urls)

        sources = sorted({j.source for j in all_jobs})
        result = {
            "total_fetched": len(all_jobs),
            "new_jobs": inserted,
            "updated_jobs": len(seen_urls),
            "sources_searched": sources,
        }
        logger.info("search_and_save complete: %s", result)
        return result

    # ── Public interface ───────────────────────────────────────────────────

    def run(
        self,
        user_prompt: str,
        filters: Optional[SearchFilters] = None,
    ) -> str:
        """
        Handles job-search-related commands and returns a formatted response.

        No Gemini calls are made here. All logic is pure Python.

        Args:
            user_prompt: Natural language request from the user.
            filters:     SearchFilters from the UI. If None, uses sensible
                         bioinformatics defaults.

        Returns:
            Formatted markdown string ready for st.info() or st.markdown().
        """
        if filters is None:
            filters = SearchFilters(
                roles=["bioinformatics", "computational biology", "genomics"],
                keywords=["NGS", "Python", "genomics", "bioinformatics"],
            )

        prompt_lower = user_prompt.lower()

        # ── Search / Fetch ──────────────────────────────────────────────
        if any(k in prompt_lower for k in ("search", "find", "fetch", "scan", "hunt", "discover")):
            result = self.search_and_save(filters)

            sources_str = ", ".join(result["sources_searched"]) or "none"
            lines = [
                "**Search complete!**\n",
                f"- **Sources searched:** `{sources_str}`",
                f"- **Total jobs fetched:** {result['total_fetched']}",
                f"- **New jobs added:** {result['new_jobs']}",
                f"- **Existing jobs refreshed:** {result['updated_jobs']}",
            ]

            # Preview top matches (relevance >= 20)
            top = get_jobs(min_relevance=20.0)[:8]
            if top:
                lines.append("\n**Top Matches:**")
                for job in top:
                    score = f"{job['relevance_score']:.0f}%" if job.get("relevance_score") else "–"
                    mode = f" · {job['work_mode']}" if job.get("work_mode") else ""
                    lines.append(
                        f"- **{job['title']}** @ {job['company']} "
                        f"— {job['location'] or 'Location N/A'}{mode} "
                        f"[{score}] *({job['source'].upper()})*"
                    )
            else:
                lines.append("\n_No jobs scored above 20% relevance. Try broadening your keywords._")

            return "\n".join(lines)

        # ── List saved jobs ─────────────────────────────────────────────
        if any(k in prompt_lower for k in ("list", "show", "saved", "display")):
            jobs = get_jobs(min_relevance=20.0)
            if not jobs:
                return (
                    "No jobs found in your database. "
                    "Use the search filters above and click **Search Jobs**."
                )
            lines = [f"**Your Job Database** ({len(jobs)} total):\n"]
            for job in jobs[:20]:
                lbl = _STATUS_LABEL.get(job["status"], "[JOB]")
                lines.append(
                    f"{lbl} `[{job['id']}]` **{job['title']}** @ {job['company']} "
                    f"({job['location'] or 'N/A'}) — *{job['source'].upper()}*"
                )
            return "\n".join(lines)

        # ── Fallback ────────────────────────────────────────────────────
        return (
            "I am the **Job Search Agent**.\n\n"
            "- Click **Search Jobs** to discover matching opportunities.\n"
            "- Or type `show jobs` to see what's already in your database.\n"
            "- Adjust search filters above to refine results by role, location, and skills."
        )
