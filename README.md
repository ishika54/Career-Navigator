# 🧬 Career Navigator Agent

A privacy-first, multi-agent AI assistant designed for bioinformatics, genomics, and structural biology job seekers in India. Built with **Google ADK**, **Gemini 2.0 Flash**, **Model Context Protocol (MCP)**, and **Streamlit**.

---

## 🚀 Getting Started

### 1. Prerequisites
Make sure you have **Python 3.11+** installed.

### 2. Set Up the Project
Open a command prompt (cmd/PowerShell) and navigate to `D:\career-navigator`:

```bash
# Move to the project folder
d:
cd D:\career-navigator

# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows (cmd):
venv\Scripts\activate
# On Windows (PowerShell):
.\venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Initialize the Database
Run the setup script to initialize the local SQLite database:
```bash
python setup_project.py
```

### 4. Run the Streamlit Dashboard
```bash
streamlit run app.py
```

---

## 🔑 Configuration
Once the dashboard opens, go to the **⚙️ Settings** tab and paste your **Google Gemini API Key** (get one free from [Google AI Studio](https://ai.google.dev/)). The key will be saved locally in your `.env` file.

---

## 🤖 System Architecture

- **Orchestrator Agent (`agents/orchestrator.py`)**: Central placement coordinator that routes requests.
- **Job Search Agent (`agents/job_search_agent.py`)**: Monitore job boards (RemoteOK, Greenhouse, Lever, etc.) for bioinformatics roles.
- **Resume Analyzer Agent (`agents/resume_analyzer_agent.py`)**: Extracts profiles, parses PDF/DOCX resumes, and calculates ATS matching scores.
- **Career Advisor Agent (`agents/career_advisor_agent.py`)**: Drafts tailored cover letters, builds interview preparation packs, and links study resources for skill gaps.
- **MCP Server (`mcp_server/job_search_server.py`)**: Standardized Model Context Protocol server exposing job tools.
