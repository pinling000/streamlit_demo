import streamlit as st
import sqlite3
from contextlib import contextmanager
from datetime import datetime, date, timedelta
import re
import pandas as pd
import matplotlib.pyplot as plt

st.set_page_config(page_title="智慧記帳助理 Demo", page_icon="💰", layout="wide")

DB_PATH = "expenses.db"

# -----------------------------
# SQLite helpers
# -----------------------------
@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    with get_conn() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tx_date TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            raw_text TEXT,
            created_at TEXT NOT NULL
        )
        """)
        conn.commit()

@st.cache_data(show_spinner=False)
def load_data():
    with get_conn() as conn:
        df = pd.read_sql_query(
            "SELECT id, tx_date, amount, category, raw_text, created_at FROM expenses ORDER BY tx_date DESC, id DESC",
            conn
        )
    return df

def insert_expense(tx_date: str, amount: float, category: str, raw_text: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO expenses (tx_date, amount, category, raw_text, created_at) VALUES (?, ?, ?, ?, ?)",
            (tx_date, amount, category, raw_text, datetime.utcnow().isoformat())
        )
        conn.commit()

def delete_expense(row_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM expenses WHERE id = ?", (row_id,))
        conn.commit()

# -----------------------------
# Rule-based 解析（可先當作 LLM 的 placeholder）
# -----------------------------
CATEGORY_KEYWORDS = {
    "餐飲": ["餐", "吃", "午餐", "晚餐", "早餐", "咖啡", "飲料", "手搖", "超商", "麵", "飯", "便當", "吐司", "甜點"],
    "交通": ["捷運", "公車", "客運", "高鐵", "火車", "計程車", "uber", "uber taxi", "uberx", "油錢", "停車"],
    "購物": ["買", "衣服", "鞋", "包", "飾品", "電器", "雜貨", "momo", "蝦皮"],
    "娛樂": ["電影", "演唱會", "遊戲", "spotify", "apple music", "netflix"],
    "醫療": ["藥", "掛號", "牙醫", "健保"],
    "生活": ["水電", "瓦斯", "房租", "管理費", "電話費", "網路", "家用品", "清潔"],
}

def guess_category(text: str) -> str:
    t = text.lower()
    for cat, kws in CATEGORY_KEYWORDS.items():
        for k in kws:
            if k in t:
                return cat
    return "其他"

def parse_amount(text: str) -> float | None:
    # 抓「200 元」「65元」「65」
    m = re.search(r'(\d+(?:\.\d+)?)\s*元?', text.replace(",", ""))
    return float(m.group(1)) if m else None

def parse_date(text: str) -> date | None:
    t = text.strip()
    today = date.today()
    if "今天" in t:
        return today
    if "昨天" in t:
        return today - timedelta(days=1)
    # 2025/09/08 或 2025-09-08
    m = re.search(r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})', t)
    if m:
        y, mm, dd = map(int, m.groups())
        return date(y, mm, dd)
    # 9/8 or 09-08（年份省略→用今年）
    m2 = re.search(r'(\d{1,2})[/-](\d{1,2})', t)
    if m2:
        mm, dd = map(int, m2.groups())
        return date(today.year, mm, dd)
    return None

def parse_text_rule_based(text: str):
    """
    回傳：tx_date(str: YYYY-MM-DD) / amount(float) / category(str)
    若抓不到日期→預設今天；抓不到類別→猜測；抓不到金額→回傳 None 讓 UI 阻擋
    """
    amt = parse_amount(text)
    d = parse_date(text) or date.today()
    cat = guess_category(text)
    return d.strftime("%Y-%m-%d"), amt, cat

# -----------------------------
# UI
# -----------------------------
st.title("💰 智慧記帳助理 Demo（Streamlit + SQLite）")
st.caption("自然語言輸入 → 解析 → 寫入資料庫 → 即時表格 & 圖表")

with st.expander("🔧 初次使用 / 重整資料表", expanded=False):
    if st.button("建立/檢查資料表"):
        init_db()
        st.success("資料表就緒！")

# 左右欄
left, right = st.columns([1.1, 1])

# -----------------------------
# 新增紀錄（自然語言輸入）
# -----------------------------
with left:
    st.subheader("🗣️ 自然語言輸入")
    sample = "例如：我今天花了 200 元搭計程車 / 昨天在超商買咖啡 65 元 / 2025/09/07 午餐 120"
    raw_text = st.text_input("請輸入一筆支出", placeholder=sample)

    if st.button("解析這筆文字"):
        if not raw_text.strip():
            st.warning("請先輸入內容")
        else:
            tx_date, amt, cat = parse_text_rule_based(raw_text)
            if amt is None:
                st.error("解析不到金額，請在文字中包含金額，例如『65 元』")
            else:
                with st.form("confirm_form"):
                    st.write("請確認/修正後儲存：")
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        tx_date_fix = st.date_input("日期", value=datetime.strptime(tx_date, "%Y-%m-%d").date())
                    with c2:
                        amt_fix = st.number_input("金額", min_value=0.0, step=1.0, value=float(amt))
                    with c3:
                        cat_fix = st.selectbox(
                            "類別",
                            ["餐飲", "交通", "購物", "娛樂", "醫療", "生活", "其他"],
                            index=["餐飲","交通","購物","娛樂","醫療","生活","其他"].index(cat) if cat in ["餐飲","交通","購物","娛樂","醫療","生活","其他"] else 6
                        )
                    saved = st.form_submit_button("💾 儲存")
                    if saved:
                        insert_expense(tx_date_fix.strftime("%Y-%m-%d"), float(amt_fix), cat_fix, raw_text.strip())
                        st.success("已儲存！")
                        st.cache_data.clear()   # 清 cache
                        st.rerun()

    st.markdown("---")
    st.subheader("📥 匯入多筆（選填）")
    st.caption("每行一筆，例如：昨天在超商買咖啡 65 元")
    bulk_text = st.text_area("貼上多行文字", height=120, placeholder="今天午餐 120\n搭計程車 200\n2025/09/07 買牙膏 89")
    if st.button("批次解析 & 儲存"):
        if not bulk_text.strip():
            st.info("沒有內容可解析。")
        else:
            lines = [ln.strip() for ln in bulk_text.splitlines() if ln.strip()]
            ok, fail = 0, 0
            for ln in lines:
                tx_date, amt, cat = parse_text_rule_based(ln)
                if amt is None:
                    fail += 1
                    continue
                insert_expense(tx_date, float(amt), cat, ln)
                ok += 1
            st.success(f"完成：成功 {ok} 筆，失敗 {fail} 筆（失敗多半是解析不到金額）。")
            st.cache_data.clear()
            st.rerun()

# -----------------------------
# 資料表 + 篩選 + 刪除
# -----------------------------
with right:
    st.subheader("📊 記錄瀏覽 / 刪除")
    df = load_data()
    if df.empty:
        st.info("目前沒有資料。左側先新增一筆吧！")
    else:
        # 篩選
        min_d = pd.to_datetime(df["tx_date"]).min().date()
        max_d = pd.to_datetime(df["tx_date"]).max().date()
        d1, d2 = st.date_input("篩選日期區間", value=(min_d, max_d))
        cat_sel = st.multiselect("篩選類別", options=sorted(df["category"].unique().tolist()), default=None)

        view = df.copy()
        view["tx_date"] = pd.to_datetime(view["tx_date"]).dt.date
        if isinstance(d1, date) and isinstance(d2, date):
            view = view[(view["tx_date"] >= d1) & (view["tx_date"] <= d2)]
        if cat_sel:
            view = view[view["category"].isin(cat_sel)]

        st.dataframe(view, use_container_width=True, height=300)

        # 刪除
        with st.expander("🗑️ 刪除單筆"):
            ids = view["id"].astype(int).tolist()
            if ids:
                del_id = st.selectbox("選擇要刪除的 ID", ids)
                if st.button("刪除選取"):
                    delete_expense(int(del_id))
                    st.success("已刪除")
                    st.cache_data.clear()
                    st.rerun()
            else:
                st.caption("（目前篩選無資料）")

# -----------------------------
# 圖表：支出分佈
# -----------------------------
st.markdown("---")
st.header("📈 視覺化")

df_all = load_data()
if df_all.empty:
    st.info("沒有資料可視覺化。")
else:
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("各類別金額（長條圖）")
        cat_sum = df_all.groupby("category", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
        st.bar_chart(cat_sum, x="category", y="amount", use_container_width=True)

    with c2:
        st.subheader("各類別占比（圓餅圖）")
        fig, ax = plt.subplots()
        ax.pie(cat_sum["amount"], labels=cat_sum["category"], autopct="%1.1f%%", startangle=90)
        ax.axis("equal")
        st.pyplot(fig, use_container_width=True)

    st.subheader("📤 匯出 CSV")
    csv_bytes = df_all.to_csv(index=False).encode("utf-8-sig")
    st.download_button("下載所有紀錄 (CSV)", data=csv_bytes, file_name="expenses.csv", mime="text/csv")

# -----------------------------
# TODO: 接 LLM 模型
# -----------------------------
# 將 parse_text_rule_based(text) 改為呼叫你的 LLM：
# 1) 將 raw_text 丟到 LLM，要求輸出結構化欄位 {date, amount, category}
# 2) 解析 LLM 回傳，若 date/amount 缺漏，用 UI 讓使用者確認與補齊
# 3) 保留 raw_text 入庫（利於稽核與日後重新解析）
