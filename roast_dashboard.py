import pandas as pd
import streamlit as st

from config_and_sheets import (
    APP_ACCESS_PASSWORD,
    DELETE_PASSWORD,
    WEB_APP_URL,
    fetch_all_sheets,
    get_machine_list,
    sheet_to_df,
)
from tab_notes_admin import render_admin_tab, render_notes_and_csv_tab
from tab_tasting import render_tasting_input_tab, render_tasting_review_tab
from tab_upload_guide import render_guide_tab, render_upload_tab
from ui_brand import (
    apply_brand_style,
    check_app_password,
    render_brand_footer,
    render_brand_header,
)

st.set_page_config(page_title="로스팅 & 테이스팅", page_icon="☕", layout="wide")
apply_brand_style()

if not check_app_password(APP_ACCESS_PASSWORD):
    st.stop()

render_brand_header()


def refresh_sheets_and_rerun():
    fetch_all_sheets.clear()
    st.rerun()


if st.button("🔄 구글 시트 최신 데이터 새로고침"):
    refresh_sheets_and_rerun()

sheets_data, err_msg = fetch_all_sheets(WEB_APP_URL)
if err_msg:
    st.error(err_msg)
    render_brand_footer()
    st.stop()

machine_tabs = get_machine_list(sheets_data)
df_tasting = sheet_to_df(sheets_data, "테이스팅_피드백")
df_notes = sheet_to_df(sheets_data, "로스터_조정노트")
df_presets = sheet_to_df(sheets_data, "프로밧_화력프리셋")

all_roast_frames = []
for m in machine_tabs:
    df_m = sheet_to_df(sheets_data, m)
    if not df_m.empty:
        df_m_copy = df_m.copy()
        df_m_copy["머신"] = m
        all_roast_frames.append(df_m_copy)
df_all_roasts = pd.concat(all_roast_frames, ignore_index=True) if all_roast_frames else pd.DataFrame()

# '2. 오늘의 로스팅 가이드'는 tab_upload_guide.py에 유지한 채 대시보드 표시만 잠시 숨김
tab1, tab3, tab4, tab5, tab6 = st.tabs([
    "📤 1. 로스팅 업로드",
    # "🧭 2. 오늘의 로스팅 가이드",
    "📱 3. 테이스팅 입력",
    "💬 4. 팀 테이스팅 리뷰",
    "🔧 5. 로스터 조정 노트 & 시계열 데이터",
    "⚙️ 6. 데이터 관리 (수정/삭제)",
])

with tab1:
    render_upload_tab(WEB_APP_URL, sheets_data, machine_tabs, df_presets, refresh_sheets_and_rerun)

# with tab2:
#     render_guide_tab(sheets_data, machine_tabs, df_tasting, df_notes)

with tab3:
    render_tasting_input_tab(WEB_APP_URL, df_all_roasts, refresh_sheets_and_rerun)

with tab4:
    render_tasting_review_tab(df_tasting)

with tab5:
    render_notes_and_csv_tab(
        WEB_APP_URL, sheets_data, machine_tabs, df_all_roasts, df_tasting, refresh_sheets_and_rerun
    )

with tab6:
    render_admin_tab(
        WEB_APP_URL, DELETE_PASSWORD, sheets_data, machine_tabs, df_tasting, df_notes, refresh_sheets_and_rerun
    )

render_brand_footer()
