import csv
from pathlib import Path
from decimal import Decimal

from app.database import SessionLocal
from app.service.models.recipes import Recipe
from app.service.models.ingredients import Ingredient


# 프로젝트 루트 및 CSV 파일 경로 설정
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

RECIPE_PRICE_PATH = DATA_DIR / "recipe_prices.csv"
UNIT_PRICE_PATH = DATA_DIR / "unit_prices.csv"


# CSV 파일을 읽어 딕셔너리 리스트로 반환하는 함수
def read_csv(file_path):
    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


# 가격이 유효한 양수인지 검증하는 함수
def validate_price(value):
    price = Decimal(value)

    if not price.is_finite() or price <= 0:
        raise ValueError(f"잘못된 가격: {value}")

    return price


# 기존 레시피의 시중 가격과 조리 비용을 업데이트하는 함수
def update_recipe_prices(db):
    rows = read_csv(RECIPE_PRICE_PATH)

    # 기존 레시피를 조회하고 ID를 기준으로 딕셔너리 생성
    recipes = {
        recipe.recipe_id: recipe
        for recipe in db.query(Recipe).all()
    }

    seen_ids = set()

    for row in rows:
        recipe_id = int(row["recipe_id"])

        # 중복 ID 검증
        if recipe_id in seen_ids:
            raise ValueError(f"중복 레시피 ID: {recipe_id}")

        seen_ids.add(recipe_id)

        # 기존 DB에 해당 레시피가 존재하는지 확인
        recipe = recipes.get(recipe_id)

        if recipe is None:
            raise ValueError(f"존재하지 않는 레시피: {recipe_id}")

        # CSV와 DB의 요리명 및 제목 일치 여부 검증
        if recipe.canonical_dish != row["canonical_dish"]:
            raise ValueError(f"요리명 불일치: {recipe_id}")

        if recipe.title != row["title"]:
            raise ValueError(f"레시피 제목 불일치: {recipe_id}")

        # 가격 데이터 검증
        market_price = validate_price(row["market_price_krw"])
        home_cost = validate_price(row["home_cost_krw"])

        if market_price != int(market_price) or home_cost != int(home_cost):
            raise ValueError(f"레시피 가격이 정수가 아님: {recipe_id}")

        # CSV에 저장된 절약액이 올바른지 검증
        if market_price - home_cost != Decimal(row["saved_krw"]):
            raise ValueError(f"절약액 불일치: {recipe_id}")

        # 기존 레시피의 가격 컬럼만 업데이트
        recipe.market_price_krw = int(market_price)
        recipe.home_cost_krw = int(home_cost)

    # 가격 정보가 누락된 레시피가 있는지 확인
    missing_ids = set(recipes) - seen_ids

    if missing_ids:
        raise ValueError(f"가격 누락 레시피: {missing_ids}")

    return len(seen_ids)


# 기존 식재료의 단위당 가격을 업데이트하는 함수
def update_unit_prices(db):
    rows = read_csv(UNIT_PRICE_PATH)

    # 기존 식재료를 조회하고 ID를 기준으로 딕셔너리 생성
    ingredients = {
        ingredient.ingredient_id: ingredient
        for ingredient in db.query(Ingredient).all()
    }

    seen_ids = set()

    for row in rows:
        ingredient_id = int(row["ingredient_index"])

        # 중복 ID 검증
        if ingredient_id in seen_ids:
            raise ValueError(f"중복 식재료 ID: {ingredient_id}")

        seen_ids.add(ingredient_id)

        # 기존 DB에 해당 식재료가 존재하는지 확인
        ingredient = ingredients.get(ingredient_id)

        if ingredient is None:
            raise ValueError(f"존재하지 않는 식재료: {ingredient_id}")

        # 식재료명 일치 여부 검증
        if ingredient.name != row["name"]:
            raise ValueError(f"식재료명 불일치: {ingredient_id}")

        # 표준 단위 일치 여부 검증
        if ingredient.unit != row["unit"]:
            raise ValueError(f"표준 단위 불일치: {ingredient.name}")

        # 조미료 분류 일치 여부 검증
        if row["is_seasoning"] not in ("0", "1"):
            raise ValueError(f"잘못된 조미료 분류: {ingredient.name}")

        if int(ingredient.is_seasoning) != int(row["is_seasoning"]):
            raise ValueError(f"조미료 분류 불일치: {ingredient.name}")

        # 단위당 가격 검증
        unit_price = validate_price(row["unit_price_krw"])

        # Numeric(10, 4)의 저장 범위 및 정밀도 확인
        if (
            unit_price > Decimal("999999.9999")
            or unit_price != unit_price.quantize(Decimal("0.0001"))
        ):
            raise ValueError(f"단위 가격 범위 오류: {ingredient.name}")

        # 기존 식재료의 가격 컬럼만 업데이트
        ingredient.unit_price_krw = unit_price

    # 가격 정보가 누락된 식재료가 있는지 확인
    missing_ids = set(ingredients) - seen_ids

    if missing_ids:
        raise ValueError(f"가격 누락 식재료: {missing_ids}")

    return len(seen_ids)


# 전체 가격 데이터 적재를 실행하는 함수
def main():
    db = SessionLocal()

    try:
        # 레시피 가격 업데이트
        recipe_count = update_recipe_prices(db)

        # 식재료 단위당 가격 업데이트
        ingredient_count = update_unit_prices(db)

        # 모든 검증을 통과한 경우에만 DB에 반영
        db.commit()

        print("가격 데이터 적재 완료")
        print(f"레시피 가격: {recipe_count}개")
        print(f"식재료 가격: {ingredient_count}개")

    except Exception as e:
        # 하나라도 오류가 발생하면 전체 변경 사항 취소
        db.rollback()
        print(f"가격 데이터 적재 실패: {e}")
        raise

    finally:
        # DB 세션 종료
        db.close()


# 해당 파일을 직접 실행할 경우에만 적재 수행
if __name__ == "__main__":
    main()