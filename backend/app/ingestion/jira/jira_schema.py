from typing import List, Optional

from pydantic import BaseModel, Field


class JiraUserRef(BaseModel):
    account_id: Optional[str] = None
    display_name: Optional[str] = None


class JiraIssueRecord(BaseModel):
    issue_key: str
    summary: str
    description: str = ""
    assignee: JiraUserRef = Field(default_factory=JiraUserRef)
    reporter: JiraUserRef = Field(default_factory=JiraUserRef)
    status: str
    created_at: Optional[str] = None
    resolved_at: Optional[str] = None
    project_key: Optional[str] = None
    project_name: Optional[str] = None
    labels: List[str] = Field(default_factory=list)
    technologies: List[str] = Field(default_factory=list)


class JiraEmployeeResult(BaseModel):
    employee_email: str
    jira_account_id: Optional[str] = None
    jira_display_name: Optional[str] = None
    issues: List[JiraIssueRecord] = Field(default_factory=list)
    technologies: List[str] = Field(default_factory=list)


class JiraIngestResult(BaseModel):
    employee: JiraEmployeeResult
