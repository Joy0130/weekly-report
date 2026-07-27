"""
SQLite FTS5 全文索引 (trigram + LIKE 混合)
- trigram 對中文 3+ 字有效
- 短查詢 (< 3 chars) fallback to LIKE
"""
import re
from sqlalchemy import text
from app.database import engine


CREATE_FTS_SQL = """
CREATE VIRTUAL TABLE IF NOT EXISTS reports_fts USING fts5(
    meeting_name,
    summary,
    content_markdown,
    participants,
    tokenize='trigram'
);
"""

CREATE_TRIGGERS_SQL = [
    """
    CREATE TRIGGER IF NOT EXISTS reports_fts_ai AFTER INSERT ON reports BEGIN
        INSERT INTO reports_fts(rowid, meeting_name, summary, content_markdown, participants)
        VALUES (new.id, new.meeting_name, coalesce(new.summary,''),
                coalesce(new.content_markdown,''), coalesce(new.participants,''));
    END;
    """,
    """
    CREATE TRIGGER IF NOT EXISTS reports_fts_ad AFTER DELETE ON reports BEGIN
        DELETE FROM reports_fts WHERE rowid = old.id;
    END;
    """,
    """
    CREATE TRIGGER IF NOT EXISTS reports_fts_au AFTER UPDATE ON reports BEGIN
        UPDATE reports_fts SET
            meeting_name = new.meeting_name,
            summary = coalesce(new.summary, ''),
            content_markdown = coalesce(new.content_markdown, ''),
            participants = coalesce(new.participants, '')
        WHERE rowid = new.id;
    END;
    """,
]


def init_fts():
    """建立 FTS5 表與觸發器，並回填既有資料"""
    with engine.begin() as conn:
        conn.execute(text(CREATE_FTS_SQL))
        for sql in CREATE_TRIGGERS_SQL:
            conn.execute(text(sql))

        count = conn.execute(text("SELECT COUNT(*) FROM reports_fts")).scalar()
        if count == 0:
            conn.execute(text("""
                INSERT INTO reports_fts(rowid, meeting_name, summary, content_markdown, participants)
                SELECT id, meeting_name, coalesce(summary,''),
                       coalesce(content_markdown,''), coalesce(participants,'')
                FROM reports
            """))


def tokenize_query(q: str) -> list[str]:
    """把用戶輸入拆成 tokens (中英文皆可)"""
    if not q:
        return []
    q = re.sub(r'["\(\)\*\-:.]+', ' ', q.strip())
    return [w for w in q.split() if w]


def can_use_fts(tokens: list[str]) -> bool:
    """所有 token 都 3+ 字才用 FTS (trigram 需要)"""
    return bool(tokens) and all(len(t) >= 3 for t in tokens)


def build_fts_query(tokens: list[str]) -> str:
    """把 tokens 組成 FTS5 phrase OR 查詢"""
    return " OR ".join(f'"{t}"' for t in tokens)
