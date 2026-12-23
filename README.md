
# 하루한푼 | Daily Penny

Python으로 구현한 파일 기반 콘솔 용돈 기입장 프로그램입니다.

수입과 지출을 기록하고, 거래 검색, 월별 소비 분석, 예산 관리 및
카테고리 관리 기능을 제공합니다.

CODYSSEY Python 프로그래밍 선택과제 프로젝트로,
단순한 가계부를 넘어 데이터 안정성과 유지보수성을 고려한
작은 서비스를 구현하는 것을 목표로 개발했습니다.

## 1. 개발 환경

- Python 3.10 이상
- Visual Studio Code
- Git / GitHub
- Python 표준 라이브러리만 사용
- 데이터 저장 형식: JSONL

## 2. 실행 방법

별도의 외부 라이브러리 설치 없이 프로젝트 폴더에서 실행합니다.

```powershell
python -m budget_app -help
```

## 3. 주요 기능

| 기능 | 설명 |
|---|---|
| add | 수입 및 지출 거래 추가 |
| list | 최신순 거래 목록 조회 |
| search | 기간, 카테고리, 유형, 키워드, 태그 검색 |
| summary | 월별 수입, 지출, 잔액 및 카테고리별 분석 |
| budget | 월별 예산 설정, 조회 및 초과 경고 |
| category | 카테고리 추가, 조회, 삭제 |
| update | 기존 거래 수정 |
| delete | 기존 거래 삭제 |
| import | CSV 파일에서 거래 가져오기 |
| export | 거래 내역을 CSV 파일로 내보내기 |
| backup | 데이터 파일 ZIP 백업 (보너스) |

## 4. 주요 실행 명령어

### 거래 추가

```powershell
python -m budget_app add
```

### 거래 목록 조회

```powershell
python -m budget_app list -limit 10
```

### 거래 검색

```powershell
python -m budget_app search -category book
python -m budget_app search -type expense
python -m budget_app search -q "도서"
python -m budget_app search -tag "독서"
python -m budget_app search -from 2026-12-01 -to 2026-12-31
```

### 월별 요약

```powershell
python -m budget_app summary -month 2026-12 -top 5
```

### 예산 설정 및 조회

```powershell
python -m budget_app budget set -month 2026-12 -amount 300000
python -m budget_app budget get -month 2026-12
```

### 카테고리 관리

```powershell
python -m budget_app category add
python -m budget_app category list
python -m budget_app category remove
```

사용 중인 카테고리는 삭제할 수 없습니다.

### 거래 수정 및 삭제

```powershell
python -m budget_app update -id ID -amount 20000
python -m budget_app update -id ID -memo "도서 구입"
python -m budget_app delete -id ID
```

ID는 실제 거래 ID로 변경하여 실행합니다.
거래 수정은 옵션 입력 방식으로 구현했으며,
지정한 항목만 수정됩니다.

### CSV 가져오기 및 내보내기

```powershell
python -m budget_app import -from sample_import.csv
python -m budget_app export -out export.csv -month 2026-12
```

### 데이터 백업

```powershell
python -m budget_app backup
```

## 5. 프로젝트 구조

```text
daily-penny/
├── budget_app/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── models.py
│   ├── repository.py
│   ├── services.py
│   ├── decorators.py
│   └── utils.py
├── data/
│   ├── transactions.jsonl
│   ├── categories.jsonl
│   ├── budgets.jsonl
│   └── backups/
├── tests/
│   └── test_services.py
├── README.md
└── .gitignore
```

data 폴더와 저장 파일은 프로그램 실행 시 자동 생성됩니다.

## 6. 모듈별 역할

| 모듈 | 역할 |
|---|---|
| cli.py | 명령어 처리 및 사용자 입출력 |
| models.py | Transaction 데이터 모델 정의 |
| repository.py | 파일 입출력 및 데이터 영구 저장 |
| services.py | 비즈니스 로직 및 거래 데이터 검증 |
| decorators.py | 공통 예외 처리 |
| utils.py | 날짜, 금액, 유형 등 입력값 검증 |
| __main__.py | 프로그램 실행 시작점 |

## 7. 데이터 저장 방식

기본 저장 위치는 ./data 폴더입니다.

- transactions.jsonl: 거래 내역
- categories.jsonl: 카테고리 목록
- budgets.jsonl: 월별 예산
- backups/: 타임스탬프 기반 ZIP 백업

저장 폴더를 변경할 수 있습니다.

```powershell
python -m budget_app -data-dir my_data list
```

JSONL 거래 데이터 예시:

```json
{"id":"example-id","date":"2026-12-23","type":"expense","category":"book","amount":18000,"memo":"도서 구입","tags":["독서"]}
```

## 8. CSV Import / Export 스키마

CSV 파일은 UTF-8 인코딩을 사용하며 헤더를 포함해야 합니다.

| 컬럼 | 필수 여부 | 설명 |
|---|---|---|
| date | 필수 | YYYY-MM-DD 형식 |
| type | 필수 | income 또는 expense |
| category | 필수 | 등록된 카테고리 |
| amount | 필수 | 양의 정수 |
| memo | 선택 | 거래 메모 |
| tags | 선택 | 쉼표로 구분된 태그 |

CSV 파일 예시:

```csv
date,type,category,amount,memo,tags
2026-12-23,income,allowance,500000,12월 용돈,용돈
2026-12-23,expense,book,18000,도서 구입,"독서,교육"
2026-12-24,expense,food,12000,점심 식사,일상
```

기간별 내보내기:

```powershell
python -m budget_app export -out export.csv -from 2026-12-01 -to 2026-12-31
```

CSV 가져오기 중 잘못된 데이터가 발견되면
전체 가져오기를 취소하고 기존 데이터를 보존합니다.

## 9. 핵심 적용 기술

### Dataclass

Transaction 클래스의 데이터 구조를 명확하게 정의하고
객체 생성 및 데이터 변환을 효율적으로 처리했습니다.

### Generator

yield를 사용하여 JSONL 파일을 한 줄씩 읽습니다.
전체 거래 데이터를 한 번에 메모리에 올리지 않도록 구현했습니다.

### Streaming Search

검색 결과를 최대 1,000건 단위로 나누어 임시 파일에 정렬하고,
heapq.merge를 활용하여 최신순으로 병합합니다.

### Decorator

@handle_errors 데코레이터를 사용하여
공통 예외 처리 기능을 별도의 모듈로 분리했습니다.

### Type Hint

함수의 매개변수 및 반환 타입을 명시하여
코드의 가독성과 유지보수성을 높였습니다.

### Atomic Write

임시 파일에 데이터를 먼저 작성한 뒤 기존 파일과 교체하여
거래 수정 및 삭제 과정에서 파일 손상 위험을 줄였습니다.

### Modular Architecture

CLI, 모델, 저장소, 서비스 계층으로 책임을 분리하여
유지보수와 기능 확장이 가능한 구조를 설계했습니다.

## 10. 보너스 기능

- 타임스탬프 기반 ZIP 백업
- 임시 파일을 활용한 원자적 파일 교체

## 11. 오류 처리 및 종료 코드

스택트레이스 대신 오류 원인과 해결 힌트를 출력합니다.

| 종료 코드 | 의미 |
|---|---|
| 0 | 정상 실행 |
| 1 | 데이터 또는 파일 처리 오류 |
| 2 | 명령어 입력 오류 |
| 130 | 사용자의 실행 취소 |

## 12. 자동화 테스트

Python 표준 라이브러리 unittest를 활용했습니다.

```powershell
python -m unittest discover -s tests -v
```

### 테스트 결과

- 전체 테스트: 14개
- 성공: 14개
- 실패: 0개
- 통과율: 100%
- 실행 시간: 0.412초

| 테스트 항목 | 결과 |
|---|---|
| 거래 추가 | PASS |
| 거래 목록 및 영구 저장 | PASS |
| 거래 검색 | PASS |
| 거래 수정 | PASS |
| 거래 삭제 | PASS |
| 월별 요약 및 예산 | PASS |
| 카테고리 관리 | PASS |
| 사용 중인 카테고리 삭제 방지 | PASS |
| 잘못된 금액 검증 | PASS |
| 존재하지 않는 거래 ID 처리 | PASS |
| CSV 가져오기 및 내보내기 | PASS |
| CSV 가져오기 실패 시 데이터 보존 | PASS |
| 백업 기능 | PASS |
| 스트리밍 정렬 | PASS |

## 13. 제한 사항 및 향후 개선 방향

- 단일 사용자의 순차적인 실행을 전제로 합니다.
- 동시 실행에 대한 파일 잠금 기능은 구현하지 않았습니다.
- 동일한 CSV를 반복해서 가져오면 거래가 중복 등록됩니다.
- 백업 파일의 자동 복구 기능은 제공하지 않습니다.
- 향후 반복 거래 등록 및 시각적인 대시보드 기능을
  추가할 수 있습니다.

## 14. 프로젝트 회고

이번 프로젝트를 통해 단순히 기능을 구현하는 것을 넘어
데이터의 안정성과 코드의 유지보수성을 고려한
서비스 설계의 중요성을 배웠습니다.

제너레이터, 데코레이터, 타입 힌트, 파일 입출력,
모듈 분리 및 자동화 테스트를 실제 프로그램에 적용하며
Python 프로그래밍에 대한 이해를 높일 수 있었습니다.

## 15. 개발자

- 이름: 신향주 (Hyangjoo Shin)
- 소속: CODYSSEY
- GitHub: https://github.com/hjooshin
