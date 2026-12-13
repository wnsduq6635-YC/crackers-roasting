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
    m = re.match(r"^[좋은 점]\s*(.*?)(?:\s*/\s*(.*))?$", s)
    if m:
        good = (m.group(1) or "").strip()
        wish = (m.group(2) or "").strip()
        return good, wish
    return "", s


def _build_bean_batch_index(df_all_roasts: pd.DataFrame):
    if df_all_roasts is None or df_all_roasts.empty or "원두" not in df_all_roasts.columns:
        return [], {}

    counts = {}
    for row in df_all_roasts.itertuples(index=False):
        bean = str(getattr(row, "원두", "") or "").strip()
        if not bean:
            continue
        r_date = str(getattr(row, "날짜", "") or "").strip()
        machine = str(getattr(row, "머신", "") or "").strip()
        key = (bean, r_date, machine)
        counts[key] = counts.get(key, 0) + 1

    if not counts:
        return [], {}

    by_bean = {}
    for (bean, r_date, machine), cnt in counts.items():
        by_bean.setdefault(bean, []).append((r_date, machine, cnt))

    beans = sorted(by_bean.keys())
    index_map = {}
    for bean in beans:
        items = sorted(by_bean[bean], key=lambda x: (x[0], x[1]), reverse=True)
        options = []
        meta_by_label = {}
        for r_date, machine, cnt in items:
            suffix = f" · 총 {cnt}배치 합본" if cnt > 1 else ""
            label = f"{r_date} | {bean} ({machine}){suffix}"
            options.append(label)
            meta_by_label[label] = (r_date, machine)
        index_map[bean] = (options, meta_by_label)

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
            with st.expander("☕ 기본 커핑 진행 방법 (클릭해서 열기)", expanded=False):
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
                placeholder="예: 원두 20g,
