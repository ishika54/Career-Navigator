import os
import sys
from datetime import datetime
import streamlit as st
import pandas as pd
from dotenv import load_dotenv

# Resolve project directories and ensure packages are importable
sys.path.append(os.path.dirname(__file__))

# Import settings and logging configuration
from config.settings import (
    get_db_path,
    get_schema_path,
    get_resume_dir,
    get_gemini_model,
    is_adzuna_configured,
    is_jooble_configured,
    is_jsearch_configured,
)
from config.logging_config import setup_logging

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

# Set page configuration with a modern look
st.set_page_config(
    page_title="Career Navigator",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize logging on startup
setup_logging()

import logging
logger = logging.getLogger("app")

# Database and Orchestrator imports
from database.db_manager import (
    init_db,
    clear_transient_jobs,
    get_user_profile,
    save_user_profile,
    get_jobs,
    get_job_by_id,
    update_job_status,
    save_application,
    get_application,
    get_resume_analysis,
    update_all_jobs_relevance,
)
from agents.orchestrator import OrchestratorAgent
from models.job import SearchFilters
from ui.themes import THEME_OPTIONS, get_theme_css

# Initialize session state on first load (jobs are now persisted across refreshes)
if "app_bootstrapped" not in st.session_state:
    st.session_state.app_bootstrapped = True
    st.session_state.pop("job_search_response", None)

# Ensure database is initialized using portable paths
db_path = get_db_path()
schema_path = get_schema_path()
init_db(db_path)

# Initialize Orchestrator Agent in session state
if "orchestrator" not in st.session_state:
    st.session_state.orchestrator = OrchestratorAgent()

# Navigation Sidebar
with st.sidebar:
    st.markdown('<div class="brand-header">Career Navigator</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-subtitle">Intelligent Placement & Job Discovery Engine</div>', unsafe_allow_html=True)
    st.markdown("---")
    
    # Emoji-free clean navigation radio
    page = st.radio("Navigate", ["Dashboard", "Job Hunter", "Resume Tailor", "Career Coaching", "Settings"])
    
    theme = "Midnight Indigo"
    st.markdown("---")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here" or api_key == "":
        st.markdown('<div class="status-pill status-error">Gemini API Inactive</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-pill status-success">Gemini API Active</div>', unsafe_allow_html=True)
        
    if is_adzuna_configured():
        st.markdown('<div class="status-pill status-success">Adzuna / Naukri Active</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-pill status-info">Adzuna Inactive</div>', unsafe_allow_html=True)

    if is_jooble_configured():
        st.markdown('<div class="status-pill status-success">Jooble Active</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-pill status-info">Jooble Inactive</div>', unsafe_allow_html=True)

    if is_jsearch_configured():
        st.markdown('<div class="status-pill status-success">LinkedIn / Indeed Active</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-pill status-info">LinkedIn / Indeed Inactive</div>', unsafe_allow_html=True)

st.markdown(f"<style>{get_theme_css(theme)}</style>", unsafe_allow_html=True)

# Helper function to save API settings
def save_settings(
    key: str,
    model: str,
    adzuna_id: str,
    adzuna_key: str,
    jooble_key: str = "",
    rapidapi_key: str = "",
    rapidapi_host: str = "jsearch.p.rapidapi.com",
    rapidapi_path: str = "/search",
):
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    lines = []
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
    updates = {
        "GEMINI_API_KEY": key,
        "GEMINI_MODEL": model,
        "ADZUNA_APP_ID": adzuna_id,
        "ADZUNA_API_KEY": adzuna_key,
        "JOOBLE_API_KEY": jooble_key,
        "RAPIDAPI_KEY": rapidapi_key,
        "RAPIDAPI_HOST": rapidapi_host,
        "RAPIDAPI_SEARCH_PATH": rapidapi_path,
    }
    
    written = set()
    new_lines = []
    
    for line in lines:
        matched = False
        for k in updates:
            if line.startswith(f"{k}="):
                new_lines.append(f"{k}={updates[k]}\n")
                written.add(k)
                matched = True
                break
        if not matched:
            new_lines.append(line)
            
    for k, v in updates.items():
        if k not in written:
            new_lines.append(f"{k}={v}\n")
            
    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)
        
    for k, v in updates.items():
        os.environ[k] = v
        
    st.session_state.orchestrator = OrchestratorAgent()

# Helper function to check if a job is in India or Remote
def is_india_or_remote(job_location: str) -> bool:
    if not job_location:
        return True  # Fall open if unspecified
    loc = job_location.lower()
    return any(k in loc for k in (
        "india", "in", "bangalore", "mumbai", "hyderabad", "pune", "delhi", "chennai", 
        "remote", "worldwide", "anywhere", "telecommute"
    ))

# Helper function to generate clean badge HTML
def get_status_badge(status: str) -> str:
    status_clean = status.lower().strip()
    return f'<span class="badge-{status_clean}">{status_clean}</span>'

def mask_display_name(name: str) -> str:
    if not name:
        return "Profile active"
    parts = name.strip().split()
    if len(parts) == 1:
        return f"{parts[0][0]}***"
    return f"{parts[0]} {parts[-1][0]}."

# PAGE 1: DASHBOARD
if page == "Dashboard":
    st.title("Placement Dashboard")
    st.write("Track saved applications and shortlisted roles. Unsaved search results clear when you refresh the page.")
    
    all_jobs = get_jobs(min_relevance=20.0)
    filtered_jobs = [j for j in all_jobs if is_india_or_remote(j.get("location"))]
    saved_pipeline = [j for j in filtered_jobs if j["status"] in ("saved", "applied", "interview", "offer")]
    display_jobs = saved_pipeline if saved_pipeline else filtered_jobs
    
    total_jobs = len(display_jobs)
    saved_jobs = len([j for j in display_jobs if j['status'] == 'saved'])
    applied_jobs = len([j for j in display_jobs if j['status'] == 'applied'])
    interviews = len([j for j in display_jobs if j['status'] == 'interview'])
    
    # 4 metrics columns
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{total_jobs}</div><div class="metric-label">Jobs Found</div></div>', unsafe_allow_html=True)
    with m2:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{saved_jobs}</div><div class="metric-label">Shortlisted</div></div>', unsafe_allow_html=True)
    with m3:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{applied_jobs}</div><div class="metric-label">Applied</div></div>', unsafe_allow_html=True)
    with m4:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{interviews}</div><div class="metric-label">Interviews</div></div>', unsafe_allow_html=True)
    
    st.markdown("### Recent Action Items")
    
    # Active advice cards based on application tracking (Clean text, no emojis)
    if applied_jobs > 0 and interviews == 0:
        st.markdown(
            '<div class="custom-card"><strong>Follow-up Recommendation</strong>: '
            'Consider following up on your applied jobs if it has been more than a week since submission. '
            'You can review active listings under the <strong>Job Hunter</strong> tab.</div>', 
            unsafe_allow_html=True
        )
    elif interviews > 0:
        st.markdown(
            f'<div class="custom-card"><strong>Active Pipeline</strong>: '
            f'You have {interviews} active interview pipeline(s). '
            f'Generate customized interview guides under the <strong>Career Coaching</strong> tab.</div>', 
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="custom-card"><strong>Get Started</strong>: '
            'Begin by defining search filters in the <strong>Job Hunter</strong> page to scan available roles.</div>', 
            unsafe_allow_html=True
        )

    # Show recent jobs table
    st.markdown("### Recent Openings in your list")
    if not saved_pipeline and filtered_jobs:
        st.caption("Showing current session results. Mark jobs as **Saved** in Job Hunter to keep them here after refresh.")
    if display_jobs:
        df = pd.DataFrame(display_jobs)
        cols = ['title', 'company', 'location', 'relevance_score', 'status', 'source', 'url']
        existing_cols = [c for c in cols if c in df.columns]
        df_display = df[existing_cols].head(10).copy()
        if 'relevance_score' in df_display.columns:
            df_display['relevance_score'] = df_display['relevance_score'].map(
                lambda x: f"{x:.0f}%" if pd.notnull(x) else "—"
            )
        column_config = {}
        if 'url' in df_display.columns:
            column_config['url'] = st.column_config.LinkColumn("Apply", display_text="View job")
        st.dataframe(df_display, use_container_width=True, column_config=column_config, hide_index=True)
    else:
        st.write("No matching jobs in system. Go to the Job Hunter page to query job boards.")

# PAGE 2: JOB HUNTER
elif page == "Job Hunter":
    st.title("Job Discovery")
    st.write(
        "Search **Indian job boards** via Adzuna (Naukri aggregation), Jooble, and optionally "
        "LinkedIn/Indeed through JSearch. Unsaved results are cleared on page refresh — "
        "mark jobs as **Saved** to keep them on your Dashboard."
    )
    
    col_filters, col_results = st.columns([1, 2])
    
    with col_filters:
        st.markdown("### Search Filters")
        
        role_input = st.text_input("Target Roles (comma-separated)", "Bioinformatics, Genomics")
        location_input = st.text_input("Preferred Locations (comma-separated)", "India, Remote")
        keyword_input = st.text_input("Required Skills / Keywords (comma-separated)", "Python, NGS, DNA")
        
        work_mode = st.selectbox("Work Mode", ["any", "remote", "onsite", "hybrid"])
        emp_type = st.selectbox("Employment Type", ["any", "full-time", "part-time", "contract", "internship"])
        exp_level = st.selectbox("Experience Level", ["any", "entry", "mid", "senior"])
        education_req = st.selectbox("Education Requirement", ["any", "bachelors", "masters", "phd"])
        
        days_posted = st.number_input("Maximum Days Since Posted", min_value=0, max_value=365, value=30)
        preferred_cos = st.text_input(
            "Target Companies (comma-separated — only show these employers)",
            "",
            placeholder="MedGenome, Strand, Biocon",
        )
        
        # Combined inputs into SearchFilters dataclass
        filters = SearchFilters(
            roles=[r.strip() for r in role_input.split(",") if r.strip()],
            locations=[l.strip() for l in location_input.split(",") if l.strip()],
            keywords=[k.strip() for k in keyword_input.split(",") if k.strip()],
            work_mode=work_mode,
            employment_type=emp_type,
            experience_level=exp_level,
            education_requirement=education_req,
            date_posted_days=int(days_posted),
            preferred_companies=[c.strip() for c in preferred_cos.split(",") if c.strip()],
        )
        
        # Rescore persisted jobs by relevance whenever filters change
        update_all_jobs_relevance(filters)

        st.markdown("---")
        if st.button("Clear Unsaved Results"):
            clear_transient_jobs()
            st.session_state.pop("job_search_response", None)
            st.success("Unsaved search results removed.")
            st.rerun()

        if st.button("Search Job Boards"):
            with st.spinner("Scouring job boards... (no LLM tokens consumed)"):
                response = st.session_state.orchestrator.run("search jobs", filters=filters)
                st.session_state.job_search_response = response
                st.success("Search complete!")
                
        if "job_search_response" in st.session_state:
            st.markdown("**Agent Summary:**")
            st.info(st.session_state.job_search_response)
            
    with col_results:
        st.markdown("### Job Postings Database")
        
        # Combined filters for database display
        db_status = st.selectbox("Show jobs by status", ["All", "new", "saved", "applied", "interview", "rejected"])
        search_kw = st.text_input("Filter database by keyword/company", "")
        
        # Geographic filter to avoid foreign clutter
        only_india_remote = st.toggle("Filter: Only India or Remote Jobs", value=True)
        
        status_filter = None if db_status == "All" else db_status
        
        # Enforce minimum 20% relevance as requested
        jobs_list = get_jobs(status_filter=status_filter, keyword=search_kw, min_relevance=20.0)
        
        # Local India / Remote filter
        if only_india_remote:
            jobs_list = [j for j in jobs_list if is_india_or_remote(j.get("location"))]
        
        if jobs_list:
            for job in jobs_list:
                score_val = job.get('relevance_score', 0.0)
                score_str = f"Relevance {score_val:.0f}%"
                work_mode_str = f" | {job['work_mode'].upper()}" if job.get('work_mode') else ""
                posted_str = f" | Posted: {job['posted_date']}" if job.get('posted_date') else ""
                
                # HTML structured title for clean header look
                header_title = f"{job['title']} at {job['company']} ({job['location'] or 'Location N/A'})"
                
                with st.expander(header_title):
                    st.markdown(
                        f'<div>'
                        f'<span class="relevance-tag">{score_str}</span> '
                        f'{get_status_badge(job["status"])}'
                        f'</div>', 
                        unsafe_allow_html=True
                    )
                    st.markdown(f"**Source**: {job['source'].upper()}{work_mode_str}{posted_str}")
                    
                    if job.get('salary_range'):
                        st.markdown(f"**Salary Range**: `{job['salary_range']}`")
                        
                    if job.get('skills_required'):
                        st.markdown(f"**Skills Required**: " + ", ".join([f"`{s}`" for s in job['skills_required']]))
                        
                    st.markdown("##### Job Description")
                    st.write(job['description'][:800] + ("..." if len(job['description'] or '') > 800 else ""))
                    
                    st.markdown(f"[Apply / View Details on Job Board]({job['url']})")
                    
                    # Status updater columns
                    col_s1, col_s2 = st.columns(2)
                    with col_s1:
                        new_status = st.selectbox("Update Status", ["new", "saved", "applied", "interview", "rejected"], index=["new", "saved", "applied", "interview", "rejected"].index(job['status']), key=f"status_{job['id']}")
                    with col_s2:
                        if st.button("Update Status", key=f"btn_{job['id']}"):
                            update_job_status(job['id'], new_status)
                            if new_status == 'applied':
                                save_application(job['id'], 'applied', datetime.today().strftime('%Y-%m-%d'))
                            st.success(f"Updated job ID {job['id']} to {new_status}!")
                            st.rerun()
        else:
            st.write("No matching jobs found in local database.")

# PAGE 3: RESUME TAILOR
elif page == "Resume Tailor":
    st.title("Resume Analytics & ATS Scoring")
    st.write("Upload your resume (PDF/DOCX) and compare it against jobs in your database.")
    st.markdown(
        '<div class="privacy-notice">Personal details are hidden on screen for privacy. '
        'Your profile is stored locally on your device only.</div>',
        unsafe_allow_html=True,
    )
    
    profile = get_user_profile()
    if profile:
        st.success(f"Profile loaded — {mask_display_name(profile.get('name', ''))}")
        with st.expander("View extracted skills (local only)", expanded=False):
            st.write(", ".join(profile.get("skills", [])))
    else:
        st.warning("No profile loaded. Upload a resume to create one.")
        
    uploaded_file = st.file_uploader("Upload Resume (PDF or DOCX)", type=["pdf", "docx"])
    
    if uploaded_file is not None:
        resume_dir = get_resume_dir()
        file_path = resume_dir / uploaded_file.name
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
            
        if st.button("Parse Resume & Extract Profile"):
            with st.spinner("Resume analyzer is parsing text and extracting skills..."):
                response = st.session_state.orchestrator.resume_analyzer_agent.process_and_save_profile(str(file_path), uploaded_file.name)
                st.success(response)
                st.rerun()
                
    st.markdown("---")
    st.markdown("### Run Job Match & ATS Score")
    
    # Enforce minimum 20% relevance on match candidates
    jobs = get_jobs(min_relevance=20.0)
    if jobs:
        job_options = {f"{j['title']} at {j['company']} (ID: {j['id']})": j['id'] for j in jobs}
        selected_job_label = st.selectbox("Select Job to match against", list(job_options.keys()))
        selected_job_id = job_options[selected_job_label]
        
        if st.button("Calculate ATS Score & Keyword Gaps"):
            with st.spinner("Comparing resume skills with job requirements..."):
                response = st.session_state.orchestrator.run(f"analyze job {selected_job_id}")
                st.markdown(response)
    else:
        st.write("No jobs available. Please find jobs in Job Hunter first.")

# PAGE 4: CAREER COACHING
elif page == "Career Coaching":
    st.title("Career Coaching & Development")
    st.write("Generate custom Cover Letters, Interview Preparation roadmaps, and find study resources.")
    
    # Enforce minimum 20% relevance on matching target roles
    jobs = get_jobs(min_relevance=20.0)
    if not jobs:
        st.warning("Please discover jobs in the Job Hunter tab first.")
    else:
        job_options = {f"{j['title']} at {j['company']} (ID: {j['id']})": j['id'] for j in jobs}
        selected_job_label = st.selectbox("Select target role", list(job_options.keys()))
        selected_job_id = job_options[selected_job_label]
        
        tab1, tab2, tab3 = st.tabs(["Cover Letter Generator", "Interview Preparation Roadmap", "Skill Gap Resources"])
        
        with tab1:
            if st.button("Draft Cover Letter"):
                with st.spinner("Generating custom cover letter..."):
                    cover_letter = st.session_state.orchestrator.run(f"cover letter for job {selected_job_id}")
                    st.text_area("Cover Letter Output", cover_letter, height=400)
                    st.download_button("Download Cover Letter", cover_letter, file_name="cover_letter.txt")
                    
        with tab2:
            if st.button("Generate Prep Guide"):
                with st.spinner("Creating interview preparation roadmap..."):
                    prep_guide = st.session_state.orchestrator.run(f"interview prep for job {selected_job_id}")
                    st.markdown(prep_guide)
                    
        with tab3:
            if st.button("Recommend Study Resources"):
                with st.spinner("Checking keyword gaps and compiling free links..."):
                    resources = st.session_state.orchestrator.run(f"skill gaps for job {selected_job_id}")
                    st.markdown(resources)

# PAGE 5: SETTINGS
elif page == "Settings":
    st.title("System Settings")
    st.write("Configure your API connections. All credentials are stored locally on your device only.")

    # API Status indicators — no values shown
    st.markdown("### API Connection Status")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here" or api_key == "":
        st.markdown('<div class="status-pill status-error">Gemini API — Not Configured</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-pill status-success">Gemini API — Active</div>', unsafe_allow_html=True)
    if is_adzuna_configured():
        st.markdown('<div class="status-pill status-success">Adzuna / Naukri — Active</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-pill status-info">Adzuna — Not Configured</div>', unsafe_allow_html=True)
    if is_jooble_configured():
        st.markdown('<div class="status-pill status-success">Jooble — Active</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-pill status-info">Jooble — Not Configured</div>', unsafe_allow_html=True)
    if is_jsearch_configured():
        st.markdown('<div class="status-pill status-success">LinkedIn / Indeed (JSearch) — Active</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-pill status-info">LinkedIn / Indeed — Not Configured</div>', unsafe_allow_html=True)

    st.markdown("---")

    # All credential inputs hidden behind a secure expander
    with st.expander("🔒 Edit API Configuration (credentials hidden)", expanded=False):
        st.markdown(
            '<div class="privacy-notice">API keys are stored only in your local <code>.env</code> file '
            'and are never transmitted or displayed in plain text.</div>',
            unsafe_allow_html=True,
        )
        gemini_key_input = st.text_input("Google Gemini API Key", value=os.getenv("GEMINI_API_KEY", ""), type="password", key="s_gemini")

        current_model = get_gemini_model()
        model_options = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash", "gemini-1.5-flash"]
        if current_model not in model_options:
            model_options.insert(0, current_model)
        default_index = model_options.index(current_model)
        model_input = st.selectbox("Gemini Model", model_options, index=default_index, key="s_model")

        st.markdown("##### Adzuna (India / Naukri jobs)")
        st.caption("Free keys from [Adzuna Developer Portal](https://developer.adzuna.com/).")
        adzuna_id_input = st.text_input("Adzuna APP ID", value=os.getenv("ADZUNA_APP_ID", ""), type="password", key="s_adz_id")
        adzuna_key_input = st.text_input("Adzuna API KEY", value=os.getenv("ADZUNA_API_KEY", ""), type="password", key="s_adz_key")

        st.markdown("##### Jooble")
        st.caption("Free key from [Jooble API](https://jooble.org/api/about).")
        jooble_key_input = st.text_input("Jooble API Key", value=os.getenv("JOOBLE_API_KEY", ""), type="password", key="s_jooble")

        st.markdown("##### LinkedIn & Indeed via JSearch (optional)")
        st.caption("RapidAPI key plus the subscribed provider host/path. If JSearch changes endpoints, update the path here.")
        rapidapi_key_input = st.text_input("RapidAPI Key", value=os.getenv("RAPIDAPI_KEY", ""), type="password", key="s_rapid")
        rapidapi_host_input = st.text_input(
            "RapidAPI Host",
            value=os.getenv("RAPIDAPI_HOST", "jsearch.p.rapidapi.com"),
            key="s_rapid_host",
        )
        rapidapi_path_input = st.text_input(
            "RapidAPI Search Path",
            value=os.getenv("RAPIDAPI_SEARCH_PATH", "/search-v5"),
            key="s_rapid_path",
        )

        if st.button("Save Settings", key="save_settings_btn"):
            save_settings(
                gemini_key_input, model_input,
                adzuna_id_input, adzuna_key_input,
                jooble_key_input, rapidapi_key_input,
                rapidapi_host_input, rapidapi_path_input,
            )
            st.success("Settings saved. Job sources reloaded.")
            st.rerun()

    st.markdown("---")
    st.markdown(
        '<div class="privacy-notice">All data, credentials, and job records are stored only on this device. '
        'Nothing is sent to external servers except API calls to configured job boards and Gemini.</div>',
        unsafe_allow_html=True,
    )
