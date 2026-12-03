"""CSV의 변환 규칙만 기존 공통 식재료 DB에 반영합니다."""

import csv
from pathlib import Path

from sqlalchemy import text

from app.database import engine
from app.service.ingredient.conversion import _parse_rules


# ID·이름·규칙을 검증한 후 한 트랜잭션으로 변환 규칙만 갱신합니다.
def update_conversion_rules() -> None:
    path = Path(__file__).resolve().parent.parent / "data" / "식재료_180종.csv"
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    ids = [int(row["id"]) for row in rows]
    if not rows or len(ids) != len(set(ids)):
        raise ValueError("CSV가 비어 있거나 식재료 ID가 중복되어 있습니다.")

    with engine.begin() as connection:
        existing = dict(connection.execute(text(
            "SELECT ingredient_id, name FROM ingredients"
        )).tuples().all())
        for row in rows:
            if existing.get(int(row["id"])) != row["name"]:
                raise ValueError(f"식재료 ID·이름이 DB와 다릅니다: {row['id']}")
            if _parse_rules(row["conversion_rule"]).get(row["unit"]) != 1:
                raise ValueError(f"기준 단위 환산값이 잘못되었습니다: {row['id']}")
        connection.execute(
            text("UPDATE ingredients SET conversion_rule=:rule WHERE ingredient_id=:id"),
            [{"rule": row["conversion_rule"], "id": int(row["id"])} for row in rows],
        )
    print(f"식재료 {len(rows)}개의 conversion_rule 갱신 완료")


if __name__ == "__main__":
    update_conversion_rules()
