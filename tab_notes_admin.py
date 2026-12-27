from datetime import datetime
import pandas as pd
import streamlit as st

from charts_lab import csv_text_to_timeseries_df, make_roast_curve_figure
from config_and_sheets import post_to_sheets, sheet_to_df


def _delete_rows_descending(web_app_url: str, df_source: pd.DataFrame, selected_indices: list, builder_fn):
    if df_source is None or df_source.empty or not selected_indices:
        return 0, []

    targets = []
    for idx in selected_indices:
        row_obj = df_source.loc[idx]
        raw_rnum = row_obj.get("_row_num")
        try:
            rnum = int(raw_rnum)
        except (TypeError, ValueError):
            rnum = -1
        targets.append((rnum, idx, row_obj))

    targets.sort(key=lambda item: item[0], reverse=True)

    results = []
    deleted_count = 0
    for rnum, _, row_obj in targets:
        if rnum < 2:
            results.append({"status": "error", "message": f"유효하지 않은 행 번호: {raw_rnum}"})
            continue
        payload = builder_fn(rnum, row_obj)
        try:
            res = post_to_sheets(web_app_url, payload)
            results.append(res)
            if isinstance(res, dict) and res.get("status") == "ok":
                deleted_count += 1
        except Exception as e:
            results.append({"status": "error", "error": str(e)})

    return deleted_count, results


def _fetch_drive_file_from_url(web_app_url: str, url: str):
    if not url or not str(url).strip():
        return None
    cache = st.session_state.setdefault("_drive_file_download_cache", {})
    key = str(url).strip()
    if key in cache:
        return cache[key]
    try:
        res = post_to_sheets(web_app_url, {"action": "get_csv_files", "items": [{"url": key}]})
        files = res.get("files", []) if isinstance(res, dict) else []
        if files:
            cache[key] = files[0]
            return files[0]
    except Exception:
        pass
    return None


def render_notes_and_csv_tab(
    web_app_url: str,
    sheets_data: dict,
    machine_tabs: list,
    df_all_roasts: pd.DataFrame,
    df_tasting: pd.DataFrame,
    on_data_changed,
):
    st.subheader("로스터 조정 노트 · 로스팅 커브 비교 & 파일 다운로드")

    st.markdown("### 📝 로스터 조정 노트 작성")
    with st.form("roaster_adjustment_note_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            n_author = st.text_input("작성자", placeholder="예: 지은, 진형, 용원, 태훈, 지현, 준엽")
        with c2:
            m_opts = machine_tabs if machine_tabs else ["프로밧_12kg", "칼레이도_스나이퍼"]
            n_machine = st.selectbox("머신", m_opts)
        with c3:
            bean_opts = (
                sorted(df_all_roasts["원두"].dropna().unique().tolist())
                if df_all_roasts is not None and not df_all_roasts.empty and "원두" in df_all_roasts.columns
                else []
            )
            n_bean = st.selectbox("원두", bean_opts if bean_opts else ["직접 입력"])

        custom_bean = ""
        if n_bean == "직접 입력":
            custom_bean = st.text_input("원두명 직접 입력")

        target_batch = st.text_input("대상 배치 / 날짜", placeholder="예: 2026-12-13 리허설 12kg 1번")
        adj_note = st.text_area("다음 로스팅 조정안 / 메모", height=100, placeholder="예: 투입 온도 2°C 상향, 1차 후 화력 조금 더 일찍 줄이기")

        if st.form_submit_button("💾 조정 노트 저장", type="primary"):
            final_bean = custom_bean.strip() if n_bean == "직접 입력" else str(n_bean).strip()
            if not n_author.strip() or not adj_note.strip():
                st.warning("작성자와 조정안 내용을 입력해 주세요.")
            else:
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                row = [now_str, n_author.strip(), n_machine, final_bean, target_batch.strip(), adj_note.strip()]
                res = post_to_sheets(web_app_url, {"action": "add_note", "row": row})
                st.success(f"✅ 로스터 조정 노트가 저장되었습니다. ({res})")
                on_data_changed()

    df_notes_local = sheet_to_df(sheets_data, "로스터_조정노트")
    if df_notes_local is not None and not df_notes_local.empty:
        st.markdown("#### 📋 최근 로스터 조정 노트")
        show_n = [c for c in ["기록시각", "작성자", "머신", "원두", "대상배치", "다음 로스팅 조정안"] if c in df_notes_local.columns]
        st.dataframe(df_notes_local[show_n if show_n else df_notes_local.columns].iloc[::-1], use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("### 📈 저장된 배치 로스팅 커브 비교 (Overlay) & 원본 파일 다운로드")
    if df_all_roasts is None or df_all_roasts.empty:
        st.info("업로드된 로스팅 프로파일이 없습니다.")
    else:
        fc1, fc2 = st.columns(2)
        with fc1:
            m_filter = st.selectbox("머신 필터", ["전체"] + (machine_tabs or []), key="dl_alog_machine_filter")
        sub_df = df_all_roasts.copy()
        if m_filter != "전체" and "머신" in sub_df.columns:
            sub_df = sub_df[sub_df["머신"] == m_filter]

        with fc2:
            b_list = sorted(sub_df["원두"].dropna().unique().tolist()) if "원두" in sub_df.columns else []
            b_filter = st.selectbox("원두 필터", ["전체"] + b_list, key="dl_alog_bean_filter")
        if b_filter != "전체" and "원두" in sub_df.columns:
            sub_df = sub_df[sub_df["원두"] == b_filter]

        if sub_df.empty:
            st.info("조건에 맞는 로스팅 배치가 없습니다.")
        else:
            sub_df = sub_df.iloc[::-1].reset_index(drop=True)
            batch_labels = []
            batch_map = {}
            csv_capable_labels = []
            for idx, r in sub_df.iterrows():
                has_alog = "원본 .alog 링크" in r and str(r.get("원본 .alog 링크", "")).strip() != ""
                has_csv = "시계열 CSV 링크" in r and str(r.get("시계열 CSV 링크", "")).strip() != ""
                badge = []
                if has_alog:
                    badge.append(".alog")
                if has_csv:
                    badge.append("CSV")
                badge_str = f" [{' · '.join(badge)}]" if badge else " [링크없음]"
                lbl = f"{r.get('날짜', '')} | {r.get('머신', '')} | {r.get('원두', '')} | {r.get('파일명', '')}{badge_str}"
                batch_labels.append(lbl)
                batch_map[lbl] = r
                if has_csv:
                    csv_capable_labels.append(lbl)

            # 1) 다중 배치 로스팅 커브 겹쳐 보기
            if csv_capable_labels:
                sel_compare = st.multiselect(
                    "커브 비교할 배치 선택 (1개 선택 시 상세 커브, 2~4개 선택 시 겹쳐 보기)",
                    csv_capable_labels,
                    max_selections=4,
                    key="compare_curve_batches_sel",
                )
                cc1, cc2, cc3 = st.columns([1.4, 1, 1])
                with cc1:
                    load_curve_clicked = st.button("📈 선택한 배치 커브 불러오기", key="btn_load_compare_curves")
                with cc2:
                    cmp_ror = st.checkbox("RoR 함께 표시", value=True, key="cmp_curve_ror")
                with cc3:
                    cmp_at = st.checkbox("AT/화력 표시 (단일 배치)", value=True, key="cmp_curve_at")

                if load_curve_clicked:
                    if not sel_compare:
                        st.warning("비교할 배치를 1개 이상 선택해 주세요.")
                    else:
                        loaded_series = {}
                        with st.spinner("구글 드라이브에서 시계열 CSV를 불러오는 중..."):
                            for lbl in sel_compare:
                                row = batch_map[lbl]
                                csv_url = str(row.get("시계열 CSV 링크", "")).strip()
                                csv_obj = _fetch_drive_file_from_url(web_app_url, csv_url)
                                if csv_obj and csv_obj.get("content"):
                                    short_lbl = f"{row.get('날짜', '')} {row.get('원두', '')} {row.get('배치순번', '')}".strip()
                                    if short_lbl in loaded_series:
                                        short_lbl = f"{short_lbl} ({row.get('파일명', '')})"
                                    loaded_series[short_lbl] = csv_text_to_timeseries_df(csv_obj["content"])
                        st.session_state["loaded_compare_curves"] = loaded_series

                cached_curves = st.session_state.get("loaded_compare_curves")
                if cached_curves:
                    fig = make_roast_curve_figure(
                        cached_curves,
                        show_at=cmp_at,
                        show_ror=cmp_ror,
                        show_burner=cmp_at,
                    )
                    if fig is not None:
                        st.plotly_chart(fig, use_container_width=True)

            st.markdown("#### 📂 팀원 공유용 원본 프로파일(.alog) · 시계열 CSV 다운로드")
            sel_batch_lbl = st.selectbox("다운로드할 로스팅 배치 선택", batch_labels, key="dl_single_batch_sel")
            sel_row = batch_map[sel_batch_lbl]
            alog_url = str(sel_row.get("원본 .alog 링크", "")).strip()
            csv_url = str(sel_row.get("시계열 CSV 링크", "")).strip()
            orig_fname = str(sel_row.get("파일명", "profile.alog")).strip() or "profile.alog"

            if st.button("📥 선택한 배치의 원본(.alog) · 시계열 CSV 불러오기", key="btn_prepare_drive_files"):
                with st.spinner("구글 드라이브에서 파일을 가져오는 중..."):
                    alog_file_obj = _fetch_drive_file_from_url(web_app_url, alog_url) if alog_url else None
                    csv_file_obj = _fetch_drive_file_from_url(web_app_url, csv_url) if csv_url else None
                    st.session_state["prepared_batch_files"] = {
                        "label": sel_batch_lbl,
                        "alog": alog_file_obj,
                        "csv": csv_file_obj,
                        "orig_fname": orig_fname,
                    }

            prepared = st.session_state.get("prepared_batch_files")
            if prepared and prepared.get("label") == sel_batch_lbl:
                bc1, bc2 = st.columns(2)
                with bc1:
                    alog_obj = prepared.get("alog")
                    if alog_obj and alog_obj.get("content"):
                        dl_alog_name = prepared["orig_fname"] if prepared["orig_fname"].lower().endswith(".alog") else alog_obj.get("name", "profile.alog")
                        st.download_button(
                            label=f"⬇️ 원본 아티산 프로파일 다운로드 ({dl_alog_name})",
                            data=alog_obj["content"].encode("utf-8"),
                            file_name=dl_alog_name,
                            mime="application/octet-stream",
                            use_container_width=True,
                            key="btn_dl_actual_alog",
                        )
                    else:
                        st.warning("이 배치는 원본 .alog 파일이 저장되어 있지 않습니다. (기능 추가 전 업로드된 기록)")
                with bc2:
                    csv_obj = prepared.get("csv")
                    if csv_obj and csv_obj.get("content"):
                        st.download_button(
                            label=f"⬇️ 시계열 CSV 다운로드 ({csv_obj.get('name', 'timeseries.csv')})",
                            data=csv_obj["content"].encode("utf-8-sig"),
                            file_name=csv_obj.get("name", "timeseries.csv"),
                            mime="text/csv",
                            use_container_width=True,
                            key="btn_dl_actual_csv",
                        )
                    else:
                        st.info("시계열 CSV 파일이 없습니다.")

    st.divider()
    st.markdown("### 📥 전체 요약표 CSV 다운로드")
    dc1, dc2 = st.columns(2)
    with dc1:
        if df_all_roasts is not None and not df_all_roasts.empty:
            st.download_button(
                label="📊 전체 로스팅 요약표 CSV 다운로드",
                data=df_all_roasts.to_csv(index=False).encode("utf-8-sig"),
                file_name="roasting_records.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_roast_csv_tab5",
            )
        else:
            st.info("다운로드할 로스팅 기록이 없습니다.")
    with dc2:
        if df_tasting is not None and not df_tasting.empty:
            st.download_button(
                label="☕ 전체 테이스팅 피드백 CSV 다운로드",
                data=df_tasting.to_csv(index=False).encode("utf-8-sig"),
                file_name="tasting_feedback.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_tasting_csv_tab5",
            )
        else:
            st.info("다운로드할 테이스팅 피드백이 없습니다.")


def render_admin_tab(
    web_app_url: str,
    delete_password: str,
    sheets_data: dict,
    machine_tabs: list,
    df_tasting: pd.DataFrame,
    df_notes: pd.DataFrame,
    on_data_changed,
):
    st.subheader("데이터 관리 (테이스팅 · 배치 · 노트 체크박스 일괄 삭제)")

    target_type = st.radio(
        "일괄 삭제할 항목 선택",
        ["테이스팅 피드백", "로스팅 배치", "로스터 조정 노트"],
        horizontal=True,
        key="admin_multi_target_type",
    )

    if target_type == "테이스팅 피드백":
        if df_tasting is None or df_tasting.empty:
            st.info("삭제할 테이스팅 피드백이 없습니다.")
            return

        work_df = df_tasting.reset_index(drop=True).copy()
        work_df.insert(0, "삭제 선택", False)

        preferred = [
            "삭제 선택", "기록시각", "지점", "로스팅날짜", "원두", "머신", "추출방식", "작성자", "평균점수", "아쉬운점"
        ]
        show_cols = [c for c in preferred if c in work_df.columns]
        extra_cols = [c for c in work_df.columns if c not in show_cols and c not in ("_row_num", "_sheet_name")]
        editor_df = work_df[show_cols + extra_cols]

        edited_df = st.data_editor(
            editor_df,
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            disabled=[c for c in editor_df.columns if c != "삭제 선택"],
            key="tasting_multi_delete_editor",
        )

        selected_idx = edited_df.index[edited_df["삭제 선택"] == True].tolist()
        st.caption(f"선택된 테이스팅 피드백: **{len(selected_idx)}건**")

        pw_input = st.text_input("관리자 삭제 비밀번호", type="password", key="admin_pw_tasting_multi")

        if st.button("🗑️ 선택한 테이스팅 피드백 일괄 삭제", type="primary", key="btn_tasting_multi_delete"):
            if not selected_idx:
                st.warning("삭제할 테이스팅 항목의 체크박스를 먼저 선택해 주세요.")
            elif not delete_password or pw_input != delete_password:
                st.error("관리자 삭제 비밀번호가 일치하지 않습니다.")
            else:
                deleted_count, results = _delete_rows_descending(
                    web_app_url,
                    work_df,
                    selected_idx,
                    lambda rnum, row_obj: {
                        "action": "delete_row",
                        "sheet_name": str(row_obj.get("_sheet_name") or "테이스팅_피드백"),
                        "row_num": rnum,
                    },
                )
                st.success(f"✅ 테이스팅 피드백 {deleted_count}/{len(selected_idx)}건 삭제 처리 완료 ({results})")
                on_data_changed()

    elif target_type == "로스팅 배치":
        m_list = machine_tabs if machine_tabs else ["프로밧_12kg", "칼레이도_스나이퍼"]
        sel_machine = st.selectbox("대상 머신 선택", m_list, key="admin_del_machine_sel")
        df_m = sheet_to_df(sheets_data, sel_machine)

        if df_m is None or df_m.empty:
            st.info(f"`{sel_machine}` 시트에 삭제할 로스팅 배치가 없습니다.")
            return

        work_df = df_m.reset_index(drop=True).copy()
        work_df.insert(0, "삭제 선택", False)

        preferred = ["삭제 선택", "날짜", "원두", "중량", "배치순번", "파일명", "투입 BT(°C)", "배출 BT(°C)"]
        show_cols = [c for c in preferred if c in work_df.columns]
        extra_cols = [c for c in work_df.columns if c not in show_cols and c != "_row_num"]
        editor_df = work_df[show_cols + extra_cols]

        edited_df = st.data_editor(
            editor_df,
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            disabled=[c for c in editor_df.columns if c != "삭제 선택"],
            key=f"batch_multi_delete_editor_{sel_machine}",
        )

        selected_idx = edited_df.index[edited_df["삭제 선택"] == True].tolist()
        st.caption(f"선택된 로스팅 배치: **{len(selected_idx)}건**")

        pw_input = st.text_input("관리자 삭제 비밀번호", type="password", key="admin_pw_batch_multi")

        if st.button("🗑️ 선택한 로스팅 배치 일괄 삭제", type="primary", key="btn_batch_multi_delete"):
            if not selected_idx:
                st.warning("삭제할 배치의 체크박스를 먼저 선택해 주세요.")
            elif not delete_password or pw_input != delete_password:
                st.error("관리자 삭제 비밀번호가 일치하지 않습니다.")
            else:
                deleted_count, results = _delete_rows_descending(
                    web_app_url,
                    work_df,
                    selected_idx,
                    lambda rnum, row_obj: {
                        "action": "delete_roast_cascade",
                        "sheet_name": sel_machine,
                        "row_num": rnum,
                        "filename": str(row_obj.get("파일명", "")),
                        "roast_date": str(row_obj.get("날짜", "")),
                        "bean_name": str(row_obj.get("원두", "")),
                        "csv_url": str(row_obj.get("시계열 CSV 링크", "")),
                        "alog_url": str(row_obj.get("원본 .alog 링크", "")),
                    },
                )
                st.success(f"✅ 로스팅 배치 {deleted_count}/{len(selected_idx)}건 삭제 처리 완료 ({results})")
                on_data_changed()

    else:
        if df_notes is None or df_notes.empty:
            st.info("삭제할 로스터 조정 노트가 없습니다.")
            return

        work_df = df_notes.reset_index(drop=True).copy()
        work_df.insert(0, "삭제 선택", False)

        preferred = ["삭제 선택", "기록시각", "작성자", "머신", "원두", "대상배치", "다음 로스팅 조정안"]
        show_cols = [c for c in preferred if c in work_df.columns]
        extra_cols = [c for c in work_df.columns if c not in show_cols and c != "_row_num"]
        editor_df = work_df[show_cols + extra_cols]

        edited_df = st.data_editor(
            editor_df,
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            disabled=[c for c in editor_df.columns if c != "삭제 선택"],
            key="notes_multi_delete_editor",
        )

        selected_idx = edited_df.index[edited_df["삭제 선택"] == True].tolist()
        st.caption(f"선택된 로스터 조정 노트: **{len(selected_idx)}건**")

        pw_input = st.text_input("관리자 삭제 비밀번호", type="password", key="admin_pw_notes_multi")

        if st.button("🗑️ 선택한 로스터 조정 노트 일괄 삭제", type="primary", key="btn_notes_multi_delete"):
            if not selected_idx:
                st.warning("삭제할 노트의 체크박스를 먼저 선택해 주세요.")
            elif not delete_password or pw_input != delete_password:
                st.error("관리자 삭제 비밀번호가 일치하지 않습니다.")
            else:
                deleted_count, results = _delete_rows_descending(
                    web_app_url,
                    work_df,
                    selected_idx,
                    lambda rnum, _: {
                        "action": "delete_row",
                        "sheet_name": "로스터_조정노트",
                        "row_num": rnum,
                    },
                )
                st.success(f"✅ 로스터 조정 노트 {deleted_count}/{len(selected_idx)}건 삭제 처리 완료 ({results})")
                on_data_changed()
