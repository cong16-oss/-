<!-- Created: 2026-06-13 -->
# Cap Ass'y 조립라인 생산성 및 공정 이상 모니터링 대시보드

## 1. 프로젝트명

Cap Ass'y 조립라인 생산성 및 공정 이상 모니터링 대시보드 (Cap Ass'y Assembly Line Productivity & Process Anomaly Monitoring Dashboard)

## 2. 프로젝트 개요

이 프로젝트는 Streamlit 기반으로 동작하는 단일 페이지 웹 대시보드입니다. 프로그램 내부에서 1초 간격으로 생산·검사 데이터를 자동 생성하고, 이를 누적하여 주요 생산성 KPI와 공정 이상(MinMax 기준 초과) 현황을 실시간으로 계산·시각화합니다. 외부 데이터베이스, 파일, API 연동 없이 동작하며, 기능 검증을 위한 **합성 데이터 기반 MVP(Minimum Viable Product)**입니다.

## 3. 해결하려는 현장 문제

이차전지 Cap Ass'y를 생산하는 3라인 조립공정에서 다음과 같은 현장 문제를 가정합니다.

- 생산일보를 수기로 작성하여 실적 집계에 시간이 걸린다.
- 단위공정별 생산 실적을 한눈에 비교·분석하기 어렵다.
- 공정검사 데이터의 추세(Trend)를 단순 확인만 하고 있어 이상 발생을 사전에 인지하기 어렵다.

이 대시보드는 위 문제를 해결하기 위해, 생산·품질·공정 이상 데이터를 한 화면에서 자동으로 확인할 수 있는 프로토타입을 제공합니다.

## 4. MVP 핵심 기능 3개

1. **실시간 데이터 생성**
   - 1초 간격으로 생산·검사 데이터 1건을 무작위로 생성한다.
   - line, process, inspection_item을 무작위 조합한다.
   - measured_value는 약 90% 확률로 MinMax 정상 범위 내에서, 약 10% 확률로 범위를 벗어나도록 생성한다.

2. **생산·품질 KPI 자동 계산**
   - 총 생산량, 시간당 생산량, 목표 대비 달성률, 공정 불량률, 이상 발생 건수/이상 발생률을 계산한다.
   - 기준값(시간당 생산량 1,430개, 공정 불량률 0.9%)과 비교하여 경고 여부를 함께 계산한다.

3. **MinMax 기반 공정 이상 탐지**
   - measured_value를 min_limit/max_limit과 비교하여 "하한 미달" / "상한 초과" / "정상"으로 판정한다.
   - 이상 행만 추출하여 이상 로그 테이블과 공정별 이상 발생 건수 차트에 반영한다.

## 5. 기술 스택

- **언어**: Python
- **대시보드 프레임워크**: Streamlit
- **데이터 처리**: Pandas
- **차트 시각화**: Plotly Express
- **실시간 갱신**: streamlit-autorefresh (1초 간격 자동 재실행)

## 6. 프로젝트 파일 구조

```
cap_assy_dashboard/
├── app.py                     # 대시보드 진입점 (페이지 설정, 데이터 누적, 화면 렌더링)
├── requirements.txt           # 필요 패키지 목록
├── README.md
└── modules/
    ├── __init__.py
    ├── data_generator.py       # generate_realtime_data() - 1초 단위 생산·검사 데이터 1건 생성
    ├── kpi.py                  # calculate_kpi(df) - 누적 데이터 기반 KPI 계산
    ├── anomaly.py              # detect_anomaly(df), _classify_row(row) - MinMax 기반 이상 판정
    └── charts.py               # KPI 카드 및 각종 차트/테이블 렌더링 함수
```

## 7. 패키지 설치 방법

```bash
pip install -r requirements.txt
```

`requirements.txt`에는 streamlit, streamlit-autorefresh, pandas, plotly가 명시되어 있습니다.

## 8. 프로그램 실행 방법

```bash
streamlit run app.py
```

실행 후 터미널에 표시되는 Local URL(기본값: `http://localhost:8501`)을 웹 브라우저로 열면 대시보드가 표시됩니다.

## 9. 대시보드 사용 방법

1. 앱을 실행하면 1초마다 자동으로 화면이 갱신되며, 매 갱신 시 생산·검사 데이터 1건이 누적된다.
2. 화면 상단에 다음 순서로 정보가 표시된다.
   - KPI 카드 (총 생산량 / 시간당 생산량 / 목표 대비 달성률 / 공정 불량률 / 이상 발생 건수)
   - 시간대별 라인별 생산량 추이 차트
   - 공정별 불량률 차트
   - 이상 발생 로그 테이블 (최근 20건, 최신순)
   - 공정별 이상 발생 건수 차트
3. 사이드바("제어판")에서 다음 기능을 사용할 수 있다.
   - **실시간 데이터 생성 시작 / 중지**: 데이터 생성을 일시 중단하거나 다시 시작한다.
   - **누적 데이터 초기화**: 누적된 데이터를 모두 삭제하고 초기 상태로 되돌린다.
4. 데이터가 없을 때(앱 시작 직후, 초기화 직후)는 "데이터가 아직 없습니다." 안내 메시지가 표시된다.
5. 누적 데이터는 최근 3,600행(약 1시간 분량)까지만 유지되며, 초과 시 오래된 데이터부터 자동으로 제거된다.

## 10. 생성 데이터 컬럼

`generate_realtime_data()`가 1초마다 생성하는 1행의 컬럼은 다음과 같습니다.

| 컬럼 | 설명 |
|---|---|
| timestamp | 데이터 생성 시각 |
| line | 라인 (1라인 / 2라인 / 3라인 중 무작위) |
| process | 공정 (CC / CP / MAIN / ATC / 검사포장 중 무작위) |
| planned_qty | 1초 기준 계획 생산량 (시간당 계획 생산량 × 1/3600) |
| production_qty | 생산수량 (0 또는 1, 시간당 약 1,430개가 되도록 확률 설정) |
| defect_qty | 불량수량 (production_qty가 1일 때만 낮은 확률로 1) |
| operation_time_hr | 가동시간 (1초 = 1/3600 시간) |
| inspection_item | 검사 항목 (welding_width / height / pressure 중 무작위) |
| measured_value | 측정값 (약 90% 정상 범위, 약 10% MinMax 범위 이탈) |
| min_limit | 검사 항목의 하한 기준값 |
| max_limit | 검사 항목의 상한 기준값 |
| equipment_status | 설비 상태 (RUN / STOP / ALARM 중 무작위) |

## 11. KPI 계산식

`calculate_kpi(df)`는 누적 데이터프레임으로부터 다음 KPI를 계산합니다.

- **total_production** = Σ production_qty
- **production_per_hour** = Σ production_qty ÷ Σ operation_time_hr (가동시간 합이 0이면 0)
- **achievement_rate** = Σ production_qty ÷ Σ planned_qty × 100 (계획 생산량 합이 0이면 0)
- **defect_rate** = Σ defect_qty ÷ Σ production_qty × 100 (생산량 합이 0이면 0)
- **anomaly_count** = measured_value < min_limit 또는 measured_value > max_limit인 행의 개수
- **anomaly_rate** = anomaly_count ÷ 전체 검사 행 수 × 100 (행 수가 0이면 0)
- **production_warning** = production_per_hour < 1,430 (기준 시간당 생산량)
- **defect_warning** = defect_rate > 0.9 (기준 공정 불량률, %)

빈 데이터프레임이 입력되면 모든 값은 0, 경고 플래그는 False로 반환됩니다. 0으로 나누기, NaN, 무한대 값은 발생하지 않도록 처리되어 있습니다.

## 12. MinMax 이상 판정 기준

`detect_anomaly(df)` / `_classify_row(row)`는 행별 `measured_value`, `min_limit`, `max_limit`을 비교하여 다음과 같이 판정합니다.

- `measured_value < min_limit` → **"하한 미달"** (이상)
- `measured_value > max_limit` → **"상한 초과"** (이상)
- `min_limit <= measured_value <= max_limit` (경계값 포함) → **"정상"**
- `measured_value`, `min_limit`, `max_limit` 중 결측값이 있는 행은 판정에서 제외한다.

`detect_anomaly(df)`는 "하한 미달" 또는 "상한 초과"로 판정된 행만 다음 컬럼으로 반환합니다: `timestamp, line, process, inspection_item, measured_value, min_limit, max_limit, anomaly_type`. 이 결과는 이상 로그 테이블과 공정별 이상 발생 건수 차트에 동일하게 사용됩니다.

## 13. 테스트 방법

별도의 테스트 코드 파일은 포함되어 있지 않으며, 개발 과정에서 아래와 같은 방식으로 동작을 확인했습니다.

- **모듈 단위 확인**: Python REPL/스크립트에서 `generate_realtime_data()`, `calculate_kpi()`, `detect_anomaly()`를 직접 호출하여 반환 컬럼, 경계값(min/max 포함) 판정, 0으로 나누기 발생 여부, production_qty/defect_qty 관계 등을 점검한다.
- **화면 렌더링 확인**: `modules/charts.py`의 render 함수들을 정상 데이터 및 빈 DataFrame으로 호출하여 예외 없이 동작하는지 확인한다.
- **앱 전체 동작 확인**:
  - `streamlit run app.py` 실행 후 `http://localhost:8501` 접속하여 화면이 정상 표시되는지 확인한다.
  - Streamlit의 `AppTest` (`streamlit.testing.v1.AppTest`)를 이용해 헤드리스로 앱을 여러 번 재실행시키며 데이터 누적, KPI 변화, 이상 로그 발생, 사이드바의 시작/중지·초기화 버튼 동작, 3,600행 초과 시 데이터 절단 등을 검증한다.

## 14. 현재 한계

- 모든 데이터는 프로그램 내부에서 무작위로 생성한 **합성 데이터**이며, 실제 현장 설비·검사 장비에서 수집된 값이 아니다.
- 실제 MES, PLC, SCADA, OPC-UA, MQTT 등 어떠한 외부 시스템과도 연동되어 있지 않다.
- 데이터베이스나 파일 저장소에 데이터를 영구 저장하지 않으며, 앱을 새로고침/재시작하면 누적 데이터가 모두 사라진다.
- 누적 데이터는 최근 3,600행으로 제한되어 있어, 그 이상의 장기 추세 분석은 지원하지 않는다.
- 로그인, 권한 관리, 다중 사용자 동시 접속 등의 기능은 포함되어 있지 않다.
- Vision AI 기반 검사/판정 모델은 포함되어 있지 않으며, MinMax 임계값 비교만으로 이상을 판정한다.

## 15. Claude Code 활용 범위

이 프로젝트의 코드는 Claude Code를 사용하여 다음과 같이 단계적으로 작성되었습니다.

- PRD(`PRD_CapAssy_대시보드_1페이지.pdf`)와 코드 뼈대(함수 시그니처, docstring)를 기준으로, 각 모듈(`data_generator.py`, `kpi.py`, `anomaly.py`, `charts.py`, `app.py`)의 `pass`로 비워둔 함수 본문을 PRD 요구사항에 맞춰 구현했다.
- 기존 함수명, 인자, 반환 구조, 상수(예: `ANOMALY_TYPES`, `TARGET_PRODUCTION_PER_HOUR`, `ANOMALY_LOG_DISPLAY_ROWS`)는 변경하지 않고 그대로 활용했다.
- 각 모듈을 구현한 직후 임시 데이터로 직접 실행/검증(경계값, 빈 데이터, 0으로 나누기 등)하여 동작을 확인했다.
- 마지막으로 `streamlit-autorefresh` 패키지 설치 누락과 같이 실행 시 발견된 문제를 최소 범위로 수정했다.
- 기능 추가나 디자인 변경 없이, PRD에 정의된 MVP 범위 내에서만 구현·검증을 진행했다.
