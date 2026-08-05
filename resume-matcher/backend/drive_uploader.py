import json
import os
import streamlit as st
from datetime import timedelta
from google.cloud import storage
from google.oauth2 import service_account

def upload_to_drive(uploaded_file):
    """
    Uploads a file to Google Cloud Storage (GCS) and returns a secure signed URL.
    If GCS is not configured, gracefully falls back to local storage and returns a file:// URL.

    Args:
        uploaded_file: Streamlit UploadedFile object.

    Returns:
        str: Signed GCS URL or local file path.
    """
    # 1. Attempt GCS upload if secrets are present
    try:
        if "gcp" in st.secrets and "service_account_key" in st.secrets["gcp"]:
            service_account_info = json.loads(st.secrets["gcp"]["service_account_key"])
            creds = service_account.Credentials.from_service_account_info(service_account_info)
            client = storage.Client(credentials=creds)

            # Use configured bucket name or fallback default
            bucket_name = st.secrets["gcp"].get("bucket_name", "resume-matcher-bucket")
            bucket = client.bucket(bucket_name)
            blob = bucket.blob(uploaded_file.name)
            
            # Reset seek position before reading
            uploaded_file.seek(0)
            blob.upload_from_file(uploaded_file)

            # Generate a secure V4 signed URL expiring in 1 hour
            url = blob.generate_signed_url(
                version="v4",
                expiration=timedelta(hours=1),
                method="GET"
            )
            return url
        else:
            print("GCS credentials not found. Falling back to local storage.")
    except Exception as e:
        print(f"GCS upload failed: {e}. Falling back to local storage.")

    # 2. Local Fallback Storage
    try:
        local_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'uploaded_resumes'))
        os.makedirs(local_dir, exist_ok=True)
        
        local_path = os.path.join(local_dir, uploaded_file.name)
        
        # Reset seek position before writing
        uploaded_file.seek(0)
        with open(local_path, "wb") as f:
            f.write(uploaded_file.read())
            
        # Convert path to file:// format for clickable links
        clean_path = local_path.replace(os.sep, '/')
        return f"file:///{clean_path}"
    except Exception as local_err:
        raise Exception(f"Failed both GCS upload and local storage fallback. Local error: {local_err}")