"""
식재료 관리 통합 API

- 식재료 추가
- 식재료 삭제
- 식재료 출력(all)
- 식재료 출력(단일)

"""

from fastapi import APIRouter, Depends, HTTPException, status
