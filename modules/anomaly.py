# Created: 2026-06-06
import pandas as pd

ANOMALY_TYPES = {
    "low":    "하한 미달",   # measured_value < min_limit
    "high":   "상한 초과",   # measured_value > max_limit
    "normal": "정상",
}

REQUIRED_COLUMNS = [
    "timestamp", "line", "process", "inspection_item",
    "measured_value", "min_limit", "max_limit",
]

ANOMALY_LOG_COLUMNS = REQUIRED_COLUMNS + ["anomaly_type"]


def _classify_row(row: pd.Series) -> str | None:
    """단일 행의 이상 유형을 반환한다 (ANOMALY_TYPES 값 중 하나).

    measured_value, min_limit, max_limit 중 결측값이 있으면
    판정할 수 없으므로 None을 반환한다.
    """
    measured_value = row["measured_value"]
    min_limit = row["min_limit"]
    max_limit = row["max_limit"]

    if pd.isna(measured_value) or pd.isna(min_limit) or pd.isna(max_limit):
        return None

    if measured_value < min_limit:
        return ANOMALY_TYPES["low"]
    if measured_value > max_limit:
        return ANOMALY_TYPES["high"]
    return ANOMALY_TYPES["normal"]


def detect_anomaly(df: pd.DataFrame) -> pd.DataFrame:
    """MinMax 기준으로 이상 행을 탐지해 반환한다.

    Args:
        df: data_generator가 누적한 DataFrame

    Returns:
        이상 행만 포함한 DataFrame.
        columns: timestamp, line, process, inspection_item,
                 measured_value, min_limit, max_limit, anomaly_type
    """
    if df.empty:
        return pd.DataFrame(columns=ANOMALY_LOG_COLUMNS)

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"필수 컬럼이 누락되었습니다: {missing_columns}")

    result = df.copy()
    result["anomaly_type"] = result.apply(_classify_row, axis=1)

    # 결측값으로 판정 불가(None)인 행은 제외하고, 이상 행만 남긴다.
    is_anomaly = result["anomaly_type"].isin([ANOMALY_TYPES["low"], ANOMALY_TYPES["high"]])
    result = result.loc[is_anomaly, ANOMALY_LOG_COLUMNS]

    return result.reset_index(drop=True)
