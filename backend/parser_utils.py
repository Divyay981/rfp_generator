import fitz  # PyMuPDF
import docx  # python-docx

def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF file given its file path."""
    text = ""
    try:
        with fitz.open(file_path) as doc:
            for page in doc:
                text += page.get_text("text") + "\n"
    except Exception as e:
        text = f"Error extracting PDF text: {e}"
    return text.strip()


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from a DOCX file given its file path."""
    text = ""
    try:
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n"
    except Exception as e:
        text = f"Error extracting DOCX text: {e}"
    return text.strip()
