# AI-Based Resume Screening and Job Matching Platform

A modern, enterprise-ready AI recruitment and resume screening web application built with Streamlit. It leverages transformer-based NLP embeddings, robust multi-format document parsing, external web scraping, and secure cloud storage to match resumes against job descriptions with high semantic precision.

---

## 🌟 Key Features & Upgrades

### 1. Advanced NLP & Semantic Skill Mapping
- **Sentence-BERT Matcher**: Employs `sentence-transformers` (`all-MiniLM-L6-v2`) to embed both resume contents and job descriptions, computing compatibility based on cosine vector similarity.
- **Smarter Skill Checks**: Replaced basic substring checks with regex word boundaries (`\b`) to prevent false-positives (such as matching "git" inside "digital").
- **Synonym Resolution**: Segments the resume into clauses and n-grams (1-3 words) to compare them against required job skills. If similarity is above `0.74`, the system marks it as an overlapping skill and shows what text matched it (e.g., matching `"RESTful Web Services"` to `"REST APIs"`).

### 2. Greenhouse Job Board Web Scraper
- **Real-Time Crawling**: A scraper module crawls live public Greenhouse boards (e.g., Stripe, Cloudflare) via Greenhouse's JSON API.
- **BeautifulSoup Parsing**: Automatically strips HTML formats and extracts clean text descriptions.
- **Skill Extraction Engine**: Scans text for matching tech skills from a predefined dictionary and maps them to scraped jobs.
- **Daily Cron Sync**: A standalone script (`cron_update_jobs.py`) is provided to automatically refresh the database and local CSV datasets daily.

### 3. Multi-Format Resume Support
- Parses Word documents (`.docx`) extracting paragraphs and tables, plain text (`.txt`), and PDF documents.
- Includes an optional scanned-PDF OCR fallback (pytesseract).
- Preserves technical symbols (e.g. `+`, `#`, `.`, `-`) in the preprocessor so programming terms like `C++`, `C#`, and `.NET` match accurately.

### 4. SQLite Database Persistence
- Implements structured local storage in `resume-matcher/data/resume_matcher.db` with the following schema:
  - **`users`**: Secure account registration and authentication with salted SHA-256 hashed passwords.
  - **`jobs`**: Titles, descriptions, skills, and source trackers.
  - **`resumes`**: Stores parsed resume metadata and content history.
  - **`matches`**: Logs candidate matching scores and overlapping/missing skill overlays.

### 5. Secure GCS Storage Flow
- Uploads PDFs to Google Cloud Storage and retrieves secure V4 signed URLs with a 1-hour expiration.
- If GCP credentials are not set up, it automatically falls back to local disk storage (`resume-matcher/data/uploaded_resumes/`) rather than raising exceptions.

### 6. Premium UI Dashboard
- A sleek, glassmorphic dark-mode user interface.
- Session-based user registration and login flows.
- User profile sidebar displaying historic matching analytics.
- Collapsible admin controls to trigger scraper syncs.
- Clear, color-coded visual badges showing direct skill matches, semantic matches, and missing requirements.

---

## 📂 Project Structure

```
📂 AI-Based-Resume-Screening-and-Job-Matching-Platform
├── 📄 README.md                            # Main project documentation (this file)
├── 📂 .devcontainer
│   └── 📄 devcontainer.json                # Pre-configured container environment
└── 📂 resume-matcher
    ├── 📄 app.py                           # Main Streamlit web application
    ├── 📄 requirements.txt                 # Application dependencies
    ├── 📄 cron_update_jobs.py              # Scraper sync utility script
    ├── 📂 backend
    │   ├── 📄 db.py                        # SQLite tables and auth module
    │   ├── 📄 drive_uploader.py            # GCS signed URL & local storage uploader
    │   ├── 📄 matcher.py                   # Vector embeddings and semantic skill mapping
    │   └── 📄 resume_parser.py             # PDF, DOCX, and TXT text extraction
    └── 📂 data
        ├── 📄 jobs.csv                     # Flat-file backup dataset
        └── 📄 resume_matcher.db            # SQLite relational database
```

---

## 🛠️ Installation & Setup

### Prerequisite
Ensure you have **Python 3.8+** installed.

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/Nightingale2494/AI-Based-Resume-Screening-and-Job-Matching-Platform.git
   cd AI-Based-Resume-Screening-and-Job-Matching-Platform/resume-matcher
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **(Optional) Setup Google Cloud Storage**:
   - Enable the Cloud Storage API in your Google Cloud Console.
   - Create a GCS bucket (e.g. `resume-matcher-bucket`).
   - Add your Service Account JSON key inside Streamlit's secrets:
     Create `.streamlit/secrets.toml`:
     ```toml
     [gcp]
     service_account_key = '{"type": "service_account", "project_id": "...", ...}'
     bucket_name = "your-bucket-name"
     ```
   *Note: If this configuration is omitted, the app will run with a local fallback folder automatically.*

---

## 🚀 Running the Platform

### 1. Start the Web Application
Launch the Streamlit app:
```bash
streamlit run app.py
```
Open your browser and navigate to `http://localhost:8501`.

### 2. Populate / Update Jobs from Scraping
You can run the web scraper manually to populate or refresh jobs in the database:
```bash
python cron_update_jobs.py
```
This utility fetches live postings from Greenhouse and syncs them to both the database and the flat `jobs.csv` file. You can also trigger this sync in real-time from the **Scraper Admin Panel** on the Streamlit sidebar.
