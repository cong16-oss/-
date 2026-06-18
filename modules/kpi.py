# Created: 2026-06-06
import pandas as pd

TARGET_PRODUCTION_PER_HOUR = 1430   # 기준 시간당 생산량 (개)
TARGET_DEFECT_RATE = 0.9            # 기준 공정 불량률 (%)


REQUIRED_COLUMNS = [
    "production_qty", "operation_time_hr", "planned_qty", "defect_qty",
    "measured_value", "min_limit", "max_limit",
]

EMPTY_KPI = {
    "total_production": 0,
    "production_per_hour": 0.0,
    "achievement_rate": 0.0,
    "defect_rate": 0.0,
    "anomaly_count": 0,
    "anomaly_rate": 0.0,
    "production_warning": False,
    "defect_warning": False,
}


def calculate_kpi(df: pd.DataFrame) -> dict:
    """누적 데이터로 주요 KPI를 계산해 딕셔너리로 반환한다.

    Args:
        df: data_generator가 누적한 DataFrame

    Returns:
        {
            "total_production": int,
            "production_per_hour": float,   # 생산수량 ÷ 가동시간
            "achievement_rate": float,       # 실제/계획 × 100
            "defect_rate": float,            # 불량수량/생산수량 × 100
            "anomaly_count": int,
            "anomaly_rate": float,           # 이상건수/전체검사건수 × 100
            "production_warning": bool,      # production_per_hour < TARGET
            "defect_warning": bool,          # defect_rate > TARGET
        }
    """
    if df.empty:
        return dict(EMPTY_KPI)

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"필수 컬럼이 누락되었습니다: {missing_columns}")

    total_production = df["production_qty"].sum()
    total_operation_time = df["operation_time_hr"].sum()
    total_planned = df["planned_qty"].sum()
    total_defect = df["defect_qty"].sum()

    production_per_hour = (
        total_production / total_operation_time if total_operation_time > 0 else 0.0
    )
    achievement_rate = (
        total_production / total_planned * 100 if total_planned > 0 else 0.0
    )
    defect_rate = (
        total_defect / total_production * 100 if total_production > 0 else 0.0
    )

    is_anomaly = (df["measured_value"] < df["min_limit"]) | (df["measured_value"] > df["max_limit"])
    anomaly_count = int(is_anomaly.fillna(False).sum())
    total_inspections = len(df)
    anomaly_rate = (
        anomaly_count / total_inspections * 100 if total_inspections > 0 else 0.0
    )

    return {
        "total_production": int(total_production),
        "production_per_hour": round(float(production_per_hour), 2),
        "achievement_rate": round(float(achievement_rate), 2),
        "defect_rate": round(float(defect_rate), 2),
        "anomaly_count": anomaly_count,
        "anomaly_rate": round(float(anomaly_rate), 2),
        "production_warning": bool(production_per_hour < TARGET_PRODUCTION_PER_HOUR),
        "defect_warning": bool(defect_rate > TARGET_DEFECT_RATE),
    }
