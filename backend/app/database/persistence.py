from datetime import date, datetime
from typing import Optional

from app.database.connection import db_cursor
from app.database.models import (
    CodeContributionRecord,
    DocumentRecord,
    EmployeeRecord,
    JiraIssueRecord as JiraIssueDbRecord,
    ProjectRecord,
    RepositoryRecord,
    ResumeRecord,
    TechnologyRecord,
)
from app.database.repositories import (
    DocumentRepository,
    EmployeeRepository,
    GitHubRepository,
    JiraRepository,
    ProjectRepository,
    ResumeRepository,
    TechnologyRepository,
)
from app.ingestion.documents.document_schema import DocumentData
from app.ingestion.github.github_schema import GitHubIngestResult
from app.ingestion.jira.jira_schema import JiraIngestResult
from app.ingestion.resume.resume_pipeline import ResumeData


class PersistenceService:
    def _upsert_employee(self, employee_repo: EmployeeRepository, employee: EmployeeRecord) -> int:
        return employee_repo.upsert(employee)

    def store_resume_result(self, file_path: str, extracted_text: str, result_json: str) -> int:
        data = ResumeData.model_validate_json(result_json)

        with db_cursor(dictionary=True) as (_, cursor):
            employee_repo = EmployeeRepository(cursor)
            resume_repo = ResumeRepository(cursor)
            technology_repo = TechnologyRepository(cursor)
            project_repo = ProjectRepository(cursor)

            employee_id = self._upsert_employee(employee_repo, EmployeeRecord(
                name=data.personal_info.name or self._name_from_email(data.personal_info.email),
                email=data.personal_info.email or self._placeholder_email(file_path, "resume"),
                phone=data.personal_info.phone,
                github_url=data.personal_info.github,
                linkedin_url=data.personal_info.linkedin,
            ))

            resume_repo.insert(ResumeRecord(
                employee_id=employee_id,
                file_path=file_path,
                extracted_text=extracted_text,
            ))

            for skill in data.skills:
                technology_id = technology_repo.get_or_create(TechnologyRecord(
                    technology_name=self._normalize_name(skill.name),
                    category=skill.category,
                ))
                technology_repo.link_employee(employee_id, technology_id)

            for project in data.projects:
                if project.project_name:
                    project_repo.get_or_create_project(ProjectRecord(
                        project_name=project.project_name,
                        description=project.description,
                        team_lead_id=employee_id,
                    ))
                for tech in project.technologies:
                    technology_id = technology_repo.get_or_create(TechnologyRecord(
                        technology_name=self._normalize_name(tech.name),
                        category=tech.category,
                    ))
                    technology_repo.link_employee(employee_id, technology_id)

            for experience in data.experience:
                for tech in experience.technologies_used:
                    technology_id = technology_repo.get_or_create(TechnologyRecord(
                        technology_name=self._normalize_name(tech.name),
                        category=tech.category,
                    ))
                    technology_repo.link_employee(employee_id, technology_id)

            return employee_id

    def store_document_result(
        self,
        file_path: str,
        extracted_text: str,
        result_json: str,
        document_url: Optional[str] = None,
    ) -> int:
        data = DocumentData.model_validate_json(result_json)

        with db_cursor(dictionary=True) as (_, cursor):
            employee_repo = EmployeeRepository(cursor)
            document_repo = DocumentRepository(cursor)
            technology_repo = TechnologyRepository(cursor)
            project_repo = ProjectRepository(cursor)

            employee_id = self._upsert_employee(employee_repo, EmployeeRecord(
                name=data.metadata.name or self._name_from_email(data.metadata.email),
                email=data.metadata.email or self._placeholder_email(file_path, "document"),
                github_url=self._github_url_from_handle(data.metadata.github),
                role=data.metadata.role,
                joined_date=self._parse_date(data.metadata.joined_date),
            ))

            document_repo.insert(DocumentRecord(
                employee_id=employee_id,
                title=data.metadata.name or file_path.rsplit("/", 1)[-1],
                url=document_url,
                document_type="internal_document",
                extracted_text=extracted_text,
            ))

            for skill in data.skills:
                technology_id = technology_repo.get_or_create(TechnologyRecord(
                    technology_name=self._normalize_name(skill.technology),
                    category=skill.category,
                ))
                technology_repo.link_employee(employee_id, technology_id)

            for project in data.current_projects + data.past_projects:
                if project.project_name:
                    project_repo.get_or_create_project(ProjectRecord(
                        project_name=project.project_name,
                        description=project.description,
                        team_lead_id=employee_id,
                    ))
                for tech in project.technologies:
                    technology_id = technology_repo.get_or_create(TechnologyRecord(
                        technology_name=self._normalize_name(tech.technology),
                        category=tech.category,
                    ))
                    technology_repo.link_employee(employee_id, technology_id)

            return employee_id

    def store_jira_result(self, result_json: str) -> int:
        data = JiraIngestResult.model_validate_json(result_json)
        if not data.employee.issues:
            raise ValueError(
                f"No Jira issues found for {data.employee.employee_email}; skipping persistence."
            )

        with db_cursor(dictionary=True) as (_, cursor):
            employee_repo = EmployeeRepository(cursor)
            jira_repo = JiraRepository(cursor)
            technology_repo = TechnologyRepository(cursor)

            employee_id = self._upsert_employee(employee_repo, EmployeeRecord(
                name=data.employee.jira_display_name or self._name_from_email(data.employee.employee_email),
                email=data.employee.employee_email,
            ))

            for issue in data.employee.issues:
                jira_repo.upsert(JiraIssueDbRecord(
                    employee_id=employee_id,
                    issue_key=issue.issue_key,
                    summary=issue.summary,
                    description=issue.description,
                    issued_at=self._parse_datetime(issue.created_at),
                    resolved_at=self._parse_datetime(issue.resolved_at),
                    status=issue.status,
                ))

                for tech_name in issue.technologies:
                    technology_id = technology_repo.get_or_create(TechnologyRecord(
                        technology_name=self._normalize_name(tech_name),
                        category=None,
                    ))
                    technology_repo.link_employee(employee_id, technology_id)

            return employee_id

    def store_github_result(self, result_json: str) -> int:
        data = GitHubIngestResult.model_validate_json(result_json)

        with db_cursor(dictionary=True) as (_, cursor):
            employee_repo = EmployeeRepository(cursor)
            project_repo = ProjectRepository(cursor)
            github_repo = GitHubRepository(cursor)
            technology_repo = TechnologyRepository(cursor)

            project_id = project_repo.get_or_create_project(ProjectRecord(
                project_name=data.repo.name,
                description=data.repo.description,
                team_lead_id=None,
            ))
            repo_id = project_repo.get_or_create_repository(RepositoryRecord(
                project_id=project_id,
                url=data.repo.url,
                description=data.repo.description,
            ))

            last_employee_id = 0
            for contributor in data.contributors:
                github_url = f"https://github.com/{contributor.github_login}" if contributor.github_login else None
                employee = employee_repo.get_by_github_url(github_url) if github_url else None
                if employee:
                    employee_id = int(employee["employee_id"])
                else:
                    employee_id = self._upsert_employee(employee_repo, EmployeeRecord(
                        name=contributor.github_login,
                        email=self._placeholder_email(contributor.github_login, "github"),
                        github_url=github_url,
                    ))
                last_employee_id = employee_id

                for tech_name in contributor.technologies:
                    technology_id = technology_repo.get_or_create(TechnologyRecord(
                        technology_name=self._normalize_name(tech_name),
                        category=None,
                    ))
                    technology_repo.link_employee(employee_id, technology_id)

                for commit in contributor.commits:
                    technology_id = None
                    if commit.technologies:
                        technology_id = technology_repo.get_or_create(TechnologyRecord(
                            technology_name=self._normalize_name(commit.technologies[0]),
                            category=None,
                        ))
                        technology_repo.link_employee(employee_id, technology_id)

                    github_repo.insert_code_contribution(CodeContributionRecord(
                        employee_id=employee_id,
                        repo_id=repo_id,
                        technology_id=technology_id,
                        commit_message=commit.message,
                        commit_date=self._parse_datetime(commit.committed_at),
                    ))

            return last_employee_id

    def store_resume_pipeline_output(self, file_path: str, extracted_text: str, result_json: str) -> int:
        return self.store_resume_result(file_path, extracted_text, result_json)

    def store_document_pipeline_output(self, file_path: str, extracted_text: str, result_json: str, document_url: Optional[str] = None) -> int:
        return self.store_document_result(file_path, extracted_text, result_json, document_url=document_url)

    def store_jira_pipeline_output(self, result_json: str) -> int:
        return self.store_jira_result(result_json)

    def store_github_pipeline_output(self, result_json: str) -> int:
        return self.store_github_result(result_json)

    @staticmethod
    def _normalize_name(value: str) -> str:
        return value.strip()

    @staticmethod
    def _github_url_from_handle(handle: Optional[str]) -> Optional[str]:
        if not handle:
            return None
        if handle.startswith("http://") or handle.startswith("https://"):
            return handle
        return f"https://github.com/{handle}"

    @staticmethod
    def _name_from_email(email: Optional[str]) -> str:
        if not email:
            return "Unknown"
        local_part = email.split("@", 1)[0]
        return " ".join(part.capitalize() for part in local_part.replace(".", " ").replace("_", " ").split())

    @staticmethod
    def _placeholder_email(seed: str, source: str) -> str:
        safe_seed = "".join(ch.lower() if ch.isalnum() else "." for ch in seed).strip(".")
        email = f"{safe_seed}.{source}@placeholder.local"
        return email[:255]

    @staticmethod
    def _parse_datetime(value: Optional[str]) -> Optional[datetime]:
        if not value:
            return None
        normalized = value.replace("Z", "+00:00")
        try:
            return datetime.fromisoformat(normalized)
        except ValueError:
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue
        return None

    @staticmethod
    def _parse_date(value: Optional[str]) -> Optional[date]:
        if not value:
            return None
        for fmt in ("%b %Y", "%B %Y", "%Y-%m-%d"):
            try:
                parsed = datetime.strptime(value, fmt)
                return parsed.date().replace(day=1)
            except ValueError:
                continue
        return None
