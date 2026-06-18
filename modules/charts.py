# Created: 2026-06-06
import streamlit as st
import plotly.express as px
import pandas as pd

ANOMALY_LOG_DISPLAY_ROWS = 20   # 이상 로그 테이블 표시 최대 건수


def render_kpi_cards(kpi: dict) -> None:
    """KPI 요약 카드 5개를 st.columns로 출력한다.

    Columns: 총 생산량 / 시간당 생산량 / 목표 대비 달성률 / 공정 불량률 / 이상 발생 건수
    경고 기준 초과 항목은 delta 색상으로 구분한다.
    """
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric("총 생산량", f"{kpi.get('total_production', 0)} 개")

    with col2:
        if kpi.get("production_warning"):
            st.metric(
                "시간당 생산량",
                f"{kpi.get('production_per_hour', 0)} 개/시간",
                delta="목표 미달",
                delta_color="inverse",
            )
        else:
            st.metric(
                "시간당 생산량",
                f"{kpi.get('production_per_hour', 0)} 개/시간",
                delta="목표 달성",
                delta_color="normal",
            )

    with col3:
        st.metric("목표 대비 달성률", f"{kpi.get('achievement_rate', 0)} %")

    with col4:
        if kpi.get("defect_warning"):
            st.metric(
                "공정 불량률",
                f"{kpi.get('defect_rate', 0)} %",
                delta="기준 초과",
                delta_color="inverse",
            )
        else:
            st.metric(
                "공정 불량률",
                f"{kpi.get('defect_rate', 0)} %",
                delta="정상",
                delta_color="normal",
            )

    with col5:
        st.metric("이상 발생 건수", f"{kpi.get('anomaly_count', 0)} 건")


def render_production_chart(df: pd.DataFrame) -> None:
    """시간대별 라인별 생산량 추이 라인 차트를 출력한다.

    Args:
        df: x=timestamp, y=production_qty, color=line
    """
    if df.empty:
        st.info("표시할 생산량 데이터가 없습니다.")
        return

    fig = px.line(
        df,
        x="timestamp",
        y="production_qty",
        color="line",
        title="시간대별 라인별 생산량 추이",
        labels={"timestamp": "시간", "production_qty": "생산량 (개)", "line": "라인"},
    )
    st.plotly_chart(fig, width="stretch")


def render_defect_chart(df: pd.DataFrame) -> None:
    """공정별 불량률 막대 차트를 출력한다.

    Args:
        df: process 기준으로 groupby 후 defect_rate 계산
    """
    if df.empty:
        st.info("표시할 불량률 데이터가 없습니다.")
        return

    grouped = df.groupby("process", as_index=False)[["production_qty", "defect_qty"]].sum()
    grouped["defect_rate"] = grouped.apply(
        lambda row: (row["defect_qty"] / row["production_qty"] * 100)
        if row["production_qty"] > 0
        else 0,
        axis=1,
    )

    fig = px.bar(
        grouped,
        x="process",
        y="defect_rate",
        title="공정별 불량률",
        labels={"process": "공정", "defect_rate": "불량률 (%)"},
    )
    st.plotly_chart(fig, width="stretch")


def render_anomaly_log(anomaly_df: pd.DataFrame) -> None:
    """이상 발생 로그를 테이블로 출력한다 (최근 N건).

    Args:
        anomaly_df: detect_anomaly() 반환 DataFrame
    """
    if anomaly_df.empty:
        st.info("현재까지 발생한 이상 데이터가 없습니다.")
        return

    recent = anomaly_df.sort_values("timestamp", ascending=False).head(ANOMALY_LOG_DISPLAY_ROWS)
    st.dataframe(recent, width="stretch")


def render_anomaly_chart(anomaly_df: pd.DataFrame) -> None:
    """공정별 이상 발생 건수 막대 차트를 출력한다.

    Args:
        anomaly_df: detect_anomaly() 반환 DataFrame
    """
    if anomaly_df.empty:
        st.info("현재까지 발생한 이상 데이터가 없습니다.")
        return

    grouped = anomaly_df.groupby("process", as_index=False).size()
    grouped = grouped.rename(columns={"size": "anomaly_count"})

    fig = px.bar(
        grouped,
        x="process",
        y="anomaly_count",
        title="공정별 이상 발생 건수",
        labels={"process": "공정", "anomaly_count": "이상 발생 건수 (건)"},
    )
    st.plotly_chart(fig, width="stretch")
