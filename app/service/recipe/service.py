from sqlalchemy.orm import Session
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo
from sqlalchemy import func
from fastapi import HTTPException
import json

from app.service.models.ingredient import UserIngredient
from app.service.models.recipes import Recipe
from app.service.models.ingredients import Ingredient
from app.service.models.recipe_ingredients import RecipeIngredient
from app.service.recipe.schemas import RecipeIngredientResponse
from app.service.recipe.schemas import (
    RecipeCompleteRequest,
    DeductedIngredientResponse,
    RecipeCompleteResponse
)
from app.service.ingredient.conversion import convert_quantity
from app.service.models.cooking_history import CookingHistory
from app.service.recipe.savings import calculate_savings
from app.service.recipe.idempotency import (
    generate_request_hash,
    get_existing_response
)

# 레시피 기본 정보 조회
def get_recipe(db: Session, recipe_id: int):
    return (
        db.query(Recipe)
        .filter(Recipe.recipe_id == recipe_id)
        .first()
    )


# 레시피에 필요한 식재료 조회
def get_recipe_ingredients(db: Session, recipe_id: int):
    return (
        db.query(RecipeIngredient, Ingredient)
        .join(
            Ingredient,
            RecipeIngredient.ingredient_id
            == Ingredient.ingredient_id,
        )
        .filter(RecipeIngredient.recipe_id == recipe_id)
        .order_by(Ingredient.ingredient_id)
        .all()
    )

# 사용자의 유효한 보유 식재료를 조회하고 식재료별 수량을 합산
def get_owned_quantities(
    db: Session,
    user_id: int
) -> dict[int, Decimal]:

    today = datetime.now(ZoneInfo("Asia/Seoul")).date()

    rows = (
        db.query(
            UserIngredient.ingredient_id,
            func.sum(UserIngredient.quantity).label("total_quantity")
        )
        .filter(
            UserIngredient.user_id == user_id,
            UserIngredient.expires_on >= today
        )
        .group_by(UserIngredient.ingredient_id)
        .all()
    )

    return {
        ingredient_id: total_quantity
        for ingredient_id, total_quantity in rows
    }

def get_owned_input_quantities(
    db: Session,
    user_id: int
) -> dict[int, list[tuple[Decimal, str]]]:

    today = datetime.now(ZoneInfo("Asia/Seoul")).date()

    rows = (
        db.query(
            UserIngredient.ingredient_id,
            UserIngredient.input_quantity,
            UserIngredient.input_unit
        )
        .filter(
            UserIngredient.user_id == user_id,
            UserIngredient.expires_on >= today,
            UserIngredient.quantity > 0
        )
        .all()
    )

    owned_inputs = {}

    for ingredient_id, input_quantity, input_unit in rows:
        if ingredient_id not in owned_inputs:
            owned_inputs[ingredient_id] = []

        owned_inputs[ingredient_id].append(
            (input_quantity, input_unit)
        )

    return owned_inputs

# 사용자의 원본 단위를 기준으로 화면에 표시할 단위와 수량을 결정
def get_display_quantities(
    ingredient: Ingredient,
    required: Decimal,
    owned: Decimal,
    owned_inputs: list[tuple[Decimal, str]]
) -> tuple[str, Decimal, Decimal]:

    # 기본 반환값은 표준 단위, 보유량, 필요량
    default_result = (ingredient.unit, owned, required)

    # 보유한 식재료가 없으면 표준 단위 사용
    if not owned_inputs:
        return default_result

    # 사용자가 등록한 원본 단위의 종류 확인
    input_units = {
        input_unit
        for _, input_unit in owned_inputs
    }

    # 서로 다른 단위로 등록했다면 표준 단위 사용
    if len(input_units) != 1:
        return default_result

    # 원본 단위 추출
    display_unit = next(iter(input_units))

    # 원본 단위와 표준 단위가 같으면 그대로 반환
    if display_unit == ingredient.unit:
        return default_result

    # 식재료의 단위 변환 규칙 조회
    conversion_rules = json.loads(ingredient.conversion_rule)

    # 원본 단위의 변환 계수 확인
    factor = Decimal(
        str(conversion_rules.get(display_unit, 0))
    )

    # 유효하지 않은 변환 계수라면 표준 단위 사용
    if not factor.is_finite() or factor <= 0:
        return default_result

    # 표준 수량을 원본 단위로 역변환
    display_owned = (owned / factor).quantize(
        Decimal("0.01")
    )

    display_required = (required / factor).quantize(
        Decimal("0.01")
    )

    # 소수점 둘째 자리까지 정확하게 표현할 수 있는지 확인
    if (
        display_owned * factor != owned
        or display_required * factor != required
    ):
        return default_result

    # 원본 단위, 표시용 보유량, 표시용 필요량 반환
    return display_unit, display_owned, display_required

# 레시피 필요 식재료와 사용자의 보유 식재료 비교
# 레시피 필요량과 사용자 보유량을 비교하고
# 재료별 보유 상태 및 화면 표시용 수량과 단위를 반환하는 함수
def compare_ingredients(
    recipe_rows,
    owned_quantities: dict[int, Decimal],
    owned_inputs: dict[int, list[tuple[Decimal, str]]]
) -> list[RecipeIngredientResponse]:

    ingredients = []

    for recipe_ingredient, ingredient in recipe_rows:

        # 레시피 필요량과 사용자 보유량 조회 (표준 단위)
        required = recipe_ingredient.quantity
        owned = owned_quantities.get(
            ingredient.ingredient_id,
            Decimal("0")
        )

        # 사용자가 등록한 원본 수량 및 단위 조회
        input_rows = owned_inputs.get(
            ingredient.ingredient_id,
            []
        )

        # 화면에 표시할 단위, 보유량, 필요량 결정
        display_unit, display_owned, display_required = (
            get_display_quantities(
                ingredient,
                required,
                owned,
                input_rows
            )
        )

        # 필요량이 0이면 양 조절 재료로 분류
        if required == 0:
            status = "adjustable"
            missing = Decimal("0")
            display_quantity = "적당량"

        else:
            # 표준 단위 기준 부족량 계산
            missing = max(
                required - owned,
                Decimal("0")
            )

            # 기존 레시피 필요량 표시 형식 유지
            display_quantity = (
                f"{required.normalize():f}{ingredient.unit}"
            )

            # 보유량에 따른 재료 상태 결정
            status = "owned" if owned >= required else "missing"

        # 기존 표준 수량과 화면 표시용 수량을 함께 반환
        ingredients.append(
            RecipeIngredientResponse(
                ingredient_id=ingredient.ingredient_id,
                name=ingredient.name,
                quantity=required,
                unit=ingredient.unit,
                is_seasoning=ingredient.is_seasoning,
                display_quantity=display_quantity,
                owned_quantity=owned,
                missing_quantity=missing,
                status=status,
                display_unit=display_unit,
                display_owned_quantity=display_owned,
                display_required_quantity=display_required
            )
        )

    return ingredients

# 사용자 보유 식재료 기반 랜덤 레시피 추천
def get_random_recipe(db: Session, user_id: int):

    # 1. 사용자의 유효한 보유 식재료 조회
    owned_quantities = get_owned_quantities(db, user_id)

    # 2. 보유량이 0보다 큰 식재료 ID 추출
    owned_ids = [
        ingredient_id
        for ingredient_id, quantity in owned_quantities.items()
        if quantity > 0
    ]

    # 3. 보유 식재료 기반 추천
    if owned_ids:
        candidate_ids = (
            db.query(RecipeIngredient.recipe_id)
            .join(
                Ingredient,
                RecipeIngredient.ingredient_id == Ingredient.ingredient_id
            )
            .filter(
                RecipeIngredient.ingredient_id.in_(owned_ids),
                Ingredient.is_seasoning.is_(False)
            )
            .distinct()
            .subquery()
        )

        recipe = (
            db.query(Recipe)
            .join(
                candidate_ids,
                Recipe.recipe_id == candidate_ids.c.recipe_id
            )
            .order_by(func.random())
            .first()
        )

        if recipe is not None:
            return recipe

    # 4. 추천 후보가 없으면 전체 레시피 중 랜덤 추천
    return (
        db.query(Recipe)
        .order_by(func.random())
        .first()
    )

# 사용자가 요청한 식재료와 사용량 검증 후 단위 변환
def validate_used_ingredients(
    db: Session,
    recipe_id: int,
    data: RecipeCompleteRequest
):

    # 레시피 존재 여부 확인
    recipe = get_recipe(db, recipe_id)

    if recipe is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 레시피입니다."
        )

    # 해당 레시피에 포함된 식재료 조회
    recipe_rows = get_recipe_ingredients(db, recipe_id)

    recipe_ingredients = {
        ingredient.ingredient_id: ingredient
        for recipe_ingredient, ingredient in recipe_rows
    }

    # 중복 식재료 ID 확인용 집합
    seen_ids = set()

    # 검증 및 단위 변환이 완료된 식재료 목록
    validated_items = []

    for item in data.ingredients:

        # 중복 식재료 요청 방지
        if item.ingredient_id in seen_ids:
            raise HTTPException(
                status_code=422,
                detail="중복된 식재료가 존재합니다."
            )

        seen_ids.add(item.ingredient_id)

        # 레시피에 포함된 식재료인지 확인
        ingredient = recipe_ingredients.get(
            item.ingredient_id
        )

        if ingredient is None:
            raise HTTPException(
                status_code=422,
                detail="레시피에 포함되지 않은 식재료입니다."
            )

        # 조미료는 차감 대상에서 제외
        if ingredient.is_seasoning:
            continue

        # 사용량이 0이면 차감하지 않음
        if item.used_quantity == 0:
            continue

        # 요청 단위가 생략되면 표준 단위 사용
        request_unit = (
            item.unit
            if item.unit is not None
            else ingredient.unit
        )

        # 실제 사용량을 표준 단위로 변환
        try:
            converted_quantity = convert_quantity(
                quantity=item.used_quantity,
                unit=request_unit,
                base_unit=ingredient.unit,
                conversion_rule=ingredient.conversion_rule
            )

        except ValueError as e:
            raise HTTPException(
                status_code=422,
                detail=str(e)
            ) from e

        # 검증된 식재료와 표준 단위 사용량 저장
        validated_items.append(
            (converted_quantity, ingredient)
        )

    return validated_items

def deduct_ingredient(
    db: Session,
    user_id: int,
    ingredient: Ingredient,
    used_quantity: Decimal
) -> DeductedIngredientResponse:

    today = datetime.now(ZoneInfo("Asia/Seoul")).date()

    # 1. 차감 가능한 식재료 조회
    rows = (
        db.query(UserIngredient)
        .filter(
            UserIngredient.user_id == user_id,
            UserIngredient.ingredient_id == ingredient.ingredient_id,
            UserIngredient.expires_on >= today,
            UserIngredient.quantity > 0
        )
        .order_by(
            UserIngredient.expires_on.asc(),
            UserIngredient.id.asc()
        )
        .all()
    )

    # 2. 전체 보유량 계산
    total_quantity = sum(
        (row.quantity for row in rows),
        Decimal("0")
    )

    # 3. 보유량 초과 여부 확인
    if used_quantity > total_quantity:
        raise HTTPException(
            status_code=409,
            detail=(
                f"{ingredient.name}의 보유량이 부족합니다. "
                f"보유량: {total_quantity}{ingredient.unit}, "
                f"요청량: {used_quantity}{ingredient.unit}"
            )
        )

    # 4. 남은 차감량 설정
    remaining_to_deduct = used_quantity

    # 5. 유통기한이 가까운 식재료부터 차감
    for row in rows:

        if remaining_to_deduct == 0:
            break

        deduct_quantity = min(
            row.quantity,
            remaining_to_deduct
        )

        old_quantity = row.quantity
        new_quantity = old_quantity - deduct_quantity

        # 6. 전량 사용한 경우 기록 삭제
        if new_quantity == 0:
            db.delete(row)

        # 7. 일부만 사용한 경우 수량 갱신
        else:
            ratio = new_quantity / old_quantity

            new_input_quantity = (
                row.input_quantity * ratio
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            )

            row.quantity = new_quantity

            # 원본 단위로 정확히 표현할 수 없는 경우
            # 표준 단위로 전환
            if (
                new_input_quantity == 0
                or new_input_quantity * old_quantity
                != row.input_quantity * new_quantity
            ):
                row.input_quantity = new_quantity
                row.input_unit = ingredient.unit

            else:
                row.input_quantity = new_input_quantity

        remaining_to_deduct -= deduct_quantity

    # 변경 사항을 현재 트랜잭션에 반영
    db.flush()

    # 8. 차감 결과 반환
    return DeductedIngredientResponse(
        ingredient_id=ingredient.ingredient_id,
        name=ingredient.name,
        used_quantity=used_quantity,
        remaining_quantity=total_quantity - used_quantity,
        unit=ingredient.unit
    )

# 요리 완료 기록, 절약액 및 중복 요청 관리 정보를 저장하는 함수
def save_cooking_history(
    db: Session,
    user_id: int,
    recipe_id: int,
    request_id: str,
    request_hash: str,
    response: RecipeCompleteResponse
) -> CookingHistory:

    # 응답 데이터에서 절약액 정보 추출
    savings = response.savings

    # 요리 완료 기록 객체 생성
    history = CookingHistory(
        user_id=user_id,
        recipe_id=recipe_id,

        # 요리 완료 당시의 절약액 정보
        usage_ratio=savings.usage_ratio,
        market_price_krw=savings.market_price_krw,
        home_cost_krw=savings.home_cost_krw,
        saved_krw=savings.saved_krw,

        # 중복 요청 방지 정보
        request_id=request_id,
        request_hash=request_hash,

        # 최초 성공 응답을 JSON으로 변환하여 저장
        response_data=response.model_dump(mode="json")
    )

    # 현재 트랜잭션에 요리 완료 기록 추가
    db.add(history)

    return history

# 중복 요청 검증, 식재료 차감, 절약액 계산 및 요리 기록 저장
def complete_recipe(
    db: Session,
    user_id: int,
    recipe_id: int,
    data: RecipeCompleteRequest
) -> RecipeCompleteResponse:

    try:
        # 1. UUID 타입의 요청 ID를 문자열로 변환
        request_id = str(data.request_id)

        # 2. 요청 내용에 대한 SHA-256 해시값 생성
        request_hash = generate_request_hash(
            recipe_id=recipe_id,
            data=data
        )

        # 3. 이미 성공적으로 처리된 요청인지 확인
        existing_response = get_existing_response(
            db=db,
            user_id=user_id,
            request_id=request_id,
            request_hash=request_hash
        )

        # 동일한 요청이 이미 처리되었다면
        # 추가 차감 없이 기존 성공 응답 반환
        if existing_response is not None:
            db.rollback()
            return existing_response

        # 4. 요청 식재료 검증 및 표준 단위 변환
        validated_items = validate_used_ingredients(
            db,
            recipe_id,
            data
        )

        deducted_ingredients = []

        # 5. 식재료별 수량 차감
        for converted_quantity, ingredient in validated_items:

            result = deduct_ingredient(
                db=db,
                user_id=user_id,
                ingredient=ingredient,
                used_quantity=converted_quantity
            )

            # 실제 차감 결과 저장
            deducted_ingredients.append(result)

        # 6. 절약액 계산에 필요한 레시피 정보 조회
        recipe = get_recipe(db, recipe_id)
        recipe_rows = get_recipe_ingredients(db, recipe_id)

        # 7. 실제 차감 결과를 기반으로 예상 절약액 계산
        savings = calculate_savings(
            recipe=recipe,
            recipe_rows=recipe_rows,
            deducted_ingredients=deducted_ingredients
        )

        # 8. 식재료 차감 결과 및 절약액 응답 생성
        response = RecipeCompleteResponse(
            recipe_id=recipe_id,
            message="식재료 차감이 완료되었습니다.",
            deducted_ingredients=deducted_ingredients,
            savings=savings
        )

        # 9. 요리 완료 기록과 최초 성공 응답 저장
        save_cooking_history(
            db=db,
            user_id=user_id,
            recipe_id=recipe_id,
            request_id=request_id,
            request_hash=request_hash,
            response=response
        )

        # 10. 식재료 차감과 요리 기록을 한 번에 저장
        db.commit()

        return response

    except Exception:
        # 오류 발생 시 모든 변경 사항 취소
        db.rollback()
        raise