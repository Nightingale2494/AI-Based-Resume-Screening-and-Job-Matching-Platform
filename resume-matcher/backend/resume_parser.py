import fitz  # PyMuPDF
import re

def extract_text_from_pdf(pdf_file):
    """
    Extracts text from a PDF file using PyMuPDF (fitz).
    
    Args:
        pdf_file: Streamlit UploadedFile object (PDF).
    
    Returns:
        str: Cleaned and preprocessed text from the PDF.
    """
    try:
        # Open the PDF from the uploaded file
        doc = fitz.open(stream=pdf_file.read(), filetype="pdf")
        text = ""
        
        # Extract text from each page
        for page in doc:
            text += page.get_text()
        
        # Basic preprocessing: remove extra whitespace, lowercase, remove non-alphanumeric (except spaces)
        text = re.sub(r'\s+', ' ', text).strip().lower()
        text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
        
        return text
    except Exception as e:
        print(f"Error extracting text: {e}")
        return ""