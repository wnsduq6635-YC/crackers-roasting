from datetime import date
import html
import json
import urllib.request
import urllib.error
import pandas as pd
import streamlit as st

try:
    import config_and_sheets as cfg
except Exception:
    cfg = None


def _inject_lab_css():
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
            padding-top: 1.4rem !important;
            padding-bottom: 2rem !important;
            max-width: 1440px;
          }

          /* 상단 탭 네비게이션 */
          .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            background-color: #0F141D;
            padding: 5px;
            border-radius: 10px;
            border: 1px solid #1E2633;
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

          /* 입력/필터 컨트롤 */
          div[data-baseweb="select"] > div,
          .stTextInput > div > div > input,
          .stTextArea textarea,
          .stNumberInput input,
          .stDateInput input {
            background-color: #131822 !important;
            border: 1px solid #232A36 !important;
            border-radius: 8px !important;
            color: #E6EDF3 !important;
            font-size: 0.86rem !important;
          }

          /* 섹션 헤더 */
          .lab-header {
            display: flex;
            align-items: center;
            gap: 10px;
            margin: 4px 0 14px 0;
          }
          .lab-title {
            font-size: 1.25rem;
            font-weight: 700;
            color: #F0F6FC;
            letter-spacing: -0.01em;
          }
          .lab-subbadge {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.70rem;
            color: #8B949E;
            background: #131822;
            border: 1px solid #232A36;
            padding: 3px 8px;
            border-radius: 6px;
            letter-spacing: 0.04em;
          }

          /* 상단 KPI 요약 카드 */
          .kpi-card {
            background: #131822;
            border: 1px solid #232A36;
            border-radius: 10px;
            padding: 13px 18px;
          }
          .kpi-label {
            font-size: 0.74rem;
            color: #8B949E;
            letter-spacing: 0.03em;
            margin-bottom: 4px;
          }
          .kpi-value {
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            font-size: 1.45rem;
            font-weight: 700;
            color: #F0F6FC;
          }

          /* 2단 벤토 리뷰 카드 */
          .lab-card {
            background: #131822;
            border: 1px solid #232A36;
            border-radius: 12px;
            padding: 18px 20px;
            margin-bottom: 14px;
            transition: border-color 0.15s ease;
          }
          .lab-card:hover {
            border-color: #364152;
          }
          .lab-card-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 12px;
            padding-bottom: 12px;
            margin-bottom: 12px;
            border-bottom: 1px solid #1E2633;
          }
          .bean-title {
            font-size: 1.06rem;
            font-weight: 700;
            color: #F0F6FC;
            margin-bottom: 6px;
            display: flex;
            align-items: center;
            gap: 6px;
            flex-wrap: wrap;
          }
          .meta-badge {
            font-size: 0.71rem;
            font-weight: 600;
            padding: 2px 8px;
            border-radius: 5px;
            background: #1C2431;
            border: 1px solid #2B3545;
            color: #9FB1C8;
          }
          .meta-sub {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.75rem;
            color: #7D8590;
          }
          .score-box {
            text-align: right;
            min-width: 72px;
            flex-shrink: 0;
          }
          .score-label {
            font-size: 0.68rem;
            color: #7D8590;
            margin-bottom: 2px;
          }
          .score-num {
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            font-size: 1.85rem;
            font-weight: 700;
            line-height: 1.05;
          }
          .score-high { color: #10B981; }
          .score-mid  { color: #F59E0B; }
          .score-low  { color: #F43F5E; }

          /* 세그먼트 점수 바 */
          .metric-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 7px;
            font-size: 0.82rem;
          }
          .metric-name {
            color: #9FB1C8;
            width: 118px;
            flex-shrink: 0;
          }
          .seg-wrap {
            display: flex;
            gap: 3px;
            flex: 1;
            max-width: 210px;
            margin: 0 12px;
          }
          .seg-bar {
            height: 10px;
            flex: 1;
            border-radius: 2px;
            background: #1F2937;
          }
          .seg-on-high { background: #10B981; }
          .seg-on-mid  { background: #F59E0B; }
          .seg-on-low  { background: #64748B; }
          .metric-val {
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            font-weight: 600;
            color: #E6EDF3;
            width: 34px;
            text-align: right;
          }

          /* 맛태그 뱃지 */
          .tag-section {
            margin: 12px 0 4px 0;
            padding-top: 10px;
            border-top: 1px dashed #1E2633;
          }
          .tag-heading {
            font-size: 0.72rem;
            color: #7D8590;
            margin-bottom: 6px;
          }
          .flavor-pill {
            display: inline-block;
            background: rgba(16, 185, 129, 0.10);
            border: 1px solid rgba(16, 185, 129, 0.30);
            color: #6EE7B7;
            padding: 2px 9px;
            border-radius: 999px;
            font-size: 0.74rem;
            margin: 2px 4px 2px 0;
          }
          .flavor-pill-amber {
            background: rgba(245, 158, 11, 0.10);
            border: 1px solid rgba(245, 158, 11, 0.32);
            color: #FCD34D;
          }

          /* 팀원 피드백 블록 */
          .fb-block {
            margin-top: 10px;
            padding-top: 10px;
            border-top: 1px solid #1E2633;
            font-size: 0.84rem;
            line-height: 1.55;
          }
          .fb-item {
            margin-bottom: 8px;
          }
          .fb-item:last-child {
            margin-bottom: 0;
          }
          .fb-title {
            font-weight: 600;
            font-size: 0.75rem;
            color: #8B949E;
            margin-bottom: 2px;
          }
          .fb-text {
            color: #D1D9E0;
            white-space: pre-wrap;
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _clean_text(val) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    s = str(val).strip()
    return "" if s.lower() in ("nan", "none", "") else s


def _to_float(val, default=0.0) -> float:
    num = pd.to_numeric(val, errors="coerce")
    return default if pd.isna(num) else float(num)


def _get_web_app_url() -> str:
    if cfg is not None:
        for attr in ("WEB_APP_URL", "APPS_SCRIPT_URL", "TASTING_WEB_APP_URL"):
            val = getattr(cfg, attr, "")
            if isinstance(val, str) and val.strip():
                return val.strip()
    try:
        return str(st.secrets.get("WEB_APP_URL", "")).strip()
    except Exception:
        return ""


def _post_tasting_payload(payload: dict) -> tuple[bool, str]:
    url = _get_web_app_url()
    if not url:
        return False, "WEB_APP_URL 설정을 찾지 못했습니다. config_and_sheets.py 또는 secrets를 확인해 주세요."

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return True, body or "저장 완료"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}: {e.reason}"
    except Exception as e:
        return False, f"전송 오류: {e}"


def _build_segment_bar(label: str, val: float) -> str:
    filled = max(0, min(10, int(round(val))))
    if val >= 7.5:
        on_cls = "seg-on-high"
    elif val >= 5.0:
        on_cls = "seg-on-mid"
    else:
        on_cls = "seg-on-low"

    segs = "".join(
        f'<span class="seg-bar {on_cls if i < filled else ""}"></span>'
        for i in range(10)
    )
    return (
        f'<div class="metric-row">'
        f'<span class="metric-name">{html.escape(label)}</span>'
        f'<div class="seg-wrap">{segs}</div>'
        f'<span class="metric-val">{val:.1f}</span>'
        f"</div>"
    )


def _render_review_card_html(row: pd.Series) -> str:
    bean = html.escape(_clean_text(row.get("원두")) or "원두 미상")
    method = _clean_text(row.get("추출방식"))
    machine = _clean_text(row.get("머신"))
    roast_date = html.escape(_clean_text(row.get("로스팅날짜")) or "-")
    degas = _clean_text(row.get("디개싱일수"))
    author = html.escape(_clean_text(row.get("작성자")) or "익명")
    avg_score = _to_float(row.get("평균점수"), 0.0)

    if avg_score >= 7.0:
        score_cls, pill_cls = "score-high", "flavor-pill"
    elif avg_score >= 5.5:
        score_cls, pill_cls = "score-mid", "flavor-pill flavor-pill-amber"
    else:
        score_cls, pill_cls = "score-low", "flavor-pill flavor-pill-amber"

    badges = ""
    if method:
        badges += f'<span class="meta-badge">{html.escape(method)}</span>'
    if machine:
        badges += f'<span class="meta-badge">{html.escape(machine)}</span>'

    degas_text = f"디개싱 {html.escape(degas)}일차" if degas else "디개싱 -"
    meta_line = f"로스팅 {roast_date} · {degas_text} · 작성자 {author}"

    metric_items = [
        ("산미 (Acidity)", _to_float(row.get("산미"), 0.0)),
        ("단맛 (Sweetness)", _to_float(row.get("단맛"), 0.0)),
        ("바디 (Body)", _to_float(row.get("바디"), 0.0)),
        ("후미 (Aftertaste)", _to_float(row.get("후미"), 0.0)),
    ]
    bars_html = "".join(_build_segment_bar(lbl, v) for lbl, v in metric_items)

    raw_tags = _clean_text(row.get("맛태그"))
    tags_html = ""
    if raw_tags:
        tags = [
            t.strip()
            for t in raw_tags.replace("#", "").replace("/", ",").split(",")
            if t.strip()
        ]
        if tags:
            pills = "".join(
                f'<span class="{pill_cls}">{html.escape(t)}</span>' for t in tags
            )
            tags_html = (
                f'<div class="tag-section">'
                f'<div class="tag-heading">맛태그</div>'
                f"{pills}"
                f"</div>"
            )

    fb_fields = [
        ("좋은 점", _clean_text(row.get("좋은점"))),
        ("아쉬운 점", _clean_text(row.get("아쉬운점"))),
        ("더 발현됐으면 하는 점", _clean_text(row.get("더발현됐으면하는점"))),
    ]
    fb_items = [
        f'<div class="fb-item">'
        f'<div class="fb-title">• {title}</div>'
        f'<div class="fb-text">{html.escape(text)}</div>'
        f"</div>"
        for title, text in fb_fields
        if text
    ]
    fb_html = f'<div class="fb-block">{"".join(fb_items)}</div>' if fb_items else ""

    return f"""
    <div class="lab-card">
      <div class="lab-card-header">
        <div>
          <div class="bean-title">{bean} {badges}</div>
          <div class="meta-sub">{meta_line}</div>
        </div>
        <div class="score-box">
          <div class="score-label">평균 점수</div>
          <div class="score-num {score_cls}">{avg_score:.2f}</div>
        </div>
      </div>
      {bars_html}
      {tags_html}
      {fb_html}
    </div>
    """


def render_tasting_input_tab(roast_df=None, *args, **kwargs):
    _inject_lab_css()
    st.markdown(
        '<div class="lab-header">'
        '<span class="lab-title">테이스팅 기록 입력</span>'
        '<span class="lab-subbadge">TASTING LOG INPUT</span>'
        "</div>",
        unsafe_allow_html=True,
    )

    bean_options = []
    if isinstance(roast_df, pd.DataFrame) and not roast_df.empty:
        for col in ("원두", "원두명", "bean", "bean_name"):
            if col in roast_df.columns:
                bean_options = sorted(
                    {
                        _clean_text(v)
                        for v in roast_df[col].dropna().tolist()
                        if _clean_text(v)
                    }
                )
                break

    with st.form("tasting_input_form", clear_on_submit=False):
        c1, c2, c3 = st.columns([2, 1, 1])
        with c1:
            if bean_options:
                bean_choice = st.selectbox("원두 선택", bean_options + ["직접 입력"])
                bean_custom = st.text_input("직접 입력 (선택 시 사용)", placeholder="예: 에티오피아 구지")
                bean = bean_custom.strip() if bean_choice == "직접 입력" else bean_choice
            else:
                bean = st.text_input("원두명", placeholder="예: 리허설 / 에티오피아 구지")
        with c2:
            method = st.selectbox("추출 방식", ["드립(푸어오버)", "에스프레소", "커핑", "콜드브루"])
        with c3:
            machine = st.text_input("머신 / 드리퍼", placeholder="예: V60, 라마르조코")

        c4, c5, c6 = st.columns(3)
        with c4:
            roast_date = st.date_input("로스팅 날짜", value=date.today())
        with c5:
            degas_days = st.number_input("디개싱 일수", min_value=0, max_value=365, value=3, step=1)
        with c6:
            author = st.text_input("작성자", placeholder="예: 준엽, 홍석")

        st.markdown("**관능 점수 (0.0 ~ 10.0)**")
        s1, s2, s3, s4 = st.columns(4)
        with s1:
            acidity = st.slider("산미", 0.0, 10.0, 7.0, 0.5)
        with s2:
            sweetness = st.slider("단맛", 0.0, 10.0, 7.0, 0.5)
        with s3:
            body = st.slider("바디", 0.0, 10.0, 7.0, 0.5)
        with s4:
            aftertaste = st.slider("후미", 0.0, 10.0, 7.0, 0.5)

        tags = st.text_input("맛태그 (쉼표로 구분)", placeholder="예: 자스민, 복숭아, 꿀, 클린컵")

        f1, f2, f3 = st.columns(3)
        with f1:
            good = st.text_area("좋은 점", height=90)
        with f2:
            bad = st.text_area("아쉬운 점", height=90)
        with f3:
            wish = st.text_area("더 발현됐으면 하는 점", height=90)

        submitted = st.form_submit_button("테이스팅 저장", type="primary", use_container_width=True)

    if submitted:
        if not bean:
            st.warning("원두명을 입력해 주세요.")
            return
        if not author.strip():
            st.warning("작성자를 입력해 주세요.")
            return

        avg_score = round((acidity + sweetness + body + aftertaste) / 4.0, 2)
        payload = {
            "action": "add_tasting",
            "sheet": "tasting",
            "원두": bean,
            "추출방식": method,
            "머신": machine.strip(),
            "로스팅날짜": roast_date.isoformat(),
            "디개싱일수": int(degas_days),
            "작성자": author.strip(),
            "산미": float(acidity),
            "단맛": float(sweetness),
            "바디": float(body),
            "후미": float(aftertaste),
            "평균점수": avg_score,
            "맛태그": tags.strip(),
            "좋은점": good.strip(),
            "아쉬운점": bad.strip(),
            "더발현됐으면하는점": wish.strip(),
        }
        ok, msg = _post_tasting_payload(payload)
        if ok:
            st.success(f"저장되었습니다. (평균 {avg_score:.2f})")
            st.cache_data.clear()
        else:
            st.error(msg)


def render_tasting_review_tab(tasting_df, *args, **kwargs):
    _inject_lab_css()
    st.markdown(
        '<div class="lab-header">'
        '<span class="lab-title">팀 테이스팅 리뷰</span>'
        '<span class="lab-subbadge">TEAM TASTING REVIEWS</span>'
        "</div>",
        unsafe_allow_html=True,
    )

    if tasting_df is None or not isinstance(tasting_df, pd.DataFrame) or tasting_df.empty:
        st.info("표시할 테이스팅 데이터가 없습니다.")
        return

    col_map = {
        "디개싱일": "디개싱일수",
        "코멘트": "좋은점",
    }
    df = tasting_df.rename(columns=col_map).copy()

    c_f1, c_f2, c_f3 = st.columns([2, 1, 1])
    with c_f1:
        beans = (
            ["전체"] + sorted(df["원두"].dropna().astype(str).unique().tolist())
            if "원두" in df.columns
            else ["전체"]
        )
        sel_bean = st.selectbox("원두 필터", beans, key="review_bean")
    with c_f2:
        methods = (
            ["전체"] + sorted(df["추출방식"].dropna().astype(str).unique().tolist())
            if "추출방식" in df.columns
            else ["전체"]
        )
        sel_method = st.selectbox("추출 방식", methods, key="review_method")
    with c_f3:
        authors = (
            ["전체"] + sorted(df["작성자"].dropna().astype(str).unique().tolist())
            if "작성자" in df.columns
            else ["전체"]
        )
        sel_author = st.selectbox("작성자", authors, key="review_author")

    filtered = df.copy()
    if sel_bean != "전체" and "원두" in filtered.columns:
        filtered = filtered[filtered["원두"].astype(str) == sel_bean]
    if sel_method != "전체" and "추출방식" in filtered.columns:
        filtered = filtered[filtered["추출방식"].astype(str) == sel_method]
    if sel_author != "전체" and "작성자" in filtered.columns:
        filtered = filtered[filtered["작성자"].astype(str) == sel_author]

    if filtered.empty:
        st.info("선택한 필터 조건에 맞는 리뷰가 없습니다.")
        return

    # 상단 요약 KPI 3단
    total_cnt = len(filtered)
    avg_series = pd.to_numeric(filtered["평균점수"], errors="coerce").dropna() if "평균점수" in filtered.columns else pd.Series(dtype=float)
    avg_score = f"{avg_series.mean():.2f}" if not avg_series.empty else "-"
    unique_beans = filtered["원두"].nunique() if "원두" in filtered.columns else "-"

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    k1, k2, k3 = st.columns(3, gap="medium")
    k1.markdown(
        f'<div class="kpi-card"><div class="kpi-label">표시된 테이스팅</div>'
        f'<div class="kpi-value">{total_cnt}건</div></div>',
        unsafe_allow_html=True,
    )
    k2.markdown(
        f'<div class="kpi-card"><div class="kpi-label">평균 스코어</div>'
        f'<div class="kpi-value" style="color:#10B981;">{avg_score}</div></div>',
        unsafe_allow_html=True,
    )
    k3.markdown(
        f'<div class="kpi-card"><div class="kpi-label">대상 원두 수</div>'
        f'<div class="kpi-value">{unique_beans}종</div></div>',
        unsafe_allow_html=True,
    )
    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    # PC 2단 벤토 그리드
    rows = [row for _, row in filtered.iterrows()]
    for i in range(0, len(rows), 2):
        col_left, col_right = st.columns(2, gap="medium")
        with col_left:
            st.markdown(_render_review_card_html(rows[i]), unsafe_allow_html=True)
        if i + 1 < len(rows):
            with col_right:
                st.markdown(_render_review_card_html(rows[i + 1]), unsafe_allow_html=True)
