"""標籤管理"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel

from app.database import get_db
from app.security import get_current_user
from app import models, schemas


class TagCreate(BaseModel):
    name: str
    color: str = "#3B82F6"


class TagUpdate(BaseModel):
    name: str | None = None
    color: str | None = None


# 公開端點：讓前台目錄頁篩選用
public_router = APIRouter(prefix="/api/tags", tags=["tags"])


@public_router.get("", response_model=list[schemas.TagResponse])
def list_tags(db: Session = Depends(get_db)):
    return db.query(models.Tag).order_by(models.Tag.name).all()


# 後台端點：CRUD
router = APIRouter(
    prefix="/api/admin/tags",
    tags=["admin-tags"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=list[dict])
def admin_list_tags(db: Session = Depends(get_db)):
    """含使用次數"""
    rows = (
        db.query(
            models.Tag,
            func.count(models.ReportTag.report_id).label("usage"),
        )
        .outerjoin(models.ReportTag, models.ReportTag.tag_id == models.Tag.id)
        .group_by(models.Tag.id)
        .order_by(models.Tag.name)
        .all()
    )
    return [
        {
            "id": t.id,
            "name": t.name,
            "color": t.color,
            "usage_count": count,
            "created_by": t.created_by,
            "updated_by": t.updated_by,
        }
        for t, count in rows
    ]


@router.post("", response_model=schemas.TagResponse, status_code=201)
def admin_create_tag(
    body: TagCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    if db.query(models.Tag).filter(models.Tag.name == body.name).first():
        raise HTTPException(status_code=400, detail="標籤名稱已存在")
    actor = user.get("name") or user.get("preferred_username")
    tag = models.Tag(name=body.name, color=body.color, created_by=actor, updated_by=actor)
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return tag


@router.put("/{tag_id}", response_model=schemas.TagResponse)
def admin_update_tag(
    tag_id: int,
    body: TagUpdate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    tag = db.query(models.Tag).filter(models.Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")

    if body.name is not None:
        existing = db.query(models.Tag).filter(
            models.Tag.name == body.name, models.Tag.id != tag_id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="標籤名稱已存在")
        tag.name = body.name
    if body.color is not None:
        tag.color = body.color
    tag.updated_by = user.get("name") or user.get("preferred_username")
    db.commit()
    db.refresh(tag)
    return tag


@router.delete("/{tag_id}", status_code=204)
def admin_delete_tag(tag_id: int, db: Session = Depends(get_db)):
    tag = db.query(models.Tag).filter(models.Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    db.delete(tag)
    db.commit()
