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

## DB 구조 변경 (Alembic)

테이블 생성, 컬럼 추가·삭제, 타입이나 제약조건 변경 등 DB 구조를 변경할 때는 Alembic으로 변경 이력을 관리합니다. 회원가입으로 사용자를 추가하거나 비밀번호를 변경하는 일반 데이터 작업은 SQLAlchemy Session으로 처리합니다.

아래 경로와 명령어는 모두 `Backend` 폴더 기준입니다. 가상환경을 활성화한 상태에서 실행하세요.

1. SQLAlchemy 모델 파일을 수정합니다.
2. 모델과 현재 DB 구조를 비교해 마이그레이션 파일을 생성합니다. `-m`에는 변경 내용을 적습니다.

   ```powershell
   python -m alembic revision --autogenerate -m "add phone number"
   ```

3. `alembic/versions/`에 생성된 파일의 `upgrade()`와 `downgrade()`를 확인합니다. 자동 생성 결과는 검토가 필요하며, 특히 테이블·컬럼 이름 변경은 삭제와 추가로 감지될 수 있습니다. 데이터가 삭제되는 작업이 포함되어 있는지 확인하세요.
4. 확인한 변경 사항을 DB에 적용합니다.

   ```powershell
   python -m alembic upgrade head
   ```

`revision --autogenerate`는 변경 파일만 생성하고, `upgrade head`가 실제 DB에 반영합니다. 모델 변경과 생성된 마이그레이션 파일을 함께 Git에 커밋하세요. 다른 사람이 작성한 마이그레이션을 내려받았을 때는 새 revision을 만들지 않고 `python -m alembic upgrade head`로 적용합니다.

자동 비교를 위해 `alembic/env.py`에서 모델을 import하고 `target_metadata = Base.metadata`를 설정해야 합니다. `alembic.ini`의 `sqlalchemy.url`과 `app/database.py`의 연결 URL은 같은 DB를 가리켜야 합니다. 현재 URL인 `sqlite:///./app.db`는 명령어를 실행한 폴더 기준이므로, 서버와 Alembic을 모두 `Backend`에서 실행해야 같은 `app.db`를 사용합니다.
