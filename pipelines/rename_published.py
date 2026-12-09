"""公開中のバージョンに残る旧い列名を、作業場のカタログ（FDL_WORKING）の中で新しい名前に付け替える。

bills.bill_sessions と bills.texts は incremental（delete+insert）で、pipelines/gian.py の published も
公開中の表を読む。公開中のバージョンの列名のままだと、どちらも失敗する。
旧い名前が残っていれば付け替え、残っていなければ何もしない。
初回の公開の後に消す。
"""

import logging
import os

import duckdb

logger = logging.getLogger("pipelines")

#: (スキーマ, 旧い表名, 新しい表名)
TABLES: list[tuple[str, str, str]] = []
#: (スキーマ, 表名, 旧い列名, 新しい列名)。表名は TABLES で付け替えた後の名前
COLUMNS: list[tuple[str, str, str, str]] = [
    ("bills", "bill_sessions", "keika_id", "progress_id"),
    ("bills", "bill_sessions", "shu_preliminary_received_date", "house_of_representatives_preliminary_received_date"),
    ("bills", "bill_sessions", "shu_preliminary_referred_date", "house_of_representatives_preliminary_referred_date"),
    ("bills", "bill_sessions", "shu_preliminary_committee", "house_of_representatives_preliminary_committee"),
    ("bills", "bill_sessions", "shu_received_date", "house_of_representatives_received_date"),
    ("bills", "bill_sessions", "shu_referred_date", "house_of_representatives_referred_date"),
    ("bills", "bill_sessions", "shu_committee", "house_of_representatives_committee"),
    ("bills", "bill_sessions", "shu_committee_decided_date", "house_of_representatives_committee_decided_date"),
    ("bills", "bill_sessions", "shu_committee_result", "house_of_representatives_committee_result"),
    ("bills", "bill_sessions", "shu_plenary_decided_date", "house_of_representatives_plenary_decided_date"),
    ("bills", "bill_sessions", "shu_plenary_result", "house_of_representatives_plenary_result"),
    ("bills", "bill_sessions", "shu_vote", "house_of_representatives_vote"),
    ("bills", "bill_sessions", "shu_yes_groups", "house_of_representatives_yes_groups"),
    ("bills", "bill_sessions", "shu_no_groups", "house_of_representatives_no_groups"),
    ("bills", "bill_sessions", "san_preliminary_received_date", "house_of_councillors_preliminary_received_date"),
    ("bills", "bill_sessions", "san_preliminary_referred_date", "house_of_councillors_preliminary_referred_date"),
    ("bills", "bill_sessions", "san_preliminary_committee", "house_of_councillors_preliminary_committee"),
    ("bills", "bill_sessions", "san_received_date", "house_of_councillors_received_date"),
    ("bills", "bill_sessions", "san_referred_date", "house_of_councillors_referred_date"),
    ("bills", "bill_sessions", "san_committee", "house_of_councillors_committee"),
    ("bills", "bill_sessions", "san_committee_decided_date", "house_of_councillors_committee_decided_date"),
    ("bills", "bill_sessions", "san_committee_result", "house_of_councillors_committee_result"),
    ("bills", "bill_sessions", "san_plenary_decided_date", "house_of_councillors_plenary_decided_date"),
    ("bills", "bill_sessions", "san_plenary_result", "house_of_councillors_plenary_result"),
    ("bills", "bill_sessions", "keika_url", "source_url"),
    ("bills", "bill_sessions", "honbun_url", "text_list_url"),
    ("bills", "bill_sessions", "fetched_at", "retrieved_at"),
    ("bills", "texts", "text_url", "source_url"),
    ("bills", "texts", "honbun_url", "text_list_url"),
    ("bills", "texts", "fetched_at", "retrieved_at"),
]


def _quoted(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def rename_published(working: str | None = None) -> list[str]:
    """付け替えた名前を「旧 -> 新」で返す。FDL_WORKING が無い（PR のビルド確認）ときは何もしない。"""
    working = working or os.environ.get("FDL_WORKING")
    if not working:
        return []
    con = duckdb.connect()
    try:
        con.execute("INSTALL ducklake; LOAD ducklake; INSTALL sqlite; LOAD sqlite;")
        escaped = working.replace("'", "''")
        con.execute(f"ATTACH 'ducklake:{escaped}' AS lake (META_TYPE 'sqlite', DATA_INLINING_ROW_LIMIT 0)")

        def tables(schema: str) -> set[str]:
            return {name for (name,) in con.execute(
                "SELECT table_name FROM duckdb_tables() WHERE database_name = 'lake' AND schema_name = ?", [schema]
            ).fetchall()}

        def columns(schema: str, table: str) -> set[str]:
            return {name for (name,) in con.execute(
                "SELECT column_name FROM duckdb_columns() WHERE database_name = 'lake' AND schema_name = ? AND table_name = ?",
                [schema, table],
            ).fetchall()}

        renamed = []
        con.execute("BEGIN")
        for schema, old, new in TABLES:
            names = tables(schema)
            if old in names and new not in names:
                con.execute(f"ALTER TABLE lake.{_quoted(schema)}.{_quoted(old)} RENAME TO {_quoted(new)}")
                renamed.append(f"{schema}.{old} -> {schema}.{new}")
        for schema, table, old, new in COLUMNS:
            names = columns(schema, table)
            if old in names and new not in names:
                con.execute(f"ALTER TABLE lake.{_quoted(schema)}.{_quoted(table)} RENAME COLUMN {_quoted(old)} TO {_quoted(new)}")
                renamed.append(f"{schema}.{table}.{old} -> {new}")
        con.execute("COMMIT")
        for line in renamed:
            logger.info("  付け替えた: %s", line)
        return renamed
    finally:
        con.close()
