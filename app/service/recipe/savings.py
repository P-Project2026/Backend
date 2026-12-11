from decimal import Decimal, ROUND_HALF_UP

from app.service.models.recipes import Recipe
from app.service.recipe.schemas import (
    CookingSavingsResponse,
    DeductedIngredientResponse
)


# 금액을 원 단위 정수로 반올림하는 함수
def round_price(price: Decimal) -> int:
    return int(
        price.quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


# 예상 절약액을 계산할 수 없는 경우의 응답 생성
def unavailable_savings(
    recipe: Recipe
) -> CookingSavingsResponse:

    return CookingSavingsResponse(
        canonical_dish=recipe.canonical_dish,
        usage_ratio=None,
        market_price_krw=None,
        home_cost_krw=None,
        saved_krw=None
    )


# 실제 차감된 식재료의 원가 비율을 기반으로
# 예상 시중 가격, 조리 비용, 절약액을 계산하는 함수
def calculate_savings(
    recipe: Recipe,
    recipe_rows,
    deducted_ingredients: list[DeductedIngredientResponse]
) -> CookingSavingsResponse:

    # 1. 실제 차감된 식재료별 사용량 딕셔너리 생성
    # 차감 결과의 수량은 이미 표준 단위로 변환된 상태
    used_quantities = {
        item.ingredient_id: item.used_quantity
        for item in deducted_ingredients
    }

    # 2. 차감된 식재료가 없으면 절약액 0원 반환
    if not used_quantities:
        return CookingSavingsResponse(
            canonical_dish=recipe.canonical_dish,
            usage_ratio=Decimal("0"),
            market_price_krw=0,
            home_cost_krw=0,
            saved_krw=0
        )

    # 3. 레시피 가격 정보 존재 여부 확인
    if (
        recipe.market_price_krw is None
        or recipe.home_cost_krw is None
    ):
        return unavailable_savings(recipe)

    # 4. 기존 레시피 원가 및 실제 차감 원가 초기화
    original_cost = Decimal("0")
    actual_cost = Decimal("0")

    # 5. 식재료별 원가 계산
    for recipe_ingredient, ingredient in recipe_rows:

        # 조미료는 사용 비율 계산에서 제외
        if ingredient.is_seasoning:
            continue

        # 필요량이 0인 양 조절 재료는 비교 기준이 없으므로 제외
        if recipe_ingredient.quantity <= 0:
            continue

        # 단위당 가격 정보 검증
        unit_price = ingredient.unit_price_krw

        if unit_price is None or unit_price <= 0:
            return unavailable_savings(recipe)

        # 기존 레시피에 필요한 식재료 원가 누적
        original_cost += (
            recipe_ingredient.quantity * unit_price
        )

        # 사용자가 실제로 차감한 수량 조회
        used_quantity = used_quantities.get(
            ingredient.ingredient_id,
            Decimal("0")
        )

        # 실제 차감한 식재료 원가 누적
        actual_cost += used_quantity * unit_price

    # 6. 기준 원가가 0원이면 사용 비율 계산 불가
    if original_cost <= 0:
        return unavailable_savings(recipe)

    # 7. 식재료 원가 기준 사용 비율 계산
    usage_ratio = actual_cost / original_cost

    # 8. 사용 비율을 기존 레시피 가격에 적용
    market_price = round_price(
        Decimal(recipe.market_price_krw) * usage_ratio
    )

    home_cost = round_price(
        Decimal(recipe.home_cost_krw) * usage_ratio
    )

    # 9. 예상 절약액 계산 (음수이면 0원)
    saved_amount = max(
        market_price - home_cost,
        0
    )

    # 10. 최종 계산 결과 반환
    return CookingSavingsResponse(
        canonical_dish=recipe.canonical_dish,
        usage_ratio=usage_ratio.quantize(
            Decimal("0.000001"),
            rounding=ROUND_HALF_UP
        ),
        market_price_krw=market_price,
        home_cost_krw=home_cost,
        saved_krw=saved_amount
    )