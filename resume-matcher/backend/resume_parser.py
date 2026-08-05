import fitz  # PyMuPDF
import re
import docx

def extract_text_from_pdf(pdf_file):
    """
    Extracts raw text from a PDF file using PyMuPDF (fitz).
    """
    try:
        pdf_file.seek(0)
        doc = fitz.open(stream=pdf_file.read(), filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        return text
    except Exception as e:
        print(f"Error extracting text from PDF: {e}")
        return ""

def extract_ocr_from_pdf(pdf_file):
    """
    Optional OCR fallback using pytesseract for scanned PDFs.
    """
    try:
        from pdf2image import convert_from_bytes
        import pytesseract
        
        pdf_file.seek(0)
        images = convert_from_bytes(pdf_file.read())
        text = ""
        for image in images:
            text += pytesseract.image_to_string(image) + "\n"
        return text
    except Exception as e:
        print(f"OCR fallback bypassed or dependencies not installed: {e}")
        return ""

def extract_text_from_docx(docx_file):
    """
    Extracts text from paragraphs and tables in a DOCX file.
    """
    try:
        docx_file.seek(0)
        doc = docx.Document(docx_file)
        full_text = []
        
        # Read paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text)
                
        # Read table cells
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        full_text.append(cell.text)
                        
        return "\n".join(full_text)
    except Exception as e:
        print(f"Error extracting text from DOCX: {e}")
        return ""

def extract_text_from_txt(txt_file):
    """
    Extracts text from a plain TXT file.
    """
    try:
        txt_file.seek(0)
        return txt_file.read().decode('utf-8', errors='ignore')
    except Exception as e:
        print(f"Error reading TXT file: {e}")
        return ""

def clean_extracted_text(text):
    """
    Cleans extracted text, keeping alphanumeric characters and symbols 
    relevant to technical skills (+, #, ., -).
    """
    # Normalize whitespace and lowercase
    text = re.sub(r'\s+', ' ', text).strip().lower()
    # Keep letters, numbers, spaces, and skill symbols like C++, C#, .NET, CI/CD
    text = re.sub(r'[^a-zA-Z0-9\s+#.-]', '', text)
    return text

def extract_text_from_file(uploaded_file):
    """
    Main entrypoint that detects file type by extension and extracts cleaned text.
    """
    filename = uploaded_file.name.lower()
    raw_text = ""
    
    if filename.endswith(".pdf"):
        raw_text = extract_text_from_pdf(uploaded_file)
        # If the text is empty, it could be a scanned PDF; try OCR
        if not raw_text.strip():
            print("PDF has no selectable text, attempting OCR...")
            raw_text = extract_ocr_from_pdf(uploaded_file)
    elif filename.endswith(".docx"):
        raw_text = extract_text_from_docx(uploaded_file)
    elif filename.endswith(".txt"):
        raw_text = extract_text_from_txt(uploaded_file)
    else:
        raise ValueError("Unsupported file format. Please upload PDF, DOCX, or TXT.")
        
    return clean_extracted_text(raw_text)