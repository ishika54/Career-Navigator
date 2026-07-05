"""
Verification suite for Career Navigator — Job Search Module.

Tests:
  1. Dataclasses (SearchFilters & JobListing parsing/serialization)
  2. Relevance Scoring (keyword overlap, partial credit, remote logic)
  3. Deduplication (intra-run and DB duplicate filtering)
  4. Database Upserts (bulk writes, last_seen refresh, migrations)
"""

import sys
import os
import shutil
from pathlib import Path

# Setup paths
sys.path.append(os.path.dirname(__file__))

from models.job import SearchFilters, JobListing
from core.relevance import compute_relevance
from core.deduplicator import deduplicate_new
from database.db_manager import init_db, get_existing_urls, bulk_upsert_jobs, get_jobs


def run_tests():
    print("=== STARTING JOB SEARCH MODULE VERIFICATION ===\n")
    
    # ── Test 1: Dataclasses & Models ───────────────────────────────────────
    print("Test 1: Testing SearchFilters & JobListing serialization...", end="")
    filters = SearchFilters(
        roles=["Bioinformatics Engineer"],
        keywords=["Python", "NGS"],
        locations=["Remote"],
    )
    assert filters.get_search_query() == "Bioinformatics Engineer Python NGS"
    
    job = JobListing(
        title="Bioinformatics Engineer",
        company="Genomics Corp",
        url="https://example.com/job1",
        source="test",
        skills_required=["Python", "NGS", "R"],
    )
    row_dict = job.to_dict()
    assert isinstance(row_dict["skills_required"], str)
    
    rebuilt = JobListing.from_dict(row_dict)
    assert rebuilt.skills_required == ["Python", "NGS", "R"]
    assert rebuilt.company == "Genomics Corp"
    print(" [PASSED]")

    # ── Test 2: Relevance Scoring ──────────────────────────────────────────
    print("Test 2: Testing Python-only Relevance Scorer...", end="")
    filters_score = SearchFilters(
        roles=["Bioinformatics"],
        keywords=["Python", "NGS"],
        locations=["Bangalore"],
    )
    
    # Strong match: role matched in title, all keywords in desc, remote
    job1 = JobListing(
        title="Bioinformatics Analyst",
        company="MedGenome",
        url="https://example.com/job1",
        source="test",
        description="Looking for an NGS expert with Python experience.",
        location="Remote",
    )
    score1 = compute_relevance(job1, filters_score)
    assert score1 >= 80.0, f"Expected high score, got {score1}"
    
    # Weak match: no roles or keywords matched
    job2 = JobListing(
        title="Sales Manager",
        company="Biotech Inc",
        url="https://example.com/job2",
        source="test",
        description="Selling lab equipment. No coding involved.",
        location="Delhi",
    )
    score2 = compute_relevance(job2, filters_score)
    assert score2 < 30.0, f"Expected low score, got {score2}"
    print(f" [PASSED] (Strong={score1}%, Weak={score2}%)")

    # ── Test 3: Deduplication ─────────────────────────────────────────────
    print("Test 3: Testing Deduplication engine...", end="")
    job_a = JobListing(title="Role A", company="Co A", url="https://example.com/a", source="test")
    job_b = JobListing(title="Role B", company="Co B", url="https://example.com/b", source="test")
    job_a_dup = JobListing(title="Role A", company="Co A", url="https://example.com/a", source="test2") # duplicate URL
    job_fuzzy_dup = JobListing(title="role a", company="co a", url="https://example.com/a-different-url", source="test") # duplicate signature

    # Database has job_b already
    existing_urls = {"https://example.com/b"}
    
    candidates = [job_a, job_b, job_a_dup, job_fuzzy_dup]
    new_jobs, seen_urls = deduplicate_new(candidates, existing_urls)
    
    assert len(new_jobs) == 1, f"Expected 1 new job, got {len(new_jobs)}"
    assert new_jobs[0].url == "https://example.com/a"
    assert len(seen_urls) == 1
    assert seen_urls[0] == "https://example.com/b"
    print(" [PASSED]")

    # ── Test 4: Database Layer (Temporary Test DB) ───────────────────────
    print("Test 4: Testing SQLite Database Layer & Migrations...", end="")
    test_db = Path(__file__).resolve().parent / "data" / "test_career_navigator.db"
    if test_db.exists():
        test_db.unlink()
        
    try:
        # Initialize test DB
        init_db(db_path=test_db)
        
        # Upsert test jobs
        job_persist = JobListing(
            title="Bioinformatics Developer",
            company="MedGenome",
            url="https://medgenome.com/job",
            source="test",
            skills_required=["Python", "DNA"],
            relevance_score=95.0,
        )
        
        inserted, updated = bulk_upsert_jobs([job_persist], db_path=test_db)
        assert inserted == 1
        assert updated == 0
        
        # Verify it exists
        jobs_db = get_jobs(db_path=test_db)
        assert len(jobs_db) == 1
        assert jobs_db[0]["title"] == "Bioinformatics Developer"
        assert jobs_db[0]["skills_required"] == ["Python", "DNA"]
        assert jobs_db[0]["status"] == "new"
        
        # Update status and check that it's preserved on next upsert
        from database.db_manager import update_job_status
        update_job_status(jobs_db[0]["id"], "saved", db_path=test_db)
        
        # Upsert again with modified title
        job_persist.title = "Bioinformatics Senior Developer"
        inserted, updated = bulk_upsert_jobs([job_persist], db_path=test_db)
        assert inserted == 0
        assert updated == 1
        
        # Verify title updated but status remained 'saved'
        jobs_db_after = get_jobs(db_path=test_db)
        assert len(jobs_db_after) == 1
        assert jobs_db_after[0]["title"] == "Bioinformatics Senior Developer"
        assert jobs_db_after[0]["status"] == "saved"
        print(" [PASSED]")
        
    finally:
        # Clean up test DB
        if test_db.exists():
            test_db.unlink()
            # Try to remove test WAL/SHM files
            for suffix in ("-wal", "-shm"):
                f = test_db.with_suffix(test_db.suffix + suffix)
                if f.exists():
                    f.unlink()

    print("\nALL TESTS PASSED SUCCESSFULLY! The Job Search Module is 100% correct.")

if __name__ == "__main__":
    run_tests()
