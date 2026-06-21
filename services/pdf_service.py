import re
import PyPDF2


def extract_text_from_pdf(file_path: str) -> str:
    """Extract all text from a PDF file."""
    text = ""
    with open(file_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text.strip()


def detect_sections(text: str) -> dict:
    """
    Heuristically detect resume sections by scanning for common headers.
    Returns a dict of section_name -> section_text.
    """
    section_patterns = {
        "skills":      r"(skills?|technical skills?|core competencies|technologies)",
        "experience":  r"(experience|work experience|employment|professional experience)",
        "education":   r"(education|academic|qualifications?|degree)",
        "projects":    r"(projects?|personal projects?|key projects?|portfolio)",
        "summary":     r"(summary|objective|profile|about me)",
    }

    lines = text.split("\n")
    current_section = "other"
    sections = {k: [] for k in section_patterns}
    sections["other"] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        matched = False
        for section, pattern in section_patterns.items():
            if re.search(pattern, stripped, re.IGNORECASE) and len(stripped) < 60:
                current_section = section
                matched = True
                break
        if not matched:
            sections[current_section].append(stripped)

    return {k: "\n".join(v) for k, v in sections.items()}


def clean_text(text: str) -> str:
    """Remove special characters and normalize whitespace."""
    text = re.sub(r"[^\w\s.,@+\-()]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()
