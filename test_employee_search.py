import logging
import sqlite3
import unittest

from employee_search import (
    AuthenticatedEmployee,
    SearchStatus,
    create_sample_database,
    insert_sample_employees,
    search_employees,
)


class EmployeeSearchTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        create_sample_database(self.connection)
        insert_sample_employees(
            self.connection,
            (
                (10, "山田 太郎", "taro@example.co.jp"),
                (10, "山田 花子", "hanako@example.co.jp"),
                (20, "山田 次郎", "jiro@example.co.jp"),
            ),
        )

    def tearDown(self):
        self.connection.close()

    def test_search_is_limited_to_authorized_department(self):
        result = search_employees(
            AuthenticatedEmployee(authorized_department_id=10),
            "山田",
            10,
            lambda: self.connection,
        )

        self.assertEqual(result.status, SearchStatus.OK)
        self.assertEqual(len(result.employees), 2)
        self.assertTrue(
            all(employee.work_email.startswith(("taro@", "hanako@"))
                for employee in result.employees)
        )

    def test_invalid_limit(self):
        result = search_employees(
            AuthenticatedEmployee(authorized_department_id=10),
            "山田",
            101,
            lambda: self.connection,
        )
        self.assertEqual(result.status, SearchStatus.INVALID_INPUT)

    def test_no_results(self):
        result = search_employees(
            AuthenticatedEmployee(authorized_department_id=10),
            "存在しない氏名",
            10,
            lambda: self.connection,
        )
        self.assertEqual(result.status, SearchStatus.NO_RESULTS)

    def test_search_wildcard_characters_are_literal(self):
        self.connection.execute(
            "INSERT INTO employees VALUES (?, ?, ?)",
            (10, "A_B%\\Sample", "literal@example.co.jp"),
        )
        self.connection.commit()

        result = search_employees(
            AuthenticatedEmployee(authorized_department_id=10),
            "A_B%",
            10,
            lambda: self.connection,
        )
        self.assertEqual(result.status, SearchStatus.OK)

    def test_unauthorized_department(self):
        result = search_employees(
            AuthenticatedEmployee(authorized_department_id=None),
            "山田",
            10,
            lambda: self.connection,
        )
        self.assertEqual(result.status, SearchStatus.UNAUTHORIZED)

    def test_database_failure(self):
        def broken_connection():
            raise sqlite3.DatabaseError("hidden details")

        with self.assertLogs(level="ERROR") as captured:
            result = search_employees(
                AuthenticatedEmployee(authorized_department_id=10),
                "山田",
                10,
                broken_connection,
            )

        self.assertEqual(result.status, SearchStatus.UNAVAILABLE)
        self.assertEqual(
            captured.output,
            ["ERROR:employee_search:employee_search.database_failure"],
        )


if __name__ == "__main__":
    unittest.main()
