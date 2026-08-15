from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional


@dataclass
class EmployeeRecord:
    name: str
    email: str
    phone: Optional[str] = None
    github_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    role: Optional[str] = None
    joined_date: Optional[date] = None
    experience_years: Optional[float] = None


@dataclass
class ResumeRecord:
    employee_id: int
    file_path: str
    extracted_text: str


@dataclass
class DocumentRecord:
    employee_id: int
    title: Optional[str]
    url: Optional[str]
    document_type: Optional[str]
    extracted_text: str


@dataclass
class TechnologyRecord:
    technology_name: str
    category: Optional[str] = None


@dataclass
class ProjectRecord:
    project_name: str
    description: Optional[str] = None
    team_lead_id: Optional[int] = None


@dataclass
class RepositoryRecord:
    project_id: Optional[int]
    url: str
    description: Optional[str] = None


@dataclass
class CodeContributionRecord:
    employee_id: int
    repo_id: Optional[int]
    technology_id: Optional[int]
    commit_message: str
    commit_date: Optional[datetime] = None


@dataclass
class JiraIssueRecord:
    employee_id: int
    issue_key: str
    summary: str
    description: str
    issued_at: Optional[datetime]
    resolved_at: Optional[datetime]
    status: str
