# secure-ai-dev-team-1

研修用の架空社員検索システムです。

## 概要

- 一般社員がログイン済みの利用者として、自部署の社員名を検索します。
- 部署の閲覧範囲は、認証処理がサーバー側で確定した部署IDで制限します。
- 出力は氏名と業務用メールだけです。
- 検索件数は1〜100件です。
- 不正入力、検索0件、データベース障害を区別します。
- 検索語や個人情報をログへ残しません。

## 実装

`employee_search.py` の `search_employees()` を使用します。

```python
result = search_employees(
    principal=AuthenticatedEmployee(authorized_department_id=10),
    search_name="山田",
    limit=20,
    connection_factory=lambda: sqlite3.connect("employees.db"),
)
```

想定テーブル:

```sql
CREATE TABLE employees (
    department_id INTEGER NOT NULL,
    full_name TEXT NOT NULL,
    work_email TEXT NOT NULL
);
```

## 確認事項

- 部分一致か前方/完全一致か
- 部署以外に閲覧制限が必要か
- 在職中社員の判定方法
- Unicodeを含む氏名の大小文字ルール
- 氏名の最大長

## テスト

```bash
python -m unittest -v
```
