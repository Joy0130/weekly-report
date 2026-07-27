"""公開週報詳情"""
from pathlib import Path
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app import models, schemas

router = APIRouter(prefix="/api/reports", tags=["public-reports"])


@router.get("/{report_id}", response_model=schemas.ReportDetail)
def get_report(report_id: int, db: Session = Depends(get_db)):
    """取得單一週報詳情 (僅 published)"""
    report = db.query(models.Report).filter(
        models.Report.id == report_id,
        models.Report.status == "published",
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found or not published")

    # 瀏覽次數 +1
    report.view_count = (report.view_count or 0) + 1
    db.commit()
    db.refresh(report)

    # 為附件補上 URL（使用 API 端點而不是靜態文件，避免中文檔名編碼問題）
    for a in report.attachments:
        a.url = f"/api/reports/{a.report_id}/attachments/{a.id}/download"

    return report


@router.get("/{report_id}/attachments/{attachment_id}/download")
def download_attachment(
    report_id: int,
    attachment_id: int,
    mode: str = "attachment",
    db: Session = Depends(get_db),
):
    """下載或預覽附件（支援中文檔名）

    Args:
        mode: "attachment" 下載模式 / "inline" 預覽模式
    """
    report = db.query(models.Report).filter(
        models.Report.id == report_id,
        models.Report.status == "published",
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found or not published")

    att = db.query(models.Attachment).filter(
        models.Attachment.id == attachment_id,
        models.Attachment.report_id == report_id,
    ).first()
    if not att:
        raise HTTPException(status_code=404, detail="Attachment not found")

    disk_path = settings.UPLOAD_DIR / att.file_path
    if not disk_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    media_type = att.mime_type or "application/octet-stream"

    # 預覽模式（inline）- 設置 Content-Disposition: inline
    if mode == "inline":
        return FileResponse(
            path=disk_path,
            media_type=media_type,
            headers={"Content-Disposition": "inline"},
        )

    # 下載模式（attachment）- 設置 Content-Disposition: attachment with filename
    # HTTP header 只能是 latin-1，filename= 不能直接放中文，需用 ASCII fallback +
    # RFC 5987 的 filename*=UTF-8'' 讓支援的瀏覽器顯示正確檔名
    safe_filename = quote(att.file_name, safe='.-_')
    ascii_fallback = att.file_name.encode("ascii", "ignore").decode("ascii").strip() or "download"
    return FileResponse(
        path=disk_path,
        media_type=media_type,
        headers={
            "Content-Disposition": f"attachment; filename=\"{ascii_fallback}\"; filename*=UTF-8''{safe_filename}"
        },
    )
