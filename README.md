# 🧬 Career Navigator Agent

An AI-powered Placement Assistant designed to help students and early-career professionals discover relevant job opportunities, analyze resumes, improve ATS compatibility, and prepare for interviews from a single application.

Career Navigator combines intelligent job discovery with AI-assisted career guidance to simplify the placement process while keeping user data local and secure.

- This project was created as a submission for the Google AI Agents Intensive: Vibe Coding Capstone Project on Kaggle.
https://www.kaggle.com/competitions/vibecoding-agents-capstone-project/writeups/new-writeup-1783058573642
---

## Features

- 🔍 Search jobs using multiple job providers
- 📂 Store discovered jobs in a local SQLite database
- 📄 Resume parsing and ATS score analysis
- 📝 AI-generated cover letters
- 🎯 Personalized interview preparation
- 📚 Skill-gap analysis with learning resources
- 📊 Placement dashboard for managing opportunities
- 🤖 Google Gemini-powered career assistance
- 🔗 MCP-based tool integration

---

## Technology Stack

### Frontend
- Streamlit

### Backend
- Python

### AI
- Google Gemini

### Database
- SQLite

### APIs

- Adzuna API
- Jooble API
- RapidAPI (LinkedIn & Indeed endpoints)

### Frameworks & Tools

- Google Agent Development Kit (ADK)
- Model Context Protocol (MCP)
- pdfplumber
- python-docx
- pandas
- requests

---

## Project Structure

```
career-navigator/

├── adk_career_navigator/
├── agents/
├── config/
├── core/
├── database/
├── mcp_server/
├── models/
├── tools/
├── ui/

├── app.py
├── setup_project.py
├── requirements.txt
└── README.md
```

---

## Installation

Clone the repository

```bash
git clone https://github.com/<your-username>/Career-Navigator.git
cd Career-Navigator
```

Create a virtual environment

```bash
python -m venv venv
```

Activate the environment

Windows

```bash
venv\Scripts\activate
```

Linux / macOS

```bash
source venv/bin/activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

Initialize the database

```bash
python setup_project.py
```

Run the application

```bash
streamlit run app.py
```

## Configuration

Create a `.env` file in the project root and add the required API credentials.
Generate Gemini API key : https://aistudio.google.com/app/api-keys
Generate Adzuna API key : https://developer.adzuna.com/
Generate Jooble API key : https://jooble.org/api/about
Generate Rapid API key : https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch

Example:

```env
GEMINI_API_KEY=
ADZUNA_APP_ID=
ADZUNA_API_KEY=
JOOBLE_API_KEY=
RAPIDAPI_KEY=
RAPIDAPI_HOST=
```

---

## Architecture

```mermaid
flowchart TB
    User([User]) --> Streamlit[Streamlit Application]

    subgraph ExperienceLayer[Application Experience]
        Streamlit
        Dashboard[Placement Dashboard]
        Streamlit --> Dashboard
    end

    subgraph AgentLayer[Agent and Routing Layer]
        Streamlit --> Orchestrator[Placement Coordinator\nOrchestrator Agent]
        Orchestrator --> JobAgent[Job Discovery Agent]
        Orchestrator --> ResumeAgent[Resume Analysis Agent]
        Orchestrator --> CareerAgent[Career Advisor Agent]
    end

    subgraph ProcessingLayer[Deterministic Processing]
        JobAgent --> SearchEngine[Search Engine]
        SearchEngine --> Filters[Filters and Relevance Scoring]
        Filters --> Deduplication[Duplicate Detection]

        ResumeAgent --> ResumeTools[PDF and DOCX Parsing]
        ResumeTools --> ATS[ATS and Skill Analysis]
    end

    subgraph ProviderLayer[Job Data Providers]
        Adzuna[Adzuna API]
        Jooble[Jooble API]
        JSearch[RapidAPI JSearch\nLinkedIn and Indeed]
    end

    Adzuna --> SearchEngine
    Jooble --> SearchEngine
    JSearch --> SearchEngine

    subgraph DataLayer[Local Data and Storage]
        Deduplication --> SQLite[(SQLite Database)]
        ResumeTools --> SQLite
        SQLite --> Dashboard
    end

    subgraph AIResources[AI and Tool Integration]
        Gemini[Google Gemini]
        CareerAgent --> Gemini
        ResumeAgent --> Gemini
        JobAgent --> Gemini

        MCP[FastMCP Job Server]
        MCP --> SearchTools[Job Search Tools]
        SearchTools --> SearchEngine
        MCP --> DBTools[Database Tools]
        DBTools --> SQLite

        ADK[Google ADK Root Agent]
        ADK --> ADKSubAgents[ADK Job, Resume, and Career Sub-Agents]
        ADKSubAgents -. reuse implementation .-> JobAgent
        ADKSubAgents -. reuse implementation .-> ResumeAgent
        ADKSubAgents -. reuse implementation .-> CareerAgent
    end

    Gemini --> CareerAgent
    Gemini --> ResumeAgent
    Gemini --> JobAgent
```

Career Navigator separates deterministic processing (job discovery, filtering, deduplication, database management, and resume parsing) from AI-powered reasoning (ATS feedback, interview preparation, cover-letter generation, and career guidance). This keeps routine work local and sends only relevant context to Gemini.

---

## Security

- API keys are stored using environment variables.
- Sensitive configuration files are excluded from version control.
- User data is stored locally using SQLite.
- No API keys or passwords are included in this repository.

---

## Current Capabilities

- Job discovery from multiple providers
- Resume parsing
- ATS score analysis
- AI-assisted career guidance
- Cover letter generation
- Interview preparation
- Skill-gap analysis
- Local job management

---

## Future Improvements

- Additional job providers
- Application tracking
- Email notifications
- Calendar integration
- Resume version management
- Personalized recommendations

---

## Disclaimer

This project was developed as an educational and portfolio project to demonstrate AI agent workflows, job discovery, resume analysis, and career assistance. Job availability depends on external providers and their APIs.
