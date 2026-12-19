import pandas as pd
import streamlit as st


def _clean_text(val) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    s = str(val).strip()
    return "" if s.lower() in ("nan", "none", "") else s


def _to_float(val, default=0.0) -> float:
    num = pd.to_numeric(val, errors="coerce")
    return default if pd.isna(num) else float(num)


def render_tasting_review_tab(tasting_df):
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
        beans = ["전체"] + sorted(df["원두"].dropna().astype(str).unique().tolist()) if "원두" in df.columns else ["전체"]
        sel_bean = st.selectbox("원두 필터", beans, key="review_bean")
    with c_f2:
        methods = ["전체"] + sorted(df["추출방식"].dropna().astype(str).unique().tolist()) if "추출방식" in df.columns else ["전체"]
        sel_method = st.selectbox("추출 방식", methods, key="review_method")
    with c_f3:
        authors = ["전체"] + sorted(df["작성자"].dropna().astype(str).unique().tolist()) if "작성자" in df.columns else ["전체"]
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
