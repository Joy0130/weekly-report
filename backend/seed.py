"""
種子資料腳本
執行: python seed.py
"""
import json
from datetime import datetime, timedelta
from app.database import SessionLocal, init_db
from app import models


def seed():
    init_db()
    db = SessionLocal()

    # 若已有資料則跳過
    if db.query(models.System).count() > 0:
        print("[SKIP] 資料已存在，若要重建請先刪除 data/treports.db")
        return

    # === Systems ===
    sap = models.System(
        code="SAP",
        name="SAP 系統",
        description="SAP 企業資源規劃系統導入週報",
        icon="bi-diagram-3-fill",
        color="#3B82F6",  # Primary Blue
        sort_order=1,
    )
    oracle = models.System(
        code="ORACLE",
        name="Oracle 系統",
        description="Oracle 企業資源規劃系統導入週報",
        icon="bi-database-fill",
        color="#F59E0B",  # Amber (Secondary)
        sort_order=2,
    )
    db.add_all([sap, oracle])
    db.commit()

    # === Tags ===
    tags_data = [
        ("需求分析", "#3B82F6"),  # Primary
        ("系統設計", "#06B6D4"),  # Accent
        ("開發", "#F59E0B"),      # Secondary
        ("測試", "#22C55E"),      # Success
        ("上線", "#C74634"),      # Danger
        ("維運", "#475569"),      # Muted
    ]
    tags = {}
    for name, color in tags_data:
        tag = models.Tag(name=name, color=color)
        db.add(tag)
        tags[name] = tag
    db.commit()

    # === Reports for SAP ===
    base_date = datetime(2025, 8, 4)
    sap_reports = [
        {
            "week_no": 1,
            "meeting_name": "SAP 專案啟動會議",
            "meeting_date": base_date,
            "participants": json.dumps(["王經理", "李專員", "張顧問", "陳工程師"]),
            "summary": "確立 SAP 專案範圍、技術架構與時程規劃",
            "content_markdown": """# 第 1 週 SAP 專案啟動

## 會議重點
- 完成專案啟動會議
- 確立開發團隊組織架構
- 制定 33 週開發時程表

## 技術決策
- **前端**: Vue 3 + Vite + TailwindCSS
- **後端**: NestJS + Oracle Database
- **部署**: Docker + Kubernetes

## 下週規劃
1. 完成系統架構設計
2. 啟動資料庫設計工作
3. 建立 CI/CD 環境
""",
            "status": "published",
            "tags": ["需求分析", "系統設計"],
        },
        {
            "week_no": 2,
            "meeting_name": "SAP 資料庫設計評審",
            "meeting_date": base_date + timedelta(days=7),
            "participants": json.dumps(["王經理", "李專員", "資料庫顧問"]),
            "summary": "完成核心資料表設計與索引優化建議",
            "content_markdown": """# 第 2 週 資料庫設計

## 已完成
- 核心資料表 ER 圖繪製
- 主要索引策略確認
- 資料遷移方案初稿

## 待處理
- 效能測試環境準備
- 資料清洗規則定義
""",
            "status": "published",
            "tags": ["系統設計", "開發"],
        },
        {
            "week_no": 3,
            "meeting_name": "SAP 模組開發進度檢討",
            "meeting_date": base_date + timedelta(days=14),
            "participants": json.dumps(["王經理", "李專員", "張顧問", "全體開發團隊"]),
            "summary": "人事、薪資模組開發進度 45%",
            "content_markdown": """# 第 3 週 模組開發

## 進度
| 模組 | 完成度 |
|------|--------|
| 人事管理 | 45% |
| 薪資計算 | 30% |
| 出勤管理 | 20% |

## 議題
- API 設計規範需統一
- 前後端交付規格待對齊
""",
            "status": "published",
            "tags": ["開發"],
        },
    ]

    # === Reports for Oracle ===
    oracle_reports = [
        {
            "week_no": 1,
            "meeting_name": "Oracle 遷移專案啟動",
            "meeting_date": base_date,
            "participants": json.dumps(["林經理", "劉架構師", "吳工程師"]),
            "summary": "Oracle 19c 遷移專案啟動，範圍界定與風險評估",
            "content_markdown": """# 第 1 週 Oracle 遷移啟動

## 專案目標
從 Oracle 12c 遷移至 19c，優化效能與強化安全性

## 範圍
- 資料庫版本升級
- PL/SQL 程式碼相容性檢查
- 應用程式連線設定調整
""",
            "status": "published",
            "tags": ["需求分析"],
        },
        {
            "week_no": 2,
            "meeting_name": "Oracle 效能測試",
            "meeting_date": base_date + timedelta(days=7),
            "participants": json.dumps(["林經理", "劉架構師", "測試團隊"]),
            "summary": "壓力測試結果分析與調校建議",
            "content_markdown": """# 第 2 週 Oracle 效能測試

## 測試結果
- 平均回應時間降低 32%
- TPS 提升 45%
- 記憶體使用最佳化 20%
""",
            "status": "published",
            "tags": ["測試"],
        },
    ]

    for r in sap_reports:
        tag_names = r.pop("tags")
        report = models.Report(system_id=sap.id, **r)
        report.tags = [tags[n] for n in tag_names]
        db.add(report)

    for r in oracle_reports:
        tag_names = r.pop("tags")
        report = models.Report(system_id=oracle.id, **r)
        report.tags = [tags[n] for n in tag_names]
        db.add(report)

    db.commit()
    db.close()
    print("[OK] Seed 完成")
    print(f"  Systems: 2 (SAP, Oracle)")
    print(f"  Reports: {len(sap_reports) + len(oracle_reports)}")
    print(f"  Tags: {len(tags_data)}")


if __name__ == "__main__":
    seed()
