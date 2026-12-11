"""Google Cloud Vision 호출. 실제 키는 코드에 넣지 않고 서버 환경변수로 받습니다."""
import base64
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

from .errors import OCRError

# Backend/.env만 읽습니다. 테스트 폴더의 키는 복사하거나 읽지 않습니다.
load_dotenv(Path(__file__).resolve().parents[4] / '.env')
VISION_URL = 'https://vision.googleapis.com/v1/images:annotate'


async def extract_document(image_bytes: bytes) -> dict:
    """전체 문자열과 좌표 정보가 포함된 OCR 결과를 반환합니다.

    영수증 표는 문자열 줄바꿈만으로 복원할 수 없으므로 좌표도 유지합니다.
    이 함수가 실행될 때 외부 OCR 호출/사용량이 발생합니다.
    """
    key = os.getenv('GOOGLE_VISION_API_KEY', '').strip()
    if not key:
        raise OCRError(503, '서버에 GOOGLE_VISION_API_KEY를 설정해 주세요.')
    payload = {'requests': [{
        'image': {'content': base64.b64encode(image_bytes).decode('ascii')},
        'features': [{'type': 'DOCUMENT_TEXT_DETECTION'}],
        'imageContext': {'languageHints': ['ko', 'en']},
    }]}
    try:
        # HTTPX는 기본적으로 자동 재시도하지 않습니다.
        async with httpx.AsyncClient(timeout=httpx.Timeout(30, connect=10)) as client:
            response = await client.post(VISION_URL, headers={'X-Goog-Api-Key': key}, json=payload)
    except httpx.TimeoutException as exc:
        raise OCRError(504, 'OCR 응답 시간이 초과되었습니다.') from exc
    except httpx.RequestError as exc:
        raise OCRError(502, 'Google OCR 서버에 연결할 수 없습니다.') from exc
    if response.status_code in {400, 401, 403}:
        raise OCRError(502, 'Google Vision 키, API 활성화, 결제 계정과 키 제한 설정을 확인해 주세요.')
    if response.status_code == 429:
        raise OCRError(429, 'Google OCR 호출 한도에 도달했습니다.')
    if response.is_error:
        raise OCRError(502, 'Google OCR 서비스 호출에 실패했습니다.')
    try:
        document = response.json()['responses'][0]
        if not isinstance(document, dict) or document.get('error'):
            raise OCRError(502, 'Google OCR이 이미지를 처리하지 못했습니다.')
        return document
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise OCRError(502, 'Google OCR 응답 형식이 올바르지 않습니다.') from exc
