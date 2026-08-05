import sqlite3
import os
import hashlib
import pandas as pd

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'resume_matcher.db'))

def get_db_connection():
    """
    Establishes and returns a connection to the SQLite database.
    """
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """
    Initializes the database schema and creates tables if they do not exist.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Create users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 2. Create jobs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_title TEXT NOT NULL,
        job_description TEXT NOT NULL,
        skills TEXT NOT NULL,
        source TEXT DEFAULT 'csv',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 3. Create resumes table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS resumes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        filename TEXT NOT NULL,
        content TEXT NOT NULL,
        gcs_url TEXT,
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    """)
    
    # 4. Create matches table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS matches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        job_title TEXT NOT NULL,
        score REAL NOT NULL,
        overlapping_skills TEXT,
        missing_skills TEXT,
        matched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    """)
    
    conn.commit()
    conn.close()

def migrate_csv_to_db():
    """
    Migrates jobs from jobs.csv to the database if the jobs table is empty.
    """
    init_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM jobs")
    count = cursor.fetchone()[0]
    
    if count == 0:
        csv_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'jobs.csv'))
        if os.path.exists(csv_path):
            try:
                df = pd.read_csv(csv_path)
                for _, row in df.iterrows():
                    cursor.execute(
                        "INSERT INTO jobs (job_title, job_description, skills, source) VALUES (?, ?, ?, 'csv')",
                        (row['job_title'], row['job_description'], row['skills'])
                    )
                conn.commit()
                print(f"Migrated {len(df)} jobs from jobs.csv to database.")
            except Exception as e:
                print(f"Error migrating csv data: {e}")
        else:
            print("No jobs.csv file found to migrate.")
            
    conn.close()

# --- User Auth Helpers ---

def hash_password(password, salt=None):
    """
    Generates a secure SHA-256 hash using a salt.
    """
    if salt is None:
        salt = os.urandom(16).hex()
    hashed = hashlib.sha256((password + salt).encode('utf-8')).hexdigest()
    return hashed, salt

def register_user(username, password):
    """
    Registers a new user. Returns True if successful, False if username already exists.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    password_hash, salt = hash_password(password)
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
            (username.strip(), password_hash, salt)
        )
        conn.commit()
        success = True
    except sqlite3.IntegrityError:
        success = False
    finally:
        conn.close()
    return success

def authenticate_user(username, password):
    """
    Verifies user credentials. Returns the user row (dict-like) if verified, else None.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username.strip(),))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        pwd_hash, salt = hash_password(password, user['salt'])
        if pwd_hash == user['password_hash']:
            return dict(user)
    return None

# --- Job CRUD Helpers ---

def get_all_jobs():
    """
    Retrieves all jobs from the jobs table.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs ORDER BY id DESC")
    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jobs

def add_scraped_job(title, description, skills):
    """
    Inserts a job scraped from external sources. Prevents duplicates by checking title + desc.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check for duplicate
    cursor.execute(
        "SELECT id FROM jobs WHERE job_title = ? AND job_description = ?", 
        (title.strip(), description.strip())
    )
    dup = cursor.fetchone()
    
    if not dup:
        cursor.execute(
            "INSERT INTO jobs (job_title, job_description, skills, source) VALUES (?, ?, ?, 'scraped')",
            (title.strip(), description.strip(), skills.strip())
        )
        conn.commit()
        added = True
    else:
        added = False
        
    conn.close()
    return added

# --- Resume and Match History Helpers ---

def save_user_resume(user_id, filename, content, gcs_url=None):
    """
    Saves metadata and raw content of the user's parsed resume.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO resumes (user_id, filename, content, gcs_url) VALUES (?, ?, ?, ?)",
        (user_id, filename, content, gcs_url)
    )
    conn.commit()
    conn.close()

def save_match_result(user_id, job_title, score, overlapping_skills, missing_skills):
    """
    Persists a matching run result to the database.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    overlapping_str = ",".join(overlapping_skills)
    missing_str = ",".join(missing_skills)
    
    cursor.execute(
        "INSERT INTO matches (user_id, job_title, score, overlapping_skills, missing_skills) VALUES (?, ?, ?, ?, ?)",
        (user_id, job_title, score, overlapping_str, missing_str)
    )
    conn.commit()
    conn.close()

def get_user_matches(user_id):
    """
    Retrieves match history for a specific user.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM matches WHERE user_id = ? ORDER BY matched_at DESC", 
        (user_id,)
    )
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows
