from app.database.models import ResumeRecord


class ResumeRepository:
    def __init__(self, cursor):
        self.cursor = cursor

    def insert(self, resume: ResumeRecord) -> int:
        self.cursor.execute(
            """
            INSERT INTO resume (employee_id, file_path, extracted_text)
            VALUES (%s, %s, %s)
            """,
            (resume.employee_id, resume.file_path, resume.extracted_text),
        )
        return int(self.cursor.lastrowid)
