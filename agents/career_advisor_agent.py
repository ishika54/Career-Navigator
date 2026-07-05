import os
from google import genai
from google.genai import types
from dotenv import load_dotenv
from tools.career_tools import generate_cover_letter, generate_interview_prep, generate_skill_gap_resources
from database.db_manager import get_user_profile, get_job_by_id, get_resume_analysis
from config.settings import get_gemini_model

load_dotenv()

class CareerAdvisorAgent:
    """Agent responsible for cover letter drafting, interview prep guidance, and skill gap resources."""
    
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.client = None
        if self.api_key and self.api_key != "your_gemini_api_key_here":
            self.client = genai.Client(api_key=self.api_key)
            
        self.system_instruction = """
        You are the Career Advisor Agent of the Career Navigator application.
        Your goal is to prepare bioinformatics candidates for interviews, draft cover letters, and provide resources for skill gaps.
        
        When generating interview questions, ensure they cover:
        - Technical bioinformatics topics (NGS, databases, alignment, structural biology)
        - HR and behavioral topics
        - Project discussions
        
        Provide highly customized recommendations based on both the job description and the candidate's profile.
        """
        
    def run_cover_letter(self, job_id):
        """Generates cover letter for a specific job."""
        profile = get_user_profile()
        if not profile:
            return "Please create a user profile by uploading a resume first."
            
        job = get_job_by_id(job_id)
        if not job:
            return f"Job with ID {job_id} not found."
            
        return generate_cover_letter(profile, job)
        
    def run_interview_prep(self, job_id):
        """Generates interview preparation guide."""
        profile = get_user_profile()
        job = get_job_by_id(job_id)
        if not job:
            return f"Job with ID {job_id} not found."
            
        prep = generate_interview_prep(job, profile)
        
        res = f"### Interview Prep Pack: **{job['title']}** at **{job['company']}**\n\n"
        res += f"🌐 **Company Overview**:\n{prep.get('company_overview')}\n\n"
        
        res += "🧬 **Technical Questions**:\n"
        for i, q in enumerate(prep.get('technical_questions', [])):
            res += f"{i+1}. **Q**: {q.get('question')}\n   * **Answer Guide**: {q.get('answer_guide')}\n\n"
            
        res += "🤝 **HR & Behavioral Questions**:\n"
        for i, q in enumerate(prep.get('hr_questions', [])):
            res += f"{i+1}. **Q**: {q.get('question')}\n   * **Answer Guide**: {q.get('answer_guide')}\n\n"
            
        res += "🗺️ **Preparation Roadmap**:\n"
        for step in prep.get('roadmap', []):
            res += f"- [ ] {step}\n"
            
        return res

    def run_skill_gap_resources(self, job_id):
        """Fetches resources for missing skills from the last resume analysis."""
        analysis = get_resume_analysis(job_id)
        if not analysis or not analysis.get('keyword_gaps'):
            return "No keyword gaps found for this job. Please run a Resume Analysis first!"
            
        gaps = analysis['keyword_gaps']
        resources = generate_skill_gap_resources(gaps)
        
        res = f"### Skill Gap Learning Resources\n"
        res += "Based on your missing skills, here are free study resources:\n\n"
        
        for skill, info in resources.items():
            res += f"#### 🧬 {skill}\n"
            res += f"- **Docs**: {info.get('documentation')}\n"
            
            res += f"- **Free Courses**:\n"
            for c in info.get('free_courses', []):
                res += f"  - {c}\n"
                
            res += f"- **GitHub Repos**:\n"
            for repo in info.get('github_repos', []):
                res += f"  - [{repo.split('/')[-1]}]({repo})\n"
                
            res += f"- **Practice Question / Exercise**:\n"
            for q in info.get('practice_questions', []):
                res += f"  - *{q}*\n"
            res += "\n"
            
        return res

    def run(self, user_prompt):
        """Routes prompt inside the agent."""
        user_prompt_lower = user_prompt.lower()
        
        # Check for job ID
        words = user_prompt.split()
        job_id = None
        for w in words:
            if w.isdigit():
                job_id = int(w)
                break
                
        if "cover letter" in user_prompt_lower:
            if not job_id:
                return "Please specify the Job ID for the cover letter (e.g. 'cover letter for job 2')."
            return self.run_cover_letter(job_id)
            
        elif "prep" in user_prompt_lower or "interview" in user_prompt_lower:
            if not job_id:
                return "Please specify the Job ID for interview prep (e.g. 'interview prep for job 5')."
            return self.run_interview_prep(job_id)
            
        elif "resource" in user_prompt_lower or "skill gap" in user_prompt_lower or "gap" in user_prompt_lower:
            if not job_id:
                return "Please specify the Job ID for skill gap resources (e.g. 'skill gaps for job 3')."
            return self.run_skill_gap_resources(job_id)
            
        else:
            if not self.client:
                return "Career Advisor Agent active. Ask me to generate 'cover letter', 'interview prep', or 'skill gaps' for a job ID."
            try:
                response = self.client.models.generate_content(
                    model=get_gemini_model(),
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=self.system_instruction
                    )
                )
                return response.text
            except Exception as e:
                return f"Error: {e}"

if __name__ == "__main__":
    agent = CareerAdvisorAgent()
    print(agent.run("interview prep for job 1"))
