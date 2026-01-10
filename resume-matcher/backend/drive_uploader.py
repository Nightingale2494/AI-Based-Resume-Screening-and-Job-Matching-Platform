import json
import streamlit as st
from google.cloud import storage
from google.oauth2 import service_account

def upload_to_drive(uploaded_file):
    """
    Uploads a file to Google Cloud Storage (GCS) using the Storage API.
    Credentials are securely loaded from Streamlit secrets.

    Args:
        uploaded_file: Streamlit UploadedFile object.

    Returns:
        str: Public URL of the uploaded file.
    """
    # Load credentials JSON from Streamlit secrets
    try:
        service_account_info = json.loads(st.secrets["gcp"]["service_account_key"])
    except KeyError:
        raise Exception("Google Cloud service account key not found in Streamlit secrets under key 'gcp'.")

    creds = service_account.Credentials.from_service_account_info(service_account_info)
    client = storage.Client(credentials=creds)

    bucket_name = 'resume-matcher-bucket'  # Replace with your actual bucket name
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(uploaded_file.name)
    blob.upload_from_file(uploaded_file, content_type='application/pdf')

    # Optionally make public, remove if your bucket enforces uniform bucket-level access
    blob.make_public()

    return blob.public_url