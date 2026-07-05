import os
from google import genai
from google.genai import types
from dotenv import load_dotenv
import json
from tools.resume_tools import parse_resume, analyze_resume_compatibility
from database.db_manager import save_user_profile, get_user_profile, get_job_by_id, save_resume_analysis, get_resume_analysis
from config.settings import get_gemini_model

load_dotenv()

class ResumeAnalyzerAgent:
    """Agent responsible for resume parsing, user profiling, and ATS score analysis."""
    
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.client = None
        if self.api_key and self.api_key != "your_gemini_api_key_here":
            self.client = genai.Client(api_key=self.api_key)
            
        self.system_instruction = """
        You are the Resume Intelligence Agent of the Career Navigator application.
        Your goal is to parse resumes, build user profiles, and provide detailed ATS compatibility reports.
        
        When analyzing a resume:
        1. Point out direct matches between the resume and the job description.
        2. Identify keyword gaps (essential skills in the JD that are missing from the resume).
        3. Give realistic, constructive advice to align the resume with the target job.
        
        Always remain constructive, technical, and precise.
        """
        
    def process_and_save_profile(self, file_path, name="User"):
        """Extracts text from a resume file and saves user profile to database using LLM extraction."""
        resume_text = parse_resume(file_path)
        if not resume_text:
            return "Failed to parse resume text. Please ensure it is a valid PDF or DOCX file."
            
        # Parse profile elements using LLM
        if not self.client:
            # Fallback mock profile
            save_user_profile(
                name=name,
                email="user@example.com",
                skills=["Python", "Bioinformatics", "Data Analysis", "Genomics"],
                experience_years=2,
                target_roles=["Bioinformatics Analyst", "Genomics Scientist"],
                target_locations=["Bangalore", "Remote"],
                resume_path=file_path
            )
            return "Resume text parsed. Loaded mock profile (please set GEMINI_API_KEY for dynamic profile extraction)."
            
        prompt = f"""
        Extract the structured details from the following resume text.
        Resume Text:
        {resume_text}
        
        Output strictly as a JSON object with the following keys. Do not include any markdown styling or extra text.
        {{
            "name": "User Full Name",
            "email": "email address",
            "skills": ["skill1", "skill2"], // technical skills, programming languages, biology domains
            "experience_years": 3, // integer representing years of experience (use 0 if fresher)
            "target_roles": ["Role 1", "Role 2"], // potential roles user is targeting based on experience
            "target_locations": ["Location 1", "Location 2"] // preferred locations mentioned or inferred
        }}
        """
        
        try:
            response = self.client.models.generate_content(
                model=get_gemini_model(),
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )
            data = json.loads(response.text)
            save_user_profile(
                name=data.get('name', name),
                email=data.get('email', ''),
                skills=data.get('skills', []),
                experience_years=data.get('experience_years', 0),
                target_roles=data.get('target_roles', []),
                target_locations=data.get('target_locations', []),
                resume_path=file_path
            )
            return f"Successfully parsed and loaded profile for **{data.get('name', name)}**."
        except Exception as e:
            print(f"Error extracting profile: {e}")
            # Save minimal fallback
            save_user_profile(name, "", ["Bioinformatics"], 0, [], [], file_path)
            return f"Parsed resume. Extracted basic profile due to processing error: {e}"

    def analyze_job_match(self, job_id):
        """Analyzes the stored user resume against a specific job in the database."""
        profile = get_user_profile()
        if not profile or not profile.get('resume_path'):
            return "Please upload your resume first before performing job matching."
            
        job = get_job_by_id(job_id)
        if not job:
            return f"Job with ID {job_id} not found."
            
        resume_text = parse_resume(profile['resume_path'])
        if not resume_text:
            return "Error: Could not read your resume file."
            
        print(f"Analyzing resume against Job: {job['title']} at {job['company']}...")
        analysis = analyze_resume_compatibility(resume_text, job['description'], profile.get('target_roles'))
        
        # Save analysis to database
        save_resume_analysis(
            job_id=job_id,
            ats_score=analysis.get('ats_score', 0.0),
            keyword_gaps=analysis.get('keyword_gaps', []),
            strengths=analysis.get('strengths', []),
            suggestions=analysis.get('suggestions', [])
        )
        
        return analysis

    def run(self, user_prompt):
        """Processes user request regarding resume analysis."""
        user_prompt_lower = user_prompt.lower()
        
        if "profile" in user_prompt_lower or "my skills" in user_prompt_lower:
            profile = get_user_profile()
            if not profile:
                return "You haven't uploaded a resume or created a profile yet. Please upload your resume first."
            
            res = f"### Profile Summary: **{profile['name']}**\n"
            res += f"- **Email**: {profile['email']}\n"
            res += f"- **Experience**: {profile['experience_years']} years\n"
            res += f"- **Skills**: {', '.join(profile['skills'])}\n"
            res += f"- **Target Roles**: {', '.join(profile['target_roles'])}\n"
            res += f"- **Resume File**: {os.path.basename(profile['resume_path'])}\n"
            return res
            
        elif "analyze" in user_prompt_lower or "ats" in user_prompt_lower or "match" in user_prompt_lower:
            # Check if user specified a job ID in prompt
            words = user_prompt.split()
            job_id = None
            for w in words:
                if w.isdigit():
                    job_id = int(w)
                    break
                    
            if not job_id:
                return "Please specify the Job ID you want to analyze (e.g. 'analyze job 3')."
                
            analysis = self.analyze_job_match(job_id)
            if isinstance(analysis, str):
                return analysis
                
            res = f"### ATS Analysis for Job ID {job_id}\n"
            res += f"🎯 **ATS Score**: {analysis.get('ats_score')}/100\n\n"
            
            res += "✅ **Strengths**:\n"
            for s in analysis.get('strengths', []):
                res += f"- {s}\n"
                
            res += "\n❌ **Keyword Gaps**:\n"
            for g in analysis.get('keyword_gaps', []):
                res += f"- `{g}`\n"
                
            res += "\n💡 **Suggestions for Improvement**:\n"
            for sug in analysis.get('suggestions', []):
                res += f"- {sug}\n"
                
            return res
        else:
            if not self.client:
                return "Resume Analyzer Agent is active. Please upload your resume or ask me to 'analyze job <id>'."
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
    agent = ResumeAnalyzerAgent()
    # Test profile query
    print(agent.run("show my profile"))
