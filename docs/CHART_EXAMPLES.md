# Chart.js 圖表範例 - 週報系統 Markdown 支持

## 📊 Markdown 中支持的圖表區塊

在週報的 Markdown 內容中，使用 ` ```chart ` 圍起的 JSON 配置來插入圖表。

---

## 1️⃣ 柱狀圖 (Bar Chart)

**圖表名稱：** Bar Chart

```chart
{
  "type": "bar",
  "data": {
    "labels": ["Q1", "Q2", "Q3", "Q4"],
    "datasets": [
      {
        "label": "營收",
        "data": [10, 20, 15, 25],
        "backgroundColor": "#3B82F6"
      },
      {
        "label": "成本",
        "data": [8, 12, 10, 15],
        "backgroundColor": "#EF4444"
      }
    ]
  },
  "options": {
    "indexAxis": "x",
    "responsive": true
  }
}
```

---

## 2️⃣ 折線圖 (Line Chart)

**圖表名稱：** Line Chart

```chart
{
  "type": "line",
  "data": {
    "labels": ["1月", "2月", "3月", "4月", "5月", "6月"],
    "datasets": [
      {
        "label": "訪客數",
        "data": [65, 59, 80, 81, 56, 55],
        "borderColor": "#3B82F6",
        "backgroundColor": "rgba(59, 130, 246, 0.1)",
        "tension": 0.3,
        "fill": true
      },
      {
        "label": "轉化率",
        "data": [12, 19, 15, 25, 22, 30],
        "borderColor": "#10B981",
        "backgroundColor": "rgba(16, 185, 129, 0.1)",
        "tension": 0.3,
        "fill": true
      }
    ]
  }
}
```

---

## 3️⃣ 圓餅圖 (Pie Chart)

**圖表名稱：** Pie Chart

```chart
{
  "type": "pie",
  "data": {
    "labels": ["Chrome", "Firefox", "Safari", "Edge"],
    "datasets": [
      {
        "data": [45, 25, 15, 15],
        "backgroundColor": [
          "#3B82F6",
          "#F59E0B",
          "#10B981",
          "#EF4444"
        ]
      }
    ]
  },
  "options": {
    "responsive": true
  }
}
```

---

## 4️⃣ 圓環圖 (Doughnut Chart)

**圖表名稱：** Doughnut Chart

```chart
{
  "type": "doughnut",
  "data": {
    "labels": ["完成", "進行中", "待開始"],
    "datasets": [
      {
        "data": [65, 25, 10],
        "backgroundColor": [
          "#10B981",
          "#F59E0B",
          "#EF4444"
        ],
        "borderColor": "#fff"
      }
    ]
  }
}
```

---

## 5️⃣ 水平柱狀圖 (Horizontal Bar Chart)

**圖表名稱：** Horizontal Bar Chart

```chart
{
  "type": "bar",
  "data": {
    "labels": ["Windows", "macOS", "Linux", "iOS", "Android"],
    "datasets": [
      {
        "label": "市場佔有率",
        "data": [26, 15, 8, 32, 19],
        "backgroundColor": "#8B5CF6"
      }
    ]
  },
  "options": {
    "indexAxis": "y",
    "responsive": true
  }
}
```

---

## 6️⃣ 混合圖表 (Mixed Chart - 柱狀 + 折線)

**圖表名稱：** Mixed Bar + Line Chart

```chart
{
  "type": "bar",
  "data": {
    "labels": ["Week 1", "Week 2", "Week 3", "Week 4"],
    "datasets": [
      {
        "type": "bar",
        "label": "銷售額",
        "data": [1000, 1500, 1200, 1800],
        "backgroundColor": "#3B82F6"
      },
      {
        "type": "line",
        "label": "增長率 (%)",
        "data": [10, 15, 12, 18],
        "borderColor": "#EF4444",
        "fill": false,
        "yAxisID": "y1"
      }
    ]
  }
}
```

---

## 7️⃣ 雷達圖 (Radar Chart)

**圖表名稱：** Radar Chart

```chart
{
  "type": "radar",
  "data": {
    "labels": ["功能", "效能", "可靠性", "安全性", "易用性"],
    "datasets": [
      {
        "label": "產品 A",
        "data": [80, 85, 75, 90, 88],
        "borderColor": "#3B82F6",
        "backgroundColor": "rgba(59, 130, 246, 0.2)"
      },
      {
        "label": "產品 B",
        "data": [70, 80, 88, 85, 80],
        "borderColor": "#10B981",
        "backgroundColor": "rgba(16, 185, 129, 0.2)"
      }
    ]
  }
}
```

---

## 8️⃣ 氣泡圖 (Bubble Chart)

**圖表名稱：** Bubble Chart

```chart
{
  "type": "bubble",
  "data": {
    "datasets": [
      {
        "label": "產品線 A",
        "data": [
          {"x": 10, "y": 20, "r": 15},
          {"x": 15, "y": 25, "r": 20}
        ],
        "backgroundColor": "rgba(59, 130, 246, 0.6)"
      },
      {
        "label": "產品線 B",
        "data": [
          {"x": 20, "y": 30, "r": 25},
          {"x": 25, "y": 35, "r": 30}
        ],
        "backgroundColor": "rgba(16, 185, 129, 0.6)"
      }
    ]
  }
}
```

---

## 9️⃣ 散點圖 (Scatter Chart)

**圖表名稱：** Scatter Chart

```chart
{
  "type": "scatter",
  "data": {
    "datasets": [
      {
        "label": "實驗組 A",
        "data": [
          {"x": 10, "y": 20},
          {"x": 15, "y": 25},
          {"x": 20, "y": 18},
          {"x": 25, "y": 30}
        ],
        "backgroundColor": "#3B82F6"
      }
    ]
  }
}
```

---

## 🔟 堆疊柱狀圖 (Stacked Bar Chart)

**圖表名稱：** Stacked Bar Chart

```chart
{
  "type": "bar",
  "data": {
    "labels": ["Q1", "Q2", "Q3", "Q4"],
    "datasets": [
      {
        "label": "線上銷售",
        "data": [50, 60, 55, 70],
        "backgroundColor": "#3B82F6"
      },
      {
        "label": "線下銷售",
        "data": [30, 40, 45, 50],
        "backgroundColor": "#10B981"
      },
      {
        "label": "合作銷售",
        "data": [20, 25, 30, 35],
        "backgroundColor": "#F59E0B"
      }
    ]
  },
  "options": {
    "scales": {
      "x": {
        "stacked": true
      },
      "y": {
        "stacked": true
      }
    }
  }
}
```

---

## 🎨 常用顏色代碼

```
藍色     #3B82F6
綠色     #10B981
紅色     #EF4444
黃色     #F59E0B
紫色     #8B5CF6
青色     #06B6D4
粉紅     #EC4899
```

---

## 💡 使用提示

1. **複製範例** - 直接複製上方的 `chart` 區塊到你的 Markdown 中
2. **修改數據** - 更新 `data` 和 `labels` 欄位
3. **調整標題** - 修改 `label` 來自訂圖表標籤
4. **自訂顏色** - 使用上方顏色代碼或自訂 HEX 色碼

---

## ⚠️ 注意事項

- JSON 必須是有效格式（逗號、引號要正確）
- 不要在 `labels` 或 `data` 中使用過長的文字
- 數據點越多，圖表效果越好
- 不同圖表類型需要不同的數據結構
