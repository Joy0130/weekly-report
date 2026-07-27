"""系統管理 (SAP / Oracle 這類目錄項目) CRUD + logo 上傳"""
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel

from app.database import get_db
from app.config import settings
from app.security import get_current_user
from app import models, schemas

router = APIRouter(
    prefix="/api/admin/systems",
    tags=["admin-systems"],
    dependencies=[Depends(get_current_user)],
)

# logo 允許類型
LOGO_EXT_TO_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
}
MAX_LOGO_SIZE = 5 * 1024 * 1024  # 5MB


def _logo_url(system: models.System) -> str | None:
    return f"/uploads/{system.logo_path}" if system.logo_path else None


def _to_response(system: models.System, report_count: int = 0) -> schemas.SystemResponse:
    item = schemas.SystemResponse.model_validate(system)
    item.report_count = report_count
    item.logo_url = _logo_url(system)
    return item


class SystemCreate(BaseModel):
    code: str
    name: str
    description: str | None = None
    icon: str | None = None
    color: str | None = "#3B82F6"
    sort_order: int = 0


class SystemUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    icon: str | None = None
    color: str | None = None
    sort_order: int | None = None


@router.get("", response_model=list[schemas.SystemResponse])
def admin_list_systems(db: Session = Depends(get_db)):
    """含週報數量統計，包含未啟用的系統"""
    rows = (
        db.query(
            models.System,
            func.count(models.Report.id).label("report_count"),
        )
        .outerjoin(models.Report, models.Report.system_id == models.System.id)
        .group_by(models.System.id)
        .order_by(models.System.sort_order, models.System.id)
        .all()
    )
    return [_to_response(system, count) for system, count in rows]


@router.post("", response_model=schemas.SystemResponse, status_code=201)
def admin_create_system(
    body: SystemCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    code = body.code.strip().upper()
    if not code:
        raise HTTPException(status_code=400, detail="代碼不可為空")
    if db.query(models.System).filter(models.System.code == code).first():
        raise HTTPException(status_code=400, detail="系統代碼已存在")

    actor = user.get("name") or user.get("preferred_username")
    system = models.System(
        code=code,
        name=body.name,
        description=body.description,
        icon=body.icon,
        color=body.color,
        sort_order=body.sort_order,
        created_by=actor,
        updated_by=actor,
    )
    db.add(system)
    db.commit()
    db.refresh(system)
    return _to_response(system, 0)


@router.put("/{system_id}", response_model=schemas.SystemResponse)
def admin_update_system(
    system_id: int,
    body: SystemUpdate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    system = db.query(models.System).filter(models.System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")

    if body.name is not None:
        system.name = body.name
    if body.description is not None:
        system.description = body.description
    if body.icon is not None:
        system.icon = body.icon
    if body.color is not None:
        system.color = body.color
    if body.sort_order is not None:
        system.sort_order = body.sort_order
    system.updated_by = user.get("name") or user.get("preferred_username")

    db.commit()
    db.refresh(system)

    report_count = db.query(func.count(models.Report.id)).filter(
        models.Report.system_id == system.id
    ).scalar()
    return _to_response(system, report_count)


@router.patch("/{system_id}/status")
def admin_toggle_system_status(
    system_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    """快速切換啟用 ⇄ 停用"""
    system = db.query(models.System).filter(models.System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")
    system.is_active = not system.is_active
    system.updated_by = user.get("name") or user.get("preferred_username")
    db.commit()
    return {"id": system.id, "is_active": system.is_active}


@router.post("/{system_id}/logo", response_model=schemas.SystemResponse)
async def admin_upload_system_logo(
    system_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    system = db.query(models.System).filter(models.System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in LOGO_EXT_TO_MIME:
        raise HTTPException(status_code=400, detail=f"不支援的圖片類型: {ext or '(無副檔名)'}")

    content = await file.read()
    if len(content) > MAX_LOGO_SIZE:
        raise HTTPException(status_code=413, detail="Logo 圖片超過 5MB")

    # 先刪掉舊 logo (如果有)
    if system.logo_path:
        old_path = settings.UPLOAD_DIR / system.logo_path
        try:
            if old_path.exists():
                old_path.unlink()
        except Exception:
            pass

    folder = settings.UPLOAD_DIR / "systems" / str(system_id)
    folder.mkdir(parents=True, exist_ok=True)
    unique_name = f"logo_{uuid.uuid4().hex[:8]}{ext}"
    disk_path = folder / unique_name
    disk_path.write_bytes(content)

    system.logo_path = str(disk_path.relative_to(settings.UPLOAD_DIR))
    system.updated_by = user.get("name") or user.get("preferred_username")
    db.commit()
    db.refresh(system)

    report_count = db.query(func.count(models.Report.id)).filter(
        models.Report.system_id == system.id
    ).scalar()
    return _to_response(system, report_count)


@router.delete("/{system_id}/logo", response_model=schemas.SystemResponse)
def admin_delete_system_logo(
    system_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    system = db.query(models.System).filter(models.System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")

    if system.logo_path:
        old_path = settings.UPLOAD_DIR / system.logo_path
        try:
            if old_path.exists():
                old_path.unlink()
        except Exception:
            pass
        system.logo_path = None
        system.updated_by = user.get("name") or user.get("preferred_username")
        db.commit()
        db.refresh(system)

    report_count = db.query(func.count(models.Report.id)).filter(
        models.Report.system_id == system.id
    ).scalar()
    return _to_response(system, report_count)


@router.delete("/{system_id}", status_code=204)
def admin_delete_system(system_id: int, db: Session = Depends(get_db)):
    system = db.query(models.System).filter(models.System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")

    report_count = db.query(func.count(models.Report.id)).filter(
        models.Report.system_id == system.id
    ).scalar()
    if report_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"請先清空此系統下的 {report_count} 篇週報，才能刪除此系統",
        )

    if system.logo_path:
        old_path = settings.UPLOAD_DIR / system.logo_path
        try:
            if old_path.exists():
                old_path.unlink()
        except Exception:
            pass

    db.delete(system)
    db.commit()
    return None
