import streamlit as st
import os
import pandas as pd
from backend.db import (
    init_db,
    migrate_csv_to_db,
    authenticate_user,
    register_user,
    save_match_result,
    save_user_resume,
    get_user_matches
)
from backend.resume_parser import extract_text_from_file
from backend.drive_uploader import upload_to_drive
from backend.matcher import load_jobs, match_resume_to_jobs
from backend.scraper import sync_scraped_jobs_to_db

# Initialize database and populate initial jobs
init_db()
migrate_csv_to_db()

# Set page config for a premium UI
st.set_page_config(page_title="AI Resume Matcher & Screener", page_icon="📄", layout="wide")

# CSS for a modern, premium design
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    /* Sleek gradient page background */
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
        color: #f1f5f9;
    }
    
    /* Glassmorphism containers */
    .glass-card {
        background: rgba(30, 41, 59, 0.45);
        border-radius: 16px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        padding: 24px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.25);
        margin-bottom: 24px;
        backdrop-filter: blur(10px);
    }
    
    .glass-header {
        background: linear-gradient(90deg, #3b82f6 0%, #8b5cf6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
        font-size: 2.5rem;
        margin-bottom: 8px;
    }
    
    /* Badges */
    .badge-container {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 8px;
        margin-bottom: 12px;
    }
    
    .badge-direct {
        display: inline-block;
        background: rgba(16, 185, 129, 0.15);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.3);
        border-radius: 20px;
        padding: 4px 12px;
        font-size: 13px;
        font-weight: 600;
        transition: all 0.2s ease-in-out;
    }
    .badge-direct:hover {
        background: rgba(16, 185, 129, 0.3);
        transform: translateY(-2px);
    }
    
    .badge-semantic {
        display: inline-block;
        background: rgba(59, 130, 246, 0.15);
        color: #60a5fa;
        border: 1px solid rgba(59, 130, 246, 0.3);
        border-radius: 20px;
        padding: 4px 12px;
        font-size: 13px;
        font-weight: 600;
        transition: all 0.2s ease-in-out;
    }
    .badge-semantic:hover {
        background: rgba(59, 130, 246, 0.3);
        transform: translateY(-2px);
    }
    
    .badge-missing {
        display: inline-block;
        background: rgba(239, 68, 68, 0.12);
        color: #f87171;
        border: 1px solid rgba(239, 68, 68, 0.25);
        border-radius: 20px;
        padding: 4px 12px;
        font-size: 13px;
        transition: all 0.2s ease-in-out;
    }
    .badge-missing:hover {
        background: rgba(239, 68, 68, 0.25);
        transform: translateY(-2px);
    }
    
    .history-card {
        border-left: 4px solid #6366f1;
        background: rgba(255, 255, 255, 0.03);
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 12px;
        transition: transform 0.2s ease;
    }
    .history-card:hover {
        transform: scale(1.01);
    }
</style>
""", unsafe_allow_html=True)

# Session state initialization
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
if "username" not in st.session_state:
    st.session_state["username"] = None
if "user_id" not in st.session_state:
    st.session_state["user_id"] = None

# --- AUTHENTICATION INTERFACE ---
if not st.session_state["authenticated"]:
    # Center-ish layout for Auth Form
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown('<h1 class="glass-header" style="text-align:center;">Resume Matcher AI</h1>', unsafe_allow_html=True)
        st.markdown("<p style='text-align:center; color:#94a3b8;'>Sign in or register to analyze and match resumes dynamically.</p>", unsafe_allow_html=True)
        
        tab_login, tab_register = st.tabs(["🔒 Login", "📝 Register"])
        
        with tab_login:
            login_username = st.text_input("Username", key="login_user_key")
            login_password = st.text_input("Password", type="password", key="login_pass_key")
            if st.button("Log In", use_container_width=True):
                user = authenticate_user(login_username, login_password)
                if user:
                    st.session_state["authenticated"] = True
                    st.session_state["username"] = user["username"]
                    st.session_state["user_id"] = user["id"]
                    st.success("Successfully logged in!")
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
                    
        with tab_register:
            reg_username = st.text_input("Choose Username", key="reg_user_key")
            reg_password = st.text_input("Choose Password", type="password", key="reg_pass_key")
            reg_confirm = st.text_input("Confirm Password", type="password", key="reg_conf_key")
            
            if st.button("Create Account", use_container_width=True):
                if not reg_username.strip() or not reg_password:
                    st.error("Username and password cannot be empty.")
                elif reg_password != reg_confirm:
                    st.error("Passwords do not match.")
                else:
                    if register_user(reg_username, reg_password):
                        st.success("Account created successfully! You can now log in.")
                    else:
                        st.error("Username already exists.")
        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# --- MAIN APP INTERFACE (AUTHENTICATED) ---

# SIDEBAR: User panel, History & Scraper controls
with st.sidebar:
    st.markdown(f"### Welcome, **{st.session_state['username']}**! 👋")
    if st.button("Log Out", use_container_width=True):
        st.session_state["authenticated"] = False
        st.session_state["username"] = None
        st.session_state["user_id"] = None
        st.rerun()
        
    st.markdown("---")
    
    # Greenhouse Scraper Admin
    with st.expander("🌐 Scraper Admin Panel"):
        st.markdown("<small>Trigger real-time job board scraping to fetch latest roles from Greenhouse</small>", unsafe_allow_html=True)
        org_token = st.text_input("Greenhouse Org Token", value="stripe")
        if st.button("Sync Scraped Jobs", use_container_width=True):
            with st.spinner("Scraping job listings..."):
                try:
                    scraped, added = sync_scraped_jobs_to_db([org_token])
                    st.success(f"Synced {scraped} listings! {added} new unique jobs added.")
                except Exception as e:
                    st.error(f"Sync failed: {e}")
                    
    st.markdown("---")
    st.markdown("### 🕒 Your Match History")
    history = get_user_matches(st.session_state["user_id"])
    if not history:
        st.markdown("_No matching runs saved yet._")
    else:
        for idx, run in enumerate(history[:10]):  # Show last 10 runs
            st.markdown(f"""
            <div class="history-card">
                <strong>{run['job_title']}</strong><br/>
                Match Score: <span style="color:#60a5fa; font-weight:bold;">{run['score']:.1f}%</span><br/>
                <small style="color:#64748b;">{run['matched_at'].split('.')[0]}</small>
            </div>
            """, unsafe_allow_html=True)


# Main Content Area
st.markdown('<h1 class="glass-header">AI Resume Screening & Job Matching</h1>', unsafe_allow_html=True)
st.markdown("Upload your resume (PDF, Word, or TXT) to securely scan and match against current job descriptions.")

# Layout Columns
col_match, col_jobs = st.columns([3, 2])

with col_match:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("Upload Resume")
    uploaded_file = st.file_uploader("Choose a PDF, DOCX, or TXT file", type=["pdf", "docx", "txt"])
    st.markdown('</div>', unsafe_allow_html=True)
    
    if uploaded_file is not None:
        # 1. Cloud storage upload / Local Fallback
        st.info("Uploading resume to secure storage...")
        try:
            file_url = upload_to_drive(uploaded_file)
            st.success("Resume uploaded successfully!")
            st.markdown(f"🔗 [Secure Storage URL]({file_url})")
            uploaded_file.seek(0)
        except Exception as e:
            st.warning(f"Storage upload bypassed: {str(e)}")
            file_url = None
            
        # 2. Extract resume text
        with st.spinner("Extracting text from resume..."):
            try:
                resume_text = extract_text_from_file(uploaded_file)
            except Exception as e:
                st.error(f"Failed to extract text: {e}")
                st.stop()
                
        if not resume_text.strip():
            st.error("Could not extract readable text from this file. Ensure it is not a protected PDF or empty.")
            st.stop()
            
        st.success("Text extracted and preprocessed successfully.")
        
        # Save resume metadata to DB
        save_user_resume(st.session_state["user_id"], uploaded_file.name, resume_text, file_url)
        
        # 3. Match resume
        with st.spinner("Matching resume to database jobs..."):
            jobs_df = load_jobs()
            if jobs_df.empty:
                st.error("No jobs available. Use the sidebar admin panel to sync jobs!")
                st.stop()
                
            matches = match_resume_to_jobs(resume_text, jobs_df, top_n=5)
            
        # 4. Display Match Results
        st.markdown('<h2 style="color:#60a5fa;">Top Job Matches</h2>', unsafe_allow_html=True)
        for match in matches:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader(match['job_title'])
            
            score_fraction = match['score'] / 100
            st.progress(min(max(score_fraction, 0.0), 1.0))
            st.markdown(f"**Match Compatibility:** `{match['score']:.2f}%`")
            
            # Save the match results to the DB
            save_match_result(
                st.session_state["user_id"],
                match['job_title'],
                match['score'],
                match['overlapping_skills'],
                match['missing_skills']
            )
            
            # Overlapping Skills
            st.markdown("##### Overlapping Skills")
            if match['overlapping_skills']:
                st.markdown('<div class="badge-container">', unsafe_allow_html=True)
                badges_html = ""
                for skill_display in match['overlapping_skills_display']:
                    # Highlight if semantic match vs direct match
                    if "matched via similarity" in skill_display:
                        badges_html += f'<span class="badge-semantic">{skill_display}</span>'
                    else:
                        badges_html += f'<span class="badge-direct">{skill_display}</span>'
                st.markdown(badges_html, unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.markdown("_None detected_")
                
            # Missing Skills
            st.markdown("##### Missing Skills")
            if match['missing_skills']:
                st.markdown('<div class="badge-container">', unsafe_allow_html=True)
                badges_html = ""
                for skill in match['missing_skills']:
                    badges_html += f'<span class="badge-missing">{skill}</span>'
                st.markdown(badges_html, unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.markdown("_None! You meet all listed skill requirements._")
                
            st.markdown('</div>', unsafe_allow_html=True)
            
        st.markdown("<small style='color:#64748b;'>Note: Compatibility scores represent semantic vector similarity. Overlapping and missing skills are identified through exact and semantic keyword extraction.</small>", unsafe_allow_html=True)
    else:
        st.info("Upload a resume to scan against current job listings.")

with col_jobs:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("<h3 style='color:#8b5cf6;'>Current Open Openings</h3>", unsafe_allow_html=True)
    
    jobs_df = load_jobs()
    if jobs_df.empty:
        st.warning("No jobs loaded. Please sync jobs from the admin sidebar.")
    else:
        # Display simplified table of current openings
        jobs_df_display = jobs_df.reset_index(drop=True)
        jobs_df_display.index += 1
        
        # Display select columns
        cols_to_show = ['job_title', 'skills', 'source']
        existing_cols = [c for c in cols_to_show if c in jobs_df_display.columns]
        
        st.dataframe(
            jobs_df_display[existing_cols],
            use_container_width=True
        )
    st.markdown('</div>', unsafe_allow_html=True)