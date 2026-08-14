import os
import re
from typing import List, Optional, Dict
import pdfplumber
import pytesseract
from pdf2image import convert_from_path
from pydantic import BaseModel, Field

# -----------------
# PYDANTIC MODELS
# -----------------

class PersonalInformation(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None

class Technology(BaseModel):
    name: str
    category: str

class Experience(BaseModel):
    company: Optional[str] = None
    role: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    responsibilities: List[str] = Field(default_factory=list)
    technologies_used: List[Technology] = Field(default_factory=list)
    domain: Optional[str] = None
    achievements: List[str] = Field(default_factory=list)
    metrics: List[str] = Field(default_factory=list)

class Project(BaseModel):
    project_name: Optional[str] = None
    date: Optional[str] = None
    technologies: List[Technology] = Field(default_factory=list)
    description: Optional[str] = None
    responsibilities: List[str] = Field(default_factory=list)
    domain: Optional[str] = None
    problems_solved: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    metrics: List[str] = Field(default_factory=list)

class Education(BaseModel):
    degree: Optional[str] = None
    institution: Optional[str] = None
    dates: Optional[str] = None
    gpa: Optional[str] = None

class Certification(BaseModel):
    certification: Optional[str] = None
    issuing_organization: Optional[str] = None

class ResumeData(BaseModel):
    personal_info: PersonalInformation = Field(default_factory=PersonalInformation)
    summary: Optional[str] = None
    primary_domains: List[str] = Field(default_factory=list)
    specializations: List[str] = Field(default_factory=list)
    skills: List[Technology] = Field(default_factory=list)
    experience: List[Experience] = Field(default_factory=list)
    projects: List[Project] = Field(default_factory=list)
    education: List[Education] = Field(default_factory=list)
    certifications: List[Certification] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)


# -----------------
# EXTRACTION LOGIC
# -----------------

# Predefined Technology Vocabulary for Deterministic Matching (With Aliases)
TECH_VOCABULARY = {
    "Language": {"python": "python", "java": "java", "javascript": "javascript", "typescript": "typescript", "c++": "c++", "c#": "c#", "go": "go", "ruby": "ruby", "rust": "rust", "php": "php"},
    "Framework": {"fastapi": "fastapi", "django": "django", "flask": "flask", "react": "react", "react.js": "react", "angular": "angular", "vue": "vue", "spring boot": "spring boot", "express": "express"},
    "Database": {"postgresql": "postgresql", "mysql": "mysql", "mongodb": "mongodb", "redis": "redis", "elasticsearch": "elasticsearch", "cassandra": "cassandra", "sqlite": "sqlite", "pgvector": "pgvector"},
    "Cloud": {"aws": "aws", "azure": "azure", "gcp": "gcp", "google cloud": "gcp", "amazon web services": "aws"},
    "DevOps": {"docker": "docker", "kubernetes": "kubernetes", "jenkins": "jenkins", "github actions": "github actions", "gitlab ci": "gitlab ci", "terraform": "terraform", "ansible": "ansible"},
    "AI": {"machine learning": "machine learning", "deep learning": "deep learning", "generative ai": "generative ai", "rag": "rag", "langchain": "langchain", "langgraph": "langgraph", "tensorflow": "tensorflow", "pytorch": "pytorch", "nlp": "nlp", "llm": "llm", "faiss": "faiss"},
    "Tool": {"jira": "jira", "git": "git", "github": "github", "bitbucket": "bitbucket", "confluence": "confluence", "linux": "linux", "playwright": "playwright"},
    "Concept": {"rest api": "rest api", "graphql": "graphql", "microservices": "microservices", "ci/cd": "ci/cd", "agile": "agile", "scrum": "scrum"}
}

SECTION_HEADERS_REGEX = re.compile(
    r"^(EXPERIENCE|WORK HISTORY|EMPLOYMENT|PROJECTS|EDUCATION|SKILLS|TECHNICAL SKILLS|CERTIFICATIONS|SUMMARY|ACHIEVEMENTS)[:]?\s*$", 
    re.IGNORECASE | re.MULTILINE
)

DATE_RANGE_REGEX = re.compile(
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*\d{4}\s*(?:-|–|to)\s*(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*\d{4}|Present)", 
    re.IGNORECASE
)

def extract_text_from_pdf(file_path: str) -> str:
    """Extracts text from a PDF and explicitly extracts hidden hyperlinks."""
    text = ""
    hyperlinks = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                # Extract hidden hyperlinks
                if page.hyperlinks:
                    for hl in page.hyperlinks:
                        if hl.get('uri'):
                            hyperlinks.append(hl['uri'])
                            
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"Warning: Failed to read PDF with pdfplumber: {e}")
        
    if not text.strip():
        try:
            images = convert_from_path(file_path)
            for image in images:
                text += pytesseract.image_to_string(image) + "\n"
        except Exception as e:
            print(f"Warning: OCR fallback failed: {e}")
            
    # Prepend hidden hyperlinks so regex can parse them during Personal Info extraction
    if hyperlinks:
        text = "\n".join(hyperlinks) + "\n\n" + text
        
    return text.strip()

def extract_personal_info(text: str) -> PersonalInformation:
    info = PersonalInformation()
    
    email_match = re.search(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
    if email_match:
        info.email = email_match.group(0)
        
    phone_match = re.search(r"\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", text)
    if phone_match:
        info.phone = phone_match.group(0)
        
    linkedin_match = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+", text)
    if linkedin_match:
        info.linkedin = linkedin_match.group(0)
        
    github_match = re.search(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_-]+", text)
    if github_match:
        info.github = github_match.group(0)
        
    lines = text.split('\n')
    for line in lines:
        cleaned = line.strip()
        if cleaned and len(cleaned) < 50 and not any(char in cleaned for char in ['@', 'http', 'www', 'linkedin', 'github']):
            info.name = cleaned
            break
            
    return info

def split_into_sections(text: str) -> Dict[str, str]:
    sections = {}
    lines = text.split('\n')
    current_section = "UNCATEGORIZED"
    section_content = []
    
    for line in lines:
        cleaned_line = line.strip()
        match = SECTION_HEADERS_REGEX.match(cleaned_line)
        if match:
            if section_content:
                sections[current_section] = "\n".join(section_content)
            current_section = match.group(1).upper()
            section_content = []
        else:
            if cleaned_line:
                section_content.append(cleaned_line)
                
    if section_content:
        sections[current_section] = "\n".join(section_content)
        
    standardized = {}
    for k, v in sections.items():
        if k in ['EXPERIENCE', 'WORK HISTORY', 'EMPLOYMENT']:
            standardized['EXPERIENCE'] = v
        elif k in ['SKILLS', 'TECHNICAL SKILLS']:
            standardized['SKILLS'] = v
        else:
            standardized[k] = v
            
    return standardized

def parse_skills(text: str) -> List[Technology]:
    found_skills = {}
    text_lower = text.lower()
    
    for category, skills in TECH_VOCABULARY.items():
        for alias, canonical in skills.items():
            if re.search(rf"\b{re.escape(alias)}\b", text_lower):
                if canonical not in found_skills:
                    found_skills[canonical] = Technology(name=canonical, category=category)
                    
    return list(found_skills.values())

def split_by_date_headers(lines: List[str]) -> List[List[str]]:
    """Splits a section into blocks by identifying date-based headers."""
    blocks = []
    current_block = []
    
    for i, line in enumerate(lines):
        if DATE_RANGE_REGEX.search(line) and len(line.strip()) < 100:
            if current_block:
                prev_line = current_block[-1]
                if len(prev_line) < 150 and not prev_line.startswith('-') and not prev_line.startswith('•'):
                    blocks.append(current_block[:-1])
                    current_block = [prev_line, line]
                    continue
            blocks.append(current_block)
            current_block = [line]
        else:
            current_block.append(line)
            
    if current_block:
        blocks.append(current_block)
        
    return [b for b in blocks if any(l.strip() for l in b)]

def process_bullet(line: str, dest_responsibilities: list, dest_metrics: list):
    """Adds line to responsibilities and conditionally copies it to metrics."""
    clean_line = line.strip('-• ')
    if not clean_line:
        return
        
    dest_responsibilities.append(clean_line)
    
    # If it contains percentages, money, or numbers followed by text (e.g. 100 soldiers), log as metric
    if '%' in clean_line or '$' in clean_line or re.search(r'\b\d+\s+[a-zA-Z]+', clean_line):
        dest_metrics.append(clean_line)

def parse_experience(text: str) -> List[Experience]:
    experiences = []
    lines = text.split('\n')
    blocks = split_by_date_headers(lines)
    
    for block in blocks:
        if not block:
            continue
            
        exp = Experience()
        header_lines = []
        body_lines = []
        
        for line in block:
            if not body_lines and not line.strip().startswith('-') and not line.strip().startswith('•'):
                header_lines.append(line.strip())
            else:
                if line.strip():
                    body_lines.append(line.strip())
                    
        if header_lines:
            header_text = " | ".join(header_lines)
            date_match = DATE_RANGE_REGEX.search(header_text)
            if date_match:
                exp.start_date = date_match.group(0)
                header_text = header_text.replace(date_match.group(0), "").strip(" |,-")
                
            parts = [p.strip() for p in re.split(r'\||,| - ', header_text) if p.strip()]
            if len(parts) >= 2:
                exp.company = parts[0]
                exp.role = parts[-1]
            elif len(parts) == 1:
                exp.company = parts[0]
                
        for line in body_lines:
            if line.startswith('-') or line.startswith('•'):
                process_bullet(line, exp.responsibilities, exp.metrics)
            else:
                # If there are paragraph descriptions
                exp.responsibilities.append(line)
                
        exp.technologies_used = parse_skills("\n".join(block))
        experiences.append(exp)
        
    return experiences

def parse_projects(text: str) -> List[Project]:
    projects = []
    lines = text.split('\n')
    blocks = split_by_date_headers(lines)
    
    # If no dates found, fallback to block splitting by heuristics
    if len(blocks) <= 1:
        blocks = []
        current_block = []
        for line in lines:
            if not line.startswith('-') and not line.startswith('•') and len(line.strip()) < 100 and current_block and current_block[-1].startswith('-'):
                blocks.append(current_block)
                current_block = [line]
            else:
                current_block.append(line)
        if current_block:
            blocks.append(current_block)
            
    for block in blocks:
        if not block:
            continue
            
        proj = Project()
        header_lines = []
        body_lines = []
        
        for line in block:
            if not body_lines and not line.strip().startswith('-') and not line.strip().startswith('•'):
                header_lines.append(line.strip())
            else:
                if line.strip():
                    body_lines.append(line.strip())
                    
        if header_lines:
            header_text = " | ".join(header_lines)
            date_match = DATE_RANGE_REGEX.search(header_text)
            if date_match:
                proj.date = date_match.group(0)
                header_text = header_text.replace(date_match.group(0), "").strip(" |,-")
            proj.project_name = header_text
            
        description_lines = []
        for line in body_lines:
            if line.startswith('-') or line.startswith('•'):
                process_bullet(line, proj.responsibilities, proj.metrics)
            else:
                description_lines.append(line)
                
        if description_lines:
            proj.description = " ".join(description_lines)
            
        proj.technologies = parse_skills("\n".join(block))
        projects.append(proj)
        
    return projects

def parse_education(text: str) -> List[Education]:
    education_list = []
    lines = text.split('\n')
    blocks = split_by_date_headers(lines)
    
    # If dates weren't on separate lines, fallback to splitting by lines
    if len(blocks) <= 1:
        blocks = [[line] for line in lines if line.strip()]
        
    for block in blocks:
        if not block:
            continue
            
        edu = Education()
        text_block = "\n".join(block)
        
        # GPA regex
        gpa_match = re.search(r"(\d+(\.\d+)?)\s*/\s*10", text_block)
        if gpa_match:
            edu.gpa = gpa_match.group(0)
            
        date_match = re.search(r"(20\d{2}|19\d{2})\s*[-to–]\s*(20\d{2}|19\d{2}|Present)", text_block, re.IGNORECASE)
        if date_match:
            edu.dates = date_match.group(0)
            
        # Remove date and gpa from block to find institution/degree
        clean_text = text_block
        if edu.gpa:
            clean_text = clean_text.replace(edu.gpa, "")
        if edu.dates:
            clean_text = clean_text.replace(edu.dates, "")
            
        parts = [p.strip() for p in re.split(r'\||,|\n', clean_text) if p.strip()]
        if len(parts) >= 2:
            edu.degree = parts[0]
            edu.institution = parts[-1]
        elif len(parts) == 1:
            edu.degree = parts[0]
            
        education_list.append(edu)
        
    # Deduplicate naive block splits
    unique_edus = []
    for e in education_list:
        if e.degree and len(e.degree) > 5:
            unique_edus.append(e)
            
    return unique_edus

def parse_certifications(text: str) -> List[Certification]:
    certs = []
    lines = text.split('\n')
    for line in lines:
        if line.strip():
            c = Certification()
            parts = [p.strip() for p in re.split(r'\||-', line) if p.strip()]
            if len(parts) >= 2:
                c.certification = parts[0]
                c.issuing_organization = parts[-1]
            else:
                c.certification = line.strip()
            certs.append(c)
    return certs

def parse_achievements(text: str) -> List[str]:
    achievements = []
    lines = text.split('\n')
    for line in lines:
        if line.strip():
            achievements.append(line.strip('-• '))
    return achievements

def parse_resume_text(text: str) -> ResumeData:
    """
    Parses the raw resume text into structured data using deterministic methods.
    """
    data = ResumeData()
    data.personal_info = extract_personal_info(text)
    
    sections = split_into_sections(text)
    
    if 'SUMMARY' in sections:
        data.summary = sections['SUMMARY'].replace('\n', ' ')
        
    if 'SKILLS' in sections:
        data.skills = parse_skills(sections['SKILLS'])
        
    if 'EXPERIENCE' in sections:
        data.experience = parse_experience(sections['EXPERIENCE'])
        
    if 'PROJECTS' in sections:
        data.projects = parse_projects(sections['PROJECTS'])
        
    if 'EDUCATION' in sections:
        data.education = parse_education(sections['EDUCATION'])
        
    if 'CERTIFICATIONS' in sections:
        data.certifications = parse_certifications(sections['CERTIFICATIONS'])
        
    if 'ACHIEVEMENTS' in sections:
        data.achievements = parse_achievements(sections['ACHIEVEMENTS'])
        
    return data

def process_resume(file_path: str) -> str:
    """
    Main deterministic pipeline function to process a resume.
    1. Extracts text and hidden hyperlinks (OCR fallback)
    2. Parses text into structured fields using regex/keywords
    3. Returns the structured JSON representation validated by Pydantic
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Resume file not found: {file_path}")
        
    raw_text = extract_text_from_pdf(file_path)
    
    if not raw_text:
        return ResumeData().model_dump_json()
        
    structured_data = parse_resume_text(raw_text)
    return structured_data.model_dump_json(indent=2)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        test_file = sys.argv[1]
        print(f"Processing: {test_file}")
        print(process_resume(test_file))
    else:
        print("Usage: python resume_pipeline.py <path_to_pdf>")