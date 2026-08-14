from pydantic import BaseModel, Field
from typing import List, Optional

class EmployeeMetadata(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    employee_id: Optional[str] = None
    team: Optional[str] = None
    manager: Optional[str] = None
    location: Optional[str] = None
    joined_date: Optional[str] = None
    email: Optional[str] = None
    github: Optional[str] = None
    jira: Optional[str] = None

class TechnologyEvidence(BaseModel):
    technology: str
    category: Optional[str] = None
    source: str  # e.g. "current_project", "skills", "about"
    evidence: Optional[str] = None  # original sentence where tech appeared

class ProjectEntry(BaseModel):
    project_name: Optional[str] = None
    date: Optional[str] = None
    description: Optional[str] = None
    technologies: List[TechnologyEvidence] = Field(default_factory=list)
    metrics: List[str] = Field(default_factory=list)

class DocumentData(BaseModel):
    metadata: EmployeeMetadata = Field(default_factory=EmployeeMetadata)
    about_raw: Optional[str] = None
    domains: List[str] = Field(default_factory=list)
    ask_me_about: List[str] = Field(default_factory=list)
    current_projects: List[ProjectEntry] = Field(default_factory=list)
    past_projects: List[ProjectEntry] = Field(default_factory=list)
    skills: List[TechnologyEvidence] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
