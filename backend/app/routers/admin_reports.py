"""
後台週報管理 CRUD
需 JWT 驗證
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func

from app.database import get_db
from app.security import get_current_user
from app import models, schemas

router = APIRouter(
    prefix="/api/admin/reports",
    tags=["admin-reports"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/next-week")
def get_next_week(system_id: int = Query(...), db: Session = Depends(get_db)):
    """回傳指定系統的下一個週次 = max(week_no) + 1，無資料則為 1"""
    system = db.query(models.System).filter(models.System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")
    max_week = db.query(func.max(models.Report.week_no)).filter(
        models.Report.system_id == system_id
    ).scalar()
    return {"system_id": system_id, "next_week": (max_week or 0) + 1}


@router.get("", response_model=list[schemas.ReportListItem])
def admin_list_reports(
    system_id: int | None = Query(None),
    status: str | None = Query(None),
    keyword: str | None = Query(None),
    tag_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    """後台週報列表 (含 draft 狀態)"""
    query = db.query(models.Report)
    if system_id:
        query = query.filter(models.Report.system_id == system_id)
    if status:
        query = query.filter(models.Report.status == status)
    if tag_id:
        query = query.filter(models.Report.tags.any(models.Tag.id == tag_id))
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            or_(
                models.Report.meeting_name.like(like),
                models.Report.summary.like(like),
                models.Report.content_markdown.like(like),
            )
        )
    return query.order_by(
        models.Report.system_id, models.Report.week_no.desc()
    ).all()


@router.get("/{report_id}", response_model=schemas.ReportDetail)
def admin_get_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.post("", response_model=schemas.ReportDetail, status_code=201)
def admin_create_report(
    body: schemas.ReportCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    # 系統存在檢查
    system = db.query(models.System).filter(models.System.id == body.system_id).first()
    if not system:
        raise HTTPException(status_code=400, detail="System not found")

    # 週次唯一檢查
    exists = db.query(models.Report).filter(
        models.Report.system_id == body.system_id,
        models.Report.week_no == body.week_no,
    ).first()
    if exists:
        raise HTTPException(
            status_code=400,
            detail=f"Week {body.week_no} 已存在於此系統",
        )

    tag_ids = body.tag_ids
    data = body.model_dump(exclude={"tag_ids"})
    actor = user.get("name") or user.get("preferred_username")
    report = models.Report(**data, created_by=actor, updated_by=actor)

    if tag_ids:
        tags = db.query(models.Tag).filter(models.Tag.id.in_(tag_ids)).all()
        report.tags = tags

    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.put("/{report_id}", response_model=schemas.ReportDetail)
def admin_update_report(
    report_id: int,
    body: schemas.ReportUpdate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    update_data = body.model_dump(exclude_unset=True, exclude={"tag_ids"})
    update_data["updated_by"] = user.get("name") or user.get("preferred_username")

    # 週次唯一檢查 (system_id 或 week_no 有異動時才需要檢查)
    new_system_id = update_data.get("system_id", report.system_id)
    new_week_no = update_data.get("week_no", report.week_no)
    if new_system_id != report.system_id or new_week_no != report.week_no:
        exists = db.query(models.Report).filter(
            models.Report.system_id == new_system_id,
            models.Report.week_no == new_week_no,
            models.Report.id != report_id,
        ).first()
        if exists:
            raise HTTPException(
                status_code=400,
                detail=f"Week {new_week_no} 已存在於此系統",
            )

    for k, v in update_data.items():
        setattr(report, k, v)

    if body.tag_ids is not None:
        tags = db.query(models.Tag).filter(models.Tag.id.in_(body.tag_ids)).all()
        report.tags = tags

    db.commit()
    db.refresh(report)
    return report


@router.delete("/{report_id}", status_code=204)
def admin_delete_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    db.delete(report)
    db.commit()


@router.patch("/{report_id}/status")
def admin_toggle_status(
    report_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    """快速切換 draft ⇄ published"""
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    report.status = "published" if report.status == "draft" else "draft"
    report.updated_by = user.get("name") or user.get("preferred_username")
    db.commit()
    return {"id": report.id, "status": report.status}
