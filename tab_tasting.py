from datetime import date, datetime
import re
import pandas as pd
import streamlit as st

from alog_parser import make_group_key
from config_and_sheets import FLAVOR_TAGS, post_to_sheets

CUPPING_GUIDE_TEXT = """
**☕ 기본 커핑 진행 방법**
1. **원두·분쇄:** 원두당 2~3잔 이상 준비하고, 로스팅 후 상태에 맞춰 중간~굵은 입도로 균일하게 분쇄합니다.
2. **투입·탕온:** 컵당 원두 비율(예: 12g / 200ml 내외, 93~96°C)에 맞춰 뜨거운 물을 붓고 **드라이 아로마 → 웨트 아로마** 향을 먼저 확인합니다.
3. **브레이크(4분 내외):** 표면 크러스트를 스푼 두 개로 가볍게 걷어내며 올라오는 향과 로스팅/발효 뉘앙스를 체크합니다.
4. **테이스팅 & 식힘:** 거품과 떠오른 입자를 걷어낸 뒤, **따뜻할 때 · 미지근할 때 · 식었을 때**의 산미·단맛·바디·후미 변화를 차례로 기록합니다.
"""


def _calc_degas_days(roast_date_str: str, eval_dt: date):
    try:
        r_dt = datetime.strptime(str(roast_date_str)[:10], "%Y-%m-%d").date()
        return (eval_dt - r_dt).days
    except Exception:
        return None


def _format_degas_label(days):
    if days is None:
        return "날짜 미확인"
    if days == 0:
        return "당일 (D-day)"
    if days > 0:
        return f"디개싱 {days}일 차 (D+{days})"
    return f"로스팅 예정일보다 {abs(days)}일 전"


def _split_good_and_wish(wish_raw: str):
    s = str(wish_raw or "").strip()
    if not s:
        return "", ""
    m = re.match(r"^\[좋은 점\]\s*(.*?)(?:\s*/\s*(.*))?$", s)
    if m:
        good = (m.group(1) or "").strip()
        wish = (m.group(2) or "").strip()
        return good, wish
    return "", s


def _bean_sort_key(name: str):
    """한글(가~힣) → 영문(A~Z, 대소문자 무시) → 숫자·기호 순으로 정렬합니다."""
    s = str(name or "").strip()
    if not s:
        return (3, "", "")
    ch = s[0]
    if ("가" <= ch <= "힣") or ("ㄱ" <= ch <= "ㅎ") or ("ㅏ" <= ch <= "ㅣ"):
        group = 0
    elif "a" <= ch.lower() <= "z":
        group = 1
    else:
        group = 2
    return (group, s.lower(), s)


def _date_sort_value(dt_str: str):
    s = str(dt_str or "").strip()
    if not s:
        return (1, 0)
    try:
        return (0, -datetime.strptime(s[:10], "%Y-%m-%d").toordinal())
    except Exception:
        return (1, 0)


def _build_bean_batch_index(df_all_roasts: pd.DataFrame):
    if df_all_roasts is None or df_all_roasts.empty or "원두" not in df_all_roasts.columns:
        return [], {}

    counts = {}
    for row in df_all_roasts[["원두", "날짜", "머신"]].itertuples(index=False, name=None):
        bean = str(row[0]).strip() if pd.notna(row[0]) else ""
        if not bean:
            continue
        dt = str(row[1]).strip() if pd.notna(row[1]) else ""
        machine = str(row[2]).strip() if pd.notna(row[2]) else ""
        key = (bean, dt, machine)
        counts[key] = counts.get(key, 0) + 1

    if not counts:
        return [], {}

    by_bean = {}
    for (bean, dt, machine), cnt in counts.items():
        by_bean.setdefault(bean, []).append((dt, machine, cnt))

    beans = sorted(by_bean.keys(), key=_bean_sort_key)
    index_map = {}
    for bean_name in beans:
        entries = by_bean[bean_name]
        entries.sort(key=lambda x: (_date_sort_value(x[0]), x[1]))
        options = []
        meta_by_label = {}
        for dt, machine, cnt in entries:
            suffix = f" · 총 {cnt}배치 합본" if cnt > 1 else ""
            label = f"{dt} | {bean_name} ({machine}){suffix}"
            options.append(label)
            meta_by_label[label] = (dt, machine)
        index_map[bean_name] = (options, meta_by_label)

    return beans, index_map


def render_tasting_input_tab(
    web_app_url: str,
    df_all_roasts: pd.DataFrame,
    on_data_changed,
):
    st.subheader("테이스팅 입력 (스마트폰 최적화)")
    beans, index_map = _build_bean_batch_index(df_all_roasts)
    if not beans:
        st.info("먼저 1번 탭에서 로스팅 파일을 업로드해 주세요.")
        return

    t_bean = st.selectbox("1) 원두 선택", beans, key="t_bean_select_v7")
    options, meta_by_label = index_map.get(t_bean, ([], {}))

    selected_label = st.selectbox("2) 날짜 / 머신 선택", options, key="t_batch_group_v7")
    sel_date, sel_machine = meta_by_label[selected_label]
    unified_batch_id = make_group_key(sel_date, t_bean, sel_machine)

    today_degas = _calc_degas_days(sel_date, date.today())
    st.caption(f"선택 원두: **{t_bean}** · 로스팅일: **{sel_date}** · 오늘 기준 **{_format_degas_label(today_degas)}**")

    st.markdown("#### 3) 추출 방식 선택")
    method = st.radio(
        "추출 방식별 전용 입력창",
        ["커핑", "에스프레소", "드립"],
        horizontal=True,
        key="tasting_method_v7",
    )

    recipe_summary = ""
    if method == "커핑":
        with st.container(border=True):
            st.markdown(CUPPING_GUIDE_TEXT)
            recipe_summary = st.text_input(
                "커핑 메모 / 비율 조건 (선택)",
                placeholder="예: 12g / 200ml / 94°C / 4분 브레이크",
                key="cupping_note_v7",
            )
    elif method == "에스프레소":
        with st.container(border=True):
            st.markdown("**☕ 에스프레소 추출 조건 입력**")
            ec1, ec2, ec3 = st.columns(3)
            with ec1:
                esp_grind = st.text_input("그라인더 분쇄도", placeholder="예: 14 / 1.8", key="esp_grind_v7")
            with ec2:
                esp_temp = st.text_input("물 온도 (°C)", placeholder="예: 93°C", key="esp_temp_v7")
            with ec3:
                esp_yield = st.text_input("추출량 (g)", placeholder="예: 36g (투입 18g / 28초)", key="esp_yield_v7")

            parts = []
            if esp_grind.strip():
                parts.append(f"분쇄도 {esp_grind.strip()}")
            if esp_temp.strip():
                parts.append(f"물온도 {esp_temp.strip()}")
            if esp_yield.strip():
                parts.append(f"추출량 {esp_yield.strip()}")
            recipe_summary = " / ".join(parts)
    else:
        with st.container(border=True):
            st.markdown("**🫗 드립 레시피 입력**")
            recipe_summary = st.text_area(
                "나만의 드립 레시피",
                height=110,
                placeholder="예: 원두 20g, 물 92°C, 2:30, 60g 블룸 → 60g 1차 → 100g 2차 → 100g 가수",
                key="drip_recipe_v7",
            )

    with st.form("tasting_input_form_v7", clear_on_submit=True):
        t_author = st.text_input("작성자 이름", placeholder="예: 지은, 진형, 용원, 태훈, 지현, 준엽")
        c_date, c_degas = st.columns([1.2, 1.8])
        with c_date:
            eval_date = st.date_input("평가 날짜", value=date.today())
        with c_degas:
            preview_degas = _calc_degas_days(sel_date, eval_date)
            st.markdown("<br>", unsafe_allow_html=True)
            st.write(f"**디개싱 상태:** {_format_degas_label(preview_degas)}")

        st.markdown("**항목별 점수 (1 ~ 10점)**")
        s1, s2 = st.columns(2)
        with s1:
            sc_acidity = st.slider("산미", 1, 10, 7)
            sc_body = st.slider("바디", 1, 10, 7)
        with s2:
            sc_sweet = st.slider("단맛", 1, 10, 7)
            sc_after = st.slider("후미", 1, 10, 7)

        tags = st.multiselect("맛 태그 선택 (커핑휠 참고)", FLAVOR_TAGS)
        good_point = st.text_area("좋은 점", placeholder="예: 깔끔한 단맛과 산미의 조화가 좋음")
        weak_point = st.text_area("아쉬운 점", placeholder="예: 후반부 단맛이 살짝 부족하고 텁텁함이 남음")
        wish_point = st.text_area("더 발현됐으면 하는 점", placeholder="예: 시트러스 산미가 조금 더 선명하고 깔끔하게 올라왔으면 좋겠음")

        if st.form_submit_button("✅ 테이스팅 피드백 저장", type="primary", use_container_width=True):
            if not t_author.strip():
                st.warning("작성자 이름을 입력해 주세요.")
            else:
                avg_score = round((sc_acidity + sc_sweet + sc_body + sc_after) / 4.0, 2)
                degas_days = preview_degas if preview_degas is not None else ""
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                good_str = f"[좋은 점] {good_point.strip()}" if good_point.strip() else ""
                wish_combined = f"{good_str} / {wish_point.strip()}".strip(" /") if (good_str or wish_point.strip()) else ""

                row = [
                    now_str, t_author.strip(), sel_machine, t_bean, sel_date,
                    unified_batch_id, str(eval_date), degas_days, method, recipe_summary.strip(),
                    sc_acidity, sc_sweet, sc_body, sc_after, avg_score,
                    ", ".join(tags), weak_point.strip(), wish_combined,
                ]
                post_to_sheets(web_app_url, {"action": "add_tasting", "row": row})
                degas_msg = f" (디개싱 {degas_days}일 차)" if degas_days != "" else ""
                st.success(f"🎉 저장 완료! 평균 점수: **{avg_score}점**{degas_msg}")
                on_data_changed()


def render_tasting_review_tab(df_tasting: pd.DataFrame):
    st.subheader("팀 테이스팅 리뷰 (커핑 · 에스프레소 · 드립 비교)")
    if df_tasting.empty or "원두" not in df_tasting.columns:
        st.info("아직 등록된 테이스팅 피드백이 없습니다. 3번 탭에서 첫 피드백을 남겨보세요.")
        return

    r_beans = sorted(df_tasting["원두"].dropna().unique().tolist())
    rev_bean = st.selectbox("원두 필터", ["전체"] + r_beans, key="rev_bean_v7")
    view_df = df_tasting.copy() if rev_bean == "전체" else df_tasting[df_tasting["원두"] == rev_bean].copy()

    good_list = []
    wish_list = []
    for raw_w in view_df.get("원하는발현", pd.Series([""] * len(view_df))):
        g, w = _split_good_and_wish(raw_w)
        good_list.append(g)
        wish_list.append(w)
    view_df["좋은점"] = good_list
    view_df["더발현점"] = wish_list

    num_cols = [c for c in ["산미", "단맛", "바디", "후미", "평균점수"] if c in view_df.columns]
    if num_cols and "추출방식" in view_df.columns:
        tmp = view_df.copy()
        for col in num_cols:
            tmp[col] = pd.to_numeric(tmp[col], errors="coerce")
        st.markdown("#### 📊 추출 방식별 평균 점수")
        method_summary = tmp.groupby("추출방식")[num_cols].mean().round(2).reset_index()
        st.dataframe(method_summary, use_container_width=True, hide_index=True)

    st.markdown("#### 🗣️ 팀원 피드백 (좋은 점 · 아쉬운 점 · 더 발현됐으면 하는 점)")
    display_cols = [
        c for c in [
            "로스팅날짜", "머신", "원두", "디개싱일수", "추출방식", "작성자",
            "평균점수", "맛태그", "좋은점", "아쉬운점", "더발현점", "추출조건",
        ] if c in view_df.columns
    ]
    st.dataframe(view_df[display_cols].iloc[::-1], use_container_width=True, hide_index=True)
