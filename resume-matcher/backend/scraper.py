import requests
from bs4 import BeautifulSoup
import re
import os
import pandas as pd
from backend.db import add_scraped_job, get_all_jobs

# Pre-compiled list of standard skills to identify in scraped job descriptions
TECH_SKILLS = [
    "Python", "Django", "Flask", "FastAPI", "React", "Angular", "Vue", "JavaScript", "TypeScript", 
    "HTML", "CSS", "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Docker", "Kubernetes", "AWS", 
    "GCP", "Azure", "Git", "GitHub", "CI/CD", "Jenkins", "Terraform", "Java", "C++", "C#", "Golang", 
    "Rust", "PHP", "Ruby", "Rails", "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", 
    "Pandas", "NumPy", "Scikit-learn", "Excel", "Tableau", "Power BI", "Data Analysis", "NLP",
    "Cybersecurity", "Networking", "Linux", "Unix", "Figma", "UI/UX", "Product Management", "Agile",
    "Scrum", "REST APIs", "GraphQL", "NoSQL", "DevOps", "Spark", "Hadoop", "Scala", "Swift", "Kotlin",
    "Communication", "Leadership", "Project Management"
]

def scrape_greenhouse_jobs(board_token):
    """
    Scrapes job postings from a public Greenhouse board using its JSON API.
    
    Args:
        board_token (str): The organization identifier on Greenhouse (e.g. 'stripe').
        
    Returns:
        list: List of dictionaries representing job postings.
    """
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        jobs = []
        for job_data in data.get("jobs", []):
            title = job_data.get("title")
            html_content = job_data.get("content", "")
            
            # Use BeautifulSoup to strip HTML tags and obtain clean text
            soup = BeautifulSoup(html_content, "html.parser")
            raw_text = soup.get_text(separator="\n")
            
            # Clean double spaces and empty lines
            raw_text = re.sub(r'\n+', '\n', raw_text).strip()
            
            # Extract skills present in the text
            lower_text = raw_text.lower()
            matched_skills = []
            for skill in TECH_SKILLS:
                escaped = re.escape(skill.lower())
                # Handle special chars like C++ and C# without word boundary problems
                if "+" in skill or "#" in skill:
                    pattern = rf"{escaped}"
                else:
                    pattern = rf"\b{escaped}\b"
                    
                if re.search(pattern, lower_text):
                    matched_skills.append(skill)
            
            # Fallback if no skills are found
            if not matched_skills:
                matched_skills = ["Communication", "Organization"]
                
            jobs.append({
                "job_title": title,
                "job_description": raw_text,
                "skills": ", ".join(matched_skills)
            })
            
        return jobs
    except Exception as e:
        print(f"Error scraping Greenhouse board {board_token}: {e}")
        return []

def sync_scraped_jobs_to_db(board_tokens=None):
    """
    Scrapes job listings for multiple companies and updates both database and local CSV.
    """
    if board_tokens is None:
        board_tokens = ["stripe", "github", "cloudflare"]
        
    print(f"Starting job sync for boards: {board_tokens}")
    scraped_count = 0
    added_count = 0
    
    for token in board_tokens:
        jobs = scrape_greenhouse_jobs(token)
        scraped_count += len(jobs)
        for job in jobs:
            added = add_scraped_job(job["job_title"], job["job_description"], job["skills"])
            if added:
                added_count += 1
                
    print(f"Scraped {scraped_count} jobs total. Added {added_count} new unique jobs to the database.")
    
    # Sync SQLite jobs table back to jobs.csv to maintain consistency
    all_jobs = get_all_jobs()
    if all_jobs:
        df = pd.DataFrame(all_jobs)
        # Select columns matching the original CSV structure
        df_csv = df[['job_title', 'job_description', 'skills']]
        csv_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'jobs.csv'))
        try:
            df_csv.to_csv(csv_path, index=False)
            print(f"Successfully updated local jobs.csv with {len(all_jobs)} total jobs.")
        except Exception as e:
            print(f"Error saving updated jobs to CSV: {e}")
            
    return scraped_count, added_count
