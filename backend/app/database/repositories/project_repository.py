from typing import Optional

from app.database.models import ProjectRecord, RepositoryRecord


class ProjectRepository:
    def __init__(self, cursor):
        self.cursor = cursor

    def get_by_name(self, project_name: str) -> Optional[dict]:
        self.cursor.execute(
            """
            SELECT project_id, project_name, description, team_lead_id
            FROM project
            WHERE project_name = %s
            LIMIT 1
            """,
            (project_name,),
        )
        return self.cursor.fetchone()

    def get_repository_by_url(self, url: str) -> Optional[dict]:
        self.cursor.execute(
            """
            SELECT repo_id, project_id, url, description
            FROM repository
            WHERE url = %s
            LIMIT 1
            """,
            (url,),
        )
        return self.cursor.fetchone()

    def get_or_create_project(self, project: ProjectRecord) -> int:
        existing = self.get_by_name(project.project_name)
        if existing:
            self.cursor.execute(
                """
                UPDATE project
                SET description = COALESCE(%s, description),
                    team_lead_id = COALESCE(%s, team_lead_id)
                WHERE project_id = %s
                """,
                (project.description, project.team_lead_id, existing["project_id"]),
            )
            return int(existing["project_id"])

        self.cursor.execute(
            """
            INSERT INTO project (project_name, description, team_lead_id)
            VALUES (%s, %s, %s)
            """,
            (project.project_name, project.description, project.team_lead_id),
        )
        return int(self.cursor.lastrowid)

    def get_or_create_repository(self, repository: RepositoryRecord) -> int:
        existing = self.get_repository_by_url(repository.url)
        if existing:
            self.cursor.execute(
                """
                UPDATE repository
                SET project_id = COALESCE(%s, project_id),
                    description = COALESCE(%s, description)
                WHERE repo_id = %s
                """,
                (repository.project_id, repository.description, existing["repo_id"]),
            )
            return int(existing["repo_id"])

        self.cursor.execute(
            """
            INSERT INTO repository (project_id, url, description)
            VALUES (%s, %s, %s)
            """,
            (repository.project_id, repository.url, repository.description),
        )
        return int(self.cursor.lastrowid)
