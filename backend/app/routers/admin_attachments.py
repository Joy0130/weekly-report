"""附件上傳、下載、刪除"""
import uuid
import re
from pathlib import Path
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.security import get_current_user
from app import models, schemas

router = APIRouter(
    prefix="/api/admin",
    tags=["admin-attachments"],
    dependencies=[Depends(get_current_user)],
)

# 允許類型
EXT_TO_TYPE = {
    ".pdf": ("pdf", "application/pdf"),
    ".docx": ("word", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    ".doc": ("word", "application/msword"),
    ".pptx": ("ppt", "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
    ".jpg": ("image", "image/jpeg"),
    ".jpeg": ("image", "image/jpeg"),
    ".png": ("image", "image/png"),
    ".gif": ("image", "image/gif"),
}
MAX_SIZE = 50 * 1024 * 1024  # 50MB


def _safe_filename(name: str) -> str:
    """移除路徑分隔符與特殊字元"""
    name = name.replace("\\", "/").split("/")[-1]
    return re.sub(r'[^\w\u4e00-\u9fff.\-\s]', "_", name).strip() or "untitled"


def _attachment_url(report_id: int, filename: str) -> str:
    # URL 編碼檔名，保留 ASCII 字符和某些安全字符
    encoded_filename = quote(filename, safe='.-_')
    return f"/uploads/{report_id}/{encoded_filename}"


@router.post("/reports/{report_id}/attachments", response_model=list[schemas.AttachmentResponse])
async def upload_attachments(
    report_id: int,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """多檔上傳"""
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(404, "Report not found")

    # 資料夾
    folder = settings.UPLOAD_DIR / str(report_id)
    folder.mkdir(parents=True, exist_ok=True)

    saved: list[models.Attachment] = []
    max_order = db.query(models.Attachment).filter(
        models.Attachment.report_id == report_id
    ).count()

    for f in files:
        # 副檔名檢查
        original_name = _safe_filename(f.filename or "file")
        ext = Path(original_name).suffix.lower()
        if ext not in EXT_TO_TYPE:
            raise HTTPException(400, f"不支援的檔案類型: {ext}")

        file_type, default_mime = EXT_TO_TYPE[ext]

        # 讀取並檢查大小
        content = await f.read()
        if len(content) > MAX_SIZE:
            raise HTTPException(413, f"檔案 {original_name} 超過 50MB")

        # 存檔 (uuid 前綴避免衝突)
        unique_name = f"{uuid.uuid4().hex[:8]}_{original_name}"
        disk_path = folder / unique_name
        disk_path.write_bytes(content)

        att = models.Attachment(
            report_id=report_id,
            file_type=file_type,
            file_name=original_name,
            file_path=str(disk_path.relative_to(settings.UPLOAD_DIR)),
            file_size=len(content),
            mime_type=f.content_type or default_mime,
            display_order=max_order + 1,
        )
        db.add(att)
        max_order += 1
        saved.append(att)

    db.commit()
    for a in saved:
        db.refresh(a)

    return [
        schemas.AttachmentResponse(
            id=a.id, file_type=a.file_type, file_name=a.file_name,
            file_size=a.file_size, mime_type=a.mime_type, display_order=a.display_order,
            url=_attachment_url(a.report_id, Path(a.file_path).name),
        )
        for a in saved
    ]


@router.delete("/attachments/{attachment_id}", status_code=204)
def delete_attachment(attachment_id: int, db: Session = Depends(get_db)):
    """刪除附件 (含磁碟檔案)"""
    att = db.query(models.Attachment).filter(models.Attachment.id == attachment_id).first()
    if not att:
        raise HTTPException(404, "Attachment not found")

    # 移除檔案 (即使不存在也不阻止 DB 刪除)
    disk_path = settings.UPLOAD_DIR / att.file_path
    try:
        if disk_path.exists():
            disk_path.unlink()
    except Exception:
        pass

    db.delete(att)
    db.commit()
    return None
