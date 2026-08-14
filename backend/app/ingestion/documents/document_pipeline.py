import os
import re
from typing import List, Dict, Optional
import pdfplumber
import pytesseract
from pdf2image import convert_from_path

from .document_schema import (
    DocumentData, EmployeeMetadata, TechnologyEvidence, ProjectEntry
)

# -------------------------
# CONTROLLED VOCABULARIES
# -------------------------

DOMAIN_VOCABULARY: Dict[str, List[str]] = {
    "distributed_systems": ["distributed data", "distributed systems", "streaming infrastructure", "kafka", "grpc"],
    "rag": ["rag", "retrieval-augmented", "faiss", "bm25", "hybrid retrieval", "semantic retrieval"],
    "ocr": ["ocr", "document extraction", "tesseract"],
    "backend": ["backend", "rest api", "api", "fastapi", "service", "microservice", "websocket"],
    "data_engineering": ["pipeline", "data pipeline", "etl", "schema design", "postgresql", "database"],
    "ai_ml": ["machine learning", "deep learning", "pytorch", "model", "classification", "inference"],
    "devops": ["docker", "kubernetes", "aws", "deployment", "infra"],
}

SKILL_CATEGORY_MAP: Dict[str, str] = {
    "languages": "Language",
    "backend": "Framework",
    "data": "Database",
    "ai/ml": "AI",
    "infra": "DevOps",
}

SECTION_HEADERS = [
    "About",
    "Ask Me About",
    "Current Projects",
    "Past Projects",
    "Skills & Tooling",
    "Certifications",
]

DATE_RANGE_REGEX = re.compile(
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*[-–]?\s*\d{0,4}\s*"
    r"[-–]\s*"
    r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*)?\d{4}"
    r"|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\s*[-–]\s*Present",
    re.IGNORECASE
)

METRIC_REGEX = re.compile(
    r"\b\d+(?:\.\d+)?(?:ms|s|%|K\+|k\+|\+)?\b(?:\s+\w+){0,4}|"
    r"\d+\s*(?:→|->)\s*\d+|\d+K\+|\d+\+",
    re.IGNORECASE
)

# -------------------------
# TEXT EXTRACTION
# -------------------------

def extract_text(file_path: str) -> str:
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    text += t + "\n"
    except Exception as e:
        print(f"Warning: pdfplumber failed: {e}")

    if not text.strip():
        try:
            images = convert_from_path(file_path)
            for img in images:
                text += pytesseract.image_to_string(img) + "\n"
        except Exception as e:
            print(f"Warning: OCR fallback failed: {e}")

    return text.strip()

def normalize_text(text: str) -> str:
    text = re.sub(r"\(cid:\d+\)", "•", text)
    text = text.replace("&amp;", "&")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

# -------------------------
# METADATA EXTRACTION
# -------------------------

def extract_metadata(text: str) -> EmployeeMetadata:
    meta = EmployeeMetadata()

    patterns = {
        "employee_id": r"Employee ID\s+([A-Z]+-\d+)",
        "team":        r"Team\s+([\w\s&]+?)(?:\s{2,}|Manager|Location|\n)",
        "manager":     r"Manager\s+(.+?)(?:\s{2,}|Location|\n)",
        "location":    r"Location\s+(.+?)(?:\s{2,}|Joined|\n)",
        "joined_date": r"Joined\s+([A-Za-z]+\s+\d{4})",
        "email":       r"Email\s+([\w.\-]+@[\w.\-]+)",
        "github":      r"GitHub\s+([A-Za-z0-9_\-]+)",
        "jira":        r"Jira\s+([A-Z0-9_]+)",
    }

    for field, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            setattr(meta, field, match.group(1).strip())

    lines = text.split("\n")
    for line in lines:
        line = line.strip()
        if line and len(line) < 60 and re.match(r"^[A-Z][a-z]+(?: [A-Z][a-z]+)+$", line):
            meta.name = line
            break

    if meta.name:
        name_idx = next((i for i, l in enumerate(lines) if meta.name in l), None)
        if name_idx is not None and name_idx + 1 < len(lines):
            role_line = lines[name_idx + 1].strip()
            if len(role_line) < 100:
                meta.role = role_line

    return meta

# -------------------------
# SECTION SPLITTING
# -------------------------

def split_sections(text: str) -> Dict[str, str]:
    header_pattern = re.compile(
        r"^(" + "|".join(re.escape(h) for h in SECTION_HEADERS) + r")\s*$",
        re.IGNORECASE | re.MULTILINE
    )

    sections: Dict[str, str] = {}
    positions = [(m.group(1), m.start(), m.end()) for m in header_pattern.finditer(text)]

    for i, (header, _, end) in enumerate(positions):
        next_start = positions[i + 1][1] if i + 1 < len(positions) else len(text)
        sections[header.lower()] = text[end:next_start].strip()

    return sections

# -------------------------
# SECTION-SPECIFIC PARSERS
# -------------------------

def parse_about(text: str) -> tuple[str, List[str]]:
    raw = text.strip()
    text_lower = raw.lower()
    matched_domains = []

    for domain, keywords in DOMAIN_VOCABULARY.items():
        if any(kw in text_lower for kw in keywords):
            matched_domains.append(domain)

    return raw, matched_domains

def parse_ask_me_about(text: str) -> List[str]:
    items = re.split(r"\s*[•·]\s*|\s{3,}", text)
    return [item.strip() for item in items if item.strip()]

def parse_project_block(text: str, source: str) -> ProjectEntry:
    proj = ProjectEntry()

    header_match = re.match(
        r"[•\-]?\s*(.+?)\s*\((" + DATE_RANGE_REGEX.pattern + r")[^)]*\)\s*[:\-]?\s*(.*)",
        text, re.IGNORECASE | re.DOTALL
    )

    if header_match:
        proj.project_name = header_match.group(1).strip()
        proj.date = header_match.group(2).strip()
        description = header_match.group(header_match.lastindex).strip()
    else:
        description = text.strip()

    proj.description = description

    proj.metrics = [m.group(0).strip() for m in METRIC_REGEX.finditer(description) if m.group(0).strip()]

    sentences = re.split(r"(?<=[.;])\s+", description)
    seen = set()
    for sentence in sentences:
        sentence_lower = sentence.lower()
        for domain, keywords in DOMAIN_VOCABULARY.items():
            for kw in keywords:
                if kw not in seen and re.search(rf"\b{re.escape(kw)}\b", sentence_lower):
                    seen.add(kw)
                    proj.technologies.append(TechnologyEvidence(
                        technology=kw,
                        category=None,
                        source=source,
                        evidence=sentence.strip()
                    ))

    return proj

def parse_projects(text: str, source: str) -> List[ProjectEntry]:
    raw_blocks = re.split(r"\n\s*•\s*", text)
    blocks = [b.strip() for b in raw_blocks if b.strip()]
    return [parse_project_block(block, source) for block in blocks]

def parse_skills(text: str) -> List[TechnologyEvidence]:
    skills = []

    known_labels = list(SKILL_CATEGORY_MAP.keys()) + ["languages"]
    for label in known_labels:
        text = re.sub(
            rf"(?<=[,\w])\s+({re.escape(label)}:)",
            r"\n\1",
            text,
            flags=re.IGNORECASE
        )

    category_pattern = re.compile(
        r"([A-Za-z/]+):\s*(.+?)(?=\n[A-Za-z/]+:|\Z)",
        re.DOTALL | re.IGNORECASE
    )
    for match in category_pattern.finditer(text.strip()):
        category_label = match.group(1).strip()
        items_raw = match.group(2).strip()
        category_name = SKILL_CATEGORY_MAP.get(category_label.lower(), category_label)
        items = [i.strip() for i in re.split(r",|;", items_raw) if i.strip()]
        for item in items:
            skills.append(TechnologyEvidence(
                technology=item,
                category=category_name,
                source="skills",
                evidence=None
            ))
    return skills

def parse_certifications(text: str) -> List[str]:
    items = re.split(r"\s*•\s*", text)
    return [item.strip() for item in items if len(item.strip()) > 3]

# -------------------------
# MAIN PIPELINE
# -------------------------

def process_document(file_path: str) -> str:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Document not found: {file_path}")

    raw_text = extract_text(file_path)
    if not raw_text:
        return DocumentData().model_dump_json()

    text = normalize_text(raw_text)
    data = DocumentData()

    data.metadata = extract_metadata(text)
    sections = split_sections(text)

    if "about" in sections:
        data.about_raw, data.domains = parse_about(sections["about"])

    if "ask me about" in sections:
        data.ask_me_about = parse_ask_me_about(sections["ask me about"])

    if "current projects" in sections:
        data.current_projects = parse_projects(sections["current projects"], source="current_project")

    if "past projects" in sections:
        data.past_projects = parse_projects(sections["past projects"], source="past_project")

    if "skills & tooling" in sections:
        data.skills = parse_skills(sections["skills & tooling"])

    if "certifications" in sections:
        data.certifications = parse_certifications(sections["certifications"])

    return data.model_dump_json(indent=2)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print(f"Processing: {sys.argv[1]}")
        print(process_document(sys.argv[1]))
    else:
        print("Usage: python -m app.ingestion.documents.document_pipeline <path_to_pdf>")