from datetime import date, datetime
import html
import pandas as pd
import streamlit as st

from charts_lab import (
    make_degas_trend_figure,
    make_roast_vs_score_figure,
    make_tasting_radar_figure,
)
from config_and_sheets import WEB_APP_URL, post_to_sheets


def _inject_wheel_picker_css():
    st.markdown(
        """
        <style>
          .wheel-card-title {
            text-align: center;
            font-size: 0.80rem;
            font-weight: 600;
            color: #9FB1C8;
            margin-bottom: 6px;
            letter-spacing: 0.02em;
          }
          .wheel-drum {
            background: linear-gradient(180deg, #0D1118 0%, #151C28 50%, #0D1118 100%);
            border: 1px solid #232C3B;
            border-radius: 12px;
            padding: 8px 6px;
            margin: 6px 0;
            text-align: center;
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            user-select: none;
          }
          .wheel-ghost {
            font-size: 0.86rem;
            color: #4B5563;
            line-height: 1.5;
          }
          .wheel-active {
            font-size: 1.55rem;
            font-weight: 700;
            color: #10B981;
            line-height: 1.35;
            margin: 3px 0;
            padding: 4px 0;
            border-top: 1px solid rgba(16, 185, 129, 0.35);
            border-bottom: 1px solid rgba(16, 185, 129, 0.35);
            background: rgba(16, 185, 129, 0.06);
          }
          .wheel-unit {
            font-size: 0.88rem;
            font-weight: 500;
            color: #8B949E;
            margin-left: 2px;
          }
          .ratio-banner {
            background: #131822;
            border: 1px solid #232A36;
            border-radius: 10px;
            padding: 10px 14px;
            margin: 10px 0 12px 0;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 8px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.85rem;
            color: #E6EDF3;
          }
          .ratio-pill {
            color: #10B981;
            font-weight: 700;
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _inject_review_css():
    st.markdown(
        """
        <style>
          @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');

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
          .recipe-strip {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.75rem;
            color: #6EE7B7;
            background: rgba(16, 185, 129, 0.08);
            border: 1px solid rgba(16, 185, 129, 0.25);
            border-radius: 7px;
            padding: 7px 10px;
            margin-bottom: 12px;
            white-space: pre-line;
            line-height: 1.55;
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
          .score-na   { color: #9FB1C8; font-size: 1.05rem; padding-top: 4px; }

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


def _to_float_or_none(val) -> float | None:
    num = pd.to_numeric(val, errors="coerce")
    return None if pd.isna(num) else float(num)


def _to_float(val, default=0.0) -> float:
    num = pd.to_numeric(val, errors="coerce")
    return default if pd.isna(num) else float(num)


def _sort_korean_first(values: list[str]) -> list[str]:
    def _key(s: str):
        has_ko = any("\uac00" <= ch <= "\ud7a3" for ch in s)
        return (0 if has_ko else 1, s.lower())

    return sorted(values, key=_key)


def _join_selection(pills_val, extra_text: str = "") -> str:
    items = []
    if isinstance(pills_val, list):
        items.extend([str(x).strip() for x in pills_val if str(x).strip()])
    elif isinstance(pills_val, str) and pills_val.strip():
        items.append(pills_val.strip())
    if extra_text and extra_text.strip():
        items.append(extra_text.strip())
    return ", ".join(dict.fromkeys(items))


def _find_col(df: pd.DataFrame, candidates: tuple[str, ...]) -> str | None:
    lower_map = {str(c).strip().lower(): c for c in df.columns}
    for cand in candidates:
        if cand in df.columns:
            return cand
        hit = lower_map.get(cand.lower())
        if hit is not None:
            return hit
    return None


def _parse_roast_date(val) -> date | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, date):
        return val
    parsed = pd.to_datetime(val, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.date()


def _build_batch_options(roast_df: pd.DataFrame | None, selected_bean: str) -> list[dict]:
    if not isinstance(roast_df, pd.DataFrame) or roast_df.empty:
        return []

    bean_col = _find_col(roast_df, ("원두", "원두명", "bean", "bean_name"))
    date_col = _find_col(roast_df, ("로스팅날짜", "로스팅일", "날짜", "roast_date", "date"))
    batch_col = _find_col(roast_df, ("배치순번", "배치", "배치번호", "차수", "batch", "batch_no"))
    machine_col = _find_col(roast_df, ("머신", "로스터", "machine"))
    weight_col = _find_col(roast_df, ("중량", "weight"))
    memo_col = _find_col(roast_df, ("메모", "업로드메모", "비고", "note", "memo"))

    if bean_col is None or date_col is None:
        return []

    sub = roast_df[roast_df[bean_col].map(_clean_text) == selected_bean].copy()
    if sub.empty:
        return []

    records = []
    for idx, (_, r) in enumerate(sub.iterrows(), start=1):
        r_date = _parse_roast_date(r.get(date_col))
        if r_date is None:
            continue

        batch_raw = _clean_text(r.get(batch_col)) if batch_col else ""
        machine_raw = _clean_text(r.get(machine_col)) if machine_col else ""
        weight_raw = _clean_text(r.get(weight_col)) if weight_col else ""
        memo_raw = _clean_text(r.get(memo_col)) if memo_col else ""

        parts = [r_date.isoformat()]
        if machine_raw:
            parts.append(machine_raw)
        if weight_raw:
            parts.append(weight_raw)
        if batch_raw:
            parts.append(batch_raw)
        else:
            parts.append(f"#{idx}")
        if memo_raw:
            parts.append(memo_raw[:14])

        label = " · ".join(parts)
        records.append({"label": label, "date": r_date, "machine": machine_raw})

    records.sort(key=lambda x: (x["date"], x["label"]), reverse=True)

    seen = set()
    unique_records = []
    for item in records:
        if item["label"] not in seen:
            seen.add(item["label"])
            unique_records.append(item)
    return unique_records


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


def _extract_recipe_block(good_text: str) -> tuple[str, str]:
    """좋은점 텍스트 상단에 [레시피] 또는 [지점]/[샷기록] 줄들이 있으면 분리합니다."""
    if not good_text:
        return "", ""
    lines = good_text.splitlines()
    recipe_lines = []
    rest_lines = []
    in_header = True
    for line in lines:
        s = line.strip()
        if in_header and (
            s.startswith("[레시피]")
            or s.startswith("[지점]")
            or s.startswith("#")
        ):
            cleaned = s.replace("[레시피]", "", 1).replace("[지점]", "", 1).strip()
            recipe_lines.append(cleaned)
        else:
            in_header = False
            if s:
                rest_lines.append(line)
    return "\n".join(recipe_lines).strip(), "\n".join(rest_lines).strip()


def _render_review_card_html(row: pd.Series) -> str:
    bean = html.escape(_clean_text(row.get("원두")) or "원두 미상")
    branch = _clean_text(row.get("지점"))
    method = _clean_text(row.get("추출방식"))
    machine = _clean_text(row.get("머신"))
    roast_date = html.escape(_clean_text(row.get("로스팅날짜")) or "-")
    degas = _clean_text(row.get("디개싱일수"))
    author = html.escape(_clean_text(row.get("작성자")) or "익명")
    avg_score_opt = _to_float_or_none(row.get("평균점수"))

    if avg_score_opt is None:
        score_html = '<div class="score-label">상태</div><div class="score-num score-na">점검 완료</div>'
        pill_cls = "flavor-pill"
    else:
        if avg_score_opt >= 7.0:
            score_cls, pill_cls = "score-high", "flavor-pill"
        elif avg_score_opt >= 5.5:
            score_cls, pill_cls = "score-mid", "flavor-pill flavor-pill-amber"
        else:
            score_cls, pill_cls = "score-low", "flavor-pill flavor-pill-amber"
        score_html = f'<div class="score-label">평균 점수</div><div class="score-num {score_cls}">{avg_score_opt:.2f}</div>'

    badges = ""
    if branch:
        badges += f'<span class="meta-badge">{html.escape(branch)}</span>'
    if method:
        badges += f'<span class="meta-badge">{html.escape(method)}</span>'
    if machine:
        badges += f'<span class="meta-badge">{html.escape(machine)}</span>'

    written_at = html.escape(_clean_text(row.get("기록시각")))
    degas_text = f"디개싱 {html.escape(degas)}일차" if degas else "디개싱 -"
    meta_parts = []
    if written_at:
        meta_parts.append(f"작성 {written_at}")
    meta_parts.append(f"로스팅 {roast_date}")
    meta_parts.append(degas_text)
    meta_parts.append(f"작성자 {author}")
    meta_line = " · ".join(meta_parts)

    raw_good = _clean_text(row.get("좋은점"))
    recipe_info, clean_good = _extract_recipe_block(raw_good)
    recipe_html = (
        f'<div class="recipe-strip">☕ {html.escape(recipe_info)}</div>'
        if recipe_info
        else ""
    )

    bars_html = ""
    if avg_score_opt is not None:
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

    wish_title = (
        "오늘 메시 잡는데 아쉽거나 어려웠던 점"
        if method == "에스프레소"
        else "더 발현됐으면 하는 점"
    )
    fb_fields = [
        ("좋은 점", clean_good),
        ("아쉬운 점", _clean_text(row.get("아쉬운점"))),
        (wish_title, _clean_text(row.get("더발현됐으면하는점"))),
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

    body_parts = "".join(p for p in (recipe_html, bars_html, tags_html, fb_html) if p)
    return (
        '<div class="lab-card">'
        '<div class="lab-card-header">'
        f'<div><div class="bean-title">{bean} {badges}</div>'
        f'<div class="meta-sub">{meta_line}</div></div>'
        f'<div class="score-box">{score_html}</div>'
        '</div>'
        f'{body_parts}'
        '</div>'
    )


def _step_value(state_key: str, delta: float, min_val: float, max_val: float, is_int: bool = False):
    cur = st.session_state.get(state_key, min_val)
    nxt = max(min_val, min(max_val, cur + delta))
    st.session_state[state_key] = int(round(nxt)) if is_int else round(nxt, 1)


def _render_wheel_dial(
    title: str,
    state_key: str,
    unit: str,
    min_val: float,
    max_val: float,
    big_step: float,
    small_step: float,
    is_int: bool = False,
):
    """알람/타이머 휠 다이얼 스타일 컨트롤 (상하 위/아래 버튼 + 중앙 드럼 숫자 표시)"""
    val = st.session_state[state_key]

    st.markdown(f'<div class="wheel-card-title">{html.escape(title)}</div>', unsafe_allow_html=True)

    big_lbl = f"+{int(big_step)}" if is_int else f"+{big_step:g}"
    small_lbl = f"+{int(small_step)}" if is_int else f"+{small_step:g}"
    big_neg_lbl = f"-{int(big_step)}" if is_int else f"-{big_step:g}"
    small_neg_lbl = f"-{int(small_step)}" if is_int else f"-{small_step:g}"

    u1, u2 = st.columns(2, gap="small")
    with u1:
        st.button(
            f"▲ {big_lbl}",
            key=f"{state_key}_up_big",
            use_container_width=True,
            on_click=_step_value,
            args=(state_key, big_step, min_val, max_val, is_int),
        )
    with u2:
        st.button(
            f"▲ {small_lbl}",
            key=f"{state_key}_up_small",
            use_container_width=True,
            on_click=_step_value,
            args=(state_key, small_step, min_val, max_val, is_int),
        )

    if is_int:
        prev_str = f"{int(val - small_step)}" if val - small_step >= min_val else "·"
        cur_str = f"{int(val)}"
        next_str = f"{int(val + small_step)}" if val + small_step <= max_val else "·"
    else:
        prev_str = f"{val - small_step:.1f}" if val - small_step >= min_val - 1e-9 else "·"
        cur_str = f"{val:.1f}"
        next_str = f"{val + small_step:.1f}" if val + small_step <= max_val + 1e-9 else "·"

    st.markdown(
        f"""
        <div class="wheel-drum">
          <div class="wheel-ghost">{prev_str}</div>
          <div class="wheel-active">{cur_str}<span class="wheel-unit">{html.escape(unit)}</span></div>
          <div class="wheel-ghost">{next_str}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    d1, d2 = st.columns(2, gap="small")
    with d1:
        st.button(
            f"▼ {big_neg_lbl}",
            key=f"{state_key}_dn_big",
            use_container_width=True,
            on_click=_step_value,
            args=(state_key, -big_step, min_val, max_val, is_int),
        )
    with d2:
        st.button(
            f"▼ {small_neg_lbl}",
            key=f"{state_key}_dn_small",
            use_container_width=True,
            on_click=_step_value,
            args=(state_key, -small_step, min_val, max_val, is_int),
        )


@st.fragment
def _render_espresso_shot_recorder():
    """알람/타이머 스타일 다이얼 레시피 입력 및 랩타임식 샷 기록 누적"""
    _inject_wheel_picker_css()
    st.markdown("**6. 에스프레소 추출 레시피** *(알람/타이머처럼 ▲▼ 버튼으로 숫자를 맞추세요)*")

    if "esp_shot_logs" not in st.session_state:
        st.session_state["esp_shot_logs"] = []
    if "esp_dose_val" not in st.session_state:
        st.session_state["esp_dose_val"] = 18.0
    if "esp_yield_val" not in st.session_state:
        st.session_state["esp_yield_val"] = 36.0
    if "esp_time_val" not in st.session_state:
        st.session_state["esp_time_val"] = 28

    c_dose, c_yield, c_time = st.columns(3, gap="medium")
    with c_dose:
        _render_wheel_dial(
            title="도징 (g)",
            state_key="esp_dose_val",
            unit="g",
            min_val=10.0,
            max_val=30.0,
            big_step=1.0,
            small_step=0.1,
            is_int=False,
        )
    with c_yield:
        _render_wheel_dial(
            title="추출량 (g)",
            state_key="esp_yield_val",
            unit="g",
            min_val=15.0,
            max_val=80.0,
            big_step=1.0,
            small_step=0.1,
            is_int=False,
        )
    with c_time:
        _render_wheel_dial(
            title="추출 시간 (초)",
            state_key="esp_time_val",
            unit="초",
            min_val=10,
            max_val=60,
            big_step=5,
            small_step=1,
            is_int=True,
        )

    esp_dose = float(st.session_state["esp_dose_val"])
    esp_yield = float(st.session_state["esp_yield_val"])
    esp_time = int(st.session_state["esp_time_val"])
    ratio = (esp_yield / esp_dose) if esp_dose > 0 else 0.0

    st.markdown(
        f"""
        <div class="ratio-banner">
          <span>현재 레시피: <strong>{esp_dose:.1f}g → {esp_yield:.1f}g · {esp_time}초</strong></span>
          <span class="ratio-pill">추출 비율 1 : {ratio:.2f}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    b1, b2, b3 = st.columns([2.2, 1.3, 1.0])
    with b1:
        shot_note = st.text_input(
            "이 샷 간단 메모 (선택)",
            placeholder="예: 1차 약간 빠름, 분쇄도 1칸 곱게",
            key="esp_shot_memo_in",
            label_visibility="collapsed",
        )
    with b2:
        if st.button("⏱️ 이 샷 기록 추가", use_container_width=True, key="btn_add_esp_shot"):
            now_hm = datetime.now().strftime("%H:%M:%S")
            st.session_state["esp_shot_logs"].append({
                "time": now_hm,
                "dose": esp_dose,
                "yield": esp_yield,
                "ratio": ratio,
                "sec": esp_time,
                "memo": shot_note.strip(),
            })
    with b3:
        if st.button("🗑️ 기록 비우기", use_container_width=True, key="btn_clear_esp_shots"):
            st.session_state["esp_shot_logs"] = []

    logs = st.session_state.get("esp_shot_logs", [])
    if logs:
        st.markdown("**⏱️ 추출 점검 기록 (랩타임)**")
        for idx, item in enumerate(logs, start=1):
            memo_part = f" · {item['memo']}" if item["memo"] else ""
            st.markdown(
                f"`#{idx} ({item['time']})` **{item['dose']:.1f}g → {item['yield']:.1f}g** "
                f"(1:{item['ratio']:.2f}) · **{item['sec']}초**{memo_part}"
            )

    return esp_dose, esp_yield, esp_time, ratio


@st.fragment
def render_tasting_input_tab(
    roast_df=None,
    web_app_url: str = "",
    on_data_changed=None,
    *args,
    **kwargs,
):
    st.subheader("📝 테이스팅 기록 입력")
    st.caption("태블릿·스마트폰에서도 키보드 없이 터치 선택만으로 입력할 수 있습니다.")

    branch_options = ["한경점", "대정점", "삼성점"]
    method_options = ["에스프레소", "커핑", "드립"]
    team_members = ["지은", "진형", "용원", "태훈", "지현", "준엽", "홍석", "성민"]

    # 일반(커핑/드립) 프리셋
    default_flavor_tags = [
        "자스민", "꽃향", "복숭아", "감귤", "베리", "사과",
        "꿀", "카라멜", "초콜릿", "견과류", "스파이스", "클린컵",
    ]
    default_good_presets = ["밸런스 좋음", "단맛 깔끔", "향기 선명", "바디감 적절", "후미 길고 깨끗"]
    default_bad_presets = ["산미 튐", "약간 떫음", "바디 가벼움", "여운 짧음", "과추출 느낌"]
    default_wish_presets = ["단맛 강화", "클린컵 향상", "복합성 증가", "바디 밀도 업", "후미 연장"]

    # 에스프레소 전용 프리셋
    esp_good_presets = ["크레마·질감 좋음", "단맛·바디 묵직함", "밸런스 안정적", "라떼 매칭 굿", "애프터 깔끔함"]
    esp_bad_presets = ["과소추출(시큼함)", "과추출(쓰고 떫음)", "바디 가벼움(워터리)", "애프터 텁텁함", "크레마 약함"]
    esp_mesh_issue_presets = [
        "날씨가 추워서 추출이 느림/불안정",
        "습도가 높아서 분쇄도 뭉침/변동",
        "디개싱이 덜 돼서 추출이 어려움",
        "디개싱이 많이 지나서 추출이 빠름",
        "그라인더 영점/분쇄도 잡기 어려움",
        "원두 컨디션 편차가 느껴짐",
        "로스팅 포인트(배출온도) 아쉬움",
        "디벨롭(DTR) 부족/과다 느낌",
    ]

    bean_options = []
    if isinstance(roast_df, pd.DataFrame) and not roast_df.empty:
        bean_col = _find_col(roast_df, ("원두", "원두명", "bean", "bean_name"))
        if bean_col is not None:
            raw_beans = {
                _clean_text(v)
                for v in roast_df[bean_col].dropna().tolist()
                if _clean_text(v)
            }
            bean_options = _sort_korean_first(list(raw_beans))
    if not bean_options:
        bean_options = ["리허설", "커튼콜", "더블캐스트"]

    # 1. 지점 선택 / 2. 추출 방식 (터치 버튼 — 키보드 미표시)
    c_top1, c_top2 = st.columns(2)
    with c_top1:
        branch = (
            st.pills(
                "1. 지점 선택",
                branch_options,
                default="한경점",
                key="tasting_branch_pills",
            )
            or "한경점"
        )
    with c_top2:
        method = (
            st.pills(
                "2. 추출 방식",
                method_options,
                default="에스프레소",
                key="tasting_method_pills",
            )
            or "에스프레소"
        )

    # 3. 작성자 (터치 버튼 — 태블릿 키보드 미표시)
    author = (
        st.pills(
            "3. 작성자",
            team_members,
            default=team_members[0],
            key="tasting_author_pills",
        )
        or team_members[0]
    )

    # 4. 원두 (터치 버튼 — 태블릿 키보드 미표시)
    bean = (
        st.pills(
            "4. 원두",
            bean_options,
            default=bean_options[0],
            key="tasting_bean_pills",
        )
        or bean_options[0]
    )

    # 5. 로스팅 배치 선택 + 디개싱 자동 계산 (터치 버튼 / 라디오 — 태블릿 키보드 미표시)
    batch_items = _build_batch_options(roast_df, bean)
    c_batch, c_degas = st.columns([2.6, 1])

    with c_batch:
        if batch_items:
            labels = [b["label"] for b in batch_items]
            recent_labels = labels[:6]
            older_labels = labels[6:]

            selected_recent = st.pills(
                "5. 로스팅 배치 선택 (최근 6건)",
                recent_labels,
                default=recent_labels[0],
                key=f"tasting_batch_pills_{bean}",
            )

            selected_label = selected_recent or recent_labels[0]

            if older_labels:
                with st.expander(f"이전 배치 더보기 ({len(older_labels)}건)"):
                    use_older = st.checkbox(
                        "이전 배치에서 선택하기",
                        value=False,
                        key=f"tasting_use_older_{bean}",
                    )
                    older_pick = st.radio(
                        "이전 배치 목록",
                        older_labels,
                        index=0,
                        label_visibility="collapsed",
                        key=f"tasting_batch_older_{bean}",
                    )
                    if use_older and older_pick:
                        selected_label = older_pick

            chosen = next((b for b in batch_items if b["label"] == selected_label), batch_items[0])
            roast_date = chosen["date"]
            batch_label = chosen["label"]
            chosen_machine = chosen.get("machine", "")
        else:
            roast_date = date.today()
            batch_label = f"{roast_date.isoformat()} · 기록없음"
            chosen_machine = ""
            st.caption("5. 로스팅 배치: 아티산 기록이 없어 오늘 날짜 기준으로 계산합니다.")

    degas_days = max(0, (date.today() - roast_date).days)
    with c_degas:
        st.metric("디개싱 기간 (자동)", f"{degas_days}일차")

    is_espresso = method == "에스프레소"

    # 에스프레소일 때는 6번 레시피 + 랩타임 기록기를 폼 밖에 두어 즉시 기록 누적
    esp_dose, esp_yield, esp_time, esp_ratio = 18.0, 36.0, 28, 2.0
    if is_espresso:
        st.divider()
        esp_dose, esp_yield, esp_time, esp_ratio = _render_espresso_shot_recorder()
        st.divider()

    # 나머지 선택 항목은 st.form으로 감싸서 클릭 시 새로고침 방지
    with st.form(f"tasting_input_form_{method}", border=False):
        if is_espresso:
            acidity = sweetness = body = aftertaste = None
            selected_tags = []

            good_pills = st.pills("8-1. 좋은 점", esp_good_presets, selection_mode="multi", key="esp_good_pills")
            with st.expander("좋은 점 메모 추가 (선택)"):
                good_extra = st.text_input("추가 메모", key="esp_good_extra", label_visibility="collapsed")

            bad_pills = st.pills("8-2. 아쉬운 점", esp_bad_presets, selection_mode="multi", key="esp_bad_pills")
            with st.expander("아쉬운 점 메모 추가 (선택)"):
                bad_extra = st.text_input("추가 메모", key="esp_bad_extra", label_visibility="collapsed")

            wish_pills = st.pills(
                "8-3. 오늘 메시 잡는데 아쉽거나 어려웠던 점",
                esp_mesh_issue_presets,
                selection_mode="multi",
                key="esp_wish_pills",
            )
            with st.expander("오늘 메시 잡기 메모 추가 (날씨·디개싱·분쇄도 등 자유 입력)"):
                wish_extra = st.text_input("추가 메모", key="esp_wish_extra", label_visibility="collapsed")
        else:
            st.markdown("**6. 관능 점수 (0.0 ~ 10.0)**")
            s1, s2, s3, s4 = st.columns(4)
            with s1:
                acidity = st.slider("산미", 0.0, 10.0, 7.0, 0.5, key="tasting_acidity")
            with s2:
                sweetness = st.slider("단맛", 0.0, 10.0, 7.0, 0.5, key="tasting_sweetness")
            with s3:
                body = st.slider("바디", 0.0, 10.0, 7.0, 0.5, key="tasting_body")
            with s4:
                aftertaste = st.slider("후미", 0.0, 10.0, 7.0, 0.5, key="tasting_aftertaste")

            selected_tags = st.pills(
                "7. 맛태그 (여러 개 선택 가능)",
                default_flavor_tags,
                selection_mode="multi",
                key="tasting_tags_pills",
            )

            good_pills = st.pills("8-1. 좋은 점", default_good_presets, selection_mode="multi", key="tasting_good_pills")
            with st.expander("좋은 점 메모 추가 (선택)"):
                good_extra = st.text_input("추가 메모", key="tasting_good_extra", label_visibility="collapsed")

            bad_pills = st.pills("8-2. 아쉬운 점", default_bad_presets, selection_mode="multi", key="tasting_bad_pills")
            with st.expander("아쉬운 점 메모 추가 (선택)"):
                bad_extra = st.text_input("추가 메모", key="tasting_bad_extra", label_visibility="collapsed")

            wish_pills = st.pills(
                "8-3. 더 발현됐으면 하는 점",
                default_wish_presets,
                selection_mode="multi",
                key="tasting_wish_pills",
            )
            with st.expander("더 발현됐으면 하는 점 메모 추가 (선택)"):
                wish_extra = st.text_input("추가 메모", key="tasting_wish_extra", label_visibility="collapsed")

        submitted = st.form_submit_button("테이스팅 저장", type="primary", use_container_width=True)

    if submitted:
        good_joined = _join_selection(good_pills, good_extra)

        if is_espresso:
            shot_logs = st.session_state.get("esp_shot_logs", [])
            header_lines = []
            if shot_logs:
                for idx, item in enumerate(shot_logs, start=1):
                    m_txt = f" · {item['memo']}" if item["memo"] else ""
                    header_lines.append(
                        f"#{idx} ({item['time']}) {item['dose']:.1f}g→{item['yield']:.1f}g (1:{item['ratio']:.2f}) · {item['sec']}초{m_txt}"
                    )
            else:
                header_lines.append(
                    f"[레시피] {esp_dose:.1f}g → {esp_yield:.1f}g (1:{esp_ratio:.2f}) · {esp_time}초"
                )

            header_block = "\n".join(header_lines)
            good_final = f"{header_block}\n{good_joined}".strip() if good_joined else header_block
            avg_score_val = ""
            s_acid = s_sweet = s_body = s_after = ""
        else:
            avg_score_val = round((acidity + sweetness + body + aftertaste) / 4.0, 2)
            s_acid, s_sweet, s_body, s_after = float(acidity), float(sweetness), float(body), float(aftertaste)
            good_final = good_joined

        payload = {
            "action": "add_tasting",
            "sheet": "tasting",
            "sheet_name": f"테이스팅_{method}",
            "지점": branch,
            "작성자": author,
            "원두": bean,
            "머신": chosen_machine,
            "로스팅날짜": roast_date.isoformat(),
            "배치라벨": batch_label,
            "디개싱일수": int(degas_days),
            "추출방식": method,
            "산미": s_acid,
            "단맛": s_sweet,
            "바디": s_body,
            "후미": s_after,
            "평균점수": avg_score_val,
            "맛태그": _join_selection(selected_tags),
            "좋은점": good_final,
            "아쉬운점": _join_selection(bad_pills, bad_extra),
            "더발현됐으면하는점": _join_selection(wish_pills, wish_extra),
        }
        target_url = web_app_url or WEB_APP_URL
        try:
            post_to_sheets(target_url, payload)
            if is_espresso:
                st.session_state["esp_shot_logs"] = []
                st.success(f"저장되었습니다. ({branch} · {author} · {bean} · {batch_label} · {degas_days}일차)")
            else:
                st.success(f"저장되었습니다. ({branch} · {author} · {bean} · {batch_label} · {degas_days}일차 · 평균 {avg_score_val:.2f})")
            st.cache_data.clear()
            st.rerun(scope="app")
        except Exception as e:
            st.error(f"테이스팅 저장 실패: {e}")


def render_tasting_review_tab(tasting_df, roast_df=None, *args, **kwargs):
    _inject_review_css()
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

    # 리뷰 필터도 태블릿 키보드가 뜨지 않도록 터치 버튼(st.pills)으로 구성
    base_branches = ["한경점", "대정점", "삼성점"]
    extra_branches = (
        [
            b for b in sorted(df["지점"].dropna().astype(str).map(str.strip).unique().tolist())
            if b and b not in base_branches
        ]
        if "지점" in df.columns
        else []
    )
    branches = ["전체"] + base_branches + extra_branches

    c_b1, c_b2 = st.columns(2)
    with c_b1:
        sel_branch = (
            st.pills("지점 필터", branches, default="전체", key="review_branch_pills")
            or "전체"
        )
    with c_b2:
        methods = (
            ["전체"] + sorted(df["추출방식"].dropna().astype(str).unique().tolist())
            if "추출방식" in df.columns
            else ["전체"]
        )
        sel_method = (
            st.pills("추출 방식", methods, default="전체", key="review_method_pills")
            or "전체"
        )

    beans = (
        ["전체"] + _sort_korean_first(df["원두"].dropna().astype(str).unique().tolist())
        if "원두" in df.columns
        else ["전체"]
    )
    sel_bean = (
        st.pills("원두 필터", beans, default="전체", key="review_bean_pills")
        or "전체"
    )

    authors = (
        ["전체"] + sorted(df["작성자"].dropna().astype(str).unique().tolist())
        if "작성자" in df.columns
        else ["전체"]
    )
    sel_author = (
        st.pills("작성자", authors, default="전체", key="review_author_pills")
        or "전체"
    )

    filtered = df.copy()
    if sel_branch != "전체" and "지점" in filtered.columns:
        filtered = filtered[filtered["지점"].astype(str).str.strip() == sel_branch]
    if sel_bean != "전체" and "원두" in filtered.columns:
        filtered = filtered[filtered["원두"].astype(str) == sel_bean]
    if sel_method != "전체" and "추출방식" in filtered.columns:
        filtered = filtered[filtered["추출방식"].astype(str) == sel_method]
    if sel_author != "전체" and "작성자" in filtered.columns:
        filtered = filtered[filtered["작성자"].astype(str) == sel_author]

    if filtered.empty:
        st.info("선택한 필터 조건에 맞는 리뷰가 없습니다.")
        return

    if "기록시각" in filtered.columns:
        filtered = filtered.sort_values(by="기록시각", ascending=False, kind="stable")
    else:
        sort_cols = [c for c in ("원두", "작성자") if c in filtered.columns]
        if sort_cols:
            filtered = filtered.sort_values(by=sort_cols, kind="stable")

    total_cnt = len(filtered)
    avg_series = (
        pd.to_numeric(filtered["평균점수"], errors="coerce").dropna()
        if "평균점수" in filtered.columns
        else pd.Series(dtype=float)
    )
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

    # Plotly 테이스팅 & 로스팅 분석 차트 섹션
    with st.expander("📊 테이스팅 · 로스팅 분석 차트 보기", expanded=True):
        ch1, ch2 = st.columns(2, gap="medium")
        with ch1:
            radar_fig = make_tasting_radar_figure(filtered)
            if radar_fig is not None:
                st.plotly_chart(radar_fig, use_container_width=True)
            else:
                st.info("관능 레이더 차트를 그릴 점수가 부족합니다.")
        with ch2:
            degas_fig = make_degas_trend_figure(filtered)
            if degas_fig is not None:
                st.plotly_chart(degas_fig, use_container_width=True)
            else:
                st.info("디개싱 일수 추이를 그릴 데이터가 부족합니다.")

        if isinstance(roast_df, pd.DataFrame) and not roast_df.empty:
            metric_candidates = [c for c in ("DTR(%)", "배출 BT(°C)", "평균 RoR(TP→1차)") if c in roast_df.columns]
            if metric_candidates:
                sel_metric = (
                    st.pills(
                        "로스팅 지표 vs 팀 평점 비교 기준",
                        metric_candidates,
                        default=metric_candidates[0],
                        key="review_roast_scatter_metric_pills",
                    )
                    or metric_candidates[0]
                )
                scatter_fig = make_roast_vs_score_figure(filtered, roast_df, x_metric=sel_metric)
                if scatter_fig is not None:
                    st.plotly_chart(scatter_fig, use_container_width=True)

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    rows = [row for _, row in filtered.iterrows()]
    for i in range(0, len(rows), 2):
        col_left, col_right = st.columns(2, gap="medium")
        with col_left:
            st.markdown(_render_review_card_html(rows[i]), unsafe_allow_html=True)
        if i + 1 < len(rows):
            with col_right:
                st.markdown(_render_review_card_html(rows[i + 1]), unsafe_allow_html=True)
