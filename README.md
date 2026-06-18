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

## 10. 테스트 방법

별도의 테스트 코드 파일은 포함되어 있지 않으며, 개발 과정에서 아래와 같은 방식으로 동작을 확인했습니다.

- **모듈 단위 확인**: Python REPL/스크립트에서 `generate_realtime_data()`, `calculate_kpi()`, `detect_anomaly()`를 직접 호출하여 반환 컬럼, 경계값(min/max 포함) 판정, 0으로 나누기 발생 여부, production_qty/defect_qty 관계 등을 점검한다.
- **화면 렌더링 확인**: `modules/charts.py`의 render 함수들을 정상 데이터 및 빈 DataFrame으로 호출하여 예외 없이 동작하는지 확인한다.
- **앱 전체 동작 확인**:
  - `streamlit run app.py` 실행 후 `http://localhost:8501` 접속하여 화면이 정상 표시되는지 확인한다.
  - Streamlit의 `AppTest` (`streamlit.testing.v1.AppTest`)를 이용해 헤드리스로 앱을 여러 번 재실행시키며 데이터 누적, KPI 변화, 이상 로그 발생, 사이드바의 시작/중지·초기화 버튼 동작, 3,600행 초과 시 데이터 절단 등을 검증한다.
