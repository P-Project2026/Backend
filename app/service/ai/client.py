import os

import httpx
from dotenv import load_dotenv
from fastapi import HTTPException
from pydantic import ValidationError

from app.service.ai.schemas import AIRequest, AIResponse


load_dotenv()

AI_SERVER_URL = os.getenv(
    "AI_SERVER_URL",
    "http://127.0.0.1:8001"
).rstrip("/")


def request_ai_recommendations(data: AIRequest) -> AIResponse:

    try:
        # AI 서버에 추천 요청
        response = httpx.post(
            f"{AI_SERVER_URL}/recommend",
            json=data.model_dump(mode="json"),
            timeout=30.0
        )

        # HTTP 응답 상태 확인
        response.raise_for_status()

        # AI 응답 데이터를 Pydantic 모델로 변환
        return AIResponse.model_validate(response.json())

    except httpx.TimeoutException as e:
        raise HTTPException(
            status_code=504,
            detail="AI 서버의 응답 시간이 초과되었습니다."
        ) from e

    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503,
            detail="AI 서버에 연결할 수 없습니다."
        ) from e

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=502,
            detail="AI 서버에서 오류가 발생했습니다."
        ) from e

    except (ValidationError, ValueError) as e:
        raise HTTPException(
            status_code=502,
            detail="AI 서버의 응답 형식이 올바르지 않습니다."
        ) from e