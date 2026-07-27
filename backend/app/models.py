from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Boolean,
    UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from app.database import Base


class System(Base):
    """系統 (SAP / Oracle)"""
    __tablename__ = "systems"

    id = Column(Integer, primary_key=True)
    code = Column(String(20), unique=True, nullable=False, index=True)  # SAP / ORACLE
    name = Column(String(100), nullable=False)
    description = Column(Text)
    icon = Column(String(50))            # bootstrap icon name
    color = Column(String(20))           # hex color
    logo_path = Column(String(255))      # 相對於 UPLOAD_DIR 的 logo 圖片路徑 (選填)
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_by = Column(String(50))      # 建立者姓名
    updated_by = Column(String(50))      # 最後更新者姓名
    created_at = Column(DateTime, default=datetime.utcnow)

    reports = relationship("Report", back_populates="system", cascade="all, delete-orphan")


class Report(Base):
    """週報卡片"""
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True)
    system_id = Column(Integer, ForeignKey("systems.id"), nullable=False, index=True)
    week_no = Column(Integer, nullable=False)
    meeting_name = Column(String(200), nullable=False)
    meeting_date = Column(DateTime, nullable=False)
    participants = Column(Text)                  # JSON array string
    summary = Column(Text)                        # 摘要
    content_markdown = Column(Text)               # 主要 Markdown 內容
    status = Column(String(20), default="draft")  # draft / published
    view_count = Column(Integer, default=0)
    created_by = Column(String(50))               # 建立者姓名
    updated_by = Column(String(50))                # 最後更新者姓名
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    system = relationship("System", back_populates="reports")
    attachments = relationship("Attachment", back_populates="report", cascade="all, delete-orphan")
    mindmaps = relationship("Mindmap", back_populates="report", cascade="all, delete-orphan")
    tags = relationship("Tag", secondary="report_tags", back_populates="reports")

    __table_args__ = (
        UniqueConstraint("system_id", "week_no", name="uq_system_week"),
        Index("ix_report_meeting_date", "meeting_date"),
    )


class Attachment(Base):
    """附件 (Word/PDF/圖片/簡報)"""
    __tablename__ = "attachments"

    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False, index=True)
    file_type = Column(String(20))       # word / pdf / image / ppt
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)
    mime_type = Column(String(100))
    display_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    report = relationship("Report", back_populates="attachments")


class Mindmap(Base):
    """心智圖 (markmap)"""
    __tablename__ = "mindmaps"

    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    markdown_content = Column(Text, nullable=True)   # 保留 (未來可存原始 markdown)
    html_content = Column(Text, nullable=True)       # 使用者從 markmap.js.org 下載的完整 HTML
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    report = relationship("Report", back_populates="mindmaps")


class Tag(Base):
    """標籤"""
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    color = Column(String(20), default="#3B82F6")
    created_by = Column(String(50))      # 建立者姓名
    updated_by = Column(String(50))      # 最後更新者姓名
    created_at = Column(DateTime, default=datetime.utcnow)

    reports = relationship("Report", secondary="report_tags", back_populates="tags")


class ReportTag(Base):
    """週報標籤中介表"""
    __tablename__ = "report_tags"

    report_id = Column(Integer, ForeignKey("reports.id"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("tags.id"), primary_key=True)
