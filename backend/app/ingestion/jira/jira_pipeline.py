import re
import requests
from typing import List, Dict, Optional

from .jira_schema import JiraEmployeeResult, JiraIngestResult, JiraIssueRecord, JiraUserRef


JIRA_API_BASE = "/rest/api/3"

SEARCH_FIELDS = [
    "summary",
    "description",
    "assignee",
    "reporter",
    "status",
    "created",
    "resolutiondate",
    "project",
    "labels",
]

TECH_VOCABULARY: Dict[str, str] = {
    "python": "Python",
    "java": "Java",
    "sql": "SQL",
    "fastapi": "FastAPI",
    "django": "Django",
    "spring boot": "Spring Boot",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "aws": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "kafka": "Kafka",
    "machine learning": "Machine Learning",
    "rag": "RAG",
    "langchain": "LangChain",
    "pytorch": "PyTorch",
}


class JiraClient:
    def __init__(
        self,
        base_url: Optional[str] = None,
        email: Optional[str] = None,
        api_token: Optional[str] = None,
    ):
        self.base_url = (base_url or os.getenv("JIRA_BASE_URL", "")).rstrip("/")
        self.email = email or os.getenv("JIRA_EMAIL")
        self.api_token = api_token or os.getenv("JIRA_API_TOKEN")
        self.session = requests.Session()
        self.session.auth = (self.email, self.api_token)
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
        })

        if not self.base_url:
            raise ValueError("JIRA_BASE_URL is required.")
        if not self.email or not self.api_token:
            raise ValueError("JIRA_EMAIL and JIRA_API_TOKEN are required.")

    def _get(self, path: str, params: Optional[dict] = None) -> dict | list:
        try:
            response = self.session.get(f"{self.base_url}{path}", params=params, timeout=20)
            if response.status_code == 404:
                raise RuntimeError(f"Jira resource not found: {path}")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise RuntimeError(f"Jira API error for {path}: {e}") from e

    def search_users(self, query: str) -> List[dict]:
        data = self._get(f"{JIRA_API_BASE}/user/search", params={"query": query})
        return data if isinstance(data, list) else []

    def search_issues(self, jql: str, fields: List[str], max_pages: int = 5) -> List[dict]:
        results = []
        start_at = 0
        page = 1

        while page <= max_pages:
            data = self._get(
                f"{JIRA_API_BASE}/search",
                params={
                    "jql": jql,
                    "fields": ",".join(fields),
                    "startAt": start_at,
                    "maxResults": 100,
                },
            )
            if not data:
                break

            issues = data.get("issues", [])
            results.extend(issues)
            if len(issues) < 100:
                break

            start_at += len(issues)
            page += 1

        return results


def infer_from_text(text: str) -> List[str]:
    if not text:
        return []
    text_lower = text.lower()
    found = set()
    for keyword, tech in TECH_VOCABULARY.items():
        if re.search(rf"\b{re.escape(keyword)}\b", text_lower):
            found.add(tech)
    return list(found)


def extract_description(value: object) -> str:
    if isinstance(value, str):
        return value
    if not isinstance(value, dict):
        return ""

    parts: List[str] = []
    append_text_parts(value.get("content", []), parts)
    return " ".join(part.strip() for part in parts if part.strip())


def append_text_parts(nodes: List[dict], parts: List[str]) -> None:
    for node in nodes:
        text = node.get("text")
        if isinstance(text, str):
            parts.append(text)
        child_nodes = node.get("content") or []
        if isinstance(child_nodes, list):
            append_text_parts(child_nodes, parts)


def fetch_jira_user(client: JiraClient, employee_email: str) -> Optional[dict]:
    users = client.search_users(employee_email)
    employee_email_lower = employee_email.strip().lower()

    for user in users:
        if (user.get("emailAddress") or "").lower() == employee_email_lower:
            return user

    for user in users:
        if employee_email_lower in (user.get("displayName") or "").lower():
            return user

    if users:
        return users[0]

    raise ValueError(f"No Jira user found for email: {employee_email}")


def parse_issue(issue: dict) -> JiraIssueRecord:
    fields = issue.get("fields", {})
    assignee = fields.get("assignee") or {}
    reporter = fields.get("reporter") or {}
    status = fields.get("status") or {}
    project = fields.get("project") or {}
    labels = [label for label in (fields.get("labels") or []) if label]
    description = extract_description(fields.get("description"))
    summary = fields.get("summary") or ""
    technologies = infer_from_text(" ".join([summary, description, " ".join(labels)]))

    return JiraIssueRecord(
        issue_key=issue.get("key", ""),
        summary=summary,
        description=description,
        assignee=JiraUserRef(
            account_id=assignee.get("accountId"),
            display_name=assignee.get("displayName"),
        ),
        reporter=JiraUserRef(
            account_id=reporter.get("accountId"),
            display_name=reporter.get("displayName"),
        ),
        status=status.get("name", ""),
        created_at=fields.get("created"),
        resolved_at=fields.get("resolutiondate"),
        project_key=project.get("key"),
        project_name=project.get("name"),
        labels=labels,
        technologies=technologies,
    )


def fetch_issues_for_user(client: JiraClient, employee_email: str) -> tuple[Optional[dict], List[JiraIssueRecord]]:
    user = fetch_jira_user(client, employee_email)
    account_id = user.get("accountId")
    if not account_id:
        raise ValueError(f"Jira user for {employee_email} is missing an accountId.")

    jql = f'assignee = "{account_id}" OR reporter = "{account_id}" ORDER BY updated DESC'
    raw_issues = client.search_issues(jql=jql, fields=SEARCH_FIELDS)
    return user, [parse_issue(issue) for issue in raw_issues]


def ingest_jira_user(
    employee_email: str,
    jira_base_url: Optional[str] = None,
    jira_email: Optional[str] = None,
    jira_api_token: Optional[str] = None,
) -> str:
    """
    Ingests Jira issues for a single employee email.
    Returns the structured JiraIngestResult as a JSON string.
    """
    client = JiraClient(
        base_url=jira_base_url,
        email=jira_email,
        api_token=jira_api_token,
    )

    print(f"Finding Jira user for {employee_email}...")
    user, issues = fetch_issues_for_user(client, employee_email)
    all_techs = set()
    for issue in issues:
        all_techs.update(issue.technologies)

    result = JiraIngestResult(employee=JiraEmployeeResult(
        employee_email=employee_email,
        jira_account_id=user.get("accountId") if user else None,
        jira_display_name=user.get("displayName") if user else None,
        issues=issues,
        technologies=sorted(all_techs),
    ))
    return result.model_dump_json(indent=2)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        email = sys.argv[1]
        print(f"Ingesting Jira activity for: {email}")
        print(ingest_jira_user(email))
    else:
        print("Usage: python -m app.ingestion.jira.jira_pipeline <employee_email>")
