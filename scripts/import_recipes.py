import json
from pathlib import Path
from decimal import Decimal

import pandas as pd

from app.database import SessionLocal
from app.service.models.ingredients import Ingredient
from app.service.models.recipes import Recipe
from app.service.models.recipe_ingredients import RecipeIngredient


# 1. CSV 파일 경로 설정
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

INGREDIENT_CSV = DATA_DIR / "식재료_180종.csv"
RECIPE_CSV = DATA_DIR / "레시피전처리.csv"


# 2. 결측치 변환 함수
def nullable(value):
    if pd.isna(value):
        return None
    return value


# 3. 데이터 적재 함수
def import_data():

    # CSV 파일 읽기
    ingredient_df = pd.read_csv(INGREDIENT_CSV)
    recipe_df = pd.read_csv(RECIPE_CSV)

    # DB 세션 생성
    db = SessionLocal()

    try:
        # 기존 데이터 중복 적재 방지
        if (
            db.query(Ingredient).count() > 0
            or db.query(Recipe).count() > 0
            or db.query(RecipeIngredient).count() > 0
        ):
            print("이미 데이터가 존재합니다.")
            return

        # 식재료 이름과 ID를 연결할 딕셔너리
        ingredient_map = {}

        # 4. 표준 식재료 적재
        for row in ingredient_df.to_dict("records"):

            ingredient = Ingredient(
                ingredient_id=int(row["id"]),
                name=row["name"],
                category=row["category"],
                unit=row["unit"],
                is_seasoning=bool(row["is_seasoning"]),
                conversion_rule=row["conversion_rule"],
                recipe_count=int(row["recipe_count"]),
                median_quantity=int(row["median_quantity"]),
            )

            db.add(ingredient)

            ingredient_map[row["name"]] = int(row["id"])

        db.flush()

        print(f"표준 식재료 {len(ingredient_df)}개 처리 완료")

        # 5. 레시피 적재
        recipe_ingredient_count = 0

        for row in recipe_df.to_dict("records"):

            normalized = json.loads(
                row["ingredients_normalized"]
            )

            recipe = Recipe(
                recipe_id=int(row["recipe_id"]),
                title=row["title"],
                servings=nullable(row["servings"]),
                cooking_time=nullable(row["cooking_time"]),
                difficulty=row["difficulty"],
                thumbnail_url=row["thumbnail_url"],
                ingredients_raw=json.loads(
                    row["ingredients_raw"]
                ),
                steps=json.loads(row["steps"]),
                canonical_dish=row["canonical_dish"],
                ingredients_normalized=normalized,
                main_ingredients=row["main_ingredients"],
                seasoning_ingredients=nullable(
                    row["seasoning_ingredients"]
                ),
                servings_num=int(row["servings_num"]),
                cooking_time_min=int(row["cooking_time_min"]),
            )

            db.add(recipe)
            db.flush()

            # 6. 레시피별 필요 식재료 적재
            for item in normalized:

                ingredient_id = ingredient_map[item["name"]]

                recipe_ingredient = RecipeIngredient(
                    recipe_id=int(row["recipe_id"]),
                    ingredient_id=ingredient_id,
                    quantity=Decimal(str(item["quantity"])),
                )

                db.add(recipe_ingredient)

                recipe_ingredient_count += 1

        # 7. 모든 변경 사항 저장
        db.commit()

        print(f"레시피 {len(recipe_df)}개 적재 완료")
        print(
            f"레시피 식재료 {recipe_ingredient_count}개 적재 완료"
        )
        print("전체 데이터 적재 성공")

    except Exception as e:

        # 오류 발생 시 전체 변경 사항 취소
        db.rollback()
        print(f"데이터 적재 실패: {e}")
        raise

    finally:

        # DB 세션 종료
        db.close()


# 8. 스크립트 실행
if __name__ == "__main__":
    import_data()