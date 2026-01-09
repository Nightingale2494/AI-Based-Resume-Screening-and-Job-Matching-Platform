import pandas as pd
from sentence_transformers import SentenceTransformer, util
import os

# Load the Sentence-BERT model (cached after first run)
model = SentenceTransformer('all-MiniLM-L6-v2')

def load_jobs():
    """
    Loads job data from data/jobs.csv.
    
    Returns:
        pd.DataFrame: DataFrame with columns job_title, job_description, skills.
    """
    csv_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'jobs.csv')
    try:
        df = pd.read_csv(csv_path)
        return df
    except FileNotFoundError:
        print("jobs.csv not found.")
        return pd.DataFrame()

def match_resume_to_jobs(resume_text, jobs_df, top_n=5):
    """
    Matches resume text to job descriptions using Sentence-BERT and cosine similarity.
    
    Args:
        resume_text (str): Preprocessed resume text.
        jobs_df (pd.DataFrame): Job data.
        top_n (int): Number of top matches to return.
    
    Returns:
        list: List of dicts with job_title, score, overlapping_skills, missing_skills.
    """
    if jobs_df.empty:
        return []
    
    # Encode resume
    resume_embedding = model.encode(resume_text, convert_to_tensor=True)
    
    # Encode job descriptions
    job_embeddings = model.encode(jobs_df['job_description'].tolist(), convert_to_tensor=True)
    
    # Compute cosine similarities
    similarities = util.cos_sim(resume_embedding, job_embeddings)[0]
    
    # Prepare results
    results = []
    for i, score in enumerate(similarities):
        job_title = jobs_df.iloc[i]['job_title']
        job_skills = [skill.strip().lower() for skill in jobs_df.iloc[i]['skills'].split(',')]
        
        # Simple keyword matching for skills (case-insensitive)
        overlapping = [skill for skill in job_skills if skill in resume_text]
        missing = [skill for skill in job_skills if skill not in resume_text]
        
        results.append({
            'job_title': job_title,
            'score': score.item() * 100,  # Convert to percentage
            'overlapping_skills': overlapping,
            'missing_skills': missing
        })
    
    # Sort by score descending and return top_n
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:top_n]