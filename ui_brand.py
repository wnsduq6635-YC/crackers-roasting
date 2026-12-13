import os
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
LOGO_HORIZONTAL_PATH = os.path.join(ASSETS_DIR, "KakaoTalk_20261209_155415484_01.png")
LOGO_STACKED_PATH = os.path.join(ASSETS_DIR, "KakaoTalk_20261209_155415484.png")
FOOTER_WEB_PATH = os.path.join(ASSETS_DIR, "KakaoTalk_20261209_155415484_02.png")


def apply_brand_style():
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.0rem;
            padding-bottom: 1.2rem;
        }
        .compact-header-bar {
            display: flex;
            align-items: center;
            background-color: #f8f7f5;
            border: 1px solid #e5e2dc;
            border-radius: 8px;
            padding: 10px 16px;
            margin-bottom: 8px;
        }
        .compact-header-title {
            font-size: 1.35rem;
            font-weight: 700;
            color: #3a3835;
            line-height: 1.25;
            margin: 0;
        }
        .rule-box {
            background-color: #f4f7fb;
            border-left: 3px solid #4a6fa5;
            border-radius: 5px;
            padding: 8px 12px;
            margin-bottom: 8px;
            font-size: 0.88rem;
            line-height: 1.45;
            color: #222222;
        }
        .rule-box p {
            font-size: 0.88rem;
            line-height: 1.45;
            margin: 0 0 3px 0;
        }
        .rule-box p:last-child {
            margin-bottom: 0;
        }
        .red-emphasis {
            color: #c62828;
            font-weight: 700;
            font-size: 0.88rem;
        }
        .compact-footer {
            margin-top: 12px;
            padding: 6px 0;
            border-top: 1px solid #e5e2dc;
            text-align: center;
            color: #6f6c66;
            font-size: 0.78rem;
            line-height: 1.3;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_brand_header():
    col_logo, col_txt = st.columns([1.8, 5.2], vertical_alignment="center")
    with col_logo:
        if os.path.exists(LOGO_HORIZONTAL_PATH):
            st.image(LOGO_HORIZONTAL_PATH, width=210)
        elif os.path.exists(LOGO_STACKED_PATH):
            st.image(LOGO_STACKED_PATH, width=150)
    with col_txt:
        st.markdown(
            """
            <div class="compact-header-bar">
                <div class="compact-header-title">로스팅 & 테이스팅</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_brand_footer():
    st.markdown(
        '<div class="compact-footer">CRACKERS COFFEE ROASTERS · www.crackerscoffee.com</div>',
        unsafe_allow_html=True,
    )


def render_filename_rule_box():
    st.markdown(
        """
        <div class="rule-box">
            <p>
                📌 <strong>[파일명 규칙]</strong>
                <span class="red-emphasis">원두명 중량 배치순번.alog</span>으로 저장해 주세요.
                (예: <span class="red-emphasis">리허설 12kg 1번.alog</span>, <span class="red-emphasis">리허설 12kg 2번.alog</span>)
            </p>
            <p>
                📌 같은 날 같은 원두를 두 번 볶아 섞어 보관할 때도 위처럼 <strong>1번, 2번</strong>으로 각각 파일명을 짓되,
                <span class="red-emphasis">업로드 미리보기 표의 '원두' 칸을 똑같이(예: 리허설) 맞춰 저장</span>하시면
                직원용 테이스팅 화면에서 자동으로 하나로 합쳐집니다.
            </p>
            <p>
                💾 <strong>[정밀 시계열 자동 보관]</strong> 업로드 시 원본 간격 그대로 정제된 시계열 CSV가 구글 드라이브(<strong>로스팅_원본시계열_DB</strong>)에 자동 저장됩니다.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def check_app_password(access_password: str) -> bool:
    if not access_password:
        return True
    if st.session_state.get("auth_ok") is True:
        return True

    if os.path.exists(LOGO_STACKED_PATH):
        _, c_l, _ = st.columns([2.0, 1.6, 2.0])
        with c_l:
            st.image(LOGO_STACKED_PATH, width=160)

    st.markdown("### 🔐 팀 대시보드 접속")
    st.caption("직원 전용 대시보드입니다. 팀 접속 비밀번호를 입력해 주세요.")
    with st.form("app_login_form"):
        pw_in = st.text_input("접속 비밀번호", type="password")
        if st.form_submit_button("입장하기", type="primary"):
            if pw_in == access_password:
                st.session_state["auth_ok"] = True
                st.rerun()
            else:
                st.error("비밀번호가 올바르지 않습니다.")
    return False