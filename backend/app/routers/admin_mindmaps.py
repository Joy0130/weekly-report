"""心智圖 (Markmap HTML source) CRUD"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import get_current_user
from app import models, schemas

router = APIRouter(
    prefix="/api/admin",
    tags=["admin-mindmaps"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/reports/{report_id}/mindmap", response_model=schemas.MindmapResponse | None)
def get_mindmap(report_id: int, db: Session = Depends(get_db)):
    """取得週報的心智圖 (一份週報一份)"""
    m = db.query(models.Mindmap).filter(
        models.Mindmap.report_id == report_id
    ).first()
    return m


@router.put("/reports/{report_id}/mindmap", response_model=schemas.MindmapResponse)
def upsert_mindmap(
    report_id: int,
    body: schemas.MindmapCreate,
    db: Session = Depends(get_db),
):
    """新增或更新 (upsert)"""
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(404, "Report not found")

    m = db.query(models.Mindmap).filter(
        models.Mindmap.report_id == report_id
    ).first()

    if m:
        m.title = body.title
        m.html_content = body.html_content
        m.markdown_content = body.markdown_content
    else:
        m = models.Mindmap(
            report_id=report_id,
            title=body.title,
            html_content=body.html_content,
            markdown_content=body.markdown_content,
        )
        db.add(m)

    db.commit()
    db.refresh(m)
    return m


@router.delete("/reports/{report_id}/mindmap", status_code=204)
def delete_mindmap(report_id: int, db: Session = Depends(get_db)):
    m = db.query(models.Mindmap).filter(
        models.Mindmap.report_id == report_id
    ).first()
    if m:
        db.delete(m)
        db.commit()
    return None
