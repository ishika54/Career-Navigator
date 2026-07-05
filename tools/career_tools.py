import os
from google import genai
from google.genai import types
import json
from dotenv import load_dotenv
from tools.resume_tools import get_gemini_client, clean_json_response
from config.settings import get_gemini_model

load_dotenv()

def generate_cover_letter(user_profile, job_data):
    """Generates a tailored cover letter using Gemini 2.0 Flash."""
    try:
        client = get_gemini_client()
    except ValueError:
        # Mock cover letter fallback
        return f"""
Dear Hiring Manager at {job_data.get('company', 'the company')},

I am writing to express my strong interest in the {job_data.get('title', 'Bioinformatics')} position. With a background in bioinformatics, genomics, and my skills including Python and data analysis, I am confident in my ability to contribute to your team.

(Mock Cover Letter - Please set GEMINI_API_KEY in D:\\career-navigator\\.env to generate a tailored letter)

Sincerely,
{user_profile.get('name', 'Job Seeker')}
"""

    prompt = f"""
    You are a professional career advisor and expert writer.
    Draft a personalized, highly tailored cover letter for this job application. Avoid generic, cliché templates. Keep it to about 300 words. Highlight specific alignments between the user's profile and the job description.

    User Profile:
    Name: {user_profile.get('name')}
    Skills: {', '.join(user_profile.get('skills', []))}
    Experience: {user_profile.get('experience_years')} years
    Target Roles: {', '.join(user_profile.get('target_roles', []))}

    Job Details:
    Title: {job_data.get('title')}
    Company: {job_data.get('company')}
    Location: {job_data.get('location')}
    Description: {job_data.get('description')}

    Write a compelling, professional cover letter in standard business format.
    """

    try:
        response = client.models.generate_content(
            model=get_gemini_model(),
            contents=prompt
        )
        return response.text.strip()
    except Exception as e:
        return f"Error generating cover letter: {e}"

def generate_interview_prep(job_data, user_profile=None):
    """Generates structured interview preparation material using Gemini."""
    try:
        client = get_gemini_client()
    except ValueError:
        # Mock preparation roadmap
        return {
            "company_overview": f"A leading biotech organization working in life sciences.",
            "technical_questions": [
                {"question": "Explain your experience with NGS pipeline development.", "answer_guide": "Highlight specific tools like Snakemake, FastQC, or BWA."},
                {"question": "How do you perform protein-ligand docking?", "answer_guide": "Describe using PyMOL, AutoDock Vina, or Schrodinger."}
            ],
            "hr_questions": [
                {"question": "Why do you want to join our company?", "answer_guide": "Connect your passion for genomic medicine to their pipeline."}
            ],
            "roadmap": ["Review alignment algorithms", "Practice Python bioinformatics challenges", "Understand Sanger vs NGS"]
        }

    profile_context = ""
    if user_profile:
        profile_context = f"\nUser Profile:\nSkills: {', '.join(user_profile.get('skills', []))}\nExperience: {user_profile.get('experience_years')} years"

    prompt = f"""
    Create a comprehensive interview preparation guide for the following position.
    {profile_context}

    Job Details:
    Title: {job_data.get('title')}
    Company: {job_data.get('company')}
    Description: {job_data.get('description')}

    Output strictly as a JSON object with the following structure. Do not include markdown formatting outside the JSON block.
    {{
        "company_overview": "Brief summary of company and latest news if known",
        "technical_questions": [
            {{
                "question": "bioinformatics/genomics technical question",
                "answer_guide": "how the user should structure their answer"
            }}
        ],
        "hr_questions": [
            {{
                "question": "common behavioral/HR question for this role",
                "answer_guide": "tip for answering"
            }}
        ],
        "roadmap": ["step 1", "step 2", "step 3"] // Study and preparation checklist/roadmap
    }}
    """

    try:
        response = client.models.generate_content(
            model=get_gemini_model(),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        return clean_json_response(response.text)
    except Exception as e:
        print(f"Error generating interview prep: {e}")
        return {
            "company_overview": "Error loading details.",
            "technical_questions": [],
            "hr_questions": [],
            "roadmap": ["Please check your API key in .env"]
        }

def generate_skill_gap_resources(keyword_gaps):
    """Provides learning resources for a list of missing keywords/skills."""
    if not keyword_gaps:
        return {}
        
    try:
        client = get_gemini_client()
    except ValueError:
        # Mock fallback
        resources = {}
        for gap in keyword_gaps:
            resources[gap] = {
                "documentation": f"Official documentation for {gap}",
                "free_courses": ["Coursera / YouTube tutorials on " + gap],
                "github_repos": ["https://github.com/trending/relevance?q=" + gap],
                "practice_questions": [f"Implement a simple pipeline using {gap}"]
            }
        return resources

    prompt = f"""
    For each of the following missing skills/keywords, recommend high-quality, free learning resources.
    Skills: {', '.join(keyword_gaps)}

    Output strictly as a JSON object where each skill is a key. Do not include markdown formatting outside the JSON block.
    Example output format:
    {{
        "Skill Name": {{
            "documentation": "URL or name of official documentation",
            "free_courses": ["Course 1", "Course 2"], // specific free YouTube, Coursera, or edX courses
            "github_repos": ["GitHub repo link 1", "GitHub repo link 2"], // useful open source repositories for learning/code
            "practice_questions": ["Question/Exercise 1", "Question/Exercise 2"] // simple programming/concept exercise
        }}
    }}
    """

    try:
        response = client.models.generate_content(
            model=get_gemini_model(),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        return clean_json_response(response.text)
    except Exception as e:
        print(f"Error generating skill gap resources: {e}")
        return {}

if __name__ == "__main__":
    print("Testing mock cover letter:")
    print(generate_cover_letter({"name": "Test User", "skills": ["Python"]}, {"company": "Test Biotech", "title": "Analyst"}))
