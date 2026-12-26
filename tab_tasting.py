from datetime import date
import html
import pandas as pd
import streamlit as st

from charts_lab import (
    make_degas_trend_figure,
    make_roast_vs_score_figure,
    make_tasting_radar_figure,
)
from config_and_sheets import WEB_APP_URL, post_to_sheets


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
            padding: 6px 10px;
            margin-bottom: 12px;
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


def _extract_recipe_line(good_text: str) -> tuple[str, str]:
    """좋은점 텍스트 맨 앞에 '[레시피]' 줄이 있으면 분리해서 반환합니다."""
    if not good_text:
        return "", ""
    lines = good_text.splitlines()
    if lines and lines[0].strip().startswith("[레시피]"):
        recipe_info = lines[0].strip().replace("[레시피]", "", 1).strip()
        rest_text = "\n".join(lines[1:]).strip()
        return recipe_info, rest_text
    return "", good_text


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

    raw_good = _clean_text(row.get("좋은점"))
    recipe_info, clean_good = _extract_recipe_line(raw_good)
    recipe_html = (
        f'<div class="recipe-strip">☕ {html.escape(recipe_info)}</div>'
        if recipe_info
        else ""
    )

    if method == "에스프레소":
        metric_items = [
            ("산미 (Acidity)", _to_float(row.get("산미"), 0.0)),
            ("단맛 (Sweetness)", _to_float(row.get("단맛"), 0.0)),
            ("바디·텍스처", _to_float(row.get("바디"), 0.0)),
            ("후미·밸런스", _to_float(row.get("후미"), 0.0)),
        ]
    else:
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
        ("좋은 점", clean_good),
        ("아쉬운 점", _clean_text(row.get("아쉬운점"))),
        (
            "조정 필요 / 더 발현됐으면 하는 점" if method == "에스프레소" else "더 발현됐으면 하는 점",
            _clean_text(row.get("더발현됐으면하는점")),
        ),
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
      {recipe_html}
      {bars_html}
      {tags_html}
      {fb_html}
    </div>
    """


def render_tasting_input_tab(
    roast_df=None,
    web_app_url: str = "",
    on_data_changed=None,
    *args,
    **kwargs,
):
    st.subheader("📝 테이스팅 기록 입력")
    st.caption("스마트폰·PC 모두 키보드 없이 터치 선택만으로 입력할 수 있습니다.")

    team_members = ["지은", "진형", "용원", "태훈", "지현", "준엽", "홍석", "성민"]
    method_options = ["커핑", "에스프레소", "드립"]

    # 일반(커핑/드립) 프리셋
    default_flavor_tags = [
        "자스민", "꽃향", "복숭아", "감귤", "베리", "사과",
        "꿀", "카라멜", "초콜릿", "견과류", "스파이스", "클린컵",
    ]
    default_good_presets = ["밸런스 좋음", "단맛 깔끔", "향기 선명", "바디감 적절", "후미 길고 깨끗"]
    default_bad_presets = ["산미 튐", "약간 떫음", "바디 가벼움", "여운 짧음", "과추출 느낌"]
    default_wish_presets = ["단맛 강화", "클린컵 향상", "복합성 증가", "바디 밀도 업", "후미 연장"]

    # 에스프레소 전용 프리셋
    esp_flavor_tags = [
        "다크초콜릿", "밀크초콜릿", "카라멜", "브라운슈거", "견과류", "구운아몬드",
        "시트러스", "베리", "스파이시", "스모키/로스티", "크리미", "시럽바디",
    ]
    esp_good_presets = ["크레마·질감 좋음", "단맛·바디 묵직함", "밸런스 안정적", "라떼 매칭 굿", "애프터 깔끔함"]
    esp_bad_presets = ["과소추출(시큼함)", "과추출(쓰고 떫음)", "바디 가벼움(워터리)", "애프터 텁텁함", "크레마 약함"]
    esp_wish_presets = ["분쇄도 더 곱게", "분쇄도 더 굵게", "도징량 조정", "추출량(비율) 조정", "단맛·바디 강화", "디개싱 더 필요"]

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

    author = st.selectbox("1. 작성자", team_members, key="tasting_author_sel")

    if bean_options:
        bean = st.selectbox("2. 원두", bean_options, key="tasting_bean_sel")
    else:
        bean = st.selectbox("2. 원두", ["리허설", "커튼콜", "더블캐스트"], key="tasting_bean_fallback")

    batch_items = _build_batch_options(roast_df, bean)
    c_batch, c_degas = st.columns([2, 1])

    with c_batch:
        if batch_items:
            labels = [b["label"] for b in batch_items]
            selected_label = st.selectbox(
                "3. 로스팅 배치 선택",
                labels,
                key=f"tasting_batch_sel_{bean}",
            )
            chosen = next((b for b in batch_items if b["label"] == selected_label), batch_items[0])
            roast_date = chosen["date"]
            batch_label = chosen["label"]
            chosen_machine = chosen.get("machine", "")
        else:
            roast_date = date.today()
            batch_label = f"{roast_date.isoformat()} · 기록없음"
            chosen_machine = ""
            st.caption("3. 로스팅 배치: 아티산 기록이 없어 오늘 날짜 기준으로 계산합니다.")

    degas_days = max(0, (date.today() - roast_date).days)
    with c_degas:
        st.metric("4. 디개싱 기간 (자동)", f"{degas_days}일차")

    method = (
        st.pills(
            "5. 추출 방식",
            method_options,
            default="드립",
            key="tasting_method_pills",
        )
        or "드립"
    )

    is_espresso = method == "에스프레소"
    esp_recipe_line = ""

    if is_espresso:
        st.markdown("**6. 에스프레소 추출 레시피**")
        rc1, rc2, rc3, rc4 = st.columns([1.2, 1.2, 1.2, 1.0])
        with rc1:
            esp_dose = st.slider("도징 (g)", 14.0, 24.0, 18.0, 0.5, key="esp_dose")
        with rc2:
            esp_yield = st.slider("추출량 (g)", 20.0, 60.0, 36.0, 1.0, key="esp_yield")
        with rc3:
            esp_time = st.slider("추출 시간 (초)", 15, 45, 28, 1, key="esp_time")
        with rc4:
            ratio = (esp_yield / esp_dose) if esp_dose > 0 else 0.0
            st.metric("추출 비율", f"1 : {ratio:.2f}")

        ec1, ec2 = st.columns(2)
        with ec1:
            esp_extraction = (
                st.pills(
                    "추출 상태",
                    ["과소추출", "적정추출", "과추출"],
                    default="적정추출",
                    key="esp_extraction_pills",
                )
                or "적정추출"
            )
        with ec2:
            esp_balance = (
                st.pills(
                    "밸런스 진단",
                    ["밸런스 완벽", "산미 우세", "쓴맛/로스티 우세", "워터리/연함", "텁텁함"],
                    default="밸런스 완벽",
                    key="esp_balance_pills",
                )
                or "밸런스 완벽"
            )

        esp_recipe_line = (
            f"[레시피] {esp_dose:.1f}g → {esp_yield:.0f}g (1:{ratio:.2f}) · "
            f"{esp_time}초 · {esp_extraction} · {esp_balance}"
        )

        st.markdown("**7. 에스프레소 관능 점수 (0.0 ~ 10.0)**")
        s1, s2, s3, s4 = st.columns(4)
        with s1:
            acidity = st.slider("산미 (명료도)", 0.0, 10.0, 7.0, 0.5, key="tasting_acidity")
        with s2:
            sweetness = st.slider("단맛 (카라멜)", 0.0, 10.0, 7.0, 0.5, key="tasting_sweetness")
        with s3:
            body = st.slider("바디 · 텍스처", 0.0, 10.0, 7.0, 0.5, key="tasting_body")
        with s4:
            aftertaste = st.slider("후미 · 밸런스", 0.0, 10.0, 7.0, 0.5, key="tasting_aftertaste")

        selected_tags = st.pills(
            "8. 에스프레소 맛태그 (여러 개 선택 가능)",
            esp_flavor_tags,
            selection_mode="multi",
            key="esp_tags_pills",
        )

        good_pills = st.pills("9-1. 좋은 점", esp_good_presets, selection_mode="multi", key="esp_good_pills")
        with st.expander("좋은 점 메모 추가 (선택)"):
            good_extra = st.text_input("추가 메모", key="esp_good_extra", label_visibility="collapsed")

        bad_pills = st.pills("9-2. 아쉬운 점", esp_bad_presets, selection_mode="multi", key="esp_bad_pills")
        with st.expander("아쉬운 점 메모 추가 (선택)"):
            bad_extra = st.text_input("추가 메모", key="esp_bad_extra", label_visibility="collapsed")

        wish_pills = st.pills(
            "9-3. 조정 필요 / 더 발현됐으면 하는 점",
            esp_wish_presets,
            selection_mode="multi",
            key="esp_wish_pills",
        )
        with st.expander("조정 메모 추가 (선택)"):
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

    if st.button("테이스팅 저장", type="primary", use_container_width=True, key="tasting_save_btn"):
        avg_score = round((acidity + sweetness + body + aftertaste) / 4.0, 2)
        good_joined = _join_selection(good_pills, good_extra)
        if is_espresso and esp_recipe_line:
            good_final = f"{esp_recipe_line}\n{good_joined}".strip() if good_joined else esp_recipe_line
        else:
            good_final = good_joined

        payload = {
            "action": "add_tasting",
            "sheet": "tasting",
            "작성자": author,
            "원두": bean,
            "머신": chosen_machine,
            "로스팅날짜": roast_date.isoformat(),
            "배치라벨": batch_label,
            "디개싱일수": int(degas_days),
            "추출방식": method,
            "산미": float(acidity),
            "단맛": float(sweetness),
            "바디": float(body),
            "후미": float(aftertaste),
            "평균점수": avg_score,
            "맛태그": _join_selection(selected_tags),
            "좋은점": good_final,
            "아쉬운점": _join_selection(bad_pills, bad_extra),
            "더발현됐으면하는점": _join_selection(wish_pills, wish_extra),
        }
        target_url = web_app_url or WEB_APP_URL
        try:
            post_to_sheets(target_url, payload)
            st.success(f"저장되었습니다. ({author} · {bean} · {batch_label} · {degas_days}일차 · 평균 {avg_score:.2f})")
            if callable(on_data_changed):
                on_data_changed()
            else:
                st.cache_data.clear()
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
                sel_metric = st.selectbox(
                    "로스팅 지표 vs 팀 평점 비교 기준",
                    metric_candidates,
                    key="review_roast_scatter_metric",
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
