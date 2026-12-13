import streamlit as st

# 크래커스 브랜드 컬러 팔레트
COLOR_DARK_ESPRESSO = "#2B1E16"   # 메인 어두운 갈색 (헤더, 타이틀)
COLOR_ROAST_AMBER = "#B45309"     # 포인트 로스트 앰버 (주요 버튼, 활성 요소)
COLOR_ROAST_AMBER_HOVER = "#92400E"
COLOR_BG_CREAM = "#FAF8F5"        # 부드러운 웜 크림 배경
COLOR_CARD_BG = "#FFFFFF"         # 카드 컴포넌트 흰색
COLOR_BORDER = "#E6DFD5"          # 연한 샌드 브라운 테두리
COLOR_TEXT_MAIN = "#37291F"       # 본문 짙은 갈색
COLOR_TEXT_MUTED = "#6B5A4E"      # 부가 설명 부드러운 갈색
COLOR_ALERT_BG = "#FFF6E9"        # 규칙 안내 상자 앰버 틴트
COLOR_ALERT_BORDER = "#F0D6B4"


def apply_brand_style():
    """대시보드 전반에 에스프레소 & 로스터리 워크벤치 테마 적용"""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700;900&display=swap');

        .stApp {{
            background-color: {COLOR_BG_CREAM};
            color: {COLOR_TEXT_MAIN};
            font-family: 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif;
        }}

        /* 상단 툴바에 헤더가 가려지지 않도록 여백 확보 */
        .block-container {{
            padding-top: 3.8rem !important;
            padding-bottom: 2.0rem !important;
            max-width: 1240px;
        }}

        .compact-header-bar {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: linear-gradient(135deg, {COLOR_DARK_ESPRESSO} 0%, #3D2B1F 100%);
            border-radius: 12px;
            padding: 14px 22px;
            margin-bottom: 14px;
            box-shadow: 0 4px 12px rgba(43, 30, 22, 0.12);
        }}
        .compact-header-title {{
            font-size: 1.35rem;
            font-weight: 700;
            color: #FFFDF9;
            letter-spacing: -0.02em;
            margin: 0;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .compact-header-sub {{
            font-size: 0.85rem;
            color: #D6C7BC;
            margin: 0;
            font-weight: 400;
        }}

        .rule-box {{
            background-color: {COLOR_ALERT_BG};
            border: 1px solid {COLOR_ALERT_BORDER};
            border-left: 5px solid {COLOR_ROAST_AMBER};
            border-radius: 10px;
            padding: 12px 16px;
            margin-bottom: 16px;
            font-size: 0.88rem;
            line-height: 1.55;
            color: {COLOR_TEXT_MAIN};
            box-shadow: 0 1px 3px rgba(43, 30, 22, 0.02);
        }}
        .rule-box p {{
            margin: 0 0 5px 0;
        }}
        .rule-box p:last-child {{
            margin-bottom: 0;
        }}
        .red-emphasis {{
            color: #C23A22;
            font-weight: 700;
        }}

        div[data-testid="stTabBar"] {{
            background-color: {COLOR_CARD_BG};
            border-radius: 10px;
            padding: 4px 8px;
            border: 1px solid {COLOR_BORDER};
            margin-bottom: 16px;
            box-shadow: 0 2px 5px rgba(43, 30, 22, 0.03);
        }}
        div[data-testid="stTabBar"] button {{
            font-size: 0.92rem !important;
            font-weight: 600 !important;
            color: {COLOR_TEXT_MUTED} !important;
            border-radius: 6px !important;
            padding: 8px 14px !important;
            margin: 2px !important;
        }}
        div[data-testid="stTabBar"] button[aria-selected="true"] {{
            background-color: #F5EFE8 !important;
            color: {COLOR_ROAST_AMBER} !important;
            border-bottom: 3px solid {COLOR_ROAST_AMBER} !important;
        }}

        div[data-testid="stForm"], .stForm {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER} !important;
            border-radius: 12px !important;
            padding: 20px !important;
            box-shadow: 0 2px 8px rgba(43, 30, 22, 0.04) !important;
        }}

        .stButton > button,
        .stFormSubmitButton > button {{
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-size: 0.92rem !important;
            transition: all 0.2s ease-in-out !important;
        }}
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {{
            background-color: {COLOR_ROAST_AMBER} !important;
            border-color: {COLOR_ROAST_AMBER} !important;
            color: #FFFFFF !important;
            box-shadow: 0 2px 4px rgba(180, 83, 9, 0.2) !important;
        }}
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover {{
            background-color: {COLOR_ROAST_AMBER_HOVER} !important;
            border-color: {COLOR_ROAST_AMBER_HOVER} !important;
            box-shadow: 0 3px 6px rgba(180, 83, 9, 0.3) !important;
        }}

        div[data-testid="stSlider"] {{
            padding-top: 5px;
        }}
        div[data-testid="stMarkdownContainer"] strong {{
            color: {COLOR_DARK_ESPRESSO};
        }}

        .compact-footer {{
            margin-top: 24px;
            padding: 14px 0;
            border-top: 1px solid {COLOR_BORDER};
            text-align: center;
            color: {COLOR_TEXT_MUTED};
            font-size: 0.8rem;
            letter-spacing: 0.02em;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_filename_rule_box():
    """업로드 규칙 상자 (접기/펼치기)"""
    with st.expander("📌 아티산 파일명 규칙 & 자동 보관 안내 (클릭해서 열기)", expanded=False):
        st.markdown(
            """
            <div class="rule-box" style="margin-bottom: 0;">
                <p>📌 <strong>[파일명 규칙]</strong> <code>원두명 중량 배치순번.alog</code>으로 저장해 주세요. (예: <span class="red-emphasis">리허설 12kg 1번.alog</span>, <span class="red-emphasis">리허설 12kg 2번.alog</span>)</p>
                <p>📌 같은 날 같은 원두를 두 번 볶아 섞어 보관할 때도 위처럼 1번, 2번으로 각각 파일명을 짓되, 업로드 미리보기 표의 <strong>'원두' 칸을 똑같이(예: 리허설)</strong> 맞춰 저장하시면 직원용 테이스팅 화면에서 자동으로 하나로 합쳐집니다.</p>
                <p>💾 <strong>[원본(.alog) & 시계열 CSV 자동 보관]</strong> 업로드 시 원본 .alog 파일과 정제된 시계열 CSV가 구글 드라이브(<code>로스팅_원본시계열_DB</code>)에 자동 저장되며, 5번 탭에서 다시 내려받을 수 있습니다.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_brand_footer():
    """하단 크레딧 푸터 렌더링"""
    st.markdown(
        """
        <div class="compact-footer">
            © 2026 CRACKERS COFFEE ROASTERS · 제주 한경 & 대정 로스터리 · ROASTING & TASTING WORKBENCH
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_filename_rule_box():
    """업로드 규칙 상자"""
    st.markdown(
        """
        <div class="rule-box">
            <p>📌 <strong>[파일명 규칙]</strong> <code>원두명 중량 배치순번.alog</code>으로 저장해 주세요. (예: <span class="red-emphasis">리허설 12kg 1번.alog</span>, <span class="red-emphasis">리허설 12kg 2번.alog</span>)</p>
            <p>📌 같은 날 같은 원두를 두 번 볶아 섞어 보관할 때도 위처럼 1번, 2번으로 각각 파일명을 짓되, 업로드 미리보기 표의 <strong>'원두' 칸을 똑같이(예: 리허설)</strong> 맞춰 저장하시면 직원용 테이스팅 화면에서 자동으로 하나로 합쳐집니다.</p>
            <p>💾 <strong>[원본(.alog) & 시계열 CSV 자동 보관]</strong> 업로드 시 원본 .alog 파일과 정제된 시계열 CSV가 구글 드라이브(<code>로스팅_원본시계열_DB</code>)에 자동 저장되며, 5번 탭에서 다시 내려받을 수 있습니다.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def check_app_password(correct_pw: str) -> bool:
    """로그인 화면"""
    if "app_authenticated" not in st.session_state:
        st.session_state["app_authenticated"] = False

    if st.session_state["app_authenticated"]:
        return True

    st.markdown(
        f"""
        <div style="text-align: center; margin-top: 80px; margin-bottom: 24px;">
            <h2 style="color: {COLOR_DARK_ESPRESSO}; font-weight: 800; margin-bottom: 6px;">
                ☕ CRACKERS COFFEE ROASTERS
            </h2>
            <p style="color: {COLOR_TEXT_MUTED}; font-size: 0.95rem;">
                로스팅 & 테이스팅 데이터베이스 로그인
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("app_login_form_v3"):
        pw_input = st.text_input("접속 비밀번호를 입력해 주세요", type="password")
        submit = st.form_submit_button("입장하기", type="primary", use_container_width=True)

        if submit:
            if pw_input == correct_pw:
                st.session_state["app_authenticated"] = True
                st.rerun()
            else:
                st.error("비밀번호가 올바르지 않습니다.")

    return False
