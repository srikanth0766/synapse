from app.database.models import CodeContributionRecord


class GitHubRepository:
    def __init__(self, cursor):
        self.cursor = cursor

    def insert_code_contribution(self, contribution: CodeContributionRecord) -> int:
        self.cursor.execute(
            """
            INSERT INTO code_contribution (employee_id, repo_id, technology_id, commit_message, commit_date)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                contribution.employee_id,
                contribution.repo_id,
                contribution.technology_id,
                contribution.commit_message,
                contribution.commit_date,
            ),
        )
        return int(self.cursor.lastrowid)
