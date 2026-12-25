import io
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 다크 데이터 랩 차트 팔레트
BG_COLOR = "#0B0E14"
PANEL_COLOR = "#131822"
GRID_COLOR = "#1E2633"
TEXT_COLOR = "#E6EDF3"
MUTED_COLOR = "#8B949E"

BATCH_PALETTE = [
    "#10B981",  # Emerald
    "#38BDF8",  # Sky
    "#F59E0B",  # Amber
    "#A78BFA",  # Violet
    "#F43F5E",  # Rose
    "#FB923C",  # Orange
]


def _base_layout(fig: go.Figure, title: str = "", height: int = 420) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color=TEXT_COLOR), x=0.01, y=0.97) if title else None,
        paper_bgcolor=PANEL_COLOR,
        plot_bgcolor=BG_COLOR,
        font=dict(family="Inter, sans-serif", color=TEXT_COLOR, size=12),
        height=height,
        margin=dict(l=48, r=48, t=46 if title else 24, b=44),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(19, 24, 34, 0.7)",
            font=dict(size=11, color=TEXT_COLOR),
        ),
        hovermode="x unified",
    )
    return fig


def csv_text_to_timeseries_df(csv_text: str) -> pd.DataFrame:
    """시계열 CSV 문자열을 차트용 DataFrame으로 파싱합니다."""
    if not csv_text or not str(csv_text).strip():
        return pd.DataFrame()
    df = pd.read_csv(io.StringIO(str(csv_text)))
    for col in ("경과시간(초)", "BT(°C)", "AT(°C)", "순간RoR(°C/min)", "화력", "공기", "드럼"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "경과시간(초)" in df.columns:
        df["경과시간(분)"] = df["경과시간(초)"] / 60.0
    return df


def make_roast_curve_figure(
    series_map: dict,
    show_at: bool = True,
    show_ror: bool = True,
    show_burner: bool = True,
    height: int = 460,
) -> go.Figure | None:
    """
    1개 배치 상세 커브(BT/AT/RoR/화력 + TP/1차 마커) 또는
    여러 배치 겹쳐 보기(Overlay) Plotly 차트를 생성합니다.
    """
    valid_items = [
        (label, df)
        for label, df in series_map.items()
        if isinstance(df, pd.DataFrame) and not df.empty and "경과시간(분)" in df.columns and "BT(°C)" in df.columns
    ]
    if not valid_items:
        return None

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    is_single = len(valid_items) == 1

    if is_single:
        label, df = valid_items[0]
        x = df["경과시간(분)"]
        t_str = df["시간(MM:SS)"] if "시간(MM:SS)" in df.columns else x.round(2)

        # BT
        fig.add_trace(
            go.Scatter(
                x=x,
                y=df["BT(°C)"],
                name="BT (°C)",
                mode="lines",
                line=dict(color="#10B981", width=2.6),
                customdata=t_str,
                hovertemplate="BT: %{y:.1f}°C (%{customdata})<extra></extra>",
            ),
            secondary_y=False,
        )

        # AT
        if show_at and "AT(°C)" in df.columns and df["AT(°C)"].notna().any():
            fig.add_trace(
                go.Scatter(
                    x=x,
                    y=df["AT(°C)"],
                    name="AT (°C)",
                    mode="lines",
                    line=dict(color="#38BDF8", width=1.8, dash="dot"),
                    hovertemplate="AT: %{y:.1f}°C<extra></extra>",
                ),
                secondary_y=False,
            )

        # RoR
        if show_ror and "순간RoR(°C/min)" in df.columns and df["순간RoR(°C/min)"].notna().any():
            ror_clean = df["순간RoR(°C/min)"].clip(lower=-5, upper=35)
            fig.add_trace(
                go.Scatter(
                    x=x,
                    y=ror_clean,
                    name="RoR (°C/min)",
                    mode="lines",
                    line=dict(color="#F59E0B", width=1.9),
                    hovertemplate="RoR: %{y:.1f} °C/min<extra></extra>",
                ),
                secondary_y=True,
            )

        # 화력
        if show_burner and "화력" in df.columns and df["화력"].notna().any():
            # 보조축(0~35 범위)과 겹치지 않도록 0~100 화력을 /4 스케일로 표시하되 hover에는 원본 화력 표시
            burner_raw = df["화력"]
            fig.add_trace(
                go.Scatter(
                    x=x,
                    y=burner_raw / 4.0,
                    name="화력 (원본값 호버)",
                    mode="lines",
                    line=dict(color="rgba(244, 63, 94, 0.7)", width=1.5, shape="hv", dash="dash"),
                    customdata=burner_raw,
                    hovertemplate="화력: %{customdata:.0f}<extra></extra>",
                ),
                secondary_y=True,
            )

        # TP / 1차 크랙 수직선 마커
        bt_early = df[df["경과시간(분)"] <= 4.0]["BT(°C)"]
        if not bt_early.empty and bt_early.notna().any():
            tp_idx = bt_early.idxmin()
            tp_x = df.loc[tp_idx, "경과시간(분)"]
            tp_bt = df.loc[tp_idx, "BT(°C)"]
            fig.add_vline(x=tp_x, line_width=1, line_dash="dot", line_color="#64748B")
            fig.add_annotation(
                x=tp_x, y=tp_bt, text=f"TP {tp_bt:.1f}°C",
                showarrow=True, arrowhead=2, ax=22, ay=24,
                font=dict(size=11, color="#CBD5E1"),
                bgcolor="#1C2431", bordercolor="#334155",
            )

        if "구간" in df.columns:
            dev_rows = df[df["구간"].astype(str) == "디벨롭"]
            if not dev_rows.empty:
                fc_row = dev_rows.iloc[0]
                fc_x = fc_row["경과시간(분)"]
                fc_bt = fc_row["BT(°C)"]
                fig.add_vline(x=fc_x, line_width=1.2, line_dash="dash", line_color="#F59E0B")
                fig.add_annotation(
                    x=fc_x, y=fc_bt, text=f"1차 {fc_bt:.1f}°C",
                    showarrow=True, arrowhead=2, ax=-34, ay=-28,
                    font=dict(size=11, color="#FCD34D"),
                    bgcolor="#1C2431", bordercolor="#F59E0B",
                )

        title = f"로스팅 프로파일 · {label}"
    else:
        for idx, (label, df) in enumerate(valid_items):
            color = BATCH_PALETTE[idx % len(BATCH_PALETTE)]
            x = df["경과시간(분)"]
            t_str = df["시간(MM:SS)"] if "시간(MM:SS)" in df.columns else x.round(2)

            fig.add_trace(
                go.Scatter(
                    x=x,
                    y=df["BT(°C)"],
                    name=f"{label} (BT)",
                    mode="lines",
                    line=dict(color=color, width=2.4),
                    customdata=t_str,
                    hovertemplate=f"{label} BT: %{{y:.1f}}°C (%{{customdata}})<extra></extra>",
                ),
                secondary_y=False,
            )

            if show_ror and "순간RoR(°C/min)" in df.columns and df["순간RoR(°C/min)"].notna().any():
                ror_clean = df["순간RoR(°C/min)"].clip(lower=-5, upper=35)
                fig.add_trace(
                    go.Scatter(
                        x=x,
                        y=ror_clean,
                        name=f"{label} (RoR)",
                        mode="lines",
                        line=dict(color=color, width=1.4, dash="dot"),
                        opacity=0.8,
                        hovertemplate=f"{label} RoR: %{{y:.1f}}<extra></extra>",
                    ),
                    secondary_y=True,
                )
        title = f"배치 로스팅 커브 비교 ({len(valid_items)}개 배치)"

    _base_layout(fig, title=title, height=height)
    fig.update_xaxes(
        title_text="경과 시간 (분)",
        gridcolor=GRID_COLOR,
        zerolinecolor=GRID_COLOR,
        tickfont=dict(color=MUTED_COLOR),
    )
    fig.update_yaxes(
        title_text="온도 (°C)",
        gridcolor=GRID_COLOR,
        zerolinecolor=GRID_COLOR,
        tickfont=dict(color=MUTED_COLOR),
        secondary_y=False,
    )
    fig.update_yaxes(
        title_text="RoR (°C/min)",
        showgrid=False,
        zerolinecolor=GRID_COLOR,
        range=[0, 30],
        tickfont=dict(color="#F59E0B"),
        secondary_y=True,
    )
    return fig


def make_tasting_radar_figure(df: pd.DataFrame, height: int = 360) -> go.Figure | None:
    """원두별 평균 관능 점수(산미/단맛/바디/후미) 레이더 차트"""
    metrics = ["산미", "단맛", "바디", "후미"]
    if df is None or df.empty or "원두" not in df.columns:
        return None
    if not all(m in df.columns for m in metrics):
        return None

    work = df.copy()
    for m in metrics:
        work[m] = pd.to_numeric(work[m], errors="coerce")
    work = work.dropna(subset=metrics, how="all")
    if work.empty:
        return None

    # 평가 건수 상위 6개 원두까지만 표시해 시인성 유지
    top_beans = work["원두"].astype(str).value_counts().head(6).index.tolist()
    grouped = work[work["원두"].astype(str).isin(top_beans)].groupby("원두")[metrics].mean()

    fig = go.Figure()
    theta = metrics + [metrics[0]]
    for idx, (bean, row) in enumerate(grouped.iterrows()):
        color = BATCH_PALETTE[idx % len(BATCH_PALETTE)]
        vals = [float(row[m]) if pd.notna(row[m]) else 0.0 for m in metrics]
        vals.append(vals[0])
        fig.add_trace(
            go.Scatterpolar(
                r=vals,
                theta=theta,
                fill="toself",
                name=str(bean),
                line=dict(color=color, width=2.2),
                opacity=0.72,
            )
        )

    fig.update_layout(
        title=dict(text="원두별 관능 밸런스 평균", font=dict(size=14, color=TEXT_COLOR), x=0.02, y=0.97),
        paper_bgcolor=PANEL_COLOR,
        plot_bgcolor=PANEL_COLOR,
        font=dict(family="Inter, sans-serif", color=TEXT_COLOR, size=12),
        height=height,
        margin=dict(l=40, r=40, t=54, b=30),
        polar=dict(
            bgcolor=BG_COLOR,
            radialaxis=dict(
                visible=True,
                range=[0, 10],
                gridcolor=GRID_COLOR,
                linecolor=GRID_COLOR,
                tickfont=dict(size=10, color=MUTED_COLOR),
            ),
            angularaxis=dict(
                gridcolor=GRID_COLOR,
                linecolor=GRID_COLOR,
                tickfont=dict(size=12, color=TEXT_COLOR),
            ),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.15,
            xanchor="center",
            x=0.5,
            font=dict(size=11, color=TEXT_COLOR),
        ),
    )
    return fig


def make_degas_trend_figure(df: pd.DataFrame, height: int = 360) -> go.Figure | None:
    """디개싱 일수별 팀 평균 점수 추이 꺾은선 차트"""
    if df is None or df.empty:
        return None
    if not {"원두", "디개싱일수", "평균점수"}.issubset(df.columns):
        return None

    work = df.copy()
    work["디개싱_num"] = pd.to_numeric(work["디개싱일수"], errors="coerce")
    work["평균_num"] = pd.to_numeric(work["평균점수"], errors="coerce")
    work = work.dropna(subset=["디개싱_num", "평균_num"])
    if work.empty:
        return None

    top_beans = work["원두"].astype(str).value_counts().head(6).index.tolist()
    work = work[work["원두"].astype(str).isin(top_beans)]

    agg = (
        work.groupby(["원두", "디개싱_num"])
        .agg(평균점수=("평균_num", "mean"), 건수=("평균_num", "count"))
        .reset_index()
        .sort_values("디개싱_num")
    )

    fig = go.Figure()
    for idx, bean in enumerate(top_beans):
        sub = agg[agg["원두"].astype(str) == bean]
        if sub.empty:
            continue
        color = BATCH_PALETTE[idx % len(BATCH_PALETTE)]
        fig.add_trace(
            go.Scatter(
                x=sub["디개싱_num"],
                y=sub["평균점수"].round(2),
                mode="lines+markers",
                name=bean,
                line=dict(color=color, width=2.2),
                marker=dict(size=7),
                customdata=sub["건수"],
                hovertemplate=f"{bean} · %{{x:.0f}}일차: %{{y:.2f}}점 (%{{customdata}}건)<extra></extra>",
            )
        )

    _base_layout(fig, title="디개싱 일수별 평균 스코어 추이", height=height)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title_text="디개싱 일수 (일차)", gridcolor=GRID_COLOR, zerolinecolor=GRID_COLOR, dtick=1)
    fig.update_yaxes(title_text="평균 점수", gridcolor=GRID_COLOR, zerolinecolor=GRID_COLOR, range=[4, 10])
    return fig


def make_roast_vs_score_figure(
    df_tasting: pd.DataFrame,
    df_roasts: pd.DataFrame,
    x_metric: str = "DTR(%)",
    height: int = 360,
) -> go.Figure | None:
    """로스팅 지표(DTR / 배출 BT / 평균 RoR) vs 팀 평점 산점도"""
    if df_tasting is None or df_tasting.empty or df_roasts is None or df_roasts.empty:
        return None
    if not {"원두", "로스팅날짜", "평균점수"}.issubset(df_tasting.columns):
        return None
    if not {"원두", "날짜", x_metric}.issubset(df_roasts.columns):
        return None

    t = df_tasting.copy()
    t["평균_num"] = pd.to_numeric(t["평균점수"], errors="coerce")
    t = t.dropna(subset=["평균_num"])
    if t.empty:
        return None

    t["_key"] = t["원두"].astype(str).str.strip() + "|" + t["로스팅날짜"].astype(str).str.strip()
    t_agg = t.groupby("_key").agg(팀평점=("평균_num", "mean"), 평가수=("평균_num", "count")).reset_index()

    r = df_roasts.copy()
    r["_key"] = r["원두"].astype(str).str.strip() + "|" + r["날짜"].astype(str).str.strip()
    r["_x"] = pd.to_numeric(r[x_metric], errors="coerce")
    r = r.dropna(subset=["_x"])

    merged = r.merge(t_agg, on="_key", how="inner")
    if merged.empty:
        return None

    fig = go.Figure()
    for idx, bean in enumerate(sorted(merged["원두"].astype(str).unique().tolist())):
        sub = merged[merged["원두"].astype(str) == bean]
        color = BATCH_PALETTE[idx % len(BATCH_PALETTE)]
        fig.add_trace(
            go.Scatter(
                x=sub["_x"],
                y=sub["팀평점"].round(2),
                mode="markers",
                name=bean,
                marker=dict(size=10, color=color, line=dict(width=1, color="#0B0E14")),
                customdata=sub[["날짜", "평가수"]].values,
                hovertemplate=(
                    f"{bean} (%{{customdata[0]}})<br>"
                    f"{x_metric}: %{{x:.1f}}<br>"
                    f"팀평점: %{{y:.2f}} (%{{customdata[1]}}건)<extra></extra>"
                ),
            )
        )

    _base_layout(fig, title=f"로스팅 지표({x_metric}) vs 팀 평점", height=height)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title_text=x_metric, gridcolor=GRID_COLOR, zerolinecolor=GRID_COLOR)
    fig.update_yaxes(title_text="팀 평균 점수", gridcolor=GRID_COLOR, zerolinecolor=GRID_COLOR, range=[4, 10])
    return fig
