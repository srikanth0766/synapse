from typing import Optional

from app.database.models import TechnologyRecord


class TechnologyRepository:
    def __init__(self, cursor):
        self.cursor = cursor

    def get_by_name(self, technology_name: str) -> Optional[dict]:
        self.cursor.execute(
            """
            SELECT technology_id, technology_name, category
            FROM technology
            WHERE technology_name = %s
            LIMIT 1
            """,
            (technology_name,),
        )
        return self.cursor.fetchone()

    def get_or_create(self, technology: TechnologyRecord) -> int:
        existing = self.get_by_name(technology.technology_name)
        if existing:
            if technology.category and not existing["category"]:
                self.cursor.execute(
                    "UPDATE technology SET category = %s WHERE technology_id = %s",
                    (technology.category, existing["technology_id"]),
                )
            return int(existing["technology_id"])

        self.cursor.execute(
            """
            INSERT INTO technology (technology_name, category)
            VALUES (%s, %s)
            """,
            (technology.technology_name, technology.category),
        )
        return int(self.cursor.lastrowid)

    def link_employee(self, employee_id: int, technology_id: int) -> None:
        self.cursor.execute(
            """
            INSERT IGNORE INTO employee_technology (employee_id, technology_id)
            VALUES (%s, %s)
            """,
            (employee_id, technology_id),
        )
