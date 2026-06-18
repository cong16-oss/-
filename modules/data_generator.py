# Created: 2026-06-06
import random
import pandas as pd
from datetime import datetime

LINES = ["1라인", "2라인", "3라인"]
PROCESSES = ["CC", "CP", "MAIN", "ATC", "검사포장"]
INSPECTION_ITEMS = {
    "welding_width": {"min": 4.5, "max": 5.5},
    "height":        {"min": 10.0, "max": 12.0},
    "pressure":      {"min": 0.8,  "max": 1.2},
}
EQUIPMENT_STATUS = ["RUN", "STOP", "ALARM"]

ANOMALY_PROBABILITY = 0.1   # 이상값 발생 확률
PLANNED_QTY = 1500


TARGET_PRODUCTION_PER_HOUR = 1430  # 시간당 목표 생산량 (개)
DEFECT_PROBABILITY = 0.009         # 생산 발생 시 불량 발생 확률 (TARGET_DEFECT_RATE 0.9%)


def generate_realtime_data() -> pd.DataFrame:
    """1초마다 생산·검사 데이터 1건을 담은 DataFrame을 반환한다.

    Returns:
        columns: timestamp, line, process, planned_qty, production_qty,
                 defect_qty, operation_time_hr, inspection_item,
                 measured_value, min_limit, max_limit, equipment_status
    """
    operation_time_hr = 1 / 3600

    line = random.choice(LINES)
    process = random.choice(PROCESSES)

    planned_qty = PLANNED_QTY * operation_time_hr

    # 시간당 약 TARGET_PRODUCTION_PER_HOUR개가 되도록 1초당 0 또는 1 생산
    production_probability = min(max(TARGET_PRODUCTION_PER_HOUR / 3600, 0.0), 1.0)
    production_qty = 1 if random.random() < production_probability else 0

    # 생산이 발생한 경우에만 낮은 확률로 불량 발생
    if production_qty > 0 and random.random() < DEFECT_PROBABILITY:
        defect_qty = 1
    else:
        defect_qty = 0

    inspection_item = random.choice(list(INSPECTION_ITEMS.keys()))
    limits = INSPECTION_ITEMS.get(inspection_item, {"min": 0.0, "max": 1.0})
    min_limit = limits["min"]
    max_limit = limits["max"]

    if random.random() < ANOMALY_PROBABILITY:
        # 약 10% 확률로 MinMax 범위를 벗어난 값 생성
        margin = (max_limit - min_limit) * 0.2 or 0.1
        if random.random() < 0.5:
            measured_value = min_limit - random.uniform(0.01, margin)
        else:
            measured_value = max_limit + random.uniform(0.01, margin)
    else:
        # 약 90% 확률로 MinMax 범위 내에서 정상값 생성
        measured_value = random.uniform(min_limit, max_limit)

    equipment_status = random.choice(EQUIPMENT_STATUS)

    data = {
        "timestamp": datetime.now(),
        "line": line,
        "process": process,
        "planned_qty": planned_qty,
        "production_qty": production_qty,
        "defect_qty": defect_qty,
        "operation_time_hr": operation_time_hr,
        "inspection_item": inspection_item,
        "measured_value": measured_value,
        "min_limit": min_limit,
        "max_limit": max_limit,
        "equipment_status": equipment_status,
    }

    columns = [
        "timestamp", "line", "process", "planned_qty", "production_qty",
        "defect_qty", "operation_time_hr", "inspection_item",
        "measured_value", "min_limit", "max_limit", "equipment_status",
    ]

    return pd.DataFrame([data], columns=columns)
