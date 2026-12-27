import pandas as pd
import streamlit as st

from config_and_sheets import (
    APP_ACCESS_PASSWORD,
    DELETE_PASSWORD,
    WEB_APP_URL,
    fetch_all_sheets,
    get_machine_list,
    load_all_tasting_df,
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
    initial_sidebar_state="expanded",
)

# 다크 데이터 랩 전역 스타일 (상단 여백 확보 + 사이드바 메뉴 스타일링)
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');

      .stApp {
        background-color: #0B0E14;
        color: #E6EDF3;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      }

      /* Streamlit Cloud 상단 툴바에 가려지지 않도록 상단 패딩 충분히 확보 */
      .block-container {
        padding-top: 3.6rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 1440px;
      }

      /* 사이드바 다크 랩 스타일 */
      section[data-testid="stSidebar"] {
        background-color: #0F141D !important;
        border-right: 1px solid #1E2633 !important;
      }
      section[data-testid="stSidebar"] .block-container {
        padding-top: 1.4rem !important;
      }

      .lab-sidebar-brand {
        display: flex;
        align-items: center;
        gap: 11px;
        padding: 4px 2px 14px 2px;
        border-bottom: 1px solid #1E2633;
        margin-bottom: 14px;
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
        flex-shrink: 0;
      }
      .lab-brand-name {
        font-size: 0.94rem;
        font-weight: 700;
        color: #F0F6FC;
        letter-spacing: 0.02em;
        line-height: 1.25;
      }
      .lab-brand-sub {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.65rem;
        color: #7D8590;
        letter-spacing: 0.07em;
      }

      /* 사이드바 라디오 메뉴를 깔끔한 네비게이션 버튼처럼 스타일링 */
      section[data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 6px;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] > label {
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 9px;
        padding: 9px 12px !important;
        margin: 0 !important;
        transition: all 0.15s ease;
        cursor: pointer;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
        background-color: #161E2B;
        border-color: #263040;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
        background-color: #182230;
        border: 1px solid rgba(16, 185, 129, 0.45);
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p {
        color: #10B981 !important;
        font-weight: 600 !important;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {
        display: none;
      }

      /* 버튼 스타일 */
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


sheets_data, err_msg = fetch_all_sheets(WEB_APP_URL)
if err_msg:
    st.error(err_msg)
    st.stop()

machine_tabs = get_machine_list(sheets_data)
df_tasting = load_all_tasting_df(sheets_data)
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

MENU_ITEMS = [
    "📱 1. 테이스팅 입력",
    "💬 2. 팀 테이스팅 리뷰",
    "📤 3. 로스팅 업로드",
    "🔧 4. 로스터 조정 노트 & 커브 비교",
    "⚙️ 5. 데이터 관리 (수정/삭제)",
]

with st.sidebar:
    st.markdown(
        """
        <div class="lab-sidebar-brand">
          <div class="lab-logo-icon">☕</div>
          <div>
            <div class="lab-brand-name">CRACKERS COFFEE</div>
            <div class="lab-brand-sub">ROASTING &amp; TASTING LAB</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    selected_menu = st.radio(
        "메뉴 선택",
        MENU_ITEMS,
        index=0,
        label_visibility="collapsed",
        key="main_sidebar_nav",
    )

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
    if st.button("🔄 구글 시트 최신 데이터 새로고침", use_container_width=True):
        refresh_sheets_and_rerun()

if selected_menu == MENU_ITEMS[0]:
    render_tasting_input_tab(
        roast_df=df_all_roasts,
        web_app_url=WEB_APP_URL,
        on_data_changed=refresh_sheets_and_rerun,
    )
elif selected_menu == MENU_ITEMS[1]:
    render_tasting_review_tab(df_tasting, df_all_roasts)
elif selected_menu == MENU_ITEMS[2]:
    render_upload_tab(WEB_APP_URL, sheets_data, machine_tabs, df_presets, refresh_sheets_and_rerun)
elif selected_menu == MENU_ITEMS[3]:
    render_notes_and_csv_tab(
        WEB_APP_URL, sheets_data, machine_tabs, df_all_roasts, df_tasting, refresh_sheets_and_rerun
    )
elif selected_menu == MENU_ITEMS[4]:
    render_admin_tab(
        WEB_APP_URL, DELETE_PASSWORD, sheets_data, machine_tabs, df_tasting, df_notes, refresh_sheets_and_rerun
    )

st.markdown(
    '<div class="lab-footer">© CRACKERS COFFEE ROASTERS · ROASTING &amp; TASTING WORKBENCH</div>',
    unsafe_allow_html=True,
)
