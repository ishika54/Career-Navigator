"""
Data models for Career Navigator.

These dataclasses are the single source of truth for structured data passed
between all modules (UI → orchestrator → agent → search engine → database).
Using stdlib dataclasses avoids a Pydantic dependency while still providing
type safety, default values, and clean serialization helpers.
"""

from __future__ import annotations

import dataclasses
import json
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SearchFilters:
    """
    Encapsulates all user-specified search criteria.

    Passed from the Streamlit UI through the orchestrator, into the job search
    agent, and finally into every source adapter. Every field is optional —
    absent fields mean "no restriction on that dimension".
    """

    roles: List[str] = field(default_factory=list)
    """Job titles or role names (e.g. ['Bioinformatics Analyst', 'NGS Scientist'])."""

    locations: List[str] = field(default_factory=list)
    """Preferred locations (e.g. ['Bangalore', 'Mumbai', 'Remote'])."""

    keywords: List[str] = field(default_factory=list)
    """Domain/skill keywords (e.g. ['Python', 'NGS', 'genomics', 'GATK'])."""

    work_mode: str = "any"
    """One of: 'remote', 'onsite', 'hybrid', 'any'."""

    employment_type: str = "any"
    """One of: 'full-time', 'part-time', 'contract', 'internship', 'any'."""

    experience_level: str = "any"
    """One of: 'entry', 'mid', 'senior', 'any'."""

    education_requirement: str = "any"
    """One of: 'any', 'bachelors', 'masters', 'phd'."""

    date_posted_days: int = 30
    """Include only jobs posted within this many days. 0 = no restriction."""

    preferred_companies: List[str] = field(default_factory=list)
    """When set, only jobs from these companies are shown (substring match)."""

    def get_search_query(self) -> str:
        """
        Returns a combined query string for use in API search parameters.

        Roles take priority; keywords are appended. Falls back to a sensible
        bioinformatics default when nothing is specified.
        """
        terms = self.roles + self.keywords
        return " ".join(terms[:6]) if terms else "bioinformatics genomics"

    def to_dict(self) -> dict:
        """Serializes this filter set to a plain dict."""
        return dataclasses.asdict(self)


@dataclass
class JobListing:
    """
    Standardized representation of a single job posting from any source.

    All source-specific API formats are normalized into this model before
    any database write or relevance scoring. Every field that isn't available
    from a given source defaults to None — downstream code must always handle
    None gracefully.

    Serialization:
        - to_dict(): returns a dict ready for SQLite insertion (skills_required
          is JSON-serialized)
        - from_dict(): reconstructs from a DB row dict (skills_required is
          JSON-deserialized)
    """

    # Required fields — every job must have these
    title: str
    company: str
    url: str
    source: str

    # Location and work modality
    location: Optional[str] = None
    work_mode: Optional[str] = None        # 'remote', 'onsite', 'hybrid'
    employment_type: Optional[str] = None  # 'full-time', 'contract', 'internship', ...

    # Job content
    description: Optional[str] = None
    responsibilities: Optional[str] = None
    requirements: Optional[str] = None

    # Compensation and skills
    salary_range: Optional[str] = None
    skills_required: List[str] = field(default_factory=list)

    # Company metadata
    company_website: Optional[str] = None

    # Temporal
    posted_date: Optional[str] = None  # ISO date string 'YYYY-MM-DD'

    # Computed / tracking — never set by source adapters directly
    relevance_score: float = 0.0
    status: str = "new"
    notes: Optional[str] = None

    def to_dict(self) -> dict:
        """
        Returns a plain dict suitable for SQLite insertion.

        skills_required is serialized to a JSON string since SQLite has no
        native array type.
        """
        d = dataclasses.asdict(self)
        d["skills_required"] = json.dumps(self.skills_required)
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "JobListing":
        """
        Constructs a JobListing from a dict (typically a DB row).

        Handles JSON deserialization of skills_required and silently drops
        any unknown keys that might exist in older DB rows.
        """
        # Deserialize skills_required
        skills_raw = data.get("skills_required", "[]") or "[]"
        if isinstance(skills_raw, str):
            try:
                skills = json.loads(skills_raw)
            except json.JSONDecodeError:
                skills = []
        else:
            skills = skills_raw if isinstance(skills_raw, list) else []

        data = dict(data)
        data["skills_required"] = skills

        # Only pass fields that this dataclass knows about
        valid_fields = {f.name for f in dataclasses.fields(cls)}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)
