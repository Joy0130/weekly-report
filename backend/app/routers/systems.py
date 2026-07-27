from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api/systems", tags=["systems"])


def _logo_url(system: models.System) -> str | None:
    return f"/uploads/{system.logo_path}" if system.logo_path else None


@router.get("", response_model=list[schemas.SystemResponse])
def list_systems(db: Session = Depends(get_db)):
    """取得所有啟用系統清單，含週報數量統計"""
    rows = (
        db.query(
            models.System,
            func.count(models.Report.id).label("report_count"),
        )
        .outerjoin(
            models.Report,
            (models.Report.system_id == models.System.id) & (models.Report.status == "published")
        )
        .filter(models.System.is_active == True)
        .group_by(models.System.id)
        .order_by(models.System.sort_order)
        .all()
    )
    result = []
    for system, count in rows:
        item = schemas.SystemResponse.model_validate(system)
        item.report_count = count
        item.logo_url = _logo_url(system)
        result.append(item)
    return result


@router.get("/{code}", response_model=schemas.SystemResponse)
def get_system(code: str, db: Session = Depends(get_db)):
    """取得單一系統資訊 (by code: SAP/ORACLE)"""
    system = db.query(models.System).filter(
        models.System.code == code.upper(),
        models.System.is_active == True,
    ).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")

    report_count = db.query(func.count(models.Report.id)).filter(
        models.Report.system_id == system.id,
        models.Report.status == "published"
    ).scalar()

    result = schemas.SystemResponse.model_validate(system)
    result.report_count = report_count
    result.logo_url = _logo_url(system)
    return result


@router.get("/{code}/reports", response_model=list[schemas.ReportListItem])
def list_system_reports(
    code: str,
    status: str | None = None,
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    """取得指定系統的週報列表 (公開只顯示 published)"""
    system = db.query(models.System).filter(models.System.code == code.upper()).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")

    query = db.query(models.Report).filter(models.Report.system_id == system.id)

    if status:
        query = query.filter(models.Report.status == status)
    else:
        query = query.filter(models.Report.status == "published")

    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            (models.Report.meeting_name.like(like))
            | (models.Report.summary.like(like))
            | (models.Report.content_markdown.like(like))
        )

    reports = query.order_by(models.Report.week_no.desc()).all()
    return reports
