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
from ui_brand import check_app_password

st.set_page_config(
    page_title="CRACKERS COFFEE ROASTERS | Roasting & Tasting Lab",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 다크 데이터 랩 전역 스타일
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');

      .stApp {
        background-color: #0B0E14;
        color: #E6EDF3;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      }
      .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 2rem !important;
        max-width: 1440px;
      }

      /* 상단 컴팩트 브랜드 헤더 */
      .lab-topbar {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 4px 0 8px 0;
      }
      .lab-logo-icon {
        width: 36px;
        height: 36px;
        border-radius: 9px;
        background: #131822;
        border: 1px solid #232A36;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.15rem;
      }
      .lab-brand-name {
        font-size: 1.02rem;
        font-weight: 700;
        color: #F0F6FC;
        letter-spacing: 0.03em;
        line-height: 1.2;
      }
      .lab-brand-sub {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.70rem;
        color: #7D8590;
        letter-spacing: 0.08em;
      }

      /* 새로고침 버튼 스타일 */
      .stButton > button {
        background-color: #131822 !important;
        color: #E6EDF3 !important;
        border: 1px solid #263040 !important;
        border-radius: 8px !important;
        font-size: 0.83rem !important;
        font-weight: 500 !important;
        padding: 0.42rem 0.9rem !important;
        transition: all 0.15s ease;
      }
      .stButton > button:hover {
        border-color: #10B981 !important;
        color: #10B981 !important;
        background-color: #16202A !important;
      }

      /* 상단 탭 네비게이션 */
      .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: #0F141D;
        padding: 5px;
        border-radius: 10px;
        border: 1px solid #1E2633;
        margin-top: 4px;
      }
      .stTabs [data-baseweb="tab"] {
        height: 36px;
        border-radius: 7px;
        padding: 0 14px;
        font-size: 0.85rem;
        font-weight: 500;
        color: #8B949E;
        background-color: transparent;
        border: none;
      }
      .stTabs [aria-selected="true"] {
        background-color: #182230 !important;
        color: #10B981 !important;
        border: 1px solid rgba(16, 185, 129, 0.35) !important;
        font-weight: 600 !important;
      }
      .stTabs [data-baseweb="tab-highlight"] {
        display: none;
      }

      /* 하단 미니멀 푸터 */
      .lab-footer {
        margin-top: 2.5rem;
        padding-top: 1rem;
        border-top: 1px solid #1B222E;
        text-align: center;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        color: #5C6673;
        letter-spacing: 0.04em;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

if not check_app_password(APP_ACCESS_PASSWORD):
    st.stop()


def refresh_sheets_and_rerun():
    fetch_all_sheets.clear()
    st.rerun()


# 상단 헤더 + 우측 새로고침 툴바
h_left, h_right = st.columns([4, 1.3], vertical_alignment="center")
with h_left:
    st.markdown(
        """
        <div class="lab-topbar">
          <div class="lab-logo-icon">☕</div>
          <div>
            <div class="lab-brand-name">CRACKERS COFFEE ROASTERS</div>
            <div class="lab-brand-sub">ROASTING &amp; TASTING DATA LAB</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with h_right:
    if st.button("🔄 구글 시트 최신 데이터 새로고침", use_container_width=True):
        refresh_sheets_and_rerun()

sheets_data, err_msg = fetch_all_sheets(WEB_APP_URL)
if err_msg:
    st.error(err_msg)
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
df_all_roasts = (
    pd.concat(all_roast_frames, ignore_index=True)
    if all_roast_frames
    else pd.DataFrame()
)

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
    render_tasting_input_tab(roast_df=df_all_roasts)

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

st.markdown(
    '<div class="lab-footer">© CRACKERS COFFEE ROASTERS · ROASTING &amp; TASTING WORKBENCH</div>',
    unsafe_allow_html=True,
)
