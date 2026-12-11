"""상품명 속 포장 용량과 영수증의 구매 개수를 분리합니다."""
import re
from decimal import Decimal, InvalidOperation

SIZE = re.compile(r'(?P<quantity>\d+(?:\.\d+)?)\s*(?P<unit>kg|mg|ml|g|l)\s*$', re.IGNORECASE)
AMBIGUOUS = re.compile(r'[×xX*]\s*\d|\+|증정|총\s*\d|\d+\s*(?:입|팩|개|봉|병|캔)(?:\s|$|\))')


def split_product_size(item: dict) -> dict:
    """단가/금액은 유지하고 포장당 용량 × 구매 개수만 계산합니다.

    스팸 300g, 구매 개수 2 → 이름 스팸, 포장당 300g, 전체 600g.
    묶음·증정·총용량 표기는 중복 계산 위험 때문에 자동 계산하지 않습니다.
    """
    result = dict(item)
    original = str(item.get('name') or '').strip()
    result.update(product_name=original, package_quantity=None, package_unit=None,
                  total_quantity=None, size_status='not_found')
    if AMBIGUOUS.search(original):
        result['size_status'] = 'needs_confirmation'
        return result
    match = SIZE.search(original)
    if not match:
        return result
    name = original[:match.start()].strip(' /-()')
    if not name:
        return result
    amount = Decimal(match['quantity'])
    if amount <= 0:
        result['size_status'] = 'needs_confirmation'
        return result
    unit = match['unit'].lower()
    if unit == 'kg':
        amount *= 1000
        unit = 'g'
    elif unit == 'mg':
        amount /= 1000
        unit = 'g'
    elif unit == 'l':
        amount *= 1000
        unit = 'ml'
    result.update(name=name, package_quantity=float(amount), package_unit=unit, size_status='parsed')
    try:
        # 영수증 구매 개수가 없으면 1로 추정하지 않습니다.
        count = Decimal(str(item.get('quantity')))
        if count.is_finite() and count > 0 and count == count.to_integral_value():
            result['total_quantity'] = float(amount * count)
        else:
            result['size_status'] = 'needs_confirmation'
    except (InvalidOperation, ValueError, TypeError):
        result['size_status'] = 'needs_confirmation'
    return result
