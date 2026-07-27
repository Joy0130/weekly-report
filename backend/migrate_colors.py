"""
色碼遷移 - 讓既有 DB 也套用最新色票
於容器啟動時執行 (seed 之後)
"""
from app.database import SessionLocal
from app import models


# 目標色票 (與 seed.py 保持一致)
SYSTEM_COLORS = {
    "SAP": "#3B82F6",       # Primary Blue
    "ORACLE": "#F59E0B",    # Secondary Amber
}

TAG_COLORS = {
    "需求分析": "#3B82F6",
    "系統設計": "#06B6D4",
    "開發": "#F59E0B",
    "測試": "#22C55E",
    "上線": "#C74634",
    "維運": "#475569",
}


def migrate_colors():
    db = SessionLocal()
    changed = 0

    for code, color in SYSTEM_COLORS.items():
        s = db.query(models.System).filter(models.System.code == code).first()
        if s and s.color != color:
            print(f"[MIGRATE] System {code}: {s.color} -> {color}")
            s.color = color
            changed += 1

    for name, color in TAG_COLORS.items():
        t = db.query(models.Tag).filter(models.Tag.name == name).first()
        if t and t.color != color:
            print(f"[MIGRATE] Tag {name}: {t.color} -> {color}")
            t.color = color
            changed += 1

    if changed:
        db.commit()
        print(f"[MIGRATE] {changed} 筆色碼已更新")
    else:
        print("[MIGRATE] 色碼皆為最新，無需更新")

    db.close()


if __name__ == "__main__":
    migrate_colors()
