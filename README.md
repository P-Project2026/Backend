# Backend

FastAPI 기반의 초기 프로젝트입니다.
AI Agent API와 서비스 API를 하나의 서버에서 폴더를 나눠 개발합니다.
현재 기본 Hello World 응답만 있으며, AI 모델 연결과 서비스 기능은 구현하지 않았습니다.

## 구조

```text
app/
├── main.py           # Hello World
├── ai/               # 백엔드 AI 로직
└── service/          # 백엔드 서비스 로직
requirements.txt      # 설치할 라이브러리 목록
```

빈 폴더는 Git에 기록되지 않습니다. 추후 파일을 추가하면 함께 올라갑니다.

## 가상환경 준비

Python 3.11 이상을 권장합니다. Backend 폴더에서 PowerShell로 실행합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

작성하는 코드는 `.venv` 밖의 프로젝트 폴더에 저장합니다.
`.venv`와 실제 환경변수 파일 `.env`는 Git에서 제외됩니다.

## 서버 실행

```powershell
python -m uvicorn app.main:app --reload
```

- 기본 경로: http://127.0.0.1:8000/
- API 문서: http://127.0.0.1:8000/docs

`/`는 기본 응답 `{"message": "Hello World"}`를 반환합니다.
`--reload`는 파일 저장 시 서버를 다시 시작하는 개발용 옵션입니다.
서버 종료는 Ctrl+C입니다. 프론트엔드는 별도 터미널에서 실행하세요.

가상환경 활성화가 PowerShell 실행 정책에 막히면 활성화 없이 실행할 수 있습니다.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

새 라이브러리를 사용하면 `requirements.txt`에도 추가하세요.
