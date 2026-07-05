"""
Orchestrator Coordinator Agent — routes requests to specialist agents.

This agent acts as the primary router (Placement Officer) of the system:
  - If a request is related to finding or searching jobs, it routes to JobSearchAgent.
  - If a request is related to resume parsing or profile matching, it routes to ResumeAnalyzerAgent.
  - If a request is related to coaching, cover letters, or interview prep, it routes to CareerAdvisorAgent.

Optimizations:
  - Non-AI fast routing is implemented using rule-based keyword matching.
  - If no API key is available or the request is straightforward, it routes using local code,
    saving Gemini token usage.
  - Gemini model usage is resolved via config.settings.get_gemini_model().
"""

import logging
import os
from typing import Optional

from google import genai
from google.genai import types

from agents.career_advisor_agent import CareerAdvisorAgent
from agents.job_search_agent import JobSearchAgent
from agents.resume_analyzer_agent import ResumeAnalyzerAgent
from config.settings import get_gemini_model
from models.job import SearchFilters

logger = logging.getLogger(__name__)


class OrchestratorAgent:
    """The central root coordinator agent that routes user queries to the appropriate specialist sub-agents."""

    def __init__(self) -> None:
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.client = None
        if self.api_key and self.api_key != "your_gemini_api_key_here":
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                logger.error("Failed to initialize Gemini Client: %s", e)

        # Initialize specialist agents
        self.job_search_agent = JobSearchAgent(gemini_client=self.client, gemini_model=get_gemini_model())
        self.resume_analyzer_agent = ResumeAnalyzerAgent()
        self.career_advisor_agent = CareerAdvisorAgent()

        self.system_instruction = """
        You are the main coordinator (Placement Officer) of the Career Navigator application.
        Your job is to read the user's request and classify which agent is best suited to handle it.

        Choose exactly one of the following agent targets:
        - "job_search": For queries about finding, searching, scanning, or listing jobs.
        - "resume_analyzer": For queries about uploading resumes, checking profile details, or ATS scoring.
        - "career_advisor": For queries about cover letters, interview preparation, or study resources for skill gaps.
        - "orchestrator": If the query is just a greeting, system status query, or doesn't map to any.

        Output only the target name as a single word without any punctuation or formatting.
        """

    def classify_intent(self, query: str) -> str:
        """
        Classifies the user's intent to route to the correct agent.

        Uses fast, free rule-based matching first. Falls back to Gemini classification
        only if the query is ambiguous and the client is initialized.
        """
        query_lower = query.lower()

        # Rule-based fast routing (deterministic checks that consume zero API quota)
        if any(k in query_lower for k in ("resume", "ats", "profile", "skills", "upload", "analyze", "match")):
            return "resume_analyzer"
        if any(k in query_lower for k in ("search", "find", "jobs", "listings", "scan", "fetch", "hunt", "discover")):
            return "job_search"
        if any(k in query_lower for k in ("cover letter", "interview", "prep", "roadmap", "resources", "study", "gaps", "coaching")):
            return "career_advisor"

        # Ambiguous query routing fallback using Gemini
        if not self.client:
            return "orchestrator"

        try:
            prompt = f"User Request: '{query}'\nClassify which agent should handle this."
            response = self.client.models.generate_content(
                model=get_gemini_model(),
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.system_instruction,
                    temperature=0.0
                )
            )
            target = response.text.strip().lower()
            if target in ("job_search", "resume_analyzer", "career_advisor"):
                return target
            return "orchestrator"
        except Exception as e:
            logger.warning("Error classifying intent with Gemini: %s. Falling back to local route.", e)
            return "orchestrator"

    def run(self, user_prompt: str, filters: Optional[SearchFilters] = None) -> str:
        """Routes user_prompt to the classified agent and returns their response."""
        target = self.classify_intent(user_prompt)
        logger.info("Orchestrator: Routing query '%s' to agent: [%s]", user_prompt, target)

        if target == "job_search":
            return self.job_search_agent.run(user_prompt, filters=filters)
        elif target == "resume_analyzer":
            return self.resume_analyzer_agent.run(user_prompt)
        elif target == "career_advisor":
            return self.career_advisor_agent.run(user_prompt)
        else:
            # Handle greetings or general status prompts locally (no LLM)
            return """
👋 Welcome to **Career Navigator — Your AI Placement Coordinator**!

I am the coordinator agent, ready to help automate your placement journey. 

Here is what you can ask me to do:
1. **Job Hunter**: Set filters and search Indian job boards (Adzuna/Naukri, Jooble, LinkedIn/Indeed). Mark jobs as **Saved** to keep them after refresh.
2. **📋 Resume Tailor**: Parse your resume, view candidate profiles, and calculate ATS compatibility scores for any job.
3. **🎯 Career Coaching**: Generate customized cover letters, interview preparation roadmaps, and target learning paths.

*Tip: Add your Gemini API key in Settings to activate full AI assistance for Cover Letters, Resume Analysis, and Coaching!*
"""
