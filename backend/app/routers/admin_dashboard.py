"""後台儀表板統計"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.security import get_current_user
from app import models

router = APIRouter(
    prefix="/api/admin/dashboard",
    tags=["admin-dashboard"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/stats")
def dashboard_stats(db: Session = Depends(get_db)):
    total_reports = db.query(func.count(models.Report.id)).scalar()
    published = db.query(func.count(models.Report.id)).filter(
        models.Report.status == "published"
    ).scalar()
    draft = db.query(func.count(models.Report.id)).filter(
        models.Report.status == "draft"
    ).scalar()
    total_tags = db.query(func.count(models.Tag.id)).scalar()
    total_systems = db.query(func.count(models.System.id)).scalar()

    per_system = (
        db.query(
            models.System.code,
            models.System.name,
            models.System.color,
            func.count(models.Report.id).label("count"),
        )
        .outerjoin(models.Report, models.Report.system_id == models.System.id)
        .group_by(models.System.id)
        .all()
    )

    recent = (
        db.query(models.Report)
        .order_by(models.Report.updated_at.desc())
        .limit(5)
        .all()
    )

    return {
        "totals": {
            "reports": total_reports,
            "published": published,
            "draft": draft,
            "tags": total_tags,
            "systems": total_systems,
        },
        "per_system": [
            {"code": r[0], "name": r[1], "color": r[2], "count": r[3]}
            for r in per_system
        ],
        "recent": [
            {
                "id": r.id,
                "system_id": r.system_id,
                "week_no": r.week_no,
                "meeting_name": r.meeting_name,
                "status": r.status,
                "updated_by": r.updated_by,
                "updated_at": r.updated_at.isoformat(),
            }
            for r in recent
        ],
    }
