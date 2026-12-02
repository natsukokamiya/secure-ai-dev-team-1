"""社員検索のドメインロジック案。

認可済み部署IDをサーバー側で検証してから、SQLiteのemployeesテーブルを検索します。
ログには検索語や社員の個人情報を含めません。
"""

from contextlib import closing
from dataclasses import dataclass
from enum import Enum
import logging
import sqlite3
from typing import Callable, Iterable


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AuthenticatedEmployee:
    """認証・認可済みの利用者情報。"""

    authorized_department_id: int | None


@dataclass(frozen=True)
class EmployeeSummary:
    """外部へ返してよい社員情報の最小セット。"""

    name: str
    work_email: str


class SearchStatus(str, Enum):
    OK = "ok"
    INVALID_INPUT = "invalid_input"
    NO_RESULTS = "no_results"
    UNAUTHORIZED = "unauthorized"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class SearchResult:
    status: SearchStatus
    employees: tuple[EmployeeSummary, ...] = ()


def search_employees(
    principal: AuthenticatedEmployee,
    search_name: str,
    limit: int,
    connection_factory: Callable[[], sqlite3.Connection],
) -> SearchResult:
    """認可済み部署内で氏名検索し、氏名と業務用メールだけを返す。"""

    department_id = principal.authorized_department_id
    if type(department_id) is not int or department_id <= 0:
        return SearchResult(SearchStatus.UNAUTHORIZED)

    if not isinstance(search_name, str):
        logger.warning("employee_search.invalid_input")
        return SearchResult(SearchStatus.INVALID_INPUT)

    search_name = search_name.strip()
    if not search_name or len(search_name) > 100:
        logger.warning("employee_search.invalid_input")
        return SearchResult(SearchStatus.INVALID_INPUT)

    if type(limit) is not int or not 1 <= limit <= 100:
        logger.warning("employee_search.invalid_input")
        return SearchResult(SearchStatus.INVALID_INPUT)

    escaped_name = (
        search_name.replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )
    pattern = f"%{escaped_name}%"

    sql = """
        SELECT full_name, work_email
        FROM employees
        WHERE department_id = ?
          AND full_name LIKE ? ESCAPE '\\'
        LIMIT ?
    """

    try:
        with closing(connection_factory()) as connection:
            rows = connection.execute(sql, (department_id, pattern, limit)).fetchall()
    except sqlite3.Error:
        logger.error("employee_search.database_failure")
        return SearchResult(SearchStatus.UNAVAILABLE)

    if not rows:
        return SearchResult(SearchStatus.NO_RESULTS)

    employees = tuple(
        EmployeeSummary(name=row[0], work_email=row[1])
        for row in rows
    )
    return SearchResult(SearchStatus.OK, employees)


def create_sample_database(connection: sqlite3.Connection) -> None:
    """テスト用データベースを作成する補助関数。"""

    connection.executescript("""
        CREATE TABLE employees (
            department_id INTEGER NOT NULL,
            full_name TEXT,
            work_email TEXT
        );
    """)


def insert_sample_employees(
    connection: sqlite3.Connection,
    employees: Iterable[tuple[int, str, str]],
) -> None:
    """テスト用社員レコードを投入する補助関数。"""

    connection.executemany(
        "INSERT INTO employees (department_id, full_name, work_email) VALUES (?, ?, ?)",
        employees,
    )
    connection.commit()


if __name__ == "__main__":
    raise SystemExit(
        "This module is an employee-search library; import search_employees."
    )
