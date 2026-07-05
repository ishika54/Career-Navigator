import os
import sys
from mcp.server.fastmcp import FastMCP

# Add project root to sys.path so we can import tools and database modules
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from tools.job_search_tools import search_jobs_sync
from database.db_manager import get_jobs, add_job

# Create the FastMCP server instance
mcp = FastMCP("Career-Navigator-Jobs")

@mcp.tool()
def find_bioinformatics_jobs() -> str:
    """Searches for current bioinformatics and genomics job listings online across RemoteOK, Greenhouse, and Lever, and caches them in the local database."""
    try:
        found_jobs = search_jobs_sync()
        saved_count = 0
        for job in found_jobs:
            job['relevance_score'] = 80.0
            add_job(job)
            saved_count += 1
        return f"Job search complete. Found and synchronized {len(found_jobs)} matching listings. Saved/updated {saved_count} in database."
    except Exception as e:
        return f"Error searching jobs: {e}"

@mcp.tool()
def list_local_jobs(status: str = "new") -> str:
    """Lists already cached jobs from the local SQLite database filtered by status (e.g. 'new', 'saved', 'applied', 'interview', 'rejected')."""
    try:
        jobs = get_jobs(status_filter=status)
        if not jobs:
            return f"No jobs found with status: {status}"
        
        result = f"=== Local Jobs list (Status: {status.upper()}) ===\n"
        for j in jobs[:15]:
            result += f"[{j['id']}] {j['title']} at {j['company']} ({j['location']}) - Source: {j['source']} - URL: {j['url']}\n"
        return result
    except Exception as e:
        return f"Error retrieving jobs: {e}"

@mcp.resource("saved_jobs://list")
def get_saved_jobs_resource() -> str:
    """Returns a quick summary of all jobs in the database."""
    try:
        jobs = get_jobs()
        summary = f"Total jobs in system: {len(jobs)}\n"
        status_counts = {}
        for j in jobs:
            status = j['status']
            status_counts[status] = status_counts.get(status, 0) + 1
            
        for status, count in status_counts.items():
            summary += f"- {status.upper()}: {count}\n"
        return summary
    except Exception as e:
        return f"Error generating job resource: {e}"

if __name__ == "__main__":
    # Start the FastMCP server (will run transport over stdin/stdout)
    mcp.run()
