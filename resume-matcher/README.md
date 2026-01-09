# Resume Matcher

An AI-based web application for resume screening and job matching using NLP and Google Drive integration.

## Features
- Upload PDF resumes via Streamlit UI.
- Store resumes in Google Drive.
- Extract text from PDFs and match against job descriptions using Sentence-BERT and cosine similarity.
- Display top job matches with scores, overlapping skills, and missing skills.

## Setup Instructions

1. **Clone or Download the Repository**:
   - Ensure the project structure matches exactly as provided.

2. **Set Up Google Drive API**:

## Set Up Google Cloud Storage (GCS)
- In Google Cloud Console, enable the Cloud Storage API.
- Create a bucket (e.g., 'resume-matcher-bucket') and note its name.
- Grant your service account Storage Admin permissions on the bucket.
- Set the environment variable: `export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/service-account-key.json"`


3. **Install Dependencies**:
   - Run `pip install -r requirements.txt`.

4. **Prepare Data**:
   - Ensure `data/jobs.csv` exists with sample or real job data (columns: job_title, job_description, skills).

5. **Run the Application**:
   - Locally: `streamlit run app.py`
   - Deploy on Streamlit Cloud: Upload the project, set secrets for the Google key, and deploy.

## Notes
- The app is MVP-focused and runs without authentication or a database.
- Skills matching is basic (keyword-based); enhance with NER if needed.
- Ensure the Google Drive folder has write permissions for the service account.