# Created: 2026-06-06
import streamlit as st
import pandas as pd
from streamlit_autorefresh import st_autorefresh

from modules.data_generator import generate_realtime_data
from modules.kpi import calculate_kpi
from modules.anomaly import detect_anomaly
from modules.charts import (
    render_kpi_cards,
    render_production_chart,
    render_defect_chart,
    render_anomaly_log,
    render_anomaly_chart,
)


MAX_ROWS = 3600  # 누적 데이터 최대 보관 행 수


def main() -> None:
    """대시보드 진입점: 페이지 설정, 데이터 누적, KPI/이상 계산, 화면 렌더링."""
    st.set_page_config(page_title="Cap Ass'y 조립라인 모니터링 대시보드", layout="wide")
    st.title("Cap Ass'y 조립라인 생산성 및 공정 이상 모니터링 대시보드")

    if "data" not in st.session_state:
        st.session_state["data"] = pd.DataFrame()
    if "running" not in st.session_state:
        st.session_state["running"] = True

    with st.sidebar:
        st.header("제어판")

        if st.session_state["running"]:
            if st.button("실시간 데이터 생성 중지"):
                st.session_state["running"] = False
        else:
            if st.button("실시간 데이터 생성 시작"):
                st.session_state["running"] = True

        if st.button("누적 데이터 초기화"):
            st.session_state["data"] = pd.DataFrame()

        st.caption(f"누적 데이터: {len(st.session_state['data'])} 행")
        st.caption(f"상태: {'실행 중' if st.session_state['running'] else '중지됨'}")

    st_autorefresh(interval=1000, key="autorefresh")

    if st.session_state["running"]:
        try:
            new_row = generate_realtime_data()
            st.session_state["data"] = pd.concat(
                [st.session_state["data"], new_row], ignore_index=True
            )
            if len(st.session_state["data"]) > MAX_ROWS:
                st.session_state["data"] = st.session_state["data"].tail(MAX_ROWS).reset_index(drop=True)
        except Exception as e:
            st.error(f"데이터 생성 중 오류가 발생했습니다: {e}")

    df = st.session_state["data"]

    if df.empty:
        st.info("데이터가 아직 없습니다. 잠시 후 자동으로 표시됩니다.")
        return

    try:
        kpi = calculate_kpi(df)
        render_kpi_cards(kpi)
    except Exception as e:
        st.error(f"KPI 계산 중 오류가 발생했습니다: {e}")

    render_production_chart(df)
    render_defect_chart(df)

    try:
        anomaly_df = detect_anomaly(df)
    except Exception as e:
        st.error(f"이상 탐지 중 오류가 발생했습니다: {e}")
        anomaly_df = pd.DataFrame()

    render_anomaly_log(anomaly_df)
    render_anomaly_chart(anomaly_df)


if __name__ == "__main__":
    main()
