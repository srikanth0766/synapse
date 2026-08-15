from typing import Optional

from app.database.models import JiraIssueRecord


class JiraRepository:
    def __init__(self, cursor):
        self.cursor = cursor

    def get_by_issue_key(self, employee_id: int, issue_key: str) -> Optional[dict]:
        self.cursor.execute(
            """
            SELECT jira_id, employee_id, issue_key
            FROM jira_issue
            WHERE employee_id = %s AND issue_key = %s
            LIMIT 1
            """,
            (employee_id, issue_key),
        )
        return self.cursor.fetchone()

    def upsert(self, issue: JiraIssueRecord) -> int:
        existing = self.get_by_issue_key(issue.employee_id, issue.issue_key)
        if existing:
            self.cursor.execute(
                """
                UPDATE jira_issue
                SET summary = %s,
                    description = %s,
                    issued_at = %s,
                    resolved_at = %s,
                    status = %s
                WHERE jira_id = %s
                """,
                (
                    issue.summary,
                    issue.description,
                    issue.issued_at,
                    issue.resolved_at,
                    issue.status,
                    existing["jira_id"],
                ),
            )
            return int(existing["jira_id"])

        self.cursor.execute(
            """
            INSERT INTO jira_issue (employee_id, issue_key, summary, description, issued_at, resolved_at, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                issue.employee_id,
                issue.issue_key,
                issue.summary,
                issue.description,
                issue.issued_at,
                issue.resolved_at,
                issue.status,
            ),
        )
        return int(self.cursor.lastrowid)
