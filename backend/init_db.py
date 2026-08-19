"""
初始化 SQLite 資料庫（純 sqlite3 標準庫，無需安裝任何套件）
用法: cd backend && python3 init_db.py
不會新增任何資料，僅建立空的資料表結構。
"""
import sqlite3
from pathlib import Path

DB_PATH = Path("./data/treports.db")


def create_tables(conn: sqlite3.Connection):
    """根據 app/models.py 定義建立所有資料表"""
    cursor = conn.cursor()

    # ---------- PRAGMA 最佳實踐 ----------
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA busy_timeout=5000")

    # ---------- systems ----------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS systems (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        VARCHAR(20)  NOT NULL UNIQUE,
            name        VARCHAR(100) NOT NULL,
            description TEXT,
            icon        VARCHAR(50),
            color       VARCHAR(20),
            logo_path   VARCHAR(255),
            sort_order  INTEGER DEFAULT 0,
            is_active   BOOLEAN DEFAULT 1,
            created_by  VARCHAR(50),
            updated_by  VARCHAR(50),
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_systems_code ON systems(code)")

    # ---------- reports ----------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            system_id         INTEGER  NOT NULL REFERENCES systems(id),
            week_no           INTEGER  NOT NULL,
            meeting_name      VARCHAR(200) NOT NULL,
            meeting_date      DATETIME NOT NULL,
            participants      TEXT,
            summary           TEXT,
            content_markdown  TEXT,
            status            VARCHAR(20) DEFAULT 'draft',
            view_count        INTEGER DEFAULT 0,
            created_by        VARCHAR(50),
            updated_by        VARCHAR(50),
            created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(system_id, week_no)
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_report_system_id     ON reports(system_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_report_meeting_date  ON reports(meeting_date)")

    # ---------- attachments ----------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attachments (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id      INTEGER NOT NULL REFERENCES reports(id),
            file_type      VARCHAR(20),
            file_name      VARCHAR(255) NOT NULL,
            file_path      VARCHAR(500) NOT NULL,
            file_size      INTEGER,
            mime_type      VARCHAR(100),
            display_order  INTEGER DEFAULT 0,
            created_at     DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_attachment_report_id ON attachments(report_id)")

    # ---------- mindmaps ----------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mindmaps (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id         INTEGER NOT NULL REFERENCES reports(id),
            title             VARCHAR(200) NOT NULL,
            markdown_content  TEXT,
            html_content      TEXT,
            created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_mindmap_report_id ON mindmaps(report_id)")

    # ---------- tags ----------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tags (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        VARCHAR(50) NOT NULL UNIQUE,
            color       VARCHAR(20) DEFAULT '#3B82F6',
            created_by  VARCHAR(50),
            updated_by  VARCHAR(50),
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS ix_tags_name ON tags(name)")

    # ---------- report_tags (中介表) ----------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS report_tags (
            report_id  INTEGER NOT NULL REFERENCES reports(id),
            tag_id     INTEGER NOT NULL REFERENCES tags(id),
            PRIMARY KEY (report_id, tag_id)
        )
    """)

    conn.commit()


def create_fts(conn: sqlite3.Connection):
    """建立 FTS5 全文索引表與同步觸發器"""
    cursor = conn.cursor()

    # FTS5 虛擬表 (trigram tokenizer)
    cursor.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS reports_fts USING fts5(
            meeting_name,
            summary,
            content_markdown,
            participants,
            tokenize='trigram'
        )
    """)

    # 觸發器：INSERT
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS reports_fts_ai AFTER INSERT ON reports BEGIN
            INSERT INTO reports_fts(rowid, meeting_name, summary, content_markdown, participants)
            VALUES (new.id, new.meeting_name, coalesce(new.summary,''),
                    coalesce(new.content_markdown,''), coalesce(new.participants,''));
        END
    """)

    # 觸發器：DELETE
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS reports_fts_ad AFTER DELETE ON reports BEGIN
            DELETE FROM reports_fts WHERE rowid = old.id;
        END
    """)

    # 觸發器：UPDATE
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS reports_fts_au AFTER UPDATE ON reports BEGIN
            UPDATE reports_fts SET
                meeting_name = new.meeting_name,
                summary = coalesce(new.summary, ''),
                content_markdown = coalesce(new.content_markdown, ''),
                participants = coalesce(new.participants, '')
            WHERE rowid = new.id;
        END
    """)

    conn.commit()


def main():
    print("=" * 50)
    print("  週報系統 - SQLite 資料庫初始化")
    print("=" * 50)

    # 確保 data 目錄存在
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(DB_PATH))

    try:
        # 1. 建立所有資料表
        print("\n[1/2] 建立資料表...")
        create_tables(conn)
        print("  ✓ systems")
        print("  ✓ reports")
        print("  ✓ attachments")
        print("  ✓ mindmaps")
        print("  ✓ tags")
        print("  ✓ report_tags")

        # 2. 建立 FTS5 全文索引
        print("\n[2/2] 建立 FTS5 全文索引...")
        create_fts(conn)
        print("  ✓ reports_fts (trigram)")
        print("  ✓ 觸發器: reports_fts_ai, reports_fts_ad, reports_fts_au")

        # 驗證
        cursor = conn.cursor()
        tables = cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        table_names = [t[0] for t in tables]

        triggers = cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='trigger' ORDER BY name"
        ).fetchall()
        trigger_names = [t[0] for t in triggers]

        print(f"\n📁 資料庫路徑: {DB_PATH.resolve()}")
        print(f"📋 資料表 ({len(table_names)}): {', '.join(table_names)}")
        print(f"⚡ 觸發器 ({len(trigger_names)}): {', '.join(trigger_names)}")
        print("\n✅ 初始化完成！（未新增任何資料）")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
