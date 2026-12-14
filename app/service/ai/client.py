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

# AI 서버의 레시피 분석 요청을 공통으로 처리하는 함수
def request_ai_recipe_parser(
    endpoint: str,
    json_data: dict | None = None,
    files: list | None = None
) -> dict:

    try:
        # AI 서버에 URL 또는 이미지 분석 요청
        response = httpx.post(
            f"{AI_SERVER_URL}{endpoint}",
            json=json_data,
            files=files,
            timeout=120.0
        )

        # HTTP 응답 상태 확인
        response.raise_for_status()

        # AI 서버 응답을 딕셔너리로 변환
        result = response.json()

        # 응답 형식 확인
        if not isinstance(result, dict):
            raise ValueError("잘못된 AI 응답 형식")

        return result

    except httpx.TimeoutException as e:
        raise HTTPException(
            status_code=504,
            detail="레시피 분석 시간이 초과되었습니다."
        ) from e

    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503,
            detail="AI 서버에 연결할 수 없습니다."
        ) from e

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=502,
            detail="AI 서버에서 레시피 분석 중 오류가 발생했습니다."
        ) from e

    except ValueError as e:
        raise HTTPException(
            status_code=502,
            detail="AI 서버의 응답 형식이 올바르지 않습니다."
        ) from e


# URL을 AI 서버에 전달하여 레시피를 분석하는 함수
def request_recipe_from_url(url: str) -> dict:

    return request_ai_recipe_parser(
        endpoint="/recipe/parse-url",
        json_data={"url": url}
    )


# 이미지 파일을 AI 서버에 전달하여 레시피를 분석하는 함수
def request_recipe_from_image(
    filename: str,
    content: bytes,
    content_type: str
) -> dict:

    # AI 서버가 요구하는 images 필드에 이미지 파일 전달
    files = [
        (
            "images",
            (filename, content, content_type)
        )
    ]

    return request_ai_recipe_parser(
        endpoint="/recipe/parse-image",
        files=files
    )