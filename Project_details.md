# Career Navigator

An AI-powered Placement & Job Discovery Assistant that helps students discover relevant jobs, analyze resumes, prepare applications, and generate personalized interview resources using Google's Gemini API.
This project was submitted to the Google competition on Kaggle, "AI Agents: Intensive Vibe Coding Capstone Project" https://www.kaggle.com/competitions/vibecoding-agents-capstone-project/writeups/new-writeup-1783058573642
---

## Overview

Career Navigator is an intelligent placement assistant designed to simplify the job search process for students and early-career professionals.

Instead of manually browsing multiple job portals and preparing separately for every application, Career Navigator combines job discovery, resume analysis, ATS scoring, interview preparation, cover letter generation, and learning recommendations into one application.

The system stores discovered jobs locally, avoids duplicate records, and provides personalized career assistance using Google's Gemini models.

---

## Features

### Job Discovery

Search jobs using customizable filters including:

- Target roles
- Preferred locations
- Skills
- Work mode
- Employment type
- Experience level
- Maximum posting age
- Preferred companies

Jobs are collected from multiple public sources.

Supported integrations:

- Adzuna API
- Jooble API
- RapidAPI (LinkedIn & Indeed)

Every discovered job contains:

- Job title
- Company
- Location
- Description
- Source
- Apply link
- Posting date
- Relevance score
- Current application status

---

### Local Job Database

All discovered jobs are stored in a local SQLite database.

Features include:

- Duplicate prevention
- Status tracking
- Saved jobs
- Applied jobs
- Shortlisted jobs
- Interview tracking

The dashboard automatically summarizes stored opportunities.

---

### Resume Analytics

Upload a PDF or DOCX resume.

The system extracts:

- Technical skills
- Programming languages
- Bioinformatics tools
- Domain expertise
- Education
- Experience

Personal information is processed locally and hidden from the interface to improve privacy.

---

### ATS Score

Compare your resume against any job in the database.

The analysis includes:

- ATS compatibility score
- Matching strengths
- Missing keywords
- Skill gaps
- Resume improvement suggestions

---

### Cover Letter Generator

Generate personalized cover letters based on:

- Selected job
- Company
- Resume profile
- Skills
- Experience

The generated content can be downloaded for further editing.

---

### Interview Preparation

Generate customized interview preparation guides for each selected job.

The preparation includes:

- Company overview
- Technical questions
- HR questions
- Suggested answers
- Preparation roadmap
- Important concepts to revise

---

### Skill Gap Learning Resources

Analyze missing skills and recommend learning resources.

Recommendations include:

- Official documentation
- GitHub repositories
- Free courses
- YouTube tutorials
- Practice exercises
- Domain-specific study material

---

### Placement Dashboard

The dashboard provides a quick overview of:

- Total jobs discovered
- Shortlisted jobs
- Applied jobs
- Interviews
- Recent openings
- Current application progress

---

### Appearance

Supports multiple application themes for improved user experience.

---

## Technology Stack

### Frontend

- Streamlit

### Backend

- Python

### AI

- Google Gemini 2.5 Flash

### Database

- SQLite

### Resume Processing

- PDF parsing
- DOCX parsing

### APIs

- Adzuna API
- Jooble API
- RapidAPI (LinkedIn & Indeed)

### Other Libraries

- Requests
- Pandas
- BeautifulSoup
- SQLAlchemy
- python-docx
- pdfplumber

---

## Project Structure

```
career-navigator/

│
├── agents/
├── config/
├── core/
├── data/
├── database/
├── logs/
├── mcp_server/
├── models/
├── tools/
├── ui/
│
├── app.py
├── requirements.txt
├── verify_job_search.py
├── test_apis.py
└── README.md
```

---

## Workflow

```
User

↓

Search Jobs

↓

Adzuna
Jooble
RapidAPI

↓

Job Processing

↓

Duplicate Detection

↓

SQLite Database

↓

Dashboard

↓

Resume Analysis

↓

ATS Scoring

↓

Gemini

↓

Career Coaching

↓

Interview Guide
Cover Letter
Learning Resources
```

---

## Security

The project follows basic security practices.

- API keys are stored using environment variables.
- Secrets are not committed to GitHub.
- Local SQLite database stores application data.
- Resume information remains on the user's device.
- Sensitive configuration files are excluded using `.gitignore`.

---

## Installation

Clone the repository

```bash
git clone <repository-url>
```

Create a virtual environment

```bash
python -m venv venv
```

Activate environment

Windows

```bash
venv\Scripts\activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

Create a `.env` file

```
GEMINI_API_KEY=your_key

ADZUNA_APP_ID=your_id
ADZUNA_APP_KEY=your_key

JOOBLE_API_KEY=your_key

RAPIDAPI_KEY=your_key
RAPIDAPI_HOST=your_host
```

Run the application

```bash
streamlit run app.py
```

---

## Current Limitations

- Availability of LinkedIn and Indeed jobs depends on the RapidAPI provider.
- Some APIs may have request limits.
- Results depend on publicly accessible job postings.
- Duplicate detection relies on title, company, and location similarity.

---

## Future Improvements

- Additional job sources
- Automatic application tracking
- Email notifications
- Calendar integration
- Recruiter contact management
- Interview scheduling
- Resume version management
- Application analytics

---

## License

This project is intended for educational and portfolio purposes.
