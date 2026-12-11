class OCRError(Exception):
    """처리 모듈의 오류를 ingredient.py에서 HTTP 오류로 변환합니다."""

    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
