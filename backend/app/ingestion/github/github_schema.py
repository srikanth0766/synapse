from pydantic import BaseModel, Field
from typing import List, Optional

class RepoMetadata(BaseModel):
    repo_id: Optional[int] = None  # GitHub internal ID
    name: str
    full_name: str
    url: str
    description: Optional[str] = None
    owner: str
    default_branch: str
    primary_language: Optional[str] = None
    topics: List[str] = Field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class CommitRecord(BaseModel):
    sha: str
    author_github_login: Optional[str] = None
    author_name: Optional[str] = None
    author_email: Optional[str] = None
    message: str
    committed_at: Optional[str] = None
    technologies: List[str] = Field(default_factory=list)

class PullRequestRecord(BaseModel):
    pr_number: int
    title: str
    body: Optional[str] = None
    author_github_login: Optional[str] = None
    state: str  # open, closed, merged
    created_at: Optional[str] = None
    merged_at: Optional[str] = None
    changed_files: List[str] = Field(default_factory=list)
    technologies: List[str] = Field(default_factory=list)

class IssueRecord(BaseModel):
    issue_number: int
    title: str
    body: Optional[str] = None
    author_github_login: Optional[str] = None
    assignees: List[str] = Field(default_factory=list)
    labels: List[str] = Field(default_factory=list)
    state: str  # open, closed
    created_at: Optional[str] = None
    closed_at: Optional[str] = None

class ContributorSummary(BaseModel):
    github_login: str
    commits: List[CommitRecord] = Field(default_factory=list)
    pull_requests: List[PullRequestRecord] = Field(default_factory=list)
    issues: List[IssueRecord] = Field(default_factory=list)
    technologies: List[str] = Field(default_factory=list)  # deduplicated across all contributions

class GitHubIngestResult(BaseModel):
    repo: RepoMetadata
    contributors: List[ContributorSummary] = Field(default_factory=list)
