# Created: 2026-06-13
"""Cap Ass'y 조립라인 대시보드 MVP 평가 스크립트.

실제 프로젝트 모듈(modules.data_generator, modules.kpi, modules.anomaly)을
그대로 import하여 사용한다. KPI 계산식과 이상 탐지 로직은 별도로
재구현하거나 복사하지 않는다.

1초 단위 검사 데이터를 NUM_ROWS(=600)건 생성하여 10분 운영을
시뮬레이션하고, 결과를 docs/ 폴더에 csv/json/markdown 형식으로 출력한다.

실행:
    python scripts/evaluate_project.py
"""

from __future__ import annotations

import csv
import json
import platform
import random
import sys
from importlib import metadata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from modules.data_generator import (  # noqa: E402
    LINES,
    PROCESSES,
    INSPECTION_ITEMS,
    PLANNED_QTY,
    ANOMALY_PROBABILITY,
    generate_realtime_data,
)
from modules.kpi import (  # noqa: E402
    calculate_kpi,
    EMPTY_KPI,
    TARGET_PRODUCTION_PER_HOUR,
    TARGET_DEFECT_RATE,
)
from modules.anomaly import detect_anomaly, ANOMALY_TYPES  # noqa: E402

SEED = 42
NUM_ROWS = 600  # 1초 단위 600건 = 10분(600초) 운영 시뮬레이션
DOCS_DIR = ROOT / "docs"


def round2(value) -> float:
    return round(float(value), 2)


def generate_dataset(seed: int, n: int) -> pd.DataFrame:
    """generate_realtime_data()를 n회 호출해 1개의 DataFrame으로 누적한다."""
    random.seed(seed)
    rows = [generate_realtime_data() for _ in range(n)]
    return pd.concat(rows, ignore_index=True)


# ---------------------------------------------------------------------------
# 1. 실제 결과 측정 (summarize)
# ---------------------------------------------------------------------------

def summarize(df: pd.DataFrame) -> dict:
    kpi = calculate_kpi(df)
    anomaly_df = detect_anomaly(df)

    anomaly_type_counts = anomaly_df["anomaly_type"].value_counts()
    low_count = int(anomaly_type_counts.get(ANOMALY_TYPES["low"], 0))
    high_count = int(anomaly_type_counts.get(ANOMALY_TYPES["high"], 0))

    line_production: dict[str, int] = {}
    line_per_hour: dict[str, float] = {}
    line_defect_rate: dict[str, float] = {}
    line_anomaly_count: dict[str, int] = {}
    for line in LINES:
        sub = df[df["line"] == line]
        sub_kpi = calculate_kpi(sub)
        line_production[line] = int(sub["production_qty"].sum())
        line_per_hour[line] = sub_kpi["production_per_hour"]
        line_defect_rate[line] = sub_kpi["defect_rate"]
        line_anomaly_count[line] = int((anomaly_df["line"] == line).sum())

    process_defect_rate: dict[str, float] = {}
    process_anomaly_count: dict[str, int] = {}
    for process in PROCESSES:
        sub = df[df["process"] == process]
        sub_kpi = calculate_kpi(sub)
        process_defect_rate[process] = sub_kpi["defect_rate"]
        process_anomaly_count[process] = int((anomaly_df["process"] == process).sum())

    total_inspections = len(df)
    normal_count = total_inspections - kpi["anomaly_count"]

    return {
        "simulation": {
            "seed": SEED,
            "simulation_seconds": NUM_ROWS,
            "simulation_minutes": round2(NUM_ROWS / 60),
            "total_rows": int(len(df)),
        },
        "production": {
            "total_planned_qty": round2(df["planned_qty"].sum()),
            "total_production": kpi["total_production"],
            "production_per_hour": kpi["production_per_hour"],
            "achievement_rate": kpi["achievement_rate"],
            "total_defect_qty": int(df["defect_qty"].sum()),
            "defect_rate": kpi["defect_rate"],
            "production_warning": kpi["production_warning"],
            "defect_warning": kpi["defect_warning"],
        },
        "inspection": {
            "total_inspections": total_inspections,
            "normal_count": normal_count,
            "anomaly_count": kpi["anomaly_count"],
            "anomaly_rate": kpi["anomaly_rate"],
            "low_count": low_count,
            "high_count": high_count,
        },
        "by_line": {
            "production_qty": line_production,
            "production_per_hour": line_per_hour,
            "defect_rate": line_defect_rate,
            "anomaly_count": line_anomaly_count,
        },
        "by_process": {
            "defect_rate": process_defect_rate,
            "anomaly_count": process_anomaly_count,
        },
    }


# ---------------------------------------------------------------------------
# 2. 기능 및 경계 사례 검증 (run_tests)
# ---------------------------------------------------------------------------

def run_tests(df: pd.DataFrame, kpi: dict, anomaly_df: pd.DataFrame) -> list[dict]:
    results: list[dict] = []

    def add(name: str, expected: str, actual: str, passed: bool):
        results.append({
            "name": name,
            "expected": expected,
            "actual": actual,
            "passed": bool(passed),
        })

    # 1. 필요한 데이터 컬럼이 모두 생성되는가
    expected_cols = [
        "timestamp", "line", "process", "planned_qty", "production_qty",
        "defect_qty", "operation_time_hr", "inspection_item",
        "measured_value", "min_limit", "max_limit", "equipment_status",
    ]
    actual_cols = list(df.columns)
    add(
        "필요한 데이터 컬럼이 모두 생성되는가",
        f"{expected_cols}",
        f"{actual_cols}",
        actual_cols == expected_cols,
    )

    # 2. production_qty가 유효한 범위인가 (0 또는 1)
    unique_prod = sorted(df["production_qty"].unique().tolist())
    add(
        "production_qty가 유효한 범위(0 또는 1)인가",
        "[0, 1]의 부분집합",
        f"{unique_prod}",
        set(unique_prod).issubset({0, 1}),
    )

    # 3. defect_qty가 production_qty보다 크지 않은가
    defect_ok = bool((df["defect_qty"] <= df["production_qty"]).all())
    add(
        "defect_qty가 production_qty보다 크지 않은가",
        "전 행에서 defect_qty <= production_qty",
        f"위반 행 수: {int((df['defect_qty'] > df['production_qty']).sum())}",
        defect_ok,
    )

    # 4. 빈 DataFrame에서 오류가 발생하지 않는가
    empty_df = pd.DataFrame(columns=df.columns)
    try:
        empty_kpi = calculate_kpi(empty_df)
        empty_anomaly = detect_anomaly(empty_df)
        empty_passed = (empty_kpi == EMPTY_KPI) and empty_anomaly.empty
        empty_actual = f"calculate_kpi={empty_kpi}, detect_anomaly.empty={empty_anomaly.empty}"
    except Exception as exc:  # pragma: no cover - 평가 스크립트 자체 보호용
        empty_passed = False
        empty_actual = f"예외 발생: {exc!r}"
    add(
        "빈 DataFrame에서 오류가 발생하지 않는가",
        f"calculate_kpi==EMPTY_KPI({EMPTY_KPI}), detect_anomaly가 빈 DataFrame 반환",
        empty_actual,
        empty_passed,
    )

    # 5. 생산량이 0일 때 불량률 계산 오류가 없는가
    zero_prod_df = df.copy()
    zero_prod_df["production_qty"] = 0
    zero_prod_df["defect_qty"] = 0
    try:
        zero_prod_kpi = calculate_kpi(zero_prod_df)
        zero_prod_passed = zero_prod_kpi["defect_rate"] == 0.0
        zero_prod_actual = f"defect_rate={zero_prod_kpi['defect_rate']}"
    except Exception as exc:
        zero_prod_passed = False
        zero_prod_actual = f"예외 발생: {exc!r}"
    add(
        "생산량이 0일 때 불량률 계산 오류가 없는가",
        "defect_rate == 0.0 (ZeroDivisionError 없음)",
        zero_prod_actual,
        zero_prod_passed,
    )

    # 6. 계획 생산량이 0일 때 달성률 계산 오류가 없는가
    zero_plan_df = df.copy()
    zero_plan_df["planned_qty"] = 0
    try:
        zero_plan_kpi = calculate_kpi(zero_plan_df)
        zero_plan_passed = zero_plan_kpi["achievement_rate"] == 0.0
        zero_plan_actual = f"achievement_rate={zero_plan_kpi['achievement_rate']}"
    except Exception as exc:
        zero_plan_passed = False
        zero_plan_actual = f"예외 발생: {exc!r}"
    add(
        "계획 생산량이 0일 때 달성률 계산 오류가 없는가",
        "achievement_rate == 0.0 (ZeroDivisionError 없음)",
        zero_plan_actual,
        zero_plan_passed,
    )

    # 7~10. MinMax 경계값 / 범위 이탈 판정
    boundary_df = pd.DataFrame({
        "timestamp": pd.date_range("2026-01-01", periods=4, freq="s"),
        "line": ["1라인"] * 4,
        "process": ["CC"] * 4,
        "inspection_item": ["pressure"] * 4,
        "measured_value": [0.8, 1.2, 0.79, 1.21],  # ==min, ==max, <min, >max
        "min_limit": [0.8] * 4,
        "max_limit": [1.2] * 4,
    })
    boundary_anomaly = detect_anomaly(boundary_df)

    min_boundary_flagged = (boundary_anomaly["measured_value"] == 0.8).any()
    add(
        "measured_value == min_limit이면 정상인가",
        "이상 목록에 포함되지 않음 (정상)",
        "이상 목록에 포함됨" if min_boundary_flagged else "이상 목록에 포함되지 않음",
        not min_boundary_flagged,
    )

    max_boundary_flagged = (boundary_anomaly["measured_value"] == 1.2).any()
    add(
        "measured_value == max_limit이면 정상인가",
        "이상 목록에 포함되지 않음 (정상)",
        "이상 목록에 포함됨" if max_boundary_flagged else "이상 목록에 포함되지 않음",
        not max_boundary_flagged,
    )

    low_idx_check = boundary_anomaly[boundary_anomaly["measured_value"] == 0.79]
    add(
        "measured_value < min_limit이면 '하한 미달'인가",
        f"anomaly_type == '{ANOMALY_TYPES['low']}'",
        f"{low_idx_check['anomaly_type'].tolist()}",
        (not low_idx_check.empty) and (low_idx_check["anomaly_type"] == ANOMALY_TYPES["low"]).all(),
    )

    high_idx_check = boundary_anomaly[boundary_anomaly["measured_value"] == 1.21]
    add(
        "measured_value > max_limit이면 '상한 초과'인가",
        f"anomaly_type == '{ANOMALY_TYPES['high']}'",
        f"{high_idx_check['anomaly_type'].tolist()}",
        (not high_idx_check.empty) and (high_idx_check["anomaly_type"] == ANOMALY_TYPES["high"]).all(),
    )

    # 11. 결측값이 포함된 경우 안전하게 처리되는가
    nan_df = pd.concat([
        boundary_df,
        pd.DataFrame({
            "timestamp": [pd.Timestamp("2026-01-01") + pd.Timedelta(seconds=4)],
            "line": ["1라인"],
            "process": ["CC"],
            "inspection_item": ["pressure"],
            "measured_value": [float("nan")],
            "min_limit": [0.8],
            "max_limit": [1.2],
        }),
    ], ignore_index=True)
    nan_anomaly = detect_anomaly(nan_df)

    nan_kpi_df = pd.DataFrame({
        "production_qty": [1, 1],
        "operation_time_hr": [1 / 3600] * 2,
        "planned_qty": [PLANNED_QTY / 3600] * 2,
        "defect_qty": [0, 0],
        "measured_value": [1.0, float("nan")],
        "min_limit": [0.8, 0.8],
        "max_limit": [1.2, 1.2],
    })
    try:
        nan_kpi = calculate_kpi(nan_kpi_df)
        nan_passed = (
            len(nan_anomaly) == 2
            and not nan_anomaly["measured_value"].isna().any()
            and nan_kpi["anomaly_count"] == 0
        )
        nan_actual = (
            f"detect_anomaly 결과 행수={len(nan_anomaly)}(NaN행 제외), "
            f"calculate_kpi anomaly_count={nan_kpi['anomaly_count']}"
        )
    except Exception as exc:
        nan_passed = False
        nan_actual = f"예외 발생: {exc!r}"
    add(
        "결측값(measured_value=NaN)이 포함된 경우 안전하게 처리되는가",
        "detect_anomaly는 NaN 행을 제외(2건 유지), calculate_kpi의 anomaly_count는 NaN 행을 0으로 처리",
        nan_actual,
        nan_passed,
    )

    # 12. 동일 seed에서 동일 결과가 생성되는가
    df_a = generate_dataset(SEED, 50)
    df_b = generate_dataset(SEED, 50)
    compare_cols = [c for c in df_a.columns if c != "timestamp"]
    same_seed_passed = df_a[compare_cols].equals(df_b[compare_cols])
    add(
        "동일 seed(고정값)에서 동일 결과가 생성되는가",
        "timestamp를 제외한 모든 컬럼 값이 동일",
        f"동일 여부: {same_seed_passed}",
        same_seed_passed,
    )

    # 13. 이상 로그 건수와 KPI의 이상 발생 건수가 일치하는가
    log_vs_kpi_passed = len(anomaly_df) == kpi["anomaly_count"]
    add(
        "이상 로그 건수와 KPI의 이상 발생 건수가 일치하는가",
        "len(detect_anomaly(df)) == calculate_kpi(df)['anomaly_count']",
        f"len(anomaly_df)={len(anomaly_df)}, anomaly_count={kpi['anomaly_count']}",
        log_vs_kpi_passed,
    )

    return results


# ---------------------------------------------------------------------------
# 3. 출력 파일 작성
# ---------------------------------------------------------------------------

def flatten_summary(summary: dict) -> list[tuple[str, str, object]]:
    rows: list[tuple[str, str, object]] = []
    for category, items in summary.items():
        if category in ("by_line", "by_process"):
            for metric, values in items.items():
                for key, value in values.items():
                    rows.append((category, f"{metric}.{key}", value))
        else:
            for key, value in items.items():
                rows.append((category, key, value))
    return rows


def write_csv(summary: dict, path: Path) -> None:
    rows = flatten_summary(summary)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["category", "key", "value"])
        for category, key, value in rows:
            writer.writerow([category, key, value])


def write_json(summary: dict, path: Path) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)


def write_test_results(results: list[dict], path: Path) -> None:
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    failed = total - passed

    lines = []
    lines.append("<!-- Created: 2026-06-13 -->")
    lines.append("# 테스트 결과 (scripts/evaluate_project.py)")
    lines.append("")
    lines.append(f"- 전체 테스트 수: {total}")
    lines.append(f"- 통과: {passed}")
    lines.append(f"- 실패: {failed}")
    lines.append("")
    lines.append("| # | 테스트 항목 | 기대 결과 | 실제 결과 | 결과 |")
    lines.append("|---|---|---|---|---|")
    for i, r in enumerate(results, start=1):
        status = "PASS" if r["passed"] else "FAIL"
        lines.append(f"| {i} | {r['name']} | {r['expected']} | {r['actual']} | {status} |")
    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def get_versions() -> dict:
    versions = {"python": platform.python_version()}
    for pkg in ["streamlit", "streamlit-autorefresh", "pandas", "plotly"]:
        try:
            versions[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            versions[pkg] = "미설치"
    return versions


def write_report_evidence(summary: dict, results: list[dict], versions: dict, path: Path) -> None:
    p = summary["production"]
    i = summary["inspection"]
    s = summary["simulation"]
    bl = summary["by_line"]
    bp = summary["by_process"]

    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    failed = total - passed

    line_rows = "\n".join(
        f"| {line} | {bl['production_qty'][line]} | {bl['production_per_hour'][line]:.2f} | "
        f"{bl['defect_rate'][line]:.2f} | {bl['anomaly_count'][line]} |"
        for line in LINES
    )
    process_rows = "\n".join(
        f"| {proc} | {bp['defect_rate'][proc]:.2f} | {bp['anomaly_count'][proc]} |"
        for proc in PROCESSES
    )

    lines = []
    lines.append("<!-- Created: 2026-06-13 -->")
    lines.append("# Cap Ass'y 조립라인 생산성 및 공정 이상 모니터링 대시보드 - 보고서 근거 자료")
    lines.append("")
    lines.append("이 문서는 `scripts/evaluate_project.py`를 실행하여 자동 생성되었다.")
    lines.append("모든 수치는 실제 프로젝트 모듈(`modules.data_generator`, `modules.kpi`, ")
    lines.append("`modules.anomaly`)을 그대로 호출한 결과이며, 별도로 재구현하거나 수기로 ")
    lines.append("입력한 값은 없다.")
    lines.append("")

    lines.append("## 1. 프로젝트 배경과 목표")
    lines.append("")
    lines.append(
        "이차전지 Cap Ass'y를 생산하는 3라인 조립공정에서 생산일보 수기 작성, "
        "단위공정별 실적 분석의 어려움, 공정검사 데이터의 단순 Trend 확인, "
        "이상 발생 사전 인지의 어려움이라는 현장 문제가 있다. 본 프로젝트의 목표는 "
        "실제 MES 전체 구현이 아니라, 생산·품질·공정 이상 데이터를 한 화면에서 "
        "확인할 수 있는 Streamlit 기반 MVP 대시보드를 구현하는 것이다."
    )
    lines.append("")

    lines.append("## 2. 구현 범위와 제외 범위")
    lines.append("")
    lines.append("### 구현 범위")
    lines.append("- 1초 간격 생산·검사 데이터 자동 생성 (`modules/data_generator.py`)")
    lines.append("- 생산·품질 KPI 자동 계산 (`modules/kpi.py`)")
    lines.append("- MinMax 기준 공정 이상 탐지 (`modules/anomaly.py`)")
    lines.append("- KPI 카드, 생산량/불량률/이상 차트, 이상 로그 렌더링 (`modules/charts.py`)")
    lines.append("- Streamlit 기반 화면 구성 및 1초 자동 갱신, 데이터 누적/초기화 (`app.py`)")
    lines.append("")
    lines.append("### 제외 범위")
    lines.append("- 실제 MES, PLC, SCADA, OPC-UA, MQTT 연동")
    lines.append("- Vision AI 모델 학습 및 추론")
    lines.append("- 로그인, 권한 관리, 다중 사용자 지원")
    lines.append("- 데이터베이스/파일 기반 영구 저장")
    lines.append("")

    lines.append("## 3. 시스템 데이터 흐름")
    lines.append("")
    lines.append("```")
    lines.append("generate_realtime_data() -> 1행 DataFrame")
    lines.append("        |")
    lines.append("        v (session_state에 concat하여 누적, 최대 3,600행)")
    lines.append("   누적 DataFrame")
    lines.append("        |--> calculate_kpi(df)      --> kpi dict   --> render_kpi_cards(kpi)")
    lines.append("        |--> render_production_chart(df)")
    lines.append("        |--> render_defect_chart(df)")
    lines.append("        '--> detect_anomaly(df)     --> anomaly_df --> render_anomaly_log(anomaly_df)")
    lines.append("                                                   '--> render_anomaly_chart(anomaly_df)")
    lines.append("```")
    lines.append("")

    lines.append("## 4. 파일별 역할")
    lines.append("")
    lines.append("| 파일 | 역할 |")
    lines.append("|---|---|")
    lines.append("| `app.py` | 대시보드 진입점. 페이지 설정, 1초 자동 갱신, 데이터 누적/초기화, 화면 렌더링 순서 제어 |")
    lines.append("| `modules/data_generator.py` | `generate_realtime_data()` - 1초 단위 생산·검사 데이터 1행 생성 |")
    lines.append("| `modules/kpi.py` | `calculate_kpi(df)` - 생산성/품질 KPI 계산 |")
    lines.append("| `modules/anomaly.py` | `_classify_row(row)`, `detect_anomaly(df)` - MinMax 기준 이상 판정 |")
    lines.append("| `modules/charts.py` | KPI 카드 및 차트/테이블 렌더링 함수 |")
    lines.append("| `scripts/evaluate_project.py` | 본 평가 스크립트. 시뮬레이션 실행 및 결과/테스트 산출 |")
    lines.append("")

    lines.append("## 5. 입력 데이터 컬럼")
    lines.append("")
    lines.append("| 컬럼 | 설명 |")
    lines.append("|---|---|")
    lines.append("| timestamp | 데이터 생성 시각 |")
    lines.append(f"| line | 라인 ({', '.join(LINES)} 중 무작위) |")
    lines.append(f"| process | 공정 ({', '.join(PROCESSES)} 중 무작위) |")
    lines.append("| planned_qty | 1초 기준 계획 생산량 (PLANNED_QTY × 1/3600) |")
    lines.append("| production_qty | 생산수량 (0 또는 1) |")
    lines.append("| defect_qty | 불량수량 (production_qty=1일 때만 낮은 확률로 1) |")
    lines.append("| operation_time_hr | 가동시간 (1초 = 1/3600시간) |")
    lines.append(f"| inspection_item | 검사 항목 ({', '.join(INSPECTION_ITEMS.keys())} 중 무작위) |")
    lines.append("| measured_value | 측정값 (약 90% 정상범위, 약 10% MinMax 이탈) |")
    lines.append("| min_limit / max_limit | 검사 항목의 하한/상한 기준값 |")
    lines.append("| equipment_status | 설비 상태 (RUN / STOP / ALARM 중 무작위) |")
    lines.append("")

    lines.append("## 6. KPI 계산식 (`modules/kpi.py: calculate_kpi`)")
    lines.append("")
    lines.append("- total_production = Σ production_qty")
    lines.append("- production_per_hour = Σ production_qty ÷ Σ operation_time_hr (가동시간 합이 0이면 0)")
    lines.append("- achievement_rate = Σ production_qty ÷ Σ planned_qty × 100 (계획 생산량 합이 0이면 0)")
    lines.append("- defect_rate = Σ defect_qty ÷ Σ production_qty × 100 (생산량 합이 0이면 0)")
    lines.append("- anomaly_count = (measured_value < min_limit) 또는 (measured_value > max_limit)인 행 수")
    lines.append("- anomaly_rate = anomaly_count ÷ 전체 검사 행 수 × 100 (행 수가 0이면 0)")
    lines.append(f"- production_warning = production_per_hour < {TARGET_PRODUCTION_PER_HOUR} (기준 시간당 생산량)")
    lines.append(f"- defect_warning = defect_rate > {TARGET_DEFECT_RATE} (기준 공정 불량률 %)")
    lines.append("")

    lines.append("## 7. MinMax 이상 판정 기준 (`modules/anomaly.py`)")
    lines.append("")
    lines.append(f"- measured_value < min_limit -> \"{ANOMALY_TYPES['low']}\" (이상)")
    lines.append(f"- measured_value > max_limit -> \"{ANOMALY_TYPES['high']}\" (이상)")
    lines.append(f"- min_limit <= measured_value <= max_limit (경계값 포함) -> \"{ANOMALY_TYPES['normal']}\"")
    lines.append("- measured_value, min_limit, max_limit 중 결측값이 있는 행은 판정에서 제외")
    lines.append(f"- 데이터 생성 시 이상값 발생 확률(ANOMALY_PROBABILITY) = {ANOMALY_PROBABILITY}")
    lines.append("")

    lines.append("## 8. 실행 환경")
    lines.append("")
    lines.append("| 항목 | 값 |")
    lines.append("|---|---|")
    lines.append(f"| Python | {versions['python']} |")
    lines.append(f"| streamlit | {versions['streamlit']} |")
    lines.append(f"| streamlit-autorefresh | {versions['streamlit-autorefresh']} |")
    lines.append(f"| pandas | {versions['pandas']} |")
    lines.append(f"| plotly | {versions['plotly']} |")
    lines.append(f"| 운영체제 | {platform.platform()} |")
    lines.append("")

    lines.append("## 9. 실제 측정 결과")
    lines.append("")
    lines.append(
        f"`generate_realtime_data()`를 고정 seed={s['seed']}로 {s['total_rows']}회 호출하여 "
        f"1초 단위 검사 데이터 {s['total_rows']}건(시뮬레이션 시간 {s['simulation_seconds']}초 "
        f"= {s['simulation_minutes']}분, 즉 10분 운영과 동일)을 생성한 뒤 "
        "`calculate_kpi()`와 `detect_anomaly()`를 호출한 결과이다."
    )
    lines.append("")
    lines.append("### 9.1 전체 생산/품질 KPI")
    lines.append("")
    lines.append("| 항목 | 값 |")
    lines.append("|---|---|")
    lines.append(f"| 시뮬레이션 시간 | {s['simulation_seconds']}초 ({s['simulation_minutes']}분) |")
    lines.append(f"| 생성된 전체 데이터 수 | {s['total_rows']} 건 |")
    lines.append(f"| 총 계획 생산량 | {p['total_planned_qty']:.2f} 개 |")
    lines.append(f"| 총 생산량 | {p['total_production']} 개 |")
    lines.append(f"| 시간당 생산량 | {p['production_per_hour']:.2f} 개/시간 |")
    lines.append(f"| 목표 대비 달성률 | {p['achievement_rate']:.2f} % |")
    lines.append(f"| 총 불량 수량 | {p['total_defect_qty']} 개 |")
    lines.append(f"| 공정 불량률 | {p['defect_rate']:.2f} % |")
    lines.append(f"| 시간당 생산량 경고 (목표 {TARGET_PRODUCTION_PER_HOUR}개 미달) | {p['production_warning']} |")
    lines.append(f"| 공정 불량률 경고 (목표 {TARGET_DEFECT_RATE}% 초과) | {p['defect_warning']} |")
    lines.append("")

    lines.append("### 9.2 검사/이상 발생 현황")
    lines.append("")
    lines.append("| 항목 | 값 |")
    lines.append("|---|---|")
    lines.append(f"| 전체 검사 건수 | {i['total_inspections']} 건 |")
    lines.append(f"| 정상 검사 건수 | {i['normal_count']} 건 |")
    lines.append(f"| 이상 발생 건수 | {i['anomaly_count']} 건 |")
    lines.append(f"| 이상 발생률 | {i['anomaly_rate']:.2f} % |")
    lines.append(f"| 하한 미달 건수 | {i['low_count']} 건 |")
    lines.append(f"| 상한 초과 건수 | {i['high_count']} 건 |")
    lines.append("")

    lines.append("### 9.3 라인별 결과")
    lines.append("")
    lines.append("| 라인 | 생산량(개) | 시간당 생산량(개/시간) | 불량률(%) | 이상 발생 건수 |")
    lines.append("|---|---|---|---|---|")
    lines.append(line_rows)
    lines.append("")

    lines.append("### 9.4 공정별 결과")
    lines.append("")
    lines.append("| 공정 | 불량률(%) | 이상 발생 건수 |")
    lines.append("|---|---|---|")
    lines.append(process_rows)
    lines.append("")

    lines.append("## 10. 테스트 결과")
    lines.append("")
    lines.append(f"- 전체 테스트 수: {total}")
    lines.append(f"- 통과: {passed}")
    lines.append(f"- 실패: {failed}")
    lines.append("")
    lines.append("자세한 항목별 결과는 `docs/test_results.md`를 참고한다.")
    lines.append("")

    lines.append("## 11. 구현상의 한계")
    lines.append("")
    lines.append("- 모든 데이터는 프로그램 내부에서 무작위로 생성한 합성 데이터이며, 실제 설비/검사 장비 데이터가 아니다.")
    lines.append("- 실제 MES, PLC, SCADA, OPC-UA, MQTT 등 외부 시스템과 연동되어 있지 않다.")
    lines.append("- 데이터는 메모리(session_state)에만 보관되며 영구 저장되지 않는다 (앱 재시작 시 초기화).")
    lines.append("- 누적 데이터는 최근 3,600행으로 제한되어 장기 추세 분석은 지원하지 않는다.")
    lines.append("- 로그인/권한 관리/다중 사용자 동시 접속 기능은 포함되어 있지 않다.")
    lines.append("- Vision AI 기반 검사/판정 모델은 포함되어 있지 않으며 MinMax 임계값 비교만 수행한다.")
    lines.append("")

    lines.append("## 12. 사용한 AI 도구와 사용자 검증 내용")
    lines.append("")
    lines.append("- 사용한 AI 도구: Claude Code (Sonnet 4.6)")
    lines.append("- 활용 범위: PRD와 코드 뼈대(함수 시그니처/docstring)를 기준으로 각 모듈의 "
                  "미구현(`pass`) 함수 본문을 구현하고, README 및 본 평가 스크립트를 작성함.")
    lines.append("- 사용자 검증 내용:")
    lines.append("  - 각 모듈 구현 직후 임시 데이터로 직접 실행하여 컬럼 구성, 경계값 판정, "
                  "0으로 나누기 등 예외 상황을 확인함.")
    lines.append("  - `streamlit run app.py` 실행 및 Streamlit `AppTest`를 이용한 헤드리스 구동으로 "
                  "데이터 누적, KPI 변화, 이상 로그, 사이드바 시작/중지·초기화 버튼 동작, "
                  "3,600행 제한을 확인함.")
    lines.append("  - 본 문서에 기재된 모든 수치는 `scripts/evaluate_project.py` 실행 결과를 "
                  "그대로 사용하였으며, 수기로 작성한 값은 없음.")
    lines.append("")

    lines.append("## 13. 보고서에 사용할 스크린샷 파일 목록")
    lines.append("")
    lines.append(
        "현재 실행 환경에는 브라우저 자동화 도구(예: chromium-cli, playwright)가 설치되어 있지 않아 "
        "본 평가 스크립트 실행 과정에서 화면 스크린샷을 자동으로 생성하지 못했다. "
        "`docs/screenshots/` 폴더는 생성해 두었으나 현재 비어 있으며, 보고서에 화면 캡처가 "
        "필요할 경우 `streamlit run app.py` 실행 후 브라우저에서 다음 화면을 수동으로 캡처하여 "
        "`docs/screenshots/`에 추가해야 한다."
    )
    lines.append("")
    lines.append("- `docs/screenshots/01_initial_state.png` - 초기 화면 (\"데이터가 아직 없습니다\" 안내)")
    lines.append("- `docs/screenshots/02_kpi_cards.png` - KPI 카드 5종")
    lines.append("- `docs/screenshots/03_production_chart.png` - 시간대별 라인별 생산량 차트")
    lines.append("- `docs/screenshots/04_defect_chart.png` - 공정별 불량률 차트")
    lines.append("- `docs/screenshots/05_anomaly_log.png` - 이상 발생 로그 테이블")
    lines.append("- `docs/screenshots/06_anomaly_chart.png` - 공정별 이상 발생 건수 차트")
    lines.append("")
    lines.append("(위 6개 파일은 자동 생성되지 않았으므로 현재 docs/screenshots/ 폴더에는 존재하지 않는다.)")
    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def verify_outputs(summary: dict, csv_path: Path, json_path: Path) -> None:
    """csv/json 출력 파일이 메모리 상의 summary와 일치하는지 검증한다."""
    with json_path.open("r", encoding="utf-8") as f:
        json_data = json.load(f)
    assert json_data == summary, "JSON 출력이 summary와 일치하지 않습니다."

    rows = flatten_summary(summary)
    expected = {(c, k): v for c, k, v in rows}

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        csv_rows = list(reader)

    assert len(csv_rows) == len(expected), "CSV 행 수가 summary와 일치하지 않습니다."
    for row in csv_rows:
        key = (row["category"], row["key"])
        expected_value = expected[key]
        csv_value = row["value"]
        if isinstance(expected_value, bool):
            assert csv_value in ("True", "False"), f"불일치(bool): {key}"
            assert (csv_value == "True") == expected_value, f"불일치(bool): {key}"
        elif isinstance(expected_value, int):
            assert int(csv_value) == expected_value, f"불일치(int): {key}"
        elif isinstance(expected_value, float):
            assert round(float(csv_value), 2) == round(expected_value, 2), f"불일치(float): {key}"
        else:
            assert csv_value == str(expected_value), f"불일치(str): {key}"


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "screenshots").mkdir(parents=True, exist_ok=True)

    df = generate_dataset(SEED, NUM_ROWS)
    kpi = calculate_kpi(df)
    anomaly_df = detect_anomaly(df)

    summary = summarize(df)
    results = run_tests(df, kpi, anomaly_df)
    versions = get_versions()

    csv_path = DOCS_DIR / "result_summary.csv"
    json_path = DOCS_DIR / "result_summary.json"
    test_path = DOCS_DIR / "test_results.md"
    evidence_path = DOCS_DIR / "report_evidence.md"

    write_csv(summary, csv_path)
    write_json(summary, json_path)
    write_test_results(results, test_path)
    write_report_evidence(summary, results, versions, evidence_path)

    verify_outputs(summary, csv_path, json_path)

    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    failed = total - passed

    print(f"생성된 전체 데이터 수: {summary['simulation']['total_rows']}")
    print(f"총 생산량: {summary['production']['total_production']}")
    print(f"시간당 생산량: {summary['production']['production_per_hour']}")
    print(f"목표 대비 달성률: {summary['production']['achievement_rate']}")
    print(f"공정 불량률: {summary['production']['defect_rate']}")
    print(f"이상 발생 건수: {summary['inspection']['anomaly_count']}")
    print(f"이상 발생률: {summary['inspection']['anomaly_rate']}")
    print()
    print(f"전체 테스트 수: {total}, 통과: {passed}, 실패: {failed}")
    print()
    print(f"출력 파일: {csv_path}")
    print(f"출력 파일: {json_path}")
    print(f"출력 파일: {test_path}")
    print(f"출력 파일: {evidence_path}")


if __name__ == "__main__":
    main()
