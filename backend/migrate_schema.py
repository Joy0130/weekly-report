"""
Schema Migration - 補上新增欄位
於容器啟動時執行 (init_db 之後、seed 之前也可，因為 init_db 只建缺少的表)
如果表不存在會被 init_db 用最新 schema 建立，不需 migrate
"""
from sqlalchemy import text, inspect
from app.database import engine, init_db


def migrate():
    # 確保 tables 存在 (init_db 只建立缺少的 table)
    init_db()

    inspector = inspect(engine)

    def add_column_if_missing(conn, table, column, ddl_type):
        if not inspector.has_table(table):
            return
        cols = {c["name"] for c in inspector.get_columns(table)}
        if column not in cols:
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_type}"))
            print(f"[MIGRATE] {table}.{column} 已新增")
        else:
            print(f"[MIGRATE] {table}.{column} 已存在")

    with engine.begin() as conn:
        # mindmaps.html_content
        add_column_if_missing(conn, "mindmaps", "html_content", "TEXT")

        # systems.logo_path
        add_column_if_missing(conn, "systems", "logo_path", "VARCHAR(255)")

        # 建立者 / 最後更新者姓名
        add_column_if_missing(conn, "systems", "created_by", "VARCHAR(50)")
        add_column_if_missing(conn, "systems", "updated_by", "VARCHAR(50)")
        add_column_if_missing(conn, "tags", "created_by", "VARCHAR(50)")
        add_column_if_missing(conn, "tags", "updated_by", "VARCHAR(50)")
        add_column_if_missing(conn, "reports", "updated_by", "VARCHAR(50)")


if __name__ == "__main__":
    migrate()
