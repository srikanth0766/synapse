import os
import re
import time
import requests
from typing import List, Dict, Optional

from .github_schema import (
    GitHubIngestResult, RepoMetadata, ContributorSummary,
    CommitRecord, PullRequestRecord, IssueRecord
)

# --------------------------
# CONFIG
# --------------------------

GITHUB_API_BASE = "https://api.github.com"

# Maps file extensions to technology names
FILE_TECH_MAP: Dict[str, str] = {
    ".py":         "Python",
    ".java":       "Java",
    ".js":         "JavaScript",
    ".ts":         "TypeScript",
    ".tsx":        "TypeScript",
    ".jsx":        "JavaScript",
    ".go":         "Go",
    ".rs":         "Rust",
    ".cpp":        "C++",
    ".c":          "C",
    ".cs":         "C#",
    ".rb":         "Ruby",
    ".php":        "PHP",
    ".sql":        "SQL",
    "Dockerfile":  "Docker",
    ".yml":        "YAML",
    ".yaml":       "YAML",
    ".tf":         "Terraform",
    ".sh":         "Shell",
}

# Keywords in commit messages / PR titles that indicate specific technologies
KEYWORD_TECH_MAP: Dict[str, str] = {
    "redis":        "Redis",
    "kafka":        "Kafka",
    "postgres":     "PostgreSQL",
    "postgresql":   "PostgreSQL",
    "mysql":        "MySQL",
    "mongodb":      "MongoDB",
    "docker":       "Docker",
    "kubernetes":   "Kubernetes",
    "fastapi":      "FastAPI",
    "django":       "Django",
    "flask":        "Flask",
    "react":        "React",
    "grpc":         "gRPC",
    "aws":          "AWS",
    "langchain":    "LangChain",
    "langgraph":    "LangGraph",
    "faiss":        "FAISS",
    "rag":          "RAG",
    "machine learning": "Machine Learning",
    "deep learning":    "Deep Learning",
    "pytorch":      "PyTorch",
    "tensorflow":   "TensorFlow",
    "elasticsearch":"Elasticsearch",
}

# --------------------------
# GITHUB API CLIENT
# --------------------------

class GitHubClient:
    def __init__(self, token: Optional[str] = None):
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        if self.token:
            self.session.headers["Authorization"] = f"Bearer {self.token}"

    def _get(self, url: str, params: Optional[dict] = None) -> dict | list | None:
        try:
            response = self.session.get(url, params=params, timeout=15)
            if response.status_code == 403:
                # Rate limited — wait and retry once
                reset_time = int(response.headers.get("X-RateLimit-Reset", time.time() + 60))
                wait = max(0, reset_time - int(time.time())) + 1
                print(f"Rate limited. Waiting {wait}s...")
                time.sleep(wait)
                response = self.session.get(url, params=params, timeout=15)
            if response.status_code == 404:
                print(f"Not found: {url}")
                return None
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"GitHub API error for {url}: {e}")
            return None

    def paginate(self, url: str, params: Optional[dict] = None, max_pages: int = 5) -> list:
        params = params or {}
        params["per_page"] = 100
        results = []
        page = 1
        while page <= max_pages:
            params["page"] = page
            data = self._get(url, params)
            if not data:
                break
            if isinstance(data, list):
                results.extend(data)
                if len(data) < 100:
                    break
            else:
                # Some endpoints return a dict with 'items'
                items = data.get("items", [])
                results.extend(items)
                if len(items) < 100:
                    break
            page += 1
        return results

# --------------------------
# TECHNOLOGY INFERENCE
# --------------------------

def infer_from_text(text: str) -> List[str]:
    """Infer technologies from commit messages, PR titles/bodies, or issue text."""
    if not text:
        return []
    text_lower = text.lower()
    found = set()
    for keyword, tech in KEYWORD_TECH_MAP.items():
        if re.search(rf"\b{re.escape(keyword)}\b", text_lower):
            found.add(tech)
    return list(found)

def infer_from_files(filenames: List[str]) -> List[str]:
    """Infer technologies from changed file names/extensions."""
    found = set()
    for f in filenames:
        basename = os.path.basename(f)
        if basename in FILE_TECH_MAP:
            found.add(FILE_TECH_MAP[basename])
            continue
        _, ext = os.path.splitext(basename)
        if ext in FILE_TECH_MAP:
            found.add(FILE_TECH_MAP[ext])
    return list(found)

# --------------------------
# SECTION PARSERS
# --------------------------

def fetch_repo_metadata(client: GitHubClient, owner: str, repo: str) -> Optional[RepoMetadata]:
    data = client._get(f"{GITHUB_API_BASE}/repos/{owner}/{repo}")
    if not data:
        return None
    return RepoMetadata(
        repo_id=data.get("id"),
        name=data.get("name", ""),
        full_name=data.get("full_name", ""),
        url=data.get("html_url", ""),
        description=data.get("description"),
        owner=data.get("owner", {}).get("login", ""),
        default_branch=data.get("default_branch", "main"),
        primary_language=data.get("language"),
        topics=data.get("topics", []),
        created_at=data.get("created_at"),
        updated_at=data.get("updated_at"),
    )

def fetch_commits(client: GitHubClient, owner: str, repo: str) -> Dict[str, List[CommitRecord]]:
    """Returns a dict mapping github_login → list of CommitRecords."""
    raw = client.paginate(f"{GITHUB_API_BASE}/repos/{owner}/{repo}/commits")
    by_contributor: Dict[str, List[CommitRecord]] = {}

    for item in raw:
        commit_data = item.get("commit", {})
        author_info = item.get("author") or {}
        login = author_info.get("login") or commit_data.get("author", {}).get("name", "unknown")
        message = commit_data.get("message", "")

        record = CommitRecord(
            sha=item.get("sha", ""),
            author_github_login=login,
            author_name=commit_data.get("author", {}).get("name"),
            author_email=commit_data.get("author", {}).get("email"),
            message=message,
            committed_at=commit_data.get("author", {}).get("date"),
            technologies=infer_from_text(message),
        )
        by_contributor.setdefault(login, []).append(record)

    return by_contributor

def fetch_pull_requests(client: GitHubClient, owner: str, repo: str) -> Dict[str, List[PullRequestRecord]]:
    raw = client.paginate(
        f"{GITHUB_API_BASE}/repos/{owner}/{repo}/pulls",
        params={"state": "all"}
    )
    by_contributor: Dict[str, List[PullRequestRecord]] = {}

    for item in raw:
        author = item.get("user") or {}
        login = author.get("login", "unknown")
        title = item.get("title", "")
        body = item.get("body") or ""

        # Changed files require a separate API call per PR; fetch only if PR has ≤ 30 changed files
        changed_files = []
        if item.get("changed_files", 0) <= 30:
            files_data = client._get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/pulls/{item['number']}/files"
            ) or []
            changed_files = [f.get("filename", "") for f in files_data]

        techs = list(set(infer_from_text(title + " " + body) + infer_from_files(changed_files)))

        record = PullRequestRecord(
            pr_number=item.get("number", 0),
            title=title,
            body=body[:500] if body else None,  # cap body length stored
            author_github_login=login,
            state=item.get("state", ""),
            created_at=item.get("created_at"),
            merged_at=item.get("merged_at"),
            changed_files=changed_files,
            technologies=techs,
        )
        by_contributor.setdefault(login, []).append(record)

    return by_contributor

def fetch_issues(client: GitHubClient, owner: str, repo: str) -> Dict[str, List[IssueRecord]]:
    # GitHub issues endpoint also returns PRs; filter them out
    raw = client.paginate(
        f"{GITHUB_API_BASE}/repos/{owner}/{repo}/issues",
        params={"state": "all"}
    )
    by_contributor: Dict[str, List[IssueRecord]] = {}

    for item in raw:
        if item.get("pull_request"):
            continue  # skip — already handled in fetch_pull_requests
        author = item.get("user") or {}
        login = author.get("login", "unknown")

        record = IssueRecord(
            issue_number=item.get("number", 0),
            title=item.get("title", ""),
            body=(item.get("body") or "")[:500],
            author_github_login=login,
            assignees=[a.get("login") for a in item.get("assignees", []) if a.get("login")],
            labels=[l.get("name") for l in item.get("labels", []) if l.get("name")],
            state=item.get("state", ""),
            created_at=item.get("created_at"),
            closed_at=item.get("closed_at"),
        )
        by_contributor.setdefault(login, []).append(record)

    return by_contributor

# --------------------------
# MAIN PIPELINE
# --------------------------

def ingest_github_repo(repo_url: str, github_token: Optional[str] = None) -> str:
    """
    Ingests a public or private GitHub repository.
    repo_url: e.g. "https://github.com/owner/repo" or "owner/repo"
    Returns the structured GitHubIngestResult as a JSON string.
    """
    # Parse owner/repo from URL or shorthand
    match = re.search(r"(?:github\.com/)?([^/]+)/([^/]+?)(?:\.git)?$", repo_url.strip())
    if not match:
        raise ValueError(f"Could not parse owner/repo from: {repo_url}")
    owner, repo = match.group(1), match.group(2)

    client = GitHubClient(token=github_token)

    print(f"Fetching metadata for {owner}/{repo}...")
    metadata = fetch_repo_metadata(client, owner, repo)
    if not metadata:
        raise RuntimeError(f"Repository {owner}/{repo} not found or inaccessible.")

    print("Fetching commits...")
    commits_by_user = fetch_commits(client, owner, repo)

    print("Fetching pull requests...")
    prs_by_user = fetch_pull_requests(client, owner, repo)

    print("Fetching issues...")
    issues_by_user = fetch_issues(client, owner, repo)

    # Merge all contributor data
    all_logins = set(commits_by_user) | set(prs_by_user) | set(issues_by_user)
    contributors: List[ContributorSummary] = []

    for login in all_logins:
        commits = commits_by_user.get(login, [])
        prs = prs_by_user.get(login, [])
        issues = issues_by_user.get(login, [])

        # Deduplicate technologies across all contribution types
        all_techs: set = set()
        for c in commits:
            all_techs.update(c.technologies)
        for pr in prs:
            all_techs.update(pr.technologies)

        contributors.append(ContributorSummary(
            github_login=login,
            commits=commits,
            pull_requests=prs,
            issues=issues,
            technologies=sorted(all_techs),
        ))

    result = GitHubIngestResult(repo=metadata, contributors=contributors)
    return result.model_dump_json(indent=2)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        url = sys.argv[1]
        print(f"Ingesting: {url}")
        print(ingest_github_repo(url))
    else:
        print("Usage: python -m app.ingestion.github.github_pipeline <repo_url>")
