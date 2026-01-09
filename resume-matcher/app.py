import streamlit as st
import os
from backend.resume_parser import extract_text_from_pdf
from backend.drive_uploader import upload_to_drive
from backend.matcher import load_jobs, match_resume_to_jobs

# Set page config for a clean UI
st.set_page_config(page_title="Resume Matcher", page_icon="📄", layout="wide")

# Title and description
st.title("AI Resume Screening and Job Matching")
st.markdown("Upload your resume (PDF) to find the best job matches based on semantic similarity.")

# File uploader
uploaded_file = st.file_uploader("Choose a PDF resume", type="pdf")

def show_matches(matches, uploaded_file_name):
    st.header("Top Job Matches")
    st.markdown(f"**Uploaded File:** `{uploaded_file_name}`")
    
    if not matches:
        st.warning("No matches found.")
        return

    for match in matches:
        st.subheader(match['job_title'])
        
        # Progress bar for match score
        score_fraction = match['score'] / 100
        st.progress(min(score_fraction, 1.0))
        st.markdown(f"**Match Score:** {match['score']:.2f}%")
        
        # Overlapping skills (green badges)
        if match['overlapping_skills']:
            st.markdown("**Overlapping Skills:**")
            cols = st.columns(len(match['overlapping_skills']))
            for idx, skill in enumerate(match['overlapping_skills']):
                cols[idx].markdown(f'<span style="color: green; font-weight:bold;">{skill}</span>', unsafe_allow_html=True)
        else:
            st.markdown("**Overlapping Skills:** _None_")
        
        # Missing skills (red badges)
        if match['missing_skills']:
            st.markdown("**Missing Skills:**")
            cols = st.columns(len(match['missing_skills']))
            for idx, skill in enumerate(match['missing_skills']):
                cols[idx].markdown(f'<span style="color: red;">{skill}</span>', unsafe_allow_html=True)
        else:
            st.markdown("**Missing Skills:** _None_")
        
        st.markdown("---")

if uploaded_file is not None:
    st.info("Uploading resume to Google Cloud Storage...")
    try:
        file_url = upload_to_drive(uploaded_file)
        st.success(f"Resume uploaded successfully! Access it here: {file_url}")
        st.write(f"**Uploaded file:** `{uploaded_file.name}`")
        uploaded_file.seek(0)
    except Exception as e:
        st.error(f"Upload failed: {str(e)}")
        st.stop()

    with st.spinner("Extracting text from resume..."):
        resume_text = extract_text_from_pdf(uploaded_file)
    if not resume_text:
        st.error("Failed to extract text from PDF.")
        st.stop()
    st.success("Text extracted successfully.")

    with st.spinner("Matching resume to jobs..."):
        jobs_df = load_jobs()
        if jobs_df.empty:
            st.error("No jobs found in data/jobs.csv.")
            st.stop()
        
        matches = match_resume_to_jobs(resume_text, jobs_df)

    show_matches(matches, uploaded_file.name)

    st.markdown(
        "<small>Note: Scores are based on semantic similarity. Overlapping/missing skills are determined by keyword matching.</small>",
        unsafe_allow_html=True
    )

    # --- Jobs table with better formatting ---
    st.markdown('<h2 style="color:#4B8BBE;">All Job Openings </h2>', unsafe_allow_html=True)

    # Reset index to start from 1
    jobs_df_display = jobs_df.reset_index(drop=True)
    jobs_df_display.index += 1

    # CSS styling for wrapping table cell contents
    st.markdown("""
    <style>
    td, th {
      white-space: normal !important;
      max-width: 800px;
      overflow-wrap: break-word;
      padding: 8px 12px;
    }
    </style>
    """, unsafe_allow_html=True)

    st.dataframe(jobs_df_display, use_container_width=True)

else:
    st.info("Please upload a PDF resume to start.")