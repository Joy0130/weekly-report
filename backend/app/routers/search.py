"""全文搜尋 (FTS5 + LIKE 混合)"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import get_db
from app.fts import tokenize_query, can_use_fts, build_fts_query

router = APIRouter(prefix="/api/search", tags=["search"])


def _fetch_tags(db, report_id):
    rows = db.execute(text("""
        SELECT t.id, t.name, t.color
        FROM tags t
        JOIN report_tags rt ON rt.tag_id = t.id
        WHERE rt.report_id = :rid
    """), {"rid": report_id}).mappings().all()
    return [dict(r) for r in rows]


def _wrap_result(rows, db, has_snippet=True):
    results = []
    for r in rows:
        results.append({
            "id": r["id"],
            "system_id": r["system_id"],
            "system_code": r["system_code"],
            "system_name": r["system_name"],
            "system_color": r["system_color"],
            "week_no": r["week_no"],
            "meeting_name": r["meeting_name"],
            "meeting_date": r["meeting_date"],
            "summary": r["summary"],
            "name_snippet": r.get("name_snippet") if has_snippet else r["meeting_name"],
            "content_snippet": r.get("content_snippet") if has_snippet else (r["summary"] or ""),
            "tags": _fetch_tags(db, r["id"]),
        })
    return results


def _fts_search(db, tokens, system_code, limit):
    """FTS5 搜尋 (3+ 字 token)"""
    fts_q = build_fts_query(tokens)
    sql = """
    SELECT
        r.id, r.system_id, r.week_no, r.meeting_name, r.meeting_date,
        r.summary, r.participants,
        s.code AS system_code, s.name AS system_name, s.color AS system_color,
        snippet(reports_fts, 2, '<mark>', '</mark>', '...', 20) AS content_snippet,
        snippet(reports_fts, 0, '<mark>', '</mark>', '...', 20) AS name_snippet,
        bm25(reports_fts) AS rank
    FROM reports_fts
    JOIN reports r ON r.id = reports_fts.rowid
    JOIN systems s ON s.id = r.system_id
    WHERE reports_fts MATCH :q
      AND r.status = 'published'
    """
    params = {"q": fts_q}
    if system_code:
        sql += " AND s.code = :sc"
        params["sc"] = system_code.upper()
    sql += " ORDER BY rank LIMIT :lim"
    params["lim"] = limit
    return db.execute(text(sql), params).mappings().all()


def _like_search(db, tokens, system_code, limit):
    """LIKE 搜尋 (短 token 或 FTS 無結果)"""
    where_parts = []
    params = {}
    for i, tok in enumerate(tokens):
        p = f"t{i}"
        params[p] = f"%{tok}%"
        where_parts.append(f"""(
            r.meeting_name LIKE :{p} OR
            coalesce(r.summary,'') LIKE :{p} OR
            coalesce(r.content_markdown,'') LIKE :{p} OR
            coalesce(r.participants,'') LIKE :{p}
        )""")

    sql = f"""
    SELECT
        r.id, r.system_id, r.week_no, r.meeting_name, r.meeting_date,
        r.summary, r.participants,
        s.code AS system_code, s.name AS system_name, s.color AS system_color
    FROM reports r
    JOIN systems s ON s.id = r.system_id
    WHERE r.status = 'published'
      AND ({" AND ".join(where_parts)})
    """
    if system_code:
        sql += " AND s.code = :sc"
        params["sc"] = system_code.upper()
    sql += " ORDER BY r.week_no DESC LIMIT :lim"
    params["lim"] = limit

    rows = db.execute(text(sql), params).mappings().all()
    # LIKE 沒有 snippet，前端會 fallback 到 meeting_name / summary
    return rows


@router.get("")
def search(
    q: str = Query(..., min_length=1),
    system_code: str | None = Query(None),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """
    全文搜尋（公開 published）
    - 所有 tokens ≥3 字：使用 FTS5 (bm25 排序 + snippet 高亮)
    - 有 token <3 字：使用 LIKE (週次排序)
    - FTS 無結果時自動 fallback LIKE
    """
    tokens = tokenize_query(q)
    if not tokens:
        return {"query": q, "total": 0, "results": [], "mode": "empty"}

    mode = "fts" if can_use_fts(tokens) else "like"
    rows = _fts_search(db, tokens, system_code, limit) if mode == "fts" \
        else _like_search(db, tokens, system_code, limit)

    # FTS 無結果 → 自動 fallback LIKE
    if mode == "fts" and not rows:
        rows = _like_search(db, tokens, system_code, limit)
        mode = "like-fallback"

    results = _wrap_result(rows, db, has_snippet=(mode == "fts"))
    return {
        "query": q,
        "total": len(results),
        "results": results,
        "mode": mode,
    }
