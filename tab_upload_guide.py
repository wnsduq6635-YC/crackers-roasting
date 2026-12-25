from datetime import datetime
import pandas as pd
import streamlit as st

from alog_parser import (
    build_timeseries_csv,
    normalize_trigger_token,
    parse_pattern_to_steps,
    parse_uploaded_alog,
    safe_float,
)
from charts_lab import csv_text_to_timeseries_df, make_roast_curve_figure
from config_and_sheets import extract_bean_alias_map, post_to_sheets, sheet_to_df
from ui_brand import render_filename_rule_box


def render_upload_tab(
    web_app_url: str,
    sheets_data: dict,
    machine_tabs: list,
    df_presets: pd.DataFrame,
    on_data_changed,
):
    st.markdown("#### 로스팅 기록 파일 업로드")
    render_filename_rule_box()

    alias_map = extract_bean_alias_map(sheets_data)
    df_aliases = sheet_to_df(sheets_data, "원두_별칭설정")

    preset_lookup = {}
    if not df_presets.empty:
        for _, pr in df_presets.iterrows():
            key = (str(pr.get("원두", "")).strip(), str(pr.get("중량", "")).strip().lower())
            preset_lookup[key] = str(pr.get("화력/댐퍼 패턴", "")).strip()

    with st.expander("🔥 프로밧 원두·중량별 기본 화력 프리셋 관리 (클릭해서 열기)"):
        st.caption(
            "화력 조절 횟수(1~8회)를 고르면 딱 그만큼만 칸이 생깁니다. 시간(`MM:SS`) 또는 온도(`199`) 기준과 화력 값만 입력하세요.\n"
            "기존 프리셋을 고치려면 아래에서 먼저 불러온 뒤 바뀐 칸만 수정해서 저장하면 됩니다."
        )
        if not df_presets.empty:
            show_p_cols = [c for c in ["원두", "중량", "화력/댐퍼 패턴", "수정시각"] if c in df_presets.columns]
            st.dataframe(df_presets[show_p_cols], use_container_width=True, hide_index=True)

        preset_labels = ["새로 입력"]
        preset_map = {}
        if not df_presets.empty:
            for _, pr in df_presets.iterrows():
                lbl = f"{pr.get('원두', '')} ({pr.get('중량', '')}) · {pr.get('화력/댐퍼 패턴', '')}"
                preset_labels.append(lbl)
                preset_map[lbl] = pr

        selected_preset_lbl = st.selectbox("기존 프리셋 불러오기 (선택)", preset_labels, key="load_preset_sel")
        loaded_pr = preset_map.get(selected_preset_lbl)
        loaded_steps = parse_pattern_to_steps(loaded_pr.get("화력/댐퍼 패턴", "")) if loaded_pr is not None else []

        default_bean = str(loaded_pr.get("원두", "")) if loaded_pr is not None else ""
        default_weight = str(loaded_pr.get("중량", "")) if loaded_pr is not None else ""
        default_cnt = max(1, min(8, len(loaded_steps))) if loaded_steps else 3

        step_count = st.selectbox(
            "화력 조절 횟수 선택 (필요한 만큼만 표시)",
            list(range(1, 9)),
            index=default_cnt - 1,
            key="preset_step_count",
        )

        with st.form("probat_preset_form", clear_on_submit=False):
            pc1, pc2 = st.columns(2)
            with pc1:
                p_bean = st.text_input("원두명", value=default_bean, placeholder="예: 리허설")
            with pc2:
                p_weight = st.text_input("중량", value=default_weight, placeholder="예: 12kg")

            collected_parts = []
            for s_i in range(step_count):
                init_kind = (
                    loaded_steps[s_i][0]
                    if s_i < len(loaded_steps)
                    else ("온도(°C)" if s_i == step_count - 1 and step_count >= 2 else "시간(분:초)")
                )
                init_trig = loaded_steps[s_i][1] if s_i < len(loaded_steps) else ""
                init_fire = loaded_steps[s_i][2] if s_i < len(loaded_steps) else ""

                sc1, sc2, sc3 = st.columns([1.4, 1.8, 1.4])
                with sc1:
                    k_val = st.selectbox(
                        f"조작 #{s_i + 1} 기준",
                        ["시간(분:초)", "온도(°C)"],
                        index=0 if init_kind == "시간(분:초)" else 1,
                        key=f"ps_kind_{s_i}_{selected_preset_lbl}",
                    )
                with sc2:
                    t_val = st.text_input(
                        f"기준 값 #{s_i + 1}",
                        value=init_trig,
                        placeholder="예: 01:40 또는 199",
                        key=f"ps_trig_{s_i}_{selected_preset_lbl}",
                    )
                with sc3:
                    f_val = st.text_input(
                        f"화력 #{s_i + 1}",
                        value=init_fire,
                        placeholder="예: 100 또는 0",
                        key=f"ps_fire_{s_i}_{selected_preset_lbl}",
                    )

                norm_t = normalize_trigger_token(k_val, t_val)
                if norm_t and str(f_val).strip() != "":
                    collected_parts.append(f"{norm_t} 화력 {safe_float(f_val):g}")

            if st.form_submit_button("💾 프리셋 저장 / 업데이트", type="primary"):
                built_pattern = ", ".join(collected_parts)
                if not p_bean.strip() or not p_weight.strip() or not built_pattern:
                    st.warning("원두명, 중량, 그리고 1개 이상의 유효한 기준 값과 화력을 입력해 주세요.")
                else:
                    post_to_sheets(
                        web_app_url,
                        {
                            "action": "save_preset",
                            "bean": p_bean.strip(),
                            "weight": p_weight.strip().lower(),
                            "pattern": built_pattern,
                            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        },
                    )
                    st.success(f"✅ `{p_bean.strip()} {p_weight.strip()}` 프리셋 저장 완료: `{built_pattern}`")
                    on_data_changed()

    with st.expander("🏷️ 원두명 별칭(통일) 설정 — 영문·띄어쓰기 차이 자동 합치기 (클릭해서 열기)"):
        st.caption(
            "같은 원두인데 파일명 표기가 다를 때 표준 원두명과 별칭을 등록해 두면 신규 업로드와 기존 기록이 자동으로 합쳐집니다.\n"
            "공백, 대소문자, 하이픈(-), 언더바(_)는 자동으로 무시되므로 `curtain call`만 적어도 `curtaincall`까지 함께 인식합니다. 여러 별칭은 쉼표(,)로 구분해 입력하세요."
        )

        if df_aliases is not None and not df_aliases.empty:
            show_a_cols = [c for c in ["표준 원두명", "별칭 목록", "수정시각"] if c in df_aliases.columns]
            st.dataframe(df_aliases[show_a_cols], use_container_width=True, hide_index=True)
        else:
            st.dataframe(
                pd.DataFrame([
                    {"표준 원두명": "리허설", "별칭 목록": "rehearsal", "수정시각": "기본값"},
                    {"표준 원두명": "커튼콜", "별칭 목록": "curtain call, curtaincall", "수정시각": "기본값"},
                ]),
                use_container_width=True,
                hide_index=True,
            )

        with st.form("bean_alias_add_form", clear_on_submit=True):
            ac1, ac2 = st.columns([1.2, 2.2])
            with ac1:
                std_bean_in = st.text_input("표준 원두명", placeholder="예: 커튼콜")
            with ac2:
                alias_list_in = st.text_input("별칭 목록 (쉼표로 구분)", placeholder="예: curtain call, curtaincall")

            if st.form_submit_button("➕ 별칭 추가 / 업데이트", type="primary"):
                if not std_bean_in.strip() or not alias_list_in.strip():
                    st.warning("표준 원두명과 별칭 목록을 모두 입력해 주세요.")
                else:
                    post_to_sheets(
                        web_app_url,
                        {
                            "action": "save_bean_alias",
                            "bean": std_bean_in.strip(),
                            "aliases": alias_list_in.strip(),
                            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        },
                    )
                    st.success(f"✅ `{std_bean_in.strip()}` 별칭 규칙이 저장되었습니다.")
                    on_data_changed()

        existing_std_beans = []
        if df_aliases is not None and not df_aliases.empty and "표준 원두명" in df_aliases.columns:
            existing_std_beans = [
                str(b).strip() for b in df_aliases["표준 원두명"].dropna().tolist() if str(b).strip()
            ]
        if existing_std_beans:
            del_c1, del_c2 = st.columns([2.2, 1.2])
            with del_c1:
                del_bean_sel = st.selectbox("삭제할 표준 원두 별칭 선택", existing_std_beans, key="del_bean_alias_sel")
            with del_c2:
                st.write("")
                st.write("")
                if st.button("🗑️ 선택한 별칭 삭제", key="btn_del_bean_alias"):
                    post_to_sheets(
                        web_app_url,
                        {
                            "action": "delete_bean_alias",
                            "bean": del_bean_sel,
                        },
                    )
                    st.success(f"✅ `{del_bean_sel}` 별칭 규칙이 삭제되었습니다.")
                    on_data_changed()

    upload_memo = st.text_input("업로드 메모 (선택)", value="")
    uploaded_files = st.file_uploader(
        "로스팅 기록 파일(.alog)을 여러 개 끌어다 놓으세요 (프로밧/칼레이도 섞어 올려도 됩니다)",
        accept_multiple_files=True,
    )

    if not uploaded_files:
        return

    parsed_list = []
    for uf in uploaded_files:
        raw_bytes = uf.getvalue()
        item = parse_uploaded_alog(uf.name, raw_bytes, extra_aliases=alias_map)
        if item:
            default_pat = ""
            if item["machine"] == "프로밧_12kg":
                default_pat = preset_lookup.get((item["bean_name"], item["weight"].lower()), "")
            item["preset_pattern"] = default_pat
            item["raw_alog_text"] = raw_bytes.decode("utf-8", errors="ignore")
            parsed_list.append(item)
        else:
            st.warning(f"지원하지 않는 파일 형식 건너뜀: {uf.name}")

    if not parsed_list:
        return

    st.markdown("#### 📋 업로드 미리보기 (자동 인식 확인 · 같은 날 같은 원두는 원두명을 동일하게 맞춰주세요)")
    preview_df = pd.DataFrame([
        {
            "파일명": p["filename"],
            "머신": p["machine"],
            "원두": p["bean_name"],
            "중량": p["weight"],
            "배치순번": p["batch_num"],
            "투입 BT(°C)": p["charge_bt"],
            "배출 BT(°C)": p["drop_bt"],
            "DTR(%)": p["dtr_pct"],
            "프로밧 화력 패턴(수정가능)": p["preset_pattern"],
        }
        for p in parsed_list
    ])

    edited_df = st.data_editor(
        preview_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "머신": st.column_config.SelectboxColumn("머신 (수정 가능)", options=machine_tabs, required=True),
            "파일명": st.column_config.TextColumn(disabled=True),
            "투입 BT(°C)": st.column_config.NumberColumn(disabled=True),
            "배출 BT(°C)": st.column_config.NumberColumn(disabled=True),
            "DTR(%)": st.column_config.NumberColumn(disabled=True),
        },
        key="upload_preview_editor",
    )

    # 업로드 직후 로스팅 커브 미리보기 / 겹쳐 보기
    with st.expander("📈 업로드 파일 로스팅 커브 미리보기 (클릭해서 열기)", expanded=True):
        c_opt1, c_opt2, c_opt3 = st.columns(3)
        with c_opt1:
            show_at = st.checkbox("AT(배기온도) 표시", value=True, key="up_curve_at")
        with c_opt2:
            show_ror = st.checkbox("RoR 표시", value=True, key="up_curve_ror")
        with c_opt3:
            show_burner = st.checkbox("화력 변화 표시", value=True, key="up_curve_burner")

        series_map = {}
        for idx, p in enumerate(parsed_list):
            row_edit = edited_df.iloc[idx]
            pat = str(row_edit["프로밧 화력 패턴(수정가능)"]).strip()
            lbl = f"{row_edit['원두']} {row_edit['배치순번'] or p['filename']}".strip()
            if lbl in series_map:
                lbl = f"{lbl} ({idx + 1})"
            csv_txt = build_timeseries_csv(p["raw_data"], pat)
            series_map[lbl] = csv_text_to_timeseries_df(csv_txt)

        fig = make_roast_curve_figure(
            series_map,
            show_at=show_at,
            show_ror=show_ror,
            show_burner=show_burner,
        )
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True)

    if st.button("🚀 수치화 · 원본(.alog)/시계열 CSV 보관 및 구글 시트 저장", type="primary"):
        grouped_by_machine = {}
        for idx, p in enumerate(parsed_list):
            row_edit = edited_df.iloc[idx]
            p["machine"] = str(row_edit["머신"])
            p["bean_name"] = str(row_edit["원두"]).strip()
            p["weight"] = str(row_edit["중량"]).strip()
            p["batch_num"] = str(row_edit["배치순번"]).strip()
            p["preset_pattern"] = str(row_edit["프로밧 화력 패턴(수정가능)"]).strip()
            grouped_by_machine.setdefault(p["machine"], []).append(p)

        any_saved = False
        with st.spinner("원본 .alog 및 시계열 CSV 드라이브 보관 · 구글 시트 저장 중..."):
            for machine_name, items in grouped_by_machine.items():
                items.sort(key=lambda x: x["charge_epoch"] or 0.0)
                prev_drop_bt = ""
                prev_date = ""

                rows_to_send = []
                csv_files_to_send = []
                alog_files_to_send = []
                for i, item in enumerate(items):
                    linked_prev_drop_bt = prev_drop_bt if (prev_date == item["roast_date"] and prev_drop_bt != "") else ""
                    batch_num_val = item["batch_num"] if item["batch_num"] else f"{i + 1}번"

                    ctrl_summary_val = item["ctrl_summary"]
                    if not ctrl_summary_val and item["preset_pattern"]:
                        ctrl_summary_val = f"프리셋: {item['preset_pattern']}"

                    # 기존 구글 시트 컬럼 정렬 유지를 위해 실내온도/습도 자리는 빈 문자열("")로 유지
                    rows_to_send.append([
                        item["filename"], item["roast_date"], item["bean_name"],
                        item["weight"], batch_num_val, item["title"],
                        item["charge_bt"], item["charge_at"], item["tp_time"], item["tp_bt"],
                        item["fc_time"], item["fc_bt"], item["pre1c_pct"], item["pre1c_rise"],
                        item["drop_time"], item["drop_bt"], item["dev_time"], item["dtr_pct"],
                        item["dev_rise"], item["ror_tp_to_fc"], item["ror_dev"],
                        "", "", linked_prev_drop_bt, "",
                        item["burner_react"], item["air_react"], item["drum_react"],
                        ctrl_summary_val, upload_memo, "", "",
                    ])

                    csv_text = build_timeseries_csv(item["raw_data"], item["preset_pattern"])
                    safe_base = "".join(ch if ch not in '\\/:*?"<>|' else "_" for ch in item["filename"].replace(".alog", ""))
                    csv_name = f"{item['roast_date']}_{machine_name}_{safe_base}.csv"
                    csv_files_to_send.append({"name": csv_name, "content": csv_text})

                    alog_name = f"{item['roast_date']}_{machine_name}_{safe_base}.alog"
                    alog_files_to_send.append({"name": alog_name, "content": item["raw_alog_text"]})

                    prev_drop_bt = item["drop_bt"]
                    prev_date = item["roast_date"]

                res = post_to_sheets(
                    web_app_url,
                    {
                        "action": "add_roast",
                        "sheet_name": machine_name,
                        "rows": rows_to_send,
                        "csv_files": csv_files_to_send,
                        "alog_files": alog_files_to_send,
                    },
                )
                if res.get("added", 0) > 0:
                    any_saved = True
                st.success(
                    f"✅ **[{machine_name}]** 저장 완료 — "
                    f"신규 추가: {res.get('added', 0)}건 / 중복 건너뜀: {res.get('skipped', 0)}건"
                )
        if any_saved:
            on_data_changed()


def render_guide_tab(
    sheets_data: dict,
    machine_tabs: list,
    df_tasting: pd.DataFrame,
    df_notes: pd.DataFrame,
):
    st.subheader("배치 순번 · 팀 평점 기반 레퍼런스 추천 (투입 BT·AT 기준)")
    c1, c2, c3 = st.columns(3)
    with c1:
        g_machine = st.selectbox("머신", machine_tabs, index=0, key="g_machine")
    df_gm = sheet_to_df(sheets_data, g_machine)
    bean_opts = sorted(df_gm["원두"].dropna().unique().tolist()) if not df_gm.empty and "원두" in df_gm.columns else []

    with c2:
        g_bean = st.selectbox("원두", bean_opts if bean_opts else ["데이터 없음"], key="g_bean")
    with c3:
        g_batch = st.selectbox("예정 배치 순번", ["전체"] + [f"{i}번" for i in range(1, 11)], key="g_batch")

    if df_gm.empty or g_bean == "데이터 없음":
        st.info("아직 선택한 머신/원두의 로스팅 데이터가 없습니다. 1번 탭에서 먼저 업로드해 주세요.")
        return

    sub = df_gm[df_gm["원두"] == g_bean].copy()
    if g_batch != "전체" and "배치순번" in sub.columns:
        batch_filtered = sub[sub["배치순번"] == g_batch]
        if not batch_filtered.empty:
            sub = batch_filtered

    if not df_tasting.empty and {"원두", "로스팅날짜", "평균점수"}.issubset(df_tasting.columns):
        t_scores = df_tasting.copy()
        t_scores["평균점수_num"] = pd.to_numeric(t_scores["평균점수"], errors="coerce")
        t_scores["_gkey"] = (
            t_scores["원두"].astype(str) + "|" +
            t_scores["로스팅날짜"].astype(str)
        )
        group_score_map = t_scores.groupby("_gkey")["평균점수_num"].mean().round(2)
        sub["_gkey"] = sub["원두"].astype(str) + "|" + sub["날짜"].astype(str)
        sub["팀평점"] = sub["_gkey"].map(group_score_map)
    else:
        sub["팀평점"] = None

    sub["_s"] = pd.to_numeric(sub["팀평점"], errors="coerce").fillna(-1.0)
    top5 = sub.sort_values(["_s", "날짜"], ascending=[False, False]).head(5)

    st.markdown("#### ⭐ 추천 베스트 레퍼런스 TOP 5 (팀 평점·최신순)")
    show_cols = [
        c for c in [
            "파일명", "날짜", "중량", "배치순번", "직전배출온도(°C)",
            "투입 BT(°C)", "투입 AT(°C)", "TP 시간", "TP BT(°C)",
            "1차 시간", "배출 시간", "배출 BT(°C)", "DTR(%)", "평균 RoR(TP→1차)",
            "팀평점",
        ] if c in top5.columns
    ]
    st.dataframe(top5[show_cols], use_container_width=True, hide_index=True)

    if not df_notes.empty and {"머신", "원두"}.issubset(df_notes.columns):
        recent_notes = df_notes[(df_notes["머신"] == g_machine) & (df_notes["원두"] == g_bean)].tail(3)
        if not recent_notes.empty:
            st.markdown("#### 📝 최근 로스터 조정 노트")
            n_cols = [c for c in ["기록시각", "작성자", "대상배치", "다음 로스팅 조정안"] if c in recent_notes.columns]
            st.dataframe(recent_notes[n_cols], use_container_width=True, hide_index=True)
