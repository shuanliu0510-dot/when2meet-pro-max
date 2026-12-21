import os
import pandas as pd
import plotly.express as px
import streamlit as st

# 1. 網頁基本設定
st.set_page_config(page_title="When2meet Pro Max", page_icon="🕺", layout="wide")

st.markdown(
    """
    <style>
    .stButton>button { width: 100%; border-radius: 8px; font-weight: bold; }
    .block-container { padding-top: 2rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🕺 When2meet Pro Max｜表演性社團智慧排練網站")

# ==========================================
# 2. 共享資料庫讀寫引擎
# ==========================================
DATA_FILE = "schedule_data.csv"
time_slots = ["週一 18-20", "週一 20-22", "週三 18-20", "週五 18-20", "週日 14-16"]


def normalize_df(df: pd.DataFrame) -> pd.DataFrame:
    for slot in time_slots:
        if slot not in df.columns:
            df[slot] = False
        df[slot] = df[slot].astype(bool)
    return df


def init_default_data() -> pd.DataFrame:
    default_df = pd.DataFrame(
        [
            {"Name": "王小明", "Role": "編舞教學", "Group": "第一段", "週一 18-20": True, "週一 20-22": False, "週三 18-20": True, "週五 18-20": False, "週日 14-16": True},
            {"Name": "陳大壯", "Role": "編舞教學", "Group": "第二段", "週一 18-20": True, "週一 20-22": False, "週三 18-20": True, "週五 18-20": True, "週日 14-16": True},
            {"Name": "許小美", "Role": "一般組員", "Group": "第一段", "週一 18-20": True, "週一 20-22": True, "週三 18-20": False, "週五 18-20": True, "週日 14-16": True},
            {"Name": "林阿呆", "Role": "一般組員", "Group": "第二段", "週一 18-20": True, "週一 20-22": True, "週三 18-20": True, "週五 18-20": False, "週日 14-16": True},
            {"Name": "黃阿嘟", "Role": "一般組員", "Group": "第一段", "週一 18-20": True, "週一 20-22": True, "週三 18-20": True, "週五 18-20": True, "週日 14-16": False},
            {"Name": "蔡大碗", "Role": "一般組員", "Group": "第二段", "週一 18-20": False, "週一 20-22": True, "週三 18-20": True, "週五 18-20": False, "週日 14-16": True},
        ]
    )
    default_df.to_csv(DATA_FILE, index=False, encoding="utf-8-sig")
    return default_df


def load_data() -> pd.DataFrame:
    if not os.path.exists(DATA_FILE):
        return init_default_data()
    return normalize_df(pd.read_csv(DATA_FILE))


def save_data(df: pd.DataFrame) -> None:
    normalize_df(df).to_csv(DATA_FILE, index=False, encoding="utf-8-sig")


df = load_data()

# ==========================================
# 左右雙欄核心版面
# ==========================================
left_col, right_col = st.columns([1, 1.4], gap="large")

with left_col:
    st.subheader("📝 1. 填寫你的可用時間")
    st.caption("資料將即時寫入共享表格，所有組員皆可同步查看。")

    with st.form("availability_form"):
        user_name = st.text_input("你的姓名", placeholder="例如：張阿真")
        c1, c2 = st.columns(2)
        with c1:
            user_role = st.selectbox("社團身分", ["一般組員", "編舞教學"])
        with c2:
            user_group = st.selectbox("所屬舞段分組", ["第一段", "第二段", "全體"])

        st.markdown("**勾選你可以練舞的時段：**")
        selected_slots = {}
        cols = st.columns(2)
        for idx, slot in enumerate(time_slots):
            with cols[idx % 2]:
                selected_slots[slot] = st.checkbox(slot, value=False)

        submitted = st.form_submit_button("✅ 儲存並同步至團體時間表", type="primary")
        if submitted:
            clean_name = user_name.strip()
            if not clean_name:
                st.error("請先輸入你的姓名！")
            else:
                latest_df = load_data()
                new_row = {"Name": clean_name, "Role": user_role, "Group": user_group}
                new_row.update(selected_slots)

                latest_df = latest_df[latest_df["Name"] != clean_name]
                updated_df = pd.concat([latest_df, pd.DataFrame([new_row])], ignore_index=True)
                save_data(updated_df)
                st.success(f"已成功同步【{clean_name}】的時間！")
                st.rerun()

    st.divider()
    b1, b2 = st.columns(2)
    with b1:
        if st.button("🔄 刷新最新填答紀錄"):
            st.rerun()
    with b2:
        if st.button("🗑️ 重置為預設測試資料"):
            init_default_data()
            st.rerun()

    with st.expander("👥 查看目前已填寫的所有成員名單", expanded=True):
        st.dataframe(load_data(), use_container_width=True)

with right_col:
    st.subheader("📊 2. 團體時間柱狀圖與智慧篩選")

    df = load_data()
    all_teachers = df[df["Role"] == "編舞教學"]["Name"].tolist()
    all_members = df["Name"].tolist()

    f1, f2 = st.columns(2)
    with f1:
        mandatory_teachers = st.multiselect(
            "⭐ 必到關鍵角色 (教學)",
            options=all_teachers,
            default=all_teachers[:1] if all_teachers else [],
        )
    with f2:
        group_filter = st.selectbox("🎯 快速篩選舞段小組", ["全部成員", "第一段", "第二段"])

    if group_filter == "全部成員":
        default_targets = all_members
    else:
        group_m = df[df["Group"] == group_filter]["Name"].tolist()
        default_targets = list(dict.fromkeys(mandatory_teachers + group_m))

    target_members = st.multiselect(
        "🔍 反向篩選：指定本次參與成員",
        options=all_members,
        default=default_targets,
    )

    if not target_members:
        st.warning("請至少選擇一位目標成員。")
        st.stop()

    sub_df = df[df["Name"].isin(target_members)]

    summary_list = []
    for slot in time_slots:
        present = sub_df[sub_df[slot]]["Name"].tolist()
        absent = sub_df[~sub_df[slot]]["Name"].tolist()
        avail_teachers = df[(df["Role"] == "編舞教學") & (df[slot])]["Name"].tolist()
        missing_t = [t for t in mandatory_teachers if t not in present]

        is_valid = len(missing_t) == 0
        summary_list.append(
            {
                "時段": slot,
                "可到人數": len(present),
                "總目標人數": len(target_members),
                "關鍵教學狀態": "✅ 符合" if is_valid else f"❌ 缺 {','.join(missing_t)}",
                "is_valid": is_valid,
                "可帶舞教學": ", ".join(avail_teachers) if avail_teachers else "無",
                "出席名單": ", ".join(present) if present else "無",
                "缺席名單": ", ".join(absent) if absent else "全員到齊",
            }
        )

    res_df = pd.DataFrame(summary_list)

    fig = px.bar(
        res_df,
        x="時段",
        y="可到人數",
        color="關鍵教學狀態",
        text="可到人數",
        color_discrete_map={"✅ 符合": "#2E8B57"},
        title="各時段可出席人數與關鍵角色狀態（綠色＝必到教學皆可出席）",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(height=300, margin=dict(t=40, b=20, l=20, r=20), yaxis_range=[0, len(target_members) + 1])
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**📋 點選任一時段查看詳細出缺席名單：**")
    inspect_slot = st.selectbox("選擇檢視時段", options=time_slots, label_visibility="collapsed")
    row = res_df[res_df["時段"] == inspect_slot].iloc[0]

    m1, m2, m3 = st.columns(3)
    m1.metric("目標出席人數", f"{row['可到人數']} / {row['總目標人數']} 人")
    m2.metric("關鍵教學狀態", row["關鍵教學狀態"])
    m3.metric("可帶舞教學", row["可帶舞教學"])

    st.info(f"**✅ 可出席：** {row['出席名單']}\n\n**⚠️ 缺席者：** {row['缺席名單']}")
