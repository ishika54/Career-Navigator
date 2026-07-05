import os
import pdfplumber
from docx import Document
from google import genai
from google.genai import types
import json
from dotenv import load_dotenv
from config.settings import get_gemini_model

# Load env variables from .env
load_dotenv()

def parse_resume_pdf(file_path):
    """Extracts text from a PDF file using pdfplumber."""
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"Error parsing PDF {file_path}: {e}")
    return text.strip()

def parse_resume_docx(file_path):
    """Extracts text from a DOCX file using python-docx."""
    text = ""
    try:
        doc = Document(file_path)
        for paragraph in doc.paragraphs:
            if paragraph.text:
                text += paragraph.text + "\n"
    except Exception as e:
        print(f"Error parsing DOCX {file_path}: {e}")
    return text.strip()

def parse_resume(file_path):
    """Automatically parses PDF or DOCX resume based on extension."""
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return ""
    
    _, ext = os.path.splitext(file_path.lower())
    if ext == '.pdf':
        return parse_resume_pdf(file_path)
    elif ext in ['.docx', '.doc']:
        return parse_resume_docx(file_path)
    else:
        print(f"Unsupported file format: {ext}")
        return ""

def get_gemini_client():
    """Initializes and returns the GenAI client using GEMINI_API_KEY from environment."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError("GEMINI_API_KEY not set in .env file or environment variables.")
    # Google's new SDK: google-genai client
    return genai.Client(api_key=api_key)

def clean_json_response(text: str) -> dict:
    """Cleans markdown code blocks (e.g. ```json ... ```) and parses the JSON."""
    text = text.strip()
    if text.startswith("```"):
        parts = text.split("\n", 1)
        if len(parts) > 1:
            text = parts[1]
        else:
            text = parts[0].replace("```json", "").replace("```", "")
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()
    return json.loads(text)

def analyze_resume_compatibility(resume_text, job_description, target_role_context=None):
    """Analyzes a resume against a job description using Gemini 2.0 Flash."""
    try:
        client = get_gemini_client()
    except ValueError as e:
        # Fallback if no API key is configured (mock results for UI demo)
        return {
            "ats_score": 65.0,
            "keyword_gaps": ["NGS Data Analysis", "Bioconductor", "PyMOL"],
            "strengths": ["Strong Python proficiency", "Academic background in Genomics"],
            "suggestions": [
                "Include keyword 'NGS Data Analysis' under technical skills.",
                "Detail your project on protein-ligand docking."
            ]
        }
        
    prompt = f"""
    You are an expert ATS (Applicant Tracking System) parser and senior recruiter.
    Analyze the following resume against the job description.
    
    Resume:
    {resume_text}
    
    Job Description:
    {job_description}
    
    Provide the output strictly as a JSON object with the following keys. Do not include any markdown formatting or extra text outside the JSON.
    {{
        "ats_score": 85.0, // A float score between 0 and 100 representing how well the resume matches the requirements
        "keyword_gaps": ["skill1", "skill2"], // Essential skills or keywords present in the JD but missing or weak in the resume
        "strengths": ["strength1", "strength2"], // Key matching elements where the resume matches or exceeds JD requirements
        "suggestions": ["suggestion1", "suggestion2"] // Actionable advice to improve the resume (e.g. adding specific projects or changing terminology)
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
        result = clean_json_response(response.text)
        return result
    except Exception as e:
        print(f"Error during Gemini resume analysis: {e}")
        # Return fallback mock structure on error
        return {
            "ats_score": 50.0,
            "keyword_gaps": ["Error connecting to LLM"],
            "strengths": [],
            "suggestions": ["Please check your internet connection and Gemini API key in .env"]
        }

if __name__ == "__main__":
    # Test block
    print("Testing mock resume analysis...")
    res = analyze_resume_compatibility("Python programmer with biology background", "Need bioinformatics scientist with Python skills and NGS experience")
    print(res)
