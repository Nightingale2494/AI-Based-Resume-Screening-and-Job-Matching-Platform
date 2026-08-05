import os
import sys

# Ensure the resume-matcher folder is in the Python import path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.db import init_db
from backend.scraper import sync_scraped_jobs_to_db

if __name__ == "__main__":
    print("Daily Job Sync System Starting...")
    
    # Ensure database tables exist
    init_db()
    
    # Sync jobs from configured board tokens
    boards_to_sync = ["stripe", "github", "cloudflare"]
    print(f"Syncing job postings from Greenhouse organizations: {boards_to_sync}")
    
    try:
        total_scraped, new_added = sync_scraped_jobs_to_db(boards_to_sync)
        print(f"Sync completed successfully!")
        print(f" - Scraped listings: {total_scraped}")
        print(f" - New additions to DB: {new_added}")
    except Exception as e:
        print(f"Fatal error during cron update jobs sync: {e}", file=sys.stderr)
        sys.exit(1)
