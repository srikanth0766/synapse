import argparse

from app.database.persistence import PersistenceService
from app.ingestion.documents.document_pipeline import extract_text, normalize_text, process_document
from app.ingestion.github.github_pipeline import ingest_github_repo
from app.ingestion.jira.jira_pipeline import ingest_jira_user
from app.ingestion.resume.resume_pipeline import extract_text_from_pdf, process_resume


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run ingestion pipelines and persist their output to MySQL.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    resume_parser = subparsers.add_parser("resume", help="Process a resume PDF and store it.")
    resume_parser.add_argument("file_path", help="Path to the resume PDF")

    document_parser = subparsers.add_parser("document", help="Process an internal document PDF and store it.")
    document_parser.add_argument("file_path", help="Path to the document PDF")
    document_parser.add_argument("--url", dest="document_url", help="Optional source URL for the document")

    jira_parser = subparsers.add_parser("jira", help="Fetch Jira data by employee email and store it.")
    jira_parser.add_argument("employee_email", help="Employee email to look up in Jira")

    github_parser = subparsers.add_parser("github", help="Fetch GitHub repository data and store it.")
    github_parser.add_argument("repo_url", help="GitHub repo URL or owner/repo")

    return parser


def run_resume(service: PersistenceService, file_path: str) -> int:
    extracted_text = extract_text_from_pdf(file_path)
    result_json = process_resume(file_path)
    return service.store_resume_pipeline_output(file_path, extracted_text, result_json)


def run_document(service: PersistenceService, file_path: str, document_url: str | None) -> int:
    extracted_text = normalize_text(extract_text(file_path))
    result_json = process_document(file_path)
    return service.store_document_pipeline_output(
        file_path,
        extracted_text,
        result_json,
        document_url=document_url,
    )


def run_jira(service: PersistenceService, employee_email: str) -> int:
    result_json = ingest_jira_user(employee_email)
    return service.store_jira_pipeline_output(result_json)


def run_github(service: PersistenceService, repo_url: str) -> int:
    result_json = ingest_github_repo(repo_url)
    return service.store_github_pipeline_output(result_json)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    service = PersistenceService()

    if args.command == "resume":
        employee_id = run_resume(service, args.file_path)
        print(f"Stored resume data for employee_id={employee_id}")
        return

    if args.command == "document":
        employee_id = run_document(service, args.file_path, args.document_url)
        print(f"Stored document data for employee_id={employee_id}")
        return

    if args.command == "jira":
        employee_id = run_jira(service, args.employee_email)
        print(f"Stored Jira data for employee_id={employee_id}")
        return

    if args.command == "github":
        employee_id = run_github(service, args.repo_url)
        print(f"Stored GitHub data; last employee_id touched={employee_id}")
        return

    parser.error(f"Unsupported command: {args.command}")


if __name__ == "__main__":
    main()
