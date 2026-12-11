"""별도 SQLite 파일 대신 기존 SQLAlchemy 세션으로 식재료 목록을 조회합니다."""
import json
import re
import unicodedata
from pathlib import Path

from sqlalchemy.orm import Session

from app.service.models.ingredients import Ingredient
from .meat_names import match_meat

ALIAS_FILE = Path(__file__).with_name('ingredient_aliases.json')


def normalized(value: str) -> str:
    return re.sub(r'[^가-힣a-z0-9]', '', unicodedata.normalize('NFKC', value).lower())


def load_catalog(db: Session) -> list[tuple[str, dict]]:
    """DB에서 조회만 합니다. 별칭은 이 폴더의 JSON을 사용합니다."""
    rows = db.query(Ingredient).all()
    entries = [{'ingredient_id': row.ingredient_id, 'name': row.name,
                'unit': row.unit, 'is_seasoning': row.is_seasoning} for row in rows]
    by_name = {entry['name']: entry for entry in entries}
    aliases = json.loads(ALIAS_FILE.read_text(encoding='utf-8'))
    catalog = [(normalized(entry['name']), entry) for entry in entries]
    catalog.extend((normalized(alias), by_name[name]) for alias, name in aliases.items() if name in by_name)
    return catalog


def match_products(items: list[dict], catalog: list[tuple[str, dict]]) -> tuple[list[dict], int]:
    exact = {alias: ingredient for alias, ingredient in catalog}
    by_name = {entry['name']: entry for _, entry in catalog}
    matched = []
    for item in items:
        name = str(item.get('name') or '')
        cleaned = re.sub(r'\d+(?:\.\d+)?\s*(?:kg|mg|ml|g|l)\b', '', name, flags=re.I)
        cleaned = re.sub(r'\d+\s*(?:개입|입|구|팩|봉|병|캔)|[×xX*]\s*\d+', '', cleaned)
        value = normalized(cleaned)
        ingredient = exact.get(value)
        notes = []
        if ingredient is None:
            ingredient, notes, meat_context = match_meat(value, by_name)
            if meat_context and ingredient is None:
                continue
        if ingredient is None:
            if re.search(r'과자|샐러드|쌀국수|파스타|찌개|볶음밥|주스|쥬스|맛분말', value):
                continue
            hits = [(alias, entry) for alias, entry in catalog if len(alias) >= 2 and alias in value]
            hits = [(alias, entry) for alias, entry in hits if not any(alias != other and alias in other for other, _ in hits)]
            if len({entry['ingredient_id'] for _, entry in hits}) != 1:
                continue
            ingredient = hits[0][1]
        result = dict(item)
        result.update(name=ingredient['name'], ingredient_id=ingredient['ingredient_id'],
                      ingredient_unit=ingredient['unit'], is_seasoning=bool(ingredient['is_seasoning']),
                      correction_notes=notes, needs_confirmation=True)
        result.pop('product_name', None)
        result.pop('raw_line', None)
        matched.append(result)
    return matched, len(items) - len(matched)
