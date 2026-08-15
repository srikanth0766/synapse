from app.database.models import DocumentRecord


class DocumentRepository:
    def __init__(self, cursor):
        self.cursor = cursor

    def insert(self, document: DocumentRecord) -> int:
        self.cursor.execute(
            """
            INSERT INTO document (employee_id, title, url, document_type, extracted_text)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                document.employee_id,
                document.title,
                document.url,
                document.document_type,
                document.extracted_text,
            ),
        )
        return int(self.cursor.lastrowid)
