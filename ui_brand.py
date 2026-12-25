import streamlit as st

# 다크 데이터 랩 브랜드 팔레트 (roast_dashboard.py와 통일)
LAB_BG = "#0B0E14"
LAB_SURFACE = "#131822"
LAB_BORDER = "#232A36"
LAB_EMERALD = "#10B981"
LAB_AMBER = "#F59E0B"
LAB_TEXT_MAIN = "#E6EDF3"
LAB_TEXT_MUTED = "#8B949E"


def render_filename_rule_box():
    """업로드 파일명 규칙 & 자동 보관 안내 (다크 테마 통일)"""
    with st.expander("📌 아티산 파일명 규칙 & 자동 보관 안내 (클릭해서 열기)", expanded=False):
        st.markdown(
            f"""
            <div style="
                background-color: {LAB_SURFACE};
                border: 1px solid {LAB_BORDER};
                border-left: 4px solid {LAB_EMERALD};
                border-radius: 10px;
                padding: 14px 18px;
                font-size: 0.87rem;
                line-height: 1.6;
                color: {LAB_TEXT_MAIN};
            ">
                <p style="margin: 0 0 6px 0;">
                    📌 <strong>[파일명 규칙]</strong>
                    <code style="background:#1C2431; color:#6EE7B7; padding:2px 6px; border-radius:4px;">원두명 중량 배치순번.alog</code>으로 저장해 주세요.
                    (예: <span style="color:{LAB_AMBER}; font-weight:700;">리허설 12kg 1번.alog</span>,
                    <span style="color:{LAB_AMBER}; font-weight:700;">리허설 12kg 2번.alog</span>)
                </p>
                <p style="margin: 0 0 6px 0;">
                    📌 같은 날 같은 원두를 두 번 볶아 섞어 보관할 때도 위처럼 1번, 2번으로 각각 파일명을 짓되,
                    업로드 미리보기 표의 <strong>'원두' 칸을 똑같이(예: 리허설)</strong> 맞춰 저장하시면 테이스팅 화면에서 자동으로 정리됩니다.
                </p>
                <p style="margin: 0;">
                    💾 <strong>[원본(.alog) &amp; 시계열 CSV 자동 보관]</strong>
                    업로드 시 원본 .alog 파일과 정제된 시계열 CSV가 구글 드라이브(<code>로스팅_원본시계열_DB</code>)에 자동 저장되며,
                    5번 탭에서 커브 비교 및 다운로드를 할 수 있습니다.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def check_app_password(correct_pw: str) -> bool:
    """다크 랩 스타일 로그인 화면"""
    if "app_authenticated" not in st.session_state:
        st.session_state["app_authenticated"] = False

    if st.session_state["app_authenticated"]:
        return True

    st.markdown(
        f"""
        <div style="text-align: center; margin-top: 72px; margin-bottom: 24px;">
            <div style="
                display: inline-flex; align-items: center; justify-content: center;
                width: 54px; height: 54px; border-radius: 14px;
                background: {LAB_SURFACE}; border: 1px solid {LAB_BORDER};
                font-size: 1.65rem; margin-bottom: 14px;
            ">☕</div>
            <h2 style="color: #F0F6FC; font-weight: 800; letter-spacing: 0.03em; margin: 0 0 6px 0;">
                CRACKERS COFFEE ROASTERS
            </h2>
            <p style="
                font-family: 'JetBrains Mono', monospace;
                color: {LAB_TEXT_MUTED}; font-size: 0.84rem; letter-spacing: 0.06em; margin: 0;
            ">
                ROASTING &amp; TASTING DATA LAB · ACCESS LOGIN
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, mid_col, _ = st.columns([1.2, 1.6, 1.2])
    with mid_col:
        with st.form("app_login_form_v4"):
            pw_input = st.text_input("접속 비밀번호를 입력해 주세요", type="password")
            submit = st.form_submit_button("입장하기", type="primary", use_container_width=True)

            if submit:
                if pw_input == correct_pw:
                    st.session_state["app_authenticated"] = True
                    st.rerun()
                else:
                    st.error("비밀번호가 올바르지 않습니다.")

    return False
