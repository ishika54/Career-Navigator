import asyncio

from google.adk.agents.llm_agent import Agent

from agents.job_search_agent import JobSearchAgent
from agents.resume_analyzer_agent import ResumeAnalyzerAgent
from agents.career_advisor_agent import CareerAdvisorAgent
from models.job import SearchFilters


job_agent_impl = JobSearchAgent()
resume_agent_impl = ResumeAnalyzerAgent()
career_agent_impl = CareerAdvisorAgent()


async def search_bioinformatics_jobs(query: str = "bioinformatics genomics") -> dict:
    """Searches and saves bioinformatics jobs using Career Navigator's job pipeline."""
    filters = SearchFilters(
        roles=[query],
        keywords=["Python", "NGS", "genomics", "bioinformatics"],
        locations=["India", "Remote"],
        date_posted_days=30,
    )
    result = await asyncio.to_thread(job_agent_impl.search_and_save, filters)
    return {
        "status": "success",
        "message": "Job search completed",
        "result": result,
    }


def show_profile() -> dict:
    """Shows the parsed candidate profile from the local Career Navigator database."""
    response = resume_agent_impl.run("show my profile")
    return {
        "status": "success",
        "profile": response,
    }


def generate_interview_prep(job_id: int) -> dict:
    """Generates interview preparation material for a selected job ID."""
    response = career_agent_impl.run(f"interview prep for job {job_id}")
    return {
        "status": "success",
        "interview_prep": response,
    }


job_search_agent = Agent(
    model="gemini-flash-latest",
    name="job_search_agent",
    description="Finds relevant bioinformatics and genomics jobs.",
    instruction="Use the search tool to find and save jobs for the candidate.",
    tools=[search_bioinformatics_jobs],
)

resume_analyzer_agent = Agent(
    model="gemini-flash-latest",
    name="resume_analyzer_agent",
    description="Reads the candidate profile and supports resume analysis.",
    instruction="Help the user understand their resume profile and job fit.",
    tools=[show_profile],
)

career_advisor_agent = Agent(
    model="gemini-flash-latest",
    name="career_advisor_agent",
    description="Creates interview preparation and career guidance.",
    instruction="Generate practical career guidance using the available tools.",
    tools=[generate_interview_prep],
)

root_agent = Agent(
    model="gemini-flash-latest",
    name="career_navigator_root_agent",
    description="Coordinates Career Navigator specialist agents.",
    instruction=(
        "You are the Career Navigator placement coordinator. "
        "Route job discovery tasks to the job search agent, resume tasks to the "
        "resume analyzer agent, and interview or career guidance tasks to the "
        "career advisor agent."
    ),
    sub_agents=[
        job_search_agent,
        resume_analyzer_agent,
        career_advisor_agent,
    ],
)