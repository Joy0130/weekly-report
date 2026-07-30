from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


# ============ System ============
class SystemBase(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    sort_order: int = 0


class SystemResponse(SystemBase):
    id: int
    is_active: bool
    logo_url: Optional[str] = None
    report_count: Optional[int] = 0
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============ Tag ============
class TagBase(BaseModel):
    name: str
    color: str = "#3B82F6"


class TagResponse(TagBase):
    id: int
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


# ============ Report ============
class ReportBase(BaseModel):
    system_id: int
    week_no: int
    meeting_name: str
    meeting_date: datetime
    participants: Optional[str] = None
    summary: Optional[str] = None
    content_markdown: Optional[str] = None
    status: str = "draft"


class ReportCreate(ReportBase):
    tag_ids: list[int] = []


class ReportUpdate(BaseModel):
    system_id: Optional[int] = None
    week_no: Optional[int] = None
    meeting_name: Optional[str] = None
    meeting_date: Optional[datetime] = None
    participants: Optional[str] = None
    summary: Optional[str] = None
    content_markdown: Optional[str] = None
    status: Optional[str] = None
    tag_ids: Optional[list[int]] = None


class ReportListItem(BaseModel):
    """目錄頁使用的精簡版"""
    id: int
    system_id: int
    week_no: int
    meeting_name: str
    meeting_date: datetime
    participants: Optional[str] = None
    summary: Optional[str] = None
    status: str
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    tags: list[TagResponse] = []

    model_config = ConfigDict(from_attributes=True)


class AttachmentResponse(BaseModel):
    id: int
    file_type: Optional[str]
    file_name: str
    file_size: Optional[int]
    mime_type: Optional[str]
    display_order: int
    url: Optional[str] = None            # 公開存取 URL

    model_config = ConfigDict(from_attributes=True)


class MindmapCreate(BaseModel):
    title: str = "心智圖"
    html_content: str                    # 使用者從 markmap.js.org 下載的完整 HTML
    markdown_content: Optional[str] = None


class MindmapResponse(BaseModel):
    id: int
    title: str
    markdown_content: Optional[str] = None
    html_content: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ReportDetail(ReportListItem):
    content_markdown: Optional[str] = None
    view_count: int
    created_at: datetime
    updated_at: datetime
    attachments: list[AttachmentResponse] = []
    mindmaps: list[MindmapResponse] = []
    system: SystemResponse


# ============ Auth ============
class LoginRequest(BaseModel):
    username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class UserInfo(BaseModel):
    sub: str
    preferred_username: str
    name: str
    email: Optional[str] = None
    groups: list[str] = []


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    refresh_expires_in: int = 0
    token_type: str


class LoginResponse(TokenResponse):
    user: UserInfo
