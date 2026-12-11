from pydantic import BaseModel


# 월별 누적 절약액 조회 응답
class MonthlySavingsResponse(BaseModel):

    # 조회 기준 연도 및 월
    year: int
    month: int

    # 해당 월의 누적 예상 절약액
    total_saved_krw: int

    # 해당 월의 요리 완료 횟수
    cooking_count: int