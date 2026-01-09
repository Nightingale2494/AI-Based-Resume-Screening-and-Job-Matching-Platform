import os
from google.cloud import storage
from google.oauth2 import service_account

def upload_to_drive(uploaded_file):
    """
    Uploads a file to Google Cloud Storage (GCS) using the Storage API.
    Note: Renamed internally to 'gcs_uploader' for clarity, but file remains drive_uploader.py.
    
    Args:
        uploaded_file: Streamlit UploadedFile object.
    
    Returns:
        str: Public URL of the uploaded file (for confirmation; can be used to access/download).
    
    Raises:
        Exception: If upload fails.
    """
    # Load credentials from environment variable (same as before)
    creds_path = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
    if not creds_path:
        raise Exception("GOOGLE_APPLICATION_CREDENTIALS environment variable not set.")
    
    creds = service_account.Credentials.from_service_account_file(creds_path)
    client = storage.Client(credentials=creds)
    
    # Specify your GCS bucket name (create it in Google Cloud Console first)
    bucket_name = 'resume-matcher-bucket'  # Replace with your actual bucket name (e.g., 'resume-matcher-bucket')
    bucket = client.bucket(bucket_name)
    
    # Create a blob (file) in the bucket
    blob = bucket.blob(uploaded_file.name)
    
    # Upload the file
    blob.upload_from_file(uploaded_file, content_type='application/pdf')
    
    # Make the file publicly accessible (optional; remove if you want private access)
    blob.make_public()
    
    # Return the public URL for confirmation
    return blob.public_url