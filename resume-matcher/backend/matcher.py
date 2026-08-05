import pandas as pd
from sentence_transformers import SentenceTransformer, util
import os
import re
from backend.db import get_all_jobs

# Load the Sentence-BERT model (cached after first run)
model = SentenceTransformer('all-MiniLM-L6-v2')

def load_jobs():
    """
    Loads job data from database, falling back to data/jobs.csv if the DB is empty.
    
    Returns:
        pd.DataFrame: DataFrame with columns id, job_title, job_description, skills.
    """
    try:
        jobs_list = get_all_jobs()
        if jobs_list:
            return pd.DataFrame(jobs_list)
    except Exception as e:
        print(f"Error loading jobs from DB: {e}. Falling back to CSV.")
        
    csv_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'jobs.csv'))
    try:
        df = pd.read_csv(csv_path)
        return df
    except FileNotFoundError:
        print("jobs.csv not found.")
        return pd.DataFrame()

def check_direct_skill_match(skill, text):
    """
    Checks if a skill keyword is present in the text, ensuring word-boundary match.
    Special technical characters like C++ and C# are handled appropriately.
    """
    skill_lower = skill.strip().lower()
    if not skill_lower:
        return False
    escaped = re.escape(skill_lower)
    
    # Do not enforce word boundary on symbols like +, #
    if "+" in skill_lower or "#" in skill_lower:
        pattern = rf"{escaped}"
    else:
        pattern = rf"\b{escaped}\b"
        
    return bool(re.search(pattern, text))

def match_resume_to_jobs(resume_text, jobs_df, top_n=5):
    """
    Matches resume text to job descriptions using Sentence-BERT and cosine similarity.
    Additionally performs advanced skill extraction with semantic mapping.
    
    Args:
        resume_text (str): Preprocessed resume text.
        jobs_df (pd.DataFrame): Job data.
        top_n (int): Number of top matches to return.
    
    Returns:
        list: List of dicts containing job titles, scores, skill overlays, and semantic mappings.
    """
    if jobs_df.empty:
        return []
    
    # 1. Compute semantic matching score using Sentence-BERT
    resume_embedding = model.encode(resume_text, convert_to_tensor=True)
    job_embeddings = model.encode(jobs_df['job_description'].tolist(), convert_to_tensor=True)
    similarities = util.cos_sim(resume_embedding, job_embeddings)[0]
    
    # 2. Extract resume candidate phrases for semantic mapping
    # A. Split text on common separators
    raw_phrases = re.split(r'[\n,;\u2022\*\t|]|\.\s+|\s\s+', resume_text)
    candidate_phrases = [p.strip() for p in raw_phrases if len(p.strip()) > 1]
    
    # B. Extract word-level n-grams (1-3 words) to catch isolated terms
    words = resume_text.split()
    ngrams_list = []
    for n in range(1, 4):
        for i in range(len(words) - n + 1):
            ngram = " ".join(words[i:i+n])
            if len(ngram) > 2:
                ngrams_list.append(ngram)
                
    # Combine and deduplicate candidates
    all_candidates = list(set(candidate_phrases + ngrams_list))
    
    # Batch encode candidate phrases from the resume
    if all_candidates:
        phrase_embeddings = model.encode(all_candidates, convert_to_tensor=True)
    else:
        phrase_embeddings = None
        
    results = []
    SIMILARITY_THRESHOLD = 0.74
    
    for i, score in enumerate(similarities):
        job_title = jobs_df.iloc[i]['job_title']
        job_skills = [s.strip().lower() for s in jobs_df.iloc[i]['skills'].split(',')]
        
        overlapping = []
        missing = []
        semantic_mappings = {}
        overlapping_display = []
        
        for skill in job_skills:
            # Check for direct word boundary match
            if check_direct_skill_match(skill, resume_text):
                overlapping.append(skill)
                overlapping_display.append(skill)
            # Check for semantic match if direct match fails and candidate phrases exist
            elif phrase_embeddings is not None:
                skill_embedding = model.encode(skill, convert_to_tensor=True)
                sims = util.cos_sim(skill_embedding, phrase_embeddings)[0]
                max_idx = sims.argmax().item()
                max_score = sims[max_idx].item()
                
                if max_score >= SIMILARITY_THRESHOLD:
                    matched_phrase = all_candidates[max_idx]
                    overlapping.append(skill)
                    overlapping_display.append(f"{skill} (matched via similarity: '{matched_phrase}')")
                    semantic_mappings[skill] = matched_phrase
                else:
                    missing.append(skill)
            else:
                missing.append(skill)
                
        results.append({
            'job_title': job_title,
            'score': score.item() * 100,
            'overlapping_skills': overlapping,
            'overlapping_skills_display': overlapping_display,
            'missing_skills': missing,
            'semantic_mappings': semantic_mappings
        })
        
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:top_n]