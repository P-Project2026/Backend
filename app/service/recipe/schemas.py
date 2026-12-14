from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field
from uuid import UUID

# 레시피에 필요한 개별 식재료 정보, 사용자 보유량 비교 결과를 반환
class RecipeIngredientResponse(BaseModel):
    ingredient_id: int
    name: str
    quantity: Decimal
    unit: str
    is_seasoning: bool
    display_quantity: str

    # 사용자 보유 식재료 비교 정보 (표준 단위)
    owned_quantity: Decimal
    missing_quantity: Decimal
    status: Literal["owned", "missing", "adjustable"]

    # 프론트엔드 팝업에 표시할 수량 및 단위
    display_unit: str
    display_owned_quantity: Decimal
    display_required_quantity: Decimal

# 개별 조리 단계 정보
class RecipeStepResponse(BaseModel):
    step: int
    desc: str


# 레시피 상세 조회 응답
class RecipeDetailResponse(BaseModel):
    recipe_id: int
    canonical_dish: str
    thumbnail_url: str
    servings_num: int
    cooking_time_min: int
    difficulty: str
    ingredients: list[RecipeIngredientResponse]
    steps: list[RecipeStepResponse]

    # 랜덤 레시피 추천 응답
class RandomRecipeResponse(BaseModel):
    recipe_id: int
    canonical_dish: str


# 실제 사용한 식재료 정보
class UsedIngredientRequest(BaseModel):
    ingredient_id: int = Field(gt=0)

    used_quantity: Decimal = Field(
        ge=0,
        max_digits=10,
        decimal_places=2
    )

    unit: str | None = Field(
        default=None,
        min_length=1,
        max_length=20
    )


# 요리 완료 요청
class RecipeCompleteRequest(BaseModel):
    # 중복 요청 방지를 위한 고유 요청 ID
    request_id: UUID
    ingredients: list[UsedIngredientRequest]


# 개별 식재료 차감 결과
class DeductedIngredientResponse(BaseModel):
    ingredient_id: int
    name: str
    used_quantity: Decimal
    remaining_quantity: Decimal
    unit: str

# 요리 완료 시 예상 절약액 정보
class CookingSavingsResponse(BaseModel):
    canonical_dish: str

    # 식재료 원가 기준 사용 비율
    usage_ratio: Decimal | None

    # 예상 시중 가격
    market_price_krw: int | None

    # 예상 직접 조리 비용
    home_cost_krw: int | None

    # 예상 절약액
    saved_krw: int | None

# 요리 완료 응답
class RecipeCompleteResponse(BaseModel):
    recipe_id: int
    message: str
    deducted_ingredients: list[DeductedIngredientResponse]
    savings: CookingSavingsResponse | None = None

# URL 레시피 분석 요청
class RecipeImportLinkRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


# 분석된 개별 식재료 정보
class ImportedIngredientResponse(BaseModel):
    name: str
    amount: str


# 분석된 개별 조리 단계
class ImportedStepResponse(BaseModel):
    desc: str


# 프론트엔드에 전달할 레시피 분석 결과
class RecipeImportResponse(BaseModel):
    canonical_dish: str
    cooking_time_min: int | None = None
    servings_num: int | None = None
    difficulty: str = ""
    ingredients: list[ImportedIngredientResponse]
    steps: list[ImportedStepResponse]

# 사용자가 등록할 개별 식재료 정보
class SubmittedIngredientRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    amount: str = Field(max_length=100)


# 사용자가 등록할 개별 조리 단계
class SubmittedStepRequest(BaseModel):
    step: int = Field(ge=1)
    desc: str = Field(min_length=1, max_length=2000)


# 사용자 레시피 등록 요청
class SubmittedRecipeRequest(BaseModel):

    canonical_dish: str = Field(
        min_length=1,
        max_length=100
    )

    cooking_time_min: int | None = Field(
        default=None,
        ge=0
    )

    servings_num: int | None = Field(
        default=None,
        gt=0
    )

    difficulty: str | None = Field(
        default=None,
        max_length=20
    )

    # 식재료와 조리 순서는 최소 1개 이상 필요
    ingredients: list[SubmittedIngredientRequest] = Field(
        min_length=1,
        max_length=100
    )

    steps: list[SubmittedStepRequest] = Field(
        min_length=1,
        max_length=100
    )


# 레시피 등록 성공 응답
class SubmittedRecipeResponse(BaseModel):
    recipe_id: int