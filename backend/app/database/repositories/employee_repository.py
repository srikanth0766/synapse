from typing import Optional

from app.database.models import EmployeeRecord


class EmployeeRepository:
    def __init__(self, cursor):
        self.cursor = cursor

    def get_by_email(self, email: str) -> Optional[dict]:
        self.cursor.execute(
            """
            SELECT employee_id, name, email, phone, github_url, linkedin_url, role, joined_date, experience_years
            FROM employee
            WHERE email = %s
            LIMIT 1
            """,
            (email,),
        )
        return self.cursor.fetchone()

    def get_by_github_url(self, github_url: str) -> Optional[dict]:
        self.cursor.execute(
            """
            SELECT employee_id, name, email, phone, github_url, linkedin_url, role, joined_date, experience_years
            FROM employee
            WHERE github_url = %s
            LIMIT 1
            """,
            (github_url,),
        )
        return self.cursor.fetchone()

    def get_by_name(self, name: str) -> Optional[dict]:
        self.cursor.execute(
            """
            SELECT employee_id, name, email, phone, github_url, linkedin_url, role, joined_date, experience_years
            FROM employee
            WHERE LOWER(TRIM(name)) = LOWER(TRIM(%s))
            LIMIT 1
            """,
            (name,),
        )
        return self.cursor.fetchone()

    def resolve_existing(self, employee: EmployeeRecord) -> Optional[dict]:
        if employee.email and not employee.email.endswith("@placeholder.local"):
            existing = self.get_by_email(employee.email)
            if existing:
                return existing

        if employee.github_url:
            existing = self.get_by_github_url(employee.github_url)
            if existing:
                return existing

        if employee.name:
            existing = self.get_by_name(employee.name)
            if existing:
                return existing

        if employee.email:
            existing = self.get_by_email(employee.email)
            if existing:
                return existing

        return None

    def upsert(self, employee: EmployeeRecord) -> int:
        existing = self.resolve_existing(employee)
        if existing:
            self.cursor.execute(
                """
                UPDATE employee
                SET name = %s,
                    phone = COALESCE(%s, phone),
                    github_url = COALESCE(%s, github_url),
                    linkedin_url = COALESCE(%s, linkedin_url),
                    role = COALESCE(%s, role),
                    joined_date = COALESCE(%s, joined_date),
                    experience_years = COALESCE(%s, experience_years)
                WHERE employee_id = %s
                """,
                (
                    employee.name,
                    employee.phone,
                    employee.github_url,
                    employee.linkedin_url,
                    employee.role,
                    employee.joined_date,
                    employee.experience_years,
                    existing["employee_id"],
                ),
            )
            return int(existing["employee_id"])

        self.cursor.execute(
            """
            INSERT INTO employee (name, email, phone, github_url, linkedin_url, role, joined_date, experience_years)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                employee.name,
                employee.email,
                employee.phone,
                employee.github_url,
                employee.linkedin_url,
                employee.role,
                employee.joined_date,
                employee.experience_years,
            ),
        )
        return int(self.cursor.lastrowid)
