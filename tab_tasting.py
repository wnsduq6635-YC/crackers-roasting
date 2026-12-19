from datetime import date
import json
import urllib.request
import urllib.error
import pandas as pd
import streamlit as st

try:
    import config_and_sheets as cfg
except Exception:
    cfg = None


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


def render_tasting_input_tab(roast_df=None, *args, **kwargs):
    st.subheader("📝 테이스팅 기록 입력")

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
    st.subheader("💬 팀 테이스팅 리뷰")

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

    st.divider()

    if filtered.empty:
        st.info("선택한 필터 조건에 맞는 리뷰가 없습니다.")
        return

    for _, row in filtered.iterrows():
        bean = _clean_text(row.get("원두")) or "원두 미상"
        method = _clean_text(row.get("추출방식")) or "-"
        machine = _clean_text(row.get("머신")) or "-"
        roast_date = _clean_text(row.get("로스팅날짜")) or "-"
        degas = _clean_text(row.get("디개싱일수")) or "-"
        author = _clean_text(row.get("작성자")) or "익명"
        avg_score = _to_float(row.get("평균점수"), 0.0)

        with st.container(border=True):
            h_l, h_r = st.columns([3.5, 1])
            with h_l:
                st.markdown(
                    f"**{bean}** "
                    f"<span style='background:#e8f0fe;color:#1967d2;padding:2px 8px;border-radius:10px;font-size:0.8em;'>{method}</span> "
                    f"<span style='background:#f1f3f4;color:#5f6368;padding:2px 8px;border-radius:10px;font-size:0.8em;'>{machine}</span>",
                    unsafe_allow_html=True,
                )
                st.caption(f"로스팅 {roast_date} · 디개싱 {degas}일차 · 작성자 **{author}**")
            with h_r:
                st.metric("평균", f"{avg_score:.2f}")

            st.markdown("---")

            s_col, t_col = st.columns([1, 1.3])
            with s_col:
                for label in ["산미", "단맛", "바디", "후미"]:
                    val = _to_float(row.get(label), 0.0)
                    ratio = min(max(val / 10.0, 0.0), 1.0)
                    st.progress(ratio, text=f"{label}: {val:.1f}")
            with t_col:
                st.markdown("**맛태그**")
                raw_tags = _clean_text(row.get("맛태그"))
                if raw_tags:
                    tags = [t.strip() for t in raw_tags.replace("/", ",").split(",") if t.strip()]
                    chips = "".join(
                        f"<span style='display:inline-block;background:#f0f2f6;color:#222;"
                        f"padding:3px 9px;border-radius:12px;margin:2px 4px 2px 0;font-size:0.85em;'>{t}</span>"
                        for t in tags
                    )
                    st.markdown(chips, unsafe_allow_html=True)
                else:
                    st.caption("등록된 맛태그 없음")

            good = _clean_text(row.get("좋은점"))
            bad = _clean_text(row.get("아쉬운점"))
            wish = _clean_text(row.get("더발현됐으면하는점"))
            if good or bad or wish:
                st.markdown("---")
                f1, f2, f3 = st.columns(3)
                with f1:
                    st.markdown("**좋은 점**")
                    st.write(good or "-")
                with f2:
                    st.markdown("**아쉬운 점**")
                    st.write(bad or "-")
                with f3:
                    st.markdown("**더 발현됐으면 하는 점**")
                    st.write(wish or "-")
