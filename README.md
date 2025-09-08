# 💰 智慧記帳助理 Demo

這是一個使用 **Streamlit** 與 **SQLite** 建立的智慧記帳助理 Demo。  
使用者可以用自然語言輸入消費紀錄（例如「我今天花了 200 元搭計程車」），系統會解析出 **日期、金額、類別**，並存入資料庫。  
介面同時提供 **表格檢視** 和 **圖表分析**，讓你快速掌握支出狀況。

---

## 🚀 功能特色

-   **自然語言輸入**：輸入消費紀錄，系統會自動解析
-   **資料庫儲存**：使用 SQLite 保存紀錄
-   **表格檢視**：即時顯示所有紀錄，可刪除不需要的資料
-   **圖表分析**：
    -   長條圖：各類別支出總額
    -   圓餅圖：各類別支出比例
-   **匯出 CSV**：可將所有紀錄下載保存

---

## 📂 專案結構

```text
streamlit_demo/
├── app.py            # 主程式（Streamlit App）
├── requirements.txt  # 套件清單
├── .gitignore        # 忽略規則
└── README.md         # 說明文件
```

## 建立虛擬環境

```bash
python -m venv .venv
# Windows 啟用
.venv\Scripts\Activate.ps1
# macOS/Linux 啟用
source .venv/bin/activate
```

## 安裝套件

```bash
pip install -r requirements.txt
```

## 執行專案

```bash
streamlit run app.py
```
