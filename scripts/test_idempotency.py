import requests
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4
from getpass import getpass

# 테스트할 요리 완료 API 주소
URL = "http://localhost:8000/service/recipes/4180142/complete"

# 테스트용 로그인 토큰 입력
TOKEN = getpass("Bearer Token: ")

HEADERS = {
    "Authorization": f"Bearer {TOKEN}"
}

# 두 요청에서 동일하게 사용할 고유 ID 생성
REQUEST_ID = str(uuid4())

# 두 요청에서 동일한 요청 내용 사용
PAYLOAD = {
    "request_id": REQUEST_ID,
    "ingredients": [
        {
            "ingredient_id": 79,
            "used_quantity": "50",
            "unit": "g"
        }
    ]
}

# 두 스레드가 동시에 요청을 시작하도록 설정
barrier = Barrier(2)


# 요리 완료 API에 요청을 전송하는 함수
def send_request(test_number):

    # 두 스레드가 준비될 때까지 대기
    barrier.wait()

    # 동일한 요청 ID와 사용량으로 API 호출
    response = requests.post(
        URL,
        headers=HEADERS,
        json=PAYLOAD,
        timeout=30
    )

    # 요청별 응답 결과 반환
    return {
        "test_number": test_number,
        "status_code": response.status_code,
        "response": response.json()
    }


# 두 개의 요청을 동시에 실행하는 함수
def main():

    print("Request ID:", REQUEST_ID)

    # 스레드 2개를 사용하여 동시에 요청 전송
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(
            executor.map(send_request, [1, 2])
        )

    # 각 요청의 처리 결과 출력
    for result in results:
        print(result)


if __name__ == "__main__":
    main()